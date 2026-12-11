# ADR-0107: What was copied from a POS is deleted 30 days after a disconnect; a mapping keeps its ids

- **Status:** Accepted, 2026-12-11 (owner: "go ahead and build C-82"; C-82, PD-78)
- **Decision ID:** none (builds C-82: Terms §8.3 and the Privacy Policy's retention list)
- **Tasks:** T4.12

## Context

C-82 promises that when a business disconnects Square, or Square stops accepting Vontry's access,
Vontry deletes what it copied from Square 30 days later, unless the business has reconnected. The
business's own records stay, with the Square ids inside them, so a reconnect needs no re-mapping.
Before this decision a connection kept its copies forever. An ended connection recorded no date,
and the Owners were emailed only when Square refused the connection (AC-POS-09), not when someone
disconnected it.

The copies are the connection's external locations, products and modifiers (ADR-0077), its orders
and their lines and its read cursor (ADR-0079), and the business's webhook events (ADR-0080).
A mapping (ADR-0078) points at an external product or modifier by foreign key (RESTRICT, required
by `ck_product_mappings_target`). A sale keeps the order id (`source_reference`) and each line's
Square reference (`external_ref`). A location keeps its `provider_location_id`. These are the
business's own records.

## Decision

- **A connection records when it ended.** `disconnect()` and `mark_revoked()` set
  `provider_connections.ended_at`. `connect()` clears it, along with `copies_deleted_at` and
  `owners_told_at`. That cancels a pending deletion, because the same merchant reconnects on the
  same row. The 30 days are `POS_COPIES_KEPT` in `app/transform/retention.py`, and
  `LEGAL.square_delete_days` reads that constant, so the pages cannot promise another period.
- **The Owners are told the date.** A disconnect queues the existing `connection_revoked_email`
  kind, which sends `email/connection_disconnected`. `owners_told_at` makes it send once per
  disconnect. The revocation email (AC-POS-09) also states the deletion date. The connection page
  shows the date while a deletion is pending, and afterwards says the copies were deleted.
- **A daily sweep queues the deletion.** `queue_pos_copy_deletions` runs at 01:50 UTC. It finds
  connections that ended at least 30 days ago and still hold their copies (`ended_connections()`
  in `app/access/system.py`). For each one it queues a `delete_pos_copies` job, deduplicated by
  connection.
- **The job deletes the copies.** `delete_copies()` in `app/connections.py` does nothing if the
  connection is active, already deleted or not yet due, so it is safe to repeat. Otherwise each
  module that owns a table deletes its own rows:
  - `forget_catalog()` (`app/pos_catalog.py`) deletes the connection's external locations, and
    every external product and modifier that no mapping names.
  - `forget_orders()` (`app/order_ingestion.py`) deletes its orders, their lines and its cursor.
  - `forget()` (`app/webhook_events.py`) deletes the business's events from that provider. If
    another account at the same provider is connected, it deletes only events received before this
    connection ended, because an event names no connection.

  The job then stamps `copies_deleted_at` and audits `connection.copies_deleted` with the counts.
- **A mapped row keeps only its ids.** A product or modifier that a mapping names stays, emptied
  down to its Square ids: its name, size, category, price, unit and list name are cleared, and
  `active` is false. Because it is inactive, the mapping screens do not list it. A reconnect's
  first catalog read upserts by (connection, Square id), so it fills the same row in again and the
  mapping holds. New orders then read from a new cursor 7 days back, as on a first connection.
- **Kept:** sales, their lines and returns, stock movements, mappings, `provider_location_id`, the
  connection row itself and its sync runs. A revoked connection's tokens, kept on the row for an
  operator to restore (ADR-0076), are cleared with the copies.

## Alternatives considered

- **Copy each mapping's Square ids onto the mapping and delete every external row.** This needs
  new mapping columns, a CHECK change, a looser foreign key, and a matching pass on reconnect that
  re-points every mapping. That is more schema and more code than an emptied row, for the same
  promise. An emptied row holds nothing a person could read except Square's ids, which C-82
  keeps.
- **Delete at once on disconnect.** C-82 refuses this: an accidental disconnect, or a 401 from a
  misconfigured secret, would lose every mapping.
- **Delete in the request or in `disconnect()` after a delay.** A deletion is per-business work on
  a clock, so it is a job (ADR-0044). The daily sweep also covers connections that ended before
  the job existed.

## Consequences

- The migration (`c9e4a7b2d5f8`) is additive. It dates every connection that had already ended to
  the upgrade, so those businesses get their full 30 days.
- A reconnect after the deletion restores the catalog and the last 7 days of orders. Earlier days
  keep the sales they became. Reconciliation (ADR-0082) and reprocessing (PD-17, 30 days) read
  Vontry's own sale lines, so nothing they need is lost.
- A new table that holds what a POS reported must join `delete_copies()` and the Privacy Policy's
  list.
- Built 2026-12-11, with tests in `tests/test_pos_copies.py`.
