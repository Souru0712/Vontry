# Runbooks

The founder-operator's procedures (SECURITY_AND_RELEASE_CHECKLIST §4, written at T4.17). Each
says what it touches and where the product already does the work. Commands run inside the
deployed web container: `python -m app.cli <command>`. Never paste a secret, token or customer
detail into the execution log, an issue or a chat: record the date and what was done.

One procedure is incomplete until a task lands, and says so: restoring from a backup needs the
production host (T4.09, deferred under C-56).

## 1. Restore from a backup

**Not yet runnable:** the host, its point-in-time recovery and the object store are chosen at
T4.09. This is the procedure the restore drill (gate R-07) fills in with the host's commands.

1. Stop the scheduler service, then scale the web service to zero, so nothing writes meanwhile.
2. Restore the database to a **new** instance at the chosen moment. Never restore over the live
   database: it is the evidence of what went wrong.
3. Restore the files (invoice photos, export files) from the bucket's versions at the same moment.
4. Point `DATABASE_URL` (and the storage settings) at the restored copies, run
   `python -m app.cli migrate`, start the web service, check `/readyz`, then start the scheduler.
5. What comes back by itself: POS orders after the restore point, because ingestion re-reads from
   its restored cursor (ADR-0079, ADR-0082). What does not: anything people entered after it
   (counts, deliveries, waste, hand-entered sales), and Stripe changes after it. Run
   `python -m app.cli billing --tenant <id>` for each business whose plan changed in the gap and
   resend those events from Stripe's dashboard; tell the affected businesses what to re-enter.
6. The next nightly verification must raise no `balance_drift` (runbook 5).
7. Record it in `docs/EXECUTION-LOG.md`: the moment restored to, how long it took, what was lost.

## 2. Rotate a secret

Set the new value in the host's environment, restart the web and scheduler services, then revoke
the old value where it was issued. Each secret, and what changing it does:

| Setting | Where the new value comes from | What changing it does |
|---|---|---|
| `SECRET_KEY` | `python -c "import secrets; print(secrets.token_hex(32))"` | Signs the session cookie: everyone is signed out and signs in again. Nothing else is lost |
| `ENCRYPTION_KEY` | `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` | A key ring (C-75, ADR-0102): set `ENCRYPTION_KEY=<new>,<old>` and restart; run `python -m app.cli rotate-encryption`, which re-encrypts every POS token and two-step secret under the new key (all or nothing, safe to repeat); then set `ENCRYPTION_KEY=<new>` and restart. Removing a key before the command has run leaves what it encrypted unreadable: the command says which row and changes nothing |
| `STRIPE_SECRET_KEY` | Stripe dashboard, Developers → API keys → roll the key | None, once the new key is set before the old one expires |
| `STRIPE_WEBHOOK_SECRET` | Stripe dashboard, the endpoint → roll its signing secret | Events signed with the old secret are refused until it is set; Stripe retries them |
| `SQUARE_APP_SECRET` | Square Developer Dashboard, the app's OAuth page | Token refreshes fail until it is set |
| `SQUARE_WEBHOOK_SIGNATURE_KEY` | Square Developer Dashboard, the webhook subscription | Events signed with the old key are refused; Square retries, and the hourly re-read recovers any gap (ADR-0082) |
| `SMTP_PASSWORD` | Resend, a new API key; delete the old one after the restart | Email fails between the old key's deletion and the restart |
| `RESEND_WEBHOOK_SECRET` | Resend, the webhook endpoint | Bounce events are refused until it is set |
| `ANTHROPIC_API_KEY` | Anthropic console, a new key; delete the old one | An invoice read in between fails and waits to be read again or entered by hand |
| Database password | The host's database settings | Both services fail to connect until `DATABASE_URL` is updated |

Record the date and the setting (never the value) in the execution log.

## 3. Revoke a POS connection

- **The business does it:** an Owner or Administrator (`pos.manage`) opens Connection
  (`/app/connection`) → Disconnect. It revokes the token at Square, stops ingestion and keeps the
  history (`disconnect()`, ADR-0076).
- **The merchant does it at Square** (Square Dashboard → apps): Square's revocation webhook marks
  the connection revoked, opens a critical `sync_failure` and emails the Owners
  (`revoked_by_provider()`).
- **Deleting the business** revokes it too (ADR-0093).
- **The founder cannot revoke one:** support access is read-only. If a business's tokens may be
  exposed and its Owner cannot act, ask the merchant to revoke the app in Square's dashboard;
  if the database and `ENCRYPTION_KEY` both leaked, every token is exposed: treat it as an
  incident, rotate `ENCRYPTION_KEY` (runbook 2), and have every business disconnect and connect
  again, which revokes the old tokens at Square.

## 4. Re-run a failed job

- Jobs retry by themselves with backoff (ADR-0044); one that exhausts its attempts is `dead`.
  It opens an exception for the business, and the founders are emailed hourly
  (`app/founder_alerts.py`).
- Find the cause first: `/founder` → the business → Recent jobs shows each job's tries and its
  last error. Fix what it names (a revoked connection, a missing key, a defect).
- Then **Run again** on that job (`/founder/tenants/<id>/jobs/<job>/retry`). It is written to the
  business's history. Handlers are safe to repeat.
- POS reads also recover on their own: the hourly two-hour re-read and the daily reconciliation
  (ADR-0082); a business can press Sync now.

### Find what failed from a reference

The page "Something went wrong." shows a reference such as `7F3A-91C2`: the first eight characters of
the request's id. Search the web logs for a `request_id` that starts with them, in lower case and
without the hyphen (`7f3a91c2`). That line gives the time, the address and the status 500. The
traceback is the entry "Exception in ASGI application" right after it, at the same second: it carries
the process's id, not the request's.

## 5. Respond to `balance_drift`

The nightly verification (`app/ledger/verify.py`, ADR-0045) found an item at a location whose
balance, sum of movements and sum of daily totals disagree. It changed nothing (DR-03). The
business sees a critical exception with the three figures; the founders are emailed.

1. Read the three figures on the exception.
2. **Balance = movements, daily totals differ:** stock is right; reports over those days are
   not. Rebuild that location's daily totals from its movements, in the web container:

   ```
   python -c "from app.access import OrgContext; from app.db import SessionLocal; from app.ledger.daily import rebuild; db = SessionLocal(); print(rebuild(db, OrgContext.system(TENANT_ID), [LOCATION_ID])); db.commit()"
   ```

   The next night's verification resolves the exception.
3. **Balance differs from the movements:** a defect in a write path, since only the posting
   service writes either. Do not post an adjustment to hide it: that moves both figures. Find the
   movement or write that diverged (the item's history page; the logs by `request_id`), fix the
   code with a test, and rebuild the balance from the movements as part of that fix. No tool
   rebuilds a balance today (ADR-0045 §4: support rebuilds it deliberately).
4. Tell the business what was wrong and what changed in its figures.

## 6. Handle a data-deletion request

- **A whole business:** only an Owner deletes it, in the app: Settings → Delete the business
  (`/app/settings/deletion`), password again. Every Owner is emailed and can cancel for 7 days;
  then the job cancels Stripe, revokes the POS connection and erases every row and file
  (ADR-0093). If the request arrives by email, answer with that page. If the Owner cannot sign
  in: a password reset, or `python -m app.cli reset-mfa --email <address>` once you have
  confirmed it is them by replying to their account's own address. The founder never deletes on
  their behalf.
- **A business that stopped paying** is deleted by the retention sweep 90 days after it became
  read-only, with the same 7-day notice (PD-59).
- **A person's own data** (the privacy page's "Your rights"): a member is removed by their
  business (Team → Remove from team), which revokes their membership and sessions; what the
  business recorded is the business's to decide. Their own account is erased with
  `python -m app.cli forget-person --email <address>` (C-78, ADR-0104), once you have confirmed
  the request by replying to that address. It refuses while they still belong to a business:
  ask that business to remove them first. It erases the address, password, two-step sign-in,
  sessions, links, the address in the log of sent email and any suppression of it; screens then
  name them "A former member", and each business they belonged to records it in its history.
  Answer within the time the person's state's law sets, and record the date (not the address)
  in the execution log.

## 7. Contract notices and deadlines

The Terms of Service and Privacy Policy (C-82, C-83, C-84; the periods are `LEGAL` in
`app/web/marketing.py`) promise notices before some changes and answers within set times. None
applies until the pages are published and a business has signed up. "Owners" means every active
Owner of each business affected (`members()`); send from the support address, keep the email, and
record the date and what was sent (never an address) in the execution log.

**You are reminded.** Any Claude Code session in this repository names the notice, who gets it and
its deadline as soon as a change below comes up (CLAUDE.md, "Contract notices"). For something that
arrives by email, add its deadline to your calendar the day it arrives, and tell the session the
date it arrived: it works out the deadline and reminds you.

### Before you change something: send the notice first

| You are about to | Send | To | At least | Then | Terms |
|---|---|---|---|---|---|
| Change a plan's price for existing subscribers | The new price and the date of the first renewal it applies to | Owners of subscribed businesses on that plan | 30 days before that date | The new price applies from the first renewal after the 30 days | §6.5 |
| Make a material change to the Terms or the Privacy Policy | What changes and the date it takes effect; update `LEGAL.updated` | All Owners | 30 days before it takes effect (sooner only for a change the law or a security risk forces, as soon as you can) | A business that does not accept it may cancel (§7.1), no refund (C-83) | §19, Privacy "Changes" |
| Remove a feature that is a material part of a plan | What goes, when, and what replaces it | Owners on that plan | 30 days before | Export can never be removed | §3.3 |
| Add a sub-processor (a new outside service that handles business data) | Its name, purpose, data and place; add it to `SUBPROCESSORS` | All Owners | 15 days before it handles any data (sooner only to keep Vontry running or secure, then as soon as you can) | A business that objects may cancel | §9.5 |
| End the agreement with a business for no breach, or stop offering Vontry | The end date | That business's Owners (or all) | 30 days before | On the end date, refund the unused part of the paid period in Stripe (C-83) | §18.4, §7.2(a) |
| Suspend a business (non-payment apart, which the app handles) | Why, and what restores access | Its Owners | When you suspend | Restore access once the reason is resolved | §18.2 |
| Look inside a business to fix a security problem or a fault, without its request | What you looked at and why | Its Owners | Afterwards, unless the law forbids it | Support access asked for by the business is recorded by the app | §9.9(b) |

Sent by the app, nothing to do: the deletion notice before a read-only business is deleted
(§7.4, 7 days), and the email when Square is disconnected or refuses the connection, which gives
the date its copies are deleted (C-82, 30 days).

**Stripe's side of C-85, set once in its dashboard (test and live):** the Terms of Service URL in
the business's public details (Checkout requires the Terms box, and Stripe refuses a Checkout
session until the URL is set: subscribing fails without it); receipts for successful payments;
emails before an upcoming renewal. Each acceptance shows in the business's history ("Terms and
policies") and on the Checkout session in Stripe, which is the evidence to give in a card dispute.

### When something arrives: the clock starts

| What arrives | Deadline | What to do | Terms |
|---|---|---|---|
| You learn that business data was accessed or taken without authorization | **Notify each affected business's Owners within 72 hours of becoming aware** | Write down the time you became aware. Tell them what you know and what you are doing, then keep them updated; call the attorney about notices to people and authorities | §9.8, Privacy "Security" |
| A privacy request (what we hold, a copy, a correction, a deletion) | Answer within 45 days; within those 45 days you may say you need up to 45 more, and why | Confirm it is them by replying to the account's own address. A member asking about a business's records: pass it to that business and tell the person. Account erasure: §6 above | Privacy "Your rights" |
| An appeal of a declined privacy request | Answer within 45 days | | Privacy "Your rights" |
| A question about a charge, within 60 days of it | Answer promptly; correct any mistake | A wrong charge is refunded in Stripe | §6.6 |
| Written notice that Vontry is in breach of the Terms | 15 days to fix it, or the business may end the agreement | Reply in writing with what you are doing | §18.3 |
| A written complaint before a court case | 30 days of good-faith talks before either side may sue | Record the date received; call the attorney | §20.2 |
| A court or government demand for business data | Before disclosing anything | Try to redirect it to the business, tell the business unless the law forbids it, disclose only what is required; call the attorney | §9.10 |

A notice of breach or of a legal claim must also come by post to the address in §21.1: check it.

## 8. Bring a business in

A business starts with a consultation and signs up from a link of yours (C-127, ADR-0115).

1. It writes to the support address, from the site's "Book a consultation". Agree a time, then its plan.
2. `/founder` → Sign-ups: its email address and the plan, then **Make the link**. Copy the link at once: it
   is shown only then. Send it from your own email. It works once, for seven days.
3. It signs up with that address, and its free trial begins. A lost or expired link: make another for the
   same address; an earlier one stops working. Sent to the wrong person: **Withdraw**.
4. Your own first account has no console to make its link. On the server, run
   `python -m app.cli signup-link --email <your address> --plan complete` and open the link; then turn on
   two-step sign-in and set `FOUNDER_EMAILS` (NEEDS-YOU 3b).
