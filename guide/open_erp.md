# Open ERP

Open ERP is one window. A sidebar on the left lists the modules. The chosen module fills the
rest of the window. A strip of menus and buttons runs across the top.

## Main window

The sidebar is headed **Open ERP**. Modules sit under four group headings, shown in capital
letters, in this order:

- **Job Pipeline**: **Part Builder**, **Quote Builder**, **PO Builder**, **Job Builder**,
  **Quality Builder**, **Invoice Builder**
- **Planning & Reports**: **Master Schedule**, **Crystal Ball**, **Material Planner**
- **Business Operations**: **Employee Registry**, **Time Tracker**, **Contact Registry**,
  **Sales**, **Expense Tracker**, **Finance**
- **Quality & Tooling**: **Metrology Library**, **Material Certificates**, **Tooling Library**

Click a module name to switch to it. Group headings cannot be selected. Open ERP starts on the
first module you are allowed to use (Part Builder for most people).

Switching modules does not close the one you left. It stays as you left it, including unsaved
edits, so you can come back and finish. **◀ Back** and **Forward ▶** at the left of the top
strip step through the modules you visited, like a web browser. Alt+Left and Alt+Right do the
same.

Unsaved changes: when another module or the To Do window opens a record in a builder, that
builder asks before it throws away unsaved work. When you close Open ERP, Expense Tracker,
Finance, Material Certificates, Material Planner and Tooling Library ask about their unsaved
edits. Ctrl+S runs the Save button of the screen you are on.

If Open ERP sits idle too long it warns you (**Are you still there?**, with **I'm still here**),
then saves what it can and closes. Anything it could not save becomes a draft. Drafts are offered
at the next start and under **Database** > **Unsaved Drafts...**.

## Menus

These menus are on the top strip in every module:

- **Database**: **Current Database...**, **Create Recovery Snapshot Now**,
  **Restore Database from JSON Exports...**, **Open Backup Folder**, **Document Folder...**,
  **Open Document Folder**, **Document Inbox...**, **Folder Cleanup...**, **Company Profile...**,
  **Session Timeout...**, **Unsaved Drafts...**. People who can open Master Schedule also see
  **Agent API...**, **Start Assistant** and **Assistant Program...**. Administrators also see
  **Users & Permissions...**, **Backup Settings...** and **To Do Settings...**.
- **View**: **Dark Mode**.
- **Help**: **User Guide...**, **Guided Tour...**, **Check for Updates...**,
  **About Open ERP...**, **Open Error Log Folder**.

Each module adds its own menus between **View** and **Help** while it is showing, and may add
its own items at the top of **Help**. Those menus change when you switch modules.

To start Edgar's desktop window, use **Database** > **Assistant Program...** once to select
`desktop\Start Edgar.cmd`, then **Database** > **Start Assistant**. Review the Agent API
confirmation and check the database before approving; Edgar pairs automatically. If the
pairing code has already been used or expired, Open ERP asks before restarting the API.
For manual pairing, use **Database** > **Agent API...** and Edgar's Connect button.
The desktop window follows **View** > **Dark Mode** when Open ERP's shared theme library is installed.

## To Do and home screens

There is no separate home screen. The **To Do** button sits at the right end of the top strip
for anyone who can open Master Schedule. The **To Do** window also pops up shortly after
start-up unless **Don't show again today** was ticked on that computer.

It lists what needs attention soon, in up to three sections: **Purchase Orders** (PO lines coming
due), **Invoices** (payments coming due) and **Quotes** (follow-up reminders coming due).
Overdue items are listed too. Red = overdue, amber = due within 3 days. People with the shop
floor view of Master Schedule see only **Purchase Orders**.

To open the record behind an item, select it and click **Open...**, or double-click it. The PO
opens in PO Builder, the invoice in Invoice Builder, the quote in Quote Builder. The To Do window
stays open. Other buttons: **Refresh**, **Print...**, **Close**.

## Moving between modules

- **Master Schedule**, **Schedule** tab: select a line, then use the **Open...** button or
  right-click. Items: **Open in Part Builder...**, **Open in PO Builder...**,
  **Open in Job Builder...**, **Open in Invoice Builder...** (starts an invoice for that line),
  **Review Invoice...** (opens a saved invoice). Right-click also offers
  **Show in Crystal Ball**.
- **Master Schedule**, **Calendar** tab: right-clicking an item gives the same kinds of jumps;
  a quote reminder offers **Open in Quote Builder...**.
- **Master Schedule**, **Quotes** tab: **Open in Quote Builder...** (button and right-click).
- **Material Planner**: right-click a line, **Open in Part Builder...**.
- **Finance**: **Open Source Record** on the **Breakdowns** tab, and **Open Selected Source** in
  reconciliation, open the saved invoice, expense or PO in its own module.

Jump items only appear for modules you are allowed to open.

## Databases and sign-in

At start-up the **Choose Open ERP Database** window opens. Pick a database from the list and
click **Open Selected**, or use **Browse...** or **Create Database...**. **Remove from List**
only takes it off the list. Each entry shows a quick health check; **Recheck** runs it again and
**Recover Database...** rebuilds a damaged database from a backup into a new file.

**Example Database...** opens a made-up practice shop that is safe to change. It never asks for
an employee number. If it already exists you can open it as-is or replace it with a fresh copy.

If the database uses sign-in, type your number in **Employee #** before opening. Your name then
shows in the window title. You only see the modules your role allows. An administrator sets
roles in **Database** > **Users & Permissions...**; changes apply at the next sign-in.

If a module is missing from your sidebar, you don't have permission for it. Ask an
administrator. A jump into a module you can't use shows **Not Available**. If Metrology Library
cannot start, it shows an error and an empty placeholder page instead.

## Where to find common answers

- What is due or late this week? Click **To Do**, then **Master Schedule**.
- Where is a job or PO line, and when is it due? **Master Schedule**.
- Has a PO line been invoiced or paid? **Master Schedule**, then **Invoice Builder**.
- How is a part made, and what does it cost? **Part Builder**.
- What did we quote, and when do we follow up? **Quote Builder**; reminders on Master
  Schedule's **Quotes** tab.
- A customer's or supplier's email or phone? **Contact Registry**.
- How much bar stock to order? **Material Planner**.
- Which parts will customers need, and what sells most? **Crystal Ball**.
- Monthly sales, costs and profit? **Finance**.
- Is a gauge in calibration? **Metrology Library**. A material cert? **Material Certificates**.
