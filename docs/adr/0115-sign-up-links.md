# ADR-0115: Sign-up opens from a link the founder makes; a link lives only while it can be used

- **Status:** Proposed
- **Decision ID:** none ([C-127](../product/PRODUCT_DECISIONS.md) asks for the link; PD-101 puts its rules to the owner)
- **Tasks:** T4.19

## Context

A business starts with a consultation, and signs up from a link the founder sends once a plan is
agreed (C-127). A link must work once, for one email address and one plan, and expire. The app
already makes single-use links for people it knows (`auth_tokens`, `invitations`), but both belong
to an account or a business, and here there is neither. The address belongs to someone who may
never become a customer.

## Decision

`signup_links` holds one row per link that still works: the address, the plan, the token's SHA-256
and when it expires, seven days on, as an invitation does. `app/signup_links.py` is its only writer.

- **Used up by deletion.** Signing up deletes the row in the transaction that creates the business,
  and only the request whose delete removed it goes on, so two sign-ups with one link make one
  business. Withdrawing deletes it too, and an hourly job deletes what expired. No address is kept
  in this table for someone who did not sign up.
- **The link decides, not the form.** The address and the plan come from the row. Whatever the form
  says about either is ignored.
- **One answer for every dead link.** Used, withdrawn, expired and invented links open the same page.
  `/signup` with no token goes to `/consultation`.
- **The founder sends it.** `/founder/signup-links` shows the address once, for the founder's own
  email: it needs the console's fresh two-step code (ADR-0094). Making one is logged with who made it,
  never with the address or the token.
- **The first account.** The console needs a founder's account, and an account needs a link, so
  `python -m app.cli signup-link --email … --plan …` makes one from the server.
- **The consultation page takes nothing.** Its button opens the visitor's own email, already begun. A
  form or a booking service would be new personal data or a new sub-processor (C-84, ADR-0111).

## Alternatives considered

- **A signed link with no row** (address, plan and expiry in the token): it cannot be withdrawn, and
  using it once needs a stored record anyway.
- **Reusing `invitations`:** its business is required, and an invitation joins a business that exists.
- **Keeping used and expired rows as history:** it would keep addresses of people who never signed up,
  with a retention period to state on the Privacy page.
- **Vontry emails the link:** one more email template, and a message from a machine at the moment the
  owner wants to be the one helping.
- **A setting that leaves sign-up open:** a switch that could undo C-127 by accident.

## Consequences

- Additive migration `d3f8b1c6a9e4`.
- The address is not proven by the link, because the founder may paste it anywhere: the new Owner still
  confirms their email (SAAS-A-02).
- Tests post `/signup` as before: `tests/browser.py` makes a link for the form's address and plan first.
- Built with T4.19.
