# Checkpoint 2: send a token and check it

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

A token proves who is calling. It does not prove what they may do. This checkpoint only decides whether a token was sent and whether that token is valid.

## Hint 2: where to investigate

`contract/auth-config.json` holds the issuer, audience, algorithm, required claims, and leeway. The provided `SECURITY` object is that file, already loaded. `decode_token` checks the signature with the public key. You pass it the rules. The two sections to follow are Bearer challenges and JWT in `CONTRACT.md`.

## Hint 3: implementation technique

Pass `decode_token` these keyword arguments: `algorithms` set to the RS256 allowlist, `audience`, `issuer`, `leeway` of zero, and `options` that require `iss`, `aud`, `sub`, `exp`, and `iat` and that verify the signature, audience, issuer, expiry, and issued-at time. After it returns, refuse an empty `sub`, and refuse a `scope` that is present but is not a string, by raising `jwt.InvalidTokenError`. The library does not do those two checks.

In `check_request`, call `refuse_missing_token` when the header is absent, and `refuse_invalid_token` when the credential is not Bearer or when `verify_token` fails. Call `allow` when the token is valid. Catch `jwt.PyJWTError` and nothing broader. In `build_app`, put `AccessGate` in front of the MCP app and pass `check_request` as its decision.
