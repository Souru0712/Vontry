"""Requests past the database pool's size wait outside the app, holding nothing (ADR-0105)."""

import asyncio

import pytest

from app.db import CONNECTIONS
from app.main import app
from app.web import admission
from app.web.admission import WEBHOOKS, Admission
from app.web.csrf import EXEMPT_PATHS


class Held:
    """An app whose requests stay in until released."""

    def __init__(self) -> None:
        self.release = asyncio.Event()
        self.inside = 0

    async def __call__(self, scope, receive, send) -> None:
        self.inside += 1
        try:
            await self.release.wait()
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})
        finally:
            self.inside -= 1


async def call(gate: Admission, path: str = "/app") -> tuple[int, dict[bytes, bytes], bytes]:
    sent: list[dict] = []

    async def receive() -> dict:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict) -> None:
        sent.append(message)

    await gate({"type": "http", "path": path, "headers": []}, receive, send)
    start, body = sent
    return start["status"], dict(start["headers"]), body["body"]


def test_the_gate_is_as_wide_as_the_pool_and_wraps_the_app():
    assert CONNECTIONS == 15
    assert WEBHOOKS == EXEMPT_PATHS, "the providers' signed posts, as the CSRF check knows them"
    gates = [m for m in app.user_middleware if m.cls is Admission]
    assert len(gates) == 1


@pytest.mark.asyncio
async def test_a_request_past_the_pool_waits_then_is_told_to_retry():
    held = Held()
    gate = Admission(held, slots=3, wait=0.05, webhook_slots=1)
    first = asyncio.create_task(call(gate))
    second = asyncio.create_task(call(gate))
    await asyncio.sleep(0.01)
    assert held.inside == 2

    status, headers, body = await call(gate)

    assert status == 503
    assert headers[b"retry-after"] == admission.RETRY_AFTER
    assert body == admission.BUSY
    assert held.inside == 2, "the refused request never reached the app"
    held.release.set()
    assert [(await first)[0], (await second)[0]] == [200, 200]


@pytest.mark.asyncio
async def test_a_waiting_request_goes_in_when_a_slot_frees():
    held = Held()
    gate = Admission(held, slots=2, wait=5, webhook_slots=1)
    first = asyncio.create_task(call(gate))
    await asyncio.sleep(0.01)
    waiting = asyncio.create_task(call(gate))
    await asyncio.sleep(0.01)
    assert held.inside == 1

    held.release.set()

    assert (await first)[0] == 200
    assert (await waiting)[0] == 200


@pytest.mark.asyncio
async def test_files_and_liveness_pass_a_full_gate():
    held = Held()
    gate = Admission(held, slots=2, wait=0.05, webhook_slots=1)
    busy = asyncio.create_task(call(gate))
    await asyncio.sleep(0.01)
    held.release.set()

    for path in ("/healthz", "/static/app.css"):
        assert (await call(gate, path))[0] == 200
    await busy


@pytest.mark.asyncio
async def test_a_request_that_fails_gives_its_slot_back():
    async def broken(scope, receive, send) -> None:
        raise RuntimeError("route failed")

    gate = Admission(broken, slots=2, wait=0.05, webhook_slots=1)
    with pytest.raises(RuntimeError):
        await call(gate)
    with pytest.raises(RuntimeError, match="route failed"):
        await call(gate)


@pytest.mark.asyncio
async def test_a_webhook_is_acknowledged_while_the_pages_queue():
    held = Held()
    gate = Admission(held, slots=2, wait=0.05, webhook_slots=1)
    page = asyncio.create_task(call(gate))
    await asyncio.sleep(0.01)
    assert (await call(gate))[0] == 503, "the pages' lane is full"

    hook = asyncio.create_task(call(gate, "/webhooks/square"))
    await asyncio.sleep(0.01)
    assert held.inside == 2, "the webhook went in beside the page"
    held.release.set()
    assert [(await page)[0], (await hook)[0]] == [200, 200]


def test_the_webhooks_lane_leaves_the_pages_room():
    with pytest.raises(ValueError):
        Admission(Held(), slots=3, webhook_slots=3)
