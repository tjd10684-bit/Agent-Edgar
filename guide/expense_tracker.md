# Expense Tracker

Open it: sidebar, **Business Operations** > **Expense Tracker**.
Use it for: recording real supplier purchases and shop expenses with their receipts, entering
supplier credits, and looking up what was spent, when, with whom and on what category.

## Layout

- **Expense Entry** tab: enter or edit one purchase.
  - Toolbar: **New Expense**, **Save**, **Open Expense...**, **Duplicate...**,
    **New Supplier Credit**, plus a status note (for example "Unsaved changes").
  - **Purchase** box: supplier, date, reference, notes, receipt and **Paid from**.
  - **Item** box: type one item line, then **Add Line**.
  - Items table, then **Tax**, **Shipping** and the purchase total at the bottom.
- **Overview** tab: search and report on saved purchases.
  - **Filters** box, a summary line (total recorded, number of purchases, tax, shipping).
  - **Monthly Recorded Expenses** bar chart and **Spending Breakdown** table.
  - **Purchase Register** list, and below it the selected purchase's full item lines.

## Key columns and fields

- **Supplier / Payee**: who was paid. Type to search; supplier contacts from the Contact
  Registry are included.
- **Date**: the purchase (or credit) date.
- **Purchase Reference**: the supplier's order or invoice number, not a customer PO.
- **Receipt**: the attached receipt file. Drop a file on the box; it is copied into the
  document folder when you save.
- **Paid from**: **Business account** normally; **Owner personal funds** if the owner
  paid personally and was not repaid.
- **Supplier Part #**, **Description**, **Category**: what was bought and how it is
  classified.
- **Pricing**: **Per Unit** (Qty times **Unit Price**) or **Flat Amount** (one amount).
- **Tax**, **Shipping**: amounts from the receipt, entered separately from items.
- Register **Record Type**: Expense or Supplier Credit.
- Register **Matching Amount**: the part of the purchase that matches your filters.
- Register **Whole Purchase Total**: the full purchase including all items, tax and
  shipping. Don't add these up as a filtered total.

## Buttons, menus and right-click actions

- **New Expense** / **New Supplier Credit**: start a blank expense or credit memo. Asks
  first if there are unsaved changes.
- **Save**: saves the purchase and all its lines together. Finish or cancel an item edit
  first. A repeated supplier and reference gives a warning but is allowed.
- **Open Expense...**: switches to **Overview** with filters cleared so you can pick one.
- **Duplicate...**: makes an unsaved copy with today's date and a blank reference.
- **Choose...**: date picker. **Open** / **Clear**: open or remove the receipt.
- **Credit Links / Applications...**: on a supplier credit, link it to purchases from the
  same supplier (**Related Purchase**) or record it as used against a purchase
  (**Applied to Purchase**). Takes effect only after **Save**.
- **Add Line** / **Update Line**, **Cancel Edit**, **Edit Line** (or double-click),
  **Remove Line** (asks to confirm), **Move Up**, **Move Down**: manage item lines.
- Overview: **Apply Filters** (or Enter in **Search**), **Clear**, **Show Item Lines**
  (one row per item instead of per purchase), **Open / Edit** (or double-click),
  **Duplicate...**, **Export CSV...** (exports the matching lines only).
- Double-click a **Spending Breakdown** row to filter by that category or supplier.
- Menu **Expense Tracker** > **Manage Suppliers / Payees...** or **Manage Categories...**:
  add, rename or deactivate names. Inactive ones stay in history. Tax and Shipping are
  reserved.

## Where to find common answers

- How much did we spend this month or year?: **Overview**, set **Period** to **This Month**
  or **This Year**, click **Apply Filters**, read the summary line.
- What did we spend with one supplier?: **Overview**, choose the **Supplier** filter, or
  switch **Spending Breakdown** to **Supplier**.
- How much went to a category (tooling, material...)?: **Overview**, **Category** filter,
  or the **Spending Breakdown** set to **Category**.
- Did we already buy a certain part number?: **Overview**, type it in **Search** (it checks
  supplier, reference, notes, part number, description and category), tick
  **Show Item Lines**.
- Find a purchase by the supplier's invoice number: type it in **Search**, then
  **Open / Edit**.
- Expenses between two dates: **Period** **Custom**, fill **From** and **To**.
- Where is the receipt?: open the purchase, then **Open** next to **Receipt**.
- Which items were on a purchase?: select it in **Purchase Register**; its lines show below.
- Was this paid personally by the owner?: open it and check **Paid from**.
- Monthly spending trend: **Monthly Recorded Expenses** chart on **Overview**.
- Note: these totals are recorded expenses by purchase date, not cash paid.

## Getting here from other modules

- **Finance** > **Breakdowns**: select an expense row and click **Open Source Record**
  (or double-click).
- **Finance** > **Tax Preparation**: select a transaction and click **Open Expense**.
- **Finance** > **Reconciliation**: select an expense card and click
  **Open Selected Source**; **Create Expense...** makes a new expense from a bank debit.
