"""D-1 (workflow UX audit): the Expiring page's today is the location's business day, never
UTC's date (ADR-0027, AC-ADM-01)."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import app.web.dashboard as dashboard
from app.main import app
from app.models import ItemLocation, Location, TrackMode
from app.units import Dimension
from tests.batch_helpers import dated
from tests.ledger_helpers import opened

PASSWORD = "a-good-password"  # noqa: S105 (the test accounts', as in conftest)
# 05:30 UTC on 15 January is 21:30 on the 14th in Los Angeles and 18:30 on the 15th in Auckland.
EVENING_IN_LOS_ANGELES = datetime(2027, 1, 15, 5, 30, tzinfo=UTC)
# 20:00 UTC on 14 January is already 09:00 on the 15th in Auckland.
MORNING_IN_AUCKLAND = datetime(2027, 1, 14, 20, 0, tzinfo=UTC)


def pin(monkeypatch, at: datetime) -> None:
    """The page's clock reads `at`; the rest of the app keeps the real one."""

    class Pinned(datetime):
        @classmethod
        def now(cls, tz=None):
            return at if tz is None else at.astimezone(tz)

    monkeypatch.setattr(dashboard, "datetime", Pinned)


def signed_in() -> TestClient:
    client = TestClient(app)
    client.__enter__()
    client.post("/login", data={"email": "owner@rosewood.test", "password": PASSWORD})
    return client


def placed(db, location, zone, cutoff=0):
    location.timezone = zone
    location.business_day_cutoff_hour = cutoff
    db.commit()
    return location


def second_location(db, tenant, zone):
    place = Location(
        tenant_id=tenant.id,
        provider="demo",
        provider_location_id="loc-2",
        name="Harbour",
        timezone=zone,
    )
    db.add(place)
    db.commit()
    return place


def lot(db, place, name, expires_on: date):
    item = ItemLocation(
        tenant_id=place.tenant_id,
        location_id=place.id,
        slug=f"{name.lower()}-{place.id}",
        name=name,
        dimension=Dimension.COUNT,
        stock_unit="each",
        track_mode=TrackMode.MANUAL,
    )
    db.add(item)
    db.flush()
    opened(db, item, qty=Decimal(10), at=EVENING_IN_LOS_ANGELES - timedelta(days=30))
    batch = dated(db, item, 4, expires_on, at=EVENING_IN_LOS_ANGELES - timedelta(days=30))
    db.commit()
    return batch


def days_left(page: str, batch) -> str:
    """The "today" / "in N days" / "N days ago" under a lot's best-before date."""
    after = page.split(f'href="/app/expiring/batches/{batch.id}"', 1)[1]
    return " ".join(after.split('<div class="small muted">', 1)[1].split("</div>", 1)[0].split())


def test_d1_a_location_behind_utc_reads_its_own_evening(db, location, monkeypatch):
    place = placed(db, location, "America/Los_Angeles")
    batch = lot(db, place, "Yoghurt", date(2027, 1, 14))
    pin(monkeypatch, EVENING_IN_LOS_ANGELES)  # UTC is already on the 15th
    page = signed_in().get("/app/expiring").text
    assert "as of 14 Jan" in page
    assert 'min="2027-01-14"' in page  # the field takes today's date in Los Angeles
    assert days_left(page, batch) == "today"  # not past its date while the day is still open


def test_d1_a_location_ahead_of_utc_reads_its_own_morning(db, location, monkeypatch):
    place = placed(db, location, "Pacific/Auckland")
    batch = lot(db, place, "Yoghurt", date(2027, 1, 14))
    pin(monkeypatch, MORNING_IN_AUCKLAND)  # UTC is still on the 14th
    page = signed_in().get("/app/expiring").text
    assert "as of 15 Jan" in page
    assert 'min="2027-01-15"' in page  # yesterday in Auckland is refused
    assert days_left(page, batch) == "1 day ago"


def test_d1_before_the_cutoff_hour_today_is_still_the_day_before(db, location, monkeypatch):
    placed(db, location, "UTC", cutoff=4)
    lot(db, location, "Yoghurt", date(2027, 1, 20))
    pin(monkeypatch, datetime(2027, 1, 15, 2, 0, tzinfo=UTC))
    page = signed_in().get("/app/expiring").text
    assert "as of 14 Jan" in page and 'min="2027-01-14"' in page


@pytest.mark.parametrize("shown", ["all", "harbour"])
def test_d1_every_location_shown_reads_the_earliest_business_day(
    db, tenant, location, monkeypatch, shown
):
    main = placed(db, location, "America/Los_Angeles")
    harbour = second_location(db, tenant, "Pacific/Auckland")
    in_main = lot(db, main, "Yoghurt", date(2027, 1, 14))
    in_harbour = lot(db, harbour, "Cream", date(2027, 1, 14))
    pin(monkeypatch, EVENING_IN_LOS_ANGELES)  # the 14th in Los Angeles, the 15th in Auckland
    if shown == "all":
        page = signed_in().get("/app/expiring").text
        # The field must not refuse the 14th for an item at Main, which is still on the 14th.
        assert "as of 14 Jan" in page and 'min="2027-01-14"' in page
        # Each lot still reads its own location's day.
        assert days_left(page, in_main) == "today"
        assert days_left(page, in_harbour) == "1 day ago"
    else:
        page = signed_in().get(f"/app/expiring?location={harbour.id}").text
        assert "as of 15 Jan" in page and 'min="2027-01-15"' in page
        assert days_left(page, in_harbour) == "1 day ago"
