# Test cases

AI in Practice Hub.

- Purpose: the machine-readable acceptance cases.
- Provided or reader: provided.
- Inputs: none.
- Outputs: `server_matrix.json` and `client_smoke.json`.
- Dependencies: the runners in the parent directory.
- How to run: `validate_server.py` and `validate_client.py` load these files.

`AD1` grades an authenticated `tools/list` against `contract/tool-schemas.json`: both tools, `required` exactly `["order_id"]`, no `additionalProperties: false` on the input object, and each success output schema's fields, types, and enums. It is in checkpoints 2, 3, and 4, and in `--all`.

`RB10-type` and `RB10-missing` grade the `invalid_arguments` tolerance for an integer `order_id` and a missing `order_id`. Both are in checkpoint 4 and `--all`, and both require the order state to stay unchanged.

`RB10b-i` through `RB10b-iv` are graded non-effect checks. Checkpoint 1 is not part of `--all`.
