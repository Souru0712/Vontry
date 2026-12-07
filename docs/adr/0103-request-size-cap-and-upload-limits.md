# ADR-0103: A request-size cap before the body is read, and uploads limited per business and address

- **Status:** Accepted, 2026-12-06 (owner: "Yes, as proposed", PD-73, C-76)
- **Decision ID:** none (S-08, S-17, gate R-09; extends ADR-0032)
- **Tasks:** T4.17

## Context

The T4.17 review found the 15 MB upload limit checked only after the whole file was read into
memory, with nothing capping a request's size: one very large upload could exhaust a worker
(S-08). Sign-in, reset, links, invitations, two-step codes, invoice readings and exports were
limited; the four uploads (invoice photos and pages, packaging photo, item file, sales file) and
the three webhooks were not (S-17).

## Decision

1. **A cap before the body is read** (`app/web/body_limit.py`, ASGI middleware): the largest
   legitimate request is an invoice of `MAX_PAGES` (8) photos of `MAX_UPLOAD_MB` each, plus 1 MB
   for its fields. A declared `Content-Length` over that is refused with 413 at once; a body
   without one stops being read when it passes the cap. The middleware sits inside the security
   headers and the request context and outside the session and CSRF middleware, which read form
   bodies.
2. **Each file read no further than its limit** (`upload_bytes()` in `app/web/inputs.py`): one
   byte past `MAX_UPLOAD_MB`, so the existing size checks refuse it unread.
3. **Uploads limited** (`app/throttle.py`, `upload_wait()`): 400 an hour per business and 200 an
   hour per address, then locked for 15 minutes, doubling to an hour. Each upload counts and is
   committed before the file is checked, so a refused file counts too. The pages say when to try
   again; the date reader answers 429 with `Retry-After`.
4. **Webhooks** (Square, Stripe, Resend) are limited at the host's edge with T4.09, set to let
   the providers' bursts through. They are already signature-checked before anything acts.

## Alternatives considered

- **Webhook limits in the app.** A flood would still reach the app and cost a worker each; the
  edge stops it earlier, and a limit too tight in the app would drop the providers' retries.
- **The size cap alone.** Leaves uploads unbounded in number: each photo costs storage, and a
  packaging photo an AI reading.

## Consequences

- A new upload route reads files through `upload_bytes()` and calls `upload_wait()` first.
- A request legitimately larger than the cap (more pages, larger files) needs the cap's inputs
  changed, not a bypass.
- The limits' numbers are this ADR's; they are generous for a busy kitchen and can be changed
  in `app/throttle.py`.
- Built: `tests/test_upload_limits.py`. The edge limits wait for T4.09.
