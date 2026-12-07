# Material Certificates

Open it: sidebar, **Quality & Tooling** > **Material Certificates**.
Use it for: registering supplier material certificate PDFs, looking up a cert by number,
supplier, material or heat, marking material as used up, and printing QR material tags.

## Layout

- Toolbar across the top with the main buttons (see below).
- Certificate list in the middle, with a search box that filters it as you type.
- **Selected Material / Spec:** under the list shows the full, wrapped material
  description of the selected certificate.
- Entry form at the bottom: **Cert Number**, **Supplier**, **Material / Spec**,
  **Material Tag Line**, **Heat / Lot**, **Notes**, **PDF**, and the
  **Used / Finished - material is no longer available for inspection** checkbox.
- A status line at the very bottom shows the selected record's internal ID and status,
  or hints about what to do next.

## Key columns and fields

- **Cert Number**: the certificate number printed by the supplier. The same number can
  appear more than once (different suppliers or several materials in one packet).
- **Supplier**: who issued the cert. Suggestions come from supplier contacts in the
  Contact Registry.
- **Material / Spec**: the material and specification. The list shows it on one line;
  the full text appears under **Selected Material / Spec:**.
- **Heat / Lot**: the heat or lot number from the cert.
- **Internal ID**: Open ERP's own ID for the record. Use it to tell apart certs with the
  same number.
- **Status**: **Available** or **Used / Finished** (the material is physically gone).
- **Material Tag Line**: a short material description printed on the physical tag. It
  must fit on two lines; a hint next to the field says whether it fits.
- **PDF**: the stored certificate file. Once saved, the PDF cannot be swapped.

## Buttons, menus and right-click actions

- **New Certificate**: clears the form to register a new PDF. Asks first if you have
  unsaved changes.
- **New Material Line...**: for a packet that covers several bars, specs or heats. Select
  an existing cert first; the new line keeps its supplier, cert number and PDF. Enter the
  other material, heat and tag line, then **Save**.
- **Save**: saves the form. If the same PDF/material is already registered, Open ERP reuses
  the existing record instead of making a duplicate.
- **Open PDF**: opens the selected certificate PDF.
- **Show in Explorer**: shows the selected PDF in its folder.
- **Refresh**: reloads the list from the database.
- **Material Label...**: makes a printable QR material tag picture for the selected cert
  (62 x 88 mm, for the Brother label printer). Save your changes first, and the cert needs
  a **Material Tag Line**. A window then shows where the label was saved, including a
  copy in your Downloads folder.
- To mark material as used up: select it, tick **Used / Finished - material is no longer
  available for inspection**, then **Save**. Untick and save to undo. Used certs stay in
  the list but can't be attached to new jobs.
- Existing PDFs cannot be replaced or deleted here; register a corrected cert separately.

## Where to find common answers

- Do we have a cert for heat or lot X?: type the heat number in the search box; the list
  filters on cert number, supplier, material, heat/lot, ID and notes.
- Which certs came from a given supplier?: type the supplier name in the search box, or
  click the **Supplier** column heading to sort.
- What exactly is the material spec on this cert?: select it and read
  **Selected Material / Spec:** below the list.
- Can I still use this material for a job?: check the **Status** column. **Available**
  means yes; **Used / Finished** means it is gone.
- Where is the PDF?: select the cert and click **Open PDF** or **Show in Explorer**.
- Two certs have the same number. Which is which?: compare **Supplier**, **Heat / Lot**
  and **Internal ID**.
- How do I print a material tag?: select the saved cert, check the **Material Tag Line**
  fits, then click **Material Label...**.
- I don't see a cert someone just added: click **Refresh**.

## Getting here from other modules

- **Quality Builder**: in the job information area, **Choose from Registry...** opens the
  **Choose Material Certificate** window. It lists only available certs; pick one and click
  **Use Selected** (or double-click). **Open PDF** previews it. **Scan Material Tag:** with
  **Use Tag** looks up a cert from a scanned QR tag.
- **Material Planner**: **Choose Cert...** (button or right-click on plan lines) opens the
  same **Choose Material Certificate** window; **Clear Cert** removes the link.
- These pickers do not open the Material Certificates screen itself; use the sidebar to
  edit a cert.
