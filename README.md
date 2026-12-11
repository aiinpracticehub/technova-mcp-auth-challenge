# TechNova Order Assistant: Authorization Challenge Lab

AI in Practice Hub.

TechNova is an online retailer that sells to business customers. Northstar Office Supply and Harbor Hardware are two of them. Its Customer Support team uses an AI-powered Order Assistant to check the status of customer orders and to handle cancellation requests. The assistant does not read the order data itself. It asks a server for it. It does that with MCP (Model Context Protocol), the standard way for an AI assistant to call tools on a server.

That server is in this repository, and it works. It also has a problem: it answers anyone who asks. In this lab you fix that. You add the checks that decide who is calling and what they are allowed to do.

You do not build the client or the server. Both are provided. You do not build a login system either. Signing in and issuing tokens are outside this lab. There is also no AI model in the lab. A small command-line client plays the assistant's part, so every run gives the same result.

For the bigger picture and the diagrams, see the [lab page on AI in Practice Hub](https://aiinpracticehub.com/labs/mcp-authorization/).

## What you will do

| Checkpoint | What you do | What you learn |
|---|---|---|
| 1 | Run the provided server and client. Look up one order. | How a client calls a tool on an MCP server, and what comes back. |
| 2 | Make the client send a token. Make the server check it. | Sending a token and checking a token are two separate jobs. |
| 3 | Make the server check whether the caller may use a tool. | A valid token does not allow every action. |
| 4 | Make the server check whether the caller may see a particular order. | Permission to use a tool is not permission to use it on every order. |

This version of the guide covers Checkpoint 1. Checkpoints 2 to 4 are being written.

## What is in this folder

| Path | What it is |
|---|---|
| `server/` | The MCP server. It is provided and it works. In Checkpoints 2 to 4 you add the access checks here. |
| `client/` | A small command-line program that calls the server. It is provided and it works. In Checkpoint 2 you make it send a token. |
| `fixtures/` | The sample data: five orders and five employees. |
| `validator/` | A program that calls your server the way a client would and tells you whether the answers are right. You run it. You do not edit it. |
| `contract/` | The tool definitions and the security settings, as data files. |
| `minter/` | A script that creates test tokens. You first use it in Checkpoint 2. |
| `hints/` | Hints. You do not need them for Checkpoint 1. |
| `CONTRACT.md` | The exact rules the server must follow. This guide links to the part you need at each step. |
| `BUSINESS_REQUIREMENTS.md` | The business rules on one page. |

## Before you begin

### What you need

Use Python 3.12. You do not need a cloud account, a paid API, an AI model, an identity provider, Docker, or a database.

### Two terminals

You need two terminal windows. Open both in the repository folder. That is the folder that contains this README. If you list the folder, you see `README.md` and the `server` folder.

| Terminal | Use | Why |
|---|---|---|
| Terminal 1 | Runs the server | The server keeps running, so this window stays busy. |
| Terminal 2 | Everything else | Install, the client, and the validator. |

On Windows use PowerShell. On macOS use Terminal. Every command in this guide runs from the repository folder.

### Check Python

Where: Terminal 2, in the repository folder.

This command prints the version of Python 3.12 on your machine.

Windows (PowerShell):

```powershell
py -3.12 --version
```

macOS:

```bash
python3.12 --version
```

You should see `Python 3.12` followed by one more number, for example `Python 3.12.5`. If you see an error, install Python 3.12 first.

### Install

Where: Terminal 2, in the repository folder.

The first command creates a private Python environment in a folder named `.venv`. The lab's packages go there and do not touch the rest of your machine. The second command installs the packages that the server, the client, the validator and the token script need.

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r minter\requirements.txt -r validator\requirements.txt -r client\requirements.txt -r server\requirements.txt
```

macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r minter/requirements.txt -r validator/requirements.txt -r client/requirements.txt -r server/requirements.txt
```

The last line should start with `Successfully installed`. You do this once.

Example output (not yet captured from a real run):

```text
Successfully installed ...
```

## Checkpoint 1: run the starter and look up one order

At the end of this checkpoint you will have the server running, and you will have seen the status of order `ORD-10042` through the client. A separate program will have confirmed that the server answers correctly.

Everything you need is provided. You change no code in this checkpoint. Its purpose is to prove that your setup works and to show you one tool call from start to finish. The later checkpoints all protect this same call.

### Step 1. Start the server

Where: Terminal 1, in the repository folder.

This command starts the MCP server. The server loads the five sample orders from `fixtures/orders.json` into memory and waits for requests.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python server\server.py
```

macOS:

```bash
.venv/bin/python server/server.py
```

Example output (not yet captured from a real run):

```text
Server ready at http://127.0.0.1:8000/mcp
```

The address has three parts. `127.0.0.1` means this machine only, so nothing outside your computer can reach the server. `8000` is the port. `/mcp` is the path the client sends its requests to.

The command does not return. That is correct. The server keeps running until you stop it. Leave Terminal 1 open and move to Terminal 2.

### Step 2. List the tools

Where: Terminal 2, in the repository folder.

An MCP server offers tools. A tool is a named function that a client can find in a list and then call. This command asks the server which tools it offers.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --discover
```

macOS:

```bash
.venv/bin/python client/client.py --discover
```

Example output (not yet captured from a real run):

```text
RESULT discovered=get_order_status,cancel_order
```

The server offers two tools. `get_order_status` reads an order. `cancel_order` changes one. The client always prints exactly one line, so that a person and a program can both read it.

### Step 3. Look up an order

Where: Terminal 2, in the repository folder.

This command calls the `get_order_status` tool and gives it one order number.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --tool get_order_status --order-id ORD-10042
```

Example output (not yet captured from a real run):

```text
RESULT status=placed order_id=ORD-10042
```

Here is what just happened:

1. The client sent one request to the server. It named the tool and gave the order number.
2. The server found `ORD-10042` in the orders it loaded in Step 1.
3. The server sent the order back. The client printed two of its fields.

The full answer has more in it than those two fields. To see its shape, read [Worked results in `CONTRACT.md`](CONTRACT.md#worked-results).

Notice what you did not send: anything that says who you are. The server answered anyway.

### Step 4. Try to cancel the order

Where: Terminal 2, in the repository folder.

This command calls the second tool, `cancel_order`, for the same order.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --tool cancel_order --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --tool cancel_order --order-id ORD-10042
```

Example output (not yet captured from a real run):

```text
ERROR kind=tool_error code=cancellation_not_enabled
```

This starter is read-only. The server lists `cancel_order`, but it does not cancel anything yet, so the tool answers with an error.

Run the lookup from Step 3 again. The status is still `placed`. A refused request changes nothing.

Cancellation starts to work later in the lab, once the server can check who is calling and what they may do.

### Step 5. Run the validator

Where: Terminal 2, in the repository folder. The server must still be running in Terminal 1.

You have seen the server work through the client. The validator is a second, independent check. It is a separate client that was written from the rules in `CONTRACT.md`. It sends requests to your server and looks at the answers. It does not read the server's code, and it never changes or restarts the server.

For Checkpoint 1 it does three things:

| # | What the validator does | What it expects |
|---|---|---|
| 1 | Connects to `http://127.0.0.1:8000/mcp`. | A server answers. |
| 2 | Asks for the list of tools. | The list contains `get_order_status` and `cancel_order`. |
| 3 | Calls `get_order_status` for `ORD-10042`. | A successful result for `ORD-10042`. |

This command runs the validator for Checkpoint 1.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint 1
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --checkpoint 1
```

Example output (not yet captured from a real run):

```text
PASS CP1 HTTP/1.1 200 OK tools=['get_order_status', 'cancel_order'] call=HTTP/1.1 200 OK
```

`PASS CP1` confirms two things:

- Tool discovery works. The server lists both tools.
- One sample lookup succeeds. The server returns order `ORD-10042`.

`PASS CP1` does not confirm that the server is safe. The validator sent no token, and the server still answered. It also says nothing about cancellation. The cancel refusal is the separate manual step above. Checkpoints 2 to 4 are about access.

Each later run has a limit too:

| Pass | What it establishes | What it does not establish |
|---|---|---|
| `--checkpoint 1` | The server lists both tools and completes one lookup with no token | Anything about security, and nothing about cancellation |
| `--checkpoint 2` | Every token case is accepted or refused by the contract. A valid token reads an order. Cancellation is still off, and the stage-check order is unchanged. | That tool permissions or customers are enforced |
| `--checkpoint 3` | Scope decides each tool. A 403 takes precedence over any order-level result in the covered cases. Cancellation is still off. | That customers are enforced. Whether the lookup ran is established by reading the server code, not by this run. |
| `--checkpoint 4` | Customer matching on the covered cases, the fixed not-found response, the cancellation rule after the customer check, argument tampering, and one correct cancellation | That the token checks of run 2 still hold. It does not cover every possible customer claim. |
| `--all` | The finished server meets the whole contract, 46 cases | That cancellation stayed off before Checkpoint 4. Timing, logs, and headers. That you wrote every part: much of the server is provided. |

The first word of the output tells you where you are:

| First word | What it means | What to do |
|---|---|---|
| `PASS` | The server answered both requests correctly. | Go to "Ready for Checkpoint 2". |
| `BLOCKED` | No server answered. Nothing was tested. | See "If you see BLOCKED" below. |
| `FAIL` | The server answered, but an answer was wrong. The line lists each problem. | You changed no code, so this points to the setup. Stop the server, start it again, and run the command once more. |

#### If you see BLOCKED

Output recorded from a real run:

```text
BLOCKED
No server is accepting connections.
No server is accepting connections. This is not a pass.
```

`BLOCKED` means the validator found nothing listening at `127.0.0.1` on port 8000. It could not send a single request, so it tested nothing. It is not a pass, and it says nothing about the code.

There are two usual causes:

- The server is not running. Look at Terminal 1. If the server start line from Step 1 is not there, start the server again.
- The server stopped with an error. Read the last lines in Terminal 1. If they say that port 8000 is in use, close the other program that uses that port.

Then run the validator again.

### Ready for Checkpoint 2

You are ready when all four are true:

- Step 2 printed both tool names.
- Step 3 printed `RESULT status=placed order_id=ORD-10042`.
- Step 4 was refused, and the order was still `placed` afterwards.
- Step 5 printed a line that starts with `PASS CP1`.

To stop the server, click in Terminal 1 and press Ctrl+C. Each time you start it again, it loads the sample orders fresh.

One thing to expect later: after Checkpoint 2, `--checkpoint 1` no longer passes. The server will then refuse a call that has no token, and that is the correct behavior.

## If something goes wrong

| What you see | Likely cause | What to do |
|---|---|---|
| The Python check prints an error or another version | Python 3.12 is not installed | Install Python 3.12, then repeat "Check Python". |
| A command cannot find `.venv` or a file | The terminal is not in the repository folder | Change to the folder that contains this README. |
| The server says that port 8000 is in use | Another program has the port, or the server is already running in another window | Close the other program or window, then start the server again. |
| The client says it cannot reach the server | The server is not running | Start it in Terminal 1, as in Step 1. |
| The validator prints `BLOCKED` | The server is not running | See "If you see BLOCKED". |

## Protocol and versions

| Item | Value |
|---|---|
| MCP revision | 2026-07-28, stateless, no initialize handshake |
| Transport | Streamable HTTP |
| Endpoint | `http://127.0.0.1:8000/mcp` |
| Python used by the server, client, validator and token script | 3.12 |
| Python SDK pin | `mcp==2.3.0` |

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
