"""Email delivery over SMTP, logged per tenant. Falls back to logging in dev."""

from __future__ import annotations

import logging
import smtplib
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, pass_context, select_autoescape
from jinja2.runtime import Context
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import EmailLog, EmailSuppression, User
from app.transform.business_days import local_time

log = logging.getLogger(__name__)

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "web" / "templates"

_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


# Each category is a thing a person can turn off. Anything not listed here was asked for by the
# person receiving it - a sign-in link, an order receipt - and is always sent.
CATEGORIES = ("stock_alerts", "expiry_alerts", "weekly_report")


# Who each kind of email comes from, so a reader tells account mail, alerts and reports apart at
# a glance. A kind not listed here, or a sender left blank, comes from SMTP_FROM.
SENDERS = {
    "verify_email": "account",
    "reset_password": "account",
    "invitation": "account",
    "data_export": "account",
    "deletion_scheduled": "account",
    "deletion_done": "account",
    "founder_alert": "alerts",
    "alert_digest": "alerts",
    "connection_revoked": "alerts",
    "weekly_report": "reports",
}


def sender_for(kind: str) -> str:
    """The From address for an email of this kind."""
    settings = get_settings()
    own = {
        "account": settings.smtp_from_account,
        "alerts": settings.smtp_from_alerts,
        "reports": settings.smtp_from_reports,
    }.get(SENDERS.get(kind, ""), "")
    return own or settings.smtp_from


@pass_context
def _local(context: Context, value: datetime | None, fmt: str = "%d %b %Y %H:%M %Z") -> str:
    """An instant in the business's zone, passed as `tz` (C-57)."""
    return "" if value is None else local_time(value, context.get("tz") or "UTC", fmt)


_env.filters["local"] = _local


def render(template: str, **context: object) -> str:
    return _env.get_template(template).render(**context)


def render_pair(stem: str, **context: object) -> tuple[str, str]:
    """Render one email in both parts. Every template has a .txt beside its .html."""
    return render(f"{stem}.html", **context), render(f"{stem}.txt", **context)


def wants(user: User, category: str) -> bool:
    """Whether this person still wants this kind of email."""
    return {
        "stock_alerts": user.wants_stock_alerts,
        "expiry_alerts": user.wants_expiry_alerts,
        "weekly_report": user.wants_weekly_report,
    }.get(category, True)


def suppression(db: Session, email: str) -> EmailSuppression | None:
    """The reason we stopped sending to an address, if we did."""
    return db.scalars(
        select(EmailSuppression).where(EmailSuppression.email == email.strip().lower())
    ).first()


def suppress(db: Session, email: str, reason: str, source: str = "bounce") -> EmailSuppression:
    """Stop sending to an address. Sending to one that bounces costs everyone deliverability."""
    address = email.strip().lower()
    existing = suppression(db, address)
    if existing:
        existing.source, existing.reason = source, reason[:300]
        db.flush()
        return existing
    entry = EmailSuppression(email=address, source=source, reason=reason[:300])
    db.add(entry)
    db.flush()
    log.warning("suppressed an address (%s): %s", source, reason)
    return entry


def unsuppress(db: Session, email: str) -> bool:
    """Send to it again, once the address is fixed."""
    entry = suppression(db, email)
    if entry is None:
        return False
    db.delete(entry)
    db.flush()
    return True


def send_platform_email(to_email: str, subject: str, html: str, kind: str, text: str) -> bool:
    """An email from the platform to its founders (T4.10): no business, so no email log row;
    the attempt is logged by kind only."""
    settings = get_settings()
    if not settings.smtp_host:
        log.info("SMTP not configured; would send a %s email", kind)
        return False
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender_for(kind)
    message["To"] = to_email
    message.set_content(text)
    message.add_alternative(html, subtype="html")
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
            server.starttls()
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(message)
    except Exception:
        log.exception("could not send a %s email", kind)
        return False
    log.info("sent a %s email", kind)
    return True


def send_email(
    db: Session,
    tenant_id: int,
    to_email: str,
    subject: str,
    html: str,
    kind: str,
    text: str,
) -> bool:
    """Send one email and record the attempt. Returns True when it left the process.

    The plain-text part is not optional: a mail with a filler text part reads as spam to every
    filter that looks, and as nothing at all to whoever reads mail as text.
    """
    settings = get_settings()
    entry = EmailLog(tenant_id=tenant_id, to_email=to_email, subject=subject, kind=kind)

    blocked = suppression(db, to_email)
    if blocked is not None:
        entry.status = "suppressed"
        entry.error = f"{blocked.source}: {blocked.reason or 'address suppressed'}"[:300]
        db.add(entry)
        db.flush()
        log.info("not sending %r to a suppressed address", subject)
        return False

    if not settings.smtp_host:
        log.info("SMTP not configured; would send %r", subject)
        entry.status = "skipped"
        entry.error = "SMTP_HOST is not configured"
        db.add(entry)
        db.flush()
        return False

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender_for(kind)
    message["To"] = to_email
    message["Reply-To"] = settings.support_email
    message.set_content(text)
    message.add_alternative(html, subtype="html")

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
            server.starttls()
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(message)
    except Exception as exc:
        entry.status = "failed"
        entry.error = f"{type(exc).__name__}: {exc}"
        db.add(entry)
        db.flush()
        log.exception("failed to send %r", subject)
        raise

    db.add(entry)
    db.flush()
    return True
