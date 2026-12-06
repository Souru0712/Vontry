"""T4.10: integrity metrics, the founder's alerts, and the scheduler heartbeat (OBS-03..06)."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.access import OrgContext
from app.access.system import beat, integrity
from app.config import get_settings
from app.db import SessionLocal
from app.founder_alerts import alert_founders
from app.jobs import enqueue
from app.main import app
from app.models import ExceptionRecord, FounderAlert, ProviderConnection, SyncRun, SyncStatus
from app.transform.integrity import SCHEDULER
from tests.test_audit import corner  # noqa: F401  (the fixture, by name)
from tests.test_founder import _open, founder  # noqa: F401  (the fixture, by name)

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)


def _troubled(db, tenant) -> None:
    """Connected, last good sync three hours ago, a dead job and an open drift."""
    db.add(
        ProviderConnection(
            tenant_id=tenant.id, provider="square", merchant_id="M-9", access_token_enc="enc"
        )
    )
    db.add(
        SyncRun(
            tenant_id=tenant.id,
            status=SyncStatus.SUCCESS,
            started_at=NOW - timedelta(hours=3, minutes=1),
            finished_at=NOW - timedelta(hours=3),
        )
    )
    job = enqueue(db, OrgContext.system(tenant.id), "verify_ledger", dedupe_key="v")
    job.status = "dead"
    db.add(
        ExceptionRecord(
            tenant_id=tenant.id,
            type="balance_drift",
            severity="critical",
            subject_type="stock_item",
            subject_id="1",
            title="Milk drifted",
        )
    )
    db.commit()


def test_each_business_has_its_integrity_figures(db, tenant):
    _troubled(db, tenant)
    (health,) = [h for h in integrity(db, NOW) if h.tenant_id == tenant.id]
    assert health.connected and health.last_good_sync == NOW - timedelta(hours=3)
    assert (health.dead_jobs, health.drift) == (1, 1)


def test_founders_are_told_once_until_something_changes(db, tenant, monkeypatch):
    monkeypatch.setattr(
        get_settings(), "founder_emails", "a@vontry.test, b@vontry.test", raising=False
    )
    sent: list = []
    monkeypatch.setattr(
        "app.founder_alerts.send_platform_email",
        lambda to, subject, html, kind, text: sent.append((to, subject, text)) or True,
    )
    assert alert_founders(db, NOW) == 0, "nothing wrong, nothing sent"
    _troubled(db, tenant)

    assert alert_founders(db, NOW) == 2
    assert {to for to, _s, _t in sent} == {"a@vontry.test", "b@vontry.test"}
    text = sent[0][2]
    assert "no successful POS sync for over 2 hours" in text and "1 ledger drift" in text
    assert alert_founders(db, NOW + timedelta(hours=1)) == 0, "the same list is not resent"
    assert alert_founders(db, NOW + timedelta(hours=25)) == 2, "but it is the next day"
    assert db.scalars(select(FounderAlert)).all()


def test_readiness_shows_the_scheduler_heartbeat(db):
    with TestClient(app) as client:
        assert client.get("/readyz").json()["scheduler"] == "never"
        with SessionLocal() as session:
            beat(session, SCHEDULER, datetime.now(UTC))
            session.commit()
        body = client.get("/readyz").json()
        assert body["scheduler"] == "ok" and body["status"] == "ready"
        with SessionLocal() as session:
            beat(session, SCHEDULER, datetime.now(UTC) - timedelta(minutes=20))
            session.commit()
        assert client.get("/readyz").json()["scheduler"] == "stale"
        assert client.get("/readyz").status_code == 200, "a stopped scheduler does not fail the web"


def test_the_founder_sees_every_business_health(founder):
    _open(founder)
    page = founder.get("/founder/health")
    assert page.status_code == 200 and "Corner Cafe" in page.text and "Scheduler" in page.text


def test_nobody_else_sees_the_health_page(founder, monkeypatch):
    monkeypatch.setattr(get_settings(), "founder_emails", "someone@else.test", raising=False)
    assert founder.get("/founder/health").status_code == 404
