# Job Builder

Open it: sidebar, **Job Pipeline** > **Job Builder**.
Use it for: turning customer PO lines into jobs with printed travelers. Pick a PO, pick a
line, check the steps that came from the part's build, then create the traveler and print it.

## Layout

- Top bar: **Find PO** search box, **Choose PO...** and **Refresh**. When the screen opens it
  loads the newest open PO automatically.
- **PO Lines - select a line to review**: every line on the chosen PO, with a **Search:** box.
- **Job Info - from selected PO line (read-only)**: **PO #**, **Customer**, **Part #**,
  **Revision**, **Quantity**, **Due Date**, a stock-on-shelf line and **Update Stock...**.
  These come from the PO; change them in PO Builder, not here.
- A status message under Job Info tells you if the traveler is ready, missing or out of sync.
- **Assembly Components**: only shown for assemblies; lists made and purchased components.
- Action buttons: **Create Traveler** (or **Update Traveler**), **Generate PDF**,
  **Component PDF...**, **Traveler Packet...**.
- **Operation Review**: the traveler's steps in order.

## Key columns and fields

- **Part #**, **Revision**, **Qty**, **Due Date** (PO Lines): what the customer ordered and when.
- **Stock** (PO Lines): parts counted on the shelf. "covers" means the count covers the line,
  "part" means it covers only some, "No count" means nobody has counted it, "(old)" means the
  count is more than 30 days old.
- **Traveler** (PO Lines): "Not created", "Saved traveler" or "OUT OF SYNC" (the PO or build
  changed since the traveler was saved).
- **Type** (Assembly Components): Manufactured (we make it) or Purchased (we buy it).
- **Part / Requirement**, **Rev**, **Required Qty**: the component and how many are needed.
- **Due Date** (Assembly Components): when a made component is due. Double-click to change.
- **Readiness**: Open or Complete for made parts; Needed or Received for bought parts.
  Double-click Needed/Received to switch it.
- **Step**, **Op Type**, **Description**, **Value Add** (Operation Review): step number, kind
  of work, the instructions printed on the traveler, and whether it is value-add work.

## Buttons, menus and right-click actions

- **Choose PO...**: opens **Choose PO for Traveler Review** with **PO / Release**,
  **Customer**, **Received**, **Type**. Fully closed POs and blankets are not listed.
- **Refresh**: reloads the current PO and line.
- **Create Traveler**: saves the job and traveler for the selected line. It becomes
  **Update Traveler** once saved; updating asks to confirm and keeps saved step
  instructions unless the part or revision changed. Saving also prepares the inspection
  job in Quality Builder.
- **Generate PDF**: prints the traveler to PDF in the job's folder. Disabled while out of sync.
- **Component PDF...**: select a made component in **Assembly Components** first, then print
  its own traveler.
- **Traveler Packet...**: gathers the traveler PDF with the part's drawings and other saved
  documents into one PDF. Generate the traveler PDF first.
- **Update Stock...**: enter the shelf count for this part (blank clears it; dated today).
  Needs Crystal Ball permission.
- If a line has no matching part build, a "Relink to existing part" link or a "Please choose
  existing part" list appears; it asks before changing the link.
- Drop files onto the screen to file them in the job's documents (traveler must be saved).
- Menu bar **Job Builder** has no settings yet.

## Where to find common answers

- When is this job due? Pick the PO, select the line; **Due Date** in PO Lines or Job Info.
- How many do we need to make? **Qty** in PO Lines, or **Quantity** in Job Info.
- Has a traveler been made for this line? **Traveler** column in PO Lines.
- Why can't I print the traveler? Read the message under Job Info; "OUT OF SYNC" lists what
  changed. Click **Update Traveler**, then **Generate PDF**.
- What are the operations on this job? **Operation Review**, in step order.
- Do we already have parts on the shelf? **Stock** column, or the stock line in Job Info.
- Find a PO by number or customer: type in **Find PO**, or **Choose PO...** and use **Search:**.
- Find one line on a long PO: type the part number in the **Search:** box above PO Lines.
- Are the purchased parts for the assembly in? **Assembly Components**, **Readiness**
  (Needed or Received), and the "Ready: x of y" line below it.
- When is a sub-assembly component due? **Assembly Components**, **Due Date**.

## Getting here from other modules

- Master Schedule, **Schedule** tab: right-click a line, or the **Open...** button, then
  **Open in Job Builder...** (not for blanket lines). Job Builder opens on that PO line.
- Master Schedule, **Board** tab: select a card, then **Job Builder...**.
