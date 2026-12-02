# Checkpoint 3: tool permissions

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

Scope chooses the tool. It is decided before the tool body runs, and it is independent of which order the caller named.

## Hint 2: where to investigate

`tool_scopes` in `contract/auth-config.json` maps each tool to one required scope. The 403 form in `CONTRACT.md` names that scope. The three callers in this checkpoint are Dana, outside Customer Support; Alex, a Customer Support Associate; and Sam, a Customer Support Supervisor.

## Hint 3: implementation technique

After the token is valid, read `params.name`, look up that tool's required scope, and test it against the space-delimited `scope` claim. An absent or empty scope fails this check. Return HTTP 403 `insufficient_scope` without calling the business function. Do not use a role name. Only the token claim grants the tool.
