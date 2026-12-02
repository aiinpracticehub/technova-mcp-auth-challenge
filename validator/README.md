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
