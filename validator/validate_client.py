# AI in Practice Hub | https://aiinpracticehub.com
"""Grade the reader's Python client against a local request-capture fixture.

The fixture records headers and returns canned MCP responses. It is not a
second server implementation and it does not reset anything.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import tempfile
import time
from pathlib import Path

import httpx2
import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from lab_runtime import ROOT, issue_token

CLIENT = ROOT / "client" / "client.py"
SMOKE_PATH = ROOT / "validator" / "test_cases" / "client_smoke.json"
REALM = 'Bearer realm="technova-order-assistant"'


def _captured_request(authorization: str | None, header_method: str | None, header_name: str | None, body: object) -> dict:
    method = header_method
    name = None
    order_id = None
    order_present = False
    name_mismatch = False
    if isinstance(body, dict):
        method = body.get("method") or header_method
        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        # The graded tool is params.name. Mcp-Name is a cross-check and does not fill in a missing name.
        if isinstance(params.get("name"), str):
            name = params["name"]
        arguments = params.get("arguments") if isinstance(params.get("arguments"), dict) else None
        if isinstance(arguments, dict):
            order_present = "order_id" in arguments
            order_id = arguments.get("order_id")
    if isinstance(header_name, str) and name is not None and header_name != name:
        name_mismatch = True
    return {
        "authorization": authorization,
        "mcp_method": header_method,
        "method": method,
        "name": name,
        "name_mismatch": name_mismatch,
        "order_id": order_id,
        "order_present": order_present,
    }


def smoke_request_problems(records: list[dict], expected: dict) -> list[str]:
    """Grade the primary client request. A trailing tools/list after tools/call is ignored."""
    problems = []
    for record in records:
        if record.get("name_mismatch"):
            problems.append("Mcp-Name does not match params.name")
    method = expected["method"]
    graded = []
    for record in records:
        if method == "tools/call" and record.get("method") == "tools/list":
            # The SDK's trailing tools/list fetches the output schema. It is not the graded call.
            continue
        graded.append(record)
    if not graded:
        problems.append("primary request is missing")
        return problems
    tool = expected.get("tool")
    expect_order = "order_id" in expected
    for record in graded:
        if record.get("method") != method:
            problems.append(f"method is {record.get('method')!r}")
        if tool is not None and record.get("name") != tool:
            problems.append(f"tool is {record.get('name')!r}")
        if expect_order and (not record.get("order_present") or record.get("order_id") != expected["order_id"]):
            problems.append(f"order_id is {record.get('order_id')!r}")
    return problems


def _tool_result(call_id: object, *, error_code: str | None) -> dict:
    if error_code:
        result = {
            "content": [{"type": "text", "text": "Order ORD-10043 is not cancellable (shipped)."}],
            "structuredContent": {
                "error_code": error_code,
                "message": "Order ORD-10043 is not in a cancellable status.",
            },
            "isError": True,
            "resultType": "complete",
        }
    else:
        result = {
            "content": [{"type": "text", "text": "Order ORD-10042 is placed (northstar)."}],
            "structuredContent": {
                "order_id": "ORD-10042",
                "status": "placed",
                "customer_id": "northstar",
                "placed_at": "2026-11-20T14:03:00Z",
                "last_updated": "2026-11-20T14:03:00Z",
                "cancelled_by": None,
                "cancelled_at": None,
            },
            "isError": False,
            "resultType": "complete",
        }
    return {"jsonrpc": "2.0", "id": call_id, "result": result}


def _list_result(call_id: object) -> dict:
    schema = {
        "type": "object",
        "properties": {"order_id": {"type": "string", "pattern": "^ORD-[0-9]{5}$"}},
        "required": ["order_id"],
    }
    return {
        "jsonrpc": "2.0",
        "id": call_id,
        "result": {
            "tools": [
                {
                    "name": "get_order_status",
                    "description": "Return the current status of a TechNova order the caller is authorized to view.",
                    "inputSchema": schema,
                },
                {
                    "name": "cancel_order",
                    "description": "Cancel a TechNova order the caller is authorized to cancel.",
                    "inputSchema": schema,
                },
            ],
            # A complete tools/list on revision 2026-07-28 must carry caching hints. Zero means immediately stale, and public fits a list that is the same for every caller.
            "ttlMs": 0,
            "cacheScope": "public",
            "resultType": "complete",
        },
    }


class CaptureFixture:
    def __init__(self) -> None:
        self.mode = "success"
        self.records: list[dict] = []

    def app(self) -> Starlette:
        return Starlette(routes=[Route("/mcp", self.handle, methods=["POST"])])

    async def handle(self, request: Request) -> Response:
        authorization = request.headers.get("authorization")
        raw = await request.body()
        body = None
        if raw:
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = None
        self.records.append(
            _captured_request(authorization, request.headers.get("mcp-method"), request.headers.get("mcp-name"), body)
        )
        if not authorization:
            return Response(status_code=401, headers={"WWW-Authenticate": REALM})
        if self.mode == "forbidden":
            challenge = (
                'Bearer realm="technova-order-assistant", error="insufficient_scope", '
                'scope="tools.write", error_description="Scope tools.write required for cancel_order"'
            )
            return Response(status_code=403, headers={"WWW-Authenticate": challenge})
        if not isinstance(body, dict):
            return JSONResponse({"error": "invalid_request"}, status_code=400)
        call_id = body.get("id")
        method = body.get("method")
        if method == "tools/list":
            return JSONResponse(_list_result(call_id))
        params = body.get("params") if isinstance(body.get("params"), dict) else {}
        name = params.get("name")
        if name == "cancel_order":
            return JSONResponse(_tool_result(call_id, error_code="not_cancellable"))
        return JSONResponse(_tool_result(call_id, error_code=None))


async def _serve(fixture: CaptureFixture, port: int) -> tuple[uvicorn.Server, asyncio.Task]:
    config = uvicorn.Config(fixture.app(), host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    task = asyncio.create_task(server.serve())
    for _ in range(50):
        try:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
        except OSError:
            await asyncio.sleep(0.05)
            continue
        writer.close()
        await writer.wait_closed()
        return server, task
    server.should_exit = True
    await task
    raise RuntimeError(f"capture fixture did not listen on {port}")


async def _stop(server: uvicorn.Server, task: asyncio.Task) -> None:
    server.should_exit = True
    await task


def _grade_process(case: dict, code: int, stdout: str, records: list[dict], token: str | None) -> list[str]:
    problems = []
    if code != case["exit_code"]:
        problems.append(f"exit {code}, expected {case['exit_code']}")
    line = stdout.strip()
    if line != case["stdout"]:
        problems.append(f"stdout is {line!r}")
    if not records:
        problems.append("client made no MCP request")
        return problems
    if case["require_bearer"]:
        expected = f"Bearer {token}"
        for record in records:
            if record["authorization"] != expected:
                problems.append("a captured MCP request did not carry the bearer token")
                break
    else:
        for record in records:
            if record["authorization"]:
                problems.append("missing-token request carried Authorization")
                break
    request = case.get("request")
    if request:
        problems.extend(smoke_request_problems(records, request))
    return problems


async def run_smoke(port: int, client: Path = CLIENT) -> int:
    fixture = CaptureFixture()
    server, task = await _serve(fixture, port)
    token = issue_token({"sub": "emp-100", "scope": "tools.read", "customer_id": "northstar"}, now=int(time.time()))
    failed = 0
    try:
        cases = json.loads(SMOKE_PATH.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp_dir:
            token_path = Path(temp_dir) / "token.txt"
            token_path.write_text(token + "\n", encoding="utf-8")
            for case in cases:
                fixture.mode = case["mode"]
                fixture.records.clear()
                command = [sys.executable, str(client), "--endpoint", f"http://127.0.0.1:{port}/mcp", *case["args"]]
                if case["token"]:
                    command.extend(["--token-file", str(token_path)])
                process = await asyncio.create_subprocess_exec(
                    *command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, _stderr = await asyncio.wait_for(process.communicate(), 30)
                problems = _grade_process(case, process.returncode or 0, stdout.decode("utf-8", "replace"), list(fixture.records), token)
                if problems:
                    failed += 1
                    print(f"FAIL {case['id']} " + "; ".join(problems))
                else:
                    print(f"PASS {case['id']}")
    finally:
        await _stop(server, task)
    if failed:
        print(f"FAILED {failed}")
        return 1
    print("PASSED client smoke")
    return 0


async def fixture_self_check(port: int) -> None:
    """Prove the fixture records a bearer header and rejects a missing one."""
    fixture = CaptureFixture()
    server, task = await _serve(fixture, port)
    try:
        async with httpx2.AsyncClient(timeout=httpx2.Timeout(5.0)) as http:
            missing = await http.post(f"http://127.0.0.1:{port}/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            if missing.status_code != 401 or "error=" in (missing.headers.get("www-authenticate") or ""):
                raise AssertionError("missing token was not a 401 without error")
            present = await http.post(
                f"http://127.0.0.1:{port}/mcp",
                headers={"Authorization": "Bearer synthetic-token"},
                json={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_order_status", "arguments": {"order_id": "ORD-10042"}}},
            )
            body = present.json()
            if present.status_code != 200 or body["result"]["isError"] is not False:
                raise AssertionError("authorized canned read did not succeed")
            recorded = fixture.records[-1]
            if recorded["authorization"] != "Bearer synthetic-token":
                raise AssertionError("fixture did not record the bearer token")
            if recorded["method"] != "tools/call" or recorded["name"] != "get_order_status" or recorded["order_id"] != "ORD-10042":
                raise AssertionError("fixture did not record method, tool name, and order_id")
    finally:
        await _stop(server, task)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grade the TechNova Python client starter.")
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--client", default=str(CLIENT))
    args = parser.parse_args(argv)
    try:
        return asyncio.run(run_smoke(args.port, Path(args.client)))
    except OSError as exc:
        print(f"BLOCKED capture fixture: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
