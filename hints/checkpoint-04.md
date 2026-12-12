# Checkpoint 4: one customer

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

A tool permission still limits the caller to one customer. Maya may look up orders, and Sam may cancel them, only for the customer named in the token.

## Hint 2: where to investigate

`current_claims()` is the verified token for this request. `load_order` returns the stored order. Compare the claim with that order's `customer_id`. The matching rules are in `CONTRACT.md`. A refusal uses `REASON_CUSTOMER_MISMATCH`.

## Hint 3: implementation technique

Use the claim only when it is a non-empty string, and compare it with exact string equality. Do not trim, change case, normalize, coerce, or split. Never read the tool arguments. In both tools, return the refusal before `apply_cancellation`. Pass that function the same order that passed the customer check.
