# ADR-0113: A business follows one Stripe subscription, and has one Checkout page open

- **Status:** Proposed
- **Decision ID:** none (implements SAAS-B-04, SAAS-B-08, AC-SAAS-06; follows ADR-0090, ADR-0091)
- **Tasks:** none (a fix found in the review of RD-1's screens)

## Context

Checkout refuses a business that already has a live subscription (`has_live_subscription()`), but a
business could still end up with two:

- Stripe keeps a Checkout page payable for 24 hours, and Vontry learns of a subscription only from
  the webhook. Two pages opened before either is paid could both be paid.
- With two subscriptions, `customer.subscription.*` and `checkout.session.completed` events were
  applied whichever subscription they named. The end of the older one made a paying business
  read-only. Only invoice events were told apart.
- Nothing told anyone that a business was paying twice.

Checkout without a known customer makes a new one at Stripe, so the two subscriptions usually have
different customers: the Owner's portal shows only one, and a list by customer finds only one.
Stripe does not promise the order of events, and says not to order them by `created`.

## Decision

1. **One subscription is followed**, `tenants.stripe_subscription_id`. While it is live, an event
   about another one changes nothing on the business.
2. **Another subscription's event only says that something happened to it.** Vontry then asks Stripe
   what it is now (SAAS-B-04), so the order of events does not matter. The same is done for an event
   older than the last one applied, when the business has no live subscription: a new subscription
   whose event came late is taken, and a dead one's brings nothing back. If Stripe cannot answer, the
   webhook fails and Stripe sends the event again.
3. **One that can still charge is raised as `second_subscription`**: critical, financial (hidden from
   a role without `inventory.view_costs`), "Contact support". It counts in the founders' integrity
   figures, so they are emailed (ADR-0095). It clears once Stripe says that subscription is over. What
   to do about it: [RUNBOOKS §8](../RUNBOOKS.md#8-a-business-has-a-second-stripe-subscription).
4. **When the followed one ends, a live second one is followed instead**, dismissed exception or not,
   recorded as `billing.subscription_followed`. Whichever of the two is cancelled, the business that
   still pays keeps working.
5. **One Checkout page is open at a time.** The last one begun is kept in
   `tenants.stripe_checkout_session_id`, and expired before another is opened. If it was completed
   already, the Owner goes to the page Stripe sends payers to, and nothing more is sold. If it cannot
   be closed, the answer is a 503 and no second page opens.
6. **A business's checkouts and Stripe events are taken one at a time** (`lock_business()`): a lock on
   its row that does not hold up sales or stock (`FOR NO KEY UPDATE`).
7. **Deleting a business cancels every subscription known**, not only the followed one.
8. **A subscription that has not begun changes nothing** (C-123). An event that says `incomplete`, one
   that says a subscription never followed is over, and an invoice of a subscription not followed are
   all ignored. A Checkout page completed while its payment is still on its way (`payment_status:
   unpaid`, a bank debit) records the customer only: the subscription's own events say when it begins.

## Alternatives considered

- **Stripe's setting "limit customers to one subscription"** (Checkout and Payment Links settings).
  Not used, and it should stay off. When Checkout names no customer it recognises people by email, so
  an Owner's second business could not subscribe. Nor does it count a `trialing` subscription, which
  is what paying during Vontry's trial makes. Source: Stripe's page on
  [limiting subscriptions](https://docs.stripe.com/payments/checkout/limit-subscriptions), read
  2026-12-25; not tried on an account.
- **Listing a business's open pages at Stripe instead of storing the last one.** The list filters by
  customer, which a business does not have before its first subscription, or by the customer's
  details, and one Owner's two businesses share an email address.
- **Creating the Stripe customer before Checkout.** Both subscriptions would then share a portal, but
  the plan and settings pages offer the portal to anyone with a customer, and two pages could still be
  paid.
- **An idempotency key per business on the page's creation.** Two clicks would share one page, but a
  second plan, or the same one the next day, would need another key, and with it a second open page.
- **A shorter life for the page** (Stripe's minimum is 30 minutes). It narrows the gap and leaves it.
- **A table of every subscription seen, with its last payload.** It would answer without asking
  Stripe, at the price of a second copy of Stripe's state for something that should not happen.
- **Cancelling and refunding the second one automatically.** Money moves only by a person's hand
  (C-83).

## Consequences

- Built, with tests in `tests/test_billing.py`; the lock itself is tested on Postgres only.
- Additive migration `e7a3c1f5b9d2`: the column, and `second_subscription` among the exception types.
- A webhook now calls Stripe when an event names another subscription, and only then. Checkout makes
  two more calls when an earlier page is known.
- Expiring a page whose card was declined also ends its `incomplete` subscription at Stripe, sooner
  than the 23 hours it had. It gave no access, so nothing changes on the business.
- An event about a subscription first heard of once it is over makes older ones stale, so that a late
  `active` is checked with Stripe before it opens anything.
- Still possible, and then shown rather than silent: a subscription made by hand in Stripe's
  dashboard, and two pages opened before this was deployed.
- A person who clicks twice may land on the page the second click closed; Stripe says it expired, and
  choosing the plan again opens a new one.
