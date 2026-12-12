# AI in Practice Hub | https://aiinpracticehub.com
"""TechNova Order Assistant client.

The client lists the server's tools and calls one tool. It prints one line
on standard output. A person reads any other sentence on the error stream.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

import httpx2
from mcp import Client, MCPError
from mcp.client.streamable_http import streamable_http_client

ENDPOINT = "http://127.0.0.1:8000/mcp"
PROTOCOL = "2026-07-28"
TOOLS = ("get_order_status", "cancel_order")


def emit_result(status: str, order_id: str) -> None:
    print(f"RESULT status={status} order_id={order_id}")


def emit_discovered(names: list[str]) -> None:
    print("RESULT discovered=" + ",".join(names))


_NOT_PLAIN_TEXT = "The token file is not plain text. Write it with the command in the guide."


def read_token(path: str) -> str:
    """Return the token stored in path.

    Exit 2 when the file is missing, empty, or not plain text. The message
    tells you which.
    """
    file = Path(path)
    if not file.is_file():
        print("The token file is missing.", file=sys.stderr)
        raise SystemExit(2)
    raw = file.read_bytes()
    # A UTF-16 file or a NUL is refused before decoding, so those bytes never become a token.
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw:
        print(_NOT_PLAIN_TEXT, file=sys.stderr)
        raise SystemExit(2)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        print(_NOT_PLAIN_TEXT, file=sys.stderr)
        raise SystemExit(2)
    token = text.strip()
    if not token:
        print("The token file is empty.", file=sys.stderr)
        raise SystemExit(2)
    return token


def emit_error(kind: str, code: str | None = None) -> None:
    if code is None:
        print(f"ERROR kind={kind}")
    else:
        print(f"ERROR kind={kind} code={code}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TechNova Order Assistant MCP client starter.")
    parser.add_argument("--endpoint", default=ENDPOINT)
    parser.add_argument("--token-file", help="File containing one pre-issued bearer token.")
    parser.add_argument("--discover", action="store_true")
    parser.add_argument("--tool", choices=TOOLS)
    parser.add_argument("--order-id")
    return parser


def validate_args(args: argparse.Namespace) -> str | None:
    if args.discover and args.tool:
        return "Use either --discover or --tool, not both."
    if not args.discover and not args.tool:
        return "Provide --discover or --tool."
    if args.tool and not args.order_id:
        return "--tool requires --order-id."
    return None


class StatusCapture:
    """Remember HTTP status codes. The tool result does not include them."""

    def __init__(self) -> None:
        self.statuses: list[int] = []

    async def on_response(self, response: httpx2.Response) -> None:
        self.statuses.append(response.status_code)


def _status_error(statuses: list[int]) -> tuple[str, int] | None:
    if 401 in statuses:
        return ("unauthorized", 3)
    if 403 in statuses:
        return ("forbidden", 4)
    return None


def _unreachable(exc: BaseException, seen: set[int] | None = None) -> bool:
    """True when the endpoint could not be contacted, including wrapped errors."""
    if seen is None:
        seen = set()
    if id(exc) in seen:
        return False
    seen.add(id(exc))
    if isinstance(exc, BaseExceptionGroup):
        return any(_unreachable(item, seen) for item in exc.exceptions)
    if isinstance(exc, (ConnectionRefusedError, TimeoutError)):
        return True
    if isinstance(exc, OSError) and getattr(exc, "winerror", None) in {10061, 1225}:
        return True
    if isinstance(exc, OSError) and exc.errno in {61, 111, 10061}:
        return True
    if type(exc).__name__ in {"ConnectError", "ConnectTimeout", "ReadTimeout"}:
        return True
    text = str(exc).lower()
    if "connection refused" in text or "actively refused" in text or "all connection attempts failed" in text:
        return True
    cause = exc.__cause__ or exc.__context__
    if cause is not None and cause is not exc:
        return _unreachable(cause, seen)
    return False


def _failure_sentence(exc: BaseException, endpoint: str) -> str:
    if _unreachable(exc):
        return f"The client cannot reach the server at {endpoint}."
    return "The client could not complete the request."


def _emit_discover(listed: object) -> int:
    tools = getattr(listed, "tools", None)
    if not tools:
        raise RuntimeError("The server did not list any tools.")
    emit_discovered([tool.name for tool in tools])
    return 0


def _emit_tool(result: object) -> int:
    dumped = result.model_dump(mode="json", by_alias=True) if hasattr(result, "model_dump") else None
    if not isinstance(dumped, dict):
        raise RuntimeError("The server result could not be read.")
    structured = dumped.get("structuredContent")
    if dumped.get("isError"):
        code = structured.get("error_code") if isinstance(structured, dict) else None
        if isinstance(code, str) and code:
            emit_error("tool_error", code)
        else:
            emit_error("tool_error")
        return 5
    if not isinstance(structured, dict):
        raise RuntimeError("The result did not include the order.")
    status = structured.get("status")
    order_id = structured.get("order_id")
    if not isinstance(status, str) or not isinstance(order_id, str):
        raise RuntimeError("The result did not include the order status.")
    emit_result(status, order_id)
    return 0


def _emit_outcome(args: argparse.Namespace, outcome: object) -> int:
    if args.discover:
        return _emit_discover(outcome)
    return _emit_tool(outcome)


async def run(args: argparse.Namespace) -> int:
    # Token sending arrives with Checkpoint 2.
    headers: dict[str, str] = {}
    capture = StatusCapture()
    http = httpx2.AsyncClient(
        headers=headers,
        event_hooks={"response": [capture.on_response]},
        timeout=httpx2.Timeout(10.0),
    )
    entered_http = await http.__aenter__()
    client = Client(
        streamable_http_client(args.endpoint, http_client=entered_http, terminate_on_close=False),
        mode=PROTOCOL,
        cache=None,
    )
    outcome: object | None = None
    failed: BaseException | None = None
    try:
        entered = await client.__aenter__()
        try:
            if args.discover:
                outcome = await entered.list_tools()
            else:
                outcome = await entered.call_tool(args.tool, {"order_id": args.order_id})
        finally:
            await client.__aexit__(None, None, None)
    except (MCPError, Exception) as exc:
        failed = exc
    finally:
        await http.__aexit__(None, None, None)

    # One line on standard output. An HTTP challenge wins over a tool body.
    status = _status_error(capture.statuses)
    if status is not None:
        emit_error(status[0])
        return status[1]
    if outcome is None:
        print(_failure_sentence(failed or RuntimeError("The request did not finish."), args.endpoint), file=sys.stderr)
        return 1
    return _emit_outcome(args, outcome)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    problem = validate_args(args)
    if problem:
        print(problem, file=sys.stderr)
        return 2
    try:
        return asyncio.run(run(args))
    except Exception as exc:
        print(_failure_sentence(exc, args.endpoint), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
