"""Drive the seeded businesses' screens and score PERF-01..07 (T4.14, ADR-0097).

    LOAD_PASSWORD=<as seeded> uv run python -m load.run --base-url http://localhost:8080

Each virtual user signs in through /login as one seeded person and opens that role's screens
with think time between them (a closed model, PD-65); a Square webhook sender posts signed
events at the businesses' peak order rate when LOAD_SQUARE_WEBHOOK_KEY holds the server's key.
p95 per target is scored on the full-size businesses' requests after the ramp. Results go next
to the manifest as results-<time>.json and .md; the exit code is 1 when a target is missed.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import os
import random
import re
import sys
import threading
import time
import uuid
from collections import Counter
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx

from load.profile import (
    FULL,
    PEAK_ACTIVE_PER_ORG,
    REPORT_DAYS,
    THINK_SECONDS,
    Sample,
    Verdict,
    peak_sales_per_second,
    summarize,
    verdicts,
)
from load.seed import MANIFEST

CSRF = re.compile(r'name="csrf_token" value="([^"]+)"')
WEBHOOK_PATH = "/webhooks/square"
# Events in flight at once: the peak rate (about 20 a second) acknowledged within 10 s.
WEBHOOK_SENDERS = 256
UNKNOWN_MERCHANT = "LOAD-UNKNOWN"  # the seed let go of its connections: stored, then ignored


@dataclass(frozen=True)
class Step:
    name: str
    target: str
    weight: int
    path: str
    method: str = "GET"


MANAGER_STEPS = (
    Step("dashboard", "PERF-02", 3, "/app"),
    Step("item list", "PERF-01", 3, "/app/catalog"),
    Step("counts", "PERF-01", 1, "/app/counts"),
    Step("count session", "PERF-01", 1, "/app/counts/{count_id}"),
    Step("deliveries", "PERF-01", 1, "/app/deliveries"),
    Step("delivery", "PERF-01", 1, "/app/deliveries/{receiving_id}"),
    Step("waste screen", "PERF-01", 1, "/app/waste?item={item}"),
    Step("reports 90 days", "PERF-03", 1, "/app/reports?range=custom&from={first}&to={last}"),
)
EMPLOYEE_STEPS = (
    Step("floor", "PERF-01", 2, "/app/floor"),
    Step("waste screen", "PERF-01", 3, "/app/waste?item={item}"),
    Step("waste save", "PERF-05", 2, "/app/waste", "POST"),
    Step("count session", "PERF-01", 1, "/app/counts/{count_id}"),
    Step("delivery", "PERF-01", 1, "/app/deliveries/{receiving_id}"),
)
STEPS = {"manager": MANAGER_STEPS, "employee": EMPLOYEE_STEPS}


class SignInFailed(RuntimeError):
    pass


def csrf_of(page: str) -> str | None:
    found = CSRF.search(page)
    return found.group(1) if found else None


def sign(url: str, body: bytes, key: str) -> str:
    """Square's signature: HMAC-SHA256 over the notification URL and the raw body."""
    digest = hmac.new(key.encode(), url.encode() + body, hashlib.sha256).digest()
    return base64.b64encode(digest).decode()


def webhook_body(merchant: str = UNKNOWN_MERCHANT) -> bytes:
    event = uuid.uuid4().hex
    return json.dumps(
        {
            "merchant_id": merchant,
            "type": "order.updated",
            "event_id": f"load-{event}",
            "created_at": datetime.now(UTC).isoformat(),
            "data": {"type": "order", "id": f"LOAD-{event[:12]}"},
        }
    ).encode()


class VirtualUser:
    """One seeded person in one browser session, opening their role's screens."""

    def __init__(
        self, client: httpx.Client, tenant: dict[str, Any], role: str, email: str, seed: int
    ):
        self.client, self.tenant, self.role, self.email = client, tenant, role, email
        self.rng = random.Random(seed)  # noqa: S311 - a simulation
        self.token: str | None = None
        last = date.fromisoformat(tenant["last_day"])
        self.fields = {
            "count_id": tenant["count_id"],
            "receiving_id": tenant["receiving_id"],
            "first": (last - timedelta(days=REPORT_DAYS - 1)).isoformat(),
            "last": last.isoformat(),
        }

    def sign_in(self, password: str) -> None:
        form = self.client.get("/login")
        token = csrf_of(form.text)
        answer = self.client.post(
            "/login",
            data={"email": self.email, "password": password, "csrf_token": token or ""},
            follow_redirects=False,
        )
        if answer.status_code != 303:
            raise SignInFailed(
                f"could not sign in as {self.email} ({answer.status_code}): "
                "is this the seeded environment, and LOAD_PASSWORD the seed's?"
            )
        landing = self.client.get(answer.headers["location"])
        self.token = csrf_of(landing.text)
        if self.token is None:
            raise SignInFailed(f"{answer.headers['location']} carried no form token")

    def choose(self) -> Step:
        steps = STEPS[self.role]
        return self.rng.choices(steps, [s.weight for s in steps])[0]

    def run(self, step: Step) -> tuple[Sample, int]:
        item = self.rng.choice(self.tenant["items"])
        started = time.perf_counter()
        try:
            if step.method == "POST":
                response = self.client.post(
                    step.path,
                    data={
                        "location_id": str(self.tenant["location_id"]),
                        "reason_id": str(self.tenant["waste_reason_id"]),
                        "quantity": "1",
                        "unit": "g",
                        "inventory_item_id": str(item),
                        "note": "",
                        "csrf_token": self.token or "",
                    },
                    follow_redirects=True,  # saved means the page that says so has loaded
                )
            else:
                response = self.client.get(
                    step.path.format(item=item, **self.fields), follow_redirects=False
                )
            ok = response.status_code == 200 and not response.url.path.startswith("/login")
        except httpx.HTTPError:
            ok = False
            response = None
        seconds = time.perf_counter() - started
        status = response.status_code if response is not None else 0
        return Sample(step.name, step.target, self.tenant["size"], seconds, ok), status


Person = tuple[dict[str, Any], str, str]  # business, role, email


def plan_users(tenants: Sequence[dict[str, Any]], full_each: int, light_each: int) -> list[Person]:
    """One seeded person per virtual user, managers and employees alternating."""
    users = []
    for tenant in tenants:
        people = {
            "manager": [*tenant["users"]["owner"], *tenant["users"]["manager"]],
            "employee": tenant["users"]["employee"],
        }
        for n in range(full_each if tenant["size"] == FULL.name else light_each):
            role = "manager" if n % 2 == 0 else "employee"
            pool = people[role] or people["manager"]
            users.append((tenant, role, pool[(n // 2) % len(pool)]))
    return users


@dataclass
class Recorder:
    """Samples from every thread; only those after the ramp are scored."""

    scored_from: float
    samples: list[Sample]
    statuses: Counter[tuple[str, int]]
    lock: threading.Lock
    # Each failed sign-in, as said; its person opened no screens.
    sign_in_failures: list[str] = field(default_factory=list)

    def add(self, sample: Sample, status: int, at: float) -> None:
        with self.lock:
            if not sample.ok:
                self.statuses[(sample.step, status)] += 1
            if at >= self.scored_from:
                self.samples.append(sample)


def drive(
    plan: list[Person],
    *,
    client: Callable[[], httpx.Client],
    password: str,
    duration: float,
    ramp: float,
    think: float,
    webhook: tuple[str, str, float] | None,
) -> Recorder:
    """Sign everyone in across the ramp, then load until the end; webhooks at their own rate."""
    start = time.monotonic()
    end = start + ramp + duration
    recorder = Recorder(start + ramp, [], Counter(), threading.Lock())
    failures: list[BaseException] = []

    def person(n: int, tenant: dict[str, Any], role: str, email: str) -> None:
        time.sleep(ramp * n / max(1, len(plan)))
        user = VirtualUser(client(), tenant, role, email, seed=n)
        try:
            user.sign_in(password)
        except (SignInFailed, httpx.HTTPError) as exc:
            failures.append(exc)
            return
        rng = random.Random(n)  # noqa: S311 - think time
        while time.monotonic() < end:
            sample, status = user.run(user.choose())
            recorder.add(sample, status, time.monotonic())
            time.sleep(min(rng.expovariate(1 / think), max(0.0, end - time.monotonic())))

    senders = threading.local()

    def deliver(url: str, key: str) -> None:
        if not hasattr(senders, "client"):
            senders.client = client()
        body = webhook_body()
        began = time.perf_counter()
        try:
            answer = senders.client.post(
                WEBHOOK_PATH,
                content=body,
                headers={
                    "content-type": "application/json",
                    "x-square-hmacsha256-signature": sign(url, body, key),
                },
            )
            ok, status = answer.status_code == 200, answer.status_code
        except httpx.HTTPError:
            ok, status = False, 0
        sample = Sample("webhook ack", "PERF-07", FULL.name, time.perf_counter() - began, ok)
        recorder.add(sample, status, time.monotonic())

    def webhooks(url: str, key: str, rate: float) -> None:
        # Square sends each event on its own, whether or not the last was acknowledged: one at
        # a time, a slow server would push the events past the run's end.
        with ThreadPoolExecutor(max_workers=WEBHOOK_SENDERS) as pool:
            next_at = start
            while next_at < end:
                time.sleep(max(0.0, next_at - time.monotonic()))
                if time.monotonic() >= end:
                    break
                pool.submit(deliver, url, key)
                next_at += 1 / rate

    threads = [
        threading.Thread(target=person, args=(n, *who), daemon=True) for n, who in enumerate(plan)
    ]
    if webhook is not None:
        threads.append(threading.Thread(target=webhooks, args=webhook, daemon=True))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if failures and len(failures) == len(plan):
        # Nobody got in: the wrong environment or password, not a busy server.
        raise SignInFailed(f"every sign-in failed; first: {failures[0]}")
    recorder.sign_in_failures = [str(exc) or type(exc).__name__ for exc in failures]
    return recorder


def report(
    recorder: Recorder,
    manifest: dict[str, Any],
    settings: dict[str, Any],
    found: list[Verdict],
) -> tuple[dict[str, Any], str]:
    """The results as JSON and as Markdown for docs/LOAD_TEST.md."""
    steps = summarize(recorder.samples, "step")
    by_size = {
        size: summarize([s for s in recorder.samples if s.size == size], "step")
        for size in sorted({s.size for s in recorder.samples})
    }
    seconds = settings["duration"]
    rows = manifest.get("rows", {})
    data = {
        "settings": settings,
        "throughput_per_second": round(len(recorder.samples) / seconds, 2) if seconds else None,
        "verdicts": [asdict(v) for v in found],
        "steps": {size: [asdict(s) for s in summaries] for size, summaries in by_size.items()},
        "errors": {f"{step} {status}": n for (step, status), n in recorder.statuses.items()},
        "sign_in_failures": len(recorder.sign_in_failures),
        "pipeline": manifest.get("pipeline"),
        "rows": {k: rows.get(k) for k in ("tenants", "users", "inventory_movements") if k in rows},
    }

    def ms(value: float) -> str:
        return "-" if value != value else f"{value * 1000:.0f}"  # NaN: no successful request

    lines = [
        f"Run {settings['started']}: {settings['base_url']}, {settings['users']} virtual users "
        f"({settings['businesses']}), think {settings['think']} s, {seconds} s after a "
        f"{settings['ramp']} s ramp; {data['throughput_per_second']} requests/s.",
        "",
        *(
            [
                f"**{len(recorder.sign_in_failures)} of {settings['users']} sign-ins failed** "
                f"(first: {recorder.sign_in_failures[0]}); those people opened no screens.",
                "",
            ]
            if recorder.sign_in_failures
            else []
        ),
        "| Target | Limit | Measured | Result |",
        "|---|---|---|---|",
    ]
    for v in found:
        result = "not measured" if v.passed is None else ("pass" if v.passed else "**miss**")
        lines.append(f"| {v.target} | {v.limit} | {v.measured} | {result} |")
    for size, summaries in by_size.items():
        lines += [
            "",
            f"{size.capitalize()} businesses (ms):",
            "",
            "| Step | Requests | Errors | p50 | p95 | p99 | Max |",
            "|---|---|---|---|---|---|---|",
        ]
        lines += [
            f"| {s.key} | {s.count} | {s.errors} | {ms(s.p50)} | {ms(s.p95)} | {ms(s.p99)} "
            f"| {ms(s.worst)} |"
            for s in summaries
        ]
    if not steps:
        lines.append("\nNo request was scored.")
    return data, "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Drive the load test (T4.14).")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--duration", type=float, default=300, help="scored seconds")
    parser.add_argument("--ramp", type=float, default=60, help="seconds to sign everyone in")
    parser.add_argument(
        "--think", type=float, default=THINK_SECONDS, help="mean seconds between screens"
    )
    parser.add_argument(
        "--full-each", type=int, default=2 * PEAK_ACTIVE_PER_ORG, help="users per full business"
    )
    parser.add_argument(
        "--light-each", type=int, default=PEAK_ACTIVE_PER_ORG, help="users per light business"
    )
    parser.add_argument(
        "--notification-url", default="", help="the server's APP_BASE_URL + /webhooks/square"
    )
    parser.add_argument(
        "--capacity",
        type=float,
        default=None,
        help="sales/s from load.consume beside the database (instead of the seed's figure)",
    )
    args = parser.parse_args(argv)
    password = os.environ.get("LOAD_PASSWORD", "")
    if not password:
        raise SystemExit("set LOAD_PASSWORD to the seed's")
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    tenants = manifest["tenants"]
    plan = plan_users(tenants, args.full_each, args.light_each)
    key = os.environ.get("LOAD_SQUARE_WEBHOOK_KEY", "")
    rate = peak_sales_per_second(len(tenants))  # one event per completed order
    url = args.notification_url or args.base_url.rstrip("/") + WEBHOOK_PATH
    sizes = Counter(t["size"] for t in tenants)
    settings = {
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "base_url": args.base_url,
        "users": len(plan),
        "businesses": ", ".join(f"{n} {size}" for size, n in sorted(sizes.items())),
        "think": args.think,
        "duration": args.duration,
        "ramp": args.ramp,
        "webhooks_per_second": round(rate, 2) if key else 0,
    }
    print(
        f"Driving {settings['users']} users ({settings['businesses']}) for {args.ramp:g}+{args.duration:g} s"
    )
    if not key:
        print("LOAD_SQUARE_WEBHOOK_KEY is not set: PERF-07 is not measured")
    recorder = drive(
        plan,
        client=lambda: httpx.Client(base_url=args.base_url, timeout=30.0),
        password=password,
        duration=args.duration,
        ramp=args.ramp,
        think=args.think,
        webhook=(url, key, rate) if key else None,
    )
    capacity = args.capacity
    if capacity is None:
        capacity = manifest.get("pipeline", {}).get("capacity")
    found = verdicts(recorder.samples, capacity)
    data, markdown = report(recorder, manifest, settings, found)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    out = args.manifest.parent / f"results-{stamp}"
    out.with_suffix(".json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    out.with_suffix(".md").write_text(markdown, encoding="utf-8")
    sys.stdout.write(markdown)
    print(f"Results: {out}.md")
    return 1 if recorder.sign_in_failures or any(v.passed is False for v in found) else 0


if __name__ == "__main__":
    raise SystemExit(main())
