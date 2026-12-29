from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

import requests


PASSWORD = "synthetic-checker-password"
SERVICES = ("login", "payment", "legacy")


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)


@contextmanager
def start(target, ttl=900):
    manifest = target / "services.json"
    if not manifest.is_file():
        manifest = target / "qready.json"
    commands = json.loads(manifest.read_text())
    if set(commands) != set(SERVICES):
        raise ValueError("invalid service manifest")
    with ExitStack() as cleanup:
        keys = Path(cleanup.enter_context(TemporaryDirectory(prefix="qready-")))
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
        subprocess.run([sys.executable, "-m", "keys.generate"], cwd=target,
                       env=settings, timeout=10, check=True, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
        for name in SERVICES:
            command = [sys.executable if part == "{python}" else part for part in commands[name]]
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
        yield urls, keys
