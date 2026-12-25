"""Business-integrity metrics and the founder's alert thresholds (T4.10, OBS-05, OBS-06). Pure.

Per business: when its POS last synced successfully, webhook events not yet acted on, jobs that
failed for good, open ledger drift, invoices read today, Stripe subscriptions beside its own. A
founder is alerted when a connected business has not synced successfully for two hours, any job is
dead, any ledger drifts, or a business may be paying twice; and when the scheduler has stopped
beating.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

SCHEDULER = "scheduler"  # the heartbeat the scheduler process writes every minute
SYNC_STALE = timedelta(hours=2)
EVENT_STALE = timedelta(minutes=15)
HEARTBEAT_STALE = timedelta(minutes=5)


@dataclass(frozen=True)
class BusinessHealth:
    tenant_id: int
    name: str
    connected: bool
    last_good_sync: datetime | None
    unprocessed_events: int
    dead_jobs: int
    drift: int
    invoices_today: int
    second_subscriptions: int = 0


def breaches(health: BusinessHealth, now: datetime) -> list[str]:
    """What crosses a founder threshold for one business (OBS-06), in words."""
    found = []
    if health.connected and (
        health.last_good_sync is None or now - health.last_good_sync > SYNC_STALE
    ):
        found.append("no successful POS sync for over 2 hours")
    if health.dead_jobs:
        found.append(f"{health.dead_jobs} failed job{'s' if health.dead_jobs != 1 else ''}")
    if health.drift:
        found.append(f"{health.drift} ledger drift{'s' if health.drift != 1 else ''}")
    if health.second_subscriptions:
        found.append("a second Stripe subscription may be charging it")
    return found


def heartbeat_breach(beat: datetime | None, now: datetime) -> str | None:
    """The scheduler stopped: nothing on a clock runs (OBS-03)."""
    if beat is None:
        return "the scheduler has never reported"
    if now - beat > HEARTBEAT_STALE:
        return f"the scheduler last reported {int((now - beat).total_seconds() // 60)} minutes ago"
    return None


def fingerprint(lines: Iterable[str]) -> str:
    """The same set of problems gives the same fingerprint, so an alert is not repeated."""
    return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()
