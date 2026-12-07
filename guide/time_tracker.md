# Time Tracker

Open it: sidebar, **Business Operations** > **Time Tracker**.
Use it for: recording each employee's work sessions (start and end times) and seeing daily, weekly and monthly hours on a calendar.

## Layout

- Top bar: **Employee** dropdown (includes inactive employees, marked "(inactive)") and **Refresh**. If you signed in with your employee number the dropdown is locked to you unless you have Users & Permissions access.
- **Calendar** tab: month name with **<** and **>** to change month and **Today**; the month's total at the right ("Month: ..."). The calendar grid runs **Sun** to **Sat** with a **Week total** column. Each day shows its hours; today has a * after the date. Click a day to select it.
- Below the calendar: the selected day and its total, the buttons **New Session**, **Open Selected**, **Delete Selected**, and a list of that day's sessions.
- **Session Entry** tab: the form for one session, with a **Start** box and an **End** box.

## Key columns and fields

- Session list: **Start** and **End** (date and time), **Hours this day** (only the part of the session that falls on the selected day), **Notes**.
- Hours show as hours and minutes, e.g. 7h 30m. No rounding, breaks, overtime or pay.
- **Week total**: Sunday to Saturday, including days from the next or previous month. The month total counts only days in that month.
- Session Entry: **Date (YYYY-MM-DD)** for start and end, a large hour : minute AM/PM clock with ^ / v arrows (or type, or use the Up/Down keys), **Notes (optional)**.
- Overnight work: set the end date to the next day. Hours are split at midnight onto the days actually worked.

## Buttons, menus and right-click actions

- **New Session**: opens Session Entry for the selected day (defaults 9:00 AM to 5:00 PM).
- **Open Selected** (or double-click a session): edit that whole session.
- **Delete Selected**: asks "Permanently delete this entire session?"; an overnight session is removed from both days.
- **Set Current Time**: fills that box with today's date and the current time.
- **Save Session**: saves and returns to the calendar. It refuses if end is not after start, or if it overlaps another session for the same employee (back-to-back is fine).
- **Cancel / Calendar**: drop the edits and go back.
- **Refresh**: reload employees and sessions.
- Changing employee, day or month, or starting/opening/deleting a session with unsaved edits asks "Discard unsaved session changes?".

## Where to find common answers

- How many hours did someone work this week? Pick the **Employee**, go to the week on **Calendar**, read **Week total**.
- Hours for the month? Use **<** / **>** to reach the month; read the month total at the top right.
- What times did they work on a day? Click the day; read **Start**, **End** and **Notes** in the list.
- Forgot to clock out? Click the day, select the session, **Open Selected**, fix the **End** time, **Save Session**.
- Add time for a return after lunch? Click the day, **New Session**; one session per uninterrupted work period.
- Someone isn't in the Employee list? They must be added in Employee Registry, then click **Refresh**.
- Why won't it save? Usually an overlap with another session that day or an end time before the start.

## Getting here from other modules

- None.
