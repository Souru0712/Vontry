"""FE-1 (ADR-0106): ratchets on styling written into templates. Each count may only fall: FE-2 moves
the <style> blocks into stylesheets, FE-6 removes the style="" attributes wave by wave, and FE-7
sets every limit to zero (C-81). When a change removes some, lower the limit in the same change.

Emails are left out: they keep inline styles by design, and their redesign is a separate decision.
"""

from __future__ import annotations

import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"

# Counted 2026-12-09 at 346b997 (the FE-1 baseline): 507; 469 after FE-6 wave A (auth/ and
# founder/, 38); 449 after wave B (marketing/, 20); 351 after wave C (settings and
# administration, 98); 237 after wave D (catalog, products and recipes, 114); 101 after
# wave E (the floor and stock operations, 136); 0 after wave F (the dashboard, reports and
# the shared partials, 101).
MAX_STYLE_ATTRIBUTES = 0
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


# FE-6: the folders and pages on the components, wave by wave; none may take a style="" again.
MIGRATED = (
    ("auth", "founder", "marketing")
    + tuple(
        f"app/{name}.html"
        for name in """
        settings business_settings alert_settings mfa deletion locations location_form
        sales_source team connection sync_history mappings mapping_reprocess exports audit
        subscription billing_success not_entitled
        catalog item_form catalog_item categories item_import item_import_rows item_quick_add
        item_recipes products product product_form recipe recipe_edit recipe_apply stock_adjust
        stock_history
        floor counts count_session opening_count expiring batch waste waste_log production
        receiving receiving_review deliveries delivery scan usage sales_daily sales_import
        sales_import_review
        dashboard _sales_status _health_block exceptions reorder suppliers supplier reports report
        valuation health promotions
    """.split()  # waves C (settings and administration), D (catalog, products and recipes), E
        # (the floor and stock operations), F (the dashboard and reports)
    )
    + (
        "partials/app/business_notices.html",
        "partials/app/business_switcher.html",
        "partials/shared/log_out.html",
        "partials/shared/session_notices.html",
    )
)


def test_pages_moved_onto_the_components_keep_no_style_attributes():
    found = {
        name: len(STYLE.findall(text))
        for name, text in pages().items()
        if (name.split("/")[0] in MIGRATED or name in MIGRATED) and STYLE.search(text)
    }
    assert found == {}


def test_no_condition_is_left_empty():
    """A style that depended on a condition keeps it: wave F once moved three warning colours
    out of their `{% if %}`, leaving it empty, and a dashboard figure of zero turned amber."""
    empty = re.compile(r"\{%-?\s*if\b[^%]*-?%\}\s*\{%-?\s*endif\s*-?%\}")
    assert {name for name, text in pages().items() if empty.search(text)} == set()


CSS = TEMPLATES.parent / "static" / "css"


def test_scripts_write_their_own_markup():
    # FE-6 changes no script: a macro's markup inside a JavaScript string is not reviewed as script
    macro = re.compile(r"\{\{-? ?(actions|data|feedback|forms|structure)\.|\{% call ")
    found = [
        name
        for name, text in pages().items()
        for block in re.findall(r"<script\b.*?</script>", text, re.S)
        if macro.search(block)
    ]
    assert found == []


def test_every_layout_and_utility_class_a_template_uses_has_a_rule():
    defined = set()
    for sheet in CSS.rglob("*.css"):
        defined |= set(re.findall(r"\.([lu]-[\w-]+)", sheet.read_text(encoding="utf-8")))
    # Any quoted string: a class reaches a page in class="" and as a macro's argument alike.
    used = {
        (name, cls)
        for name, text in pages().items()
        for value in re.findall(r'"([^"\n]*)"|\'([^\'\n]*)\'', text)
        for cls in re.findall(r"(?<![\w/.-])([lu]-[a-z][\w-]*)", "".join(value))
    }
    assert sorted(u for u in used if u[1] not in defined) == []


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


# FE-3 (ADR-0106): the stylesheets themselves.
CSS = TEMPLATES.parent / "static" / "css"
# Which sheets each kind of page links, in order (layouts/_document.html; marketing/landing.html).
LINKED = {
    "application": (
        "tokens/brand.css",
        "tokens/semantic.css",
        "base.css",
        "layout.css",
        "components.css",
        "surfaces/app.css",
        "utilities.css",
        "pages/scan.css",
    ),
    "landing": ("tokens/brand.css", "tokens/semantic.css", "surfaces/marketing.css"),
}
# Every layout links these from FE-4, so a surface's classes must not collide with them (R-04).
SHARED = ("base.css", "layout.css", "components.css", "utilities.css")
GENERIC_FAMILY = re.compile(r"\b(?:sans-serif|serif|monospace|system-ui|ui-monospace|cursive)\b")
FONT_VALUE = re.compile(r"(?<![\w-])font(?:-family)?\s*:\s*([^;}]*)")


def sheets() -> dict[str, str]:
    """Every stylesheet under static/css/, without its comments."""
    return {
        path.relative_to(CSS).as_posix(): re.sub(
            r"/\*.*?\*/", "", path.read_text("utf-8"), flags=re.S
        )
        for path in sorted(CSS.rglob("*.css"))
    }


def selector_classes(text: str) -> set[str]:
    preludes = [p for p in re.findall(r"([^{};]+)\{", text) if not p.strip().startswith("@")]
    return {name for p in preludes for name in re.findall(r"\.([_a-zA-Z][\w-]*)", p)}


def test_colours_and_font_families_are_written_only_in_the_brand_file():
    """A new brand changes tokens/brand.css alone; every other sheet names a token."""
    found = {}
    for name, text in sheets().items():
        if name == "tokens/brand.css":
            continue
        literals = COLOUR.findall(text) + GENERIC_FAMILY.findall(text)
        literals += [v for v in FONT_VALUE.findall(text) if "var(" not in v and v != "inherit"]
        if literals:
            found[name] = literals
    assert found == {}


def test_the_token_files_only_define_tokens():
    for name in ("tokens/brand.css", "tokens/semantic.css"):
        text = sheets()[name]
        preludes = [p.strip() for p in re.findall(r"([^{};]+)\{", text)]
        assert preludes == ["@layer tokens", ":root"], name
        body = text.split(":root", 1)[1].split("{", 1)[1].rsplit("}", 2)[0]
        declarations = [d.strip() for d in body.split(";") if d.strip()]
        assert declarations and all(d.startswith("--") for d in declarations), name


def test_every_token_a_page_uses_is_defined_in_the_sheets_it_links():
    """A misspelt or missing token fails silently in the browser, so it fails here."""
    texts = sheets()
    assert set(texts) == {name for names in LINKED.values() for name in names}, "a new sheet"
    missing = {}
    for page, names in LINKED.items():
        defined = {d for n in names for d in re.findall(r"(--[\w-]+)\s*:", texts[n])}
        for n in names:
            used = set(re.findall(r"var\(\s*(--[\w-]+)", texts[n])) - defined
            if used:
                missing[f"{page}: {n}"] = sorted(used)
    assert missing == {}


def test_the_marketing_surface_shares_no_class_with_the_shared_sheets():
    """FE-3: .pill, .card, .small, .num and .wrap are mk- on the landing page, so its sheet and
    the shared ones (components.css among them) can load together."""
    texts = sheets()
    shared = set().union(*(selector_classes(texts[name]) for name in SHARED))
    assert selector_classes(texts["surfaces/marketing.css"]) & shared == set()
    assert {"pill", "card", "small", "num", "wrap"} <= shared  # still the application's


# FE-4 (ADR-0106, plan §6.1): the cascade layers.
ORDER = "reset, tokens, base, layout, components, surface, page, utilities"
LAYERS = {
    "tokens/brand.css": ["tokens"],
    "tokens/semantic.css": ["tokens"],
    "base.css": ["reset", "base"],
    "layout.css": ["layout"],
    "components.css": ["components"],
    "surfaces/app.css": ["surface"],
    "surfaces/marketing.css": ["surface"],
    "pages/scan.css": ["page"],
    "utilities.css": ["utilities"],
}


def top_level_blocks(text: str) -> list[str]:
    """The prelude of every block at the top of a sheet (comments already removed)."""
    preludes, depth, start = [], 0, 0
    for i, char in enumerate(text):
        if char == "{":
            if depth == 0:
                preludes.append(text[start:i].split(";")[-1].strip())
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                start = i + 1
    assert depth == 0, "unbalanced braces"
    return preludes


def test_every_rule_sits_in_its_cascade_layer():
    """A rule outside a layer would beat every layer whatever its selector, so none is left
    outside one; the order is stated once, in the first sheet every page links (brand.css)."""
    texts = sheets()
    assert set(texts) == set(LAYERS), "a new sheet: give it its layer"
    assert all(names[0] == "tokens/brand.css" for names in LINKED.values())
    for name, text in texts.items():
        statements = [s.strip() for s in re.findall(r"@layer\s+([^{;]+);", text)]
        assert statements == ([ORDER] if name == "tokens/brand.css" else []), name
        assert top_level_blocks(text) == [f"@layer {layer}" for layer in LAYERS[name]], name
