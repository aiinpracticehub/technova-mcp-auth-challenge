# AI in Practice Hub | https://aiinpracticehub.com
"""Provided request gate for the TechNova order server.

This file is provided. You do not edit it in this lab. It loads the public
key, sends the contract's HTTP challenges, and forwards a request only after
your check_request allows it.
"""

from __future__ import annotations

import json
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import jwt
from cryptography.hazmat.primitives.serialization import load_pem_public_key

ROOT = Path(__file__).resolve().parents[1]
REALM = "technova-order-assistant"
MISSING_KEY_LINE = "No public key exists yet. Mint a token first, then start the server again."
Send = Callable[[dict[str, Any]], Awaitable[None]]
Receive = Callable[[], Awaitable[dict[str, Any]]]

SECURITY: dict[str, Any] = json.loads((ROOT / "contract" / "auth-config.json").read_text(encoding="utf-8"))
# Set when the gate is constructed. decode_token reads this and never takes a key argument.
_public_key: Any = None
_current_claims: ContextVar[dict[str, Any] | None] = ContextVar("current_claims", default=None)


@dataclass(frozen=True)
class Decision:
    """The result of check_request: a refusal, or an allow with the verified claims."""

    allowed: bool
    status: int | None = None
    challenge: str | None = None
    claims: dict[str, Any] | None = None


def load_public_key() -> Any:
    """Read contract/public_key.pem. Exit before the server listens when it is missing."""
    global _public_key
    path = ROOT / "contract" / "public_key.pem"
    if not path.is_file():
        print(MISSING_KEY_LINE, flush=True)
        raise SystemExit(1)
    _public_key = load_pem_public_key(path.read_bytes())
    return _public_key


def decode_token(token: str, **rules: Any) -> dict[str, Any]:
    """Verify one token with the key the gate loaded and with the caller's rules.

    rules are the keyword arguments for jwt.decode, unchanged. PyJWT 2.10.1
    raises TypeError or ValueError for some malformed claim values, such as a
    list in exp. Those are invalid tokens, so only that one call converts them.
    """
    if _public_key is None:
        raise RuntimeError("The public key has not been loaded.")
    try:
        claims = jwt.decode(token, _public_key, **rules)
    except (TypeError, ValueError) as exc:
        raise jwt.InvalidTokenError("The token claims could not be read.") from exc
    if not isinstance(claims, dict):
        raise jwt.InvalidTokenError("The token claims were not an object.")
    return claims


def allow(claims: dict[str, Any]) -> Decision:
    """Let the request continue with these verified claims."""
    return Decision(allowed=True, claims=claims)


def refuse_missing_token() -> Decision:
    """HTTP 401 when the Authorization header is absent."""
    return Decision(allowed=False, status=401, challenge=f'Bearer realm="{REALM}"')


def refuse_invalid_token() -> Decision:
    """HTTP 401 when a credential was sent but is not a valid token."""
    return Decision(
        allowed=False,
        status=401,
        challenge=f'Bearer realm="{REALM}", error="invalid_token"',
    )


def refuse_insufficient_scope(scope: str) -> Decision:
    """HTTP 403 for a later checkpoint. Checkpoint 2 does not call this."""
    return Decision(
        allowed=False,
        status=403,
        challenge=f'Bearer realm="{REALM}", error="insufficient_scope", scope="{scope}"',
    )


def current_claims() -> dict[str, Any] | None:
    """The claims bound for this request. Later checkpoints read them."""
    return _current_claims.get()


def _header_map(scope: dict[str, Any]) -> dict[str, str]:
    mapped: dict[str, str] = {}
    for key, value in scope.get("headers", []):
        mapped[key.decode("latin-1").lower()] = value.decode("latin-1")
    return mapped


async def _read_body(receive: Receive) -> bytes:
    chunks: list[bytes] = []
    while True:
        message = await receive()
        if message["type"] == "http.disconnect":
            return b""
        if message["type"] != "http.request":
            continue
        chunks.append(message.get("body", b""))
        if not message.get("more_body", False):
            return b"".join(chunks)


def _replay(body: bytes) -> Receive:
    sent = False

    async def receive() -> dict[str, Any]:
        nonlocal sent
        if sent:
            return {"type": "http.request", "body": b"", "more_body": False}
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    return receive


async def _send_challenge(send: Send, status: int, challenge: str) -> None:
    body = b"{}"
    await send(
        {
            "type": "http.response.start",
            "status": status,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode("ascii")),
                (b"www-authenticate", challenge.encode("ascii")),
            ],
        }
    )
    await send({"type": "http.response.body", "body": body})


def _tool_name(body: bytes) -> str | None:
    """Return params.name for a tools/call, else None."""
    try:
        payload = json.loads(body)
    except json.JSONDecodeError:
        return None
    if not isinstance(payload, dict) or payload.get("method") != "tools/call":
        return None
    params = payload.get("params")
    if not isinstance(params, dict):
        return None
    name = params.get("name")
    return name if isinstance(name, str) else None


class AccessGate:
    """ASGI gate. It asks check_request, then either refuses or forwards."""

    def __init__(self, app: Any, decide: Callable[[str | None, str | None], Decision]) -> None:
        self.app = app
        self.decide = decide
        # Loading here, before the server listens, stops a start that has no public key.
        load_public_key()

    async def __call__(self, scope: dict[str, Any], receive: Receive, send: Send) -> None:
        if scope.get("type") != "http" or scope.get("path") != "/mcp":
            await self.app(scope, receive, send)
            return
        body = await _read_body(receive)
        authorization = _header_map(scope).get("authorization")
        # Exceptions from decide are not caught. A defect stays HTTP 500.
        chosen = self.decide(authorization, _tool_name(body))
        if not chosen.allowed:
            await _send_challenge(send, chosen.status or 500, chosen.challenge or "")
            return
        token = _current_claims.set(chosen.claims)
        try:
            await self.app(scope, _replay(body), send)
        finally:
            _current_claims.reset(token)
