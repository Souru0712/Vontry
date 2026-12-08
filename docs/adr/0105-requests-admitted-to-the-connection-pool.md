# ADR-0105: Requests are admitted only as far as the database pool reaches

- **Status:** Accepted, 2026-12-08 (a T4.14 hotspot fix; nothing the owner sees changes)
- **Decision ID:** none (PERF-01..07, REL; found by the load run, T4.14)
- **Tasks:** T4.14

## Context

The first recorded load run on Postgres (`docs/LOAD_TEST.md`, 2026-12-08) drove 1,004 virtual
users at two web workers. Within two minutes the workers answered 936 requests with 500
(`QueuePool limit of size 5 overflow 10 reached`), p95 times reached minutes, and one worker
kept 15 connections "idle in transaction" and went on failing the queued requests for minutes
after the run had stopped.

The cause is how a request runs. FastAPI calls each sync dependency (`current_user`,
`require_org`, …) and then the route as separate calls into its threadpool (40 threads), and a
request holds its database connection (the pool has 15) from its first query to its last.
With more requests in flight than connections, threads wait for a connection while the
requests holding the connections wait for a thread, behind every newer request. Each wait ends
in the pool's 30 s timeout and a 500; the backlog outlives the busy minute.

## Decision

An ASGI middleware (`app/web/admission.py`) lets a request in only while its process has a
connection for it: at most `CONNECTIONS` (the pool's size plus overflow, set in `app/db.py`)
requests at once per process. The others wait in the event loop, holding neither a thread nor
a connection; one that cannot get in within 10 s is answered 503 with `Retry-After: 5`. Three of
the slots are a lane of their own for the providers' signed webhooks (Square, Resend, Stripe):
each is stored in milliseconds, and an acknowledgement that waits behind the pages (PERF-07)
makes the provider send it again. `/static/` and `/healthz` touch no database and pass. The
middleware sits inside the security headers and the request context, so a refusal carries both,
and outside everything that reads a body or the database.

## Alternatives considered

- **A larger pool.** Delays the same starvation to a higher load and spends Postgres
  connections (100 in all, shared with the scheduler and every worker).
- **A threadpool no larger than the pool.** A request between two dependency calls holds a
  connection without a thread, so the two can still starve each other.
- **Uvicorn's `--limit-concurrency`.** Refuses at once instead of waiting, counts idle
  keep-alive connections, and lives in the start command, not in the app and its tests.
- **Async routes and an async driver.** The routes are plain `def` on purpose (C8); a rewrite
  of every route and service is out of proportion.

## Consequences

- Overload now shows as a short queue and, past 10 s, as 503 with `Retry-After`, never as pool
  timeouts. A worker recovers as soon as the busy moment passes. Measured (`docs/LOAD_TEST.md`,
  2026-12-08): at C-69's profile, 6 workers kept up 63 pages a second with no pool timeout, and
  webhooks were acknowledged in 0.59 s at p95 while every page queued.
- A request that needs a second connection at once (a session of its own beside `get_db`)
  breaks the gate's arithmetic: request code uses the one session `get_db` gives it.
- Changing `POOL_SIZE` or `MAX_OVERFLOW` in `app/db.py` changes the gate with it; per worker
  they bound the connections a deployment needs: workers × `CONNECTIONS` plus the scheduler's.
- Built: `tests/test_admission.py`; measured in `docs/LOAD_TEST.md`.
