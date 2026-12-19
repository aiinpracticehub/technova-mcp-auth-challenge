# Test cases

AI in Practice Hub.

- Purpose: the machine-readable acceptance cases.
- Provided or reader: provided.
- Inputs: none.
- Outputs: `server_matrix.json` and `client_smoke.json`.
- Dependencies: the runners in the parent directory.
- How to run: `validate_server.py` and `validate_client.py` load these files.

`AD1` grades an authenticated `tools/list` against `contract/tool-schemas.json`: both tools, `required` exactly `["order_id"]`, no `additionalProperties: false` on the input object, and each success output schema's fields, types, enums, formats, and patterns. It is in checkpoints 2, 3, and 4, and in `--all`.

`TV1-list` sends `tools/list` with no token. It expects HTTP 401 and the challenge for a missing credential. It is in checkpoints 2, 3, and 4, and in `--all`.

`--checkpoint 2` has 19 cases, including ST1. `--checkpoint 3` has 7 cases, including SC3-unknown and ST1. `--checkpoint 4` has 28 cases, including the RB9 near-miss cases and RB11. `--all` has 47 cases and does not include ST1.

| Pass | Proves | Does not prove |
|---|---|---|
| `--checkpoint 1` | The server lists both tools and completes one lookup with no token | Anything about security, and nothing about cancellation. The cancel refusal is a separate manual step in the guide. |
| `--checkpoint 2` | Every token case is accepted or refused by the contract's rules. A valid token reads an order. Cancellation is still switched off and ST1's order is unchanged. | That tool permissions or customers are enforced |
| `--checkpoint 3` | Scope decides each tool. A 403 takes precedence over any order-level result in the covered cases. Cancellation is still switched off. | That customers are enforced. Whether the lookup ran is established by source review, not by the validator. |
| `--checkpoint 4` | Customer matching on the covered cases, the fixed `order_not_found` response, the cancellation rule after the customer check, argument tampering, and one correct cancellation | That the token checks of run 2 still hold. Run `--all` for that. It does not prove every possible claim. |
| `--all` | The finished server meets the contract on all 47 covered cases | That cancellation stayed off before Checkpoint 4 (ST1 is not in it). Timing, logs, and headers. That the reader wrote every part: much of it is provided. |

`RB10-type` and `RB10-missing` grade the `invalid_arguments` tolerance for an integer `order_id` and a missing `order_id`. Both are in checkpoint 4 and `--all`, and both require the order state to stay unchanged.

`RB10b-i` through `RB10b-iv` are graded non-effect checks. Checkpoint 1 is not part of `--all`.
