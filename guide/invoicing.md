# Invoice Builder

Open it: sidebar, **Job Pipeline** > **Invoice Builder**.
Use it for: billing a customer PO. You pick the PO, choose how many pieces of each line to bill (partial shipments are fine), print the invoice and packing slip, and record payment.

## Layout

- Top toolbar: **New Invoice**, **Open...**, **Save**. The right end shows the open invoice, or "(unsaved invoice)".
- Second row: **Generate Invoice**, **Packing Labels...**, **Gather Documents...**.
- **Invoice Info**: invoice number, date, customer, customer PO, terms, due date, paid status, attention line, and **Scan Traveler**.
- **Purchase Order Lines**: the lines on the chosen PO and how much is left to bill.
- **Invoice Lines**: what this invoice bills, with the total at the bottom right.

## Key columns and fields

- **Invoice #**: assigned automatically on first save. Typing here suggests saved invoices.
- **Date**: invoice date (defaults to today).
- **Customer** / **Customer PO #**: filled in from the chosen PO.
- **Terms**: payment terms, such as NET30.
- **Due**: payment due date, worked out from **Date** and **Terms**.
- **Paid**: the paid date, or "Not paid".
- **Attn**: the contact printed under Bill To.
- **Ordered** / **Already Invoiced** / **Remaining** (Purchase Order Lines): pieces on the PO line, pieces billed so far, and pieces still to bill.
- **Qty Invoiced** / **Qty Shipped** (Invoice Lines): pieces billed and pieces actually shipped.
- **Price Each** / **Ext Price**: price per piece and line total.

## Buttons, menus and right-click actions

- **New Invoice** / **Open...**: start a fresh invoice or pick a saved one (search by invoice #, customer or customer PO #). Both ask about unsaved changes first.
- **Save**: saves the invoice. Needs a PO and at least one line. Refuses to bill more than was ordered. Asks before changing a paid invoice.
- **Select PO...**: choose the PO to bill (fully closed POs and blankets are not listed). One invoice bills one PO.
- **Scan Traveler** with **Use Traveler**: scan a traveler's QR code to load its PO and line.
- **Qty to Invoice** with **Add to Invoice**: bill the selected PO line. The price comes from the PO, then a matching quote; if neither exists, a **Price Non-Quoted Quantity** window asks for a markup.
- **Remove**, **Edit Qty Shipped...**, **Edit Price Each...**: change the selected invoice line. Edit Price Each changes this invoice only.
- **Mark Paid...**: (saved invoices) opens **Customer Payment** to record the date paid, method and an optional check or remittance file. **Clear Paid** undoes it after a confirmation.
- **Open Payment Document**: opens the attached check or remittance.
- **Generate Invoice**: makes one PDF with the invoice, packing slip and signature page.
- **Packing Labels...**: makes label images for each line.
- **Gather Documents...**: collects the part's paperwork for shipping.
- **Choose...**: pick the invoice date from a calendar.

## Where to find common answers

- Has this invoice been paid?: **Paid** in **Invoice Info** (a date, or "Not paid"); payment method shows below it.
- When is payment due?: **Due** in **Invoice Info**.
- How many pieces are left to bill on a PO?: **Select PO...**, then **Purchase Order Lines**, **Remaining** column.
- How many have we already billed?: **Already Invoiced** column.
- What is the invoice total?: the Total figure at the bottom right of **Invoice Lines**.
- What price did we bill per piece?: **Invoice Lines**, **Price Each**.
- Did we ship fewer than we billed?: compare **Qty Invoiced** and **Qty Shipped**.
- Find an invoice for a customer or PO: **Open...** and search by invoice #, customer or customer PO #; or type in **Invoice #** and pick a suggestion.
- Which PO does this invoice bill?: **Customer PO #**, and the PO shown next to **Select PO...**.

## Getting here from other modules

- Master Schedule, **Schedule** tab: right-click a line and choose **Open in Invoice Builder...** to start a new invoice for it, or **Review Invoice...** to open an existing one (also on the **Open...** button menu).
- Master Schedule, **Calendar** tab: right-click an entry and choose **Review Invoice...**.
- Finance, **Breakdowns** tab: select an invoice row in the detail list and click **Open Source Record** (or double-click it). On the **Reconciliation** tab, use **Open Selected Source**.
- **To Do** button: in the **Invoices** section, double-click an item or select it and click **Open...**.
