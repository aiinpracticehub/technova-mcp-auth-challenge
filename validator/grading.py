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


def _schema_pattern(schema: dict[str, Any]) -> str | None:
    if isinstance(schema.get("pattern"), str):
        return schema["pattern"]
    for combiner in ("anyOf", "oneOf"):
        branches = schema.get(combiner)
        if not isinstance(branches, list):
            continue
        for branch in branches:
            if isinstance(branch, dict) and branch.get("type") != "null" and isinstance(branch.get("pattern"), str):
                return branch["pattern"]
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
    expected_pattern = _schema_pattern(expected)
    if expected_pattern is not None and _schema_pattern(actual) != expected_pattern:
        problems.append(f"{label} pattern is {_schema_pattern(actual)!r}")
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


class DuplicateMember(Exception):
    """A JSON object repeated a member. The path names that member."""

    def __init__(self, path: str) -> None:
        self.path = path
        super().__init__(path)


def _skip_ws(text: str, index: int) -> int:
    while index < len(text) and text[index] in " \t\r\n":
        index += 1
    return index


def _read_json_value(text: str, index: int, path: str) -> tuple[Any, int]:
    """Parse one JSON value and reject a repeated object member at any depth."""
    index = _skip_ws(text, index)
    if index >= len(text):
        raise json.JSONDecodeError("Expected a JSON value", text, index)
    if text[index] == "{":
        return _read_json_object(text, index, path)
    if text[index] == "[":
        return _read_json_array(text, index, path)
    try:
        return json.JSONDecoder().raw_decode(text, index)
    except json.JSONDecodeError:
        raise


def _read_json_object(text: str, index: int, path: str) -> tuple[dict[str, Any], int]:
    index = _skip_ws(text, index + 1)
    found: dict[str, Any] = {}
    if index < len(text) and text[index] == "}":
        return found, index + 1
    while index < len(text):
        index = _skip_ws(text, index)
        key, index = json.JSONDecoder().raw_decode(text, index)
        if not isinstance(key, str):
            raise json.JSONDecodeError("Object member name is not a string", text, index)
        index = _skip_ws(text, index)
        if index >= len(text) or text[index] != ":":
            raise json.JSONDecodeError("Expected ':' after an object member", text, index)
        child = _child_path(path, key)
        value, index = _read_json_value(text, index + 1, child)
        if key in found:
            raise DuplicateMember(child)
        found[key] = value
        index = _skip_ws(text, index)
        if index < len(text) and text[index] == ",":
            index += 1
            continue
        if index < len(text) and text[index] == "}":
            return found, index + 1
        raise json.JSONDecodeError("Expected ',' or '}' in an object", text, index)
    raise json.JSONDecodeError("Unclosed object", text, index)


def _read_json_array(text: str, index: int, path: str) -> tuple[list[Any], int]:
    index = _skip_ws(text, index + 1)
    items: list[Any] = []
    if index < len(text) and text[index] == "]":
        return items, index + 1
    where = path or "$"
    while index < len(text):
        value, index = _read_json_value(text, index, f"{where}[{len(items)}]")
        items.append(value)
        index = _skip_ws(text, index)
        if index < len(text) and text[index] == ",":
            index += 1
            continue
        if index < len(text) and text[index] == "]":
            return items, index + 1
        raise json.JSONDecodeError("Expected ',' or ']' in an array", text, index)
    raise json.JSONDecodeError("Unclosed array", text, index)


def parse_denial_json(raw: bytes) -> Any:
    """Parse denial bytes. A repeated object member raises DuplicateMember."""
    text = raw.decode("utf-8")
    value, index = _read_json_value(text, 0, "")
    index = _skip_ws(text, index)
    if index != len(text):
        raise json.JSONDecodeError("Trailing data after the JSON value", text, index)
    return value


def load_protocol_allowlist() -> list[dict[str, Any]]:
    """Return the shipped protocol-field allowlist."""
    path = Path(__file__).resolve().parents[1] / "contract" / "denial-protocol-fields.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    found = document.get("allowlist", [])
    return list(found) if isinstance(found, list) else []


def expected_order_not_found_result(order_id: str) -> dict[str, Any]:
    """The only application result for a missing or refused order."""
    text = f"No order {order_id} exists."
    return {
        "resultType": "complete",
        "content": [{"type": "text", "text": text}],
        "structuredContent": {"error_code": "order_not_found", "message": text},
        "isError": True,
    }


def _json_type_name(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    return type(value).__name__


def _child_path(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def compare_json(expected: Any, actual: Any, path: str) -> list[str]:
    """Type-aware equality. true, 1, and 1.0 are different values."""
    if type(expected) is not type(actual):
        where = path or "$"
        return [f"{where} JSON type is {_json_type_name(actual)}, expected {_json_type_name(expected)}"]
    if isinstance(expected, dict):
        problems = []
        for key in expected:
            child = _child_path(path, str(key))
            if key not in actual:
                problems.append(f"{child} is missing")
            else:
                problems.extend(compare_json(expected[key], actual[key], child))
        return problems
    if isinstance(expected, list):
        where = path or "$"
        if len(actual) != len(expected):
            return [f"{where} length is {len(actual)}, expected {len(expected)}"]
        problems = []
        for index, item in enumerate(expected):
            problems.extend(compare_json(item, actual[index], f"{where}[{index}]"))
        return problems
    if expected != actual:
        return [f"{path or '$'} is {actual!r}"]
    return []


def _allowlist_entry(path: str, allowlist: list[dict[str, Any]]) -> dict[str, Any] | None:
    for entry in allowlist:
        if isinstance(entry, dict) and entry.get("path") == path:
            return entry
    return None


def _allowlist_value_problems(path: str, value: Any, entry: dict[str, Any]) -> list[str]:
    expected_type = entry.get("type")
    actual_type = _json_type_name(value)
    if actual_type != expected_type:
        return [f"{path} JSON type is {actual_type}, expected {expected_type}"]
    expected_value = entry.get("value")
    if isinstance(expected_value, (dict, list)) and type(value) is type(expected_value):
        problems = compare_json(expected_value, value, path)
        problems.extend(_extra_member_problems(expected_value, value, path, [], set()))
        return problems
    if type(value) is not type(expected_value) or value != expected_value:
        return [f"{path} is {value!r}"]
    return []


def _extra_member_problems(
    expected: Any,
    actual: Any,
    path: str,
    allowlist: list[dict[str, Any]],
    seen: set[str],
) -> list[str]:
    if isinstance(expected, list) and isinstance(actual, list) and len(expected) == len(actual):
        problems = []
        where = path or "$"
        for index, item in enumerate(expected):
            problems.extend(_extra_member_problems(item, actual[index], f"{where}[{index}]", allowlist, seen))
        return problems
    if not isinstance(expected, dict) or not isinstance(actual, dict):
        return []
    problems = []
    for key, value in actual.items():
        child = _child_path(path, str(key))
        if key not in expected:
            entry = _allowlist_entry(child, allowlist)
            if entry is None:
                problems.append(f"{child} is unexpected")
                continue
            seen.add(child)
            problems.extend(_allowlist_value_problems(child, value, entry))
            continue
        problems.extend(_extra_member_problems(expected[key], value, child, allowlist, seen))
    return problems


def raw_order_not_found_problems(
    *,
    status_code: int | None,
    content_type: str | None,
    raw_body: bytes | None,
    request_id: Any,
    request_id_seen: bool,
    order_id: str,
    allowlist: list[dict[str, Any]] | None = None,
) -> list[str]:
    """Grade the bytes of a fixed order_not_found response, before the SDK parses them."""
    problems: list[str] = []
    if status_code != 200:
        problems.append(f"HTTP status is {status_code!r}, expected 200")
    media_type = (content_type or "").split(";", 1)[0].strip().lower()
    if media_type != "application/json":
        problems.append(f"content type is {content_type!r}")
        return problems
    if raw_body is None:
        problems.append("response body was not captured")
        return problems
    try:
        actual = parse_denial_json(raw_body)
    except DuplicateMember as exc:
        problems.append(f"{exc.path} is duplicated")
        return problems
    except (json.JSONDecodeError, UnicodeDecodeError):
        problems.append("response body is not JSON")
        return problems
    if not isinstance(actual, dict):
        problems.append("response body is not an object")
        return problems
    if not request_id_seen:
        problems.append("request id was not captured")
        return problems
    expected = {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": expected_order_not_found_result(order_id),
    }
    chosen = load_protocol_allowlist() if allowlist is None else list(allowlist)
    problems.extend(compare_json(expected, actual, ""))
    seen: set[str] = set()
    problems.extend(_extra_member_problems(expected, actual, "", chosen, seen))
    for entry in chosen:
        if isinstance(entry, dict) and entry.get("present") and entry.get("path") not in seen:
            problems.append(f"{entry.get('path')} is missing")
    return problems
