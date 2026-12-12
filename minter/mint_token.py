# AI in Practice Hub | https://aiinpracticehub.com
"""Sign RS256 test tokens for the TechNova authorization lab.

The command-line program mints one valid localhost token.
The validator calls sign_token for its fixed checks.
The first call creates a localhost-only key on this machine.
That key is not part of the repository and is unsuitable for production.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

ISSUER = "https://auth.technova.local/"
AUDIENCE = "http://127.0.0.1:8000/mcp"
KEY_DIR = Path(__file__).resolve().parent / "keys"
PUBLIC_PATH = Path(__file__).resolve().parents[1] / "contract" / "public_key.pem"
_KEY_FILES = {"private": KEY_DIR / "private_key.pem", "rogue": KEY_DIR / "rogue_private_key.pem"}
_LABEL = "LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.\n"


def _generate_private_pem() -> bytes:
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


def ensure_local_keys() -> None:
    """Create the localhost test keys once. Never replace a key that already exists."""
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_PATH.parent.mkdir(parents=True, exist_ok=True)
    label_path = KEY_DIR / "LABEL.txt"
    if not label_path.exists():
        label_path.write_text(_LABEL, encoding="utf-8")
    present = [path.exists() for path in (*_KEY_FILES.values(), PUBLIC_PATH)]
    if all(present):
        return
    if any(present):
        raise RuntimeError(
            "The localhost test key files are incomplete. "
            "Remove the partial key files and run the minter again."
        )
    private = _generate_private_pem()
    _KEY_FILES["private"].write_bytes(private)
    _KEY_FILES["rogue"].write_bytes(_generate_private_pem())
    PUBLIC_PATH.write_bytes(_public_pem(private))


def sign_token(
    claims: dict,
    *,
    key: str = "private",
    alg: str = "RS256",
    omit: set[str] | frozenset[str] = frozenset(),
) -> str:
    """Sign one test JWT for the validator's fixed cases."""
    if key not in _KEY_FILES:
        raise ValueError("key must be 'private' or 'rogue'")
    if alg not in {"RS256", "none"}:
        raise ValueError("alg must be 'RS256' or 'none'")
    payload = {name: value for name, value in claims.items() if name not in set(omit)}
    if alg == "none":
        # The resource server accepts RS256 only. The validator uses this form to prove rejection.
        return jwt.encode(payload, None, algorithm="none")
    ensure_local_keys()
    pem = _KEY_FILES[key].read_bytes()
    return jwt.encode(payload, pem, algorithm="RS256")


def _cli_claims(args: argparse.Namespace, now: int) -> dict:
    return {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": args.sub,
        "iat": now,
        "exp": now + 3600,
        "scope": args.scope,
        "customer_id": args.customer_id,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mint one localhost-only TechNova test token.")
    parser.add_argument("--sub", default="emp-100")
    parser.add_argument("--scope", default="tools.read")
    parser.add_argument("--customer-id", default="northstar")
    args = parser.parse_args(argv)
    token = sign_token(_cli_claims(args, int(time.time())))
    print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
