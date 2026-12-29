import json
import os
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import time

from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey
from flask import request
from jwt.utils import base64url_encode

from auth import ALGORITHM, KEY_DIR, KID, TTL, issue, verify
from http_app import bearer, make_app, run


app = make_app(__name__)
private_key = MLDSA65PrivateKey.from_seed_bytes((KEY_DIR / "test-mldsa65.seed").read_bytes())
public_key = dict(kty="AKP", kid=KID, alg=ALGORITHM, use="sig",
                  pub=base64url_encode(private_key.public_key().public_bytes_raw()).decode("ascii"))
old_public_key = json.loads((KEY_DIR / "test-rsa-public.json").read_text())
demo_password = os.environ["DEMO_PASSWORD"].encode()
if not demo_password:
    raise ValueError("DEMO_PASSWORD must not be empty")
tickets = {}
tickets_lock = Lock()


@app.post("/login")
def login():
    data = request.get_json(silent=True)
    if (not isinstance(data, dict) or data.get("username") != "demo"
            or not isinstance(data.get("password"), str)
            or not compare_digest(data["password"].encode(), demo_password)):
        return {"error": "unauthorized"}, 401
    return {"access_token": issue("demo", "payment", private_key)}


@app.post("/refresh")
def refresh():
    claims = verify(bearer(), "payment", [public_key])
    return {"access_token": issue(claims["sub"], "payment", private_key)}


@app.post("/legacy-ticket")
def legacy_ticket():
    claims = verify(bearer(), "payment", [public_key])
    ticket = token_urlsafe(32)
    now = time()
    with tickets_lock:
        for code, (_, expiry) in list(tickets.items()):
            if now >= expiry:
                del tickets[code]
        tickets[ticket] = (claims["sub"], min(now + TTL, claims["exp"]))
    return {"ticket": ticket}


@app.post("/introspect-ticket")
def introspect_ticket():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("ticket"), str):
        return {"error": "unauthorized"}, 401
    with tickets_lock:
        record = tickets.get(data["ticket"])
    if record is None or time() >= record[1]:
        return {"error": "unauthorized"}, 401
    return {"sub": record[0]}


@app.get("/.well-known/jwks.json")
def jwks():
    return {"keys": [public_key, old_public_key]}


if __name__ == "__main__":
    run(app, 8101)
