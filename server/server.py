# AI in Practice Hub | https://aiinpracticehub.com
"""TechNova order server for the first checkpoint.

The server answers on this machine only. It lists two tools and reads orders
from memory. It does not check who is calling, and it never changes an order.
"""

from __future__ import annotations

import asyncio
import errno
import logging
import socket
from typing import Annotated, Any, Literal

import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent
from pydantic import BaseModel, ConfigDict, Field
from starlette.applications import Starlette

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


def order_not_found(order_id: str, reason: str) -> CallToolResult:
    """Build the only not-found response, for a missing order or a customer mismatch.

    The response text is fixed. The console line is the reason constant and the
    validated order number, and nothing else. A missing order and another
    customer's order therefore look the same to the caller.
    """
    print(f"{reason} {order_id}", flush=True)
    return _tool_error("order_not_found", f"No order {order_id} exists.")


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
        probe.bind((HOST, PORT))
    except OSError as exc:
        if _address_in_use(exc):
            print("Port 8000 is already in use.")
        else:
            print("The server could not listen on 127.0.0.1 port 8000.")
        raise SystemExit(1) from exc
    finally:
        probe.close()


def build_app() -> Starlette:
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
    # A later slice checks permission for this tool here, before it runs.
    order: dict[str, Any] | None = ORDERS.get(order_id)
    if order is None:
        return order_not_found(order_id, REASON_NO_SUCH_ORDER)  # type: ignore[return-value]
    # A later slice checks who may see this order here, after it is loaded.
    return OrderStatus.model_validate(order)


@mcp.tool(
    name="cancel_order",
    description="Cancel a TechNova order the caller is authorized to cancel.",
)
async def cancel_order(order_id: OrderId) -> CancelledOrder:
    # A later slice checks permission for this tool here, before it runs.
    # It will load the order next, and only then check who may change it.
    # The schema already checked order_id. This slice does not look it up.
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
