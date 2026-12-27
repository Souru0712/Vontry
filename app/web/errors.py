"""The page a person reads instead of a line of JSON when an address does not open (C-122).

Only a browser asking for a page gets one (`Accept` names text/html); a script keeps the JSON
answer, and the status is the same for both. The pages read nothing but `request.state`: the
database may be what failed.
"""

from __future__ import annotations

import logging

from fastapi import Request, Response
from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.observability import current_request_id
from app.security import NotInRole
from app.web.navigation import navigation
from app.web.templating import templates

log = logging.getLogger(__name__)


def wants_page(scope: Scope) -> bool:
    return "text/html" in Headers(scope=scope).get("accept", "")


def page_for(request: Request, exc: HTTPException) -> Response | None:
    """The page for this refusal, or None when it keeps its plain answer."""
    if not wants_page(request.scope):
        return None
    if isinstance(exc, NotInRole):
        name, title = "errors/403.html", "You can’t open this page"
    elif exc.status_code == 404:
        # Inside the application only for someone whose business the route had resolved.
        inside = hasattr(request.state, "permissions")
        name = "errors/404.html" if inside else "errors/404_alone.html"
        title = "Page not found"
    else:
        return None
    today = navigation(request, mark=False).groups
    context = {"title": title, "home": today[0].href if today else "/app"}
    return templates.TemplateResponse(request, name, context, status_code=exc.status_code)


def reference() -> str | None:
    """The start of the request's id, as a person can read it out: 7F3A-91C2."""
    start = (current_request_id() or "")[:8].upper()
    return f"{start[:4]}-{start[4:]}" if len(start) == 8 else None


class ServerErrorPage:
    """Answers an unhandled failure with a page, then lets it on: the access line, the log and
    Sentry see it as before, and the framework sends nothing more once a response has begun."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not wants_page(scope):
            await self.app(scope, receive, send)
            return
        begun = False

        async def watched(message: Message) -> None:
            nonlocal begun
            begun = begun or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, receive, watched)
        except Exception:
            if not begun:
                await self.answer(scope, receive, send)
            raise

    async def answer(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            page = templates.TemplateResponse(
                Request(scope),
                "errors/500.html",
                {"title": "Something went wrong", "reference": reference()},
                status_code=500,
            )
        except Exception:  # the framework's own plain answer follows
            log.exception("the error page itself could not be rendered")
            return
        await page(scope, receive, send)
