"""A request larger than any upload can be is refused before it is read (C-76, S-08, ADR-0103).

The largest request is an invoice of `MAX_PAGES` photos, each at most `MAX_UPLOAD_MB`, plus its
form fields. A declared length over that is refused at once; a body sent without a length stops
being read as soon as it passes it. Inside the security headers and request context, so a
refusal carries both; outside the session and CSRF middleware, which read form bodies.
"""

from __future__ import annotations

import logging

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.config import get_settings
from app.extract.invoice import MAX_PAGES

log = logging.getLogger(__name__)

MB = 1024 * 1024
TOO_LARGE = b"That upload is too large."


class BodyTooLarge(Exception):
    """The body passed the cap while it was being read."""


def body_cap() -> int:
    """The most a request may carry: a full invoice's photos, and a megabyte for its fields."""
    return MAX_PAGES * get_settings().max_upload_mb * MB + MB


class BodyLimit:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        cap = body_cap()
        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > cap:
            log.warning("refused a request of %s bytes, over the cap", int(declared))
            await _refuse(send)
            return

        received = 0
        started = False

        async def counted() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > cap:
                    raise BodyTooLarge
            return message

        async def tracked(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, counted, tracked)
        except BodyTooLarge:
            log.warning("stopped reading a request body past the cap")
            if not started:
                await _refuse(send)


async def _refuse(send: Send) -> None:
    await send(
        {
            "type": "http.response.start",
            "status": 413,
            "headers": [
                (b"content-type", b"text/plain; charset=utf-8"),
                (b"content-length", str(len(TOO_LARGE)).encode()),
                (b"connection", b"close"),
            ],
        }
    )
    await send({"type": "http.response.body", "body": TOO_LARGE})
