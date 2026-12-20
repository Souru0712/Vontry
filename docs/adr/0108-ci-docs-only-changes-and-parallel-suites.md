# ADR-0108: CI skips the code checks for documentation-only changes and runs the suites on every core

- **Status:** Accepted, 2026-12-15 (owner: "Yes, all three", recorded as C-97)
- **Decision ID:** none (follows C-97; `pytest-xdist` is a development dependency under ID-23)
- **Tasks:** T0.02 (the CI and ruleset it changes)

## Context

On 2026-12-15 GitHub refused to start any job on PR #87 (runs #199, #200: "recent account
payments have failed or your spending limit needs to be increased") while the repository was
private. A full run took about 42 minutes of runner time: the SQLite suite 17 to 19 minutes and
the Postgres suite about 45, one test file after another on one core. A documentation-only pull
request waited for all of it, and "branch up to date" sent every open pull request through it again
after each merge. The owner asked to cut the waiting; removing required checks or hiding tests was
rejected (C-97): the jobs were refused before any test ran, and the tests are how the architecture
rules (the ledger's single writer, tenant isolation, CSRF, cost gating) are enforced.

## Decision

- A first job, "What changed", diffs the pull request's merge commit against its base (or a push
  against `before`). If every path is under `docs/` or a Markdown file at the root, and none is
  Python, it outputs `code=false`; anything else, an unknown base or a manual run, `code=true`.
- "Tests (SQLite)" always runs: the docs contract on every change, the criteria trace on a
  documentation-only one (the suite runs it otherwise), the suite only for code. The other six
  required jobs run only for code. GitHub reports a job skipped by its condition as passed, so the
  required checks are met without running.
- Every job that depends on "What changed" runs unless the workflow is cancelled, and treats a
  missing output as code: a failure in the first job runs everything rather than skipping it.
- The SQLite and Postgres suites run with `pytest-xdist` (`--dist loadgroup`; `-n auto` on SQLite,
  `-n 4` on Postgres): one worker per core, tests handed out one by one, except `tests/test_demo_business.py`, marked
  `xdist_group` so that its module fixture (about five minutes) is built once. Each worker is its own process with its own temporary
  folder, so SQLite needs nothing more. On Postgres, `tests/conftest.py` gives each worker its own
  database beside `TEST_DATABASE_URL` (`<name>_gw0`, `<name>_gw1`, …), created on first use,
  because every test drops and recreates the schema. Postgres stays at four workers: sixteen ran out
  of the server's lock table (`out of shared memory`, `max_locks_per_transaction` 64), each worker
  holding a lock per table, index and sequence until its schema transaction commits.
- "Protect main" no longer requires a branch to be up to date before merging. The required checks,
  no force push, no deletion and no bypass stand; CI on the push to `main` still runs after each
  merge.

## Alternatives considered

- **Removing required checks**, or making the slow ones advisory: a broken ledger posting or a
  cross-business leak could reach `main` unseen.
- **Skipping tests**: the refusal came before any test ran, and the Postgres job fails on a skip.
- **A path filter on the workflow trigger** (`paths-ignore`): a workflow that never starts leaves
  its required checks pending forever, so a documentation-only pull request could not merge.
- **A third-party change-detection action**: one more pinned action for a dozen lines of shell.
- **`--dist loadfile`** (each file on one worker): 8 min 32 s on SQLite locally; the slowest files
  set the floor, and on Postgres `test_migrations.py` alone took about 18 minutes on one worker.
- **`--dist worksteal`** with no groups: 9 min 24 s; each worker that took a demo test rebuilt the
  demo, five builds of 3 to 5 minutes.

## Consequences

- A documentation-only pull request runs the docs contract and the criteria trace, about a
  minute, instead of the full suites.
- Locally, on 16 cores: SQLite 6 min 50 s (1738 passed, 37 skipped, the same as serial) and
  Postgres, four workers, 24 min 22 s (1775 passed, none skipped). GitHub's runners have four cores, so CI takes longer; the demo module (about
  five minutes) sets the floor.
- Tests run in any order across workers: a test that relies on another's order or state fails
  intermittently, and a timing test with no margin fails more often under load (the Resend skew
  case, fixed in the same change).
- `uv run pytest -q -n auto --dist loadgroup` is the fast local run; plain `pytest -q` still works.
- A new kind of shared resource in tests (a fixed port, a file outside the test's temporary
  folder, a Postgres object outside the worker's database) must be made per worker.
