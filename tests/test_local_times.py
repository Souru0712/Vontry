"""C-57: instants read in the business's own time zone, never UTC."""

from __future__ import annotations

from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.access import OrgContext
from app.access.permissions import role_permissions
from app.exceptions import record_exception
from app.main import app
from app.notify.email import _env as email_env
from app.transform.business_days import local_time
from app.transform.exceptions import Finding
from app.web.templating import templates
from app.zones import business_zone

NY = "America/New_York"
WINTER = datetime(2026, 11, 20, 12, 45, tzinfo=UTC)  # 07:45 in New York
SUMMER = datetime(2026, 7, 20, 12, 45, tzinfo=UTC)  # 08:45 in New York


def test_an_instant_reads_in_its_zone_with_daylight_saving():
    assert local_time(WINTER, NY, "%H:%M %Z") == "07:45 EST"
    assert local_time(SUMMER, NY, "%H:%M %Z") == "08:45 EDT"
    assert local_time(WINTER.replace(tzinfo=None), NY, "%H:%M") == "07:45"  # naive is UTC


def test_the_page_filter_reads_the_request_zone_else_utc():
    page = templates.env.from_string('{{ t|local("%d %b %H:%M %Z") }}')
    request = SimpleNamespace(state=SimpleNamespace(tz=NY))
    assert page.render(t=WINTER, request=request) == "20 Nov 07:45 EST"
    assert page.render(t=WINTER, request=SimpleNamespace(state=SimpleNamespace())) == (
        "20 Nov 12:45 UTC"
    )
    assert page.render(t=None, request=request) == ""


def test_an_email_reads_the_zone_it_is_given():
    email = email_env.from_string('{{ t|local("%H:%M %Z") }}')
    assert email.render(t=WINTER, tz=NY) == "07:45 EST"
    assert email.render(t=WINTER) == "12:45 UTC"


def test_a_business_reads_its_first_locations_zone(db, tenant, location):
    org = OrgContext.system(tenant.id)
    assert business_zone(db, org) == "UTC"
    location.timezone = NY
    db.commit()
    assert business_zone(db, org) == NY


def test_the_exceptions_page_shows_when_in_new_york_time(db, tenant, location):
    location.timezone = NY
    org = OrgContext(tenant_id=tenant.id, permissions=role_permissions("owner"))
    record_exception(
        db,
        org,
        Finding(
            type="unmapped_product",
            subject_type="external_product",
            subject_id="VAR-1",
            title="Oat latte is not mapped",
            location_id=location.id,
        ),
        now=WINTER,
    )
    db.commit()
    with TestClient(app) as client:
        client.post("/login", data={"email": "owner@rosewood.test", "password": "a-good-password"})
        page = client.get("/app/exceptions").text
    assert "Nov 20, 07:45 EST" in page
    assert "12:45 UTC" not in page
