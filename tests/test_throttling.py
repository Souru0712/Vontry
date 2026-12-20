"""T1.09: sign-in and emailed-link forms are throttled by account and by address (SAAS-A-03)."""

import threading
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select

from app import throttle
from app.db import Base, SessionLocal, engine
from app.main import app
from app.models import Throttle
from app.throttle import (
    DELETE_ACCOUNT,
    KEEP_FOR,
    LOGIN_ACCOUNT,
    LOGIN_IP,
    MFA_ACCOUNT,
    Rule,
    attempt,
    forgive,
    hit,
    prune,
)
from app.web import accounts

OWNER = {"email": "owner@corner.test", "password": "a-good-password"}
WRONG = {"email": OWNER["email"], "password": "not-the-password"}


@pytest.fixture
def mailbox(monkeypatch):
    sent: list[dict] = []
    original = accounts.send_email

    def capture(db, tenant_id, to_email, subject, html, kind, text):
        sent.append({"to": to_email, "kind": kind, "text": text})
        return original(db, tenant_id, to_email, subject, html, kind, text)

    monkeypatch.setattr("app.web.accounts.send_email", capture)
    return sent


@pytest.fixture
def owner(mailbox):
    """An account exists; nobody is signed in."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as signup:
        signup.post("/signup", data={"accept_terms": "on", "business_name": "Corner", **OWNER})
    mailbox.clear()
    return OWNER


def visitor(ip: str = "198.51.100.7") -> TestClient:
    return TestClient(app, client=(ip, 50000))


def _rows() -> list[Throttle]:
    with SessionLocal() as db:
        return list(db.scalars(select(Throttle)))


def _age(rule_name: str, **changes) -> None:
    """Move a counter's clock, as if time had passed."""
    with SessionLocal() as db:
        for row in db.scalars(select(Throttle)):
            if row.key.startswith(rule_name + ":"):
                for column, value in changes.items():
                    setattr(row, column, value)
        db.commit()


# --- sign-in (AC-SAAS-03) -----------------------------------------------------------------------


def test_five_wrong_passwords_lock_the_account_even_against_the_right_one(owner):
    with visitor() as browser:
        codes = [browser.post("/login", data=WRONG).status_code for _ in range(5)]
        locked = browser.post("/login", data=owner, follow_redirects=False)
    assert codes == [401] * 5
    assert locked.status_code == 429
    assert int(locked.headers["retry-after"]) > 0
    assert "Too many attempts" in locked.text


def test_counters_hold_no_email_or_address(owner):
    with visitor("203.0.113.9") as browser:
        browser.post("/login", data=WRONG)
    keys = " ".join(row.key for row in _rows())
    assert keys and OWNER["email"] not in keys and "203.0.113.9" not in keys


def test_the_lock_ends_and_a_good_sign_in_starts_the_count_again(owner):
    with visitor() as browser:
        for _ in range(5):
            browser.post("/login", data=WRONG)
        past = datetime.now(UTC) - timedelta(seconds=1)
        _age(LOGIN_ACCOUNT.name, locked_until=past, window_started_at=past - timedelta(hours=1))
        _age(LOGIN_IP.name, locked_until=past)
        assert browser.post("/login", data=owner, follow_redirects=False).status_code == 303
    assert not [row for row in _rows() if row.key.startswith(LOGIN_ACCOUNT.name)]


def test_each_guess_past_the_limit_locks_for_twice_as_long(owner):
    with SessionLocal() as db:
        for _ in range(5):
            hit(db, LOGIN_ACCOUNT, OWNER["email"])
        first = db.scalars(select(Throttle)).one()
        first_lock = first.locked_until - datetime.now(UTC)
        hit(db, LOGIN_ACCOUNT, OWNER["email"])
        second_lock = first.locked_until - datetime.now(UTC)
        db.commit()
    assert timedelta(seconds=50) < first_lock <= timedelta(minutes=1)
    assert timedelta(seconds=110) < second_lock <= timedelta(minutes=2)


def test_one_address_guessing_at_many_accounts_is_stopped(owner):
    with visitor("192.0.2.44") as guesser:
        for n in range(20):
            guesser.post("/login", data={"email": f"user{n}@corner.test", "password": "x" * 12})
        assert guesser.post("/login", data=owner, follow_redirects=False).status_code == 429
    with visitor("192.0.2.45") as someone_else:
        assert someone_else.post("/login", data=owner, follow_redirects=False).status_code == 303


def test_guesses_from_many_addresses_add_up_for_one_account(owner):
    """The counters are rows in the database, so every server and address counts together."""
    for n in range(5):
        with visitor(f"192.0.2.{n + 1}") as browser:
            browser.post("/login", data=WRONG)
    with visitor("192.0.2.99") as browser:
        assert browser.post("/login", data=owner, follow_redirects=False).status_code == 429


def test_a_locked_unknown_account_reads_the_same_as_a_locked_real_one(owner):
    unknown = {"email": "nobody@corner.test", "password": "not-the-password"}
    replies = []
    for credentials, ip in ((WRONG, "203.0.113.1"), (unknown, "203.0.113.2")):
        with visitor(ip) as browser:
            for _ in range(5):
                browser.post("/login", data=credentials)
            reply = browser.post("/login", data=credentials)
            replies.append((reply.status_code, "Too many attempts" in reply.text))
    assert replies[0] == replies[1] == (429, True)


def test_a_good_sign_in_does_not_wipe_the_addresss_count(owner):
    with visitor("198.51.100.20") as browser:
        for n in range(19):
            browser.post("/login", data={"email": f"x{n}@corner.test", "password": "x" * 12})
        assert browser.post("/login", data=owner, follow_redirects=False).status_code == 303
        browser.post("/logout")
        browser.post("/login", data={"email": "x99@corner.test", "password": "x" * 12})
        assert browser.post("/login", data=owner, follow_redirects=False).status_code == 429


# --- emailed links ------------------------------------------------------------------------------


def test_reset_emails_stop_after_three_an_hour_and_the_page_never_says(owner, mailbox):
    with visitor() as stranger:
        pages = [
            stranger.post("/password/forgot", data={"email": OWNER["email"]}) for _ in range(5)
        ]
    assert [page.status_code for page in pages] == [200] * 5
    assert all("Check your email" in page.text for page in pages)
    assert len([mail for mail in mailbox if mail["kind"] == "reset_password"]) == 3


def test_one_address_cannot_send_reset_emails_to_everyone(owner, mailbox):
    with visitor("198.51.100.30") as flooder:
        for n in range(10):
            flooder.post("/password/forgot", data={"email": f"x{n}@corner.test"})
        flooder.post("/password/forgot", data={"email": OWNER["email"]})
    assert mailbox == []  # the eleventh request from that address sent nothing


def test_confirmation_links_cannot_be_resent_endlessly(owner, mailbox):
    with visitor() as browser:
        browser.post("/login", data=owner)
        answers = [
            browser.post("/app/verify-email/resend", follow_redirects=False).headers["location"]
            for _ in range(4)
        ]
    assert answers[:3] == ["/app/settings?verification=sent"] * 3
    assert answers[3] == "/app/settings?verification=wait"
    assert len(mailbox) == 3


def test_guessing_at_links_is_stopped(owner, mailbox):
    with visitor("198.51.100.40") as browser:
        tries = [
            browser.post("/verify-email", data={"token": f"guess-{n}"}).status_code
            for n in range(10)
        ]
        stopped = browser.post("/password/reset", data={"token": "guess", "password": "x" * 12})
    assert tries == [400] * 10
    assert stopped.status_code == 429


def test_a_real_link_still_works_from_another_address(owner, mailbox):
    with visitor("198.51.100.50") as browser:
        for n in range(10):
            browser.post("/verify-email", data={"token": f"guess-{n}"})
    with visitor() as signed_in:
        signed_in.post("/login", data=owner)
        signed_in.post("/app/verify-email/resend")
    token = mailbox[-1]["text"].split("token=", 1)[1].split()[0]
    with visitor("198.51.100.51") as owner_phone:
        done = owner_phone.post("/verify-email", data={"token": token}, follow_redirects=False)
    assert done.status_code == 303


# --- how long wrong tries are remembered (C-106) ------------------------------------------------


@pytest.mark.parametrize("rule", [LOGIN_ACCOUNT, MFA_ACCOUNT, DELETE_ACCOUNT], ids=lambda r: r.name)
def test_a_patient_guesser_gets_33_tries_a_day_and_the_lock_reaches_an_hour(
    owner, monkeypatch, rule
):
    """Trying again the moment each lock ends. Over 15 minutes the count started afresh before a
    lock passed 8 minutes, which left 760 tries a day."""
    start = datetime(2027, 1, 4, 9, tzinfo=UTC)
    clock = [start]

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0]

    monkeypatch.setattr("app.throttle.datetime", Clock)
    tries, longest = 0, timedelta(0)
    with SessionLocal() as db:
        while clock[0] - start < timedelta(hours=24):
            wait = attempt(db, (rule, "someone"))
            if wait is None:
                tries += 1
            else:
                longest = max(longest, wait)
            clock[0] += wait or timedelta(seconds=3)
    assert tries == 33
    assert timedelta(minutes=59) < longest <= timedelta(hours=1)


def test_a_finished_reset_ends_the_sign_in_lock(owner, mailbox):
    with visitor() as browser:
        for _ in range(5):
            browser.post("/login", data=WRONG)
        browser.post("/password/forgot", data={"email": owner["email"]})
        link = next(mail["text"] for mail in mailbox if mail["kind"] == "reset_password")
        token = link.split("token=")[1].split()[0]
        # A password that is refused changes nothing, the lock included.
        browser.post("/password/reset", data={"token": token, "password": "short"})
        assert browser.post("/login", data=owner, follow_redirects=False).status_code == 429
        new = {"email": owner["email"], "password": "a-new-password-2"}
        browser.post("/password/reset", data={"token": token, "password": new["password"]})
        assert browser.post("/login", data=new, follow_redirects=False).status_code == 303


# --- housekeeping -------------------------------------------------------------------------------


def test_old_counters_are_pruned_and_live_ones_kept(owner):
    with visitor() as browser:
        browser.post("/login", data=WRONG)
    with SessionLocal() as db:
        hit(db, LOGIN_ACCOUNT, "stale@corner.test")
        stale = db.scalars(select(Throttle)).all()[-1]
        stale.updated_at = datetime.now(UTC) - timedelta(days=2)
        db.commit()
        assert prune(db) == 1
        db.commit()
    assert len(_rows()) == 2  # the account and address counters from the live attempt


def test_no_counter_is_pruned_while_it_still_counts():
    """A count kept for a day would be lost early if the nightly job kept rows for less."""
    rules = [value for value in vars(throttle).values() if isinstance(value, Rule)]
    assert rules and all(rule.window <= KEEP_FOR and rule.max_lock <= KEEP_FOR for rule in rules)


# --- attempts sent at once (ADR-0032's addendum) --------------------------------------------------


def _at_once(count: int, post) -> list[int]:
    """The status of each of count requests sent together, one browser and thread each."""
    gate, statuses = threading.Barrier(count), []

    def send(n: int) -> None:
        # A crash answers 500, as it would a real browser, rather than ending this thread.
        browser = TestClient(app, client=("198.51.100.7", 50000), raise_server_exceptions=False)
        gate.wait()
        statuses.append(post(browser, n).status_code)

    threads = [threading.Thread(target=send, args=(n,)) for n in range(count)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return sorted(statuses)


@pytest.mark.parametrize("before", [0, 1], ids=["first ever", "already counting"])
def test_wrong_passwords_sent_at_once_get_no_more_tries_than_one_by_one(owner, before):
    for _ in range(before):
        visitor().post("/login", data=WRONG)
    statuses = _at_once(10, lambda browser, _n: browser.post("/login", data=WRONG))
    tried = 5 - before
    assert statuses == [401] * tried + [429] * (10 - tried)


def test_many_accounts_tried_at_once_from_one_address_count_together(owner):
    with SessionLocal() as db:
        for _ in range(15):
            hit(db, LOGIN_IP, "198.51.100.7")
        db.commit()
    statuses = _at_once(
        10,
        lambda browser, n: browser.post(
            "/login", data={"email": f"user{n}@corner.test", "password": "x" * 12}
        ),
    )
    assert statuses == [401] * 5 + [429] * 5


def test_reset_emails_asked_for_at_once_stop_after_three(owner, mailbox):
    statuses = _at_once(
        8, lambda browser, _n: browser.post("/password/forgot", data={"email": OWNER["email"]})
    )
    assert statuses == [200] * 8
    assert len([mail for mail in mailbox if mail["kind"] == "reset_password"]) == 3


def test_the_right_password_on_the_last_try_signs_in_and_leaves_no_lock(owner):
    with visitor() as browser:
        for _ in range(4):
            browser.post("/login", data=WRONG)
        signed_in = browser.post("/login", data=owner, follow_redirects=False)
    assert signed_in.status_code == 303
    (address,) = _rows()  # the account's count is gone; the address keeps its wrong ones only
    assert address.key.startswith(LOGIN_IP.name + ":")
    assert (address.attempts, address.locked_until) == (4, None)


def test_a_right_sign_in_takes_its_counters_in_the_order_it_counted_them(owner):
    """The account, then the address, both times. In another order, two sign-ins at once hold one
    counter each and wait for the other's: Postgres ends one of them with an error."""
    taken: list[str] = []

    def note(_conn, _cursor, statement, parameters, _context, _many) -> None:
        if statement.startswith(("INSERT INTO throttles", "DELETE FROM throttles")):
            values = parameters.values() if isinstance(parameters, dict) else parameters
            taken.extend(str(v).split(":")[0] for v in values if str(v).startswith("login-"))

    event.listen(engine, "before_cursor_execute", note)
    try:
        with visitor() as browser:
            assert browser.post("/login", data=owner, follow_redirects=False).status_code == 303
    finally:
        event.remove(engine, "before_cursor_execute", note)
    assert taken == [LOGIN_ACCOUNT.name, LOGIN_IP.name] * 2


def test_a_forgiven_try_is_taken_back_and_the_others_stay(owner):
    with SessionLocal() as db:
        for _ in range(4):
            assert attempt(db, (MFA_ACCOUNT, "1")) is None
        assert attempt(db, (MFA_ACCOUNT, "1")) is None  # the last try, and a right one
        assert attempt(db, (MFA_ACCOUNT, "1")) is not None  # meanwhile nobody else may try
        forgive(db, MFA_ACCOUNT, "1")
        db.commit()
        row = db.scalars(select(Throttle)).one()
        assert (row.attempts, row.locked_until) == (4, None)


# --- changing a password in Settings --------------------------------------------------------------


def _change(browser, current: str, new: str = "another-good-password") -> str:
    reply = browser.post(
        "/app/settings/password",
        data={"current_password": current, "new_password": new},
        follow_redirects=False,
    )
    return reply.headers["location"].split("password=")[1]


def test_guessing_the_current_password_in_settings_is_stopped(owner):
    with visitor() as browser:
        browser.post("/login", data=owner)
        guesses = [_change(browser, "not-the-password") for _ in range(5)]
        locked = _change(browser, owner["password"])
        page = browser.get("/app/settings?password=wait").text
    assert guesses == ["wrong"] * 5
    assert locked == "wait"
    assert "Too many attempts" in page
    # The same account's count as the sign-in form's: neither is a way round the other.
    with visitor("198.51.100.8") as elsewhere:
        assert elsewhere.post("/login", data=owner, follow_redirects=False).status_code == 429


def test_the_right_current_password_starts_the_count_again(owner):
    with visitor() as browser:
        browser.post("/login", data=owner)
        for _ in range(4):
            _change(browser, "not-the-password")
        assert _change(browser, owner["password"], new="short") == "short"
        assert not [row for row in _rows() if row.key.startswith(LOGIN_ACCOUNT.name)]
        assert _change(browser, owner["password"]) == "changed"
