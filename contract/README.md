# Contract files

These files are the machine-readable auth settings and tool schemas: `auth-config.json` and `tool-schemas.json`.

Read them from the server. `CONTRACT.md` is the specification.

The first run of the test token generator writes `public_key.pem` in this directory. The server uses that public key to verify tokens. It cannot sign them. The matching private key stays on the machine that created it, under `minter/keys/`, and is not part of this repository.

LOCALHOST-ONLY TEST CREDENTIAL. UNSUITABLE FOR PRODUCTION.
