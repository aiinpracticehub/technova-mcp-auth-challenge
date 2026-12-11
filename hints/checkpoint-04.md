# Checkpoint 4: customer and cancellation rules

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

Having the right tool scope still limits the caller to one customer. A cancellation is a second decision, based on the order's status, and a refusal must leave the stored order untouched.

## Hint 2: where to investigate

Compare the caller's `customer_id` claim with the `customer_id` field of the order you loaded from memory. The matching rules are in `CONTRACT.md`. The status values and the timestamps are in `fixtures/orders.json`. The update rule for a permitted cancellation is in `CONTRACT.md`.

## Hint 3: implementation technique

Use the claim only when it is a non-empty string, and compare it to the stored customer with exact string equality. Do not trim, change case, normalize, split, or coerce the value. A missing claim, an empty string, or any other JSON type reaches no order. Call `order_not_found` with `REASON_CUSTOMER_MISMATCH` for that refusal, and with `REASON_NO_SUCH_ORDER` when the order is not in memory. Ignore extra arguments. A `customer_id` value in the arguments does not choose the order or replace the token's customer. Do this customer check before the cancellation rule. Treat only `placed` and `processing` as cancellable; otherwise return `not_cancellable` and do not assign `status`, `cancelled_by`, `cancelled_at`, or `last_updated`. On success, set `cancelled_by` to the token `sub` and set both timestamps to the server's current UTC time. Write none of this back to `orders.json`. Restart the server to restore the canonical orders.
