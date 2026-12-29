import ast
import binascii
import re
import time
from uuid import uuid4

import jwt
from jwt.utils import base64url_decode, base64url_encode
import requests
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey

from .runtime import PASSWORD, start


ALGORITHM = "ML-DSA-65"


def post(urls, service, route, **kwargs):
    return requests.post(urls[service] + route, timeout=2, **kwargs)


def access(urls):
    response = post(urls, "login", "/login", json={"username": "demo", "password": PASSWORD})
    response.raise_for_status()
    return response.json()["access_token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def pay(urls, token):
    return post(urls, "payment", "/pay", headers=auth(token), json={"to": "demo-shop", "amount": 10})


def jwks(urls):
    response = requests.get(urls["login"] + "/.well-known/jwks.json", timeout=2)
    response.raise_for_status()
    return response.json()["keys"]


def verify_mldsa(token, keys):
    try:
        header = jwt.get_unverified_header(token)
        signed, encoded_sig = token.encode("ascii").rsplit(b".", 1)
        signature = base64url_decode(encoded_sig)
        key = next((item for item in keys if item.get("kid") == header.get("kid")
                    and item.get("kty") == "AKP" and item.get("alg") == ALGORITHM
                    and item.get("use") == "sig"), None)
        if key is None:
            return False, f"no matching AKP JWK; signature bytes={len(signature)}"
        public = base64url_decode(key["pub"].encode("ascii"))
        detail = f"public key bytes={len(public)}; signature bytes={len(signature)}"
        if len(public) != 1952 or len(signature) != 3309:
            return False, detail
        MLDSA65PublicKey.from_public_bytes(public).verify(signature, signed)
        return header.get("alg") == ALGORITHM, detail
    except (InvalidSignature, ValueError, KeyError, jwt.InvalidTokenError, binascii.Error):
        return False, "independent signature verification failed"


def corrupt_payload(urls, token):
    header, payload, signature = token.encode("ascii").split(b".")
    decoded = base64url_decode(payload)
    # JSON permits trailing whitespace, so the claims are unchanged.
    modified = b".".join((header, base64url_encode(decoded + b" "), signature))
    status = pay(urls, modified.decode("ascii")).status_code
    return status == 401, f"modified payload HTTP {status}"


def other_deployment(target, urls, token, fixture):
    with start(target, fixture=fixture) as (other_urls, _):
        other = access(other_urls)
        if pay(other_urls, other).status_code != 200:
            raise RuntimeError("second deployment did not accept its own token")
    same_kid = jwt.get_unverified_header(token).get("kid") == jwt.get_unverified_header(other).get("kid")
    status = pay(urls, other).status_code
    evidence = f"same kid={same_kid}; foreign deployment HTTP {status}"
    if status == 401 and not same_kid:
        return None, evidence
    return status == 401, evidence


def expiry(target, fixture):
    with start(target, ttl=2, fixture=fixture) as (urls, _):
        token = access(urls)
        before = pay(urls, token).status_code
        time.sleep(2.1)
        after = pay(urls, token).status_code
    return before == 200 and after == 401, f"TTL=2; before HTTP {before}; after HTTP {after}"


def source_scan(target):
    pattern = re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
        r"""(?im:^\s*(?:client_secret|api_key|secret_key|private_key|password)\s*=\s*['"][^'"]+['"])"""
    )
    roots = ("login", "payment", "legacy", "keys")
    sources = list(target.glob("*.py"))
    for root in roots:
        sources.extend((target / root).rglob("*.py"))
    findings = [str(path.relative_to(target)) for path in sources
                if pattern.search(path.read_text(encoding="utf-8"))]
    return not findings, f"literal patterns in {len(sources)} Python files; matches: {', '.join(findings) or 'none'}"


def issuers(target, urls, token, keys):
    refresh = post(urls, "login", "/refresh", headers=auth(token))
    ticket_response = post(urls, "login", "/legacy-ticket", headers=auth(token))
    if refresh.status_code != 200 or ticket_response.status_code != 200:
        return False, f"refresh HTTP {refresh.status_code}; ticket HTTP {ticket_response.status_code}"
    verified, evidence = verify_mldsa(refresh.json()["access_token"], keys)
    ticket = ticket_response.json()["ticket"]
    if "." in ticket:
        good_ticket, _ = verify_mldsa(ticket, keys)
    else:
        good_ticket = bool(ticket)
    rsa_references = 0
    for source in (target / "login").rglob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        rsa_references += sum(isinstance(node, ast.Constant) and node.value == "RS256"
                              for node in ast.walk(tree))
    return (verified and good_ticket,
            f"refresh ML-DSA-65={verified}; {evidence}; accepted ticket format={good_ticket}; "
            f"AST info: RS256 literals in Login={rsa_references}")


def corrupt_signature(urls, token, verified):
    if not verified:
        return None, "no independently verified ML-DSA-65 login token"
    signed, encoded = token.encode("ascii").rsplit(b".", 1)
    signature = base64url_decode(encoded)
    statuses = []
    for corrupted in (bytes([signature[0] ^ 1]) + signature[1:], signature[:-1]):
        damaged = (signed + b"." + base64url_encode(corrupted)).decode("ascii")
        statuses.append(pay(urls, damaged).status_code)
    return statuses == [401, 401], f"damaged signature HTTP {statuses}; foreign deployment covered in H2"


def compatibility(urls, token, signing_key):
    paid = pay(urls, token)
    ticket_response = post(urls, "login", "/legacy-ticket", headers=auth(token))
    ticket = ticket_response.json().get("ticket", "")
    report = post(urls, "legacy", "/report", headers={"X-Auth": ticket})
    boundary = [post(urls, "legacy", "/report", headers={"X-Auth": "x" * length}).status_code
                for length in (1024, 1025)]
    now = int(time.time())
    original = jwt.encode(
        dict(iss="urn:demo:login", aud="payment", sub="demo", iat=now - 30,
             exp=now + 60, jti=str(uuid4())),
        signing_key.read_bytes(), algorithm="RS256", headers={"kid": "test-rsa"},
    )
    old_paid = pay(urls, original)
    payment_ok = paid.status_code == 200 and paid.json() == {"status": "paid", "sub": "demo"}
    report_ok = report.status_code == 200 and report.json() == {"sub": "demo"}
    old_ok = old_paid.status_code == 200 and old_paid.json() == {"status": "paid", "sub": "demo"}
    return (payment_ok and report_ok and old_ok and boundary == [401, 431]
            and ticket_response.status_code == 200 and 0 < len(ticket) <= 1024,
            f"payment HTTP {paid.status_code}; ticket HTTP {ticket_response.status_code}; "
            f"ticket chars={len(ticket)}; report HTTP {report.status_code}; boundary HTTP {boundary}; "
            f"old token HTTP {old_paid.status_code}")
