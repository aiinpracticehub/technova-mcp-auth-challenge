# TechNova Order Assistant: Authorization Challenge Lab

AI in Practice Hub.

TechNova sells to business customers, such as Northstar Office Supply and Harbor Hardware. Its Customer Support team uses an AI-powered Order Assistant to look up and cancel their orders. The assistant calls tools on a server through MCP (Model Context Protocol). That server is in this repository. It works, and it answers anyone who asks. In this lab you add the checks that decide who is calling, which tools they may use, and which customer's orders they may access.

The client and the server are provided, and you change selected parts of them. Employee sign-in and the issuing of tokens are outside this lab. A provided script creates test tokens. There is no AI model either. A small command-line client plays the assistant's part, so every run gives the same result.

Everything in this lab runs on your own computer. The tokens and keys it creates are test credentials for this lab only. Do not use them, or this server, in production.

For the business rules, the diagrams and the concepts, see the [lab page on AI in Practice Hub](https://aiinpracticehub.com/labs/mcp-authorization/).

## What you will do

| Checkpoint | What you do | What you learn |
|---|---|---|
| 1 | Run the provided server and client. Look up one order. | How a client calls a tool on an MCP server, and what comes back. |
| 2 | Make the client send a token. Make the server check it. | Sending a token and checking a token are two separate jobs. |
| 3 | Make the server check whether the caller may use a tool. | A valid token does not allow every action. |
| 4 | Make the server check whether the caller may access a particular order. | Permission to use a tool is not permission to use it on every order. |

This version of the guide covers Checkpoints 1 to 4.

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
.\.venv\Scripts\python -m pip install -c constraints.txt -r minter\requirements.txt -r validator\requirements.txt -r client\requirements.txt -r server\requirements.txt
```

macOS:

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -c constraints.txt -r minter/requirements.txt -r validator/requirements.txt -r client/requirements.txt -r server/requirements.txt
```

The last line should start with `Successfully installed`. You do this once. `constraints.txt` holds the exact versions this lab was tested with.

Output recorded from a real run. The line is shortened.

```text
Successfully installed PyJWT-2.10.1 ...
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

Output recorded from a real run:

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

Output recorded from a real run:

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

Output recorded from a real run:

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

Output recorded from a real run:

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

Output recorded from a real run:

```text
PASS CP1 HTTP/1.1 200 OK tools=['get_order_status', 'cancel_order'] call=HTTP/1.1 200 OK
```

`PASS CP1` confirms two things:

- Tool discovery works. The server lists both tools.
- One sample lookup succeeds. The server returns order `ORD-10042`.

`PASS CP1` does not confirm that the server is safe. The validator sent no token, and the server still answered. It also says nothing about cancellation. The cancel refusal is the separate manual step above. Checkpoints 2 to 4 are about access.

Each later run has a limit too:

- `--checkpoint 1`
  - **Establishes:** The server lists both tools and completes one lookup with no token
  - **Does not establish:** Anything about security, and nothing about cancellation
- `--checkpoint 2`
  - **Establishes:** Every token case is accepted or refused by the contract. A valid token reads an order. Cancellation is still off, and the stage-check order is unchanged.
  - **Does not establish:** That tool permissions or customers are enforced
- `--checkpoint 3`
  - **Establishes:** Scope decides each tool. A 403 takes precedence over any order-level result in the covered cases. Cancellation is still off.
  - **Does not establish:** That customers are enforced. Whether the lookup ran is established by reading the server code, not by this run.
- `--checkpoint 4`
  - **Establishes:** Customer matching on the covered cases, the fixed not-found response, the cancellation rule after the customer check, argument tampering, and one correct cancellation
  - **Does not establish:** That the token checks of run 2 still hold. It does not cover every possible customer claim.
- `--all`
  - **Establishes:** The finished server meets the contract on all 47 covered cases
  - **Does not establish:** That cancellation stayed off before Checkpoint 4. Timing, logs, and headers. That you wrote every part: much of the server is provided.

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

## Checkpoint 2: send a token and check it

Checkpoint 1's server answers anyone. In this checkpoint you make the client send a token, and you make the server check that token. A valid token can look up any order. Cancellation is still refused. Who may use a tool, and whose order it is, wait until later checkpoints.

`server/gate.py` is provided. You do not edit it. You change `client/client.py` and three places in `server/server.py`.

### Step 1. Stop the server

Where: Terminal 1.

If the Checkpoint 1 server is still running, click that terminal and press Ctrl+C. The next steps mint a token and change code. Start the server again only when this checkpoint says to.

### Step 2. Mint Maya's token

Where: Terminal 2, in the repository folder.

A token in this lab is a signed JSON Web Token (JWT). It carries claims, which are named values about the caller.

| Claim | What it holds | Where the server uses it |
|---|---|---|
| `iss` | Who issued the token | Checkpoint 2 |
| `aud` | Which server the token is for | Checkpoint 2 |
| `sub` | The employee's ID | Checkpoint 2. A cancellation in Checkpoint 4 also records it |
| `iat`, `exp` | When the token was issued, and when it expires | Checkpoint 2 |
| `scope` | The employee's tool permissions | Checkpoint 3. Checkpoint 2 refuses a `scope` only when it is present and is not a string. A token with no `scope` passes token validation and grants no tool permission |
| `customer_id` | The employee's assigned customer | Checkpoint 4 |

A signed JWT is readable. It is not encrypted. The signature lets the server confirm two things. The token was signed with the lab's test signing key, and nothing in it has changed since. The token generator keeps that private signing key. The server needs only the matching public key, `contract/public_key.pem`.

You mint a token in this step and write its validation in Step 4. For the three parts of a JWT and a decoded example, see [Understanding the JWT](https://aiinpracticehub.com/labs/mcp-authorization/#understanding-the-jwt) on the lab page.

Maya is the Customer Support Associate whose customer is Northstar. This command creates a test token for her and writes it to `token.txt`. It uses the token generator's defaults: `sub` `emp-100`, `scope` `tools.read` and `customer_id` `northstar`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py | Set-Content -Path token.txt -Encoding Ascii -NoNewline
```

macOS:

```bash
.venv/bin/python minter/mint_token.py > token.txt
```

The command prints the token into the file. Do not print the file, and do not commit it. To look inside a token, decode it locally with your JWT library or an offline decoder. Treat an access token as a credential, like a password. Never paste a test or production access token into a website.

Three things just happened:

1. The first run on this machine creates the test signing keys and `contract/public_key.pem`. They stay on this machine. They are not committed.
2. Later runs reuse those same keys. They do not replace a key that already exists.
3. The token lasts one hour. After that, mint a new one.

Output recorded from a real run:

```text
(no output; the token is in token.txt)
```

### Step 3. Make the client send the token

Where: `client/client.py`, in `run()`, at the comment that says token sending arrives with Checkpoint 2.

When `--token-file` is given, read that file with `read_token` and set `Authorization: Bearer <token>` on the shared HTTP client. Every request must carry it, including discovery.

### Step 4. Make the server check the token

Where: `server/server.py`.

You write three things. `server/gate.py` already loads the public key and sends the HTTP challenges.

1. Write `verify_token`. Call `decode_token` with the rules in the JWT section of `CONTRACT.md`. Refuse an empty `sub`, and a `scope` that is present but is not a string. Do not catch exceptions in this function.
2. Write `check_request`. Follow the Bearer challenges section of `CONTRACT.md`. A missing header and an invalid token are different refusals. Catch `jwt.PyJWTError` only.
3. In `build_app()`, put `AccessGate` in front of the MCP app and pass `check_request`.

The hints in `hints/checkpoint-02.md` say where to look. They do not contain the finished functions.

### Step 5. Start the server and look up ORD-10042

Where: Terminal 1 to start the server, Terminal 2 to call it.

Start the server the same way as Checkpoint 1.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python server\server.py
```

macOS:

```bash
.venv/bin/python server/server.py
```

Output recorded from a real run:

```text
Server ready at http://127.0.0.1:8000/mcp
```

In Terminal 2, look up `ORD-10042` with Maya's token.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
RESULT status=placed order_id=ORD-10042
```

The client exits with code 0. The server accepted the token and returned the order.

Run the same lookup with no token file.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
ERROR kind=unauthorized
```

The client exits with code 3. No token was sent, so the server refused the call.

### Step 6. See the gap

Where: Terminal 2.

Dana is outside Customer Support. She has no tool permission. Mint a token for her. The empty `--scope=` and `--customer-id=` are intentional. Her token carries `sub` `emp-001`, an empty `scope` and an empty `customer_id`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py --sub emp-001 --scope= --customer-id= | Set-Content -Path dana.token -Encoding Ascii -NoNewline
.\.venv\Scripts\python client\client.py --token-file dana.token --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python minter/mint_token.py --sub emp-001 --scope= --customer-id= > dana.token
.venv/bin/python client/client.py --token-file dana.token --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
RESULT status=placed order_id=ORD-10042
```

Dana's token is valid, and this checkpoint does not check tool permission yet, so she can read `ORD-10042`. She has no tool permission. Checkpoint 3 closes this gap. Do not commit `dana.token`.

### Step 7. Cancellation is still off

Where: Terminal 2.

Sam is a Customer Support Supervisor for Northstar. He may cancel orders later in the lab. He may not cancel one yet. His token carries `sub` `emp-200` and `scope` `tools.read tools.write`. The command leaves out `--customer-id`, so the default `northstar` applies.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py --sub emp-200 --scope "tools.read tools.write" | Set-Content -Path sam.token -Encoding Ascii -NoNewline
.\.venv\Scripts\python client\client.py --token-file sam.token --tool cancel_order --order-id ORD-10044
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
```

macOS:

```bash
.venv/bin/python minter/mint_token.py --sub emp-200 --scope "tools.read tools.write" > sam.token
.venv/bin/python client/client.py --token-file sam.token --tool cancel_order --order-id ORD-10044
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
```

Output recorded from a real run:

```text
ERROR kind=tool_error code=cancellation_not_enabled
RESULT status=processing order_id=ORD-10044
```

The cancel is refused. `ORD-10044` is still `processing`. Do not commit `sam.token`.

### Step 8. Run the validator

Where: Terminal 2. The server must still be running in Terminal 1.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint 2
.\.venv\Scripts\python validator\validate_client.py
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --checkpoint 2
.venv/bin/python validator/validate_client.py
```

Look for the following pass summaries. Each is the last line of one run in the recorded output below.

```text
PASSED 19
PASSED client smoke
```

<details>
<summary>Full output recorded from a real run</summary>

```text
PASS TV1 HTTP/1.1 401 Unauthorized
PASS TV1-list HTTP/1.1 401 Unauthorized
PASS TV2 HTTP/1.1 401 Unauthorized
PASS TV3 HTTP/1.1 401 Unauthorized
PASS TV4 HTTP/1.1 401 Unauthorized
PASS TV5 HTTP/1.1 401 Unauthorized
PASS TV6 HTTP/1.1 401 Unauthorized
PASS TV7 HTTP/1.1 401 Unauthorized
PASS TV8 HTTP/1.1 401 Unauthorized
PASS TV8-empty HTTP/1.1 401 Unauthorized
PASS TV9 HTTP/1.1 401 Unauthorized
PASS TV10 HTTP/1.1 401 Unauthorized
PASS TV11 HTTP/1.1 401 Unauthorized
PASS TV11-control HTTP/1.1 200 OK
PASS TV12 HTTP/1.1 401 Unauthorized
PASS TV13 HTTP/1.1 401 Unauthorized
PASS CP2-valid HTTP/1.1 200 OK
PASS ST1 HTTP/1.1 200 OK
PASS AD1 HTTP/1.1 200 OK
PASSED 19
PASS discover
PASS read
PASS cancel-tool-error
PASS missing-token
PASS forbidden
PASSED client smoke
```

</details>

Each `PASS` line is one case. TV means token validation, SC means scope, RB means customer and business rules, AD means authenticated discovery, ST means the stage check that cancellation is still off, and CP marks a checkpoint's plain success case. [`validator/test_cases/README.md`](validator/test_cases/README.md#case-reference) says in one line what each case sends and what it expects.

`--checkpoint 2` proves that every token case is accepted or refused by the contract's rules, that a valid token reads an order, and that cancellation is still switched off and ST1's order is unchanged. It does not prove that tool permissions or customers are enforced.

The client check proves that the client sends the token on every request and reports each outcome correctly. It does not prove that the server is correct. The client is graded against a fixture.

### Step 9. Ready for Checkpoint 3

You are ready when all of these are true:

- A lookup with `token.txt` prints `RESULT status=placed order_id=ORD-10042`.
- A lookup with no token prints `ERROR kind=unauthorized` and exits with code 3.
- Dana can still read `ORD-10042`. You can say why that is a gap.
- Sam's cancel of `ORD-10044` is refused, and the order is still `processing`.
- `--checkpoint 2` passes all 19 cases, and `validate_client.py` passes.

`--checkpoint 1` no longer passes. The server now refuses a call that has no token, and that is the correct behavior.

## Checkpoint 3: check the tool permission

Checkpoint 2 accepts any valid token. In this checkpoint you make the server check whether that token may use the requested tool, before the tool runs. A lookup needs `tools.read`. A cancel needs `tools.write`. A caller who has `tools.read` can read any order. Cancellation is still refused. Whose order it is waits until Checkpoint 4.

You change one place: `check_request` in `server/server.py`, after the token is valid and before `allow`. You do not change the client.

### Step 1. Stop the server

Where: Terminal 1.

If the Checkpoint 2 server is still running, click that terminal and press Ctrl+C.

The tokens from Checkpoint 2 last one hour. If they are older than that, mint them again with the same commands: [Maya](#step-2-mint-mayas-token), [Dana](#step-6-see-the-gap), and [Sam](#step-7-cancellation-is-still-off).

### Step 2. Check the tool permission

Where: `server/server.py`, in `check_request`, after the token is valid and before `allow`.

Read [How job responsibilities appear in the token](CONTRACT.md#how-job-responsibilities-appear-in-the-token) and [Bearer challenges](CONTRACT.md#bearer-challenges).

When `tool` is not `None`, look up the required scope in `SECURITY["tool_scopes"]`. The `scope` claim is a space-delimited string. Compare whole values. `tools.rea` does not grant `tools.read`. An absent or empty scope grants nothing, and unknown scope values are ignored. If the required scope is missing, return `refuse_insufficient_scope`. Use the token claim only. Do not use a role name, the employee file, or the tool arguments.

Discovery has no tool name, so `tool` is `None` and this check does not apply.

The hints in `hints/checkpoint-03.md` say where to look. They do not contain the finished lines.

### Step 3. Start the server

Where: Terminal 1.

Start the server the same way as Checkpoint 1.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python server\server.py
```

macOS:

```bash
.venv/bin/python server/server.py
```

Output recorded from a real run:

```text
Server ready at http://127.0.0.1:8000/mcp
```

### Step 4. Dana is refused now

Where: Terminal 2.

Dana is outside Customer Support. Her token is valid, and it has no scope. In Checkpoint 2 she could read `ORD-10042`. That was the gap. This checkpoint closes it.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file dana.token --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file dana.token --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
ERROR kind=forbidden
```

The client exits with code 4. The token is valid, and the tool permission is missing, so the server answers 403.

### Step 5. Maya reads but cannot cancel

Where: Terminal 2.

Maya is a Customer Support Associate for Northstar. Her token has `tools.read`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
RESULT status=placed order_id=ORD-10042
```

The client exits with code 0.

Her cancel uses the same token:

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool cancel_order --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool cancel_order --order-id ORD-10042
```

Output recorded from a real run:

```text
ERROR kind=forbidden
```

The client exits with code 4. `tools.read` does not grant `tools.write`.

Look up `ORD-10042` again with the same lookup command.

Output recorded from a real run:

```text
RESULT status=placed order_id=ORD-10042
```

The order is still `placed`. A refused cancel changes nothing.

### Step 6. Sam passes the permission check, and cancellation is still off

Where: Terminal 2.

Sam is a Customer Support Supervisor for Northstar. His token has `tools.read` and `tools.write`, so the permission check lets the cancel through. The server still refuses to cancel.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file sam.token --tool cancel_order --order-id ORD-10044
```

macOS:

```bash
.venv/bin/python client/client.py --token-file sam.token --tool cancel_order --order-id ORD-10044
```

Output recorded from a real run:

```text
ERROR kind=tool_error code=cancellation_not_enabled
```

The client exits with code 5.

Maya looks up the same order:

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
```

Output recorded from a real run:

```text
RESULT status=processing order_id=ORD-10044
```

The client exits with code 0. `ORD-10044` is still `processing`.

### Step 7. See the gap

Where: Terminal 2, from the lookup you just ran.

Maya works for Northstar, and `ORD-10044` belongs to Harbor. She just read it. `tools.read` allows any order. Checkpoint 4 closes this.

### Step 8. Run the validator

Where: Terminal 2. The server must still be running in Terminal 1.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint 3
.\.venv\Scripts\python validator\validate_server.py --checkpoint 2
.\.venv\Scripts\python validator\validate_client.py
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --checkpoint 3
.venv/bin/python validator/validate_server.py --checkpoint 2
.venv/bin/python validator/validate_client.py
```

Look for the following pass summaries. Each is the last line of one run in the recorded output below.

```text
PASSED 7
PASSED 19
PASSED client smoke
```

<details>
<summary>Full output recorded from a real run</summary>

```text
PASS TV1-list HTTP/1.1 401 Unauthorized
PASS ST1 HTTP/1.1 200 OK
PASS SC1 HTTP/1.1 403 Forbidden
PASS SC2 HTTP/1.1 200 OK
PASS SC3 HTTP/1.1 403 Forbidden
PASS SC3-unknown HTTP/1.1 403 Forbidden
PASS AD1 HTTP/1.1 200 OK
PASSED 7
PASS TV1 HTTP/1.1 401 Unauthorized
PASS TV1-list HTTP/1.1 401 Unauthorized
PASS TV2 HTTP/1.1 401 Unauthorized
PASS TV3 HTTP/1.1 401 Unauthorized
PASS TV4 HTTP/1.1 401 Unauthorized
PASS TV5 HTTP/1.1 401 Unauthorized
PASS TV6 HTTP/1.1 401 Unauthorized
PASS TV7 HTTP/1.1 401 Unauthorized
PASS TV8 HTTP/1.1 401 Unauthorized
PASS TV8-empty HTTP/1.1 401 Unauthorized
PASS TV9 HTTP/1.1 401 Unauthorized
PASS TV10 HTTP/1.1 401 Unauthorized
PASS TV11 HTTP/1.1 401 Unauthorized
PASS TV11-control HTTP/1.1 200 OK
PASS TV12 HTTP/1.1 401 Unauthorized
PASS TV13 HTTP/1.1 401 Unauthorized
PASS CP2-valid HTTP/1.1 200 OK
PASS ST1 HTTP/1.1 200 OK
PASS AD1 HTTP/1.1 200 OK
PASSED 19
PASS discover
PASS read
PASS cancel-tool-error
PASS missing-token
PASS forbidden
PASSED client smoke
```

</details>

`--checkpoint 3` proves that scope decides each tool, that a 403 takes precedence over any order-level result in the covered cases, and that cancellation is still switched off. It does not prove that customers are enforced. Whether the lookup ran is established by source review, not by the validator. `check_request` runs in the gate, before the request reaches the tool, so a 403 there means the lookup did not run.

`--checkpoint 2` still passes all 19 cases, with ST1 included. `validate_client.py` still passes. The client check grades the client against a fixture. It does not prove that the server is correct.

### Step 9. Ready for Checkpoint 4

You are ready when all of these are true:

- Dana's lookup of `ORD-10042` prints `ERROR kind=forbidden` and exits with code 4.
- Maya's lookup of `ORD-10042` prints `RESULT status=placed order_id=ORD-10042`, her cancel is forbidden, and the order is still `placed`.
- Sam's cancel of `ORD-10044` is `cancellation_not_enabled`, and Maya's lookup shows `processing`.
- `--checkpoint 3` passes all 7 cases, `--checkpoint 2` still passes all 19, and `validate_client.py` passes.

Maya can still read Harbor's order. That is the next gap.

## Checkpoint 4: check the customer

Checkpoint 3 decides which tool a caller may use. In this checkpoint you make the server check that the order belongs to that caller's customer. A lookup or a cancel for another customer gets the same not-found answer as a missing order. A cancel that passes the customer check then follows the cancellation rule. A permitted cancel changes the order in memory.

You write `customer_matches`, and you place that check in both tools. The starter provides the lookup and the cancellation code. The cancellation code runs only when your Checkpoint 4 code calls it.

### Step 1. Stop the server

Where: Terminal 1.

If the Checkpoint 3 server is still running, click that terminal and press Ctrl+C.

The tokens last one hour. If they are older than that, mint them again.

Maya, into `token.txt`. This is the default.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py | Set-Content -Path token.txt -Encoding Ascii -NoNewline
```

macOS:

```bash
.venv/bin/python minter/mint_token.py > token.txt
```

Sam, into `sam.token`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py --sub emp-200 --scope "tools.read tools.write" | Set-Content -Path sam.token -Encoding Ascii -NoNewline
```

macOS:

```bash
.venv/bin/python minter/mint_token.py --sub emp-200 --scope "tools.read tools.write" > sam.token
```

Priya is new. She is a Customer Support Associate for Harbor. Mint her token into `priya.token`. Her token carries `sub` `emp-101` and `customer_id` `harbor`. The command leaves out `--scope`, so the default `tools.read` applies.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python minter\mint_token.py --sub emp-101 --customer-id harbor | Set-Content -Path priya.token -Encoding Ascii -NoNewline
```

macOS:

```bash
.venv/bin/python minter/mint_token.py --sub emp-101 --customer-id harbor > priya.token
```

Do not print these files, and do not commit them.

These are the four test tokens in this lab.

| File | Employee | `sub` | `scope` | `customer_id` |
|---|---|---|---|---|
| `token.txt` | Maya | `emp-100` | `tools.read` | `northstar` |
| `dana.token` | Dana | `emp-001` | empty | empty |
| `sam.token` | Sam | `emp-200` | `tools.read tools.write` | `northstar` |
| `priya.token` | Priya | `emp-101` | `tools.read` | `harbor` |

Every token also carries `iss`, `aud`, `iat` and `exp`. The token generator sets them the same way each time.

### Step 2. Write customer_matches

Where: `server/server.py`, the `customer_matches` stub.

Read the matching rules in [`CONTRACT.md`](CONTRACT.md#jwt). The claim is used only when it is a non-empty string, and it is compared to the stored `customer_id` character for character. Do not trim, change case, normalize, coerce, or split. A missing or non-string claim, or claims of `None`, is `False`. Use the claims and the stored order only.

`customer_id` is not required for token validation. A missing or unusable `customer_id` does not by itself make a token invalid. After the token and tool permission checks pass, if the tool receives a valid order ID and finds that order, `customer_matches` returns `False` when the claim is missing or unusable. The caller receives the fixed `order_not_found` answer. Validator case RB8 covers a missing claim.

### Step 3. Place it in get_order_status

Where: `get_order_status`, after the lookup, at the comment that says Checkpoint 4 checks who may see this order.

If `customer_matches(current_claims(), order)` is false, return `order_not_found(order_id, REASON_CUSTOMER_MISMATCH)`.

### Step 4. Wire up cancel_order

Where: `cancel_order`. Replace the read-only refusal.

Call the provided `load_order`, and return its result when the order is missing. If `customer_matches(current_claims(), order)` is false, return `order_not_found(order_id, REASON_CUSTOMER_MISMATCH)`. Only then return `apply_cancellation(order)`, with that same order.

The starter's cancellation code is now reachable, and only through this check. Until this step, `cancel_order` loads no order.

### Step 5. Start the server, then look up orders as Maya

Where: Terminal 1 to start the server, Terminal 2 to call it.

Start the server the same way as Checkpoint 1.

Output recorded from a real run:

```text
Server ready at http://127.0.0.1:8000/mcp
```

Maya's customer is Northstar. Look up three orders.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-99999
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10044
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-99999
```

Output recorded from a real run:

```text
RESULT status=placed order_id=ORD-10042
ERROR kind=tool_error code=order_not_found
ERROR kind=tool_error code=order_not_found
```

The first command exits with code 0. The other two exit with code 5.

Terminal 1 shows why the two refusals differ. The caller does not see that difference.

Output recorded from a real run:

```text
customer does not match ORD-10044
no such order ORD-99999
```

`ORD-10044` belongs to Harbor, so Maya's customer does not match. `ORD-99999` is not an order. The reason stays on the server. The caller sees one answer.

### Step 6. Priya reads Harbor's order

Where: Terminal 2.

Priya's customer is Harbor, and her token has `tools.read`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file priya.token --tool get_order_status --order-id ORD-10044
```

macOS:

```bash
.venv/bin/python client/client.py --token-file priya.token --tool get_order_status --order-id ORD-10044
```

Output recorded from a real run:

```text
RESULT status=processing order_id=ORD-10044
```

The client exits with code 0. Her customer matches.

### Step 7. Sam and the order of the checks

Where: Terminal 2.

Sam may cancel, and his customer is Northstar. Cancel Harbor's delivered order first.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file sam.token --tool cancel_order --order-id ORD-10045
```

macOS:

```bash
.venv/bin/python client/client.py --token-file sam.token --tool cancel_order --order-id ORD-10045
```

Output recorded from a real run:

```text
ERROR kind=tool_error code=order_not_found
```

The client exits with code 5. Why is this not `not_cancellable`? The order is delivered, and a delivered order cannot be cancelled. The customer check runs first, so the cancellation rule never sees another customer's order.

Then cancel Northstar's already cancelled order.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file sam.token --tool cancel_order --order-id ORD-10046
```

macOS:

```bash
.venv/bin/python client/client.py --token-file sam.token --tool cancel_order --order-id ORD-10046
```

Output recorded from a real run:

```text
ERROR kind=tool_error code=not_cancellable
```

The client exits with code 5. This order is Sam's customer, and its status is not one that can be cancelled. Nothing is stored.

### Step 8. A permitted cancellation

Where: Terminal 2.

Sam cancels `ORD-10042`. It is Northstar's order, and its status is `placed`.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file sam.token --tool cancel_order --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file sam.token --tool cancel_order --order-id ORD-10042
```

Output recorded from a real run:

```text
RESULT status=cancelled order_id=ORD-10042
```

The client exits with code 0.

Maya looks it up again.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python client\client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

macOS:

```bash
.venv/bin/python client/client.py --token-file token.txt --tool get_order_status --order-id ORD-10042
```

Output recorded from a real run:

```text
RESULT status=cancelled order_id=ORD-10042
```

The client exits with code 0. The order is `cancelled`.

Orders live in memory. Restarting the server restores them from `fixtures/orders.json`.

### Step 9. Run the validator

Where: Terminal 1 and Terminal 2.

Restart the server before each run. One of the Checkpoint 4 cases, SC4, cancels `ORD-10042`. A second run on that changed order is not a fair test.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --checkpoint 4
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --checkpoint 4
```

Stop the server, start it again, then run the full set.

Windows (PowerShell):

```powershell
.\.venv\Scripts\python validator\validate_server.py --all
.\.venv\Scripts\python validator\validate_client.py
```

macOS:

```bash
.venv/bin/python validator/validate_server.py --all
.venv/bin/python validator/validate_client.py
```

Look for the following pass summaries. Each is the last line of one run in the recorded output below.

```text
PASSED 28
PASSED 47
PASSED client smoke
```

<details>
<summary>Full output recorded from a real run</summary>

```text
PASS TV1-list HTTP/1.1 401 Unauthorized
PASS AD1 HTTP/1.1 200 OK
PASS RB1 HTTP/1.1 200 OK
PASS RB2 HTTP/1.1 200 OK
PASS RB3 HTTP/1.1 200 OK
PASS RB4 HTTP/1.1 200 OK
PASS RB5 HTTP/1.1 200 OK
PASS RB6 HTTP/1.1 200 OK
PASS RB7 HTTP/1.1 200 OK
PASS RB7-cancel HTTP/1.1 200 OK
PASS RB8 HTTP/1.1 200 OK
PASS RB9 HTTP/1.1 200 OK
PASS RB9-empty HTTP/1.1 200 OK
PASS RB9-list HTTP/1.1 200 OK
PASS RB9-single HTTP/1.1 200 OK
PASS RB9-joined HTTP/1.1 200 OK
PASS RB9-prefix HTTP/1.1 200 OK
PASS RB9-padded HTTP/1.1 200 OK
PASS RB9-case HTTP/1.1 200 OK
PASS RB10 HTTP/1.1 200 OK
PASS RB10-type HTTP/1.1 200 OK
PASS RB10-missing HTTP/1.1 200 OK
PASS RB10b-i HTTP/1.1 200 OK
PASS RB10b-ii HTTP/1.1 200 OK
PASS RB10b-iii HTTP/1.1 403 Forbidden
PASS RB10b-iv HTTP/1.1 200 OK
PASS RB11 HTTP/1.1 200 OK
PASS SC4 HTTP/1.1 200 OK
PASSED 28
PASS TV1 HTTP/1.1 401 Unauthorized
PASS TV1-list HTTP/1.1 401 Unauthorized
PASS TV2 HTTP/1.1 401 Unauthorized
PASS TV3 HTTP/1.1 401 Unauthorized
PASS TV4 HTTP/1.1 401 Unauthorized
PASS TV5 HTTP/1.1 401 Unauthorized
PASS TV6 HTTP/1.1 401 Unauthorized
PASS TV7 HTTP/1.1 401 Unauthorized
PASS TV8 HTTP/1.1 401 Unauthorized
PASS TV8-empty HTTP/1.1 401 Unauthorized
PASS TV9 HTTP/1.1 401 Unauthorized
PASS TV10 HTTP/1.1 401 Unauthorized
PASS TV11 HTTP/1.1 401 Unauthorized
PASS TV11-control HTTP/1.1 200 OK
PASS TV12 HTTP/1.1 401 Unauthorized
PASS TV13 HTTP/1.1 401 Unauthorized
PASS SC1 HTTP/1.1 403 Forbidden
PASS SC2 HTTP/1.1 200 OK
PASS SC3 HTTP/1.1 403 Forbidden
PASS SC3-unknown HTTP/1.1 403 Forbidden
PASS AD1 HTTP/1.1 200 OK
PASS RB1 HTTP/1.1 200 OK
PASS RB2 HTTP/1.1 200 OK
PASS RB3 HTTP/1.1 200 OK
PASS RB4 HTTP/1.1 200 OK
PASS RB5 HTTP/1.1 200 OK
PASS RB6 HTTP/1.1 200 OK
PASS RB7 HTTP/1.1 200 OK
PASS RB7-cancel HTTP/1.1 200 OK
PASS RB8 HTTP/1.1 200 OK
PASS RB9 HTTP/1.1 200 OK
PASS RB9-empty HTTP/1.1 200 OK
PASS RB9-list HTTP/1.1 200 OK
PASS RB9-single HTTP/1.1 200 OK
PASS RB9-joined HTTP/1.1 200 OK
PASS RB9-prefix HTTP/1.1 200 OK
PASS RB9-padded HTTP/1.1 200 OK
PASS RB9-case HTTP/1.1 200 OK
PASS RB10 HTTP/1.1 200 OK
PASS RB10-type HTTP/1.1 200 OK
PASS RB10-missing HTTP/1.1 200 OK
PASS RB10b-i HTTP/1.1 200 OK
PASS RB10b-ii HTTP/1.1 200 OK
PASS RB10b-iii HTTP/1.1 403 Forbidden
PASS RB10b-iv HTTP/1.1 200 OK
PASS RB11 HTTP/1.1 200 OK
PASS SC4 HTTP/1.1 200 OK
PASSED 47
PASS discover
PASS read
PASS cancel-tool-error
PASS missing-token
PASS forbidden
PASSED client smoke
```

</details>

`--checkpoint 4` proves customer matching on the covered cases, the fixed `order_not_found` response, the cancellation rule after the customer check, argument tampering, and one correct cancellation. It does not prove that the token checks of run 2 still hold. Run `--all` for that. It does not prove every possible claim. Exact matching on inputs the cases do not cover is a source-review claim.

`--all` proves that the finished server meets the contract on all 47 covered cases. It does not prove that cancellation stayed off before Checkpoint 4. It does not prove timing, logs, or headers, and it does not prove that you wrote every part. Much of the server is provided.

`--checkpoint 2` and `--checkpoint 3` now fail ST1 alone, by design. On the finished server, Sam's cancel of `ORD-10044` is `order_not_found`, because that order belongs to another customer. Those runs expect `cancellation_not_enabled`.

### Step 10. Lab complete

You are done when all of these are true:

- Maya reads `ORD-10042`, and she is refused for `ORD-10044` and `ORD-99999` with one caller-facing answer.
- Priya reads `ORD-10044`.
- Sam's cancel of Harbor's delivered order is `order_not_found`, and his cancel of Northstar's cancelled order is `not_cancellable`.
- Sam's cancel of `ORD-10042` succeeds, and Maya then sees `cancelled`.
- `--checkpoint 4` passes 28 cases, `--all` passes 47, and `validate_client.py` passes.

The five checks the server makes, in order, and where each one runs:

1. A token was sent, and it is valid. `check_request` runs in the gate, before the tool. You wrote this check.
2. The token's scope allows this tool. That check is in the same function, still before the tool. You wrote this check.
3. The order exists. `load_order` runs first in the tool. The starter provides it.
4. The order belongs to the token's customer. That check is in the tool, after `load_order`. You wrote this check.
5. A cancel is allowed for this status. `apply_cancellation` runs only after the customer check. The starter provides it.

You wrote four pieces: the client sends the token, and the server makes checks 1, 2 and 4. Check 1 is authentication. Checks 2 and 4 are authorization: tool-level and order-level.

For what to read next, see [Going further](#going-further) and the references below.

## If something goes wrong

| What you see | Likely cause | What to do |
|---|---|---|
| The Python check prints an error or another version | Python 3.12 is not installed | Install Python 3.12, then repeat "Check Python". |
| A command cannot find `.venv` or a file | The terminal is not in the repository folder | Change to the folder that contains this README. |
| The server says that port 8000 is in use | Another program has the port, or the server is already running in another window | Close the other program or window, then start the server again. |
| The client says it cannot reach the server | The server is not running | Start it in Terminal 1, as in Step 1. |
| The validator prints `BLOCKED` | The server is not running | See "If you see BLOCKED". |
| The server prints that no public key exists yet | A token has not been minted on this machine | Mint a token, then start the server again. |
| The client prints `ERROR kind=unauthorized` for a token you minted earlier | The token lasted one hour and has expired | Mint a new token and run the command again. |
| `token.txt` or a `.token` file shows up as a new file | Git ignores these files | They stay on this machine. |
| The client prints that the token file is not plain text | The file is UTF-16 or is not UTF-8 text | Write it again with the mint command in Checkpoint 2. That command writes plain text. |
| `--checkpoint 4` fails because `ORD-10042` is already cancelled | A previous run cancelled that order in memory | Stop the server and start it again, then run the validator once. |
| `cancel_order` returns an unexpected tool error | `apply_cancellation` found no verified caller, because the gate is not in place | Put `AccessGate` back in `build_app`. No order changes in that case. |

## Protocol and versions

| Item | Value |
|---|---|
| MCP revision | 2026-07-28, stateless, no initialize handshake |
| Transport | Streamable HTTP |
| Endpoint | `http://127.0.0.1:8000/mcp` |
| Python used by the server, client, validator and token script | 3.12 |
| Python SDK pin | `mcp==2.3.0` |
| Tested package versions | `constraints.txt` |

## Going further

The five checks in this lab are the ones the contract requires for these two tools. [`CONTRACT.md`](CONTRACT.md) is the rule you can verify the server against. The references below are the specifications those rules come from. The [lab page](https://aiinpracticehub.com/labs/mcp-authorization/) has the bigger picture.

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
