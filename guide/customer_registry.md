# Contact Registry

Open it: sidebar, **Business Operations** > **Contact Registry**.
Use it for: keeping the master list of customer and supplier companies: address, phone, email, contact code, default terms, the people you deal with, and agreement documents.

## Layout

- Toolbar (top): **New Contact**, **Save**, **Delete**.
- **Contact Registry** list (left): **Search:** box and a table of every company. Inactive companies are gray and always listed below active ones. Click a row to load it on the right.
- **Contact Info** form (right): the company's details, the **Relationship:** checkboxes, then two boxes:
  - **Agreements and Documents**: **Documents...** button and a line saying how many documents are in the company's folder.
  - **Contact People**: the people at that company, with their own buttons.

## Key columns and fields

- List columns: **Name**, **Code**, **Relationship** (Customer, Supplier, or both), **Status** (Active or Inactive), **City**, **State**, **Phone**. Click a heading to sort.
- Form: **Name**, **Contact Code** (short code like "SMT", used in folder names and customer invoice numbers), **Street Address**, **City**, **State**, **Zip**, **Phone**, **Email**, **Default Terms** (e.g. NET45; new invoices start with it, blank means NET30).
- **Customer** / **Supplier**: tick one or both. Only active customers appear in other screens' Customer dropdowns; active suppliers appear in supplier choices.
- **Inactive**: keeps the company on record but out of dropdowns; old jobs, quotes and invoices still work.
- Contact People columns: **Name**, **Title**, **Role**, **Phone**, **Email**, **Flags** (Primary, Attn, Inactive).

## Buttons, menus and right-click actions

- **New Contact**: clears the form for a new company (Customer is ticked by default).
- **Save**: saves the form. If someone else changed the record meanwhile, it asks whether to keep yours, load theirs, or keep editing.
- **Delete**: asks first. Refused if any record uses the company; the message lists what uses it and suggests marking it Inactive.
- Clicking another company or **New Contact** with unsaved edits asks whether to save first.
- **Documents...**: opens the company's document folder window (save the company first). You can also drop files onto the screen.
- Contact People buttons (each saves right away; the company needs a **Name** first):
  - **Add...** / **Edit...** (or double-click a person): dialog with **Name**, **Title**, **Role**, **Phone**, **Email**, **Primary contact**, **Attn on invoices**, **Inactive (no longer there; kept for the record)**, then **OK**.
  - **Remove**: asks first; to keep someone on record, edit and tick Inactive instead.
  - **Set Primary**: makes the selected person the main contact (only one per company).
  - **Attn on Invoices**: makes the selected person the "Attn:" on new invoices (only one). If none, invoices use the primary contact.
- **Contact Registry** menu: no actions yet.

## Where to find common answers

- What's a customer's phone or email? Type part of the name or code in **Search:**; read **Phone** in the list or **Email** in the form.
- Who do we talk to there? Select the company; see **Contact People** (**Title**, **Role**, **Phone**, **Email**).
- Who gets invoices? **Contact People**, **Flags** column shows Attn (or Primary if no Attn).
- What are their payment terms? Select the company; read **Default Terms**.
- What's their address? **Street Address**, **City**, **State**, **Zip** on the form.
- Is this company a supplier? **Relationship** column in the list.
- Why isn't a customer in a dropdown? Check **Status** is Active and **Customer** is ticked.
- Where are the NDA or agreements? Select the company, **Documents...**.
- What's the code for invoice numbers? **Code** column / **Contact Code** field.
- Which customer does a code mean? Enter it in **Search:** and compare **Code** with **Name**. Edgar can check names and codes before searching, including inactive customers, and asks when a match is uncertain.

## Getting here from other modules

- None.
