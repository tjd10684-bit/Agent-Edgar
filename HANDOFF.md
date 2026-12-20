# Edgar handoff: researching a price hold

## Start here next session

Discuss whether to keep a **pricing summary and projections file for each part
and revision**. The aim is to reopen last year's decision, see what it rested on,
and update only what changed. This is a proposal, not a feature Edgar has today.

1. Agree on one review entry: decision year and date, customer selling tier,
   demand period, supplier quote breaks and expiry, dated cost evidence, explicit
   assumptions, excluded costs, and the user's decision and rationale. Decide
   where it belongs and how to preserve earlier projections alongside actuals.
2. Replay a worked example with the user. Compare buying now versus later and
   include a case with scrap or unsold stock. Agree on units, rounding and what
   to show when a required input is missing before treating the formula as stable.
3. Then discuss a small **Open ERP calculation helper**. Give it the agreed
   inputs and return the same cost breakdown, margin and warnings to Edgar,
   the saved projection and the printable report. Edgar can gather evidence
   and explain differences without spending tokens redoing the arithmetic.

## Running tool plan

These are capabilities the workflow needs, not eight approved new tools.
Start with existing routing, Crystal Ball, blanket/release, record navigation
and screen-guide tools. A routing read intentionally omits costs. Before adding
commercial reads, inspect the existing Open ERP service for permissions, file
scope, initialization writes, dependencies, error handling and snapshot safety.

| ID | Capability | What Edgar must distinguish or confirm |
| --- | --- | --- |
| PR-01 | Read a user-selected workbook, quote, document or screenshot. | Keep the source row or page, revision, date, currency and units. Separate a selected subtotal from a quantity break; confirm unclear figures. |
| PR-02 | Find customer demand and selling prices by order line. | Separate quotes, bookings, due quantities, shipments and invoiced prices. State the date basis; consolidate by distinct PO for a mean order size. Do not double-count blanket releases or substitute a recent median for the mean. |
| PR-03 | Read current and historical costs with evidence. | Flag a bought-in step with a zero or missing cost for review. Separate modeled charges, supplier prices and actual job costs. Verify a quote snapshot belongs to the part on the line. |
| PR-04 | Research CPI and comparable market indices. | Keep the source, geography, period and publication date. Distinguish an observed index from a user-selected inflation assumption. Keep internal identifiers, prices and attachments out of public searches. |
| PR-05 | Compare demand, purchasing and price-hold scenarios. | Keep booked demand separate from forecast demand, customer selling tiers separate from supplier buy tiers, and purchased blanks separate from saleable units. Compare total cash, unit cost, remaining stock and modeled margin. |
| PR-06 | Identify a likely supplier from a routing abbreviation. | Cross-check registry aliases or initials against supplier expense lines for the part. Show the evidence and alternatives; an abbreviation is not a confirmed match. |
| PR-07 | Open a supplier website in the default browser. | Prefer a verified saved website; otherwise search by supplier name only. Show the exact HTTPS address for the user to select before opening a new window. Saving a site is a separate write. No login, upload or order. |
| PR-08 | Propose a purchased-component cost correction. | Preview source, package price, package count, assembly quantity and configured markup. Reject stale proposals. The user reviews and saves in Part Builder; Edgar does not apply the change. |

### When a historical cost can be called an actual

Follow the invoice line to its exact customer PO line, inspection workbook and
registered material certificate. Then look for a receiving line or packing slip
that ties that lot to the company's own supplier order and expense line. **Stop
at the last verified link.** Several jobs can share a certificate, and a PO on
the certificate can belong to the supplier's supplier. Without the receiving
link, a part-matched expense is historical part pricing, not proof of what that
job cost. Identify the missing document instead of guessing.

### Calculation and output checks

- Start with the price at the customer order tier the user selected. A larger
  supplier batch changes the cost basis, not the customer's selling tier.
- Show which costs are still exposed to inflation. Do not inflate a fixed
  purchase again. Distinguish raw supplier cost from a Part Builder markup.
- Modeled margin = `(selling price - modeled unit cost) / selling price`.
  Compare margins in percentage points. Never count scrapped or unsold blanks
  as sales. Missing freight, setup or inspection costs stay visible.
- Offer a concise one-page PDF named `<part number> price analysis <year>.pdf`.
  Preview the destination in the verified revision folder, outside `DRAWINGS`
  so the report is not listed as a manufacturing drawing. Confirm replacement.
- Record the user's decision separately from the estimate. A decision to hold
  is not an edit to a price, a supplier order or a message to the customer.

The full worked example and supporting commercial records belong in private
storage, not this repository. No new runtime capability or permission is granted
by this handoff.

## Future upgrade: voice activation for desktop Edgar

This is a research item, not an approved implementation. The desired flow is to
say "Hey Edgar" (or the equivalent of Voice Access's "Switch to Edgar"), bring
the existing Edgar window forward, focus its message box, dictate a question,
review the text, and send it. Keep tool approvals as deliberate user clicks.

- First test Windows Voice Access with a microphone. Its wake phrase is fixed
  ("Voice access wake up"); once listening, test its built-in app-switch command
  and whether it can reliably focus Edgar's message box. It supports offline
  recognition after the language files are installed.
- If Voice Access cannot focus the text box, evaluate a small external Windows
  helper such as AutoHotkey to activate the existing Edgar window and focus the
  entry. Do not launch a second Edgar instance.
- If a custom wake phrase is needed without Voice Access, evaluate Dragonfly
  with Windows Speech Recognition or Vosk (Apache-2.0 model) for a local,
  limited command grammar. Confirm microphone behavior, false activations,
  focus reliability, privacy, and dependency licenses before choosing.
- Do not use openWakeWord's pre-trained models or standard custom-training
  dataset for business use without checking commercial permission: its code is
  Apache-2.0, but those assets are CC BY-NC-SA 4.0. Ask the author about a
  commercial license or choose assets with compatible licenses.

No microphone-based test has been completed. Keep voice activation off by
default if implemented, and never let wake detection itself submit a message
or approve an Open ERP action.

## Desktop Copilot sign-in

On another computer, run `copilot login` there before starting Edgar. The
desktop app checks the Copilot account before saying **Ready**. Pairing with
Open ERP is separate and can succeed even when Copilot isn't signed in.

In `desktop/edgar_desktop/brain.py`, keep the Copilot client's default account
directory: SDK empty mode disables the Windows credential store, and overriding
the runtime directory hides the CLI account. Set Edgar's working and config
directories on the **session** instead. Keep the custom-tool allowlist and
approval handler for both providers. The in-house client stays in empty mode
with GitHub sign-in disabled.

Verified that a live Copilot prompt returned `OK` in a temporary chat without
tools or an ERP connection. Separately checked that switching providers exposed
only Edgar's 16 tools. A live supplier-page approval is still untested.

## Built but switched off: remembered approvals for desktop Edgar

Goal: approvals like VS Code chat's, which can be given once, for the session,
for the workspace or always. The desktop window now has this built, with the
remember buttons visible but greyed out. Nothing is remembered yet.

- The approval dialog replaces the old Yes/No box. **Allow** and **Don't Allow**
  work as Yes and No did. **Allow for this chat**, **Allow for this database**
  and **Always allow** are greyed out with a note that remembering isn't
  switched on. **Settings** has a greyed-out **Forget Approvals** button.
- Each desktop tool has an approval kind (`ToolSpec.approval` in
  `desktop/edgar_desktop/tools.py`). `desktop/edgar_desktop/approvals.py` limits
  how long each kind may be remembered:

| Kind | Tools | May be remembered for |
| --- | --- | --- |
| local | Screen guide | Runs without asking |
| read | Jobs, blankets, PO materials, timestamps, part steps, contacts, ordered together, Crystal Ball numbers, listing documents | This chat |
| show | Opening a module, record, part or document; showing parts in Crystal Ball | This chat, this database, always |
| web | Supplier pages, per website | This chat, always |
| propose | Future step edits and Gmail drafts | This chat |
| save | Future Material Planner lines | Never; always asks |

- A tool without a kind asks every time. Chat approvals end with **New Chat**
  or a settings change and apply only to the database they were given for.
  Database and always approvals would be saved in
  `%LOCALAPPDATA%\Edgar\desktop-approvals.json`. A saved approval stops counting
  if its tool's kind no longer allows that scope.
- Edgar keeps this memory itself and always answers the Copilot SDK with
  approve-once. SDK 2.0.8 has experimental session and location approvals, but
  they remember a tool by name only, so they couldn't end on a database change
  or remember a website.
- Fixed at the same time: desktop supplier pages were registered with
  `skip_permission`, which the SDK documents as bypassing the prompt. Now only
  local tools skip it, so supplier pages ask first and show the exact address.
  Tests cover this; it hasn't been tried in a live Copilot chat yet.

To switch it on:

1. Review the table. In particular: should opening a file allow **Always
   allow**? Database approvals are keyed by the database name Open ERP reports
   when pairing, so two snapshots with the same name would share them.
2. Set `SCOPED_APPROVALS_ENABLED = True` in `approvals.py`.
3. In a live Copilot chat, try each button, **New Chat**, reconnecting to
   another database, **Forget Approvals**, and a supplier page.
4. Update the README's desktop section.

VS Code already offers its own scopes for Edgar's tools, so VS Code could
auto-approve `#edgarMaterialPlan`, the one tool that saves. Nothing was changed
there. Before relying on approvals, check whether VS Code's
`chat.tools.eligibleForAutoApproval` setting (`"edgarMaterialPlan": false`)
keeps it asking, and whether the extension can set that itself.
