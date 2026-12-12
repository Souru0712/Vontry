"""The load-test scripts (T4.14): the seed builds through the services, the driver's screens load.

A small business stands in for A-03's maximum, so the scripts cannot rot between recorded runs.
"""

from __future__ import annotations

import math
import threading
import time
from collections import Counter
from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from starlette.testclient import TestClient

from app.access import OrgContext
from app.config import get_settings
from app.db import Base, is_postgres
from app.ledger.verify import drifts
from app.main import app
from app.models import (
    ExternalOrder,
    Membership,
    ProviderConnection,
    Receiving,
    SalesTransaction,
    StockCount,
    Tenant,
)
from app.providers import registry
from app.providers.simulated import SimulatedSquare
from app.providers.square.webhooks import signature_for
from app.security import hash_password
from load import consume, run, seed
from load.business import DRAFT_LINES, Pipeline, address, build_business
from load.profile import (
    FULL,
    LIGHT,
    RECIPE_LINES,
    Sample,
    Size,
    headroom_users,
    mean_basket,
    peak_sales_per_second,
    percentile,
    verdicts,
)

PASSWORD = "load-test-password"
SMALL = Size("full", items=24, products=3, lines_per_day=40, days=8, managers=1, employees=2)
KEY = "load-webhook-key"


@pytest.fixture
def built(db, tmp_path):
    """A small connected business and a light one, as the seed builds them."""
    before = dict(registry.adapters)
    square = SimulatedSquare(tmp_path / "square.json")
    registry.register(square)
    pipeline = Pipeline()
    now = datetime.now(UTC)
    try:
        with square.batched():
            tenants = [
                build_business(
                    db,
                    index=1,
                    size=SMALL,
                    now=now,
                    password_hash=hash_password(PASSWORD),
                    pos=square,
                    pipeline=pipeline,
                ),
                build_business(
                    db,
                    index=1,
                    size=LIGHT,
                    now=now,
                    password_hash=hash_password(PASSWORD),
                    pos=square,
                    pipeline=pipeline,
                ),
            ]
        yield db, tenants, pipeline
    finally:
        registry.adapters.clear()
        registry.adapters.update(before)


def _rows(db, table: str, tenant_id: int) -> int:
    t = Base.metadata.tables[table]
    return db.scalar(select(func.count()).select_from(t).where(t.c.tenant_id == tenant_id))


def test_the_profile_is_a_03_and_the_scoring_is_nearest_rank():
    assert (FULL.items, FULL.lines_per_day, FULL.users, FULL.days) == (1000, 1500, 15, 90)
    assert mean_basket() == pytest.approx(1.6)
    # 500 businesses x 1,500 lines / 1.6 lines an order x 15 % in the peak hour.
    assert peak_sales_per_second() == pytest.approx(19.53, abs=0.01)
    assert headroom_users() == 1000
    assert percentile([0.1, 0.2, 0.3, 0.4], 50) == 0.2
    assert percentile([float(n) for n in range(1, 101)], 95) == 95.0
    assert math.isnan(percentile([], 95))


def test_verdicts_score_full_businesses_only_and_say_what_was_not_measured():
    samples = [Sample("item list", "PERF-01", "full", 0.2, True) for _ in range(99)]
    samples.append(Sample("item list", "PERF-01", "full", 0.9, False))  # an error, not timed
    samples += [Sample("item list", "PERF-01", "light", 9.0, True)]  # never scored
    samples += [Sample("dashboard", "PERF-02", "full", 2.0, True) for _ in range(20)]
    found = {v.target: v for v in verdicts(samples, capacity=25.0)}
    assert found["PERF-01"].passed is True  # p95 0.2 s, 1 % errors
    assert found["PERF-02"].passed is False  # p95 2.0 s over 1.5 s
    assert found["PERF-04"].passed is True  # 25 sales/s against 19.5 needed
    assert found["PERF-03"].passed is None and found["PERF-06"].passed is None
    assert verdicts([], capacity=10.0)[3].passed is False  # PERF-04 short of the peak


def test_the_seed_builds_a_business_through_the_services(built):
    db, (full, light), pipeline = built
    org = OrgContext.system(full["tenant_id"])
    members = Counter(
        m.role for m in db.scalars(select(Membership)) if m.tenant_id == full["tenant_id"]
    )
    assert members == {"owner": 1, "manager": 1, "employee": 2}
    assert full["users"]["employee"] == [address(SMALL, 1, "employee", n) for n in (1, 2)]
    assert _rows(db, "inventory_items", full["tenant_id"]) == SMALL.items
    # Every order Square took became one sale; a sale moves at least its five recipe items
    # (lines sharing an item post one movement for it).
    orders = db.scalar(select(func.count()).select_from(ExternalOrder))
    sales = db.scalar(select(func.count()).select_from(SalesTransaction))
    assert orders == sales == pipeline.orders == pipeline.sales > 0
    assert _rows(db, "inventory_movements", full["tenant_id"]) >= sales * RECIPE_LINES
    assert pipeline.capacity and pipeline.as_dict()["capacity_last_week"]
    assert drifts(db, org) == []
    # Ready to load: an open full count, a draft delivery, and Square let go.
    count = db.get(StockCount, full["count_id"])
    assert (count.scope, count.status) == ("full", "open")
    draft = db.get(Receiving, full["receiving_id"])
    assert draft.status == "draft" and 0 < len(draft.lines) <= DRAFT_LINES
    connection = db.scalars(
        select(ProviderConnection).where(ProviderConnection.tenant_id == full["tenant_id"])
    ).one()
    assert connection.status != "active"
    # A light business fills the count: no history, Standalone, still ready to load.
    tenant = db.get(Tenant, light["tenant_id"])
    assert tenant.billing_plan.code == "standalone"
    assert _rows(db, "sales_transactions", light["tenant_id"]) == 0
    assert _rows(db, "inventory_items", light["tenant_id"]) == LIGHT.items


def test_every_screen_the_driver_opens_loads_for_each_role(built):
    _db, tenants, _pipeline = built
    for tenant in tenants:
        for role, people in (
            ("manager", tenant["users"]["manager"]),
            ("employee", tenant["users"]["employee"]),
        ):
            user = run.VirtualUser(TestClient(app), tenant, role, people[0], seed=1)
            user.sign_in(PASSWORD)
            for step in run.STEPS[role]:
                sample, status = user.run(step)
                assert sample.ok, (tenant["size"], role, step.name, status)


def test_a_wrong_password_stops_the_run(built):
    _db, (full, _light), _pipeline = built
    user = run.VirtualUser(TestClient(app), full, "manager", full["users"]["owner"][0], seed=1)
    with pytest.raises(run.SignInFailed, match="seeded environment"):
        user.sign_in("not-the-password")


class ThreadClock:
    """The driver's clock, per thread and moved only by its own sleeps."""

    perf_counter = staticmethod(time.perf_counter)  # a screen's timing stays real

    def __init__(self) -> None:
        self._now = threading.local()

    def monotonic(self) -> float:
        return getattr(self._now, "at", 0.0)

    def sleep(self, seconds: float) -> None:
        self._now.at = self.monotonic() + seconds


def test_a_busy_server_refusing_some_sign_ins_is_reported_not_thrown_away(built, monkeypatch):
    _db, (full, light), _pipeline = built
    # On the wall clock a slow sign-in (password hashing) could use up the whole short run and
    # leave nobody a scored screen; on this clock what each person opens is fixed by the seeds.
    monkeypatch.setattr(run, "time", ThreadClock())
    plan = run.plan_users([full, light], full_each=2, light_each=1)
    plan[0] = (plan[0][0], plan[0][1], "nobody@load.test")
    recorder = run.drive(
        plan,
        client=lambda: TestClient(app),
        password=PASSWORD,
        duration=0.3,
        ramp=0.1,
        think=0.05,
        webhook=None,
    )
    assert len(recorder.sign_in_failures) == 1
    assert recorder.samples, "the others went on to open their screens"
    settings = {"started": "now", "base_url": "test", "users": 3, "businesses": "1 full, 1 light"}
    settings |= {"think": 0.05, "duration": 0.3, "ramp": 0.1}
    data, markdown = run.report(recorder, {"tenants": []}, settings, [])
    assert data["sign_in_failures"] == 1 and "1 of 3 sign-ins failed" in markdown

    with pytest.raises(run.SignInFailed, match="every sign-in failed"):
        run.drive(
            plan,
            client=lambda: TestClient(app),
            password="not-the-password",
            duration=0.1,
            ramp=0.0,
            think=0.05,
            webhook=None,
        )


def test_the_consumption_rate_is_measured_and_rolled_back(built):
    db, (full, _light), _pipeline = built
    tenant_id = full["tenant_id"]
    db.commit()  # what the seed left pending, so the count below is what is stored
    movements = _rows(db, "inventory_movements", tenant_id)

    rate = consume.measure(tenant_id, 20)

    assert rate.sales == 20 and rate.seconds > 0 and rate.queries > 0
    assert "sales/s" in str(rate)
    if is_postgres():
        # pysqlite opens no transaction before a savepoint, so on SQLite the first posting's
        # savepoint commits on release; the script is for Postgres, where it all rolls back.
        db.expire_all()
        assert _rows(db, "inventory_movements", tenant_id) == movements
        assert drifts(db, OrgContext.system(tenant_id)) == []


def test_the_driver_signs_webhooks_as_square_does(db, monkeypatch):
    monkeypatch.setattr(get_settings(), "square_webhook_signature_key", KEY, raising=False)
    url = get_settings().app_base_url.rstrip("/") + run.WEBHOOK_PATH
    body = run.webhook_body()
    assert run.sign(url, body, KEY) == signature_for(url, body, KEY)
    answer = TestClient(app).post(
        run.WEBHOOK_PATH,
        content=body,
        headers={"x-square-hmacsha256-signature": run.sign(url, body, KEY)},
    )
    assert answer.status_code == 200 and answer.json() == {"ignored": "unknown merchant"}


def test_a_short_drive_scores_and_reports(built, monkeypatch):
    _db, (full, light), pipeline = built
    monkeypatch.setattr(get_settings(), "square_webhook_signature_key", KEY, raising=False)
    plan = run.plan_users([full, light], full_each=2, light_each=1)
    assert [(t["size"], role) for t, role, _email in plan] == [
        ("full", "manager"),
        ("full", "employee"),
        ("light", "manager"),
    ]
    url = get_settings().app_base_url.rstrip("/") + run.WEBHOOK_PATH
    recorder = run.drive(
        plan,
        client=lambda: TestClient(app),
        password=PASSWORD,
        duration=1.5,
        ramp=0.3,
        think=0.05,
        webhook=(url, KEY, 4.0),
    )
    assert recorder.samples and all(s.ok for s in recorder.samples), recorder.statuses
    assert {"PERF-07"} <= {s.target for s in recorder.samples}
    manifest = {"tenants": [full, light], "pipeline": pipeline.as_dict(), "rows": {"tenants": 2}}
    settings = {"started": "now", "base_url": "test", "users": 3, "businesses": "1 full, 1 light"}
    settings |= {"think": 0.05, "duration": 1.5, "ramp": 0.3}
    found = verdicts(recorder.samples, pipeline.capacity)
    data, markdown = run.report(recorder, manifest, settings, found)
    assert "| PERF-07 |" in markdown and "Full businesses (ms):" in markdown
    assert data["rows"] == {"tenants": 2}


def test_the_seed_refuses_production_and_live_accounts(monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    with pytest.raises(SystemExit, match="production"):
        seed.refuse_unsafe()
    monkeypatch.setattr(settings, "app_env", "staging")
    monkeypatch.setattr(settings, "smtp_host", "smtp.example.com")
    with pytest.raises(SystemExit, match="SMTP_HOST"):
        seed.refuse_unsafe()


def test_the_seed_needs_a_password(monkeypatch):
    monkeypatch.delenv("LOAD_PASSWORD", raising=False)
    with pytest.raises(SystemExit, match="LOAD_PASSWORD"):
        seed.main(["--full", "0"])
