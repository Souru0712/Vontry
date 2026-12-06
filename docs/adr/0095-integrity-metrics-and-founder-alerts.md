# ADR-0095: Integrity metrics, founder alerts and the scheduler heartbeat

- **Status:** Proposed
- **Decision ID:** none (implements OBS-03, OBS-05, OBS-06)
- **Tasks:** T4.10

## Context

OBS-05 asks for business-integrity metrics per tenant (last successful POS sync, unprocessed
events, ledger drift, extraction usage, job failures) and OBS-06 for founder alerts at set
thresholds (sync failure over 2 hours, dead letters, drift, error spikes, backup failures).
OBS-03 asks for a scheduler heartbeat. Sentry (OBS-02) is wired but nothing told the founder when
a business stopped syncing or work failed for good, and nothing showed whether the scheduler ran.

## Decision

- **Metrics** (`integrity()` in `app/access/system.py`, rules in `app/transform/integrity.py`):
  per live business, connected or not, the last successful sync, webhook events still waiting
  after 15 minutes, dead jobs, open `balance_drift` exceptions, invoices read in 24 hours.
- **Thresholds** (OBS-06): a connected business without a successful sync for 2 hours, any dead
  job, any drift. Shown on `/founder/health`, problems first.
- **Alerts** (`app/founder_alerts.py`): hourly, the founders (`FOUNDER_EMAILS`) are emailed the
  list of problems; the same list is not resent within 24 hours (`founder_alerts` keeps what was
  sent), a changed list goes out at once. Platform email has no business, so it writes no email
  log row (`send_platform_email`).
- **Heartbeat**: the scheduler writes `heartbeats` every minute; `/readyz` reports it as
  `scheduler: ok | stale | never` without failing readiness, so a stopped scheduler is visible to
  the uptime monitor without taking the web down.
- Error-rate spikes stay with Sentry's alert rules, the uptime check and phone alerts with the
  uptime service, and backup failures with T4.09's backups: configuration outside the code.

## Alternatives considered

- **Alerting from Sentry alone.** Sentry sees errors, not a business that quietly stopped
  syncing or a job that gave up after its retries.
- **A stopped scheduler failing `/readyz`.** The platform would restart healthy web processes
  for a scheduler problem; reporting it lets the uptime monitor alert instead.

## Consequences

- Built on branch `stage4` with tests (`tests/test_monitoring.py`, `tests/test_integrity_rules.py`).
- Additive migration `a7c1d5e9b3f4`: `heartbeats`, `founder_alerts`.
- The owner configures a Sentry alert on new issues and an uptime monitor on `/readyz` (status
  and `scheduler`) with phone notifications (NEEDS-YOU).
