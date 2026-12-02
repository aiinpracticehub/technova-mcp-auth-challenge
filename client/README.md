# Client starter

You complete the TODOs in `client.py`. The client never mints a token.

Use Python 3.12 for this lab. Tested with Python 3.12.5 on Windows and macOS. Install `mcp==2.3.0` from `requirements.txt` when you implement the TODOs.

Windows (PowerShell), from this directory:

```powershell
..\.venv\Scripts\python client.py --endpoint http://127.0.0.1:8000/mcp --token-file ..\token.txt --discover
..\.venv\Scripts\python client.py --endpoint http://127.0.0.1:8000/mcp --token-file ..\token.txt --tool get_order_status --order-id ORD-10042
..\.venv\Scripts\python client.py --endpoint http://127.0.0.1:8000/mcp --tool get_order_status --order-id ORD-10042
```

macOS, from this directory:

```bash
../.venv/bin/python client.py --endpoint http://127.0.0.1:8000/mcp --token-file ../token.txt --discover
../.venv/bin/python client.py --endpoint http://127.0.0.1:8000/mcp --token-file ../token.txt --tool get_order_status --order-id ORD-10042
../.venv/bin/python client.py --endpoint http://127.0.0.1:8000/mcp --tool get_order_status --order-id ORD-10042
```

| Exit | Meaning |
|---|---|
| 0 | Success |
| 2 | Usage error |
| 3 | HTTP 401 |
| 4 | HTTP 403 |
| 5 | MCP tool error, including schema-invalid arguments |
| 1 | Any other failure |

Stdout is exactly one of these lines:

```text
RESULT discovered=get_order_status,cancel_order
RESULT status=placed order_id=ORD-10042
ERROR kind=tool_error code=not_cancellable
ERROR kind=unauthorized
ERROR kind=forbidden
```

Put human-readable detail on stderr.

The high-level MCP client result does not include the HTTP status line. Exit 3 and exit 4 depend on the transport status and the `WWW-Authenticate` challenge. The bearer token has to be present on every MCP request when `--token-file` is set.

A successful cancellation changes the server's memory. Restart the server before you run that call again. The root `README.md` states when a validator run needs the same restart.

This starter returns exit 1 until the TODOs are done. That is intentional.
