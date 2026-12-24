# ADR-0109: A member's PIN on a shared device

- **Status:** Accepted, 2026-12-19 (owner: "I approve PD-91 through PD-96 and ADR-0109, with three
  clarifications required before implementation"; the clarifications are in the decision below)
- **Decision ID:** none (implements C-98, C-99 (3) and C-100..C-105; STF-FR-09, WST-FR-03)
- **Tasks:** T4B.04. The lapse of a picked name is RD-3's (C-99 (2), C-100)

## Context

On a shared floor device (an Employee account) anyone can pick anyone's name, and records then name
that person (ADR-0073). C-98 and C-99 add a PIN per member. The owner asks that no workflow, request
or device get around it, that an employee's own phone is never asked, and that the encryption key is
kept apart from the database.

Four weaknesses were measured or tested on 2026-12-19, with no change to the code:

- **A bare hash of 4 digits is weak.** One bcrypt check took 486 ms on the development machine, so a
  copy of the database gives up any PIN in about 80 minutes on one core.
- **Sign-in's throttle numbers are too loose.** Their 15-minute count starts over before a lock
  passes 8 minutes: 256 tries in 8 hours, 760 in a day.
- **Guesses sent at once slip past the lock.** On PostgreSQL 16, of 20 sent together all 20 were
  checked and about a quarter counted, because `hit()` reads and writes its row without locking it.
- **The pick can be undone with an old cookie.** It lives in the signed session cookie, and putting
  back the cookie from before the pick records under the device's account again.

## Decision

### Who is asked, and when (C-105)

1. **Nobody picked since the device signed in:** never asked. Records name the account. This is an
   employee's own phone.
2. **Picking anyone** takes that member's PIN and marks the sign-in as shared until it ends. So does
   picking again after a lapse, and going back to "That's me". A session replaced while signed in (a
   changed password, two-step sign-in turned on) keeps the mark.
3. **Six saves ask again every time** on a shared sign-in (the table below). When the pick has
   lapsed, the save asks for name and PIN in one step.
4. **Everything else** the device records rests on the PIN given at the pick, for as long as the pick
   lasts (C-99 (1), C-100).

The PIN names a person; it is not a sign-in. It opens no session and grants no permission: the
device's account keeps its own.

### How it is enforced

5. **On the server only.** The shared mark, the member picked and the pick's last use are columns on
   the `sessions` row, not in the cookie. RD-3 keeps its lapse in the cookie (C-99 (2)); T4B.04's
   migration moves it. Resetting or changing a PIN, or removing the member, ends their picks on
   every device.
6. **Two layers.** Each route that posts or voids waste or a count states which check it takes: a
   PIN with this save, or the pick's own PIN. Behind it, `require_org()` marks the context of a
   shared sign-in as unconfirmed until one of them passes, and `post_transaction()` refuses waste,
   counts, opening balances and reversals while it is. A route that forgets to state one is refused,
   not let through. Jobs act as the product and are not affected.
7. **Every write route an Employee account reaches is listed** in a test, with what it asks for. A
   new route fails the test until it is classified, as for read-only businesses (ADR-0091).
8. A wrong, missing or locked PIN saves nothing and returns the form as it was typed.
   *Amended 2026-12-21 (C-112):* the check and the save are one transaction under one lock: the
   picked member's row is locked first, then the pick (its `sessions` columns and its lapse), the
   PIN and its count are read, then the save runs. A Manager's clear takes the same lock
   ([ADR-0110](0110-clearing-a-pin.md)), so neither it, a lapse nor a second tap can change the pick
   in between. A wrong PIN commits its count and refuses the save (12). Each of the six saves is
   idempotent: a repeat finds it done and shows its result. On the four with a confirm page (C-107)
   the PIN is a field of that page's form, entered after the consequences and before the named
   button; the fourth digit submits nothing.

### How it is kept and throttled (C-102)

9. **Stored on the membership** as `pin_hash_enc`: a bcrypt hash (`hash_password()`, a random salt
   for each), encrypted through `app/crypto.py`. It joins `rotate_stored_secrets()` (ADR-0102), and
   the export already leaves out columns so named. Removing a member erases it. Only `app/pins.py`
   reads or writes it, and a PIN is never logged.
10. **`ENCRYPTION_KEY` is kept apart from the database:** only in the environment of the two app
    services and the owner's password manager. Never in the repository, the image, the database, its
    backups, an export, a stored file or a log. Checked today: `render.yaml` asks for it by hand
    (`sync: false`), the database is a service of its own, and no `.env` was ever committed.
    Production is checked at T4.09 (S-04).
11. **Throttled** by `Rule("pin", 5, 24 * HOUR, MINUTE, HOUR)`: 5 wrong in a row lock for 1 minute,
    doubling to at most 1 hour; 17 tries in 8 hours, 33 in a day. The subject is the membership, so
    another device or session changes nothing, and picks and saves share one count. A right PIN, a
    changed PIN or a reset clears it.
12. **One guess at a time.** The check locks the membership row before it reads the count, and
    commits the count even though the save is refused. In the same test, 20 guesses sent at once
    then got 5 checked and 5 counted.
13. **Set or changed** in the member's own Settings after their password, for the signed-in account
    and never the person picked. Wrong passwords there count under sign-in's per-account rule. A
    reset needs `pin.reset` and only clears (C-101), on its own page in Settings
    ([ADR-0110](0110-clearing-a-pin.md), C-111).

### In the history

14. `record_audit()`, under `team`: a member picked; a PIN accepted, refused or locked; a PIN set,
    changed or reset. Each names the device's account, and the location where there is one, so that
    location's Managers see it.

## Every write endpoint, audited 2026-12-19

Read from the running application's routes: 131 write. An Employee account reaches 41, and only an
Employee account can act under another person's name (`floor_person()`); no form takes a person as a
field except the picker. There are no API tokens: every write by a person goes through the session.
Webhooks and jobs act as the product.

| On a shared sign-in | Routes (POST) |
|---|---|
| **The pick: the PIN of whoever is picked** (1) | `/app/floor/person` |
| **Asks every time** (6) | `/app/waste` · `/app/waste/{id}/void` · `/app/expiring/{batch}/dispose` · `/app/counts/{id}/post` · `/app/onboarding/count` · `/app/production/{id}/void` |
| **One item or lot counted: the pick's PIN holds** (3) | `/app/items/{id}/count` · `/app/expiring/batches/{id}/count` · `/app/scan/count` |
| **Other records: the pick's PIN holds** (19) | `/app/receiving`, its `pages`, `reparse` and `apply` · `/app/deliveries`, its `lines`, `post` and `lines/{id}/remove` · `/app/scan/receive` · `/app/scan/expiry` · `/app/expiring/label` · `/app/expiring/{batch}/remove` · `/app/counts` · `/app/counts/{id}/lines` · `/app/production` · `/app/usage` · `/app/sales/daily`, its `close` and `reopen` |
| **The account's own: never as the person picked** (8) | password, email settings, two-step sign-in (3), confirmation email, switch business, end all sessions |
| **Founder console** (4) | 404 to anyone but a founder (ADR-0094) |

The opening count and voiding a production run were not in PD-96; the audit found them. One page
view writes: `GET /app/waste` creates the default reasons the first time, and names nobody.

## Scope of the implementation

Approved by C-100..C-105, and nothing else. Nothing is built yet.

| When | What |
|---|---|
| RD-3 | C-100 only: the 2-minute lapse, a save that keeps the form and asks the name. No PIN, no migration |
| T4B.04, release 1 | The migration (`memberships.pin_hash_enc`, the three `sessions` columns), `app/pins.py`, the PIN in Settings, `pin.reset`, the history, key rotation, the prompt on Today (C-115: only where the business has an active Employee membership with an active account, read from `memberships` on each request; no setting, no column), the Privacy and Terms text after its notice (C-104) |
| T4B.04, release 2, at least 14 days later | The pick and the saves ask; the ledger's refusal; the route list test |

**Not approved by this:** T4B.04's specialist presets, the changes to sign-in's throttling listed
under Consequences, and any other change to counts, waste or receiving.

**Tests to add:** each route of the table, posted directly, with no PIN, a wrong one, another
member's and the right one; a route without the dependency refused by the ledger; an old cookie; a
second device and a new session while locked; 20 guesses at once on PostgreSQL; an own phone never
asked; a reset, a changed PIN and a removed member ending a pick; the form kept after a refusal;
each of the six saves sent twice, and a Manager's clear sent during a save (C-112).
**To run before merging:** the whole suite on SQLite and PostgreSQL, with `test_floor`,
`test_waste`, `test_count_sessions`, `test_count_screens`, `test_permissions`, `test_isolation`,
`test_throttling`, `test_sessions`, `test_crypto` and `test_lifecycle` read in particular.

## Alternatives considered

- **The PIN only at the risky saves** (C-98 as written): a colleague could still pick a name and
  receive, produce or scan a count under it.
- **The PIN at every save:** rejected in C-98; slow at the rush.
- **The check in the routes alone:** one forgotten route is a bypass nobody sees.
- **The hash without encryption, or sign-in's numbers unchanged:** too weak for 4 digits, as above.
- **A limit per device as well:** a busy tablet's ordinary typos would lock everyone out of it.
  Trying one PIN against many names shows in the history instead.
- **Six digits:** two more taps each time. The throttle and the history make up for four.
- **The PIN alone, without a name:** PINs would have to be unique, and refusing a taken one reveals
  a colleague's.

## Consequences

- After a lapse, the next record of any kind takes a name and 4 digits. A member without a PIN
  cannot be picked at all, which is why setting one opens 14 days earlier (C-101).
- A shared tablet on which nobody has been picked since it signed in is treated as a personal one:
  its records name the account, with no PIN. That cannot name someone else, but it names no person
  either. A shared tablet should sign in with an account of its own, not an employee's.
- A colleague who knows a PIN can still use it (C-98 (4)), and can lock someone out for up to an
  hour by guessing. Both are in the history. The member ends a lock by changing their PIN.
- The app and its database have separate credentials but one hosting account: whoever controls that
  account reaches both the key and the data. Two-step sign-in on it matters most (S-04, T4.09).
- If the rule's numbers change, keep the longest lock close to the window: 24 hours with a
  15-minute longest lock makes the doubling in `hit()` overflow.
- Found in existing code and left alone: sign-in and two-step codes share `hit()`'s missing row lock
  and its 8-minute ceiling, and `/app/settings/password` counts no wrong passwords.
