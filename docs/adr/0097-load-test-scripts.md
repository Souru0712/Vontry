# ADR-0097: Load test scripts: seeded through the services, driven over HTTP, scored per PERF target

- **Status:** Proposed
- **Decision ID:** none (implements T4.14: PERF-01..07, SCL-01)
- **Tasks:** T4.14

## Context

SCL-01 asks for evidence that PERF-01..07 hold at A-03's design headroom: 500 businesses, each
with up to 1,000 items, 1,500 POS order lines a day and 15 people. Performance was never
measured (U4). The stack has no load tool and a new dependency needs the owner's approval. The
staging environment is deferred (T4.09, C-56). Only the posting service writes the ledger
(DR-01..07), so data cannot be bulk-inserted without bypassing it. A location's cutover reaches
back at most 30 days (C-53). NFR §3a defines no request rate at headroom.

## Decision

`load/` holds the scripts, run by hand against a non-production environment:

- `load/profile.py` (pure): A-03's sizes, the p95 targets, PD-65's proposed request profile
  (two people per business at the peak hour, a screen every 10 seconds, 15 % of a day's orders
  in that hour), nearest-rank percentiles and the verdict per target.
- `load/business.py` and `load/seed.py` build businesses through the real services, the ones a
  screen would use. A *full* business has A-03's maximum and 90 days of history. Its POS orders
  are rung up on the simulated Square (ADR-0096), registered only inside the seed process. The
  real order ingestion reads them, and the real `consume_sale` jobs consume them. The first sale
  makes Square the location's source of record from its own day, so no cutover is needed.
  Deliveries, weekly counts and waste run on their days. Each business ends with an open full
  count, a draft delivery and its connection let go, so a load server never calls Square.
  *Light* businesses bring the organization count up to 500. The seed writes a manifest with
  each business's people and records. It also records the job runner's measured consumption
  rate, for the first and last week of history.
- `load/run.py` drives the screens. Each virtual user runs on its own thread with an httpx
  client (a closed model). It signs in through `/login` as one seeded person, then opens that
  role's screens with exponential think time. A sender posts signed Square webhooks at the peak
  order rate. Requests are scored after the ramp, on full businesses only, and the results go
  to JSON and Markdown.

What each target is judged on:

| Target | Judged on |
|---|---|
| PERF-01, 02, 03, 05, 07 | p95 of their requests, with an error rate of 1 % or less |
| PERF-04 | Whether one job runner consumes sales at least as fast as the headroom peak (about 19.5 sales a second) |
| PERF-06 | Left to the invoice trial (T4.15) |

The seed refuses `APP_ENV=production` and refuses to run while email or Stripe is configured.
The driver signs in only as seeded people, so pointed at a real environment it stops at the
first sign-in.

## Alternatives considered

- **Locust or k6:** a new dependency, or a binary outside the lock, for about 300 lines of
  driver over httpx, which is already locked.
- **Bulk SQL to reach headroom ledger size (about a billion movements a year):** bypasses the
  posting service, and produces data that does not look like real use. Instead, the results
  state the measured ledger size next to the headroom size. Queries are tenant-scoped and
  indexed, so latency follows one business's volume, not the table's total size. This is an
  assumption the recorded run on Postgres must confirm.
- **Hand-entered daily totals instead of POS orders:** one transaction per day posts several
  times fewer movements than per-order consumption. Per-order growth is exactly what NFR §3a
  sizes.
- **The simulated Square inside the load server:** a non-production adapter would have to be
  registered in the served app. The scheduler would also need it, or it would call Square with
  made-up tokens.
- **Timing end-to-end order-to-stock latency through a live scheduler:** needs a provider
  holding the orders. Measured capacity against the peak arrival rate answers the same
  question: if consumption keeps up with arrivals, the queue cannot grow, and the delay stays
  within the scheduler's polling interval.

## Consequences

- `tests/test_load.py` builds a small business through the seed. It opens every screen the
  driver opens, as each role, runs a short drive with webhooks, and checks the scoring and the
  refusals. This keeps the scripts from rotting between recorded runs.
- The recorded run needs a staging-like Postgres (the compose stack, or T4.09's staging). A
  local SQLite run is indicative only, because SQLite blocks every writer while any read is
  running.
- `docs/LOAD_TEST.md` holds the procedure and the results; hotspots found are fixed under T4.14.
- The simulated Square is now registered by the load seed and `tests/test_load.py` as well as
  the demo, in-process only, never by a served app.
- Hotspots fixed (2026-11-29; before and after in `docs/LOAD_TEST.md`):
  - `item_moves()` reads plain columns, with an optional type filter.
  - The report page reads its period once (`period_ledger()`, passed as `ledger=`).
  - Opening balances are the projection less what moved since (`balances_before()`), never
    the whole history before the window.
  - `unmapped_units()` reads only the unmapped lines.
  - The dashboard works out velocity once.
  - Recipe versions and size costs are read in batches (`effective_versions()`,
    `costs_of_sizes()`).
  - Line reads that went one at a time are single queries.
  - `tests/test_hotspots.py` holds each change to the old answers.
- Status: built; local runs recorded 2026-11-29. The 90-day report still misses PERF-03 at
  headroom (PD-66), and the Postgres run is pending.
