import os
import json
from pathlib import Path
import time
from uuid import uuid4

import jwt
from jwt.utils import base64url_decode, base64url_encode
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey


ISSUER = "urn:demo:login"
KID = "test-mldsa65"
ALGORITHM = "ML-DSA-65"
CLAIMS = ["iss", "aud", "sub", "iat", "exp", "jti"]
KEY_DIR = Path(os.getenv("KEY_DIR", "keys"))
TTL = int(os.getenv("TOKEN_TTL_SECONDS", "900"))


def issue(subject, audience, key):
    now = int(time.time())
    claims = dict(iss=ISSUER, aud=audience, sub=subject, iat=now,
                  exp=now + TTL, jti=str(uuid4()))
    header = dict(alg=ALGORITHM, kid=KID, typ="JWT")
    encoded = [base64url_encode(json.dumps(part, separators=(",", ":")).encode())
               for part in (header, claims)]
    signing_input = b".".join(encoded)
    return (signing_input + b"." + base64url_encode(key.sign(signing_input))).decode("ascii")


def verify(token, audience, keys):
    header = jwt.get_unverified_header(token)
    if header.get("alg") == ALGORITHM:
        return verify_mldsa(token, audience, header, keys)
    if header.get("alg") != "RS256" or header.get("typ") != "JWT":
        raise jwt.InvalidTokenError("unexpected header")
    key = next((key for key in keys if key.get("kid") == header.get("kid")
                and key.get("kty") == "RSA" and key.get("alg") == "RS256"
                and key.get("use") == "sig"), None)
    if key is None:
        raise jwt.InvalidTokenError("unknown signing key")
    return jwt.decode(token, jwt.PyJWK.from_dict(key).key, algorithms=["RS256"],
                      audience=audience, issuer=ISSUER, options={"require": CLAIMS})


def verify_mldsa(token, audience, header, keys):
    if header.get("typ") != "JWT" or header.get("crit") is not None:
        raise jwt.InvalidTokenError("unexpected header")
    key = next((key for key in keys if key.get("kid") == header.get("kid")
                and key.get("kty") == "AKP" and key.get("alg") == ALGORITHM
                and key.get("use") == "sig"), None)
    if key is None:
        raise jwt.InvalidTokenError("unknown signing key")
    try:
        signing_input, signature = token.encode("ascii").rsplit(b".", 1)
        public = MLDSA65PublicKey.from_public_bytes(base64url_decode(key["pub"].encode("ascii")))
        public.verify(base64url_decode(signature), signing_input)
    except (InvalidSignature, KeyError, ValueError) as exc:
        raise jwt.InvalidTokenError("invalid signature") from exc
    # The signature was verified above. PyJWT only validates the claims here.
    return jwt.decode(token, audience=audience, issuer=ISSUER, options={
        "verify_signature": False, "verify_exp": True, "verify_iat": True,
        "verify_nbf": True, "verify_aud": True, "verify_iss": True,
        "verify_sub": True, "verify_jti": True, "require": CLAIMS,
    })
