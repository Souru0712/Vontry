"""C-109 and C-121: the banners under the header, in order of seriousness; only an Owner is offered
an action only an Owner can take, and everyone else is told whom to ask."""

from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.db import SessionLocal
from app.models import SubscriptionStatus, Tenant, User
from tests.test_audit import corner, member  # noqa: F401

BANNER = re.compile(
    r'<div class="notice( \w+)? banner"><svg.*?</svg><div class="body">(.*?)</div>'
    r'(?:<div class="act">(.*?)</div>)?</div>',
    re.S,
)
LABEL = re.compile(r">([^<>]+)</(?:a|button)>")


def banners(html: str) -> list[tuple[str, str, str | None]]:
    """(kind, words, what its button says) for each banner on the page, from the top."""
    place = html.split('<div class="banners">')[1].split('<div class="wrap')[0]
    return [
        (kind.strip(), " ".join(words.split()), LABEL.search(act).group(1) if act else None)
        for kind, words, act in BANNER.findall(place)
    ]


def put(**columns) -> None:
    with SessionLocal() as db:
        tenant = db.scalars(select(Tenant)).one()
        for name, value in columns.items():
            setattr(tenant, name, value)
        db.commit()


def test_banners_stack_most_serious_first_with_the_owners_actions(corner):  # noqa: F811
    owner, _ = corner
    put(
        deletion_due_at=datetime(2027, 1, 24, 17, tzinfo=UTC),
        subscription_status=SubscriptionStatus.PAUSED,
    )
    with SessionLocal() as db:
        db.scalars(select(User)).one().email_verified_at = None
        db.commit()
    page = owner.get("/app/settings").text
    assert banners(page) == [
        ("error", "This business will be deleted on 24 Jan 2027.", "Keep it"),
        ("warn", "Your subscription is paused. Your inventory is still here.", "See your plan"),
        ("", "Confirm your email to invite your team and read invoices.", "Send the link again"),
        (
            "",
            "You run this business&rsquo;s account: protect it with two-step sign-in, so a stolen"
            " password alone can&rsquo;t open it.",
            "Turn it on",
        ),
    ]
    assert 'href="/app/subscription">See your plan</a>' in page


def test_everyone_else_reads_whom_to_ask_and_gets_no_button(corner):  # noqa: F811
    _owner, clients = corner
    administrator = member(clients, "max@corner.test", "administrator")
    put(
        deletion_due_at=datetime(2027, 1, 24, 17, tzinfo=UTC),
        subscription_status=SubscriptionStatus.CANCELED,
    )
    shown = banners(administrator.get("/app/settings").text)[:2]
    assert shown == [
        (
            "error",
            "This business will be deleted on 24 Jan 2027. Ask an Owner if it should be kept.",
            None,
        ),
        (
            "warn",
            "Your subscription has ended. Your inventory is still here; an Owner can subscribe to"
            " change it again.",
            None,
        ),
    ]


def test_the_end_of_a_trial_is_news_not_a_warning(corner):  # noqa: F811
    owner, clients = corner
    employee = member(clients, "eve@corner.test", "employee")
    put(trial_ends_at=datetime.now(UTC) + timedelta(days=4, hours=12))
    words = "5 days left of your trial."
    assert ("", words, "See the plans") in banners(owner.get("/app/settings").text)
    assert ("", words, None) in banners(employee.get("/app/settings").text)


def test_asking_for_the_link_again_answers_in_its_own_banner(corner):  # noqa: F811
    owner, _ = corner
    with SessionLocal() as db:
        db.scalars(select(User)).one().email_verified_at = None
        db.commit()
    for asked, words in (
        ("sent", "A new link is on its way."),
        ("wait", "Links went out recently: check your inbox, or ask again in an hour."),
    ):
        page = owner.get(f"/app/settings?verification={asked}").text
        assert ("", words, "Send the link again") in banners(page)


def test_a_page_with_nothing_to_say_has_no_banner(corner):  # noqa: F811
    _owner, clients = corner
    employee = member(clients, "eve@corner.test", "employee")
    page = employee.get("/app/settings?verified=1").text
    assert '<div class="banners">' not in page
    assert '<div class="body">Your email is confirmed.</div>' in page
