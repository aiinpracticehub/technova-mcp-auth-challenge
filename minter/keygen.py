# AI in Practice Hub | https://aiinpracticehub.com
"""Create the lab's RS256 test key pair and the separate rogue key pair.

PUBLICLY KNOWN LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

LABEL = "PUBLICLY KNOWN LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION."
ROOT = Path(__file__).resolve().parents[1]
KEY_DIR = Path(__file__).resolve().parent / "keys"
PRIVATE_PATH = KEY_DIR / "private_key.pem"
ROGUE_PATH = KEY_DIR / "rogue_private_key.pem"
PUBLIC_PATH = ROOT / "contract" / "public_key.pem"
# The resource server receives this public key only. Signing keys stay in minter/keys.
LABEL_PATH = KEY_DIR / "LABEL.txt"


def _private_pem() -> bytes:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )


def _public_pem(private_pem: bytes) -> bytes:
    key = serialization.load_pem_private_key(private_pem, password=None)
    return key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )


def generate(*, force: bool = False) -> str:
    """Write keys once. Returns 'created' or 'present'."""
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_PATH.parent.mkdir(parents=True, exist_ok=True)
    LABEL_PATH.write_text(LABEL + "\n", encoding="utf-8")
    if not force and PRIVATE_PATH.exists() and ROGUE_PATH.exists() and PUBLIC_PATH.exists():
        return "present"
    private = _private_pem()
    PRIVATE_PATH.write_bytes(private)
    ROGUE_PATH.write_bytes(_private_pem())
    PUBLIC_PATH.write_bytes(_public_pem(private))
    return "created"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate localhost-only RS256 test keys.")
    parser.add_argument("--force", action="store_true", help="Replace keys that already exist.")
    args = parser.parse_args(argv)
    status = generate(force=args.force)
    print(LABEL, file=sys.stderr)
    print(f"keys={status}", file=sys.stderr)
    print(f"private={PRIVATE_PATH}", file=sys.stderr)
    print(f"rogue={ROGUE_PATH}", file=sys.stderr)
    print(f"public={PUBLIC_PATH}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
