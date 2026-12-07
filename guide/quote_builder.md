# Quote Builder

Open it: sidebar, **Job Pipeline** > **Quote Builder**.
Use it for: pricing a customer's request for quote. You load a saved part build, set markups by quantity, add priced lines to the quote, and print the quote PDF.

## Layout

- Top toolbar: **New Quote**, **Open...**, **Save**, **Settings...**, **Follow-up...**. The right end shows which quote is open, or "(unsaved quote)".
- **Customer / Quote Info**: who the quote is for, the quote number, who asked, the date it is required, salesperson and lead time.
- **Part Build** (left): the part being priced, with its value-add cost, other charges and total build cost.
- **Quantity & Pricing** (right): one row per quantity break with its markup and price each. Below it, type a **Quantity** to preview a price, then **Add to Quote**.
- **Quote Lines** (bottom): what the customer will actually see on the quote.

## Key columns and fields

- **Customer** / **Cust Code**: the customer; picking a customer fills the code.
- **Quote #**: the quote number. Required to save. Typing here suggests saved quotes.
- **Requested By**: the customer contact who asked for the quote.
- **Date Req'd**: when the customer needs the quote back (defaults to two business days out).
- **Salesperson**: who owns the quote.
- **Lead Time (weeks)**: promised lead time printed on the quote.
- **Part #** / **Revision**: the part build being priced.
- **Quantity** / **Markup %** / **Price Each** (Quantity & Pricing): each quantity break, the markup on shop labor (value-add) cost, and the rounded selling price per piece.
- **Qty** / **Price Each** / **Ext Price** (Quote Lines): quoted quantity, price per piece, and line total.
- **Pricing**: "Calculated" (from the markup), "Override" (price typed in by hand) or "No Quote".
- **No Quote Reason**: why a line is not being quoted; it prints on the quote.

## Buttons, menus and right-click actions

- **New Quote** / **Open...**: start a fresh quote or pick a saved one. Both ask about unsaved changes first.
- **Save**: saves the quote. Needs a **Quote #**; the same customer cannot have two quotes with the same number.
- **Load Part Build...**: choose the saved part to price. Costs are captured at that moment.
- **Add Tier...**, **Edit...**, **Remove**: manage quantity breaks. Double-click a row to edit it.
- **Quantity / markup preset:** with **Apply Preset**: replace the breaks with the High, Standard or Low set.
- **Markup Reference...**: shows price each at many markups for the selected break; **Apply to Selected Tier** uses one.
- **Add to Quote**: freezes the previewed price as a new quote line. Frozen lines never change later.
- **Override Price...**: type a final price each for the selected line. Entering 0.00 marks it No Quote and asks for a reason. **Restore Calculated** undoes an override.
- **Sort**: orders lines by part number, then quantity.
- **Generate Quote**: makes the quote PDF and starts the follow-up reminder.
- **Quote History...**: read-only past prices for a part, with filters and a price-over-time graph.
- **Assembly Cost Breakdown...**: shown for assemblies; lists each component's cost share.
- **Follow-up...**: (saved quotes only) set **Status** (Open, Won, Lost, No response), sent date, **Next reminder**, and **Notes**; **Close Quote...** records how it ended.
- **Settings...**: price rounding step and the closing messages printed on quotes.
- Menu **Quote Builder**: **Employee Registry...** and **Update CPI Data...**.

## Where to find common answers

- Which quote is open?: the label at the right end of the top toolbar, and **Quote #** in **Customer / Quote Info**.
- When is the quote due back to the customer?: **Date Req'd**.
- Who asked for it / who is the salesperson?: **Requested By** and **Salesperson**.
- What did we quote for this part at 50 pieces?: **Quote Lines**, find the **Part #** row with **Qty** 50 and read **Price Each** and **Ext Price**.
- What price breaks are we offering?: **Quantity & Pricing**, read **Quantity**, **Markup %** and **Price Each**.
- What did we charge this part before?: **Quote History...**; filter by **Customer**, **Revision** or **Quantity**; read **Unit Price** and **Quote / Created Date**.
- Why is a line not quoted?: **Quote Lines**, **No Quote Reason** column (**Pricing** shows "No Quote").
- Was a price typed in by hand?: **Pricing** column shows "Override".
- Did the customer accept the quote?: **Follow-up...**, **Status** (Won, Lost, No response or Open).
- What is the part's build cost?: **Part Build** panel, Value Add Cost, Other Charges and Total Build Cost.
- Find an older quote: **Open...** and search, or type in **Quote #** and pick a suggestion.

## Getting here from other modules

- Master Schedule, **Quotes** tab: select a quote and click **Open in Quote Builder...**, or right-click it and choose **Open in Quote Builder...**.
- Master Schedule, **Calendar** tab: right-click a quote reminder, then **Open in Quote Builder...**.
- **To Do** button: in the **Quotes** section, double-click a quote or select it and click **Open...**.
