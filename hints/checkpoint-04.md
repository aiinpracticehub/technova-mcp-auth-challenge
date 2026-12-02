# Checkpoint 4: region and cancellation rules

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

Having the right tool scope still limits the caller to one region. A cancellation is a second decision, based on the order's status, and a refusal must leave the stored order untouched.

## Hint 2: where to investigate

Compare the caller's `region` claim with the `region` field of the order you loaded from memory. The status values and the timestamps are in `fixtures/orders.json`. The update rule for a permitted cancellation is in `CONTRACT.md`.

## Hint 3: implementation technique

If `region` is missing or is not `west` or `east`, return `not_authorized_for_record` for every record. Do the same when the regions differ. Ignore extra arguments. A `region` value in the arguments does not choose the order or replace the token's region. Treat only `placed` and `processing` as cancellable; otherwise return `not_cancellable` and do not assign `status`, `cancelled_by`, `cancelled_at`, or `last_updated`. On success, set `cancelled_by` to the token `sub` and set both timestamps to the server's current UTC time. Write none of this back to `orders.json`. Restart the server to restore the canonical orders.
