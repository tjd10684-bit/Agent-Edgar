# Part Builder

Open it: sidebar, **Job Pipeline** > **Part Builder**.
Use it for: setting up how a part is made, one record per customer, part number and
revision. It holds the ordered build steps (the routing), material and other costs, and the
part's manufacturing drawings. Quotes, POs and travelers all use these saved builds.

## Layout

- Toolbar along the top: **New Part Build**, **Open...**, **Save**, **Documents...**. On the
  right it shows which build is loaded, or "(unsaved part build)".
- **Part Info**: **Part #**, **Revision**, **Customer**, **Description**, the part's status
  (ACTIVE or OBSOLETE, with the reason) and the **Manufacturing Drawings** list.
- **Ordered Build Steps**: the routing, in the order the shop does the work. Below it, a total
  of minutes and operation cost.
- **Additional Expenses**: material, purchased parts, sub-components and other charges,
  then totals for "Total Build Cost", "Value Add Operations" and "Other Charges".

## Key columns and fields

- **Part #**: the part number. Typing here shows matching saved parts to pick from.
- **Revision**: the part's revision level.
- **Customer**: who the part is built for.
- **Op #**: the step number in the routing.
- **Op Type**: the kind of work, such as a machine operation, Purchase Stock or a note.
- **Description**: the step's instructions or notes (stock size, material, special work).
- **Total Min.**: minutes the step takes.
- **$/Min**: cost per minute for that operation type.
- **Line Charge**: a flat charge for the step (for example an outside service).
- **Op Total**: cost of the step.
- **Name** / **Basis** / **Cost** (Additional Expenses): what the expense is, how it is
  figured (for example parts per bar at a cost per bar, or quantity of a sub-component),
  and its cost per part.
- **File** / **Modified** (Manufacturing Drawings): the drawing file and when it changed.

## Buttons, menus and right-click actions

- **New Part Build**: clears the screen for a new part. Asks first if there are unsaved changes.
- **Open...**: opens the **Open Part Build** list (columns **Customer**, **Part #**,
  **Revision**, **Description**, **Status**, **Last Saved**). Type in **Search:** to filter;
  tick **Show obsolete** to include obsolete parts.
- **Save** (Ctrl+S): saves the build. **Part #** is required. Right-click **Save** for
  **Save As...**, which copies the build to a **New Part #** / **New Revision**; tick
  **Copy manufacturing drawings to the new part/revision** to bring drawings along.
- **Documents...**: opens the part's document folder (save the build first).
- **Mark Obsolete...** / **Reactivate...**: changes the part's status, with an optional reason.
  History and documents are kept.
- Drawings: **Add Drawings...**, **Open**, **Show in Explorer**, **Remove Selected...**
  (asks first; deletes the stored copy for everyone). Files can also be dropped on the list.
- Build steps: **Add Step...**, **Edit...** (or double-click a row), **Remove**, **Move Up**,
  **Move Down**.
- Expenses: **Add Expense...** (choose **Flat cost**, **Purchased component**, **Bar stock** or
  **Plate stock**), **Edit...**, **Remove**, **Tooling Churn...**. Bar stock has
  **Calculate Parts Per Bar** from **Bar Length (ft)**, **Bar Length (in)** and
  **Cut Length (in)**; only **Parts Per Bar** and **Cost Per Bar ($)** are kept.
- Menu bar **Part Builder**: **Manage Operation Rates...** (shop rate and operation types),
  **Show obsolete in part search**, **Delete Part Build...** (only for unused parts; you must
  type DELETE; otherwise it offers to mark the part obsolete).

## Where to find common answers

- What steps does this part go through? Open the part, read **Ordered Build Steps** top to
  bottom (**Op #**, **Op Type**, **Description**).
- What revision are we on? Type the part number in **Part #** and look at the suggestions,
  or use **Open...** and search; each revision is its own row.
- How long does an operation take? **Total Min.** on that step; the total is under the list.
- What stock or material does it use? Look at the Purchase Stock step's **Description** and
  the **Additional Expenses** rows (**Basis** shows parts per bar or plate).
- How many parts per bar? **Additional Expenses**, **Basis** column, or **Edit...** the bar
  stock row to see **Parts Per Bar**.
- What does the part cost to build? The "Total Build Cost" line at the bottom of **Additional Expenses**.
- Is this part still active? The status line in **Part Info** (ACTIVE or OBSOLETE with reason).
- Where is the drawing? **Manufacturing Drawings** in **Part Info**; select it and click
  **Open** or **Show in Explorer**.
- Which sub-components go into an assembly? **Additional Expenses** rows whose **Basis**
  reads like "2 x part Rev A".
- What is our shop rate? Menu **Part Builder** > **Manage Operation Rates...**,
  **Shop Rate ($/hr):**.

## Getting here from other modules

- Master Schedule, **Schedule** tab: right-click a line, or use the **Open...** button, then
  **Open in Part Builder...**. It shows the line's build, or starts a new one with the part
  filled in.
- Material Planner: right-click one part line > **Open in Part Builder...**.
