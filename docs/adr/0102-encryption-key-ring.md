# ADR-0102: `ENCRYPTION_KEY` is a key ring, rotated without losing what it encrypts

- **Status:** Accepted, 2026-12-06 (owner: "Yes, as proposed", PD-72, C-75)
- **Decision ID:** none (S-04, gate R-09; extends ADR-0034's and ADR-0076's use of
  `app/crypto.py`)
- **Tasks:** T4.17

## Context

One Fernet key encrypted every POS token (`provider_connections`) and every two-step sign-in
secret (`users.mfa_secret_enc`). A new key made all of them unreadable: every business would
reconnect Square and every two-step user would be reset and enrol again. S-04 asks for a written
rotation procedure; the T4.17 review found it could only be written at that cost.

## Decision

1. `ENCRYPTION_KEY` holds one key or several, separated by commas, newest first
   (`app/crypto.py`, `MultiFernet` from the installed `cryptography`): the newest encrypts, any
   of them decrypts.
2. `rotate_stored_secrets()` (`python -m app.cli rotate-encryption`) re-encrypts every stored
   secret under the newest key, through two named lookups across businesses
   (`connections_with_tokens()`, `users_with_two_step()` in `app/access/system.py`). All or
   nothing: a secret no key opens stops it, names the row, and changes nothing. Safe to repeat.
3. A deployed process refuses to start when a value in the ring is not a Fernet key.
4. The procedure (`docs/RUNBOOKS.md` §2): put the new key in front, restart, run the command,
   remove the old key, restart.

## Alternatives considered

- **One key, rotated only after a leak.** Every business reconnects and every two-step user
  enrols again; the owner chose the ring.
- **Re-encrypting on read.** Leaves rows under the old key indefinitely, so it could never be
  removed with certainty.

## Consequences

- A new kind of encrypted secret must be added to `rotate_stored_secrets()` (and to its lookup
  in `app/access/system.py`), or the old key cannot be removed.
- Built: `app/crypto.py`, `app/cli.py`, `app/config.py`; `tests/test_crypto.py` and a deployment
  test.
