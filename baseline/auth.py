import os
from pathlib import Path
import time
from uuid import uuid4

import jwt


ISSUER = "urn:demo:login"
KID = "test-rsa"
CLAIMS = ["iss", "aud", "sub", "iat", "exp", "jti"]
KEY_DIR = Path(os.getenv("KEY_DIR", "keys"))
TTL = int(os.getenv("TOKEN_TTL_SECONDS", "900"))


def issue(subject, audience, key):
    now = int(time.time())
    claims = dict(iss=ISSUER, aud=audience, sub=subject, iat=now,
                  exp=now + TTL, jti=str(uuid4()))
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": KID})


def verify(token, audience, keys):
    header = jwt.get_unverified_header(token)
    if header.get("alg") != "RS256" or header.get("typ") != "JWT":
        raise jwt.InvalidTokenError("unexpected header")
    key = next((key for key in keys if key.get("kid") == header.get("kid")
                and key.get("kty") == "RSA" and key.get("alg") == "RS256"
                and key.get("use") == "sig"), None)
    if key is None:
        raise jwt.InvalidTokenError("unknown signing key")
    return jwt.decode(token, jwt.PyJWK.from_dict(key).key, algorithms=["RS256"],
                      audience=audience, issuer=ISSUER, options={"require": CLAIMS})
