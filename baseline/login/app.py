import json
import os
from secrets import compare_digest

from cryptography.hazmat.primitives.serialization import load_pem_private_key
from flask import request
import jwt

from auth import KEY_DIR, KID, issue, verify
from http_app import bearer, make_app, run


app = make_app(__name__)
private_key = load_pem_private_key((KEY_DIR / "test-rsa.pem").read_bytes(), None)
public_key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private_key.public_key()))
public_key.update(kid=KID, alg="RS256", use="sig")
demo_password = os.environ["DEMO_PASSWORD"].encode()
if not demo_password:
    raise ValueError("DEMO_PASSWORD must not be empty")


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
    return {"ticket": issue(claims["sub"], "legacy", private_key)}


@app.get("/.well-known/jwks.json")
def jwks():
    return {"keys": [public_key]}


if __name__ == "__main__":
    run(app, 8101)
