"""BE-1 (ADR-0106, C-81 D-1): stylesheets are linked by a URL that changes with their content, so a
deploy never pairs new pages with a browser's cached old CSS (N-6)."""

from __future__ import annotations

import hashlib
import re

import pytest

from app.web.templating import STATIC_DIR, asset_url, versioned
from tests.test_security_headers import client, signed_in  # noqa: F401  (the fixture)


def test_a_changed_file_changes_its_url(tmp_path):
    sheet = tmp_path / "css" / "a.css"
    sheet.parent.mkdir()
    sheet.write_text("body { color: red; }", encoding="utf-8")
    first = versioned(tmp_path, "css/a.css")
    assert re.fullmatch(r"/static/css/a\.css\?v=[0-9a-f]{12}", first)
    assert versioned(tmp_path, "css/a.css") == first
    sheet.write_text("body { color: blue; }", encoding="utf-8")
    assert versioned(tmp_path, "css/a.css") != first


def test_the_version_is_the_files_own_hash():
    digest = hashlib.sha256((STATIC_DIR / "css" / "base.css").read_bytes()).hexdigest()[:12]
    assert asset_url("css/base.css") == f"/static/css/base.css?v={digest}"


@pytest.mark.parametrize("path", ["css/no-such.css", "css", "../templating.py", "../../main.py"])
def test_a_missing_or_outside_file_fails_loudly(path):
    with pytest.raises(FileNotFoundError):
        asset_url(path)


def test_every_linked_stylesheet_is_served(client):  # noqa: F811
    """The pages link their stylesheets through asset_url, and each link answers 200 as CSS."""
    pages = [client.get("/").text, client.get("/login").text]
    pages.append(signed_in(client).get("/app/scan").text)
    links = {link for page in pages for link in re.findall(r'href="(/static/css/[^"]+)"', page)}
    for sheet in ("tokens/brand.css", "surfaces/marketing.css", "pages/scan.css"):
        assert any(f"/{sheet}?" in link for link in links), (sheet, links)
    assert len(links) >= 9, links
    for link in links:
        assert "?v=" in link, link
        response = client.get(link)
        assert response.status_code == 200, link
        assert response.headers["content-type"].startswith("text/css"), link
