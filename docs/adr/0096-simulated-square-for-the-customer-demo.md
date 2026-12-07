# ADR-0096: A simulated Square for the customer demo

- **Status:** Accepted, 2026-11-29 (owner: "approve ADR-0096")
- **Decision ID:** none (the owner asked to show the Square workflow in the demo, 2026-11-28)
- **Tasks:** none (the customer demo, `docs/DEMO.md`)

## Context

The owner shows Vontry to café owners on this computer, with no hosting (C-56), and asked to
show both plans: Standalone (sales entered by hand) and Complete (sales from Square). Square
sends nothing to a computer without a public address, its sandbox cannot hold weeks of orders
with past dates, and a demo must never reach a real Square account. The order path itself
(`app/order_ingestion.py`, `app/connections.py`, `app/pos_catalog.py`) is provider-neutral: it
calls whatever adapter the registry holds for a provider code (ADR-0075).

## Decision

`app/providers/simulated.py` is a `PosAdapter` whose merchants, catalog and orders live in one
JSON file (`var/demo-square.json`). Only `scripts/demo.py` and the demo's test register it, under
the code `square`, in the real adapter's place; the demo seed (`app/demo_business.py`) receives it
as an argument and writes orders into it, and the demo register on the next port writes live
ones. Everything after that is the production path: connect, catalog read, tracking, mapping, the
cutover, order ingestion on the clock, consumption, refunds and reconciliation.

## Alternatives considered

- The Square sandbox through a tunnel: needs the owner's developer sign-in at each meeting and
  the internet, and cannot backdate weeks of orders, so the history would still be simulated.
- Writing sales rows for the connected location directly: skips ingestion, mapping, refunds and
  reconciliation, the parts a Complete customer is buying, and breaks the one-writer rules.
- A separate demo provider code: every Square-labelled screen and route keys on `square`, so the
  connection, mapping and health pages would not show.

## Consequences

- No demo can reach Square, whatever keys `.env` holds: the registry never loads the real adapter
  in that process. "Connect Square" completes offline against a spare merchant.
- Production never registers it; the provider boundary test still holds (only `app/providers/`
  names it, and the seed reaches it through the registry and the contract's types).
- Built 2026-11-28 with the two-business demo.
