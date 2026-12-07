"""Liveness and readiness: for the platform's health checks, not for people."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.access.system import last_beat
from app.config import get_settings
from app.db import ping, schema_revisions, session_scope
from app.storage import get_storage
from app.transform.integrity import SCHEDULER, heartbeat_breach

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/healthz")
def healthz():
    """The process is up. It checks nothing else, so a database blip never gets it restarted."""
    return {"status": "ok", "env": get_settings().app_env}


@router.get("/readyz")
def readyz():
    """The process can serve real traffic: database reachable, schema current, uploads storable.

    Failures are named but not described; the detail goes to the logs, not to whoever asked.
    """
    checks = {"database": _database(), "schema": _schema(), "storage": _storage()}
    ready = all(result in ("ok", "skipped") for result in checks.values())
    # The scheduler's heartbeat is shown, not required: a stopped scheduler must not take the
    # web down, but the uptime monitor should alert on it (OBS-03, OBS-04).
    return JSONResponse(
        {"status": "ready" if ready else "not ready", "checks": checks, "scheduler": _scheduler()},
        status_code=200 if ready else 503,
    )


def _scheduler() -> str:
    try:
        with session_scope() as db:
            problem = heartbeat_breach(last_beat(db, SCHEDULER), datetime.now(UTC))
    except Exception:
        log.exception("readiness: could not read the scheduler heartbeat")
        return "unknown"
    if problem is None:
        return "ok"
    return "never" if "never" in problem else "stale"


def _database() -> str:
    try:
        ping()
        return "ok"
    except Exception:
        log.exception("readiness: database unreachable")
        return "failed"


def _schema() -> str:
    if get_settings().app_env == "test":
        return "skipped"
    try:
        current, head = schema_revisions()
    except Exception:
        log.exception("readiness: could not read the schema revision")
        return "failed"
    if current != head:
        log.error("readiness: database is at revision %s, code expects %s", current, head)
        return "behind"
    return "ok"


def _storage() -> str:
    try:
        get_storage().check()
        return "ok"
    except Exception:
        log.exception("readiness: upload storage unusable")
        return "failed"
