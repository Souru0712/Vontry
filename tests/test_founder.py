"""T4.07: the founder console and audited support access (ADM-FR-16, SAAS-T-10, SEC-19).

Only a listed founder with two-step sign-in, after a fresh code, sees the console; support access
is read-only, time-boxed, appears in the business's own history, and ends by itself.
"""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from app.access import OrgContext
from app.config import get_settings
from app.db import SessionLocal
from app.jobs import enqueue
from app.models import AuditEvent, Job, SupportSession, Tenant, User
from tests.test_audit import OWNER, browser, corner  # noqa: F401  (the fixture, by name)

FOUNDER = {"email": "founder@vontry.test", "password": "a-founder-password"}


@pytest.fixture
def founder(corner, monkeypatch):  # noqa: F811
    """Corner Cafe exists; the founder has their own account, two-step sign-in, and is listed."""
    monkeypatch.setattr(get_settings(), "founder_emails", FOUNDER["email"], raising=False)
    monkeypatch.setattr(
        "app.support.check_code", lambda db, user, code: "totp" if code == "123456" else None
    )
    client = browser()
    client.post("/signup", data={"accept_terms": "on", "business_name": "Vontry HQ", **FOUNDER})
    with SessionLocal() as db:
        user = db.scalars(select(User).where(User.email == FOUNDER["email"])).one()
        user.mfa_enabled_at = datetime.now(UTC)
        db.commit()
    yield client
    client.__exit__(None, None, None)


def _corner(db) -> Tenant:
    return db.scalars(select(Tenant).where(Tenant.name == "Corner Cafe")).one()


def _open(client) -> None:
    assert (
        client.post("/founder/verify", data={"code": "123456"}, follow_redirects=False).status_code
        == 303
    )


def test_nobody_else_knows_the_console_is_there(corner):  # noqa: F811
    owner, _clients = corner
    assert owner.get("/founder").status_code == 404
    assert owner.get("/founder/verify").status_code == 404


def test_a_founder_needs_a_fresh_code_first(founder):
    assert founder.get("/founder", follow_redirects=False).headers["location"] == "/founder/verify"
    assert founder.post("/founder/verify", data={"code": "000000"}).status_code == 400
    _open(founder)
    assert founder.get("/founder").status_code == 200


def test_a_founder_without_two_step_sign_in_is_not_a_founder(founder):
    with SessionLocal() as db:
        db.scalars(select(User).where(User.email == FOUNDER["email"])).one().mfa_enabled_at = None
        db.commit()
    assert founder.get("/founder").status_code == 404


def test_finding_a_business_by_name_and_by_a_members_email(founder):
    _open(founder)
    assert "Corner Cafe" in founder.get("/founder", params={"q": "corner"}).text
    assert "Corner Cafe" in founder.get("/founder", params={"q": OWNER["email"]}).text


def test_a_failed_job_runs_again_and_the_business_sees_it(founder):
    _open(founder)
    with SessionLocal() as db:
        tenant = _corner(db)
        job = enqueue(db, OrgContext.system(tenant.id), "verify_ledger", dedupe_key="x")
        job.status, job.attempts = "dead", 3
        db.commit()
        tenant_id, job_id = tenant.id, job.id
    page = founder.get(f"/founder/tenants/{tenant_id}")
    assert page.status_code == 200 and "Run again" in page.text
    founder.post(f"/founder/tenants/{tenant_id}/jobs/{job_id}/retry", follow_redirects=False)
    with SessionLocal() as db:
        assert db.get(Job, job_id).status == "pending"
        event = db.scalars(
            select(AuditEvent).where(AuditEvent.action == "support.job_retried")
        ).one()
        assert (event.tenant_id, event.actor_kind) == (tenant_id, "support")


def test_support_access_is_read_only_and_written_to_the_business_history(founder):
    _open(founder)
    with SessionLocal() as db:
        tenant_id = _corner(db).id
    refused = founder.post(
        f"/founder/tenants/{tenant_id}/support", data={"reason": "", "minutes": 30}
    )
    assert refused.status_code == 400

    entered = founder.post(
        f"/founder/tenants/{tenant_id}/support",
        data={"reason": "Owner asked about a missing delivery", "minutes": 30},
        follow_redirects=False,
    )
    assert entered.status_code == 303
    page = founder.get("/app")
    assert page.status_code == 200 and "Vontry support, read-only" in page.text
    assert founder.post("/app/locations/new", data={"name": "Pier"}).status_code == 403
    with SessionLocal() as db:
        event = db.scalars(
            select(AuditEvent).where(AuditEvent.action == "support.access_started")
        ).one()
        assert event.tenant_id == tenant_id and event.actor_kind == "support"
        assert "missing delivery" in event.summary

    founder.post("/founder/support/end", follow_redirects=False)
    with SessionLocal() as db:
        assert db.scalars(select(SupportSession)).one().ended_at is not None
        assert db.scalars(
            select(AuditEvent).where(AuditEvent.action == "support.access_ended")
        ).one()
    assert "Vontry support, read-only" not in founder.get("/app").text


def test_support_access_ends_by_itself(founder):
    _open(founder)
    with SessionLocal() as db:
        tenant_id = _corner(db).id
    founder.post(
        f"/founder/tenants/{tenant_id}/support",
        data={"reason": "Checking a sync", "minutes": 5},
        follow_redirects=False,
    )
    with SessionLocal() as db:
        visit = db.scalars(select(SupportSession)).one()
        visit.started_at = datetime.now(UTC) - timedelta(minutes=10)
        visit.expires_at = datetime.now(UTC) - timedelta(minutes=5)
        db.commit()
    page = founder.get("/app")
    assert "Vontry support, read-only" not in page.text and "Vontry HQ" in page.text
    with SessionLocal() as db:
        assert db.scalars(select(SupportSession)).one().ended_at is not None
        ended = db.scalars(
            select(AuditEvent).where(AuditEvent.action == "support.access_ended")
        ).one()
        assert "time limit" in ended.summary


def test_support_access_is_capped_at_an_hour(founder):
    _open(founder)
    with SessionLocal() as db:
        tenant_id = _corner(db).id
    response = founder.post(
        f"/founder/tenants/{tenant_id}/support", data={"reason": "Long look", "minutes": 120}
    )
    assert response.status_code == 400 and "between 5 and 60" in response.text
