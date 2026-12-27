"""C-124 (ADR-0114): the landing page's motion stays an addition to a page that is whole without it.

tests/test_browser_motion.py plays it in a browser; this holds what the files alone can show.
"""

from __future__ import annotations

import re

from tests.test_style_rules import STATIC, pages, sheets

MOTION = sheets()["surfaces/landing-motion.css"]
SCRIPT = (STATIC / "js" / "landing-motion.js").read_text(encoding="utf-8")
LANDING = pages()["marketing/landing.html"]


def test_every_motion_rule_asks_whether_motion_is_wanted():
    """Someone who asked for less motion, and a printed page, get none of the sheet."""
    inside = re.fullmatch(
        r"\s*@layer surface\s*\{\s*"
        r"@media screen and \(prefers-reduced-motion:no-preference\)\{(.*)\}\s*\}\s*",
        MOTION,
        re.S,
    )
    assert inside, "a rule outside the media query"
    depth = 0
    for char in inside[1]:
        depth += (char == "{") - (char == "}")
        assert depth >= 0, "the media query closes early"
    assert depth == 0


def test_only_the_landing_page_moves():
    """The application has no motion (DESIGN_HANDOFF §2.6)."""
    assert [name for name, text in pages().items() if "landing-motion" in text] == [
        "marketing/landing.html"
    ]
    assert [name for name, text in sheets().items() if "@keyframes" in text] == [
        "surfaces/landing-motion.css"
    ]


def test_every_kind_of_motion_in_the_page_has_its_rules():
    kinds = set(re.findall(r'data-motion="([\w-]+)"', LANDING))
    assert kinds == {"stock", "group", "self", "line", "frame", "note", "loop", "cards"}
    styled = set(re.findall(r'\[data-motion="([\w-]+)"\]', MOTION))
    # The frame's rules go by its own classes, .bento and .cell.
    assert kinds - styled == {"frame"}
    assert set(re.findall(r'"(line|loop|frame|cards)"', SCRIPT)) == {
        "line",
        "loop",
        "frame",
        "cards",
    }


def test_no_animation_repeats():
    """Everything plays once, so nothing needs a pause button (WCAG 2.2.2)."""
    assert not re.search(r"infinite|iteration-count|alternate", MOTION)


def test_no_price_is_animated():
    """A price is read, never counted up to (C-124)."""
    assert 'class="amt"' in LANDING
    assert "data-before" not in LANDING.split('id="pricing"', 1)[1]
