# ADR-0111: Personal data that need not leave Vontry does not

- **Status:** Accepted, 2026-12-24 (owner: "Fix the four gaps", after a privacy review; the font
  files' download approved the same day)
- **Decision ID:** none (settles R-18 of the
  [redesign audit](../audit/UI_REDESIGN_REPOSITORY_AUDIT.md))
- **Tasks:** none (found by the review; SEC-13, SEC-10)

## Context

A privacy review on 2026-12-24 ran the code with made-up personal data and found four places where
it went further than the pages say or the product needs:

1. **Error reports.** With Sentry on, an error carried every local variable of every function on
   its way: a shopper's name and phone number in a test order arrived whole. Log lines and
   breadcrumbs were sent without the address mask the logs use; the `Referer` header could carry an
   emailed link's token, and forwarding headers the visitor's IP address. A database error repeated
   the statement's values, and Postgres' `DETAIL:` the whole refused row, also in Vontry's own logs.
   Sentry is still off (no DSN), so nothing was sent.
2. **Photos.** A phone writes where, when and on what device a photo was taken. A photo already
   small enough went to Anthropic as it came, GPS included; a resized one kept its XMP and comment;
   the stored original kept everything, and so did the export.
3. **Fonts.** Every page, the public ones included, had the browser fetch Google Fonts, so Google
   received each visitor's IP address. Google is on no sub-processor list.
4. **What is typed at the till.** An order line without a catalog item is named by the cashier
   ("Cake for Jane"), and a text modifier holds what the shopper asked for. Both were stored.

## Decision

1. **Error reports carry no values.** Sentry runs with `include_local_variables=False`, and every
   string of an event passes `redact()`, the logs' own mask, after the request's headers, cookies
   and body are filtered (`scrub()` in `app/monitoring.py`). The engine hides statement values
   (`hide_parameters`), and `redact()` hides Postgres' `DETAIL:` text, in the logs as well.
2. **A photo is stored and sent without the camera's metadata.** `without_metadata()`
   (`app/extract/metadata.py`) copies a JPEG, PNG or WebP part by part and keeps only what draws the
   picture, its colour profile and which way up it was held. Nothing is decoded, so no quality is
   lost. A repeat upload is still recognised, by the hash of the file as it was sent. A photo whose
   parts cannot be told apart is refused, with "take it again".
3. **Nothing loads from another host.** The typefaces are files in `app/web/static/fonts/`, declared
   in `css/tokens/fonts.css`, and the CSP names no host but Vontry's.
4. **A name from a POS order comes from the catalog, or is not kept.** A line without a catalog item
   is "Custom amount"; a modifier takes the name the catalog copy holds, or none. Amounts,
   quantities and ids are unchanged.

## Alternatives considered

- **Filter known field names out of Sentry's local variables.** It misses what nobody listed: a
  name in a list, a whole order as text. The variables help with debugging, but the stack trace,
  the message and the request id remain, and the id finds the log lines.
- **Re-encode every photo to drop its metadata.** Simple, but a small label photo loses detail the
  reader needs, and the stored original would no longer be the picture taken.
- **List Google as a sub-processor.** Allowed, but it needs a reason to tell Google who reads the
  page, and there is none.
- **Keep typed names for the owner to see.** Useful for "what was this $5?", but the amount, time
  and order id lead to it in Square, where the name belongs.

## Consequences

- New rules: a page loads nothing from another host (a test reads the CSP and the pages); a font
  comes with its licence; a photo is stored or sent only through `without_metadata()`.
- An error report says where and what, never with which values. A database error in the logs no
  longer quotes the row: look it up by the ids logged beside it.
- The font files are 551 KB in the repository; a browser fetches only the alphabets a page uses. A
  new version of a typeface is a new file, named by its version.
- What this does not do: a person's name written into an error message cannot be told from other
  words; a PDF goes to Anthropic, and is stored, as it is; a GIF is stored as it is, and sent
  re-encoded; orders and photos stored before this change keep what they had (development and
  sandbox data only).
- Built.
