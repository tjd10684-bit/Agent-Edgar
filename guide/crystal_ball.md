# Crystal Ball

Open it: sidebar, **Planning & Reports** > **Crystal Ball**.
Use it for: seeing each part's yearly order history, how many to build, shelf stock counts, top parts and monthly demand outlook. A part is customer + part number + revision.

## Layout

- Top filter bar (used by all tabs): **Search** (part #, customer, treatment or notes), **Customer**, **Year**, **Show inactive**, **Only parts that need building**, **Refresh**. A summary line below shows part count, due qty, pace, average, revenue and parts short.
- **Projections** tab: one row per part, with a **Totals** row at the bottom for the filtered parts. Selecting a row fills the detail area: a yearly bar chart, the part's PO lines, and info (**Treatment**, **Stock** with count date, **Typical order**, **Orders about every**, **Last order**, **Next expected**). Red rows are short; gray rows had nothing due in the chosen year or the 3 before it (hidden unless **Show inactive** is ticked).
- **Rankings** tab: **Top** (10/20/50/100) and **Rank by** (**Quantity** or **Revenue**) for the chosen Year and Customer; a trend chart for the selected part below.
- **Forecasting** tab: **View** dropdown with **Demand Outlook**, **Customer Outlook**, **Part Demand**, **Customer Comparison**. Monthly demand by due date, with a chart and month table.

## Key columns and fields

- Five year columns: quantity due in each year, ending at the chosen Year (the current year says YTD but includes lines due later this year). Includes closed lines and any stored history.
- 3yr Avg: average due quantity of the three full years before the chosen Year (missing years count as 0).
- **Pace**: for the current year, this year's due quantity scaled up to a full year by how much of the year has passed. For past years, the actual total.
- **Δ**: Pace minus the 3-year average (+ means running ahead).
- **Stock**: last hand count of parts on the shelf. Blank means never counted.
- **Short**: how many more to build: 3-year average minus this year's due quantity minus stock (blank stock counts as 0), rounded, never below 0. Row turns red.
- **Revenue** (heading shows the year): known dollar value of that year's due lines plus stored history.
- **Last Order**: date of the latest PO received for the part.
- Order detail: **PO Received**, **Due Date** ("Missing (excluded)" if none), **PO #**, **Qty**, **Unit $**, **Ext $**, **Invoices**.
- Rankings: **Rank**, **Prev** (last year's rank), **Move** (arrows, "=" or "new"), **Qty**, **Revenue**, **Avg Price Ea**.
- Forecasting: **3yr Baseline** (same month, prior 3 years ÷ 3), **Recorded Due** (open + closed lines due that month), **Est. Additional** (baseline minus recorded, if above 0), **Outlook** (recorded + additional).

## Buttons, menus and right-click actions

- **Update Stock...** (button, right-click, or double-click a row): type the shelf count in **Stock** and click **OK**. Today's date is saved as the count date. Leave blank to clear the count.
- **Edit Part Info...**: change **Treatment** and **Notes**.
- **Edit History...**: yearly totals for years before PO Builder; type **Year**, **Qty**, **Revenue $**, then **Save Year** or **Delete Year** (asks first). These are added to PO quantities, so don't enter years already on POs.
- **Add Part...**: add a part that has no PO lines yet.
- Right-click a row: **Print Stock Label...** (shelf label with barcode, saved to Downloads) plus the edit items above.
- **Crystal Ball** menu > **Combine / Set Revision...**: merges or renames a part's revisions in every module. You must type the part number to enable **Combine**; revisions with history from previous years are locked.
- Right-click a column heading > **Reset Column Order**. Click a heading to sort.

## Where to find common answers

- How many of a part are on the shelf? Projections, search the part #, read **Stock**; detail shows when it was counted.
- What do we need to build? Tick **Only parts that need building**; sort by **Short**.
- How many did a customer order last year? Pick the **Customer** and **Year**; read the year column or the **Totals** row.
- Are we ahead of last years? Compare **Pace** to the 3-year average; see **Δ**.
- When will they order again? Select the part; read **Next expected** and **Orders about every**.
- Which POs make up a part's numbers? Select the part; see the order list (**PO #**, **Due Date**, **Invoices**).
- Top 20 parts by revenue? **Rankings**, **Top** 20, **Rank by** **Revenue**.
- Expected demand by month? **Forecasting**, **Demand Outlook**; use **Part Demand** or **Customer Outlook** for one part or customer.
- Part missing? Tick **Show inactive** and clear **Search**; or use **Add Part...**.

## Getting here from other modules

- **Master Schedule**: right-click a line or PO > **Show in Crystal Ball**. Projections opens limited to those parts with a banner; click **Clear Schedule Filter** to go back. When Edgar shows parts, the button reads **Clear Filter**.
- **Job Builder**: its **Update Stock...** button saves the same shelf count shown in **Stock**.
