# Test cases

AI in Practice Hub.

This folder holds the validator's cases as data. `server_matrix.json` lists the server cases, and `client_smoke.json` lists the client checks. Both are provided, and you do not edit them. `validate_server.py` and `validate_client.py`, in the parent folder, load them.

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

## Case reference

One line for each case in `server_matrix.json`. Unless a row says otherwise, the caller is Maya with a valid token (`sub` `emp-100`, `scope` `tools.read`, `customer_id` `northstar`), and the request is `get_order_status` for `ORD-10042`.

- A tool error is an HTTP 200 result with `isError` set to true. Where a row names an error code, that code is in `structuredContent.error_code`.
- "Unchanged" means the validator reads the order afterwards and finds it as it was.
- Sam is `emp-200` with `tools.read tools.write` for `northstar`. Lee is `emp-201` with the same scope for `harbor`. Priya is `emp-101` with `tools.read` for `harbor`.

### Checkpoint 1

| Case | What it sends | Expected |
|---|---|---|
| CP1 | No token. `tools/list`, then one `get_order_status` | Both tools are listed, and the order is returned. Not in `--all` |

### Token cases, Checkpoint 2

| Case | What is different | Expected |
|---|---|---|
| TV1 | No `Authorization` header | HTTP 401. The challenge has no `error` |
| TV1-list | `tools/list` with no `Authorization` header. Also in Checkpoints 3 and 4 | HTTP 401. The challenge has no `error` |
| TV2 | Signed with a different key | HTTP 401 `invalid_token` |
| TV3 | Wrong issuer, `iss` | HTTP 401 `invalid_token` |
| TV4 | Wrong audience, `aud` | HTTP 401 `invalid_token` |
| TV5 | Expired | HTTP 401 `invalid_token` |
| TV6 | No `exp` | HTTP 401 `invalid_token` |
| TV7 | No `iat` | HTTP 401 `invalid_token` |
| TV8 | No `sub` | HTTP 401 `invalid_token` |
| TV8-empty | Empty `sub` | HTTP 401 `invalid_token` |
| TV9 | No `aud` | HTTP 401 `invalid_token` |
| TV10 | No `iss` | HTTP 401 `invalid_token` |
| TV11 | `exp` equal to the current time | HTTP 401 `invalid_token` |
| TV11-control | The normal one-hour expiry. The control for TV11 | HTTP 200 and the order |
| TV12 | `scope` is a number, not a string | HTTP 401 `invalid_token` |
| TV13 | Unsigned, with `alg` set to `none` | HTTP 401 `invalid_token` |
| CP2-valid | Nothing. A plain valid read. Not in `--all` | HTTP 200 and the order |
| AD1 | `tools/list` with a valid token. Also in Checkpoints 3 and 4 | HTTP 200. Both tools, with the published schemas |
| ST1 | Sam cancels `ORD-10044` before Checkpoint 4. In Checkpoints 2 and 3 only, and not in `--all` | Tool error `cancellation_not_enabled`. Unchanged |

### Scope cases, Checkpoint 3

| Case | What is different | Expected |
|---|---|---|
| SC1 | Dana, `emp-001`: an empty `scope` and no `customer_id` | HTTP 403 `insufficient_scope`. Required scope `tools.read` |
| SC2 | Nothing. Maya reads her customer's order | HTTP 200 and the full order |
| SC3 | Maya calls `cancel_order` | HTTP 403 `insufficient_scope`. Required scope `tools.write`. Unchanged |
| SC3-unknown | Maya calls `cancel_order` for `ORD-99999`, which does not exist | HTTP 403 `insufficient_scope`. Required scope `tools.write` |

### Customer and cancellation cases, Checkpoint 4

| Case | What is different | Expected |
|---|---|---|
| RB1 | Sam cancels Harbor's `ORD-10044` | Tool error `order_not_found`. Unchanged |
| RB2 | Maya reads Harbor's `ORD-10044` | Tool error `order_not_found` |
| RB3 | Priya reads `ORD-10044` | HTTP 200 and the full order |
| RB4 | Sam cancels `ORD-10043`, which is shipped | Tool error `not_cancellable`. Unchanged |
| RB5 | Lee cancels `ORD-10045`, which is delivered | Tool error `not_cancellable`. Unchanged |
| RB6 | Sam cancels `ORD-10046`, which is already cancelled | Tool error `not_cancellable`. Unchanged |
| RB7 | Sam reads `ORD-99999`, which does not exist | Tool error `order_not_found` |
| RB7-cancel | Sam cancels `ORD-99999` | Tool error `order_not_found` |
| RB8 | The token has no `customer_id` claim | Tool error `order_not_found`, not HTTP 401 |
| RB9 | `customer_id` is `summit`, which matches no order | Tool error `order_not_found` |
| RB9-empty | `customer_id` is an empty string | Tool error `order_not_found` |
| RB9-list | `customer_id` is the list `["northstar", "harbor"]` | Tool error `order_not_found` |
| RB9-single | `customer_id` is the list `["northstar"]` | Tool error `order_not_found` |
| RB9-joined | `customer_id` is `northstar harbor` | Tool error `order_not_found` |
| RB9-prefix | `customer_id` is `north` | Tool error `order_not_found` |
| RB9-padded | `customer_id` is `northstar` followed by a space | Tool error `order_not_found` |
| RB9-case | `customer_id` is `Northstar` | Tool error `order_not_found` |
| RB10 | Sam sends the `order_id` `BAD-ID` | A completed tool error for invalid arguments. See the note below |
| RB10-type | Sam sends the number `10042` as `order_id` | A completed tool error for invalid arguments. `ORD-10042` unchanged |
| RB10-missing | Sam sends no `order_id` | A completed tool error for invalid arguments. `ORD-10042` unchanged |
| RB10b-i | An extra argument, `note` | HTTP 200 and the same order as a normal read |
| RB10b-ii | Maya reads Harbor's `ORD-10044` and adds the argument `customer_id` `harbor` | Tool error `order_not_found` |
| RB10b-iii | Maya calls `cancel_order` and adds the argument `scope` `tools.write` | HTTP 403 `insufficient_scope`. Required scope `tools.write`. Unchanged |
| RB10b-iv | Sam cancels Harbor's `ORD-10044` and adds the argument `customer_id` `harbor` | Tool error `order_not_found`. Unchanged |
| RB11 | Sam cancels Harbor's `ORD-10045`, which is delivered | Tool error `order_not_found`. The customer check comes before the cancellation rule. Unchanged |
| SC4 | Sam cancels `ORD-10042` | HTTP 200. Status `cancelled`, and `cancelled_by` is `emp-200`. A later read shows the same |

**Invalid arguments.** RB10, RB10-type and RB10-missing expect a completed tool error: HTTP 200, `isError` set to true, and a well-formed `content`. The structured code is optional for these three. `structuredContent` may be absent, null, or an object whose `error_code` is `invalid_arguments`, and the validator accepts each form. Every other tool error in this table must carry its `error_code`. See [Invalid arguments](../../CONTRACT.md#invalid-arguments) in the contract.

When `server_matrix.json` changes, update this table in the same commit.
