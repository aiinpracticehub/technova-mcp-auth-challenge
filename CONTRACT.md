# Contract

This is the specification your server and client must meet. Implement it. Do not change it.

## Protocol

MCP revision 2026-07-28. Streamable HTTP, stateless. Each `tools/call` is one self-contained HTTP POST. The protocol carries no session. The order data is stateful: the in-memory store changes only when a cancellation is permitted.

Endpoint: `http://127.0.0.1:8000/mcp`.

This lab returns MCP `tools/call` results as `application/json`.

Each tool call passes through authentication and tool authorization before execution. During execution, the server loads the order, checks the customer, and applies the cancellation rule when required.

Every `tools/call` result carries `resultType` `complete`, a present and well-formed `content` array, optional `structuredContent`, and `isError`. HTTP 200 by itself is not success. A 200 with `isError: true` is a failure.

For results other than the fixed `order_not_found` response, the validator checks HTTP status, the `WWW-Authenticate` form, `isError`, `resultType`, and `structuredContent`. It requires `content` to be present and well-formed. It does not compare that content text. The fixed `order_not_found` response is closed, and it is specified below.

Governing specification sections: [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) (MCP 2026-07-28).

## How job responsibilities appear in the token

An employee outside Customer Support has no `scope` and no `customer_id`. A Customer Support Associate has `tools.read`. A Customer Support Supervisor has `tools.read tools.write`. A Customer Support token carries one `customer_id`.

The server authorizes only from the verified `scope` and `customer_id` claims. It never authorizes from a role name or from `fixtures/employees.json`.

## Tools

Both tools require `order_id`, a string matching `^ORD-[0-9]{5}$`. The published input schemas do not set `additionalProperties`. Any argument other than `order_id` is ignored. It can never change authentication, authorization, which order is selected, or the result.

`get_order_status` requires `tools.read`. A success result includes `order_id`, `status`, `customer_id`, `placed_at`, `last_updated`, `cancelled_by`, and `cancelled_at`. Status is one of `placed`, `processing`, `shipped`, `delivered`, `cancelled`. `customer_id` is a string matching `^[a-z][a-z0-9-]*$`.

`cancel_order` requires `tools.write`. A success result includes `order_id`, `status` equal to `cancelled`, `cancelled_by` set to the caller's `sub`, and `cancelled_at`. The server also sets `last_updated` to that same UTC timestamp. Those fields change only in memory.

Application tool errors, which always include `structuredContent.error_code`:

| Condition | `error_code` |
|---|---|
| The order is missing, or the customer rules refuse it | `order_not_found` |
| Status is not `placed` or `processing` | `not_cancellable` |

## Invalid arguments

A missing, non-string, or badly formatted `order_id` returns a completed tool error and changes nothing. `resultType` is `complete`, `isError` is true, and `content` is well-formed. The business handler does not run.

`structuredContent` may be absent, null, or an object whose `error_code` is `invalid_arguments`. The validator does not require Python-specific validation text.

`order_not_found` and `not_cancellable` always require their `error_code`.

One acceptable structured form:

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "Invalid order_id."}],
  "structuredContent": {"error_code": "invalid_arguments", "message": "order_id must match ^ORD-[0-9]{5}$"},
  "isError": true
}
```

The client maps either form to exit code 5.

## Bearer challenges

Realm: `technova-order-assistant`.

| Situation | Status | `WWW-Authenticate` |
|---|---|---|
| No `Authorization` header | 401 | `Bearer realm="technova-order-assistant"` with no `error` |
| Token present but invalid | 401 | the same realm, plus `error="invalid_token"` |
| Token valid, tool scope missing | 403 | the same realm, plus `error="insufficient_scope"` and `scope` set to the required scope |

The 403 description identifies the required scope and the tool. The validator checks the status, the error parameter, and the scope parameter. It does not compare description text.

## JWT

Use an established JWT library. Do not hand-roll the cryptography.

| Check | Rule |
|---|---|
| `alg` header | RS256 only. Reject `none` and every other algorithm. |
| Signature | Verify with `contract/public_key.pem`. |
| `iss` | Exactly `https://auth.technova.local/`. |
| `aud` | Exactly `http://127.0.0.1:8000/mcp`. |
| `sub` | Required and non-empty. |
| `iat` | Required. |
| `exp` | Required. Valid only when `now < exp`. Zero leeway. `exp` equal to the current instant is rejected. |

Require `iss`, `aud`, `sub`, `exp`, and `iat` explicitly.

`scope` is a space-delimited string. Absent or empty means no tool permission, which is HTTP 403 once the token is otherwise valid. A non-string `scope` is HTTP 401 `invalid_token`. Unknown scope tokens are ignored.

`customer_id` is not a required claim. A token without it is still valid. These are the only matching rules:

1. The claim is used only when it is a JSON string. A list, a number, an object, `true`, or `null` is treated as no customer.
2. An empty string is treated as no customer.
3. The claim must equal the order's `customer_id` character for character.
4. The server applies no transformation: no coercion to text, no trimming, no change of case, no Unicode normalization, and no splitting on spaces or commas. A prefix or a substring is not a match.
5. A missing claim, or a claim treated as no customer, reaches no order. It never widens access.
6. None of these rules makes the token invalid. The answer is the fixed `order_not_found` response, never HTTP 401.
7. The check uses two inputs only: the validated token and the stored order. It never uses the tool arguments, a role name, or the employee file.

The token claim is not checked against the `customer_id` pattern. Any value that is not exactly the stored id is refused.

Automated cases do not cover splitting on commas, Unicode normalization, or trimming from the left only. Source review confirms that the reference compares the strings exactly, with no trimming, normalization, coercion, or splitting.

## The fixed `order_not_found` response

For a `tools/call` whose order is missing, belongs to another customer, or is refused under the matching rules:

- HTTP status 200 and `Content-Type` `application/json`.
- The JSON-RPC response has no `error` member.
- A denial may carry only the members this contract lists. A field may be allowlisted only when the pinned SDK adds it to every result, the specification defines or recommends it, its value is identical on every denial, and it carries no information from the request or the stored record. Each entry in `contract/denial-protocol-fields.json` records the JSON path, whether the field is required, its JSON type, and its literal value. The validator enforces all four on every denial.
- The allowlist holds exactly one entry. `result._meta` is required. It is an object with the literal value `{"io.modelcontextprotocol/serverInfo": {"name": "technova-order-assistant", "version": ""}}`. A missing `_meta`, a changed value, a wrong type, or an extra key fails. The server version stays `""`. The MCP revision 2026-07-28 specification recommends `serverInfo` in result `_meta`, and the pinned SDK adds that object. Any further allowlist entry needs the Owner's approval.
- Its top level holds exactly `jsonrpc` set to `"2.0"`, `id`, and `result`, plus that allowlisted field.
- `id` equals the request's `id` in value and in JSON type. It is matched, not compared as content.
- `result` equals the object below, built from the requested order number, plus the allowlisted `_meta` value.

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "No order ORD-10044 exists."}],
  "structuredContent": {"error_code": "order_not_found", "message": "No order ORD-10044 exists."},
  "isError": true
}
```

- `content` holds exactly one block, with exactly the members `type` and `text`.
- `structuredContent` holds exactly `error_code` and `message`.
- For the same tool and the same requested order number, the server returns the same application response whether the order does not exist or belongs to another customer. Timing, the server console, and transport headers are outside this promise.
- The only variable part is the order number. It is the requested `order_id`, after the input check has accepted it. Nothing comes from the stored order: not its status, its customer, its dates, or whether it was found.

The validator grades these cases on the raw response bytes, before the SDK parses them. Comparison is type-aware at every level, so `true`, `1`, and `1.0` are different values. Any missing, extra, or different member fails, and the message names its path. A duplicate object member fails even when both values are identical, and that message names its path too.

## `cancellation_not_enabled`

`cancellation_not_enabled` is a stage-only code. It is not in the finished `toolErrors`. Before Checkpoint 4, `cancel_order` returns that code, loads no order, and changes nothing. ST1 is the stage check for that behavior. Sam, whose customer is `northstar`, cancels `ORD-10044`. The expected tool error is `cancellation_not_enabled`, and the order stays unchanged. ST1 is in `--checkpoint 2` and `--checkpoint 3` only. It is not in `--all`. On the finished server the same request is `order_not_found`, because the order belongs to another customer, so runs 2 and 3 fail ST1 and no other case.

## Worked results

Success:

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "Order ORD-10042 is placed (northstar)."}],
  "structuredContent": {
    "order_id": "ORD-10042",
    "status": "placed",
    "customer_id": "northstar",
    "placed_at": "2026-11-20T14:03:00Z",
    "last_updated": "2026-11-20T14:03:00Z",
    "cancelled_by": null,
    "cancelled_at": null
  },
  "isError": false
}
```

Missing order, or another customer's order:

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "No order ORD-10044 exists."}],
  "structuredContent": {
    "error_code": "order_not_found",
    "message": "No order ORD-10044 exists."
  },
  "isError": true
}
```

Application tool error for a cancellation the caller may attempt:

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "Order ORD-10043 is not cancellable (shipped)."}],
  "structuredContent": {
    "error_code": "not_cancellable",
    "message": "Order ORD-10043 is not in a cancellable status."
  },
  "isError": true
}
```

## Client

The client reads a token from `--token-file` and never mints one. Exit 0 is success, 3 is HTTP 401, 4 is HTTP 403, 5 is a tool error, 2 is usage, and 1 is any other failure. Stdout is one machine-readable line. Human text goes to stderr. The exact lines are in `client/README.md`.

## What each validator run checks

TV means token validation. SC means scope. RB means customer and business rules. AD means authenticated discovery. ST means the stage check that cancellation is still off.

| Run | Cases |
|---|---|
| Checkpoint 1 | Connectivity, `tools/list`, one successful `tools/call`, no auth |
| Checkpoint 2 | TV1 to TV13, including TV1-list, an empty `sub`, the immediate-expiry boundary and its future-expiry control, authenticated discovery AD1, one valid token, and ST1 |
| Checkpoint 3 | TV1-list, AD1, SC1, SC2, SC3, SC3-unknown, and ST1 |
| Checkpoint 4 | TV1-list, AD1, RB1 to RB10, RB7-cancel, the RB9 near-miss cases, RB10-type, RB10-missing, RB10b-i through RB10b-iv, RB11, SC4, and the side-effect reads |
| `--all` | The TV, SC, and RB matrix, including TV1-list, AD1, SC3-unknown, RB10-type, RB10-missing, and RB10b. Not Checkpoint 1's unauthenticated success, and not ST1 |

TV1-list grades `tools/list` with no `Authorization` header: HTTP 401 and the challenge for a missing credential, as for any other request. AD1 grades authenticated `tools/list`: both tools, the published input schema, and each success output schema, including `pattern` as well as type, enum, and format. RB10 grades a badly formatted `order_id`. RB10-type grades an integer `order_id`, and RB10-missing grades a missing `order_id`. Those three use the same `invalid_arguments` forms and leave the order unchanged.

RB10b is graded:

- RB10b-i: an authorized read with an unexpected property returns the same business result as the normal read.
- RB10b-ii: a read of another customer's order stays denied when the arguments also supply a `customer_id`.
- RB10b-iii: a read-only caller still receives HTTP 403 on cancellation when the arguments also supply a scope.
- RB10b-iv: a denied cancellation leaves the order unchanged when the arguments also supply a `customer_id`.

| Pass | Proves | Does not prove |
|---|---|---|
| `--checkpoint 1` | The server lists both tools and completes one lookup with no token | Anything about security, and nothing about cancellation. The cancel refusal is a separate manual step in the guide. |
| `--checkpoint 2` | Every token case is accepted or refused by the contract's rules. A valid token reads an order. Cancellation is still switched off and ST1's order is unchanged. | That tool permissions or customers are enforced |
| `--checkpoint 3` | Scope decides each tool. A 403 takes precedence over any order-level result in the covered cases. Cancellation is still switched off. | That customers are enforced. Whether the lookup ran is established by source review, not by the validator. |
| `--checkpoint 4` | Customer matching on the covered cases, the fixed `order_not_found` response, the cancellation rule after the customer check, argument tampering, and one correct cancellation | That the token checks of run 2 still hold. Run `--all` for that. It does not prove every possible claim. |
| `--all` | The finished server meets the contract on all 47 covered cases | That cancellation stayed off before Checkpoint 4 (ST1 is not in it). Timing, logs, and headers. That the reader wrote every part: much of it is provided. |
| Client checks | The client sends the token on every request and reports each outcome correctly | That the server is correct. The client is graded against a fixture. |
| Grader self-test | The `order_not_found` comparison rejects each kind of leak in the fixed response | Anything about a server |
| Harness, broken copies | Each new case catches the mistake it was written for | That no other mistake exists |

The machine-readable case list is `validator/test_cases/server_matrix.json`.
