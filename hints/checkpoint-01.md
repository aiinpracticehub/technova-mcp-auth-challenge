# Checkpoint 1: connect and call

Attempt the checkpoint before these hints. They do not replace the contract.

## Hint 1: conceptual nudge

The first server only has to speak stateless Streamable HTTP and expose two tools. Authentication is the next checkpoint. One successful read of a known order is enough. `cancel_order` returns `cancellation_not_enabled`. It does not load an order, and it does not change one.

## Hint 2: where to investigate

Look at `contract/tool-schemas.json` for the tool names and the `order_id` argument, and at `fixtures/orders.json` for the record a successful read returns. The protocol section of `CONTRACT.md` says there is no initialize session.

## Hint 3: implementation technique

Serve one HTTP endpoint at `http://127.0.0.1:8000/mcp`. Register `get_order_status` and `cancel_order` with the published schemas. For this checkpoint, `get_order_status` can return the matching in-memory order. Keep the fixture file unchanged.
