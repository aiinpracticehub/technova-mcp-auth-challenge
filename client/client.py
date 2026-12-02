# AI in Practice Hub | https://aiinpracticehub.com
"""TechNova Order Assistant client starter.

The MCP session, bearer header, discovery, tool call, and result mapping
are left for the reader. This file does not implement them.
"""

from __future__ import annotations

import argparse
import sys

ENDPOINT = "http://127.0.0.1:8000/mcp"
TOOLS = ("get_order_status", "cancel_order")


def emit_result(status: str, order_id: str) -> None:
    print(f"RESULT status={status} order_id={order_id}")


def emit_discovered(names: list[str]) -> None:
    print("RESULT discovered=" + ",".join(names))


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


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    problem = validate_args(args)
    if problem:
        print(problem, file=sys.stderr)
        return 2

    # TODO: Open a stateless Streamable HTTP session to args.endpoint
    # for MCP revision 2026-07-28. Do not mint a token in this program.
    # TODO: When --token-file is present, read it and send that bearer
    # token on every MCP request. When it is absent, call without a token.
    # TODO: --discover lists tools and prints one RESULT discovered= line.
    # TODO: --tool calls get_order_status or cancel_order with order_id.
    # TODO: Map HTTP 401 to exit 3, HTTP 403 to exit 4, a tool error to
    # exit 5, success to exit 0, and any other failure to exit 1.
    # Use emit_result, emit_discovered, and emit_error for the one stdout line.
    print("Client MCP calls are not implemented yet. Complete the TODOs in client/client.py.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
