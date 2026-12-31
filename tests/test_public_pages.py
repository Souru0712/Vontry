"""RD-6: the public pages say only what the product does, and share one frame.

tests/test_browser_public_pages.py opens them in a browser; tests/test_legal_pages.py holds what the
legal pages must say.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.web.marketing import SUITS

PAGES = ("/", "/pricing", "/consultation", "/terms", "/privacy", "/subprocessors", "/support")
# What the landing page claimed before RD-6. Nothing is written to Square and its counts are never
# read (C-34); only a count sets a balance (ADR-0047); the reading times are ours, not the owner's.
NEVER = (
    "source of truth",
    "push corrections",
    "keeps Square in step",
    "Square counts it",
    "re-anchor",
    "cadence",
    "cannot be received twice",
)


def flat(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


@pytest.fixture
def visitor(db):
    with TestClient(app) as client:
        yield client


def test_no_public_page_claims_what_the_product_does_not_do(visitor):
    found = {
        page: claims
        for page in PAGES
        if (claims := [c for c in NEVER if c.lower() in visitor.get(page).text.lower()])
    }
    assert found == {}


def test_the_length_of_the_trial_is_the_setting(visitor, monkeypatch):
    """ADR-0091: no page types it in."""
    monkeypatch.setattr(get_settings(), "trial_days", 14)
    for page in ("/", "/pricing", "/consultation"):
        text = flat(visitor.get(page).text)
        assert "14 days free" in text and "30 days" not in text, page


def test_each_plan_says_whom_it_suits(visitor):
    """MKT-05: a visitor can tell the plans apart, whether or not they have a POS."""
    for page in ("/", "/pricing"):
        text = flat(visitor.get(page).text)
        assert all(line in text for line in SUITS.values()), page


def test_every_public_page_has_one_header_and_its_links_open(visitor):
    """The menu a phone shows holds the same links, and the legal pages (MKT-04)."""
    landing = visitor.get("/").text
    for page in PAGES:
        html = visitor.get(page).text
        header = re.search(r"<header\b.*?</header>", html, re.S)
        assert header, page
        bar, menu = header[0].split('<details class="site-menu">')
        links = {part: re.findall(r'href="([^"]+)"', part) for part in (bar, menu)}
        assert set(links[bar]) - {"/", "/consultation"} <= set(links[menu]), page
        assert {"/support", "/terms", "/privacy", "/subprocessors", "/login"} <= set(links[menu])
        for href in {*links[bar], *links[menu]}:
            path, _, section = href.partition("#")
            assert visitor.get(path or "/").status_code == 200, href
            assert not section or f'id="{section}"' in landing, href


@pytest.mark.parametrize(("page", "sections"), [("/terms", 22), ("/privacy", 14)])
def test_a_long_legal_page_lists_its_own_headings(visitor, page, sections):
    """MKT-07. The list is made from the text's headings, so every heading needs an id."""
    html = visitor.get(page).text
    text = html.split('<div class="pub-text">', 1)[1]
    headings = re.findall(r'<h2(?: id="([\w-]+)")?>(.*?)</h2>', text)
    assert len(headings) == sections and all(name for name, _ in headings)
    assert len({name for name, _ in headings}) == sections
    listed = re.findall(r'<li><a href="#([\w-]+)">(.*?)</a></li>', html)
    assert listed == headings * 2  # beside the text, and above it on a small screen
