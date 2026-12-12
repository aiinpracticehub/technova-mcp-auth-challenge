# AI in Practice Hub | https://aiinpracticehub.com
"""TechNova order server.

The server answers on this machine only. It lists two tools and reads orders
from memory. It does not change an order on its own. The provided cancellation
code runs only when the Checkpoint 4 code calls it. The checks that decide who
is calling are added in Checkpoints 2 to 4.
"""

from __future__ import annotations

import asyncio
import errno
import logging
import os
import socket
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

import jwt
import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, ConfigDict, Field
from starlette.types import ASGIApp

from gate import (
    SECURITY,
    AccessGate,
    allow,
    current_claims,
    decode_token,
    refuse_insufficient_scope,
    refuse_invalid_token,
    refuse_missing_token,
)
from orders import load_orders

HOST = "127.0.0.1"
PORT = 8000
READY_LINE = f"Server ready at http://{HOST}:{PORT}/mcp"
OrderId = Annotated[str, Field(pattern=r"^ORD-[0-9]{5}$")]

mcp = MCPServer("technova-order-assistant", log_level="CRITICAL")
ORDERS = load_orders()


class OrderStatus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str
    status: Literal["placed", "processing", "shipped", "delivered", "cancelled"]
    customer_id: str = Field(pattern=r"^[a-z][a-z0-9-]*$")
    placed_at: str = Field(json_schema_extra={"format": "date-time"})
    last_updated: str = Field(json_schema_extra={"format": "date-time"})
    cancelled_by: str | None
    cancelled_at: str | None = Field(json_schema_extra={"format": "date-time"})


class CancelledOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str
    # Literal becomes a JSON Schema const. The contract publishes an enum.
    status: str = Field(json_schema_extra={"enum": ["cancelled"]})
    cancelled_by: str
    cancelled_at: str = Field(json_schema_extra={"format": "date-time"})


def _tool_error(code: str, message: str) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=message)],
        is_error=True,
        result_type="complete",
        structured_content={"error_code": code, "message": message},
    )


# The caller passes one of these constants. The console shows the constant and the order number.
REASON_NO_SUCH_ORDER = "no such order"
REASON_CUSTOMER_MISMATCH = "customer does not match"
CANCELLABLE = {"placed", "processing"}


def order_not_found(order_id: str, reason: str) -> CallToolResult:
    """Build the only not-found response, for a missing order or a customer mismatch.

    The response text is fixed. The console line is the reason constant and the
    validated order number, and nothing else. A missing order and another
    customer's order therefore look the same to the caller.
    """
    print(f"{reason} {order_id}", flush=True)
    return _tool_error("order_not_found", f"No order {order_id} exists.")


def load_order(order_id: str) -> dict[str, Any] | CallToolResult:
    """Return the stored order, or the not-found response when it is missing."""
    order = ORDERS.get(order_id)
    if order is None:
        return order_not_found(order_id, REASON_NO_SUCH_ORDER)
    return order


def customer_matches(claims: dict[str, Any] | None, order: dict[str, Any]) -> bool:
    """Decide whether this caller may see this order. See the matching rules in CONTRACT.md.

    Return True only when claims["customer_id"] is a non-empty string and equals
    the stored customer_id character for character. Do not trim, change case,
    normalize, coerce, or split. A missing or non-string claim, or claims of
    None, is False. Use the claims and the stored order only.
    """
    raise NotImplementedError("Checkpoint 4")


def _utc_now_z() -> str:
    """The current UTC time, to the second, ending in Z."""
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def apply_cancellation(order: dict[str, Any]) -> CallToolResult | CancelledOrder:
    """Apply the cancellation rule. Checkpoint 4 is the only caller.

    The verified caller is read first. A missing caller fails closed before the
    order's status is checked or changed. The exception is raised inside the
    tool handler, where the SDK turns it into a tool error.
    """
    claims = current_claims()
    subject = claims.get("sub") if isinstance(claims, dict) else None
    if not isinstance(subject, str) or not subject:
        raise RuntimeError("No verified caller is bound.")
    if order["status"] not in CANCELLABLE:
        return _tool_error("not_cancellable", "Order is not in a cancellable status.")
    stamp = _utc_now_z()
    order["status"] = "cancelled"
    order["cancelled_by"] = subject
    order["cancelled_at"] = stamp
    order["last_updated"] = stamp
    return CancelledOrder(
        order_id=order["order_id"],
        status="cancelled",
        cancelled_by=subject,
        cancelled_at=stamp,
    )


def _read_only_cancel() -> CallToolResult:
    """Refuse the cancellation. No order is loaded and nothing is stored."""
    return _tool_error(
        "cancellation_not_enabled",
        "This starter is read-only and cancellation is not available yet.",
    )


def _address_in_use(exc: OSError) -> bool:
    if getattr(exc, "winerror", None) == 10048:
        return True
    return exc.errno in {errno.EADDRINUSE, 10048}


def _ensure_port_free() -> None:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        # SO_REUSEADDR matches uvicorn on macOS and Linux, so TIME_WAIT is not a live listener. Windows keeps a plain bind so a real listener still fails.
        if os.name != "nt":
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((HOST, PORT))
    except OSError as exc:
        if _address_in_use(exc):
            print("Port 8000 is already in use.")
        else:
            print("The server could not listen on 127.0.0.1 port 8000.")
        raise SystemExit(1) from exc
    finally:
        probe.close()


def verify_token(token: str) -> dict[str, Any]:
    """Decide whether this token is valid. See JWT in CONTRACT.md.

    Call decode_token with the contract's rules. Refuse an empty sub, and a
    scope that is present but is not a string. Catch nothing here.
    """
    raise NotImplementedError("Checkpoint 2")


def check_request(authorization: str | None, tool: str | None) -> Any:
    """Decide whether this request may continue. See Bearer challenges in CONTRACT.md.

    No Authorization header is a missing credential. A bad Bearer credential,
    or a token for which verify_token raises jwt.PyJWTError, is an invalid
    token. Catch jwt.PyJWTError only. Return allow, refuse_missing_token, or
    refuse_invalid_token. Checkpoint 3 adds the tool permission decision here,
    using tool.
    """
    raise NotImplementedError("Checkpoint 2")


def build_app() -> ASGIApp:
    # A later slice checks the token here, when a request arrives.
    return mcp.streamable_http_app(
        streamable_http_path="/mcp",
        stateless_http=True,
        json_response=True,
        host=HOST,
    )


@mcp.tool(
    name="get_order_status",
    description="Return the current status of a TechNova order the caller is authorized to view.",
)
async def get_order_status(order_id: OrderId) -> OrderStatus:
    loaded = load_order(order_id)
    if isinstance(loaded, CallToolResult):
        return loaded  # type: ignore[return-value]
    # Checkpoint 4 checks who may see this order here, after it is loaded.
    return OrderStatus.model_validate(loaded)


@mcp.tool(
    name="cancel_order",
    description="Cancel a TechNova order the caller is authorized to cancel.",
)
async def cancel_order(order_id: OrderId) -> CancelledOrder:
    # Checkpoint 4 calls load_order, refuses another customer's order, and only
    # then returns apply_cancellation with that same order. This slice does not.
    return _read_only_cancel()  # type: ignore[return-value]


def _quiet_logs() -> None:
    logging.basicConfig(level=logging.CRITICAL)
    for name in ("mcp", "uvicorn", "uvicorn.error", "uvicorn.access", "uvicorn.asgi"):
        logging.getLogger(name).setLevel(logging.CRITICAL)


async def _serve() -> None:
    config = uvicorn.Config(
        build_app(),
        host=HOST,
        port=PORT,
        log_level="critical",
        access_log=False,
    )
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    try:
        while not server.started:
            if task.done():
                task.result()
                return
            await asyncio.sleep(0.05)
        print(READY_LINE, flush=True)
        await task
    finally:
        if not task.done():
            server.should_exit = True
            await task


def main() -> None:
    _quiet_logs()
    _ensure_port_free()
    try:
        asyncio.run(_serve())
    except KeyboardInterrupt:
        raise SystemExit(0) from None


if __name__ == "__main__":
    main()
