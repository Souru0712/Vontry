"""Telling the founders when a business crosses a threshold (T4.10, ADR-0095; OBS-05, OBS-06).

Hourly, the scheduler gathers every live business's integrity figures and emails the founders
(`FOUNDER_EMAILS`) the ones crossing a threshold: no successful POS sync for two hours, a job dead
for good, a ledger drift. The same set of problems is sent once a day at most; a new problem goes
out at the next hour. A stopped scheduler cannot report itself: `/readyz` shows its heartbeat to
the uptime monitor instead.
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.access.system import integrity, last_founder_alert, record_founder_alert
from app.config import get_settings
from app.notify.email import render_pair, send_platform_email
from app.support import founder_emails
from app.transform.integrity import breaches, fingerprint

log = logging.getLogger(__name__)

REPEAT_AFTER = timedelta(hours=24)


def alert_founders(db: Session, now: datetime | None = None) -> int:
    """Email the founders what crosses a threshold now; the number of emails sent."""
    now = now or datetime.now(UTC)
    lines = [
        f"{health.name} (#{health.tenant_id}): {problem}"
        for health in integrity(db, now)
        for problem in breaches(health, now)
    ]
    if not lines:
        return 0
    seen = last_founder_alert(db)
    mark = fingerprint(lines)
    if seen is not None and seen.fingerprint == mark and now - seen.sent_at < REPEAT_AFTER:
        return 0
    html, text = render_pair(
        "email/founder_alert", lines=lines, link=f"{get_settings().app_base_url}/founder/health"
    )
    subject = f"Vontry: {len(lines)} thing{'s' if len(lines) != 1 else ''} need you"
    sent = sum(
        send_platform_email(email, subject, html, "founder_alert", text)
        for email in sorted(founder_emails())
    )
    record_founder_alert(db, mark, "\n".join(lines), now)
    log.info("founder alert: %d problems, %d emails", len(lines), sent)
    return sent
