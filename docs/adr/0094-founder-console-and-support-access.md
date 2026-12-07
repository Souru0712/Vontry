# ADR-0094: Founder console behind its own sign-in; support access read-only and time-boxed

- **Status:** Proposed
- **Decision ID:** none (implements ADM-FR-16, SAAS-T-10, SAAS-S-03, SEC-19)
- **Tasks:** T4.07

## Context

A solo founder must support customers without database access (ADM-FR-16): find a business, see
its subscription and sync health, re-run work, and enter it when needed. SEC-19 and SAAS-T-10
require separate admin authentication and support access that is explicit, logged as support
in the business's history, and time-boxed; USER_ROLES §3 says support is a separate path, never
a role. The audit model already named a `support` actor (T1.12).

## Decision

- **Who**: a person whose email is in the `FOUNDER_EMAILS` setting, whose account is active and
  has two-step sign-in. Anyone else gets 404 from every `/founder` page. An empty setting means
  no console.
- **Separate authentication**: signing in is not enough; the console opens on a session only
  after a fresh two-step code on `/founder/verify` (throttled), for 30 minutes
  (`sessions.founder_until`).
- **The console** (`app/web/founder.py`): find a business by name, id or a member's email
  (`find_tenants()`); its plan and status, locations, recent jobs and sync runs, open sync and
  job failures, past support visits; run a dead job again (`requeue_job()`).
- **Support access** (`app/support.py`): with a reason and for 5 to 60 minutes, the founder's
  session acts inside the business (`support_sessions`, `sessions.support_session_id`).
  `require_org()` gives it the business's whole scope with Read-only permissions (PD-60), so
  every write is refused; a banner shows it with a Leave button. It ends at its time by itself,
  checked on each request.
- **Logged in the business's history** with `actor_kind = "support"`: entering (with the reason
  and the end time), leaving or the time limit, and running a job again.

## Alternatives considered

- **A separate admin password or app.** Two-step sign-in on the founder's own account, stepped
  up for the console, gives separate authentication without a second identity to secure.
- **Support access with an Owner's permissions.** Faster fixes, but anything support changed
  would be hard to tell from the Owner's own work; read-only first, wider rights by decision
  (PD-60).
- **A founder role in a membership.** USER_ROLES §3 rules it out: support is never a role.

## Consequences

- Built on branch `stage4` with tests (`tests/test_founder.py`); the founder routes are listed,
  with reasons, in the permission, isolation and read-only route guards.
- Additive migration `f6b9c4e2a8d3`: `support_sessions` and two columns on `sessions`.
- The owner sets `FOUNDER_EMAILS` and turns on two-step sign-in on that account (NEEDS-YOU).
