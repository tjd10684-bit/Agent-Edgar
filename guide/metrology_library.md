# Metrology Library

Open it: sidebar, **Quality & Tooling** > **Metrology Library**.
Use it for: keeping the list of inspection tools (calipers, micrometers, gauges and so on), their asset tags, size ranges and status, and recording every calibration with its certificate.

## Layout

- **Inspection Tools** tab: the only tab. At the top is the **Inspection Tool Inventory** heading with the **Add Tool** and **Refresh** buttons.
- **Find by Asset Tag:** box under the heading: type or scan a tag and press Enter (or click **Find & Edit**) to open that tool.
- Tool list in the middle: one row per tool. Click any column heading to sort by it; click again to reverse. An arrow marks the sorted column. Blank values always go last.
- Bottom bar: a count of tools on the left, **Edit Tool** and **View Details** on the right. Double-clicking a row also opens its details.

## Key columns and fields

- **Name**: the tool's name, often built from category, maker and range.
- **Category**: kind of tool (caliper, micrometer, thread gauge...).
- **Size Range**: the span the tool can measure, e.g. 0-6 in. Blank for comparison tools like dial indicators.
- **Serial Number**: the maker's serial number.
- **Asset Tag**: the shop's own label on the tool, like PREFIX-TYPE-number. Assigned once on save and never changes.
- **Calibration Due**: the date the next calibration is due.
- **Status**: **serviceable** (OK to use), **maintenance** (out for repair or service) or **retired**.
- In a tool's edit window, the **Calibration / Qualification History** list shows every past calibration: **Performed**, **Next Due**, **Performed By**, **Certificate #**, **Offset/Deviation** and **PDF** (shows Attached when a certificate is on file).

## Buttons, menus and right-click actions

- **Add Tool**: opens **Add Inspection Tool**. **Name \*** and **Category \*** are required. The asset tag preview fills in when you pick a category. Click **Save Tool** to save; the tag is given at that moment.
- **Edit Tool**: opens the selected tool for editing. Change details, then **Save Changes**. Calibration dates cannot be typed here; they change only by recording a calibration.
- **Record New Calibration...** (in the edit window): adds a calibration with **Performed On (YYYY-MM-DD) \***, next due date (filled from the tool's interval), vendor, certificate number, offset notes and an optional PDF. Click **Save Calibration**. Older records are never changed.
- **Attach PDF...** / **View PDF** (in the edit window): select a history row first. A certificate can be attached once and not replaced.
- **View Details**: read-only view of every field of the selected tool.
- **Refresh**: reloads the list.
- **Settings** menu (top menu bar while this module is open): **Manage Lookup Lists...** edits the **Categories** and **Manufacturers** dropdown choices; changes save at once. **Asset Tag Prefix...** and **Asset Tag Type Codes...** are for administrators only. **Open Config Folder...** opens the settings folder.
- There are no right-click menus in this module.

## Where to find common answers

- Which tools are due for calibration soon or overdue? Click the **Calibration Due** heading so the earliest dates are at the top.
- When is a tool due, and when was it last calibrated? Open it with **Edit Tool**; the line under **Calibration / Qualification History** shows Last Calibrated and Next Due.
- Who calibrated a tool, and what was the certificate number? **Edit Tool** > history list, columns **Performed By** and **Certificate #**.
- Where is the calibration certificate? **Edit Tool**, select the history row, click **View PDF**.
- I have a tool in hand with a tag. What is it? Type or scan the tag into **Find by Asset Tag:** and press Enter.
- Which tools can measure a 2 in feature? Sort by **Size Range** or **Category** and look for a range covering the size.
- Which tools are out of service or retired? Click the **Status** heading to group them.
- What did a tool measure off by at its last calibration? Check the **Offset/Deviation** column in its history.
- How many tools are there? The count in the bottom-left corner.
- How do I add a new category or manufacturer to the dropdowns? **Settings** > **Manage Lookup Lists...**.

## Getting here from other modules

- None. No other module has a button or right-click item that jumps here; open it from the sidebar.
