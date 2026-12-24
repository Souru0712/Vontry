"""Error reporting. Off unless SENTRY_DSN is set, and never sends sessions, tokens or form bodies.

Nor the values a function was working on: local variables hold whole orders, addresses and names,
which no filter can recognise (ADR-0111). What an error says in words goes through `redact()`.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, cast

from app.config import get_settings
from app.observability import redact

if TYPE_CHECKING:
    from sentry_sdk.types import Event, Hint

log = logging.getLogger(__name__)

FILTERED = "[filtered]"
SENSITIVE_HEADERS = {
    "authorization",
    "cookie",
    "set-cookie",
    "stripe-signature",
    "x-square-hmacsha256-signature",
    # The page a form was sent from: an emailed link's page has its token in the address.
    "referer",
    # Where the person is, as each proxy in front of the app names it.
    "x-forwarded-for",
    "x-real-ip",
    "forwarded",
    "cf-connecting-ip",
    "true-client-ip",
}
_initialised = False


def scrub(event: Event, _hint: Hint | None = None) -> Event:
    """Strip anything that could carry a session, a token or a customer's data from an event."""
    request = event.get("request")
    if isinstance(request, dict):
        _scrub_request(request)
    return cast("Event", _redacted(event))


def _redacted(value: Any) -> Any:
    """The same value with every string in it redacted: messages, log lines, breadcrumbs, tags."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {key: _redacted(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_redacted(item) for item in value]
    return value


def _scrub_request(request: dict[str, Any]) -> None:
    request.pop("cookies", None)
    # Form posts carry passwords and invoice contents.
    request.pop("data", None)
    # Customer login links put their token in the query string.
    if request.get("query_string"):
        request["query_string"] = FILTERED
    headers = request.get("headers")
    if isinstance(headers, dict):
        request["headers"] = {
            name: FILTERED if name.lower() in SENSITIVE_HEADERS else value
            for name, value in headers.items()
        }
    elif isinstance(headers, list):
        request["headers"] = [
            [name, FILTERED if str(name).lower() in SENSITIVE_HEADERS else value]
            for name, value in headers
        ]


def init_monitoring(component: str) -> bool:
    """Start reporting unhandled errors and ERROR log lines for this process, once."""
    global _initialised
    settings = get_settings()
    if _initialised or not settings.sentry_dsn:
        return False

    import sentry_sdk

    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        environment=settings.app_env,
        release=settings.release or None,
        send_default_pii=False,
        max_request_body_size="never",
        include_local_variables=False,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        before_send=scrub,
        before_send_transaction=scrub,
    )
    sentry_sdk.set_tag("component", component)
    _initialised = True
    log.info("error reporting enabled for %s", component)
    return True
