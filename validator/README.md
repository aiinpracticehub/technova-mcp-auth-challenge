# Validator

This grades a server, and later a finished client, from the outside.

Use Python 3.12 for this lab. Tested with Python 3.12.5 on Windows and macOS. Install `validator/requirements.txt`.

Windows (PowerShell), from the repository root:

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint N
.\.venv\Scripts\python validator\validate_server.py --all
.\.venv\Scripts\python validator\validate_client.py
```

macOS, from the repository root:

```bash
.venv/bin/python validator/validate_server.py --checkpoint N
.venv/bin/python validator/validate_server.py --all
.venv/bin/python validator/validate_client.py
```

The server validator uses the pinned Python MCP client. It records HTTP status and `WWW-Authenticate` on the client transport. It does not ask the reader's server for counters or logs, and it never resets that server.

Before Checkpoint 4 and before `--all`, it reads the orders through authorized employees. If they differ from `fixtures/orders.json`, it prints `restart your server, then re-run` and does not run a mutating case. The root `README.md` states the same restart.

`validate_client.py` starts a capture fixture on port 18765, drives `client/client.py`, and checks that every captured MCP request carries the expected bearer token. It also checks the primary request's JSON-RPC method, tool name, and `order_id`. A trailing `tools/list` after `tools/call` is ignored. The fixture returns canned responses. It is not a reference server.

When nothing is listening on `127.0.0.1:8000`, the server validator reports `BLOCKED`. That is not a pass. Other execution failures still surface as errors.

Case definitions live in `test_cases/`. `CONTRACT.md` explains what each run checks.

| Run | What is in it |
|---|---|
| `--checkpoint 1` | Tool discovery and one unauthenticated lookup |
| `--checkpoint 2` | The token cases, including `tools/list` with no token, authenticated discovery, one valid read, and ST1 |
| `--checkpoint 3` | The scope cases, `tools/list` with no token, authenticated discovery, SC3-unknown, and ST1 |
| `--checkpoint 4` | The customer and cancellation cases, including the RB9 near-miss cases, RB11, and SC4 |
| `--all` | 47 cases. ST1 is not included. |

ST1 is Sam cancelling `ORD-10044`, which belongs to another customer. Before Checkpoint 4 the expected code is `cancellation_not_enabled` and the order stays unchanged. It is in runs 2 and 3 only.

| Pass | Proves | Does not prove |
|---|---|---|
| `--checkpoint 1` | The server lists both tools and completes one lookup with no token | Anything about security, and nothing about cancellation. The cancel refusal is a separate manual step in the guide. |
| `--checkpoint 2` | Every token case is accepted or refused by the contract's rules. A valid token reads an order. Cancellation is still switched off and ST1's order is unchanged. | That tool permissions or customers are enforced |
| `--checkpoint 3` | Scope decides each tool. A 403 takes precedence over any order-level result in the covered cases. Cancellation is still switched off. | That customers are enforced. Whether the lookup ran is established by source review, not by the validator. |
| `--checkpoint 4` | Customer matching on the covered cases, the fixed `order_not_found` response, the cancellation rule after the customer check, argument tampering, and one correct cancellation | That the token checks of run 2 still hold. Run `--all` for that. It does not prove every possible claim. |
| `--all` | The finished server meets the contract on all 47 covered cases | That cancellation stayed off before Checkpoint 4 (ST1 is not in it). Timing, logs, and headers. That the reader wrote every part: much of it is provided. |
| Client checks | The client sends the token on every request and reports each outcome correctly | That the server is correct. The client is graded against a fixture. |
| Grader self-test | The `order_not_found` comparison rejects each kind of leak in the fixed response | Anything about a server |

Run the grader self-test with `python validator/self_test_grading.py` from the repository root. It does not start a server.
