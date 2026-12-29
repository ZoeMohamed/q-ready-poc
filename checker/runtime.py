from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


PASSWORD = "synthetic-checker-password"
SERVICES = ("login", "payment", "legacy")


@dataclass(frozen=True)
class Fixture:
    python: str = sys.executable
    rsa_public_name: str | None = None


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)


@contextmanager
def start(target, ttl=900, fixture=Fixture()):
    manifest = target / "services.json"
    if not manifest.is_file():
        manifest = target / "qready.json"
    commands = json.loads(manifest.read_text())
    if set(commands) != set(SERVICES):
        raise ValueError("invalid service manifest")
    with ExitStack() as cleanup:
        working = Path(cleanup.enter_context(TemporaryDirectory(prefix="qready-")))
        keys = working / "keys"
        keys.mkdir(mode=0o700)
        signing_key = keys / "test-rsa.pem"
        if fixture.rsa_public_name:
            key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            signing_key = working / "old-rsa.pem"
            fd = os.open(signing_key, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as private_file:
                private_file.write(key.private_bytes(
                    serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                    serialization.NoEncryption(),
                ))
            (keys / fixture.rsa_public_name).write_bytes(key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
            ))
        with ExitStack() as listeners:
            ports = {}
            for name in SERVICES:
                listener = listeners.enter_context(socket.socket())
                listener.bind(("127.0.0.1", 0))
                ports[name] = listener.getsockname()[1]
        urls = {name: f"http://127.0.0.1:{port}" for name, port in ports.items()}
        settings = dict(os.environ, KEY_DIR=str(keys), LOGIN_URL=urls["login"],
                        TOKEN_TTL_SECONDS=str(ttl), DEMO_PASSWORD=PASSWORD,
                        PYTHONUNBUFFERED="1")
        subprocess.run([fixture.python, "-m", "keys.generate"], cwd=target,
                       env=settings, timeout=10, check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        for name in SERVICES:
            command = [fixture.python if part == "{python}" else part for part in commands[name]]
            process = subprocess.Popen(command, cwd=target, env=dict(settings, PORT=str(ports[name])),
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            cleanup.callback(stop, process)
            deadline = time.monotonic() + 8
            while process.poll() is None and time.monotonic() < deadline:
                try:
                    if requests.get(urls[name] + "/health", timeout=0.4).status_code == 200:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.05)
            else:
                raise RuntimeError(f"{name} failed health check")
        yield urls, signing_key
