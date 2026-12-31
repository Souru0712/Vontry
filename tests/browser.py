"""Tests post the way a browser does after loading a page: with the session's form token.

Every state-changing request needs it (T1.07). A test that sends its own X-CSRF-Token header or
csrf_token field, even an empty one, is left exactly as it wrote it, which is how the CSRF tests
send none. Imported once by conftest; the guard keeps a second import from wrapping twice.

Sign-up opens only from a link the founder sent (C-127), so a test that posts /signup without a
`token` gets a link made for its `email` and `plan` first; one that sends a token, even an empty
one, is left as it wrote it (tests/test_signup_links.py).
"""

import base64
import json

from itsdangerous import TimestampSigner
from starlette.testclient import TestClient

SAFE = {"GET", "HEAD", "OPTIONS"}


def session_of(client: TestClient) -> dict:
    """The signed session cookie's contents, as the app sees them."""
    cookie = client.cookies.get("session")
    if not cookie:
        return {}
    return json.loads(base64.b64decode(TimestampSigner("test-secret-key").unsign(cookie)))


def _carries_token(kwargs: dict) -> bool:
    headers = {key.lower() for key in (kwargs.get("headers") or {})}
    data = kwargs.get("data")
    return "x-csrf-token" in headers or (isinstance(data, dict) and "csrf_token" in data)


def signup_token(email: str, plan: str = "complete") -> str:
    """A fresh sign-up link's token, or "" when none can be made (the address has an account)."""
    from app.db import SessionLocal
    from app.signup_links import LinkRefused, make_link

    with SessionLocal() as db:
        try:
            _, address = make_link(db, email, plan)
        except LinkRefused:
            return ""
        db.commit()
    return address.split("token=")[1]


if not getattr(TestClient.request, "as_a_browser", False):
    send = TestClient.request

    def request_as_a_browser(self, method, url, *args, **kwargs):
        form = kwargs.get("data")
        if (method.upper(), url) == ("POST", "/signup") and form and "token" not in form:
            token = signup_token(form["email"], form.get("plan") or "complete")
            kwargs["data"] = {**form, "token": token}
        if method.upper() not in SAFE and not _carries_token(kwargs):
            token = session_of(self).get("csrf")
            if token is None:
                send(self, "GET", "/login")  # any page with a form issues one
                token = session_of(self).get("csrf")
            kwargs["headers"] = {**(kwargs.get("headers") or {}), "X-CSRF-Token": token}
        return send(self, method, url, *args, **kwargs)

    request_as_a_browser.as_a_browser = True  # type: ignore[attr-defined]
    TestClient.request = request_as_a_browser
