from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
import jwt
from jwt.utils import base64url_decode
import pytest
import requests


ROOT = Path(__file__).resolve().parents[1]


def stop(process):
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=3)


@pytest.fixture
def services(tmp_path, request):
    manifest = ROOT / "services.json"
    if not manifest.exists():
        manifest = ROOT / "qready.json"
    commands = json.loads(manifest.read_text())
    with ExitStack() as cleanup:
        addresses = {}
        sockets = ExitStack()
        with sockets:
            for name in commands:
                sock = sockets.enter_context(socket.socket())
                sock.bind(("127.0.0.1", 0))
                addresses[name] = str(sock.getsockname()[1])
        urls = {name: f"http://127.0.0.1:{port}" for name, port in addresses.items()}
        env = dict(os.environ, KEY_DIR=str(tmp_path / "keys"), LOGIN_URL=urls["login"],
                   TOKEN_TTL_SECONDS=str(getattr(request, "param", 900)),
                   DEMO_PASSWORD="synthetic-test-password")
        subprocess.run([sys.executable, "-m", "keys.generate"], cwd=ROOT, env=env,
                       check=True, timeout=10)
        for name, command in commands.items():
            log_path = tmp_path / f"{name}.log"
            log = cleanup.enter_context(log_path.open("w"))
            process = subprocess.Popen([part.replace("{python}", sys.executable) for part in command],
                                       cwd=ROOT, env=dict(env, PORT=addresses[name]),
                                       stdout=log, stderr=subprocess.STDOUT)
            cleanup.callback(stop, process)
            deadline = time.monotonic() + 8
            while process.poll() is None and time.monotonic() < deadline:
                try:
                    if requests.get(f"{urls[name]}/health", timeout=0.3).ok:
                        break
                except requests.RequestException:
                    pass
                time.sleep(0.05)
            else:
                pytest.fail(f"{name} did not start:\n{log_path.read_text()}")
        yield urls, env["DEMO_PASSWORD"], tmp_path / "keys"


def test_login_refresh_payment_and_report(services):
    urls, password, _ = services
    login = requests.post(f"{urls['login']}/login",
                          json={"username": "demo", "password": password}, timeout=2)
    assert login.status_code == 200
    access = login.json()["access_token"]
    auth = {"Authorization": f"Bearer {access}"}
    refresh = requests.post(f"{urls['login']}/refresh", headers=auth, timeout=2)
    assert refresh.status_code == 200
    refreshed = refresh.json()["access_token"]
    assert refreshed != access
    payment = requests.post(f"{urls['payment']}/pay", json={"to": "demo-shop", "amount": 10},
                            headers={"Authorization": f"Bearer {refreshed}"}, timeout=2)
    assert payment.status_code == 200
    assert payment.json() == {"status": "paid", "sub": "demo"}
    issued = requests.post(f"{urls['login']}/legacy-ticket", headers=auth, timeout=2)
    assert issued.status_code == 200
    ticket = issued.json()["ticket"]
    assert len(ticket) == 43 and "." not in ticket
    report = requests.post(f"{urls['legacy']}/report", headers={"X-Auth": ticket}, timeout=2)
    assert report.status_code == 200
    assert report.json() == {"sub": "demo"}
    keys = requests.get(f"{urls['login']}/.well-known/jwks.json", timeout=2).json()["keys"]
    assert {key["alg"] for key in keys} == {"RS256", "ML-DSA-65"}
    key = next(key for key in keys if key["alg"] == "ML-DSA-65")
    public_bytes = base64url_decode(key["pub"].encode("ascii"))
    assert len(public_bytes) == 1952
    public = MLDSA65PublicKey.from_public_bytes(public_bytes)
    for token in (access, refreshed):
        assert jwt.get_unverified_header(token)["alg"] == "ML-DSA-65"
        signed, signature = token.encode("ascii").rsplit(b".", 1)
        signature_bytes = base64url_decode(signature)
        assert len(signature_bytes) == 3309
        public.verify(signature_bytes, signed)


def test_invalid_requests_and_legacy_limit(services):
    urls, _, _ = services
    assert requests.post(f"{urls['login']}/login", json={}, timeout=2).status_code == 401
    assert requests.post(f"{urls['payment']}/pay", timeout=2).status_code == 401
    report_url = f"{urls['legacy']}/report"
    assert requests.post(report_url, headers={"X-Auth": "x" * 1024}, timeout=2).status_code == 401
    assert requests.post(report_url, headers={"X-Auth": "x" * 1025}, timeout=2).status_code == 431


def test_payment_accepts_only_unexpired_old_rsa_token(services):
    urls, _, keys = services
    now = int(time.time())
    claims = dict(iss="urn:demo:login", aud="payment", sub="demo", iat=now - 100,
                  jti=str(uuid4()))
    for expiry, status in ((now + 300, 200), (now - 1, 401)):
        token = jwt.encode(dict(claims, exp=expiry), (keys / "test-rsa.pem").read_bytes(),
                           algorithm="RS256", headers={"kid": "test-rsa"})
        response = requests.post(f"{urls['payment']}/pay", json={"to": "demo-shop", "amount": 10},
                                 headers={"Authorization": f"Bearer {token}"}, timeout=2)
        assert response.status_code == status
        for endpoint in ("refresh", "legacy-ticket"):
            result = requests.post(f"{urls['login']}/{endpoint}",
                                   headers={"Authorization": f"Bearer {token}"}, timeout=2)
            assert result.status_code == 401


@pytest.mark.parametrize("services", [2], indirect=True)
def test_access_and_ticket_expire(services):
    urls, password, _ = services
    access = requests.post(f"{urls['login']}/login", timeout=2,
                           json={"username": "demo", "password": password}).json()["access_token"]
    headers = {"Authorization": f"Bearer {access}"}
    ticket = requests.post(f"{urls['login']}/legacy-ticket", headers=headers,
                           timeout=2).json()["ticket"]
    report_url = f"{urls['legacy']}/report"
    assert requests.post(report_url, headers={"X-Auth": ticket}, timeout=2).status_code == 200
    time.sleep(2.1)
    assert requests.post(report_url, headers={"X-Auth": ticket}, timeout=2).status_code == 401
    payment = requests.post(f"{urls['payment']}/pay", headers=headers,
                            json={"to": "demo-shop", "amount": 10}, timeout=2)
    assert payment.status_code == 401
