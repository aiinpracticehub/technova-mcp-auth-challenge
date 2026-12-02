# AI in Practice Hub | https://aiinpracticehub.com
"""Pure checks for HTTP challenges and MCP tool results.

Empty return lists mean the observed value matches the contract.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

REALM = "technova-order-assistant"
TRACKED_FIELDS = ("status", "cancelled_by", "cancelled_at", "last_updated")


def parse_www_authenticate(header: str | None) -> dict[str, str]:
    if header is None or not str(header).strip():
        return {}
    text = str(header).strip()
    if not text.lower().startswith("bearer"):
        return {"_scheme": "other"}
    params = {"_scheme": "bearer"}
    rest = text[6:].strip()
    index = 0
    while index < len(rest):
        while index < len(rest) and rest[index] in " ,":
            index += 1
        if index >= len(rest):
            break
        equals = rest.find("=", index)
        if equals < 0:
            break
        key = rest[index:equals].strip().lower()
        index = equals + 1
        if index < len(rest) and rest[index] == '"':
            index += 1
            end = rest.find('"', index)
            if end < 0:
                value = rest[index:]
                index = len(rest)
            else:
                value = rest[index:end]
                index = end + 1
        else:
            end = rest.find(",", index)
            if end < 0:
                end = len(rest)
            value = rest[index:end].strip()
            index = end
        params[key] = value
    return params


def www_problems(header: str | None, form: str, scope: str | None = None) -> list[str]:
    params = parse_www_authenticate(header)
    problems: list[str] = []
    if params.get("_scheme") != "bearer":
        problems.append("WWW-Authenticate scheme is not Bearer")
    if params.get("realm") != REALM:
        problems.append(f"realm is {params.get('realm')!r}")
    error = params.get("error")
    if form == "missing_credentials":
        if error is not None:
            problems.append("missing-credentials challenge includes error")
    elif form == "invalid_token":
        if error != "invalid_token":
            problems.append(f"error is {error!r}")
    elif form == "insufficient_scope":
        if error != "insufficient_scope":
            problems.append(f"error is {error!r}")
        if params.get("scope") != scope:
            problems.append(f"scope is {params.get('scope')!r}")
    else:
        problems.append(f"unknown challenge form {form}")
    return problems


def content_problems(content: Any) -> list[str]:
    # Live grading uses CallToolResult.model_dump dicts; mcp 2.3.0 TextContent.text is a required str, so this is defense-in-depth on that path and load-bearing for raw dicts.
    if not isinstance(content, list) or not content:
        return ["content is missing or empty"]
    problems = []
    for index, block in enumerate(content):
        if not isinstance(block, dict) or not isinstance(block.get("type"), str) or not block.get("type"):
            problems.append(f"content[{index}] is not a typed block")
            continue
        if block.get("type") == "text" and not isinstance(block.get("text"), str):
            problems.append(f"content[{index}] text is missing")
    return problems


def _structured(body: dict[str, Any]) -> Any:
    if "structuredContent" in body:
        return body.get("structuredContent")
    return body.get("structured_content")


def tool_result_problems(body: dict[str, Any] | None, *, is_error: bool) -> list[str]:
    if not isinstance(body, dict):
        return ["tool result body is missing"]
    problems = []
    if body.get("resultType") != "complete":
        problems.append(f"resultType is {body.get('resultType')!r}")
    if body.get("isError") is not is_error:
        problems.append(f"isError is {body.get('isError')!r}")
    problems.extend(content_problems(body.get("content")))
    return problems


def success_problems(body: dict[str, Any] | None, expected: dict[str, Any] | None, required: list[str] | None) -> list[str]:
    problems = tool_result_problems(body, is_error=False)
    if not isinstance(body, dict):
        return problems
    structured = _structured(body)
    if not isinstance(structured, dict):
        return problems + ["structuredContent is missing"]
    keys = required or []
    if expected:
        keys = list(expected)
    for key in keys:
        if key not in structured:
            problems.append(f"structuredContent.{key} is missing")
        elif expected and structured.get(key) != expected[key]:
            problems.append(f"structuredContent.{key} is {structured.get(key)!r}")
    return problems


def error_code_problems(body: dict[str, Any] | None, error_code: str) -> list[str]:
    problems = tool_result_problems(body, is_error=True)
    if not isinstance(body, dict):
        return problems
    structured = _structured(body)
    if not isinstance(structured, dict) or structured.get("error_code") != error_code:
        found = structured.get("error_code") if isinstance(structured, dict) else None
        problems.append(f"error_code is {found!r}")
    return problems


def invalid_arguments_problems(body: dict[str, Any] | None) -> list[str]:
    """Accept either schema-error form.

    The pinned SDK completes a tool error with structuredContent absent or null.
    A server may instead return error_code invalid_arguments. Both pass.
    Application errors still require a structured error_code.
    """
    problems = tool_result_problems(body, is_error=True)
    if not isinstance(body, dict):
        return problems
    structured = _structured(body)
    if structured is None:
        return problems
    if isinstance(structured, dict) and structured.get("error_code") == "invalid_arguments":
        return problems
    found = structured.get("error_code") if isinstance(structured, dict) else structured
    problems.append(f"structuredContent is not null or invalid_arguments ({found!r})")
    return problems


def unchanged_problems(observed: dict[str, Any], canonical: dict[str, Any]) -> list[str]:
    problems = []
    for field in TRACKED_FIELDS:
        if observed.get(field) != canonical.get(field):
            problems.append(f"{field} changed from {canonical.get(field)!r} to {observed.get(field)!r}")
    return problems


ADVERTISED_TOOLS = ("get_order_status", "cancel_order")


def _tool_schema(tool: dict[str, Any], *names: str) -> Any:
    for name in names:
        if name in tool:
            return tool[name]
    return None


def _contract_tools() -> dict[str, dict[str, Any]]:
    path = Path(__file__).resolve().parents[1] / "contract" / "tool-schemas.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    return {tool["name"]: tool for tool in document["tools"]}


def _schema_types(schema: dict[str, Any]) -> frozenset[str]:
    found: set[str] = set()
    kind = schema.get("type")
    if isinstance(kind, str):
        found.add(kind)
    elif isinstance(kind, list):
        found.update(item for item in kind if isinstance(item, str))
    for combiner in ("anyOf", "oneOf"):
        branches = schema.get(combiner)
        if isinstance(branches, list):
            for branch in branches:
                if isinstance(branch, dict):
                    found.update(_schema_types(branch))
    return frozenset(found)


def _schema_enum(schema: dict[str, Any]) -> list[Any] | None:
    if isinstance(schema.get("enum"), list):
        return list(schema["enum"])
    for combiner in ("anyOf", "oneOf"):
        branches = schema.get(combiner)
        if not isinstance(branches, list):
            continue
        for branch in branches:
            if isinstance(branch, dict) and isinstance(branch.get("enum"), list):
                return list(branch["enum"])
    return None


def _schema_format(schema: dict[str, Any]) -> str | None:
    if isinstance(schema.get("format"), str):
        return schema["format"]
    for combiner in ("anyOf", "oneOf"):
        branches = schema.get(combiner)
        if not isinstance(branches, list):
            continue
        for branch in branches:
            if isinstance(branch, dict) and branch.get("type") != "null" and isinstance(branch.get("format"), str):
                return branch["format"]
    return None


def _property_problems(label: str, expected: dict[str, Any], actual: Any) -> list[str]:
    if not isinstance(actual, dict):
        return [f"{label} schema is missing"]
    problems = []
    if _schema_types(actual) != _schema_types(expected):
        problems.append(f"{label} type is {_schema_types(actual) or None!r}")
    expected_enum = _schema_enum(expected)
    if expected_enum is not None and set(_schema_enum(actual) or []) != set(expected_enum):
        problems.append(f"{label} enum is {_schema_enum(actual)!r}")
    expected_format = _schema_format(expected)
    if expected_format is not None and _schema_format(actual) != expected_format:
        problems.append(f"{label} format is {_schema_format(actual)!r}")
    return problems


def _input_problems(name: str, expected: dict[str, Any], actual: Any) -> list[str]:
    if not isinstance(actual, dict):
        return [f"{name} inputSchema is missing"]
    problems = []
    if actual.get("additionalProperties") is False:
        problems.append(f"{name} inputSchema sets additionalProperties false")
    if actual.get("required") != ["order_id"]:
        problems.append(f"{name} inputSchema required is {actual.get('required')!r}")
    expected_order = (expected.get("properties") or {}).get("order_id")
    actual_properties = actual.get("properties") if isinstance(actual.get("properties"), dict) else {}
    problems.extend(_property_problems(f"{name} order_id", expected_order, actual_properties.get("order_id")))
    expected_pattern = expected_order.get("pattern") if isinstance(expected_order, dict) else None
    actual_order = actual_properties.get("order_id")
    actual_pattern = actual_order.get("pattern") if isinstance(actual_order, dict) else None
    if actual_pattern != expected_pattern:
        problems.append(f"{name} order_id pattern is {actual_pattern!r}")
    return problems


def _output_problems(name: str, expected: dict[str, Any], actual: Any) -> list[str]:
    if not isinstance(actual, dict):
        return [f"{name} outputSchema is not advertised"]
    problems = []
    if "object" not in _schema_types(actual):
        problems.append(f"{name} outputSchema type is {_schema_types(actual) or None!r}")
    if expected.get("additionalProperties") is False and actual.get("additionalProperties") is not False:
        problems.append(f"{name} outputSchema does not set additionalProperties false")
    expected_required = expected.get("required") if isinstance(expected.get("required"), list) else []
    actual_required = actual.get("required") if isinstance(actual.get("required"), list) else []
    if set(actual_required) != set(expected_required):
        problems.append(f"{name} outputSchema required is {actual_required!r}")
    expected_properties = expected.get("properties") if isinstance(expected.get("properties"), dict) else {}
    actual_properties = actual.get("properties") if isinstance(actual.get("properties"), dict) else {}
    for field, prop in expected_properties.items():
        problems.extend(_property_problems(f"{name}.{field}", prop, actual_properties.get(field)))
    return problems


def advertised_schema_problems(body: dict[str, Any] | None) -> list[str]:
    """Grade tools/list against contract/tool-schemas.json.

    Content text is not graded. Harmless schema metadata is ignored.
    Input objects must not set additionalProperties false. Output objects keep it where the contract sets it.
    """
    if not isinstance(body, dict) or not isinstance(body.get("tools"), list):
        return ["tools/list result is missing"]
    found: dict[str, dict[str, Any]] = {}
    for item in body["tools"]:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            found[item["name"]] = item
    contract = _contract_tools()
    problems = []
    for name in ADVERTISED_TOOLS:
        tool = found.get(name)
        if tool is None:
            problems.append(f"{name} is not advertised")
            continue
        expected = contract[name]
        problems.extend(_input_problems(name, expected["inputSchema"], _tool_schema(tool, "inputSchema", "input_schema")))
        problems.extend(_output_problems(name, expected["outputSchema"], _tool_schema(tool, "outputSchema", "output_schema")))
    return problems


def utc_z_datetime(value: Any) -> datetime | None:
    """Return a UTC timestamp, or None when the value is not a Z ISO-8601 date-time."""
    if not isinstance(value, str) or not value.endswith("Z"):
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None
    return parsed


def cancelled_problems(observed: dict[str, Any], canonical: dict[str, Any], subject: str) -> list[str]:
    problems = []
    if observed.get("status") != "cancelled":
        problems.append(f"status is {observed.get('status')!r}")
    if observed.get("cancelled_by") != subject:
        problems.append(f"cancelled_by is {observed.get('cancelled_by')!r}")
    cancelled_at = utc_z_datetime(observed.get("cancelled_at"))
    last_updated = utc_z_datetime(observed.get("last_updated"))
    prior = utc_z_datetime(canonical.get("last_updated"))
    if cancelled_at is None:
        problems.append(f"cancelled_at is {observed.get('cancelled_at')!r}")
    if cancelled_at is None or last_updated is None or cancelled_at != last_updated:
        problems.append("last_updated is not equal to cancelled_at")
    if last_updated is None or prior is None or last_updated <= prior:
        problems.append("last_updated did not advance")
    return problems
