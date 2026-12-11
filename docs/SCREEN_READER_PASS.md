# The screen-reader pass (after launch, C-91)

Work for after launch (C-91, 2026-12-11): T4.13 was completed without this pass, and gate R-13
([GATE_REVIEWS](roadmap/GATE_REVIEWS.md)) carries its absence as a deviation the owner accepted.
The pass is the four Employee workflows done on a phone with its screen reader on (UX-01). Everything a machine can check already passes: axe on every page, the
page audit, the keyboard-only pass (2026-12-02) and the names Chromium gives a screen reader
(2026-12-06). What is left needs a person: hearing each page read aloud and moving through it by
touch.

About 45 minutes. One phone with one screen reader is enough: VoiceOver on an iPhone or TalkBack
on Android.

---

## 1. Set up the phone (once)

1. Set a shortcut first, so you can turn the reader off at any moment:
   - **iPhone:** Settings → Accessibility → Accessibility Shortcut → VoiceOver. A triple-click of
     the side button then turns it on or off.
   - **Android:** Settings → Accessibility → TalkBack → turn on the TalkBack shortcut. Holding
     both volume keys for three seconds then turns it on or off.
2. Spend five minutes in the phone's own practice: VoiceOver Practice (Settings → Accessibility →
   VoiceOver) or TalkBack's tutorial (in TalkBack's settings).

| To | VoiceOver | TalkBack |
|---|---|---|
| Move to the next or previous thing | Swipe right or left with one finger | Same |
| Press what is selected | Double-tap anywhere | Same |
| Scroll | Three-finger swipe up or down | Two-finger swipe up or down |
| Jump between headings | Twist two fingers on the screen (the rotor) until it says "Headings", then swipe down or up | Choose Headings in the reading controls (see the tutorial), then swipe down or up |
| Type in a field | Double-tap the field, then type | Same |
| Hear the page from the top | Two-finger swipe up | "Read from top" in the TalkBack menu |

## 2. Open the demo on the phone

The demo serves only this computer, so the phone reaches it through your ngrok tunnel. A
sign-in, every page and a form posted through a tunnel's https address were checked on
2026-12-11.

1. In PowerShell, from the repository, start the demo and leave it running (about four minutes
   the first time each day):

   ```powershell
   uv run python scripts/demo.py
   ```

   To undo what was clicked in an earlier session, add `--fresh`.
2. In a second PowerShell window:

   ```powershell
   ngrok http 8000
   ```

   Copy the `https://…` address on its "Forwarding" line. Nothing else changes: the demo keeps
   its own settings, and the tunnel only carries the pages.
3. On the phone, with the screen reader **off**, open that address followed by `/login` in
   Safari or Chrome. ngrok's free plan shows a warning page first: tap **Visit Site**.
4. Sign in as **theo@juniper.example**, password `rosewood-demo` (Juniper Café's Employee). On
   Today, pick Theo under **Who's working?** and press **That's me**.
5. Turn the screen reader **on**.

While the tunnel runs, anyone with its address can reach the demo. It holds two made-up cafés
behind a published password, with email, payments and Square off. Stop ngrok (Ctrl+C) when you
finish.

## 3. What to listen for on every page

- **Fields** say what they are and for what: "Butter Counted", not "text field".
- **Buttons** say what they do and for which row ("Save count: Butter"); no two buttons near each
  other sound the same.
- **After saving**, the result is read out without you moving to it: a status, or an alert when
  something is refused.
- **Headings** let you jump to each part of the page with the rotor or reading controls.
- **Nothing is said only by colour**, and nothing traps you: you can always swipe on to the next
  thing and back.
- The first thing on each page is **Skip to content**.

Write down anything silent, unclear, wrong or hard to reach: the page, what you did, what you
heard. A short note is enough.

## 4. The four workflows

### A. Log waste (as Theo)

1. On Today, swipe to **Log waste** and double-tap.
2. Use the **Jump to** links near the top to reach the items.
3. Choose an item, enter a quantity of 2, choose a reason, and save.
4. Listen for: the quantity and unit fields naming themselves; the reasons read as a group with
   each choice; the confirmation read out by itself.

### B. Count stock (as Theo)

1. Back on Today, swipe to **Count** and double-tap.
2. Under **Start a count**, choose one area (Dairy, for example) and press **Start counting**.
3. Enter what is on the shelf for two items, saving each line, then post the count.
4. Listen for: each field naming its item ("Butter Counted", "Butter Unit"); each button naming
   its item; the result of posting read out.

### C. Receive a delivery (as Theo)

1. Back on Today, swipe to **Receive a delivery** and double-tap.
2. Start a delivery from one supplier and add a line: an item, then the quantity invoiced, the
   quantity that arrived and the quantity kept.
3. Once, on purpose: keep fewer than arrived (for example invoiced 4, arrived 4, kept 3) and save
   **without** a reason. The refusal should be read out as an alert, and everything you typed
   should still be there. Add the reason and save.
4. Post the delivery.
5. Listen for: each field naming what it is; the refusal read out with what to fix; the posted
   result read out.

### D. Correct a day's sales (as Lena, the Owner)

1. Sign out, then sign in as **lena@juniper.example** (same password).
2. Open **Sales** → **Daily sales** on a day already saved (Juniper is closed on Sundays: pick
   another day).
3. Change how many of one size sold; it asks for a reason. Give one and save.
4. Listen for: each field naming its product and size; the reason field; the saved message read
   out.

## 5. Results

Phone, system and reader (for example "iPhone 15, iOS 18, VoiceOver"): ______________________

| Workflow | Done? | What was wrong (page, what you did, what you heard) |
|---|---|---|
| A. Log waste | | |
| B. Count stock | | |
| C. Receive a delivery | | |
| D. Correct a day's sales | | |
| Anything else | | |

## 6. When you're done

Paste the table, or your notes, into the chat. Each problem is fixed and checked again in the
browser, as in the earlier passes; one that only the phone shows may need you to listen once
more. When nothing is left:
- gate R-13's deviation is closed in GATE_REVIEWS with your results;
- NEEDS-YOU §3c is ticked;
- an execution-log entry records the pass, under the task ID it is given when it is scheduled.

T4.13 is already completed (C-91), and the frontend track (FE-2) no longer waits for this pass.
