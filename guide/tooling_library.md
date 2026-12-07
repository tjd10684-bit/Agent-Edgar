# Tooling Library

Open it: sidebar, **Quality & Tooling** > **Tooling Library**.
Use it for: the catalog of cutting tools and holders with their suppliers and prices, the tool assemblies built for each machine, and tool-wear cost profiles. It does not track stock on hand or reorders.

## Layout

- Top bar: **Import Fusion Library...** and **Refresh**. Fusion 360 stays the master for tool shapes; prices and suppliers live here.
- **Tool Catalog** tab: a search and filter bar, then a list grouped by type and series (click a group to open it), then the **Catalog Item** editor below with **Geometry (inches; 1/4, 6mm ok)** and **Suppliers** boxes.
- **Tool Assemblies** tab: **Machine** filter, **Search**, **Build Sheet PDF...**, then the assembly list, then the **Tool Assembly** editor with its component list.
- **Tooling Churn** tab: list of wear profiles at the top, with the selected profile's consumables underneath.

## Key columns and fields

- Catalog list: **Description**, **Size**, **Preferred supplier**, **Supplier part #**, **Price** (per pack, e.g. "/ 12"), **Used in** (how many assemblies use it), **Check** (OK, or what is missing such as no price or supplier; also shows DISCONTINUED).
- Supplier lines: **Pref** (Yes = preferred), **Supplier**, **Supplier part #**, **Pack**, **Price**, **Price date**.
- Assembly list: **Tool #** (pocket number on that machine, shown as T5), **Assembly**, **Machine**, **Stick-out** (holder face to tip; * means typed over Fusion's value), **Cutter**, **Holder**, **Cost** ("+?" means some prices missing), **Check** (problems such as no holder, wrong collet, discontinued parts).
- Assembly components: **Qty**, **Role**, **Description**, **Size**, **Supplier part #**, **Supplier**, **Each**, **Ext** (qty x each), **Note**.
- Churn profiles: **Profile**, **Operation type**, **Consumables**, **Assigned %**; consumable rows show **$/piece**, **Life/edge min**, **Usage %**, **$/part**.

## Buttons, menus and right-click actions

- Catalog filter bar: **Search** (words, supplier or part #; typing just a size like .201, 13/64 or 5mm also finds nearby diameters), type and series dropdowns, **Needs info / no price**, **Show discontinued**, **Types & Series...**, **Expand All**, **Collapse All**.
- Catalog editor: **New Item**, **Save**, **Duplicate**, **Delete**. Delete is blocked for items used in an assembly; it lists them instead. Tick **Discontinued (keep the record, hide it from new assemblies)** to retire an item.
- Suppliers box: **Add...**, **Edit...**, **Remove**, **Set Preferred**.
- Right-click a catalog item: **Used In** (jump to an assembly) and **Where Used...** (list with **Go to Assembly**).
- Assembly editor: **New Assembly**, **Save**, **Duplicate**, **Delete**; components: **Add Component...**, **Edit...**, **Remove**, **Move Up**, **Move Down**, **Open in Catalog**. Right-click a component for the same choices.
- **Build Sheet PDF...**: one page per selected assembly; tick **Include cost** to add prices. Saved to the ERP folder and opened.
- Churn: **New Profile**, **Save**, **Duplicate**, **Delete**, **Add Consumable...**, **Update Prices from Catalog**, **Calculate % from Fusion Times**.
- Switching records or leaving with unsaved edits asks whether to save first.

## Where to find common answers

- Do we have a .201 drill or a 1/4 end mill? **Tool Catalog**, type the size in **Search**; the note beside the filters names the nearest item.
- Who do we buy a tool from and what does it cost? Select it in **Tool Catalog**; see the **Suppliers** box (preferred marked Yes).
- Which tools are missing a price or supplier? **Tool Catalog**, tick **Needs info / no price**, read **Check**.
- Which assemblies use this cutter or holder? Right-click it in **Tool Catalog** > **Used In** or **Where Used...**.
- What tools are set up on a machine? **Tool Assemblies**, pick the **Machine**; **Tool #** shows the pocket.
- What is the stick-out for a tool? **Tool Assemblies**, **Stick-out** column.
- What does an assembly cost? **Tool Assemblies**, **Cost** column, or the totals line in the editor.
- Which tool do I use for a job? This module has no per-job tool lists; search **Tool Assemblies** by tool or machine name.
- How do I print a setup sheet for the bench? **Tool Assemblies**, select assemblies, **Build Sheet PDF...**.
- How many tools do we have in stock / when to reorder? Not tracked here.
- What tool-wear cost goes into a part's estimate? **Tooling Churn**, select the profile; **$/part** per consumable.

## Getting here from other modules

- None. No other module jumps here directly. Part Builder's **Tooling Churn...** button copies a profile made on this module's **Tooling Churn** tab into a part.
