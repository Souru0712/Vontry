"""How long an invoice photo is kept (C-48, ADR-0024): pure rules, no I/O."""

from __future__ import annotations

from datetime import datetime, timedelta

# C-48: until the delivery is received plus 7 days; the lines read from it are the record.
KEEP_AFTER_RECEIVED = timedelta(days=7)
# PD-63 (open): a photo whose delivery is never received goes this long after its upload.
KEEP_UNRECEIVED = timedelta(days=30)


def photo_delete_at(uploaded_at: datetime, received_at: datetime | None) -> datetime:
    """When the photo goes: a week after its delivery was received, else 30 days after upload."""
    if received_at is not None:
        return received_at + KEEP_AFTER_RECEIVED
    return uploaded_at + KEEP_UNRECEIVED
