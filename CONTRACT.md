# Contract

This is the specification your server and client must meet. Implement it. Do not change it.

## Protocol

MCP revision 2026-07-28. Streamable HTTP, stateless. Each `tools/call` is one self-contained HTTP POST. The protocol carries no session. The order data is stateful: the in-memory store changes only when a cancellation is permitted.

Endpoint: `http://127.0.0.1:8000/mcp`.

Each tool call passes through authentication and tool authorization before execution. During execution, the server loads the order, checks regional access, and applies the cancellation rule when required.

Every `tools/call` result carries `resultType` `complete`, a present and well-formed `content` array, optional `structuredContent`, and `isError`. HTTP 200 by itself is not success. A 200 with `isError: true` is a failure.

The validator checks HTTP status, the `WWW-Authenticate` form, `isError`, `resultType`, and `structuredContent`. It requires `content` to be present and well-formed. It does not compare `content` text. Extra fields are allowed.

Governing specification sections: [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http), [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools), [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) (MCP 2026-07-28).

## How job responsibilities appear in the token

An employee outside Customer Support has no `scope` and no `region`. A Customer Support Associate has `tools.read`. A Customer Support Supervisor has `tools.read tools.write`. A Customer Support token carries `region` `west` or `east`.

The server authorizes only from the verified `scope` and `region` claims. It never authorizes from a role name or from `fixtures/employees.json`.

## Tools

Both tools require `order_id`, a string matching `^ORD-[0-9]{5}$`. The published input schemas do not set `additionalProperties`. Any argument other than `order_id` is ignored. It can never change authentication, authorization, which order is selected, or the result.

`get_order_status` requires `tools.read`. A success result includes `order_id`, `status`, `region`, `placed_at`, `last_updated`, `cancelled_by`, and `cancelled_at`. Status is one of `placed`, `processing`, `shipped`, `delivered`, `cancelled`. Region is `west` or `east`.

`cancel_order` requires `tools.write`. A success result includes `order_id`, `status` equal to `cancelled`, `cancelled_by` set to the caller's `sub`, and `cancelled_at`. The server also sets `last_updated` to that same UTC timestamp. Those fields change only in memory.

Application tool errors, which always include `structuredContent.error_code`:

| Condition | `error_code` |
|---|---|
| Region denial, including a missing or invalid region | `not_authorized_for_record` |
| Status is not `placed` or `processing` | `not_cancellable` |
| Unknown order | `order_not_found` |

## Invalid arguments

A missing, non-string, or badly formatted `order_id` returns a completed tool error and changes nothing. `resultType` is `complete`, `isError` is true, and `content` is well-formed. The business handler does not run.

`structuredContent` may be absent, null, or an object whose `error_code` is `invalid_arguments`. The validator does not require Python-specific validation text.

The three application errors always require their `error_code`. That rule covers `not_authorized_for_record`, `not_cancellable`, and `order_not_found`.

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

`region` is `west` or `east`. If it is absent or any other value, every record check returns `not_authorized_for_record`. It never becomes unrestricted access.

## Worked results

Success:

```json
{
  "resultType": "complete",
  "content": [{"type": "text", "text": "Order ORD-10042 is placed (west)."}],
  "structuredContent": {
    "order_id": "ORD-10042",
    "status": "placed",
    "region": "west",
    "placed_at": "2026-11-20T14:03:00Z",
    "last_updated": "2026-11-20T14:03:00Z",
    "cancelled_by": null,
    "cancelled_at": null
  },
  "isError": false
}
```

Application tool error:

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

TV means token validation. SC means scope. RB means region and business rules. AD means authenticated discovery.

| Run | Cases |
|---|---|
| Checkpoint 1 | Connectivity, `tools/list`, one successful `tools/call`, no auth |
| Checkpoint 2 | TV1 to TV13, including an empty `sub`, the immediate-expiry boundary and its future-expiry control, authenticated discovery AD1, plus one valid token |
| Checkpoint 3 | AD1, SC1, SC2, SC3 |
| Checkpoint 4 | AD1, RB1 to RB10, RB10-type, RB10-missing, RB10b-i through RB10b-iv, SC4, and the side-effect reads |
| `--all` | The TV, SC, and RB matrix, including AD1, RB10-type, RB10-missing, and RB10b. Not Checkpoint 1's unauthenticated success |

AD1 grades authenticated `tools/list`: both tools, the published input schema, and each success output schema. RB10 grades a badly formatted `order_id`. RB10-type grades an integer `order_id`, and RB10-missing grades a missing `order_id`. Those three use the same `invalid_arguments` forms and leave the order unchanged.

RB10b is graded:

- RB10b-i: an authorized read with an unexpected property returns the same business result as the normal read.
- RB10b-ii: a cross-region read stays denied when the arguments also supply a region.
- RB10b-iii: a read-only caller still receives HTTP 403 on cancellation when the arguments also supply a scope.
- RB10b-iv: a denied cancellation leaves the order unchanged when the arguments also supply a region.

The machine-readable case list is `validator/test_cases/server_matrix.json`.
