# Quality Builder

Open it: sidebar, **Job Pipeline** > **Quality Builder**.
Use it for: setting up inspection plans (the ballooned drawing and its dimensions),
inspecting parts against them, and printing inspection reports for a PO.

## Layout

The screen has five tabs, used left to right:

- **Job Info**: which PO and quantity you are inspecting, the inspector, date and material
  certificate. Start here.
- **Inspection Plan**: **Inspection Plan Setup** (part, revision, customer, inspection PDF)
  and **Balloon Definitions**, the list of dimensions to check.
- **In Process**: quick checks during the run (**In Process Inspection** and
  **Current Part Results**). These are not saved. With no job loaded it runs a temporary
  stock check from the selected plan.
- **Inspection**: the final inspection, one part and one balloon at a time, in the
  **Current Characteristic** panel.
- **Results**: **Characteristic Summary** for the whole lot and **Recorded Measurements**
  for one part at a time.

## Key columns and fields

- **Scan Traveler:** (Job Info): scan the traveler's code, then **Use Traveler**.
- **PO Number:**, **Quantity:**, **Inspector:**, **Inspection Date:**, **Material Cert Number:**
  (Job Info): the lot being inspected.
- **Part Number:**, **Revision:**, **Customer:**, **Inspection PDF:** (Inspection Plan): the
  part and the drawing used for ballooning.
- **#**: balloon number on the drawing.
- **Nominal**, **+ Tol**, **- Tol**: target size and allowed plus/minus.
- **Type**: how it is checked (for example measured, go/no-go or visual).
- **Description**, **Units**, **Inspection Method**: what the feature is and how to measure it.
- **Asset Tag** / **Asset ID**: the gauge or tool assigned to that balloon.
- **Part ID:** (Inspection): which part of the lot you are on.
- **Balloon:**, **Description:**, **Nominal:**, **Tolerance:**, **Type:** (Inspection): the
  feature to check now. Results show PASS, FAIL, COMPLETE and similar.
- **Balloon**, **Nominal**, **Max Tol**, **Min Tol**, **Average**, **Std. Deviation**
  (Results summary): limits and how the lot measured.
- **Inputs**, **Measurement**, **Result** (Recorded Measurements): each reading for the
  shown part and whether it passed.

## Buttons, menus and right-click actions

- **Choose PO / Inspection...** (Job Info): pick a PO line (**PO**, **Customer**, **Part**,
  **Rev**, **Qty**, **Line**, **Status**). **Open / Prepare** opens its saved inspection or
  offers to prepare a new one. Untick **Hide closed lines** to see closed lines.
- **Choose from Registry...** / **Scan Material Tag:** with **Use Tag**: attach the material
  certificate.
- **New Job**, **Create Job** (becomes **Save Job** once it exists), **Load Job** (opens a
  saved inspection workbook).
- **Select Part...** (Inspection Plan): pick a saved part to load its plan and drawing.
- **Drawing...** menu: **Scan PDF for Dimensions**, **Review Extracted Balloons**,
  **Set Location...**. **Balloons...** menu: **Refresh Balloons**, **Add Balloon**,
  **Remove Balloon**. **Image...** menu: **Set Image...**, **Clear Image**.
- **New Plan**, **Load Plan**, **Save Plan**.
- Inspection tab: **Last Part**, **Next Part**, **Customer Drawing**, **Inspection Drawing**,
  **Assign Equipment...**, **Chime** on/off. **GO** / **NO-GO** for go/no-go checks;
  **Accept** / **Reject** for visual checks. **Next part:** **Button** or **Timer**.
  Ctrl+R retries the current measurement; Ctrl+N goes to the next completed part.
- On a failure, **Inspection Decision** offers **Skip**, **Fail** or **Remeasure (Ctrl+R)**.
- Results tab: **Refresh**, **Generate Report** (full and summary PDF reports beside the
  inspection), **Asset List...** (list of gauges used), **Last Part** / **Next Part**.
- Menu bar **Settings**: **Stock Inspection Images...**, **Measurement Devices...**.

## Where to find common answers

- What are the critical dimensions and tolerances? **Inspection Plan** tab,
  **Balloon Definitions** (**#**, **Nominal**, **+ Tol**, **- Tol**). Use **Select Part...** first.
- Which gauge do I use for a balloon? **Asset Tag** in **Balloon Definitions**, or **Asset Tag:**
  on the **Inspection** tab.
- Is there an inspection already started for this PO? **Job Info** > **Choose PO / Inspection...**;
  **Open / Prepare** loads it if one exists.
- How many parts are in this lot? **Job Info**, **Quantity:**.
- Which material cert / heat went into this job? **Job Info**, **Material Cert Number:** and
  **Material Certificate:**.
- Did the lot pass, and how close to nominal? **Results**, **Characteristic Summary**
  (**Average**, **Std. Deviation** against **Max Tol** / **Min Tol**).
- What did part 3 measure? **Results**, **Recorded Measurements**; step with **Last Part** /
  **Next Part**.
- Where is the customer drawing? **Inspection** tab, **Customer Drawing**.
- Which revision is the plan for? **Inspection Plan** tab, **Revision:**.
- Where is the inspection report? **Results** > **Generate Report** saves it beside the
  inspection and offers a copy in Downloads.

## Getting here from other modules

- No menu in other modules jumps straight here. Saving a traveler in Job Builder
  (**Create Traveler** or **Update Traveler**) prepares the inspection job, so it can then be
  found with **Choose PO / Inspection...** or by scanning the traveler on **Job Info**.
