"""FE-1 (ADR-0106): ratchets on styling written into templates. Each count may only fall: FE-2 moves
the <style> blocks into stylesheets, FE-6 removes the style="" attributes wave by wave, and FE-7
sets every limit to zero (C-81). When a change removes some, lower the limit in the same change.

Emails are left out: they keep inline styles by design, and their redesign is a separate decision.
"""

from __future__ import annotations

import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"

# Counted 2026-12-09 at 346b997 (the FE-1 baseline).
MAX_STYLE_ATTRIBUTES = 507
MAX_STYLE_BLOCKS = 0  # FE-2 moved base.html's and app/scan.html's into app/web/static/css/
MAX_COLOURS_IN_STYLE_ATTRIBUTES = 8
MAX_FONT_FAMILIES_IN_STYLE_ATTRIBUTES = 1

STYLE = re.compile(r'\bstyle="([^"]*)"')
# A hex colour that is not an HTML entity (&#8212;) or part of a word, or a colour function.
COLOUR = re.compile(r"(?<![&\w])#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\(")


def pages() -> dict[str, str]:
    return {
        path.relative_to(TEMPLATES).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(TEMPLATES.rglob("*.html"))
        if path.relative_to(TEMPLATES).parts[0] != "email"
    }


def _per_page(count) -> tuple[int, str]:
    found = {name: count(text) for name, text in pages().items()}
    detail = ", ".join(f"{name} {n}" for name, n in sorted(found.items(), key=lambda i: -i[1]) if n)
    return sum(found.values()), detail


def test_style_attributes_do_not_grow():
    total, detail = _per_page(lambda text: len(STYLE.findall(text)))
    assert total <= MAX_STYLE_ATTRIBUTES, f"{total} style attributes: {detail}"


def test_style_blocks_do_not_grow():
    total, detail = _per_page(lambda text: len(re.findall(r"<style\b", text)))
    assert total <= MAX_STYLE_BLOCKS, f"{total} <style> blocks: {detail}"


def test_colours_and_fonts_written_into_style_attributes_do_not_grow():
    colours, detail = _per_page(
        lambda text: sum(len(COLOUR.findall(v)) for v in STYLE.findall(text))
    )
    assert colours <= MAX_COLOURS_IN_STYLE_ATTRIBUTES, f"{colours} colours: {detail}"
    fonts, detail = _per_page(lambda text: sum(v.count("font-family") for v in STYLE.findall(text)))
    assert fonts <= MAX_FONT_FAMILIES_IN_STYLE_ATTRIBUTES, f"{fonts} font families: {detail}"


def test_the_colour_pattern_tells_colours_from_entities_and_anchors():
    assert COLOUR.findall("color:#fff; background:rgba(0,0,0,.1)") == ["#fff", "rgba("]
    assert COLOUR.findall("&#8212; href=#add") == ["#add"]  # an anchor that spells hex still counts
    assert COLOUR.findall("&#8212; a#content") == []
