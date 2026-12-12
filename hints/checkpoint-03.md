# Checkpoint 3: tool permissions

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

A valid token proves who is calling. It does not prove that this caller may use this tool. Dana, Maya, and Sam can all hold a valid token. Only the scope in that token decides the tool.

## Hint 2: where to investigate

`check_request` receives `tool`. `SECURITY["tool_scopes"]` maps a tool name to the scope it requires. `refuse_insufficient_scope` builds the 403 challenge. The sections to follow are "How job responsibilities appear in the token" and Bearer challenges in `CONTRACT.md`.

## Hint 3: implementation technique

After the token is valid, and only when `tool` is not `None`, look up the required scope. Treat `scope` as a space-delimited string and compare whole values. `tools.rea` does not grant `tools.read`. An absent or empty scope grants nothing. Unknown values are ignored. If the required scope is missing, return `refuse_insufficient_scope`. Then return `allow`. Use the token claim only. Do not read a role name, the employee file, or the tool arguments.
