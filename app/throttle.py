"""Throttling (SAAS-A-03, SEC-12): fewer guesses at passwords and links, fewer emails on demand.

Each rule counts attempts by one subject (an account's email or a client's IP address) in a
window. Past the rule's limit the subject is locked out, first for `first_lock`, then twice as
long with every further attempt, up to `max_lock`. Counters are database rows, so every server
counts the same attempts, and their keys are hashes, so no email or address is stored.

A form that checks a secret calls `attempt()` first: the try is counted before the secret is
looked at, so guesses sent together get no more tries than guesses sent one by one. A right one
is then taken back (`forgive`) or the count dropped (`clear`).
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from fastapi import Request
from sqlalchemy import delete, select
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.orm import Session

from app.models import Throttle

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Rule:
    name: str
    limit: int
    window: timedelta
    first_lock: timedelta
    max_lock: timedelta


MINUTE, HOUR = timedelta(minutes=1), timedelta(hours=1)

# Security configuration: the owner approves every number here. Wrong tries at one account's secret
# count for a day (C-106): over 15 minutes the count began again before a lock passed 8 minutes.
# An address's count stays short, or the people who share one would add up over the day.
LOGIN_ACCOUNT = Rule("login-account", 5, 24 * HOUR, MINUTE, HOUR)
LOGIN_IP = Rule("login-ip", 20, 15 * MINUTE, MINUTE, HOUR)
# Emails sent on request: a few an hour per account and per address, so nobody's inbox floods.
RESET_ACCOUNT = Rule("reset-account", 3, HOUR, HOUR, HOUR)
RESET_IP = Rule("reset-ip", 10, HOUR, HOUR, HOUR)
RESEND_ACCOUNT = Rule("resend-account", 3, HOUR, HOUR, HOUR)
# Links that did not work: tokens are unguessable, but nobody gets to keep trying.
LINK_IP = Rule("link-ip", 10, 15 * MINUTE, MINUTE, HOUR)
# Invitations a person sends (T1.10): each one emails someone outside the business.
INVITE_ACCOUNT = Rule("invite-account", 20, HOUR, HOUR, HOUR)
# Two-step sign-in codes (T1.11): a million codes, so a handful of guesses, as with passwords.
MFA_ACCOUNT = Rule("mfa-account", 5, 24 * HOUR, MINUTE, HOUR)
# Re-entering a password to delete the business (T4.06): a guess at a secret.
DELETE_ACCOUNT = Rule("delete-account", 5, 24 * HOUR, MINUTE, HOUR)
# Uploads (C-76): each costs storage, and a photo an AI reading. Generous for a busy kitchen: an
# eight-page invoice is one upload, a count with date photos one a product.
UPLOAD_BUSINESS = Rule("upload-business", 400, HOUR, 15 * MINUTE, HOUR)
UPLOAD_IP = Rule("upload-ip", 200, HOUR, 15 * MINUTE, HOUR)

# A row nobody has touched for this long is history; the nightly job removes it. Never shorter than
# the longest window, or a count would be lost while it still counts.
KEEP_FOR = timedelta(days=1)


def client_ip(request: Request) -> str:
    """The caller's address; behind the platform's proxy uvicorn takes it from X-Forwarded-For."""
    return request.client.host if request.client else "unknown"


def _key(rule: Rule, subject: str) -> str:
    return f"{rule.name}:{hashlib.sha256(subject.strip().lower().encode()).hexdigest()}"


def _row(db: Session, rule: Rule, subject: str) -> Throttle | None:
    return db.scalars(select(Throttle).where(Throttle.key == _key(rule, subject))).first()


def locked_for(db: Session, rule: Rule, subject: str) -> timedelta | None:
    """How much longer the subject is locked out, or None when it may try."""
    row = _row(db, rule, subject)
    now = datetime.now(UTC)
    if row is None or row.locked_until is None or row.locked_until <= now:
        return None
    return row.locked_until - now


def _held_row(db: Session, rule: Rule, subject: str) -> Throttle:
    """The subject's counter, made if it is new and held until the commit, so two requests never
    count from the same number."""
    key, now = _key(rule, subject), datetime.now(UTC)
    fresh = {"key": key, "attempts": 0, "window_started_at": now, "updated_at": now}
    # Writing the key over itself changes nothing but takes the lock: the row's on Postgres, the
    # file's on SQLite, which has no SELECT FOR UPDATE.
    if db.get_bind().dialect.name == "postgresql":
        pg = postgresql.insert(Throttle).values(fresh)
        db.execute(pg.on_conflict_do_update(index_elements=["key"], set_={"key": pg.excluded.key}))
    else:
        lite = sqlite.insert(Throttle).values(fresh)
        db.execute(
            lite.on_conflict_do_update(index_elements=["key"], set_={"key": lite.excluded.key})
        )
    # A row this session read earlier keeps its old count unless this read replaces it.
    query = select(Throttle).where(Throttle.key == key).execution_options(populate_existing=True)
    return db.scalars(query).one()


def hit(db: Session, rule: Rule, subject: str) -> None:
    """Count one attempt; past the limit, lock the subject out for longer each time."""
    _count(_held_row(db, rule, subject), rule)
    db.flush()


def _count(row: Throttle, rule: Rule) -> None:
    now = datetime.now(UTC)
    if now - row.window_started_at > rule.window and (
        row.locked_until is None or row.locked_until <= now
    ):
        row.attempts, row.window_started_at, row.locked_until = 0, now, None
    row.attempts += 1
    row.updated_at = now
    over = row.attempts - rule.limit
    if over >= 0:
        lock = min(rule.first_lock * (2**over), rule.max_lock)
        row.locked_until = now + lock
        log.warning("throttle %s locked a subject for %s", rule.name, lock)


def attempt(db: Session, *counts: tuple[Rule, str]) -> timedelta | None:
    """Count one try under every (rule, subject), or say how long to wait and count nothing.

    Called before the secret is checked, and it commits: the try stands whatever happens next, and
    no row stays locked while a password is hashed. Every request takes its subjects in the same
    order, here and when it clears or forgives them (the account, then the address): in different
    orders, two requests could each wait for the other.
    """
    waits = [wait for rule, subject in counts if (wait := locked_for(db, rule, subject))]
    if waits:
        return max(waits)
    rows = [(rule, _held_row(db, rule, subject)) for rule, subject in counts]
    now = datetime.now(UTC)
    # Asked again under the lock: an attempt made at the same moment may have just used the last.
    waits = [
        row.locked_until - now for _, row in rows if row.locked_until and row.locked_until > now
    ]
    if not waits:
        for rule, row in rows:
            _count(row, rule)
    db.commit()
    return max(waits, default=None)


def forgive(db: Session, rule: Rule, subject: str) -> None:
    """Take back one try that `attempt()` counted: it was right, but the rest of the count stays
    (an address's, so one good sign-in does not wipe the guesses made at everyone else's)."""
    row = _held_row(db, rule, subject)
    row.attempts = max(row.attempts - 1, 0)
    if row.attempts < rule.limit:
        row.locked_until = None
    db.flush()


def clear(db: Session, rule: Rule, subject: str) -> None:
    """Forget the subject's attempts: it got in."""
    db.execute(delete(Throttle).where(Throttle.key == _key(rule, subject)))


def prune(db: Session, now: datetime | None = None) -> int:
    """Remove counters nobody has touched for a day; their windows and locks are long over."""
    cutoff = (now or datetime.now(UTC)) - KEEP_FOR
    result = db.execute(delete(Throttle).where(Throttle.updated_at < cutoff))
    return int(getattr(result, "rowcount", 0) or 0)


def retry_after(wait: timedelta) -> dict[str, str]:
    """The Retry-After header for a refusal, in whole seconds."""
    return {"Retry-After": str(max(1, int(wait.total_seconds()) + 1))}


def upload_wait(db: Session, tenant_id: int, ip: str) -> timedelta | None:
    """How long this business or address must wait before uploading again, or None: then this
    upload is counted and committed at once, so a file refused later still counts (C-76)."""
    return attempt(db, (UPLOAD_BUSINESS, str(tenant_id)), (UPLOAD_IP, ip))


def wait_words(wait: timedelta) -> str:
    """The refusal in words a person can act on, to follow "Not uploaded: "."""
    minutes = max(1, -(-int(wait.total_seconds()) // 60))
    unit = "minute" if minutes == 1 else "minutes"
    return f"too many uploads in the last hour; try again in {minutes} {unit}"
