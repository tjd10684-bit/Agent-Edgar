# Master Schedule

Open it: sidebar, **Planning & Reports** > **Master Schedule**.
Use it for: following every open PO line from order through production, delivery, invoice and payment. It also shows blankets, quote follow-ups, a due-date calendar and the shop board.

## Layout

- Top bar (all tabs): **Search** box, **Customer**, **Production** and **Billing** filters, **Show closed**, and **Refresh**.
- Summary line under the filters: open lines, open value, **Late** count, **Due this week**, invoiced-not-yet-due dollars and past-due invoices. It changes to blanket or quote totals on those tabs.
- **Schedule** tab: one row per PO line (plus internal component jobs). Switch between **By Job** (flat list) and **By PO** (grouped by order, with **Expand All** / **Collapse All**). **Reset Column Order** restores dragged columns.
- **Blankets** tab: one row per blanket PO and part, with quantities left and stock. **Show used-up blankets** shows finished ones.
- **Quotes** tab: sent quotes and their follow-up reminders. The tab reads "Quotes (N due)" when reminders are due.
- **Calendar** tab: month view. **PO Due**, **Invoice Due** or **Quotes** mode; **<**, **>** and **Today** change month. Hover an entry for details.
- **Board** tab: a card per job in work-center columns (New, Material, Saw, Lathe, Mill, Outsource, Inspection, Complete, Delivered by default). Each column shows "Here" and "Upcoming" hours and a capacity bar.
- Shop-floor users without full access see only **Calendar** and **Board**, with no prices or billing.

## Key columns and fields

- **Due**: line due date (**Next due / Due** in By PO). **Days**: days until due; negative means late.
- **Customer**, **Part #**, **Rev**, **PO #**, **Qty**: from the PO.
- **Order Type** / **Parent Blanket**: Standard, Blanket or Release, and which blanket a release came from.
- **Status / Traveler**: production stage (NEW, IN PROCESS, COMPLETE, DELIVERED, CLOSED, BLANKET), set by the Board. "OUT OF SYNC" means the traveler no longer matches the PO or part. In By PO the order row says "x of y lines complete".
- **Components (info)**: how many component jobs and bought parts are ready (information only).
- **Billing**: NOT INVOICED, PARTIAL, INVOICED (unpaid), PAID, or INTERNAL for component jobs.
- **Inv'd**: quantity invoiced. **Invoice**, **Inv Date**, **Terms**, **Inv Due**: latest invoice; "!" in Inv Due means past due.
- **Unit $**, **Total $**, **Comment**.
- Row colors: red = late or invoice past due, amber = due within 5 days, gray = finished, blue = blanket, green = unpaid invoice due within 5 days.
- Blankets tab: **Blanket Qty**, **Released**, **Invoiced**, **Remaining**, **Stock** (shelf count from Crystal Ball; blank = never counted), **Counted**, **To Make** (still owed minus stock), **Used**, **Remaining $**, **Last Release**, **Ends**, **Days Left**.
- Quotes tab: **Quote #**, **Customer**, **Part(s)**, **Salesperson**, **Sent**, **Next reminder**, **Status**.

## Buttons, menus and right-click actions

- **Open...** (button and right-click): **Open in Part Builder...**, **Open in PO Builder...**, **Open in Job Builder...**, **Open in Invoice Builder...** (to bill the line), **Review Invoice...**, **Open PO Folder**, **Open Part Folder**, **Open Job Folder**, **Gather Documents...**. Builder choices appear only if you can use that module.
- **Set Status...**: only sets or clears the old BLANKET marker; production follows the Board.
- **Edit Comment...** (or double-click a row).
- **Record Payment...**: records payment on the line's unpaid invoices.
- **Close Line**: only for delivered, paid lines; asks to confirm (**Don't show this again this session** skips it). **Reopen Line** undoes it (tick **Show closed** first).
- Bulk close: in By Job, Ctrl/Shift-click lines, then **Close Selected Lines...**. In By PO, right-click the order row, **Close Eligible PO Lines...**. Both confirm first.
- **Show in Crystal Ball** (right-click): opens the selected parts in Crystal Ball.
- Blankets: **Show on Schedule** (or double-click) and **Temporary Traveler...** (prints a temporary PDF to Downloads; saves nothing).
- Quotes: **Follow-up...** and **Open in Quote Builder...**; filters **Show**, **Salesperson**, **Customer**.
- Board buttons: **Review Route...**, **Start / Finish & Move Next**, **Finish through...**, **Move Only...**, **Reopen Last Operation**, **Documents...**, **Job Builder...**, **History...**. Dragging a card to the next column asks whether to finish the operation. Top: **Read-only**, **Show delivered**, **Shop-floor Display...**, **Add Work Center...**, **Machine Capacity...**. Right-click a card: **Assign Machines...**, **Documents...**, **History...**.
- Calendar right-click: the same line actions; multi-part days list each part in a submenu.
- **Master Schedule** menu: no settings yet.

## Where to find common answers

- Which jobs are overdue? **Schedule** tab, red rows; click **Days** or **Due** to sort (late ones are negative). The summary shows the **Late** count.
- What's due this week? Summary **Due this week** count; sort the **Schedule** tab by **Due**, or use **Calendar** in **PO Due** mode.
- How loaded is a work center? **Board** tab: each column's "Here" and "Upcoming" hours and its capacity bar (green, amber, red). Machine hours are set in **Machine Capacity...**.
- What's the status of a PO? Type the PO number in **Search**, switch to **By PO**: **Status / Traveler** shows lines complete and **Billing** shows invoicing. Expand it for each line.
- Which jobs are on a part? Type the part number in **Search**; check **Show closed** for history. **By PO** groups them by order.
- How much blanket stock do we have / what must we make? **Blankets** tab: **Stock**, **Remaining** and **To Make**. Green rows are covered by stock. For other parts, right-click a line > **Show in Crystal Ball**.
- How much of a blanket is still unreleased? **Blankets** tab: compare **Blanket Qty**, **Released**, **Invoiced** and **Remaining**; tick **Show used-up blankets** if needed. Edgar's reconciliation uses the same saved calculation, not an independent check of the customer's paperwork.
- What has been invoiced but not paid? Set **Billing** to INVOICED (or PARTIAL); check **Inv Due** ("!" = past due), or **Calendar** in **Invoice Due** mode.
- Which customer jobs are open? Pick the customer in **Customer**.
- Which quotes need a follow-up? **Quotes** tab, **Show** set to "Needs follow-up".
- Where is a job on the floor? **Board** tab; search its PO or part and find the card's column.

## Getting here from other modules

- No right-click item in other modules jumps into Master Schedule. The **To Do** button on the top bar summarizes the same due POs, invoices and quotes.
- **Database** > **Agent API...** (for Edgar) needs Master Schedule to have been opened once.
