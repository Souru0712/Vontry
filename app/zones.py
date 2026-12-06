"""The time zone a business's instants are read in (C-57)."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.access import OrgContext, select_scoped
from app.models import Location


def business_zone(db: Session, org: OrgContext) -> str:
    """Its first location's zone (active ones first); UTC before it has one."""
    place = db.scalars(
        select_scoped(org, Location)
        .where(Location.archived_at.is_(None))
        .order_by(Location.is_active.desc(), Location.id)
    ).first()
    return place.timezone if place is not None else "UTC"
