"""T4.10: the founder's alert thresholds (OBS-06). Pure."""

from datetime import UTC, datetime, timedelta

from app.transform.integrity import BusinessHealth, breaches, fingerprint, heartbeat_breach

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)


def health(**fields) -> BusinessHealth:
    defaults = dict(
        tenant_id=1,
        name="Rosewood",
        connected=True,
        last_good_sync=NOW - timedelta(minutes=30),
        unprocessed_events=0,
        dead_jobs=0,
        drift=0,
        invoices_today=0,
    )
    return BusinessHealth(**(defaults | fields))


def test_a_healthy_business_crosses_nothing():
    assert breaches(health(), NOW) == []


def test_a_sync_older_than_two_hours_alerts_only_when_connected():
    stale = NOW - timedelta(hours=2, minutes=1)
    assert breaches(health(last_good_sync=stale), NOW) == [
        "no successful POS sync for over 2 hours"
    ]
    assert breaches(health(last_good_sync=None), NOW)
    assert breaches(health(connected=False, last_good_sync=None), NOW) == []


def test_dead_jobs_and_drift_alert_at_one():
    assert breaches(health(dead_jobs=1, drift=2), NOW) == ["1 failed job", "2 ledger drifts"]


def test_a_stopped_scheduler_alerts():
    assert heartbeat_breach(NOW - timedelta(minutes=1), NOW) is None
    assert "minutes ago" in heartbeat_breach(NOW - timedelta(minutes=12), NOW)
    assert "never" in heartbeat_breach(None, NOW)


def test_the_same_problems_in_any_order_give_one_fingerprint():
    assert fingerprint(["b", "a"]) == fingerprint(["a", "b"]) != fingerprint(["a"])
