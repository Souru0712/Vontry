# The customer demo: a step-by-step guide

Two Brooklyn cafés with eight weeks of history, one on each plan, running entirely on this
computer. Every number was produced by Vontry's own code: the seed (`app/demo_business.py`)
received each delivery, baked, recorded each day's sales, logged waste and counted stock through
the same services the screens use. Square is simulated (`app/providers/simulated.py`, ADR-0096),
so the demo never reaches a real Square account, whatever keys `.env` holds.

| Café | Plan | Who it is for |
|---|---|---|
| **Juniper Café** | Vontry Standalone | A café with no POS, or one Vontry does not connect to: each day's sales are entered by hand (or imported from a file) |
| **Rosewood Coffee** | Vontry Complete | A café on Square, with more than one location: Main Street's sales arrive from Square order by order (it connected within the last two weeks); Harbor Kiosk enters its sales by hand |

The idea under every screen, worth saying once at the start: **every change to stock has a
reason and a time** (a delivery, a sale, a bake, waste, a count). So the stock on hand is
something an owner can trust, the money behind each change is known, and anything that looks wrong
becomes a short list of things for a person to look at, instead of a surprise at month end.

---

## Before the meeting

1. Start the demo (about six minutes the first time each day, seconds after that). Build it after
   eight in the morning, so that day's deliveries and baking are in:

   ```powershell
   uv run python scripts/demo.py
   ```

   Where PowerShell cannot find `uv`, `.venv\Scripts\python.exe scripts/demo.py` does the same.

2. Open two browser windows side by side:
   - **Vontry:** http://localhost:8000/login
   - **The demo register** (a simulated Square register at Rosewood's Main Street):
     http://localhost:8001
3. Optionally, a phone on the same computer's browser in phone size, for the staff view.
4. To undo everything clicked in an earlier meeting, start it with `--fresh` (it builds again).
5. To show an invoice read from a photo, have a real one ready and try it once beforehand
   (Demo 1, step 4).

| Login | Café and role | What they see |
|---|---|---|
| `lena@juniper.example` | Juniper, Owner | everything, costs included |
| `theo@juniper.example` | Juniper, Employee | the Today screen, no money |
| `maya@rosewood.example` | Rosewood, Owner | both locations, Square, costs |
| `jordan@rosewood.example` | Rosewood, Manager | both locations |
| `sam@rosewood.example` | Rosewood, Employee at Main Street | the Today screen, no money |
| `alex@rosewood.example` | Rosewood, Employee at Harbor Kiosk | the Today screen, no money |

Every password is `rosewood-demo`. Email, Stripe and Sentry are off and the demo has its own
database (`var/demo.db`), so nothing reaches a real customer, card or inbox.

---

## Demo 1 — Juniper Café (Standalone): a café without a POS

Log in as **lena@juniper.example**. Juniper is one café that bakes its own cookies and muffins,
brews cold brew, buys from five suppliers and closes on Sundays.

### 1. The dashboard: one screen instead of a walk round the shelves
- **Do:** look at the page that opens (Inventory).
- **What it does:** *Needs attention* lists what a person should look at, worst first, each with
  the money at stake and the one thing to do about it (reorder, sell first, review a count). The
  tiles show the week's stock value, waste, deliveries and count differences; the stock table
  shows each item's quantity, how many days it will last and what to order.
- **Why it helps:** the owner starts the day knowing what is low, what will go off and what
  looks wrong, in a minute, without opening a spreadsheet or counting first. Nothing is hidden
  in a report nobody reads: each item stays on the list until its cause is fixed or someone
  dismisses it with a reason.

### 2. Daily sales: two minutes at close
- **Do:** **Sales** → *Daily sales*. It opens on the last day entered. Choose *Another day* → today
  (Juniper is closed on Sundays: on a Sunday, show this at Rosewood's Harbor Kiosk instead), type
  how many of each size sold, and *Save the day*. Then open **Inventory**: the milk, espresso,
  cups and lids those drinks use have already gone down.
- **What it does:** every size has a recipe, so a day's totals take exactly what they used out of
  stock. A saved day changed later needs a reason, which is kept. A day the café did not open
  is marked with *Mark closed* and its reason, so it never counts as missing (Thanksgiving is).
- **Why it helps:** the owner never subtracts ingredients by hand. The totals the till already
  prints at close are all it takes to keep stock right. **Import** takes a CSV from any card
  terminal or delivery platform instead of typing.

### 3. Waste: where the money actually goes
- **Do:** **Waste** → pick a product (a dropped latte) or an item (two croissants), the quantity
  and the reason, and save. Then *Waste log and report* → by reason, item, product and person.
- **What it does:** a wasted product takes its recipe's ingredients out of stock; each entry keeps
  its reason, its person and its cost when it happened. Whoever logged it can undo it for 30
  minutes; after that a Manager or Owner voids it, with a reason.
- **Why it helps:** "we throw out a lot of pastries" becomes a dollar figure by item and reason
  (the report shows how much is end-of-day muffins): a number the owner can bake less against.
  Staff record waste on their phones in seconds, so it actually gets recorded.

### 4. Receiving a delivery: pay for what arrived
- **Do:** **Deliveries** → From *Hudson Valley Dairy* → *Start a delivery*. Choose *Whole milk*,
  type *Invoiced* 8 and *Arrived* 6, a price and a best-before date, *Add the line*, then *Post the
  delivery*. The line now reads *short 2 gal*.
- **What it does:** the six gallons that arrived go into stock at their price, which becomes the
  item's cost, in a batch with its own date; the two that did not are recorded against the invoice
  and wait in Exceptions. A posted line is corrected by a reversal, never edited.
- **From a photo instead:** **Receiving** → *Photos or PDF* (every page, in order) → *Upload and
  read*. Vontry drafts each line: which item it is, or a new item to add, how much was invoiced,
  its price and its date. The owner corrects what *Arrived* and what was *Kept*, and nothing enters
  stock until *Receive ticked lines*. The page then lists the costs the delivery changed and the
  recipes they affect. It needs `ANTHROPIC_API_KEY` in `.env`, and costs a few cents a photo.
- **Why it helps:** the owner disputes a short delivery with the evidence in hand, costs follow
  what suppliers actually charge, every carton on the shelf knows its date, and a forty-line
  invoice is checked rather than typed.

### 5. Baking: what a muffin really costs
- **Do:** **Production** → *Blueberry muffins* → *Times the recipe*, what was *Made* if it differs,
  and *Record it*. Recent runs show each batch's code.
- **What it does:** the run takes flour, sugar, butter, eggs, milk and blueberries out of stock by
  the recipe, puts the muffins into a new dated batch with a label code, and sets their cost from
  the ingredients and the actual yield.
- **Why it helps:** the owner knows what a muffin costs to make today (and that a short batch
  costs more), and baked goods are sold oldest first, by date, like anything bought in.

### 6. Counting: shrinkage made visible, counting during service allowed
- **Do:** **Counts** → *Start a count* → one category (Dairy) → *Start counting*, type what is on
  the shelf, post it. Open an earlier full count to show differences with reasons.
- **What it does:** each line is compared with what stock should have been at the moment it was
  counted, so sales during the count do not spoil it; the difference is posted with its reason
  (spillage, unrecorded waste) and its cost. Big differences open a review.
- **Why it helps:** the owner sees how much milk is spilled or espresso over-poured, in dollars,
  and can count one shelf in five minutes instead of closing to count everything.

### 7. Reordering: an order in minutes, every number explained
- **Do:** **Reorder**. Change *Average use over* or *Cover after delivery* and *Recalculate*;
  *Download as CSV* to send to a supplier.
- **What it does:** for each supplier, soonest order first: what is on hand, what is used a day,
  what to order (rounded to the supplier's pack), the date to order by given their lead time and
  delivery days, and the arithmetic behind it. Nothing is ordered automatically.
- **Why it helps:** ordering stops depending on memory or on one person's feel for it: fewer
  runs out of oat milk, fewer cases of something that sits.

### 8. Expiring and Promotions: sell it before it is waste
- **Do:** **Expiring**, then **Promotions**.
- **The story:** Juniper baked eight dozen extra cookies for a party, and the order was cancelled
  that afternoon.
- **What it does:** Expiring lists every dated batch, sold soonest-date-first, and projects from
  the last four weeks of sales how many cookies will not sell before their date. Promotions
  suggests a markdown price and shows how it got there: what is on the shelf, the days left, what
  sells a day, and a floor that keeps a margin over cost. The owner sets the price and starts it,
  or is reminded tomorrow, or says no.
- **Why it helps:** cookies marked down today sell; cookies found after their date are thrown out.

### 9. Reports, value and health: month end without the spreadsheet
- **Do:** **Reports** (choose *Last 30 days*), then *Inventory value, now or on a past day*, then
  http://localhost:8000/app/health.
- **What it does:** every figure (waste, deliveries, count differences, cost of sales, price
  changes, margins, where sales came from) comes from the stock ledger at the cost recorded at the
  time, so today's prices never change last month; each table downloads as CSV. Inventory value
  is shown now or at the end of any past day. Health scores the stock out of 100 and says why.
- **Why it helps:** the bookkeeper gets month-end stock value and cost of sales without a count
  marathon, and the owner gets one number for "how are we doing" with its reasons.

### 10. The plan, the team, and the way up to Complete
- **Do:** **Settings** → *What it includes* (Vontry Standalone, one location), *Team*, *Open the
  history*, *Export your data*. Then, to show the way up:
  1. **Connect Square** on the dashboard.
  2. On http://localhost:8000/app/connection, under *Tracked by*, choose *Juniper Café* and save.
  3. **Settings** → *Locations* → *Where sales come from* → *Square* → *Preview*. Stop there, or
     press *Switch from* to do it.
- **What it does:** each person signs in as themselves with a role that decides what they see;
  every change to settings, team, recipes and connections is kept with who made it; the whole
  business downloads as CSVs any time. Connecting imports the Square catalog (offline, in the
  demo); the preview says which days change, that earlier days keep their sales, and that the plan
  becomes Vontry Complete from that date.
- **Why it helps:** staff record their own work without seeing margins, nothing changes without a
  name on it, the data is the owner's to take, and moving to Square later keeps every record.

### 11. The staff view
- **Do:** on the phone, log in as **theo@juniper.example**.
- **What it does:** the Today screen: five large buttons (receive a delivery, make a batch, log
  waste, expiring, count), *Who's working?* so a shared tablet records the right person, and what
  needs attention, with no money and no settings.
- **Why it helps:** the people closest to the shelf keep the records, on the phone in their pocket.

---

## Demo 2 — Rosewood Coffee (Complete): two locations, sales from Square

Log out, log in as **maya@rosewood.example**. Rosewood has Main Street (bakes, on Square) and
Harbor Kiosk (closed Mondays, sales entered by hand). Everything in Demo 1 is here too; this demo
shows what Complete adds.

### 1. Two locations on one screen
- **Do:** look at the dashboard; switch *Location* between All, Main Street and Harbor Kiosk.
- **What it does:** Main Street's line says when Square sales last arrived; Harbor Kiosk's says
  when sales were last entered. Items are defined once for the business, with each location's
  own reorder points, pars and storage areas.
- **Why it helps:** one owner runs both sites from one list, compares them, and never keeps two
  item lists in step.

### 2. Square connection: sales arrive on their own
- **Do:** the dashboard's *1 product not mapped* → *Product mapping* → *← Square connection*
  (or http://localhost:8000/app/connection).
- **What it does:** connected, access renewed automatically; the Square catalog imported (items,
  sizes, modifiers); a few thousand orders read, every one recorded as a sale; two refunds, which
  lower net sales and never put stock back; read health (failed reads, waiting events); which
  Square location each Vontry location tracks. Each closed day is checked against Square's own
  count of orders, and a re-read every hour picks up an order that arrived late.
- **Why it helps:** no one types sales at Main Street. Each order takes its recipe out of stock
  minutes after it is rung up, extra shots and vanilla included, so stock is right during the day,
  not just at close.

### 3. Product mapping: a new Square item in one click
- **Do:** *Product mapping*: every Square item is one of Rosewood's sizes. The *Cookie
  gift tin* was added in Square three days ago, sold a few times, and is not mapped: choose a size
  or *Make it one of my products*, and save.
- **What it does:** a mapped item's sales use that size's recipe; an unmapped one is flagged
  (never dropped) as soon as it sells. Changing a mapping can reprocess recent sales, after a
  preview.
- **Why it helps:** the menu can change in Square without breaking stock: Vontry says exactly
  what is new and what it is costing the counts until it is linked.

### 4. A sale, live, from the register
- **Do:** in the demo register, enter two *Latte · 16 oz* and *Charge*. Within a minute (Vontry
  reads every minute in the demo, every five in production), open **Inventory** → Main Street:
  milk, espresso, 16 oz cups and lids have gone down; the connection page counts one more order.
- **What it does:** the same path as a real Square sale: the order is read, recorded as a sale at
  Main Street, and its recipe leaves stock.
- **Why it helps:** this is the moment Complete is bought for: ring it up, and the stock takes
  care of itself.

### 5. Moving to Square kept the history
- **Do:** **Reports** → *Where the sales come from*; **Settings** → *Locations* → *Where sales
  come from* under Main Street.
- **What it does:** Main Street's sales were entered by hand until the Tuesday it connected Square,
  then come from Square; Harbor Kiosk is by hand throughout. The switch changed only days from its
  date; everything before stayed as it was.
- **Why it helps:** a café can start on Standalone and connect Square later without losing a day
  of history or double-counting the changeover.

### 6. A supplier raised a price
- **Do:** **Exceptions** → *Empire Coffee Roasters now charges +12.6% for Espresso beans*; then
  **Suppliers** → Empire Coffee Roasters; then **Products** → *Latte*.
- **What it does:** a price change of 10% or more is flagged when the delivery is posted; the item's
  cost follows the new price; recipes show each size's cost and margin at today's costs.
- **Why it helps:** the owner sees a price rise the day it lands, and what it does to the margin
  on every latte, before deciding whether to change a price or a supplier.

### 7. A delivery came short
- **Do:** **Exceptions** → *Avocados: short 6 each* gives the delivery's number; open that number
  under **Deliveries**.
- **What it does:** Greenmarket billed for six more avocados than arrived. Only what arrived went
  into stock, and the difference is an open exception until someone deals with it.
- **Why it helps:** credit is claimed with the record, and stock is never inflated by what was
  billed but not delivered.

### 8. A count found turkey missing
- **Do:** **Inventory** → under *Needs attention*, *Large count variance · Sliced turkey* →
  *Review the count*.
- **What it does:** Main Street's last full count found nearly a third less sliced turkey than the
  sales and deliveries say should be there. Everything else was close, so this is the one line
  that asks for a person.
- **Why it helps:** the owner asks about one thing, the week it happened, with its cost beside it,
  instead of finding a worse margin at month end and not knowing why.

### 9. Recipes change; the past does not
- **Do:** **Products** → *Latte* → *16 oz* → *Recipe*.
- **What it does:** version 2 (20 g of espresso instead of 18 g) has been in use for three weeks;
  each sale uses the version in effect when it happened, so editing a recipe never rewrites past
  figures. A *+* next to a cost means an ingredient has no cost yet (the Maple latte's
  sauce).
- **Why it helps:** the owner can tune a recipe freely, and last month's margins stay last
  month's.

### 10. The team and the staff phone
- **Do:** **Settings** → *Team*; then on the phone, log in as **sam@rosewood.example**.
- **What it does:** Jordan manages both locations; Sam works Main Street and lands on the Today
  screen for Main Street only, without costs; Alex works the kiosk.
- **Why it helps:** each person sees what their job needs; the owner sees who did what.

---

## Every feature, and what it gives the owner

| Feature | Where | What it does | What it gives the owner |
|---|---|---|---|
| Needs attention | Inventory (dashboard) | One list of what needs a person, worst first, with money at stake | A minute each morning instead of a walk round the shelves |
| Exceptions | Exceptions | Each problem stays open until its cause is fixed or it is dismissed with a reason | Nothing silently forgotten |
| Items | Items | Defined once, stocked at chosen locations, counted in any unit or package | One list for every site; no unit conversions in anyone's head |
| Suppliers | Suppliers | Contacts, delivery days, lead times, pack sizes, price history | Ordering facts in one place; price rises noticed |
| Deliveries | Deliveries | Check in what arrived, at its price and date; discrepancies flagged | Pay for what arrived; costs that follow real prices |
| Invoice photos | Receiving | Drafts every line of an invoice, new items included, to check against what arrived | Checking instead of typing at the back door |
| Barcodes | Scan | Finds, receives or counts an item from its barcode, and reads the date on the pack | Quick work on the floor |
| Products and recipes | Products | Each size's recipe, cost and margin; versions that never rewrite the past | Margins known per drink, safe to change recipes |
| Daily sales | Sales | A day's totals by size take their ingredients out of stock | Stock kept right in two minutes at close |
| Sales import | Import | A CSV from any terminal or platform | No retyping |
| Square (Complete) | Square connection, Product mapping | Catalog, orders, modifiers, refunds, read health, daily check against Square | Sales arrive on their own, order by order |
| Production | Production | Recipe inputs out, dated batch in, cost from actual yield | The real cost of what is made in-house |
| Waste | Waste | Reason, person and cost of what is thrown away | See and shrink where money is lost |
| Usage | Usage | Staff meals, samples, catering by weight | Ingredients used without a sale still counted |
| Counts | Counts | Whole location, a category, an area or one item; compared at the moment counted | Shrinkage in dollars; counting without closing |
| Expiring | Expiring | Dated batches, soonest first, what will not sell in time | Sell it before it is waste |
| Promotions | Promotions | A suggested markdown from the café's own sales | Recover money from stock about to expire |
| Reorder | Reorder | What to order, by when, from whom, with the arithmetic | Fewer stock-outs and fewer cases that sit |
| Reports | Reports | Waste, deliveries, variances, cost of sales, margins, sales coverage; CSV | Month end and the bookkeeper without a spreadsheet |
| Inventory value | Reports → Inventory value | Value now or at the end of any past day | Stock value for the books on any date |
| Health | /app/health | A score out of 100 with its reasons | One number for "how are we doing" |
| Weekly summary | Reports → Weekly summary | What goes out by email each week | The week at a glance, without logging in |
| Team and roles | Settings → Team | Own sign-in per person; roles and locations; costs hidden from staff | Staff keep records; margins stay private |
| Business history | Settings → Open the history | Who changed what, and what it was before | Accountability without asking around |
| Data export | Settings → Export your data | The whole business as CSVs, any time | The data is the owner's to keep |
| Leaving | Settings → Delete the business; Square connection → Disconnect Square | A deletion can be cancelled for 7 days; what was copied from Square goes 30 days after disconnecting, the sales history stays | No lock-in |
| Locations | Settings → Locations | Each site's time zone, business day and source of sales | Several sites, each on its own clock |
| Plan | Settings → What it includes | What the plan includes and uses | No surprises on the bill |

---

## Rough edges to know before a meeting

- The Owner sees a prompt to turn on two-step sign-in on every page; Vontry asks every Owner.
- Reading an invoice photo needs `ANTHROPIC_API_KEY` in `.env`, and costs a few cents. Without it
  the page opens with no lines.
- Juniper is closed on Sundays and Harbor Kiosk on Mondays: on those days, enter live sales at
  the other one. Both cafés close on New Year's Day, Independence Day, Thanksgiving and Christmas
  Day: nothing sells there that day until you charge an order or type one.
- **Sales** opens on Main Street for Maya, whose days come from Square and cannot be typed: choose
  *Harbor Kiosk* first.
- No item has a barcode yet, so **Scan** starts by linking one: scan or type a real product's code
  and choose the item. The demo answers only on this computer, so use its own camera: a
  separate phone cannot reach it.
- Eight weeks were recorded in the minutes the demo took to build, so the business history and
  some of the times under Exceptions show the build's time, and **Waste** lists weeks of entries
  as recent.
- The Square connection page says orders are read from a week before it was connected. There were
  none then: those days keep the sales entered by hand.
- What you click stays until the next day's rebuild or `--fresh` (connecting Juniper to Square
  included).
