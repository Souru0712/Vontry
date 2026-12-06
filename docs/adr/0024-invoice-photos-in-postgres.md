# ADR-0024: Invoice photos kept briefly, in Postgres

- **Status:** Accepted, 2026-11-06 (owner chose option A: "Option A sounds more optimal and less expensive"; product decision C-48 in [PRODUCT_DECISIONS](../product/PRODUCT_DECISIONS.md)). Supersedes [ADR-0012](0012-s3-object-storage.md).
- **Decision ID:** none (follows product decision C-48)
- **Tasks:** T0.09

## Context

The spec kept every uploaded invoice photo as the receiving record (RCV-FR-02), which is why an
S3 bucket was planned (ADR-0012). The owner asked why the founder should hold the invoice
documents of many customers, each with several distributors. What the product needs from a photo
is short-lived: the model reads it on the server, the review screen shows it beside the extracted
lines (often later, or from another device), and a failed reading can be retried. The extracted
lines (supplier, items, quantities, costs) are the lasting record and are kept either way.
Suppliers' claim windows on the owner's invoices are 24 hours to 5 days. With more than one web
instance, a photo on one instance's disk is invisible to the others, so it needs shared storage.

## Decision

Keep an invoice photo until its delivery is received plus 7 days, then delete it; keep the
extracted lines. Store the photos in the application's Postgres database, so no separate storage
account is needed.

## Alternatives considered

- Keep every photo permanently in S3 (ADR-0012): the most data held for the least use, and a
  second account to run.
- Never keep the photo: the review screen could not show it and a reading could not be retried.

## Consequences

- No AWS account for staging or production; Render and Sentry are the only accounts T0.09 needs.
- The database holds at most about a week of photos per active tenant (15 MB cap per upload), so
  its size stays bounded; backups include them while they exist.
- Built 2026-11-27: `STORAGE_BACKEND=database` keeps files in `stored_files` by storage key
  (`DatabaseStorage` in `app/storage.py`), each call its own short transaction. It holds every
  kept file, not only photos: on Render a disk belongs to one service, so imported CSVs and data
  exports written by one process and read by the other need it as much. `render.yaml` sets it
  for both services.
- `expire_invoice_photos` (hourly) deletes a photo 7 days after its delivery is received
  (`applied_at`) and marks `documents.photo_deleted_at`; the rule is `app/transform/photos.py`.
  The review page then says the photo is no longer kept, it cannot be read again, an export
  leaves it out, and uploading the same photo again starts a new document unless its delivery
  was received.
- An upload never received is deleted 30 days after upload, the proposal built meanwhile and
  open as PD-63.
