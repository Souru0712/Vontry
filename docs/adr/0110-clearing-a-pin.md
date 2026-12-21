# ADR-0110: Clearing a member's PIN

- **Status:** Accepted, 2026-12-21 (owner: "Approve ADR-0110"). It implements C-111 and part of
  C-112, which the owner approved the same day (option A, on condition that the permission and the
  role rule hold on the server). Completed the same day from the rest of the RD-6b handoff's
  section 3, changing no decision: a refused clear writes no history; no Clear for a member without
  a PIN; the list never reads a hash; a test that a cleared member cannot be picked
- **Decision ID:** none (implements C-101 (3), C-107 and C-111)
- **Tasks:** T4B.04, release 1, with the PIN in Settings ([ADR-0109](0109-shared-device-pin.md))

## Context

C-101 lets a Manager clear, never set or see, another member's PIN, through a new permission
`pin.reset`, for anyone not above their own role. It left the place open: the Team page needs
`team.manage`, which a Manager does not hold, and it shows email addresses and invitations. C-111
puts clearing on a page of its own in the business half of Settings and asks that the permission
and the role rule are enforced on the server, not only by hiding the page or the button.

What the code has today: no role order. `app/transform/team.py` guards Owners only
(`check_grant()`, `check_change()`); the Team routes all take `team.manage`. ADR-0109 keeps the PIN
on the membership as `pin_hash_enc`, read and written only by `app/pins.py`, and says a reset ends
the member's picks on every device and clears their wrong tries.

## Decision

### The permission and the rule

1. **`pin.reset`**, C-101's name, joins `app/access/permissions.py`, held by the Manager preset and
   so by Administrator and Owner. Employee and Read only do not hold it. The design handoff suggested
   `pin.clear`; renaming it would amend C-101 for a word, so it keeps C-101's.
2. **The role rule is pure**, in `app/transform/team.py`: Owner above Administrator above Manager
   above Employee and Read only. A member may clear the PIN of someone at or below their own role;
   an Owner's PIN needs `owner.manage`. A role the rule does not rank is refused, so a new role
   (T4B.04's presets) must be placed in it before anyone can clear its PIN or it can clear one.
3. **The service checks both.** `clear_pin(db, org, actor, membership)` in `app/pins.py` checks
   the permission and the rule itself, for the member the request names, under the membership
   row's lock, before it changes anything.
   It is the same lock a save takes (C-112, ADR-0109 (8)), so a clear never lands between a save's
   check and its write.
   The routes check them too, and the page shows Clear only where the rule allows, but neither is
   the guard: a POST sent directly is refused by the service.

### The routes

| Route | What it does |
|---|---|
| `GET /app/settings/pins` | The list: each active member's name (`member_names()`), role, and whether a PIN is set (yes or no, from `app/pins.py`). Nothing else: never a hash, PIN, digits, wrong-try count or lock. Clear appears only where the rule allows and a PIN is set: none on a protected row or for a member with no PIN |
| `GET /app/settings/pins/{membership_id}/clear` | The confirm page (C-107): whose PIN, and what clearing does (they cannot be picked on a shared device until they set a new one; their picks on every device end). Writes nothing |
| `POST /app/settings/pins/{membership_id}/clear` | Clears it through `clear_pin()`, then returns to the list with "PIN cleared. <name> sets a new one in their own Settings before they can be picked." |

4. Each route takes `org: OrgContext = Depends(require_permission("pin.reset"))`; the POST also
   depends on `require_writable` and carries `{{ csrf_field(request) }}`. A membership is found
   through the scoped layer (`get_scoped`), so another business's is a 404; one the rule refuses is
   a 403, the same on the GET and the POST. The two routes with an identifier gain their cases in
   `tests/test_isolation.py`. None needs `require_verified`: nothing costs AI or leaves Vontry.
5. **Clearing**, in one transaction: `pin_hash_enc` set to null; the `pin` throttle subject cleared
   (`clear()`, C-102 (3)); the member's picks ended on every device (the `sessions` columns,
   ADR-0109 (5)); `record_audit()` under `team`, naming the member and who cleared it, never a PIN
   (ADR-0109 (14)). Clearing a PIN that is not set changes nothing and records nothing, and a
   refused clear changes nothing and writes no history event.
6. **A shared device cannot clear.** Its Employee account does not hold `pin.reset`, and the person
   picked never lends their permissions (ADR-0073). So these routes are not among the routes an
   Employee account reaches (ADR-0109 (7)).

## Alternatives considered

- **The Team page opened to Managers:** they would see email addresses and invitations (C-111).
- **Clearing on the shared device:** the device keeps its Employee permissions (ADR-0073).
- **The check in the route alone, or a hidden button:** refused by C-111's condition; a route
  that forgot it would be a bypass nobody sees.
- **Renaming the key to `pin.clear`:** a change to an owner decision (C-101) for a word.

## Consequences

- Managers gain a page in Settings; the Settings hub (sheet 7.1, RD-7) shows it to `pin.reset`.
- A role order now exists in `app/transform/team.py`. Only clearing a PIN uses it.
- **Tests to add:** a Manager clears an Employee's and a Manager's PIN; an Administrator's and an
  Owner's are refused to a Manager; an Owner's is refused to an Administrator and allowed to an
  Owner; an Employee account gets 403 on all three routes; another business's membership is 404;
  a Manager posting directly to clear an Owner's PIN is refused, with nothing changed and no
  history event; after a clear the member cannot be picked, their wrong-try count is zero, their
  lock is gone and their picks have ended; the history row; the list shows no PIN, tries or lock; a read-only business
  is refused; an unranked role is refused.
- Not built. It ships with T4B.04's first release, beside setting a PIN in Settings.
