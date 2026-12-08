"""A request is let in only while its process has a database connection free for it (ADR-0105).

FastAPI runs each sync dependency and then the route as separate calls in its threadpool, and a
request holds its database connection from its first query to its last. With more requests in
flight than the pool has connections, the threads wait for a connection while the requests that
hold the connections wait for a thread: each wait ends in the pool's 30 s timeout and a 500, and
the backlog outlives the busy minute (the T4.14 run). Past the pool's size, requests wait here
instead, holding neither; one that cannot get in within `WAIT_SECONDS` is answered 503 with
`Retry-After`. Providers' webhooks have a lane of their own, so their acknowledgement (PERF-07)
never waits behind the pages. Inside the security headers and request context, so a refusal
carries both.
"""

from __future__ import annotations

import asyncio
import logging

from starlette.types import ASGIApp, Receive, Scope, Send

from app.db import CONNECTIONS

log = logging.getLogger(__name__)

# A person waiting longer than this has given up; the next try finds a quieter moment.
WAIT_SECONDS = 10.0
RETRY_AFTER = b"5"
BUSY = b"Vontry is busy. Please try again in a few seconds."
# Neither touches the database: files, and the liveness check that must answer when busy.
UNGATED = ("/static/", "/healthz")
# Signed events from Square, Resend and Stripe: each is stored in milliseconds, and a slow
# acknowledgement makes the provider send it again.
WEBHOOKS = frozenset({"/webhooks/square", "/webhooks/resend", "/billing/webhook"})
WEBHOOK_SLOTS = 3


class Admission:
    def __init__(
        self,
        app: ASGIApp,
        slots: int = CONNECTIONS,
        wait: float = WAIT_SECONDS,
        webhook_slots: int = WEBHOOK_SLOTS,
    ):
        if not 0 < webhook_slots < slots:
            raise ValueError("the webhooks' lane must leave the pages some of the connections")
        self.app = app
        self.webhooks = asyncio.Semaphore(webhook_slots)
        self.pages = asyncio.Semaphore(slots - webhook_slots)
        self.wait = wait

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"].startswith(UNGATED):
            await self.app(scope, receive, send)
            return
        lane = self.webhooks if scope["path"] in WEBHOOKS else self.pages
        try:
            await asyncio.wait_for(lane.acquire(), self.wait)
        except TimeoutError:
            log.warning("refused a request: no connection free within %s s", self.wait)
            await _busy(send)
            return
        try:
            await self.app(scope, receive, send)
        finally:
            lane.release()


async def _busy(send: Send) -> None:
    await send(
        {
            "type": "http.response.start",
            "status": 503,
            "headers": [
                (b"content-type", b"text/plain; charset=utf-8"),
                (b"content-length", str(len(BUSY)).encode()),
                (b"retry-after", RETRY_AFTER),
            ],
        }
    )
    await send({"type": "http.response.body", "body": BUSY})
