Receiving Feature: 

The page summarizes the receiving workflow
- pending deliveries
- amount spend in month. visually, it should be an arc (1 to last day of the month)

1. Purchase order:
- if possible, allow access to purchase orders from vendor websites through hyperlink cookies to allow easy import, creation, and translation into our SaaS invoice to communicate to the API easily. Otherwise, manual order (called "add order") should simply create an order within the API to add items from the system's inventory and adjust quantity (minus sign, value, plus sign). when clicking on value it can be deleted and typed for easier set) as well as 1 or 2 details like vendor name. 

- When the form is created, order gets logged by user, position, date, vendor(s), amount, details, etc into the API. This acts as a reminder for higher managements to know which items and how much from which distributors. After the higher management purchases on the vendors' website, they have to go to click to the order where they have a few button options: Cancel, Modify, and Complete/Paid. 
- There is a few problems with this workflow design: out of stock items from vendors which requires order form modification which is inefficient, order forms including items from multiple vendors being marked as complete without a source of proof to track multiple vendor purchases (single vendor purchases are much easier to log since it is just a screenshot or data from cookies, etc. But multiple vendors introduce more tracking which is inefficient). A solution to the multiple vendor issue could either be telling the business to have limited number of vendors (limits the diversity of the menu), or to actually track them (can be time consuming, confusing, and complications increase the number of human errors). The goal is to
i. create reminders via "add order" or the automatic reorder feature taken from low-stock alerts, etc
ii. make receiving deliveries seamless. When deliveries arrive, an employee verifies physical count, modifies receiving quantity, and marks as complete.

The strongest feature here is mark completion allows instant inventory update, marks order received, and time consumption reduced to a fraction compared to manually checking off every invoice item, and ultimately replaces the scanning feature. Otherwise, if you think that scanning invoice is better, then creating orders seems redundant and should only be handled by higher management. Refer to "3. invoice verification / add invoice (manually or scanning)" for details on scanning invoice workflow for comparison.

2. delivery :
- A section for pending orders with summarized details and a button to "view full details" (such as products, product detials, quantity, etc. aka the invoice itself)
- A tab for distributors/vendors. Each vendor/distributor row has a dropdown listing the invoices from latest to earliest (for efficiency keep top 3 and a button for "load more")
3. invoice verification / add invoice (manually or scanning) & physical quantity confirmation:
- An order from the API gets pulled out to view expected quantity. The employee receiving the delivery can either match the physical invoice manually or scan it. Employee MUST check the physical count which must match the order. Undercounts received should be updated in the receiving form. Extras should be returned. 
- Photos or live scanning. The pages have to get processed ("loading"), and when it is finished, the contents get translated into API language according to the inventory. The invoice rows match the API inventory's items. It would be better to have a table column for "Ordered" and "Delivered", where if both match, the row turns green for seamless delivery verification procedure. If both values do not match, the row turns red which lets the user know easily whether there was a scanning issue or a delivery issue (under or over quanitity) which has to be edited within the form. One problem here can be that the scanning can misrepresent the quantity, and mismatch the products in the inventory. 
- matches not found will be left on a separate section called "No match found" where higher management can quick add those items into the API's inventory for future orders. One problem with this feature is when delivery invoices get updated and it doesn't recognize the inventory rows anymore which leads to it being sent to the "No match found" section, leading to accidental item duplications.

The goal is for the scanning to have easy translation into API inventory language so that receiving procedure is seamless and error-free.
 
4. inventory ledger:
- historical data of API requests to record timestamp, user, position, location, etc.
- 


invoice scanner :
- translates into inventory rows based of matches
- matches not found will be on a separate section
- UX/UI should have a "+" X number of items for each row. 

Sales: POS transaction → item mapping → recipe consumption → inventory deduction → reconciliation.



Waste: Waste event → reason/category → quantity deduction → financial impact → reporting.



Expiration: Batch tracking → expiration monitoring → alerts → markdown or disposal → waste reporting.



Reordering: Inventory levels → consumption patterns → reorder thresholds → purchasing recommendations.



Reconciliation: System quantities → physical count → discrepancy identification → human verification → adjustment ledger.