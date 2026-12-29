from contextlib import ExitStack
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time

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
def services(tmp_path):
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
                   TOKEN_TTL_SECONDS="900", DEMO_PASSWORD="synthetic-test-password")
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
        yield urls, env["DEMO_PASSWORD"]


def test_login_refresh_payment_and_report(services):
    urls, password = services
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
    assert len(ticket) <= 1024
    report = requests.post(f"{urls['legacy']}/report", headers={"X-Auth": ticket}, timeout=2)
    assert report.status_code == 200
    assert report.json() == {"sub": "demo"}
    keys = requests.get(f"{urls['login']}/.well-known/jwks.json", timeout=2).json()["keys"]
    assert any(key["alg"] == "RS256" for key in keys)


def test_invalid_requests_and_legacy_limit(services):
    urls, _ = services
    assert requests.post(f"{urls['login']}/login", json={}, timeout=2).status_code == 401
    assert requests.post(f"{urls['payment']}/pay", timeout=2).status_code == 401
    report_url = f"{urls['legacy']}/report"
    assert requests.post(report_url, headers={"X-Auth": "x" * 1024}, timeout=2).status_code == 401
    assert requests.post(report_url, headers={"X-Auth": "x" * 1025}, timeout=2).status_code == 431
