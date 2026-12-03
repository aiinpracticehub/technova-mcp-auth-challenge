# Checkpoint 2: protect the server

Attempt the checkpoint before these hints.

## Hint 1: conceptual nudge

A token is proof that the caller authenticated, not proof that the caller may use a tool. This checkpoint only decides whether the token is present and valid.

## Hint 2: where to investigate

`contract/auth-config.json` lists the issuer, audience, algorithm, required claims, leeway, and realm. `CONTRACT.md` separates a missing credential from an invalid token. The validator sends a valid token and tokens that should be refused, including one signed by a different key. Your server must accept the valid token and refuse the others.

## Hint 3: implementation technique

Configure an established JWT library to allow only RS256, to require `iss`, `aud`, `sub`, `exp`, and `iat`, and to use zero leeway. Read the public key from `contract/public_key.pem`. When the Authorization header is absent, return the Bearer challenge with no `error`. When verification fails, return `invalid_token`. Reject `alg` of `none` by the allowlist rather than by trusting the header.
