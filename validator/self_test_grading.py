# AI in Practice Hub | https://aiinpracticehub.com
"""Check the raw order_not_found grader against crafted responses.

Plain Python, no test framework. Exit 0 only when every verdict matches.
The shipped allowlist is the one approved `_meta` entry. A test-only field still proves the general allowlist logic.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from grading import raw_order_not_found_problems

ORDER_ID = "ORD-10044"
REQUEST_ID = 1
TEXT = f"No order {ORDER_ID} exists."
META_VALUE = {
    "io.modelcontextprotocol/serverInfo": {
        "name": "technova-order-assistant",
        "version": "",
    }
}
META_ENTRY = {"path": "result._meta", "present": True, "type": "object", "value": META_VALUE}
PROBE = [META_ENTRY, {"path": "result.labProbe", "present": True, "type": "boolean", "value": True}]


def _exact() -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": REQUEST_ID,
        "result": {
            "resultType": "complete",
            "content": [{"type": "text", "text": TEXT}],
            "structuredContent": {"error_code": "order_not_found", "message": TEXT},
            "isError": True,
            "_meta": copy.deepcopy(META_VALUE),
        },
    }


def _problems(body: dict[str, Any] | str, allowlist: list[dict[str, Any]] | None = None) -> list[str]:
    # Duplicate-member samples stay raw JSON. json.dumps would keep only one member.
    raw = body.encode("utf-8") if isinstance(body, str) else json.dumps(body).encode("utf-8")
    return raw_order_not_found_problems(
        status_code=200,
        content_type="application/json",
        raw_body=raw,
        request_id=REQUEST_ID,
        request_id_seen=True,
        order_id=ORDER_ID,
        allowlist=allowlist,
    )


def _with_duplicate(needle: str) -> str:
    text = json.dumps(_exact())
    if text.count(needle) != 1:
        raise RuntimeError(f"duplicate fixture could not find {needle}")
    return text.replace(needle, f"{needle}, {needle}", 1)


def _samples() -> list[tuple[str, dict[str, Any] | str, list[dict[str, Any]] | None, bool]]:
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
    missing_meta = copy.deepcopy(exact)
    del missing_meta["result"]["_meta"]
    changed_name = copy.deepcopy(exact)
    changed_name["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] = "other-server"
    changed_version = copy.deepcopy(exact)
    changed_version["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["version"] = "1.0.0"
    meta_list = copy.deepcopy(exact)
    meta_list["result"]["_meta"] = []
    server_info_string = copy.deepcopy(exact)
    server_info_string["result"]["_meta"]["io.modelcontextprotocol/serverInfo"] = "technova-order-assistant"
    extra_meta_key = copy.deepcopy(exact)
    extra_meta_key["result"]["_meta"]["extra"] = 1
    extra_server_info_key = copy.deepcopy(exact)
    extra_server_info_key["result"]["_meta"]["io.modelcontextprotocol/serverInfo"]["extra"] = 1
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
        ("_meta missing", missing_meta, None, False),
        ("serverInfo name changed", changed_name, None, False),
        ("serverInfo version changed", changed_version, None, False),
        ("_meta as a list", meta_list, None, False),
        ("serverInfo as a string", server_info_string, None, False),
        ("extra key inside _meta", extra_meta_key, None, False),
        ("extra key inside serverInfo", extra_server_info_key, None, False),
        ("duplicate isError", _with_duplicate('"isError": true'), None, False),
        ("duplicate error_code", _with_duplicate('"error_code": "order_not_found"'), None, False),
    ]


def main() -> int:
    failed = 0
    samples = _samples()
    for name, body, allowlist, should_pass in samples:
        problems = _problems(body, allowlist)
        passed = not problems
        verdict = "accept" if passed else "reject"
        print(f"{verdict} {name}")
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
