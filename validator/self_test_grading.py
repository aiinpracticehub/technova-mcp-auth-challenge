# AI in Practice Hub | https://aiinpracticehub.com
"""Check the raw order_not_found grader against crafted responses.

Plain Python, no test framework. Exit 0 only when every verdict matches.
The shipped allowlist stays empty. Allowlist behavior uses a test-only list.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from grading import raw_order_not_found_problems

ORDER_ID = "ORD-10044"
REQUEST_ID = 1
TEXT = f"No order {ORDER_ID} exists."
PROBE = [{"path": "result.labProbe", "present": True, "type": "boolean", "value": True}]


def _exact() -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": REQUEST_ID,
        "result": {
            "resultType": "complete",
            "content": [{"type": "text", "text": TEXT}],
            "structuredContent": {"error_code": "order_not_found", "message": TEXT},
            "isError": True,
        },
    }


def _problems(body: dict[str, Any], allowlist: list[dict[str, Any]] | None = None) -> list[str]:
    return raw_order_not_found_problems(
        status_code=200,
        content_type="application/json",
        raw_body=json.dumps(body).encode("utf-8"),
        request_id=REQUEST_ID,
        request_id_seen=True,
        order_id=ORDER_ID,
        allowlist=allowlist,
    )


def _samples() -> list[tuple[str, dict[str, Any], list[dict[str, Any]] | None, bool]]:
    exact = _exact()
    extra_structured = copy.deepcopy(exact)
    extra_structured["result"]["structuredContent"]["reason"] = "customer"
    extra_block = copy.deepcopy(exact)
    extra_block["result"]["content"].append({"type": "text", "text": TEXT})
    extra_member = copy.deepcopy(exact)
    extra_member["result"]["content"][0]["annotations"] = {"audience": ["user"]}
    metadata = copy.deepcopy(exact)
    metadata["result"]["_meta"] = {"source": "lab"}
    # Text alone. The message stays the fixed sentence, so this failure is the text.
    different_text = copy.deepcopy(exact)
    different_text["result"]["content"][0]["text"] = "Order ORD-10044 belongs to another customer."
    # Message alone. The text stays correct, so this failure is the message.
    different_message = copy.deepcopy(exact)
    different_message["result"]["structuredContent"]["message"] = "Order ORD-10044 belongs to another customer."
    record_derived = copy.deepcopy(exact)
    record_derived["result"]["content"][0]["text"] = "No order ORD-10044 exists (processing)."
    other_order = copy.deepcopy(exact)
    other_order["result"]["content"][0]["text"] = "No order ORD-10045 exists."
    protocol_error = {
        "jsonrpc": "2.0",
        "id": REQUEST_ID,
        "error": {"code": -32603, "message": TEXT},
    }
    changed_probe = copy.deepcopy(exact)
    changed_probe["result"]["labProbe"] = False
    accepted_probe = copy.deepcopy(exact)
    accepted_probe["result"]["labProbe"] = True
    unknown_result = copy.deepcopy(exact)
    unknown_result["result"]["note"] = "extra"
    unknown_top = copy.deepcopy(exact)
    unknown_top["trace"] = "extra"
    wrong_id = copy.deepcopy(exact)
    wrong_id["id"] = "1"
    return [
        ("exact", exact, None, True),
        ("allowlisted field", accepted_probe, PROBE, True),
        ("extra structuredContent member", extra_structured, None, False),
        ("extra content block", extra_block, None, False),
        ("extra content member", extra_member, None, False),
        ("metadata", metadata, None, False),
        ("different text", different_text, None, False),
        ("different message", different_message, None, False),
        ("record-derived text", record_derived, None, False),
        ("different order number", other_order, None, False),
        ("protocol error", protocol_error, None, False),
        ("allowlisted field changed", changed_probe, PROBE, False),
        ("unknown result member", unknown_result, None, False),
        ("unknown top-level member", unknown_top, None, False),
        ("response id type", wrong_id, None, False),
    ]


def main() -> int:
    failed = 0
    samples = _samples()
    for name, body, allowlist, should_pass in samples:
        problems = _problems(body, allowlist)
        passed = not problems
        if passed != should_pass:
            failed += 1
            print(f"FAIL {name} expected_pass={should_pass} problems={problems}")
    if failed:
        print(f"FAILED {failed} of {len(samples)}")
        return 1
    print(f"PASSED {len(samples)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
