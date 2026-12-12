# Client

This folder holds a small command-line program that calls the MCP server. It is provided and it works. You first use it in [Checkpoint 1](../README.md#checkpoint-1-run-the-starter-and-look-up-one-order). In Checkpoint 2 you make it send a token.

Run the client from the repository folder, not from this folder.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --discover
.\.venv\Scripts\python client\client.py --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --discover
.venv/bin/python client/client.py --tool get_order_status --order-id ORD-10042
```

The client prints exactly one line on standard output. It is one of these forms:

```text
RESULT discovered=get_order_status,cancel_order
RESULT status=placed order_id=ORD-10042
ERROR kind=tool_error
ERROR kind=tool_error code=order_not_found
ERROR kind=unauthorized
ERROR kind=forbidden
```

Any explanation for a person goes to the error stream, so the one line stays easy for a program to read.

The exit code tells a script what happened:

| Exit | Meaning |
|---|---|
| 0 | Success |
| 2 | The command line was wrong |
| 3 | The server answered HTTP 401 |
| 4 | The server answered HTTP 403 |
| 5 | The tool answered with an error |
| 1 | Any other failure |

The `--token-file` option exists already. The client does not send a token until you complete Checkpoint 2.
