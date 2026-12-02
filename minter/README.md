# Minter

This program signs localhost-only RS256 test tokens. The keys are already in `keys/`. `keygen.py` is optional: if the key files exist, it leaves them in place unless you pass `--force`.

Use Python 3.12 for this lab. Tested with Python 3.12.5 on Windows and macOS. The pins are PyJWT 2.10.1 and cryptography 51.0.0.

Windows (PowerShell), from this directory:

```powershell
..\.venv\Scripts\python mint_token.py > ..\token.txt
```

From the repository root: `.\.venv\Scripts\python minter\mint_token.py`.

macOS, from this directory:

```bash
../.venv/bin/python mint_token.py > ../token.txt
```

From the repository root: `.venv/bin/python minter/mint_token.py`.

Optional key generation, from the repository root:

```powershell
.\.venv\Scripts\python minter\keygen.py
```

```bash
.venv/bin/python minter/keygen.py
```

PUBLICLY KNOWN LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.

Test signing keys are publicly known, localhost-only credentials and are unsuitable for production.

The private key and the rogue key stay in `minter/keys/`. The server reads `contract/public_key.pem` only. Do not copy a private key into `server/`.

`keygen.py` generates a 2048-bit RS256 key and a second rogue key.

`mint_token.py` defaults to a valid token: `sub=emp-100`, `scope=tools.read`, `region=west`, `iss=https://auth.technova.local/`, `aud=http://127.0.0.1:8000/mcp`, `iat` now, and `exp` one hour later.

Flags: `--sub`, `--scope`, `--region`, `--aud`, `--iss`, `--expired`, `--rogue`, `--alg none`.

The validator imports `sign_token(claims, *, key="private"|"rogue", alg="RS256"|"none", omit=...)`. That is how missing-claim tokens are built. The validator does not open the key files itself.
