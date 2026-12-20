# ADR-0032: Throttling sign-in and emailed links

- **Status:** Accepted, 2026-11-11 (the owner merged the T1.09 pull request, #27, approving the limits below: "Yes, merge it")
- **Decision ID:** none (implements T1.09 under C-31 and C-32; SAAS-A-03, SEC-12, AC-SAAS-03)
- **Tasks:** T1.09; T1.10 (invitations take the same mechanism)

## Context

Thirty wrong passwords in a row were all answered at once (audit S1, probe R8). C-32 asks for
throttling state in shared storage, so the limits hold however many web servers run. The
forgot-password and resend forms send email on request and can be used to flood an inbox.

## Decision

1. **Counters are rows** (`throttles`: key, attempts, window start, locked until, updated). The
   key is a rule name and the SHA-256 of the subject (an email or an IP address), so neither is
   stored. A nightly job removes counters untouched for a day.
2. **A rule** has a limit within a window. Reaching the limit locks the subject out for the rule's
   first lock; each further attempt doubles it, up to the rule's maximum. Attempts refused while
   locked are not counted, so a lockout cannot be stretched by hammering it.
3. **The limits** (security configuration; merging approves them):

   | Rule | Counts | Limit | Lock |
   |---|---|---|---|
   | Sign-in, per account | wrong passwords | 5 in 24 hours (15 minutes until C-106, see the addendum) | 1 minute, doubling to 1 hour |
   | Sign-in, per address | wrong passwords | 20 in 15 minutes | 1 minute, doubling to 1 hour |
   | Reset email, per account | requests | 3 an hour | 1 hour |
   | Reset email, per address | requests | 10 an hour | 1 hour |
   | Confirmation email, per account | resend requests | 3 an hour | 1 hour |
   | Links, per address | links that did not work | 10 in 15 minutes | 1 minute, doubling to 1 hour |

4. **Replies reveal nothing**: a locked sign-in answers 429 with a Retry-After header and the same
   sentence whether or not the account exists (unknown emails are counted too); a throttled reset
   request shows the usual "check your email" page and sends nothing.
5. A good sign-in clears the account's counter but not the address's, so one success from an
   attacker's own account does not wipe the guesses made at others.
6. The client's address is what uvicorn reports; deployed it trusts the platform proxy's
   X-Forwarded-For (`--proxy-headers`), which the image already sets.

## Alternatives considered

- Counters in memory: each server would count separately and a restart would forget them.
- Permanent account lockout until an operator unlocks it: anyone could lock any customer out.
- CAPTCHA after a few failures: a third-party dependency and friction for shop staff on shared
  tablets; time-based locks meet SAAS-A-03.

## Consequences

- A locked person can still reset their password; the reset page and email are throttled
  separately. Finishing the reset ends the lock (C-106).
- Shops whose staff share one network address share the per-address count; 20 wrong passwords in
  15 minutes is far above normal use.
- Invitations (T1.10) count with the same mechanism.
- Built in T1.09 with migration `60bee21fefbd`.

## Addendum, 2026-12-20: tries are counted before the secret is checked, and for a day

Three weaknesses found while designing another throttled secret, all fixed here:

1. **Guesses sent at once slipped past the lock.** The check read the counter, the password was
   hashed, and only then was the try counted, with no lock on the row. On PostgreSQL 16, 20 wrong
   guesses sent together were all checked and about a quarter of them counted. Now `attempt()`
   locks the counters, checks them and counts the try in one short transaction before the secret
   is looked at. A right one is taken back with `forgive()`, or the count dropped with `clear()`.
   It also covers reset and confirmation emails and uploads, whose counts had the same gap.
2. **The password form in Settings counted nothing.** It now shares the sign-in form's count for
   the account.
3. **The lock never reached its maximum.** With a 15-minute window the count started over before a
   lock passed 8 minutes, which left 760 tries a day. The owner approved a 24-hour window for
   `LOGIN_ACCOUNT`, `MFA_ACCOUNT` and `DELETE_ACCOUNT` (PD-97, C-106): 33 tries a day, and locks
   that reach 1 hour.

Alternatives not taken: holding the row locked while the password is hashed (each guess would keep
a database connection waiting, ADR-0105); counting only wrong tries, atomically (a burst is still
checked before it is counted).

What changes:

- A second try sent while the last allowed one is still being checked is refused, even if both
  are right. It works again a moment later.
- Every request takes its counters in the same order, the account and then the address, when it
  counts and when it clears or forgives. In the other order Postgres reported deadlocks.
- Links and invitations keep `locked_for()` and `hit()`: a link's token cannot be guessed. `hit()`
  counts under the same lock, so no try goes uncounted.
- Someone who knows an email address can keep its account locked, as before, but the lock can now
  last up to 1 hour after they stop. Finishing a password reset ends it at once. A reset does not
  touch the two-step count: reaching that form takes the password.
- Counts per address keep 15 minutes, so their locks still stop at about 8 minutes: over a day, the
  people who share one address would add up.
- The nightly job must keep a counter at least as long as the longest window (`KEEP_FOR`, one day;
  a test holds it).
