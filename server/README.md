# Server

This folder holds the MCP server for the lab. It is provided and it works. You start it in [Checkpoint 1](../README.md#checkpoint-1-run-the-starter-and-look-up-one-order). In Checkpoints 2 to 4 you add the access checks to it.

Start the server from the repository folder, not from this folder.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python server\server.py
```

macOS:

```bash
.venv/bin/python server/server.py
```

The server listens on this machine only, at `http://127.0.0.1:8000/mcp`. It loads `fixtures/orders.json` into memory when it starts and never writes to that file. Stop it with Ctrl+C. Each new start loads the orders fresh.

`CONTRACT.md` defines how the server must respond.
