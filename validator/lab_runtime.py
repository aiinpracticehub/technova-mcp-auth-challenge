# AI in Practice Hub | https://aiinpracticehub.com
"""Black-box MCP transport for the lab validator.

HTTP status and WWW-Authenticate come from the client transport.
The reader's server is not instrumented.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client

from minter_overrides import sign_token

ROOT = Path(__file__).resolve().parents[1]
ENDPOINT = "http://127.0.0.1:8000/mcp"
PROTOCOL = "2026-07-28"
ISSUER = "https://auth.technova.local/"
AUDIENCE = ENDPOINT


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def orders_by_id() -> dict[str, dict[str, Any]]:
    rows = load_json(ROOT / "fixtures" / "orders.json")
    return {row["order_id"]: row for row in rows}


def issue_token(spec: dict[str, Any] | None, *, now: int) -> str | None:
    if spec is None:
        return None
    claims: dict[str, Any] = {
        "iss": spec.get("iss", ISSUER),
        "aud": spec.get("aud", AUDIENCE),
        "sub": spec.get("sub", "emp-100"),
        "iat": now - 3600 if spec.get("expired") else now,
        "exp": now + 3600,
        "scope": spec.get("scope", "tools.read"),
    }
    if spec.get("expired"):
        claims["exp"] = now - 60
    elif spec.get("exp") == "now":
        # Valid means now < exp, and leeway is zero. exp == now is already expired; clock skew must not extend it.
        claims["exp"] = now
    customer_id = spec.get("customer_id", "northstar")
    # null omits the claim. Every other JSON value, including "" and a list, is sent unchanged.
    if customer_id is not None:
        claims["customer_id"] = customer_id
    if spec.get("scope_as") == "int":
        claims["scope"] = 123
    omit = set(spec.get("omit") or [])
    return sign_token(claims, key=spec.get("key", "private"), alg=spec.get("alg", "RS256"), omit=omit)


@dataclass
class Exchange:
    method: str | None
    name: str | None
    order_id: Any = None
    arguments_present: bool = False
    name_mismatch: bool = False
    status_code: int | None = None
    status_line: str | None = None
    www_authenticate: str | None = None
    from_extensions: bool = False
    request_id: Any = None
    request_id_seen: bool = False
    content_type: str | None = None
    body_bytes: bytes | None = None


@dataclass
class Capture:
    exchanges: list[Exchange] = field(default_factory=list)
    _next_id: int = 1
    _pending: dict[int, Exchange] = field(default_factory=dict)

    async def on_request(self, request: httpx2.Request) -> None:
        exchange_id = self._next_id
        self._next_id += 1
        request.extensions["lab_exchange_id"] = exchange_id
        body = None
        if isinstance(request.content, (bytes, bytearray)):
            try:
                body = json.loads(request.content)
            except json.JSONDecodeError:
                body = None
        header_method = request.headers.get("mcp-method")
        header_name = request.headers.get("mcp-name")
        method = header_method
        name = None
        order_id = None
        arguments_present = False
        name_mismatch = False
        exchange_request_id = None
        exchange_request_seen = False
        if isinstance(body, dict):
            method = body.get("method") or header_method
            if "id" in body:
                exchange_request_id = body.get("id")
                exchange_request_seen = True
            params = body.get("params")
            if isinstance(params, dict):
                # Scope follows params.name. Mcp-Name may only confirm it, and cannot supply a missing body name.
                if isinstance(params.get("name"), str):
                    name = params["name"]
                arguments = params.get("arguments")
                if isinstance(arguments, dict):
                    arguments_present = True
                    if "order_id" in arguments:
                        order_id = arguments.get("order_id")
        if isinstance(header_name, str) and name is not None and header_name != name:
            name_mismatch = True
        exchange = Exchange(
            method=method,
            name=name,
            order_id=order_id,
            arguments_present=arguments_present,
            name_mismatch=name_mismatch,
            request_id=exchange_request_id,
            request_id_seen=exchange_request_seen,
        )
        self._pending[exchange_id] = exchange
        self.exchanges.append(exchange)

    async def on_response(self, response: httpx2.Response) -> None:
        exchange_id = response.request.extensions.get("lab_exchange_id")
        exchange = self._pending.get(exchange_id)
        if exchange is None:
            return
        version = response.extensions.get("http_version")
        reason = response.extensions.get("reason_phrase")
        exchange.status_code = response.status_code
        exchange.from_extensions = isinstance(version, bytes) and isinstance(reason, bytes)
        if exchange.from_extensions:
            exchange.status_line = f"{version.decode('ascii')} {response.status_code} {reason.decode('ascii')}"
        wanted = b"www-authenticate"
        values = [value.decode("latin-1") for key, value in response.headers.raw if key.lower() == wanted]
        exchange.www_authenticate = values[0] if values else None
        exchange.content_type = response.headers.get("content-type")
        # application/json is buffered here. httpx keeps those bytes, and the SDK reads the same content.
        # Any other type is left unread so the SDK handles it as it does today.
        media_type = (exchange.content_type or "").split(";", 1)[0].strip().lower()
        if exchange.method == "tools/call" and media_type == "application/json":
            exchange.body_bytes = await response.aread()


def _connection_refused(exc: BaseException, seen: set[int] | None = None) -> bool:
    """True only when the error is a refused connection, including transport wrappers."""
    if seen is None:
        seen = set()
    if id(exc) in seen:
        return False
    seen.add(id(exc))
    if isinstance(exc, BaseExceptionGroup):
        return bool(exc.exceptions) and all(_connection_refused(item, seen) for item in exc.exceptions)
    if isinstance(exc, ConnectionRefusedError):
        return True
    if isinstance(exc, OSError) and getattr(exc, "winerror", None) in {10061, 1225}:
        return True
    if isinstance(exc, OSError) and exc.errno in {61, 111, 10061}:
        return True
    text = str(exc).lower()
    if "connection refused" in text or "actively refused" in text or "refused the network connection" in text:
        return True
    if type(exc).__name__ in {"ConnectError", "ConnectionError"} or text == "all connection attempts failed":
        return any(child is not None and _connection_refused(child, seen) for child in (exc.__cause__, exc.__context__))
    return False


def call_exchange(capture: Capture, tool_name: str) -> Exchange | None:
    # After a successful uncached tools/call, the SDK appends tools/list to fetch the output schema. Grade the call.
    matches = [
        item
        for item in capture.exchanges
        if item.method == "tools/call" and (item.name in {None, tool_name}) and item.status_code is not None
    ]
    if not matches:
        return None
    named = [item for item in matches if item.name == tool_name]
    return named[-1] if named else matches[-1]


@dataclass
class CallOutcome:
    blocked: bool
    detail: str | None
    status_code: int | None
    status_line: str | None
    www_authenticate: str | None
    from_extensions: bool
    body: dict[str, Any] | None
    mcp_error: dict[str, Any] | None
    content_type: str | None = None
    raw_body: bytes | None = None
    request_id: Any = None
    request_id_seen: bool = False


def _dump_result(result: Any) -> dict[str, Any]:
    if hasattr(result, "model_dump"):
        return result.model_dump(mode="json", by_alias=True)
    return dict(result)


async def mcp_operation(token: str | None, *, tool: str | None, arguments: dict[str, Any] | None, endpoint: str) -> CallOutcome:
    capture = Capture()
    headers = {}
    if token is not None:
        headers["Authorization"] = f"Bearer {token}"
    http = httpx2.AsyncClient(
        headers=headers,
        event_hooks={"request": [capture.on_request], "response": [capture.on_response]},
        timeout=httpx2.Timeout(10.0),
    )
    entered_http = await http.__aenter__()
    client = Client(
        streamable_http_client(endpoint, http_client=entered_http, terminate_on_close=False),
        mode=PROTOCOL,
        cache=None,
    )
    body = None
    mcp_error = None
    detail = None
    blocked = False
    try:
        entered = await client.__aenter__()
        try:
            if tool is None:
                try:
                    listed = await entered.list_tools()
                except MCPError as exc:
                    # A refused list is graded on its HTTP status, as a refused call is.
                    mcp_error = {"code": exc.code, "message": exc.message}
                else:
                    body = _dump_result(listed)
            else:
                try:
                    result = await entered.call_tool(tool, arguments or {})
                except MCPError as exc:
                    mcp_error = {"code": exc.code, "message": exc.message}
                else:
                    body = _dump_result(result)
        finally:
            await client.__aexit__(None, None, None)
    except Exception as exc:
        detail = f"{type(exc).__name__}: {exc}"
        heard = any(item.status_code is not None for item in capture.exchanges)
        if not heard and _connection_refused(exc):
            blocked = True
            detail = "No server is accepting connections."
    finally:
        await http.__aexit__(None, None, None)

    selected = None
    if tool is not None:
        selected = call_exchange(capture, tool)
    elif capture.exchanges:
        selected = next((item for item in capture.exchanges if item.method == "tools/list" and item.status_code), None)
    return CallOutcome(
        blocked=blocked,
        detail=detail,
        status_code=None if selected is None else selected.status_code,
        status_line=None if selected is None else selected.status_line,
        www_authenticate=None if selected is None else selected.www_authenticate,
        from_extensions=False if selected is None else selected.from_extensions,
        body=body,
        mcp_error=mcp_error,
        content_type=None if selected is None else selected.content_type,
        raw_body=None if selected is None else selected.body_bytes,
        request_id=None if selected is None else selected.request_id,
        request_id_seen=False if selected is None else selected.request_id_seen,
    )
