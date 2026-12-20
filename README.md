# Edgar - Open ERP companion

Edgar is an experimental Open ERP companion, available as a separate VS Code
extension or a [desktop chat window](#desktop-window-prototype). He answers
questions about jobs, purchase orders, quotes and Part Builder routings, and, when
you approve, can navigate Open ERP, propose step edits, add lines to the Material
Planner and draft emails in Gmail. He never opens a database for writing himself,
and he never sends email: you click **Send**.

The [Edgar agent profile](.github/agents/edgar.agent.md) gives him a casual,
concise voice and guidance for handling uncertainty. Select **Edgar** in
Copilot Chat with this project open to use it; it does not change existing
general-agent chats or replace the extension's tools and approval checks.

For the proposed pricing-research tools and next session's discussion of
per-part projections, see the [pricing research handoff](HANDOFF.md).

The `#edgarBusinessData` tool also supports filtered purchase-order lines, sent
quote follow-ups and part order history. It accepts structured filters, not SQL;
employee and pay fields and free-text notes are not exposed by this tool.

The `#edgarJobs` tool queries jobs and production schedule through the opt-in,
read-only Agent API in a running Open ERP window. It supports due windows,
work-center, customer, part and status filters, and status counts. It does not
replace the existing example/snapshot tools.

`#edgarRecordTimestamps` can find, for example, the latest created quote or
invoices updated in the last five days, as well as timestamps for parts, POs,
jobs and other supported records. The result distinguishes creation, last update
and other recorded events; last update is not a full edit history. Dates are
local to the Open ERP computer, while "last five days" is a rolling 120 hours.
Each read requires approval and the relevant module permission. Time Tracker
shows only your sessions unless you are an administrator. Employee Registry and
inspection workbooks are not searched. Edgar can open an exact saved part, PO,
quote or invoice from a result; opening a job shows its customer PO line, not
necessarily that exact job.

For customer-filtered searches, Edgar first checks names and codes in the
Contact Registry, including inactive customers. A unique exact name or code
is used automatically; close matches need your clarification rather than being
reported as zero records. In paired Open ERP, this check needs Contact Registry
permission and a current Agent API. Example and snapshot searches use the
registry in the selected file, not a separately paired database; snapshot reads
do not enforce the running Open ERP user's permissions. If you ask to search text
as entered, Edgar explains that the name is unverified or may match differently.
Records saved under older or alternate customer names may still be missed.

When counting new parts by creation date, the timestamp tool counts saved
Part Builder records, including revisions; it does not necessarily count
distinct part numbers or first orders. Missing or invalid timestamps can affect
the count.

The `#edgarPartOperations` tool reads a part's saved Part Builder steps and
bar/plate stock sizing through the same Agent API, for questions such as "What is
the cut size for P-10?". Prices and costs are omitted.

`#edgarBlankets` reads a blanket PO's saved parts, balance lines and releases,
including closed releases, and explains remaining-unreleased and open-release
quantities. It flags unmatched releases and quantity problems. Its totals use the
same calculation as Master Schedule: they do not independently verify the
customer's original PO or unsaved screen changes. Invoice quantities are read,
but prices and amounts are not.

If you explicitly ask Edgar to show you a matching build, `#edgarOpenPart`
navigates the running Open ERP window to that build. Edgar confirms the action
in chat, and Part Builder retains its existing prompt before discarding unsaved
changes. This opens the part but does not yet highlight a particular step.

To show where an answer lives, `#edgarOpenModule` switches the running Open ERP
window to a module, such as Material Planner or Master Schedule, as if you picked
it in the sidebar. After answering a lookup question, Edgar opens the module or
record for you (you still approve each call) and tells you where the answer is on
that screen, so you can find it yourself next time. Tell him "just tell me" or
"I know where that is" and he stops for that kind of question. He opens the module but
not a specific record, so he tells you what to look for there. Work in other
modules stays on screen, and **Back** returns you. Employee Registry is never
available, and Open ERP refuses modules you can't use.

`#edgarScreenGuide` is how Edgar knows the screens. The [guide](guide/) folder
has one short page per module (plus `open_erp.md` for the main window) covering
its layout, key columns, buttons, right-click actions and where common answers
are. Edgar reads one page at a time, only when he needs it. Bold words are exact
on-screen labels; when Open ERP's screens change, update the page too.

`#edgarOpenRecord` goes one step further: it opens a saved PO in PO Builder, a
quote or invoice in its builder, or a customer PO line in Job Builder. If the
number matches more than one order or line (for example, several releases of a
blanket PO), Edgar asks which one you mean. The builder still asks before
discarding unsaved work, and nothing is changed.

For questions like "show me groups of parts frequently purchased together in the
last 3 years", `#edgarOrderedTogether` finds groups of a customer's parts that
appear together on at least three different POs or releases (by line due date;
ask for "same due date" to include separate POs due the same day, or for a
higher minimum). `#edgarCrystalBall` then shows those parts in Crystal Ball's
Projections, using the same filter as Master Schedule's **Show in Crystal
Ball**; its banner says "From Edgar" and **Clear Filter** restores your view.
`#edgarCrystalBallNumbers` reads the numbers on those Projections rows (stock and
when it was counted, yearly quantities, 3-year average, pace and short), so you
can ask "how many do we have in stock?" without reading them off the screen.
Prices and revenue aren't included. All three need Crystal Ball permission and
change nothing.

If you ask Edgar to change an existing build step (its description, Op Type,
Total Min. or work-center override), `#edgarEditStep` opens that part in Open ERP,
selects the step and fills in Part Builder's normal **Edit Build Step** dialog
with the proposal. You review, adjust or cancel it there. Edgar never saves: the
change stays unsaved until you click **Save** in Part Builder. Prices and line
charges can't be changed, and steps can't be added, removed or moved.

Ask Edgar to list the materials on a PO. It reads all saved lines, including
closed lines, and shows the stock and material purchasing steps currently
recorded in Part Builder. This isn't verified historical usage or a full BOM.
Specify the release if you want a particular blanket release.

If you ask Edgar to open a supplier part recorded on a PO line or in a step, such as the stock note
`MMC 9083K47 >> 6FT >> 159.00`, `#edgarSupplierPart` opens that supplier's page for
the part number in your default web browser after you confirm the web address.
In VS Code, Edgar only opens suppliers listed in the **Edgar: Supplier Links** setting
(`edgar.supplierLinks`). Each entry maps the name or code used in Open ERP notes to
an `https://` address containing `{part}`; McMaster-Carr (`MMC`) is included by
default and also works in desktop Edgar. Edgar skips lines without a clear supplier
and catalog number; it can't read the page, add to your cart, or place orders.
The PO materials lookup recognizes a McMaster-Carr catalog number on a purchase
step or in the note immediately after it, without including the note's lengths
or prices in the catalog reference.

If you ask Edgar to put open order lines into the Material Planner,
`#edgarMaterialPlan` adds them to this week's plan, named like
`2026-49 Material List` (ISO week), and creates it if needed. Edgar lists every
PO line, and the material if you gave one, in the confirmation. After you
approve, Open ERP builds the lines exactly like **Add from PO**, takes max cut
and bar length from each part's Part Builder bar stock entry, and **saves the
plan directly**. Lines already in the plan are skipped. Open ERP refuses, and
saves nothing, if a line is missing, closed or ambiguous, or if Material Planner
has unsaved changes to that week's plan.

Edgar can draft emails for you to send from Gmail. Ask something like "email
the quote Q-1234 to the buyer at Acme". Edgar finds addresses in the Contact
Registry with `#edgarContacts` (or uses addresses you type), and
`#edgarDocument` selects the saved quote or invoice PDF in File Explorer.
Nothing is created or changed. `#edgarEmail` then shows you the full draft and,
after you approve, opens a Gmail compose window in your default browser. Gmail
links can't attach files, so drag the selected PDF into the draft, review it
and click **Send** yourself; Edgar never sends email. If you're signed in to
several Google accounts, set **Edgar: Gmail Account** (`edgar.gmailAccount`) to
the one Edgar should use. Contacts need Contact Registry permission, and PDFs
need Quote Builder or Invoicing permission. If a PDF hasn't been generated yet,
generate it in Open ERP first.

If you ask Edgar for a file from a saved part, PO, job or customer, such as a
drawing, CNC program, inspection plan or traveler, `#edgarListDocuments` lists
the files in that record's document folder: names, dates and sizes only.
`#edgarOpenDocument` then opens the one you choose with the program Windows uses
for that file type, after you approve that exact file. Edgar never sees what's
inside. Only document types such as PDFs, Office files, text files, pictures,
saved emails, drawings and CNC programs can be opened; programs, scripts and
shortcuts can't. Folders that belong to another record, such as a part's job
folders, are left out so you can ask about that record instead. Open ERP never
creates a folder for this; a record whose **Documents** window has never been
opened may not have one yet. Each kind needs that builder's permission: Part
Builder, PO Builder, Job Builder or Contact Registry.

## Try it

1. Install Python 3 and make `python` available on Windows' PATH. Install VS Code
   and sign in to a Copilot account with an available chat model.
2. Open this folder in VS Code. Press **F5** to launch the Extension Development
   Host. If VS Code asks how to debug, choose **VS Code Extension Development**.
   Open this folder in the new window too, if it isn't already open there.
3. In that new window, run **Edgar: Select Open ERP Example Database** from the
   Command Palette and choose the example SQLite database. Create or open it
   using **Example Database...** in Open ERP's startup database window. Its usual
   location is `Documents\Open ERP Example\Example.sqlite3`.
4. Open a new Copilot Chat, select **Edgar** in the agent picker, and enable the
   Edgar tool if needed. Ask:
   `Use #edgarHighestQuantityJob: What outstanding job has the highest quantity?`
   Approve the tool invocation when prompted.
   To find the next PO, ask `Use #edgarNextDuePO: What is the next PO due?`
   For broader questions, try `Use #edgarBusinessData: Which quotes need follow-up?`

This is a prototype, not an installed or packaged extension. It uses a fixed SQL
query, not model-generated SQL. SQLite opens the database read-only, and Edgar
checks the Open ERP example marker on every example-mode query. A marker is not a guarantee
that a database contains only fictional data: don't select an example database
that you have filled with confidential data. The answer's job details are sent
to the chat model/provider; review your provider's privacy policies. Other tools
available to the agent are separate from Edgar and may have broader permissions.

The highest-quantity query considers saved jobs on open, non-blanket customer-order lines and
their manufactured component jobs. It follows Master Schedule's production
completion rules, excludes completed or delivered jobs and closed parent lines,
and shows all ties up to 100. PO lines without a saved job are not included.
Duplicate root jobs are flagged. Values come from the saved schedule data, which
may be incomplete or out of date. The result uses the current order-line quantity
for customer-order jobs and the saved job quantity for components.

The next-PO query finds the earliest due open PO line still awaiting delivery,
including overdue lines, production-complete lines and lines without a saved job.
It excludes delivered and closed lines, blanket balances and internal component
jobs. It reports tied lines (up to 100), and counts lines with missing or invalid
dates that cannot be ranked. Days overdue use the computer's local date.

The business-data tool can filter by customer, part, revision and inclusive due
or follow-up date ranges. PO results default to lines awaiting delivery; quote
results default to open, sent quotes and contain one row per quoted line.
Date-filtered results exclude undated or invalid dates. Part history requires a
part number and includes closed PO lines and Crystal Ball annual history; it does
not include every type of part event. Results are limited to 100 per list and
explicitly flag truncation. Different customers or revisions must not be merged.

## Open ERP Agent API

To pair with the running Open ERP development window:

1. In Open ERP, open **Master Schedule** once, then choose **Database > Agent API...**.
   Review the displayed database path and enable this only for the training snapshot.
   Open ERP does not verify that a selected database is a snapshot.
2. In Edgar's Extension Development Host, run **Edgar: Connect to Open ERP Agent API**.
   Enter the loopback endpoint and one-time code displayed by Open ERP. Confirm the
   privacy warning.
3. Ask a schedule question, such as `Use #edgarJobs: Which jobs are overdue or due this week?`
   Approve the tool call. Use `group_by: status` for counts, or filters such as a
   customer, part, revision or work center. For routings, ask
   `Use #edgarPartOperations: What is the cut size for P-10?`. Part operations need
   Part Builder permission in Open ERP. To show a specific matching result, ask
   `Use #edgarOpenPart to open this part in Open ERP.` Approve the tool call and
   confirm in Open ERP if it warns about unsaved changes. To change a step, ask
   `Use #edgarEditStep to change step 3's description to CUT TO 0.520 - 0.580.`
   Approve the tool call, review the Edit Build Step dialog in Open ERP, then click
   **Save** in Part Builder to keep it.
4. Run **Edgar: Disconnect from Open ERP Agent API** when finished, or stop the API in
   Open ERP to revoke access.

The API reads the already-open SQLite database through Open ERP's schedule and Part Builder
models. Part-opening requests are handed back to Open ERP's UI thread and use its regular
navigation/unsaved-changes flow.
It does not run migrations or expose arbitrary SQL. Timestamp results omit
prices, amounts, pay, session notes and file paths; permitted Time Tracker
results include employee names and session times. Only `#edgarDocument`,
`#edgarListDocuments` and `#edgarOpenDocument` return file paths, and none of
them return file contents. Open ERP checks each module's permission (Master Schedule,
Job Traveler for component jobs, Part Builder, PO Builder, Material Planner, Contact Registry,
Quote Builder or Invoicing). The endpoint only listens on
`127.0.0.1`; pairing lasts 10 minutes and the client session expires after 30 minutes
idle. Open ERP must have prepared Master Schedule's tables through its normal workflow.
This is not OS-level security: software running as the same Windows user may access
files and process memory. Query results are sent to the selected chat model.

## Desktop window (prototype)

`desktop\Start Edgar.cmd` opens Edgar in his own Qt window, styled like Open ERP's
Qt client. He docks beside Open ERP's main window (or just inside its right edge
when Open ERP fills the screen); docking follows the Tk client's main window only.
Turn off the **Dock beside Open ERP** switch to move the window freely. The first
run creates `desktop\.venv` and installs PySide6, the GitHub Copilot SDK and the
Open ERP Agent SDK from `..\..\Open-ERP-Agent-SDK\python`; set `EDGAR_AGENT_SDK`
to use another path. Python 3.11 or newer is required.

To use your Copilot subscription, sign in on **each computer** with
[`copilot login`](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/authenticate-copilot-cli)
in a terminal, then start Edgar. Signing in to VS Code alone isn't enough.
For an in-house model, choose **Settings > OpenAI-compatible server** instead.
That option doesn't require a GitHub sign-in.

Edgar follows Open ERP's **View > Dark Mode** setting, including changes while
both windows are running. When only the Qt client is open, he follows its
setting; otherwise he follows the Tk client's. The launcher installs Open ERP's
shared theme library from `..\..\Open-ERP-DEV\libs\qms_common` when available;
set `EDGAR_OPEN_ERP_COMMON` to use another path. Without that library, the
desktop window uses Qt's default appearance.

With an Open ERP development version that includes the assistant launcher:

1. Choose **Database > Assistant Program...** and select this repository's
   `desktop\Start Edgar.cmd`. Open ERP remembers the program on this computer.
2. Choose **Database > Start Assistant**. Review the Agent API confirmation and
   check that the displayed database is your intended training snapshot.
3. Edgar opens and pairs automatically. If the previous pairing code has already
   been used or expired, Open ERP asks before restarting the API.

These menu items require Master Schedule permission. On older Open ERP versions,
start the desktop window directly and use **Connect** instead.

- **Connect** pairs with Open ERP's Agent API, as in VS Code. The token is
  kept in memory only, and Edgar disconnects when the window closes.
- **Settings** chooses the chat model: your signed-in GitHub Copilot account,
  or an OpenAI-compatible server such as Ollama. API keys are not saved.
- Both providers get only Edgar's tools, not general shell or file tools.
  Each Open ERP tool and supplier page asks **Allow** or
  **Don't Allow** first; only the screen guide runs without asking. Buttons to
  remember an approval are shown but switched off (see [HANDOFF.md](HANDOFF.md)).
- Tool names, descriptions and schemas come from `package.json`, the personality
  from `.github\agents\edgar.agent.md` and the screen guide from `guide\`.
- The window supports the screen guide, jobs, PO materials, blanket reconciliation, record timestamps, part steps, contacts,
  ordered-together groups and Crystal Ball numbers, showing modules,
  records, parts and Crystal Ball filters, and listing and opening files in
  record folders. Step edits, Material Planner lines, showing saved quote and
  invoice PDFs in File Explorer and Gmail drafts are still VS Code only.
- The Copilot client uses the CLI's account settings but keeps Edgar's chats
  and tool results under `%LOCALAPPDATA%\Edgar\copilot`, separate from CLI
  chats. The in-house client runs in empty mode with GitHub sign-in disabled.

## Live-data snapshots

Use **Edgar: Select Open ERP Live-Data Snapshot** to explicitly select a separate
snapshot and accept the privacy warning. Do not select the live database: Edgar
does not verify that a file is a snapshot. Snapshot mode does not add or require
the Open ERP example marker, because that marker can cause Open ERP to shift dates.
The snapshot contains private data and can become stale. Matching job details are
sent to the selected model/provider; other agent tools have separate permissions.
Choosing an example database switches Edgar back to example-marker validation.

## Troubleshooting

- If no database has been selected, run the appropriate selection command in the
  development host window. Example mode requires the current Open ERP example marker.
- A missing schema or locked database is reported as an error; update or reopen the
  example database in Open ERP rather than pointing Edgar at the production file.
- If Python is not found, install it and enable its PATH option, then restart VS Code.
- If the tool is not available, ensure the extension development host is running,
  Copilot Chat is in agent mode, and the tool is enabled in the chat's tools picker.
- If desktop Edgar connects to Open ERP but asks you to sign in to Copilot,
  [install Copilot CLI](https://docs.github.com/en/copilot/how-tos/copilot-cli/set-up-copilot-cli/install-copilot-cli)
  if needed, run `copilot login`, then close and reopen Edgar. **New Chat**
  alone doesn't restart the Copilot client.
- If a desktop tool reports an internal error saying Edgar and the Open ERP Agent SDK
  may be out of step, update both repositories and restart Edgar. The launcher
  installs the SDK in editable mode, so updating its folder is enough.

## Tests

Run `python -m pytest tests` from this folder in a Python environment with
`pytest` and Open ERP's `qms_common` library installed. This runs both the
unittest-based query tests and the pytest-based desktop tests. Tests create temporary
fictional SQLite files and never access a real database. `test_screen_guide.py`
checks that every bold label in the [guide](guide/) appears in Open ERP's source;
it looks for `..\Open-ERP-DEV` (or `OPEN_ERP_SOURCE`) and is skipped without it.
The desktop tests also check every call to their stand-in client against the Open ERP
Agent SDK in `..\Open-ERP-Agent-SDK\python` (or `EDGAR_AGENT_SDK`); without the SDK,
that check is skipped. Install `desktop\requirements.txt` to include the offscreen
Qt window tests and the Copilot SDK tests. The tests don't need a GitHub sign-in.

`tests\extension-smoke.js` checks the extension's tools against a stubbed VS Code
and Agent API. Run it with Node.js (or VS Code's bundled runtime with
`ELECTRON_RUN_AS_NODE=1`), passing the path of a fictional example database.
