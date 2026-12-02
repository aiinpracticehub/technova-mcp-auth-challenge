# AI in Practice Hub | https://aiinpracticehub.com
"""Sign RS256 test tokens for the TechNova authorization lab.

The CLI is a thin wrapper around sign_token. Keys are read only from minter/keys.
PUBLICLY KNOWN LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import jwt

ISSUER = "https://auth.technova.local/"
AUDIENCE = "http://127.0.0.1:8000/mcp"
KEY_DIR = Path(__file__).resolve().parent / "keys"
_KEY_FILES = {"private": KEY_DIR / "private_key.pem", "rogue": KEY_DIR / "rogue_private_key.pem"}


def sign_token(
    claims: dict,
    *,
    key: str = "private",
    alg: str = "RS256",
    omit: set[str] | frozenset[str] = frozenset(),
) -> str:
    """Sign a test JWT. key is 'private' or 'rogue'. alg is 'RS256' or 'none'."""
    if key not in _KEY_FILES:
        raise ValueError("key must be 'private' or 'rogue'")
    if alg not in {"RS256", "none"}:
        raise ValueError("alg must be 'RS256' or 'none'")
    payload = {name: value for name, value in claims.items() if name not in set(omit)}
    if alg == "none":
        # The resource server accepts RS256 only. alg none exists so a test can prove that token is rejected.
        return jwt.encode(payload, None, algorithm="none")
    pem = _KEY_FILES[key].read_bytes()
    return jwt.encode(payload, pem, algorithm="RS256")


def _cli_claims(args: argparse.Namespace, now: int) -> dict:
    exp = now - 60 if args.expired else now + 3600
    iat = now - 3600 if args.expired else now
    return {
        "iss": args.iss,
        "aud": args.aud,
        "sub": args.sub,
        "iat": iat,
        "exp": exp,
        "scope": args.scope,
        "region": args.region,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mint one localhost-only TechNova test token.")
    parser.add_argument("--sub", default="emp-100")
    parser.add_argument("--scope", default="tools.read")
    parser.add_argument("--region", default="west")
    parser.add_argument("--aud", default=AUDIENCE)
    parser.add_argument("--iss", default=ISSUER)
    parser.add_argument("--expired", action="store_true")
    parser.add_argument("--rogue", action="store_true")
    parser.add_argument("--alg", choices=["RS256", "none"], default="RS256")
    args = parser.parse_args(argv)
    token = sign_token(
        _cli_claims(args, int(time.time())),
        key="rogue" if args.rogue else "private",
        alg=args.alg,
    )
    print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
