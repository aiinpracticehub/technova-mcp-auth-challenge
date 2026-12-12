# Minter

This program signs localhost-only RS256 test tokens. The first run creates the signing key on this machine and writes the matching public key to `contract/public_key.pem`. Those files are not part of the repository. Do not commit them.

Use Python 3.12 for this lab. Tested with Python 3.12.5 on Windows and macOS. The pins are PyJWT 2.10.1 and cryptography 51.0.0.

Windows (PowerShell), from this directory:

```powershell
..\.venv\Scripts\python mint_token.py | Set-Content -Path ..\token.txt -Encoding Ascii -NoNewline
```

On Windows PowerShell 5.1, `>` writes UTF-16. The command above writes a plain text token file.

From the repository root: `.\.venv\Scripts\python minter\mint_token.py`.

macOS, from this directory:

```bash
../.venv/bin/python mint_token.py > ../token.txt
```

From the repository root: `.venv/bin/python minter/mint_token.py`.

LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.

The test signing key stays on this machine, under `minter/keys/`. The server reads `contract/public_key.pem` only. Do not copy a private key into `server/`.

`mint_token.py` defaults to a valid token: `sub=emp-100`, `scope=tools.read`, `customer_id=northstar`, `iss=https://auth.technova.local/`, `aud=http://127.0.0.1:8000/mcp`, `iat` now, and `exp` one hour later.

Flags: `--sub`, `--scope`, `--customer-id`. The default customer is `northstar`.

The validator builds the refusal cases. This program does not.
