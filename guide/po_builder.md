# PO Builder

Open it: sidebar, **Job Pipeline** > **PO Builder**.
Use it for: entering a customer's purchase order: who ordered, when it came in, and each part, quantity, price and due date. Blanket orders and their releases are entered here too.

## Layout

- Top toolbar: **New PO**, **Open...**, **Save**, **Documents...**. The right end shows the open PO (with its release number, if any), or "(unsaved PO)". When you come to this screen with a blank form, the newest PO opens automatically.
- **Customer / PO Info**: PO number, customer, date received, order type, the parent blanket for a release, and **Customer Documents** (the customer's PO paperwork).
- **Add PO Line**: pick a part, enter quantity, due date and unit price, then **Add to PO**.
- **PO Lines**: every line on this order.

## Key columns and fields

- **Customer PO #**: the customer's own PO number. Type only their number; release numbers like -R01 are added automatically on save. Typing here suggests saved POs.
- **Customer**: who placed the order. Required to save.
- **Date Received**: when the order came in (defaults to today).
- **Order Type**: Standard (normal order), Blanket (total commitment over time) or Release (a shipment drawn from a blanket).
- **Parent Blanket (Release)**: shown only for a Release; the blanket it draws from.
- **Customer Documents**: files kept with the order, with **File** name and **Modified** date.
- **Unit Price** (Add PO Line): fills in from a matching quote or the parent blanket's price; you can change or clear it.
- **Part #** / **Revision**: the part ordered.
- **Qty**: pieces ordered on that line.
- **Unit Price**: agreed price per piece (blank if not recorded).
- **Due Date**: when the customer wants that line.

## Buttons, menus and right-click actions

- **New PO** / **Open...**: start a fresh PO or pick a saved one (search by PO # or customer). Both ask about unsaved changes first.
- **Save**: saves the PO. Needs a PO # and a customer. Warns if the customer is not in Contact Registry, and refuses a duplicate PO for the same customer.
- **Documents...**: opens the order's document folder (save the PO first).
- **Choose...**: pick a date from a calendar.
- **Add Documents...**, **Open**, **Remove Selected...**: manage **Customer Documents**. You can also drop files on the list. Removing asks for confirmation and deletes the stored copy.
- **Load Part Build...**: pick the saved part to add. You can also type in **Part #** and pick a suggestion.
- **Add to PO**: adds the line. Needs a quantity and a due date.
- **Remove**: removes the selected line. A line already used by a job or invoice cannot be removed.
- **Edit Unit Price...**: change the price on the selected line.
- Menu **PO Builder** > **Delete PO...**: permanently deletes the open PO and its jobs. You must type DELETE to confirm. A PO used by other records cannot be deleted.

## Where to find common answers

- When is this order due?: **PO Lines**, **Due Date** column, one per line.
- How many pieces did they order?: **PO Lines**, **Qty** column.
- What price did we agree to?: **PO Lines**, **Unit Price** column.
- When did the PO come in?: **Date Received**.
- What is the release number?: the label at the right end of the top toolbar (for example 78051-R01). **Open...** also lists it under **PO / Release**.
- Which blanket does this release belong to?: **Parent Blanket (Release)** (visible when **Order Type** is Release).
- Find a customer's PO: **Open...** and type the PO # or customer name in the search, or type in **Customer PO #** and pick a suggestion.
- Do we have the customer's PO paperwork?: **Customer Documents** list; double-click a file to open it.
- Which revision did they order?: **PO Lines**, **Revision** column.

## Getting here from other modules

- Master Schedule, **Schedule** tab: right-click a PO or line and choose **Open in PO Builder...** (also on the **Open...** button menu).
- Master Schedule, **Calendar** tab: right-click an entry and choose **Open in PO Builder...**.
- Finance, **Breakdowns** tab: select a PO row in the detail list and click **Open Source Record** (or double-click it). On the **Reconciliation** tab, use **Open Selected Source**.
- **To Do** button: in the **Purchase Orders** section, double-click an item or select it and click **Open...**.
