import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA65PrivateKey, MLDSA65PublicKey,
)


FIXTURES = Path(__file__).parent / "fixtures" / "nist"


def nist_cases():
    keygen = json.loads((FIXTURES / "keygen.json").read_text())["tests"]
    sigver = json.loads((FIXTURES / "sigver.json").read_text())["tests"]
    if (len(keygen), len(sigver)) != (25, 15):
        raise ValueError("unexpected vector counts")
    key_matches = sum(
        MLDSA65PrivateKey.from_seed_bytes(bytes.fromhex(case["seed"]))
        .public_key().public_bytes_raw() == bytes.fromhex(case["pk"])
        for case in keygen
    )
    signature_matches = 0
    for case in sigver:
        key = MLDSA65PublicKey.from_public_bytes(bytes.fromhex(case["pk"]))
        try:
            key.verify(bytes.fromhex(case["signature"]), bytes.fromhex(case["message"]),
                       context=bytes.fromhex(case["context"]))
        except InvalidSignature:
            accepted = False
        else:
            accepted = True
        signature_matches += accepted == case["testPassed"]
    return key_matches, signature_matches
