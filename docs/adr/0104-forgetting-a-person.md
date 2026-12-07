# ADR-0104: A person's own account is erased by a founder command; the business's records stay

- **Status:** Accepted, 2026-12-06 (owner: "Yes, as proposed", PD-75, C-78)
- **Decision ID:** none (the privacy page's "Your rights"; SAAS-D-05; complements ADR-0093)
- **Tasks:** T4.17

## Context

The privacy page tells people they may ask for their personal information to be deleted. A
business's deletion erases the accounts whose only business it was (ADR-0093), but a member
removed from a business kept an account (address, password, two-step secret), and nothing erased
one without editing the database by hand, which risks the history that points at it.

## Decision

1. `forget_person()` (`app/forget.py`; `python -m app.cli forget-person --email`), run by a
   founder once the request is confirmed from the account's own address.
2. Refused while the person has an active membership: that business removes them first.
3. Erased: the address (replaced by `forgotten-<id>@forgotten.invalid`, unique and never
   deliverable), the password (a value no hash check accepts), two-step sign-in and recovery
   codes, pending links, sessions, the address in every business's log of sent email, and any
   suppression of it. The account is made inactive; the address is free to sign up again.
4. Kept: the account's row and id, so every movement, count and history entry pointing at it
   still resolves; screens name an inactive account "A former member" (`member_names()`,
   `history()`). What a business recorded about the person, such as its history's own words or
   its invitations, stays the business's (the privacy page).
5. Each business the person ever belonged to records it in its history (`team.member_forgotten`,
   by the system).

## Alternatives considered

- **"Delete my account" in the person's own settings.** More to build and to secure (a
  re-entered password, a confirmation email) for a rare request.
- **By hand in the database.** No record, and a deleted row would break every reference to it.

## Consequences

- An inactive account now means an erased one: nothing else deactivates a user.
- A new place that stores a person's address must be added to `forget_person()`.
- Built: `tests/test_forget.py`.
