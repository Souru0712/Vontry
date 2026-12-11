"""FE-1: the parity harness's pure half (tests/parity.py), checked in the default suite so the
masks and the comparison stay trustworthy between the on-demand captures."""

from __future__ import annotations

import re

from PIL import Image

from tests.parity import MASK_SCRIPT, browser_masks, compare, normalise_html, page_slug, report

PAGE = """<html><body>
  <form method="post"><input type="hidden" name="csrf_token" value="TOKEN-ONE">
  <input type="hidden" name="token" value="1f50af7062f946c9"></form>
  <script nonce="n0nce">const CSRF = "TOKEN-ONE";</script>
  <p>Counted 09 Dec 2026 14:03 UTC, due Dec 9, 2026, on 2026-12-09T14:03:00+00:00; 3 minutes ago</p>
  <svg><path class="qrline" stroke="#000" d="M2 2.5h7m1"/></svg>
  <code>PG6K HYUX 5YKG E7FJ ZDSZ AXBO 23QN MQXD</code>
</body></html>"""


def test_tokens_clock_and_secrets_are_masked():
    text = normalise_html(PAGE)
    for value in ("TOKEN-ONE", "1f50af7062f946c9", "n0nce", "14:03", "2026", "M2 2.5h7m1", "PG6K"):
        assert value not in text, value
    assert text.count("<csrf>") == 2  # the field and the scanner's copy in its script
    assert "<form-token>" in text and "<qr>" in text and "<secret>" in text and "<ago>" in text


def test_two_renders_that_differ_only_in_masked_values_normalise_the_same():
    other = (
        PAGE.replace("TOKEN-ONE", "TOKEN-TWO")
        .replace("14:03", "09:58")
        .replace("09 Dec", "10 Dec")
        .replace("n0nce", "other")
        .replace("PG6K HYUX", "H5RQ UDNL")
    )
    assert normalise_html(other) == normalise_html(PAGE)


def test_whitespace_and_indentation_do_not_count_but_words_and_attributes_do():
    assert normalise_html("<p>\n   <b>Hi</b>\n</p>") == normalise_html("<p><b>Hi</b></p>")
    assert normalise_html('<a class="btn">Go</a>') != normalise_html('<a class="btn small">Go</a>')
    assert normalise_html("<p>Save</p>") != normalise_html("<p>Saved</p>")
    assert normalise_html("<p>12 kg</p>") != normalise_html("<p>13 kg</p>")


def test_the_page_receives_the_same_visible_masks_in_javascript_syntax():
    masks = browser_masks()
    assert masks and all(isinstance(source, str) for source, _ in masks)
    for source, _ in masks:
        re.compile(source)  # each is also a valid Python pattern, i.e. the same one
        assert "(?P" not in source and "(?<" not in source, "JavaScript would read it differently"
    assert "new RegExp(source" in MASK_SCRIPT


def test_page_slugs_are_file_names():
    assert page_slug("/") == "index"
    assert page_slug("/app/catalog/3/history") == "app~catalog~3~history"
    assert page_slug("/app/reports?location=2") == "app~reports@location=2"


def _capture(root, html="<p>Same</p>", colour=(255, 255, 255), size=(20, 10)):
    (root / "owner").mkdir(parents=True)
    (root / "owner" / "app.html").write_text(html, encoding="utf-8")
    Image.new("RGB", size, colour).save(root / "owner" / "app.desktop.png")


def test_identical_captures_have_no_difference(tmp_path):
    _capture(tmp_path / "a")
    _capture(tmp_path / "b")
    assert compare(tmp_path / "a", tmp_path / "b", tmp_path / "out") == []


def test_a_changed_word_a_changed_pixel_and_a_new_size_are_each_reported(tmp_path):
    _capture(tmp_path / "a")
    _capture(tmp_path / "b", html="<p>Other</p>", colour=(255, 255, 254))
    found = compare(tmp_path / "a", tmp_path / "b", tmp_path / "out")
    assert [(d.page, d.kind) for d in found] == [
        ("owner/app.desktop.png", "pixels"),
        ("owner/app.html", "html"),
    ]
    assert "200 pixels" in found[0].detail  # one level in one channel still counts
    assert (tmp_path / "out" / "owner" / "app.desktop.png").exists()
    _capture(tmp_path / "c", size=(20, 11))
    assert [d.kind for d in compare(tmp_path / "a", tmp_path / "c", tmp_path / "out")] == ["size"]


def test_a_page_missing_from_either_side_is_reported(tmp_path):
    _capture(tmp_path / "a")
    (tmp_path / "b").mkdir()
    found = compare(tmp_path / "a", tmp_path / "b", tmp_path / "out")
    assert {d.kind for d in found} == {"missing"}
    assert {d.kind for d in compare(tmp_path / "b", tmp_path / "a", tmp_path / "out")} == {"extra"}
    assert "2 difference(s)" in report("a", "b", found, 2)
