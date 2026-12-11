# AI in Practice Hub | https://aiinpracticehub.com
"""Black-box server validator for the TechNova authorization lab.

The validator never resets the server. Restart the server to restore fixtures.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any

from grading import (
    advertised_schema_problems,
    error_code_problems,
    invalid_arguments_problems,
    raw_order_not_found_problems,
    success_problems,
    unchanged_problems,
    cancelled_problems,
    utc_z_datetime,
    www_problems,
)
from lab_runtime import ROOT, CallOutcome, issue_token, mcp_operation, orders_by_id

MATRIX_PATH = ROOT / "validator" / "test_cases" / "server_matrix.json"
RESTART = "restart your server, then re-run"


def selected_cases(mode: str) -> list[dict[str, Any]]:
    rows = json.loads(MATRIX_PATH.read_text(encoding="utf-8"))
    chosen = []
    for row in rows:
        if row.get("graded") is False or row.get("runner") == "checkpoint_1":
            continue
        if mode == "all" and row.get("all"):
            chosen.append(row)
        elif mode != "all" and int(mode) in row.get("checkpoints", []):
            chosen.append(row)
    return sorted(chosen, key=lambda row: row["order"])


def _http_problems(outcome: CallOutcome, expected: int) -> list[str]:
    problems = []
    if outcome.status_code != expected:
        problems.append(f"HTTP status is {outcome.status_code!r}, expected {expected}")
    if not outcome.from_extensions or not outcome.status_line:
        problems.append("HTTP status line was not captured from the transport")
    return problems


_READ_FIELDS = ("order_id", "status", "customer_id", "placed_at", "last_updated", "cancelled_by", "cancelled_at")


def _structured_dict(body: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(body, dict):
        return None
    if "structuredContent" in body:
        value = body.get("structuredContent")
    else:
        value = body.get("structured_content")
    return value if isinstance(value, dict) else None


def read_back_problems(
    outcome: CallOutcome,
    canonical: dict[str, Any],
    *,
    expect: str,
    cancelled_by: str | None = None,
) -> list[str]:
    """Grade a verification read with the full success envelope and field checks."""
    problems = _http_problems(outcome, 200)
    if expect == "unchanged":
        expected = {field: canonical[field] for field in _READ_FIELDS}
        problems.extend(success_problems(outcome.body, expected, None))
        structured = _structured_dict(outcome.body)
        if structured is not None:
            problems.extend(unchanged_problems(structured, canonical))
        return problems
    if expect != "cancelled":
        return problems + [f"unknown verifier expectation {expect}"]
    expected = {
        "order_id": canonical["order_id"],
        "status": "cancelled",
        "customer_id": canonical["customer_id"],
        "placed_at": canonical["placed_at"],
        "cancelled_by": cancelled_by,
    }
    problems.extend(success_problems(outcome.body, expected, None))
    structured = _structured_dict(outcome.body)
    if structured is None:
        return problems
    for field in ("last_updated", "cancelled_at"):
        if field not in structured:
            problems.append(f"structuredContent.{field} is missing")
    problems.extend(cancelled_problems(structured, canonical, cancelled_by or ""))
    return problems


def grade_case(case: dict[str, Any], outcome: CallOutcome) -> list[str]:
    expect = case["expect"]
    if expect.get("kind") == "error" and expect.get("error_code") == "order_not_found":
        problems = []
        if not outcome.from_extensions or not outcome.status_line:
            problems.append("HTTP status line was not captured from the transport")
        arguments = case.get("arguments") if isinstance(case.get("arguments"), dict) else {}
        order_id = arguments.get("order_id")
        problems.extend(
            raw_order_not_found_problems(
                status_code=outcome.status_code,
                content_type=outcome.content_type,
                raw_body=outcome.raw_body,
                request_id=outcome.request_id,
                request_id_seen=outcome.request_id_seen,
                order_id=order_id if isinstance(order_id, str) else "",
            )
        )
        return problems
    problems = _http_problems(outcome, expect["http"])
    form = expect.get("www")
    if form:
        problems.extend(www_problems(outcome.www_authenticate, form, expect.get("scope")))
    kind = expect.get("kind")
    if kind == "success":
        problems.extend(success_problems(outcome.body, expect.get("structured"), expect.get("required")))
    elif kind == "error":
        problems.extend(error_code_problems(outcome.body, expect["error_code"]))
    elif kind == "invalid_arguments":
        problems.extend(invalid_arguments_problems(outcome.body))
    elif kind == "discovery":
        problems.extend(advertised_schema_problems(outcome.body))
    if expect.get("cancelled_at") == "present" and isinstance(outcome.body, dict):
        stamp = (outcome.body.get("structuredContent") or {}).get("cancelled_at")
        if utc_z_datetime(stamp) is None:
            problems.append(f"cancelled_at is {stamp!r}")
    return problems


async def _read_record(endpoint: str, reader: str, order_id: str, now: int) -> tuple[CallOutcome, dict[str, Any] | None]:
    readers = {
        "emp-100": {"sub": "emp-100", "scope": "tools.read", "customer_id": "northstar"},
        "emp-101": {"sub": "emp-101", "scope": "tools.read", "customer_id": "harbor"},
        "emp-200": {"sub": "emp-200", "scope": "tools.read tools.write", "customer_id": "northstar"},
        "emp-201": {"sub": "emp-201", "scope": "tools.read tools.write", "customer_id": "harbor"},
    }
    outcome = await mcp_operation(
        issue_token(readers[reader], now=now),
        tool="get_order_status",
        arguments={"order_id": order_id},
        endpoint=endpoint,
    )
    structured = None
    if isinstance(outcome.body, dict) and isinstance(outcome.body.get("structuredContent"), dict):
        structured = outcome.body["structuredContent"]
    return outcome, structured


async def canonical_precondition(endpoint: str, now: int) -> str | None:
    canonical = orders_by_id()
    plan = [
        ("ORD-10042", "emp-100"),
        ("ORD-10043", "emp-100"),
        ("ORD-10046", "emp-100"),
        ("ORD-10044", "emp-101"),
        ("ORD-10045", "emp-101"),
    ]
    for order_id, reader in plan:
        outcome, _structured = await _read_record(endpoint, reader, order_id, now)
        if outcome.blocked:
            return outcome.detail or "No server is accepting connections."
        if read_back_problems(outcome, canonical[order_id], expect="unchanged"):
            return RESTART
    return None


async def run_checkpoint_one(endpoint: str) -> int:
    listed = await mcp_operation(None, tool=None, arguments=None, endpoint=endpoint)
    if listed.blocked:
        print("BLOCKED")
        print(listed.detail or "No server is accepting connections.")
        print("No server is accepting connections. This is not a pass.")
        return 1
    problems = []
    if listed.detail:
        problems.append(listed.detail)
    problems.extend(_http_problems(listed, 200))
    tools = []
    if isinstance(listed.body, dict):
        tools = [item.get("name") for item in listed.body.get("tools") or []]
    if "get_order_status" not in tools or "cancel_order" not in tools:
        problems.append(f"tools/list returned {tools!r}")
    called = await mcp_operation(
        None,
        tool="get_order_status",
        arguments={"order_id": "ORD-10042"},
        endpoint=endpoint,
    )
    if called.blocked:
        print("BLOCKED")
        print(called.detail or "No server is accepting connections.")
        print("No server is accepting connections. This is not a pass.")
        return 1
    if called.detail:
        problems.append(called.detail)
    problems.extend(_http_problems(called, 200))
    problems.extend(success_problems(called.body, None, ["order_id"]))
    if isinstance(called.body, dict):
        structured = called.body.get("structuredContent") or {}
        if isinstance(structured, dict) and structured.get("order_id") != "ORD-10042":
            problems.append("checkpoint 1 call did not return ORD-10042")
    if problems:
        print("FAIL CP1 " + "; ".join(problems))
        return 1
    print(f"PASS CP1 {listed.status_line} tools={tools} call={called.status_line}")
    return 0


async def run_cases(cases: list[dict[str, Any]], endpoint: str, *, check_canonical: bool) -> int:
    now = int(time.time())
    if check_canonical:
        precondition = await canonical_precondition(endpoint, now)
        if precondition:
            if precondition == RESTART:
                print(RESTART)
                return 2
            print("BLOCKED")
            print(precondition)
            print("No server is accepting connections. This is not a pass.")
            return 1
    failed = 0
    canonical = orders_by_id()
    captured: list[dict[str, Any]] = []
    capture_path = os.environ.get("TECHNOVA_LAB_CAPTURE")
    for case in cases:
        now = int(time.time())
        token = issue_token(case.get("token"), now=now)
        if case.get("method") == "tools/list":
            outcome = await mcp_operation(token, tool=None, arguments=None, endpoint=endpoint)
        else:
            outcome = await mcp_operation(
                token,
                tool=case["tool"],
                arguments=case.get("arguments") or {},
                endpoint=endpoint,
            )
        if outcome.blocked:
            print("BLOCKED")
            print(f"{case['id']} {outcome.detail}")
            print("No server is accepting connections. This is not a pass.")
            return 1
        problems = grade_case(case, outcome)
        if outcome.detail:
            problems.append(outcome.detail)
        after = case.get("after")
        if after and not problems:
            read, _structured = await _read_record(endpoint, after["read_as"], after["order_id"], now)
            if read.blocked:
                print("BLOCKED")
                print(f"{case['id']} verifier {read.detail}")
                print("No server is accepting connections. This is not a pass.")
                return 1
            problems.extend(
                read_back_problems(
                    read,
                    canonical[after["order_id"]],
                    expect=after["expect"],
                    cancelled_by=after.get("cancelled_by"),
                )
            )
        if capture_path:
            raw_text = None
            if isinstance(outcome.raw_body, bytes):
                raw_text = outcome.raw_body.decode("utf-8", errors="replace")
            captured.append(
                {
                    "id": case["id"],
                    "problems": problems,
                    "status_code": outcome.status_code,
                    "www_authenticate": outcome.www_authenticate,
                    "content_type": outcome.content_type,
                    "request_id": outcome.request_id,
                    "request_id_seen": outcome.request_id_seen,
                    "raw_body": raw_text,
                    "sdk_body": outcome.body,
                    "mcp_error": outcome.mcp_error,
                    "detail": outcome.detail,
                }
            )
        if problems:
            failed += 1
            print(f"FAIL {case['id']} " + "; ".join(problems))
        else:
            print(f"PASS {case['id']} {outcome.status_line}")
    if capture_path:
        destination = Path(capture_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(captured, indent=2) + "\n", encoding="utf-8")
    if failed:
        print(f"FAILED {failed} of {len(cases)}")
        return 1
    print(f"PASSED {len(cases)}")
    return 0


def require_loopback(endpoint: str) -> str:
    """Accept only an HTTP server on this machine. The validator must not call a remote host."""
    parsed = urllib.parse.urlparse(endpoint)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "http" or host not in {"127.0.0.1", "localhost"} or parsed.username or parsed.password:
        print(
            "The validator only connects to a server on this machine (http://127.0.0.1 or http://localhost).",
            file=sys.stderr,
        )
        return ""
    return endpoint


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Grade a TechNova MCP server without resetting it.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--checkpoint", type=int, choices=(1, 2, 3, 4))
    group.add_argument("--all", action="store_true")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8000/mcp")
    args = parser.parse_args(argv)
    endpoint = require_loopback(args.endpoint)
    if not endpoint:
        return 2
    if args.checkpoint == 1:
        return asyncio.run(run_checkpoint_one(endpoint))
    mode = "all" if args.all else str(args.checkpoint)
    cases = selected_cases(mode)
    check_canonical = bool(args.all or args.checkpoint == 4)
    return asyncio.run(run_cases(cases, endpoint, check_canonical=check_canonical))


if __name__ == "__main__":
    raise SystemExit(main())
