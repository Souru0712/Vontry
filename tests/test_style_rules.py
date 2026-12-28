"""FE-1 and FE-7 (ADR-0106): no styling is written into a template. FE-1 counted it (507 style=""
attributes, two <style> blocks), FE-2 and FE-6 removed it, and FE-7 holds it at zero (C-81):
style goes in app/web/static/css/, literal colours only in tokens/brand.css.

Emails are left out: they keep inline styles by design, and their redesign is a separate decision.
"""

from __future__ import annotations

import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "app" / "web" / "templates"

STYLE = re.compile(r'\bstyle="([^"]*)"')
# A hex colour that is not an HTML entity (&#8212;) or part of a word, or a colour function.
COLOUR = re.compile(r"(?<![&\w])#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?)\(")


def pages() -> dict[str, str]:
    return {
        path.relative_to(TEMPLATES).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(TEMPLATES.rglob("*.html"))
        if path.relative_to(TEMPLATES).parts[0] != "email"
    }


def _found(pattern: re.Pattern[str]) -> dict[str, int]:
    return {
        name: len(pattern.findall(text)) for name, text in pages().items() if pattern.search(text)
    }


def test_no_page_writes_a_style_attribute():
    assert _found(STYLE) == {}


def test_no_page_writes_a_style_block():
    assert _found(re.compile(r"<style\b")) == {}


def test_no_page_writes_a_literal_colour():
    assert _found(COLOUR) == {}


def test_no_condition_is_left_empty():
    """A style that depended on a condition keeps it: wave F once moved three warning colours
    out of their `{% if %}`, leaving it empty, and a dashboard figure of zero turned amber."""
    empty = re.compile(r"\{%-?\s*if\b[^%]*-?%\}\s*\{%-?\s*endif\s*-?%\}")
    assert {name for name, text in pages().items() if empty.search(text)} == set()


STATIC = TEMPLATES.parent / "static"
CSS = STATIC / "css"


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


def test_the_colour_pattern_tells_colours_from_entities_and_anchors():
    assert COLOUR.findall("color:#fff; background:rgba(0,0,0,.1)") == ["#fff", "rgba("]
    assert COLOUR.findall("&#8212; href=#add") == ["#add"]  # an anchor that spells hex still counts
    assert COLOUR.findall("&#8212; a#content") == []


# FE-3 (ADR-0106): the stylesheets themselves.
# Which sheets each kind of page links, in order (layouts/_document.html; marketing/landing.html).
LINKED = {
    "application": (
        "tokens/brand.css",
        "tokens/fonts.css",
        "tokens/semantic.css",
        "base.css",
        "layout.css",
        "components.css",
        "surfaces/app.css",
        "surfaces/legacy.css",
        "utilities.css",
        "pages/scan.css",
    ),
    "landing": (
        "tokens/brand.css",
        "tokens/fonts.css",
        "tokens/semantic.css",
        "surfaces/public.css",
        "surfaces/marketing.css",
        "surfaces/landing-motion.css",
    ),
}
# The other public pages: the application's sheets, then the header and footer they share with the
# landing page, then their own.
LINKED["public"] = (*LINKED["application"], "surfaces/public.css", "surfaces/public-pages.css")
# Every layout links these from FE-4, so a surface's classes must not collide with them (R-04).
SHARED = ("base.css", "layout.css", "components.css", "utilities.css")
GENERIC_FAMILY = re.compile(r"\b(?:sans-serif|serif|monospace|system-ui|ui-monospace|cursive)\b")
FACE = re.compile(r"@font-face\s*\{([^}]*)\}")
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
        if name == "tokens/fonts.css":
            text = FACE.sub("", text)  # it says where a family's file is, not where it is used
        literals = COLOUR.findall(text) + GENERIC_FAMILY.findall(text)
        literals += [v for v in FONT_VALUE.findall(text) if "var(" not in v and v != "inherit"]
        if literals:
            found[name] = literals
    assert found == {}


def test_every_typeface_is_served_from_here():
    """R-18 (ADR-0111): no page has a browser ask another company for a font. Each family the
    brand names has its files in static/fonts/, each file is used, and its licence is kept."""
    texts, fonts = sheets(), STATIC / "fonts"
    faces = FACE.findall(texts["tokens/fonts.css"])
    urls = re.findall(r"url\(\s*['\"]?([^'\")]+)", " ".join(texts.values()))
    assert not [url for url in urls if "//" in url and not url.startswith("data:")]
    files = {re.search(r"url\('([^']+)'\)", face)[1] for face in faces}
    assert {(CSS / "tokens" / name).resolve() for name in files} == set(fonts.glob("*.woff2"))
    assert all(path.read_bytes()[:4] == b"wOF2" for path in fonts.glob("*.woff2"))
    families = {re.search(r"font-family:\s*('[^']+')", face)[1] for face in faces}
    stacks = " ".join(re.findall(r"--font-[\w-]+:\s*([^;]+);", texts["tokens/brand.css"]))
    assert families == set(re.findall(r"'[^']+'", stacks)) - {"'Segoe UI'"}  # Windows' own
    assert {path.name.split("-")[0] for path in fonts.glob("*.woff2")} == {
        path.name.split("-")[0] for path in fonts.glob("*-OFL.txt")
    }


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
    for name in ("surfaces/marketing.css", "surfaces/public.css", "surfaces/landing-motion.css"):
        assert selector_classes(texts[name]) & shared == set(), name
    assert {"pill", "card", "small", "num", "wrap"} <= shared  # still the application's


# FE-4 (ADR-0106, plan §6.1): the cascade layers.
ORDER = "reset, tokens, base, layout, components, surface, page, utilities"
LAYERS = {
    "tokens/brand.css": ["tokens"],
    "tokens/fonts.css": ["tokens"],
    "tokens/semantic.css": ["tokens"],
    "base.css": ["reset", "base"],
    "layout.css": ["layout"],
    "components.css": ["components"],
    "surfaces/app.css": ["surface"],
    "surfaces/legacy.css": ["surface"],
    "surfaces/marketing.css": ["surface"],
    "surfaces/landing-motion.css": ["surface"],
    "surfaces/public.css": ["surface"],
    "surfaces/public-pages.css": ["surface"],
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


# Pages still laid out for the look before the redesign (RD-1, C-90): their content sits in
# `.legacy`, which gives it back the spacing the new components leave to a page. A page leaves this
# list in the step that redesigns it, and RD-7 deletes the sheet with the last of them.
NOT_REDESIGNED = {
    "app": """
        alert_settings audit batch billing_success business_settings catalog catalog_item
        categories connection count_session counts dashboard deletion deliveries delivery
        exceptions expiring exports floor health item_form item_import item_import_rows
        item_quick_add item_recipes location_form locations mapping_reprocess mappings mfa
        opening_count product product_form production products promotions receiving
        receiving_review recipe recipe_apply recipe_edit reorder report reports sales_daily
        sales_import sales_import_review sales_source scan settings stock_adjust stock_history
        subscription supplier suppliers sync_history team usage valuation waste waste_log
    """,
    "auth": """
        accept_invitation forgot_password mfa_challenge reset_password signup to_checkout
        verify_email
    """,
    "founder": """
        console health tenant verify
    """,
}


def is_legacy(text: str) -> bool:
    """Whether the page's content sits in `.legacy`, by its layout's own default or its own word."""
    if '"layouts/app.html"' in text:
        return "block wrap_class" not in text or "legacy" in text
    if '"layouts/auth.html"' in text:
        return "block page" not in text
    return '"layouts/founder.html"' in text or "legacy" in text


def test_only_the_pages_not_redesigned_yet_keep_the_old_spacing():
    """The list only shrinks: a new page, or one already redesigned, never takes the old sheet."""
    listed = {
        f"{area}/{page}.html" for area, names in NOT_REDESIGNED.items() for page in names.split()
    }
    found = {
        name
        for name, text in pages().items()
        if not name.startswith(("layouts/", "partials/", "components/")) and is_legacy(text)
    }
    assert found - listed == set(), "redesign the page instead of adding it here"
    assert listed - found == set(), "redesigned: take it off the list"
