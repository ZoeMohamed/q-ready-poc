import os
import json
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey
from jwt.algorithms import RSAAlgorithm


def write_private(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as output:
        output.write(data)


def generate(directory):
    directory.mkdir(parents=True, exist_ok=True)
    old_key = directory / "test-rsa.pem"
    if not old_key.exists():
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        write_private(old_key, key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ))
    key = serialization.load_pem_private_key(old_key.read_bytes(), None)
    public = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    public.update(kid="test-rsa", alg="RS256", use="sig")
    with (directory / "test-rsa-public.json").open("x") as output:
        json.dump(public, output)
    write_private(directory / "test-mldsa65.seed", MLDSA65PrivateKey.generate().private_bytes_raw())


if __name__ == "__main__":
    generate(Path(os.getenv("KEY_DIR", "keys")))
