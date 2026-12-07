# Material Planner

Open it: sidebar, **Planning & Reports** > **Material Planner**.
Use it for: planning bar stock to buy for blanket, release or standard POs. You list the parts, assign a material to each, and it totals how many bars to order.

## Layout

- **Saved Plans** (top): list of saved plans with a toolbar. Click a plan to open it.
- **Plan name** and **Notes** fields for the plan on screen.
- Parts box (middle, title starts "Parts - move lines that share a bar..."): one row per part line, with its own toolbar. Lines with the same material share a highlight color.
- **Material to Order** (bottom): totals by material and bar length, in the same colors.
- A status line at the bottom says what last happened (saved, updated from Part Builder, etc.).

## Key columns and fields

- Saved Plans: **Plan**, **Sources** (POs the lines came from), **Lines**, **Parts** (total quantity), **Updated**.
- Part lines: **Part #**, **Rev**, **Qty**, **Max cut (in)** (longest blank cut for the part, from Part Builder), **Stock note (Part Builder)** (the note that tells which bar to buy), **Material**, **Bar (in)** (purchase bar length), **Purchase stock (Part Builder)**, **Cert** (linked material cert number), **Source** (which PO, or Manual), **Check** (problems such as "Max cut missing", "Bar length missing", "Max cut is longer than the bar").
- Material to Order: **Material** (lines with none are grouped as "(material not assigned)"), **Bar (in)** (shows "(override)" if changed for this plan), **Bars** to buy, **Bar ft** (bars x bar length in feet), **Total ft** (feet of all cuts), **Parts**, **Max cuts (in)**, **Drop (in)** (bar length bought but not used), **Check** ("OK" or what to fix). Bars are blank until every line of that material has a max cut and bar length.

## Buttons, menus and right-click actions

- **New Plan**, **Save**, **Delete Plan** (asks first; remembered part materials are kept), **Refresh**. Switching plans with unsaved changes asks whether to save first.
- **Cut Sheet PDF...**: prints the material-to-order summary and a cut list per material; saved under Production / Material Plans and copied to Downloads. Asks before replacing a file.
- **Add from PO...**: opens **Add Parts from PO**; pick one or more POs and click **Add Selected**. Only open lines are added. A blanket and its own release can't both be in a plan, and the same PO can't be added twice.
- **Add Line...** / **Edit Line...** (or double-click): **Customer**, **Part #**, **Revision**, **Quantity**, **Max cut (in)**, **Bar length (in)**, **Material**. **Fill from Part Builder** fills in the lengths.
- **Remove Lines**, **Move Up**, **Move Down** (or Alt+Up / Alt+Down): put lines that share a bar next to each other.
- **Set Material...**: assign a material to the selected lines (blank clears it). The material is remembered for that part next time.
- **Choose Cert...** / **Clear Cert**: link or unlink a Material Certificates record.
- **Set Bar Length...** (or double-click a Material to Order row): override the bar length for that material in this plan only, e.g. 144 or 12 ft. **Use Part Builder Bar Length** removes it.
- Right-click a part line: **Open in Part Builder...**, **Refresh from Part Builder**, plus the edit, material, cert, move and remove items.
- Right-click a Material to Order row: **Set Bar Length...**, **Use Part Builder Bar Length**.

## Where to find common answers

- How many bars of a material do I need? **Material to Order**, find the **Material** row, read **Bars** and **Bar ft**.
- Why is a bar count blank? Read **Check** in Material to Order, then the **Check** column on the part lines.
- Which parts still have no material? The "(material not assigned)" row; set them with **Set Material...**.
- Which POs are in this plan? **Saved Plans**, **Sources** column, or the **Source** column on each line.
- Where is this week's plan? **Saved Plans**, look for the plan named like "2026-49 Material List" (year-week); Edgar adds PO lines there.
- What bar does this part use? **Stock note (Part Builder)** and **Purchase stock (Part Builder)** on the line.
- A part's lengths are wrong? Right-click > **Open in Part Builder...**, fix and save there; back here the lines update. Then **Save** the plan.
- How much material is wasted? **Drop (in)** in Material to Order.

## Getting here from other modules

- None. (Edgar can add open PO lines to this week's plan and then show it here.)
