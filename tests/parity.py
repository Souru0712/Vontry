"""The pure half of the UI parity harness (FE-1, ADR-0106): normalising what a page served and
comparing two captures. The capture itself is `tests/test_ui_parity.py`.

A capture is a folder: one `.html` file per page as the server sent it, and one `.png` per page
and screen width. Normalising happens at comparison time, so a mask can be added without
capturing again.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops

MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*"

# Values that differ between two renders of the same page and say nothing about its structure.
# Per-request tokens are never shown, so they are masked in the HTML only.
TOKENS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r'(name="csrf_token" value=")[^"]*(")'), r"\g<1><csrf>\g<2>"),
    (re.compile(r'(name="token" value=")[^"]*(")'), r"\g<1><form-token>\g<2>"),
    (re.compile(r'(nonce=")[^"]*(")'), r"\g<1><nonce>\g<2>"),
    (re.compile(r'(<path class="qrline"[^>]*\bd=")[^"]*(")'), r"\g<1><qr>\g<2>"),
]
# The clock (instants, business dates, relative times) and a new two-step secret are on screen:
# masked in the HTML and, before each screenshot, in the page itself.
VISIBLE: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(
            r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:[+-]\d{2}:?\d{2}|Z)?)?"
        ),
        "<date>",
    ),
    (
        re.compile(rf"\b(?:\d{{1,2}} {MONTH}(?: \d{{4}})?|{MONTH} \d{{1,2}}(?:, \d{{4}})?)\b"),
        "<date>",
    ),
    (re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s?[AaPp][Mm])?\b"), "<time>"),
    (re.compile(r"\b\d+ (?:second|minute|hour|day)s? ago\b"), "<ago>"),
    (re.compile(r"\b(?:[A-Z2-7]{4} ){7}[A-Z2-7]{4}\b"), "<secret>"),
]
# A QR code is drawn, not written: a screenshot paints a box over it instead.
UNREADABLE = ["svg:has(path.qrline)"]

# The visible masks, applied in the browser to text and field values before a screenshot, so the
# pixels compare as the HTML does. The page receives the patterns above (`browser_masks()`): one
# source for both, and the Python syntax used in them is also JavaScript's.
MASK_SCRIPT = r"""
(masks) => {
  const compiled = masks.map(([source, to]) => [new RegExp(source, "g"), to]);
  const mask = (text) => compiled.reduce((t, [re, to]) => t.replace(re, to), text);
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const masked = mask(node.nodeValue);
    if (masked !== node.nodeValue) node.nodeValue = masked;
  }
  for (const field of document.querySelectorAll("input, textarea")) {
    if (["date", "datetime-local", "time"].includes(field.type)) field.type = "text";
    const masked = mask(field.value || "");
    if (masked !== field.value) field.value = masked;
  }
}
"""


def browser_masks() -> list[tuple[str, str]]:
    """The masks MASK_SCRIPT applies in the page: what is visible, as JavaScript patterns."""
    return [(pattern.pattern, replacement) for pattern, replacement in VISIBLE]


def normalise_html(text: str) -> str:
    """The page with its tokens and clock masked and its whitespace collapsed, one tag a line."""
    # The session's form token also appears outside its field, e.g. in the scanner's script.
    for token in set(re.findall(r'name="csrf_token" value="([^"]+)"', text)):
        text = text.replace(token, "<csrf>")
    for pattern, replacement in TOKENS + VISIBLE:
        text = pattern.sub(replacement, text)
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r">\s+<", "><", text)
    return text.replace("><", ">\n<").strip()


def page_slug(path: str) -> str:
    """A file name for a URL path: /app/catalog/3/history?x=1 -> app~catalog~3~history@x=1."""
    slug = path.strip("/").replace("/", "~").replace("?", "@") or "index"
    return re.sub(r"[^\w~@=&.-]", "_", slug)


@dataclass(frozen=True)
class Difference:
    page: str  # the capture-relative file, e.g. owner/app~catalog.html
    kind: str  # missing, extra, html, size, pixels
    detail: str


def changed_pixels(before: Image.Image, after: Image.Image) -> tuple[int, tuple | None]:
    """How many pixels differ in any channel, and the box around them."""
    diff = ImageChops.difference(before.convert("RGB"), after.convert("RGB"))
    red, green, blue = diff.split()
    any_channel = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = any_channel.point(lambda value: 255 if value else 0)
    return mask.histogram()[255], mask.getbbox()


def captured(root: Path) -> set[str]:
    """The pages and screenshots in a capture, relative to it."""
    return {
        p.relative_to(root).as_posix() for p in root.rglob("*") if p.suffix in {".html", ".png"}
    }


def compare(base: Path, head: Path, out: Path) -> list[Difference]:
    """Every difference between two captures; diff images for changed screenshots go to `out`."""
    found: list[Difference] = []
    before, after = captured(base), captured(head)
    found += [
        Difference(name, "missing", "in the base, not in the head")
        for name in sorted(before - after)
    ]
    found += [
        Difference(name, "extra", "in the head, not in the base") for name in sorted(after - before)
    ]
    for name in sorted(before & after):
        if name.endswith(".html"):
            old = normalise_html((base / name).read_text(encoding="utf-8")).splitlines()
            new = normalise_html((head / name).read_text(encoding="utf-8")).splitlines()
            if old != new:
                lines = list(difflib.unified_diff(old, new, "base", "head", n=1, lineterm=""))
                found.append(Difference(name, "html", "\n".join(lines[:40])))
            continue
        with Image.open(base / name) as old_image, Image.open(head / name) as new_image:
            if old_image.size != new_image.size:
                found.append(Difference(name, "size", f"{old_image.size} -> {new_image.size}"))
                continue
            count, box = changed_pixels(old_image, new_image)
            if count:
                target = out / name
                target.parent.mkdir(parents=True, exist_ok=True)
                ImageChops.difference(old_image.convert("RGB"), new_image.convert("RGB")).save(
                    target
                )
                found.append(Difference(name, "pixels", f"{count} pixels changed in {box}"))
    return found


def report(base_label: str, head_label: str, found: list[Difference], pages: int) -> str:
    """The comparison as Markdown, for a pull request."""
    lines = [
        f"# UI parity: {base_label} vs {head_label}",
        "",
        f"{pages} files compared; {len(found)} difference(s).",
        "",
    ]
    for difference in found:
        lines += [
            f"## {difference.page} ({difference.kind})",
            "",
            "```",
            difference.detail,
            "```",
            "",
        ]
    return "\n".join(lines)
