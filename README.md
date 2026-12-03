# TechNova Order Assistant: Authorization Challenge Lab

AI in Practice Hub.

In this lab you build an MCP server that checks access tokens and decides whether an employee may view or cancel a customer order. A script that creates test tokens, the order data, a starter client, a validator, and hints are provided. You write the server in any language whose official MCP SDK supports revision 2026-07-28, stateless Streamable HTTP, and server-side token verification, and you finish the Python client.

You do not build a login system. Signing in and issuing tokens are outside this lab.

Follow the complete lab instructions on [AI in Practice Hub](https://aiinpracticehub.com/labs/mcp-authorization/).

## Read next

1. `BUSINESS_REQUIREMENTS.md`
2. `CONTRACT.md`

## What you need

Use Python 3.12 for this lab. Tested with Python 3.12.5 on Windows and macOS.

You also need an official MCP SDK for your server language. You do not need a cloud account, a paid API, an LLM, an external identity provider, Docker, or a database.

## Setup

The first mint creates a localhost-only test signing key on this machine and writes the matching public key to `contract/public_key.pem`. Those files are not part of the repository. Do not commit them.

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r minter\requirements.txt -r validator\requirements.txt -r client\requirements.txt
.\.venv\Scripts\python minter\mint_token.py | Set-Content -Path token.txt -Encoding Ascii -NoNewline
```

On Windows PowerShell 5.1, `>` writes UTF-16. The command above writes a plain text token file. macOS keeps the ordinary redirect.

macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r minter/requirements.txt -r validator/requirements.txt -r client/requirements.txt
.venv/bin/python minter/mint_token.py > token.txt
```

Minting prints a token. Do not commit `token.txt`. Decoding it shows `sub`, `scope`, `region`, `iss`, `aud`, `exp`, and `iat`. Your server still has to verify the signature.

The test signing key is a localhost-only credential and is unsuitable for production. Run the server on your own machine only.

## Run the validator

Start your server yourself. The validator never resets it. Restart the server to restore the orders before Checkpoint 4 and before `--all`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint 1
.\.venv\Scripts\python validator\validate_server.py --checkpoint 2
.\.venv\Scripts\python validator\validate_server.py --checkpoint 3
.\.venv\Scripts\python validator\validate_server.py --checkpoint 4
.\.venv\Scripts\python validator\validate_server.py --all
.\.venv\Scripts\python validator\validate_client.py
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --checkpoint 1
.venv/bin/python validator/validate_server.py --checkpoint 2
.venv/bin/python validator/validate_server.py --checkpoint 3
.venv/bin/python validator/validate_server.py --checkpoint 4
.venv/bin/python validator/validate_server.py --all
.venv/bin/python validator/validate_client.py
```

Checkpoint 1 is graded separately. It expects one unauthenticated call. `--all` runs the 36 graded cases for Checkpoints 2 to 4. It does not treat an unauthenticated success as a pass.

If Checkpoint 4 or `--all` prints `restart your server, then re-run`, the in-memory orders no longer match the canonical fixtures. Restart, then run the command again.

## How a request is checked

Each tool call passes through authentication and tool authorization before execution. During execution, the server loads the order, checks regional access, and applies the cancellation rule when required.

`CONTRACT.md` defines each check.

## Protocol and versions

| Item | Value |
|---|---|
| MCP revision | 2026-07-28, stateless, no initialize handshake |
| Transport | Streamable HTTP |
| Endpoint | `http://127.0.0.1:8000/mcp` |
| Python used by the minter, client, and validator | 3.12 |
| Python SDK pin | `mcp==2.3.0` |

Tested with mcp 2.3.0, mcp-types 2.3.0, PyJWT 2.10.1, cryptography 51.0.0, and httpx2 2.17.0 on Windows and macOS. Another official SDK is allowed when you confirm revision 2026-07-28, stateless Streamable HTTP, and server-side token verification.

## Common setup problems

- The Python version is not 3.12.
- Port 8000 is already in use.
- `token.txt` is missing, empty, or expired.
- The server was not restarted before Checkpoint 4 or `--all`.

This lab uses a Python command-line client over Streamable HTTP. There is no Claude Desktop configuration.

## Hints

Each checkpoint has three hints in `hints/`. Attempt the checkpoint before you open them.

## Provided files

| Path | Role |
|---|---|
| `minter/` | Issues test tokens. Provided. |
| `fixtures/` | Employees and canonical orders. Provided. |
| `contract/` | Auth settings, tool schemas, public test key. Provided. |
| `validator/` | Black-box checks and the client capture fixture. Provided. |
| `client/` | Starter with TODOs. You complete it. |
| `server/` | Instructions only. You create the server. |
| `hints/` | Progressive hints. Provided. |

## References

- [AI in Practice Hub lab page](https://aiinpracticehub.com/labs/mcp-authorization/)
- [MCP specification, revision 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)
- [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)
- [Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [Authorization](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- [Caching](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching), for `ttlMs` and `cacheScope` on a complete `tools/list`
- [Official SDK directory](https://modelcontextprotocol.io/docs/2026-07-28/sdk)
- [Python SDK documentation](https://py.sdk.modelcontextprotocol.io/) for the pinned `mcp` 2.3.0 client and server
- [RFC 6750](https://www.rfc-editor.org/rfc/rfc6750), Bearer challenges
- [RFC 7519](https://www.rfc-editor.org/rfc/rfc7519), JWT

## License

Source code in this repository is under the MIT License. See `LICENSE`.

Educational content, meaning the instructional prose, lab documentation, and diagrams (the PNG and Excalidraw files), is © 2026 AI in Practice Hub. All rights reserved. That material is not covered by the MIT License.
