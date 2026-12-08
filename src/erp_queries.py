"""Read fixed, limited summaries from a selected Open ERP database."""

import json
import re
import sqlite3
import sys
from contextlib import closing, contextmanager
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path


QUERY = """
WITH RECURSIVE tree(root_line_id, root_job_id, job_id) AS (
    SELECT purchase_order_line_item_id, id, id FROM jobs
    WHERE purchase_order_line_item_id <> ''
    UNION
    SELECT tree.root_line_id, tree.root_job_id, child.id
    FROM tree JOIN jobs child ON child.parent_job_id = tree.job_id
),
progress AS (
    SELECT c.line_id, c.location, COUNT(s.position) AS steps,
           SUM(CASE WHEN s.completed = 0 THEN 1 ELSE 0 END) AS unfinished
    FROM shop_board_cards c LEFT JOIN shop_board_steps s ON s.line_id = c.line_id
    GROUP BY c.line_id, c.location
),
eligible AS (
    SELECT DISTINCT
        CASE WHEN tree.job_id = tree.root_job_id THEN li.id ELSE j.id END AS identity,
        CASE WHEN tree.job_id = tree.root_job_id THEN 'customer order' ELSE 'component' END AS kind,
        CASE WHEN po.order_type = 'Release' THEN COALESCE(NULLIF(parent.po_number, ''), po.po_number)
             ELSE po.po_number END AS po_number,
        po.order_type, po.release_number, li.position + 1 AS line_number,
        po.customer,
        CASE WHEN tree.job_id = tree.root_job_id THEN li.part_number ELSE j.part_number END AS part_number,
        CASE WHEN tree.job_id = tree.root_job_id THEN li.revision ELSE j.revision END AS revision,
        CASE WHEN tree.job_id = tree.root_job_id THEN li.quantity ELSE j.quantity END AS ordered_quantity,
        CASE WHEN tree.job_id = tree.root_job_id THEN li.due_date ELSE j.due_date END AS due_date,
        (SELECT COUNT(*) FROM jobs root WHERE root.purchase_order_line_item_id = li.id) AS root_job_count
    FROM tree
    JOIN jobs j ON j.id = tree.job_id
    JOIN purchase_order_line_items li ON li.id = tree.root_line_id
    JOIN purchase_orders po ON po.id = li.purchase_order_id
    LEFT JOIN purchase_orders parent ON parent.id = po.blanket_order_id
    LEFT JOIN purchase_order_line_closures closure ON closure.purchase_order_line_item_id = li.id
    LEFT JOIN master_schedule_line_notes note ON note.purchase_order_line_item_id = li.id
    LEFT JOIN progress ON progress.line_id =
        CASE WHEN tree.job_id = tree.root_job_id THEN li.id ELSE j.id END
    WHERE closure.purchase_order_line_item_id IS NULL
      AND po.order_type <> 'Blanket'
      AND NOT (po.order_type = 'Standard' AND COALESCE(note.manual_status, '') = 'BLANKET')
      AND (tree.job_id = tree.root_job_id OR COALESCE(j.purchase_order_line_item_id, '') = '')
      AND NOT (tree.job_id <> tree.root_job_id AND LOWER(j.status) = 'complete')
      AND COALESCE(progress.location, '') NOT IN ('Delivered', 'Shipped')
      AND NOT (COALESCE(progress.steps, 0) > 0 AND COALESCE(progress.unfinished, 0) = 0)
)
SELECT * FROM eligible
WHERE ordered_quantity = (SELECT MAX(ordered_quantity) FROM eligible)
ORDER BY kind, po_number, line_number, part_number, identity
"""

MAX_CUSTOMER_MATCHES = 20


@contextmanager
def open_database(database: Path, mode: str):
    if mode not in ("example", "snapshot"):
        raise ValueError("Database mode must be example or snapshot.")
    uri = database.resolve(strict=True).as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=5)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA query_only = ON")
        connection.execute("BEGIN")
        if mode == "example":
            marker = connection.execute(
                "SELECT value FROM suite_metadata WHERE key = 'example_timeline'"
            ).fetchone()
            if marker is None or marker["value"] != "1":
                raise ValueError("This database does not have the supported Open ERP example marker.")
        yield connection


def resolve_customer(connection: sqlite3.Connection, name: str, as_entered: bool) -> tuple[str, dict]:
    """Check only the selected database; a paired Open ERP may use another database."""
    columns = {row["name"] for row in connection.execute("PRAGMA table_info(customers)")}
    if not {"name", "customer_code", "is_customer", "inactive"}.issubset(columns):
        if not as_entered:
            raise ValueError(
                "The selected database has no usable Contact Registry; no customer-filtered search was run. "
                "Choose a snapshot with the registry or ask whether to search the text as entered."
            )
        return name, {
            "requested": name, "used": name, "registry_status": "unavailable", "mode": "as_entered",
            "note": "The selected database's Contact Registry was unavailable; only this saved spelling was searched.",
        }

    companies = list(connection.execute(
        "SELECT name, customer_code, inactive FROM customers WHERE is_customer "
        "ORDER BY name COLLATE NOCASE, customer_code COLLATE NOCASE"
    ))

    def normalized(value):
        return (value or "").strip().casefold()

    requested = normalized(name)
    matches = []
    exact = []
    for company in companies:
        company_name = normalized(company["name"])
        code = normalized(company["customer_code"])
        words = re.findall(r"[^\W_]+", company_name)
        initials = "".join(word[0] for word in words) if len(words) > 1 else ""
        if requested == company_name or requested == code:
            exact.append(company)
            matches.append(company)
        elif requested in company_name or requested in code or requested == initials:
            matches.append(company)

    if not matches and len(requested) >= 5:
        matches = [
            company for company in companies
            if len(normalized(company["name"])) >= 5
            and SequenceMatcher(None, requested, normalized(company["name"])).ratio() >= 0.9
        ]

    resolved = None
    if len(exact) == 1 and normalized(exact[0]["name"]):
        same_name = [company for company in companies if normalized(company["name"]) == normalized(exact[0]["name"])]
        if len(same_name) == 1:
            resolved = exact[0]
        else:
            matches = list(exact) + [company for company in same_name if company not in matches] + [
                company for company in matches if company not in exact
            ]
    matches.sort(key=lambda company: (
        company not in exact, normalized(company["name"]), normalized(company["customer_code"])
    ))
    status = "resolved" if resolved else "ambiguous" if matches else "not_found"
    if status != "resolved" and not as_entered:
        choices = [
            {"name": company["name"], "code": company["customer_code"], "inactive": bool(company["inactive"])}
            for company in matches[:MAX_CUSTOMER_MATCHES]
        ]
        raise ValueError(
            f"The selected database's Contact Registry could not uniquely identify customer {json.dumps(name)}. "
            f"Possible matches: {json.dumps(choices)}"
            f"{' (more matches exist)' if len(matches) > MAX_CUSTOMER_MATCHES else ''}. "
            "No customer-filtered search was run; ask which customer or whether to search the text as entered."
        )
    used = name if as_entered else resolved["name"]
    return used, {
        "requested": name, "used": used, "registry_status": status,
        "mode": "as_entered" if as_entered else "registry_name",
        "note": "Searches use saved customer text; alternate or historical names may be missed.",
    }


def highest_jobs(database: Path, mode: str = "example") -> dict:
    with open_database(database, mode) as connection:
        rows = connection.execute(QUERY).fetchmany(101)
        jobs = [dict(row) for row in rows[:100]]
        for job in jobs:
            del job["identity"]
        return {
            "quantity_meaning": "original ordered lot quantity, not remaining quantity",
            "database_mode": mode,
            "scope": "saved unfinished customer-order and manufactured component jobs; closed lines and blanket balances excluded",
            "jobs": jobs,
            "more_ties_not_shown": len(rows) > 100,
            "duplicate_root_jobs_warning": any(job["root_job_count"] > 1 for job in jobs),
        }


def next_due_po(database: Path, mode: str = "example", today: date | None = None) -> dict:
    today = today or date.today()
    earliest = None
    ties = []
    tie_count = 0
    undated = 0
    invalid_dates = 0
    with open_database(database, mode) as connection:
        rows = connection.execute("""
            SELECT po.customer, po.order_type, po.release_number,
                   CASE WHEN po.order_type = 'Release'
                        THEN COALESCE(NULLIF(parent.po_number, ''), po.po_number)
                        ELSE po.po_number END AS po_number,
                   li.position + 1 AS line_number, li.part_number, li.revision,
                   li.quantity AS ordered_quantity, li.due_date
            FROM purchase_order_line_items li
            JOIN purchase_orders po ON po.id = li.purchase_order_id
            LEFT JOIN purchase_orders parent ON parent.id = po.blanket_order_id
            LEFT JOIN purchase_order_line_closures closure ON closure.purchase_order_line_item_id = li.id
            LEFT JOIN master_schedule_line_notes note ON note.purchase_order_line_item_id = li.id
            LEFT JOIN shop_board_cards board ON board.line_id = li.id
            WHERE closure.purchase_order_line_item_id IS NULL
              AND po.order_type <> 'Blanket'
              AND NOT (po.order_type = 'Standard' AND COALESCE(note.manual_status, '') = 'BLANKET')
              AND COALESCE(board.location, '') NOT IN ('Delivered', 'Shipped')
            ORDER BY po.po_number, li.position, li.id
        """)
        for row in rows:
            text = (row["due_date"] or "").strip()
            if not text:
                undated += 1
                continue
            try:
                due = date.fromisoformat(text)
            except ValueError:
                invalid_dates += 1
                continue
            if earliest is None or due < earliest:
                earliest, ties, tie_count = due, [], 0
            if due == earliest:
                tie_count += 1
                if len(ties) < 100:
                    item = dict(row)
                    item["due_date"] = due.isoformat()
                    ties.append(item)
    return {
        "database_mode": mode,
        "scope": "open customer PO lines awaiting delivery, including production-complete and overdue lines; blanket balances and component jobs excluded",
        "as_of_date": today.isoformat(),
        "earliest_due_date": earliest.isoformat() if earliest else None,
        "days_until_due": (earliest - today).days if earliest else None,
        "lines": ties,
        "more_ties_not_shown": tie_count > len(ties),
        "undated_line_count": undated,
        "invalid_due_date_count": invalid_dates,
    }


def query_business(database: Path, mode: str, options: dict, today: date | None = None) -> dict:
    if not isinstance(options, dict):
        raise ValueError("Query parameters must be an object.")
    allowed = {
        "dataset", "customer", "part_number", "revision", "date_from", "date_to",
        "include_closed", "search_customer_as_entered",
    }
    if set(options) - allowed:
        raise ValueError("Unsupported query parameter.")
    dataset = options.get("dataset")
    if dataset not in ("purchase_orders", "quote_followups", "part_history"):
        raise ValueError("Choose purchase_orders, quote_followups, or part_history.")
    for key in ("customer", "part_number", "revision", "date_from", "date_to"):
        if key in options and (not isinstance(options[key], str) or len(options[key]) > 200):
            raise ValueError(f"{key} must be a string of at most 200 characters.")
    include_closed = options.get("include_closed", False)
    if not isinstance(include_closed, bool):
        raise ValueError("include_closed must be a boolean.")
    as_entered = options.get("search_customer_as_entered", False)
    if not isinstance(as_entered, bool):
        raise ValueError("search_customer_as_entered must be a boolean.")
    options = {key: value for key, value in options.items() if key != "search_customer_as_entered"}
    if dataset == "part_history" and not options.get("part_number", "").strip():
        raise ValueError("A part number is required for part history.")
    if dataset == "part_history" and (include_closed or "date_from" in options or "date_to" in options):
        raise ValueError("Part history includes closed orders and stored annual history; date filters are not supported.")
    dates = {}
    for key in ("date_from", "date_to"):
        if key in options:
            try:
                dates[key] = date.fromisoformat(options[key].strip())
            except ValueError as error:
                raise ValueError(f"{key} must be a valid ISO date.") from error
    if len(dates) == 2 and dates["date_from"] > dates["date_to"]:
        raise ValueError("date_from must not be after date_to.")
    today = today or date.today()

    def matches(row, *, due_field=None):
        for key in ("customer", "part_number", "revision"):
            if key in options and row[key].strip().casefold() != options[key].strip().casefold():
                return False
        if due_field:
            raw = (row[due_field] or "").strip()
            try:
                due = date.fromisoformat(raw)
            except ValueError:
                return not dates
            if "date_from" in dates and due < dates["date_from"]:
                return False
            if "date_to" in dates and due > dates["date_to"]:
                return False
        return True

    def limited(rows):
        return {"records": rows[:100], "truncated": len(rows) > 100}

    customer_resolution = None
    with open_database(database, mode) as connection:
        if options.get("customer", "").strip():
            options["customer"], customer_resolution = resolve_customer(connection, options["customer"], as_entered)
        if dataset == "purchase_orders":
            records = []
            rows = connection.execute("""
                SELECT li.id AS line_id, po.customer, po.order_type, po.release_number,
                       CASE WHEN po.order_type = 'Release'
                            THEN COALESCE(NULLIF(parent.po_number, ''), po.po_number)
                            ELSE po.po_number END AS po_number,
                       li.position + 1 AS line_number, li.part_number, li.revision,
                       li.quantity AS ordered_quantity, li.due_date,
                       CASE WHEN closure.purchase_order_line_item_id IS NOT NULL THEN 'closed'
                            WHEN board.location IN ('Delivered', 'Shipped') THEN 'delivered'
                            ELSE 'awaiting delivery' END AS delivery_status
                FROM purchase_order_line_items li
                JOIN purchase_orders po ON po.id = li.purchase_order_id
                LEFT JOIN purchase_orders parent ON parent.id = po.blanket_order_id
                LEFT JOIN purchase_order_line_closures closure ON closure.purchase_order_line_item_id = li.id
                LEFT JOIN master_schedule_line_notes note ON note.purchase_order_line_item_id = li.id
                LEFT JOIN shop_board_cards board ON board.line_id = li.id
                WHERE po.order_type <> 'Blanket'
                  AND NOT (po.order_type = 'Standard' AND COALESCE(note.manual_status, '') = 'BLANKET')
                ORDER BY li.due_date, po.po_number, li.position, li.id
            """)
            for row in rows:
                if (include_closed or row["delivery_status"] == "awaiting delivery") and matches(row, due_field="due_date"):
                    records.append(dict(row))
                    if len(records) > 100:
                        break
            result = limited(records)
            result["scope"] = "PO lines, including production-complete lines; blanket balances and component jobs excluded"
            result["date_field"] = "due_date"
        elif dataset == "quote_followups":
            records = []
            rows = connection.execute("""
                SELECT f.quote_id, q.quote_number, q.customer, f.sent_date, f.follow_up_date, f.status,
                       COALESCE(li.part_number, '') AS part_number, COALESCE(li.revision, '') AS revision
                FROM quote_follow_ups f JOIN quotes q ON q.id = f.quote_id
                LEFT JOIN quote_line_items li ON li.quote_id = q.id
                WHERE f.sent_date <> ''
                ORDER BY f.follow_up_date, q.quote_number, li.position, li.id
            """)
            for row in rows:
                if (include_closed or row["status"] == "Open") and matches(row, due_field="follow_up_date"):
                    records.append(dict(row))
                    if len(records) > 100:
                        break
            result = limited(records)
            result["scope"] = "sent quotes with follow-up records; one row per quoted part; employee details excluded"
            result["date_field"] = "follow_up_date"
        else:
            orders, history = [], []
            order_rows = connection.execute("""
                SELECT li.id AS line_id, po.customer, li.part_number, li.revision,
                       CASE WHEN po.order_type = 'Release'
                            THEN COALESCE(NULLIF(parent.po_number, ''), po.po_number)
                            ELSE po.po_number END AS po_number,
                       po.order_type, po.release_number, li.position + 1 AS line_number,
                       po.date_received, li.due_date, li.quantity AS ordered_quantity
                FROM purchase_order_line_items li JOIN purchase_orders po ON po.id = li.purchase_order_id
                LEFT JOIN purchase_orders parent ON parent.id = po.blanket_order_id
                WHERE po.order_type <> 'Blanket'
                ORDER BY po.date_received DESC, po.po_number, li.position, li.id
            """)
            for row in order_rows:
                if matches(row):
                    orders.append(dict(row))
                    if len(orders) > 100:
                        break
            history_rows = connection.execute("""
                SELECT p.customer, p.part_number, p.revision, h.year, h.quantity, h.revenue
                FROM crystal_ball_history h JOIN crystal_ball_parts p ON p.id = h.part_id
                ORDER BY h.year DESC, p.customer, p.part_number, p.revision
            """)
            for row in history_rows:
                if matches(row):
                    history.append(dict(row))
                    if len(history) > 100:
                        break
            result = {
                "orders": limited(orders),
                "stored_annual_history": limited(history),
                "scope": "PO order lines including closed lines plus Crystal Ball's separately stored annual history; excludes blanket commitments",
            }
    result["database_mode"] = mode
    result["as_of_date"] = today.isoformat()
    result["filters"] = options
    if customer_resolution:
        result["edgar_customer_resolution"] = [customer_resolution]
    if dates:
        result["date_filter_note"] = "Rows without valid dates are excluded from date-filtered results."
    return result


def main() -> int:
    if len(sys.argv) not in (4, 5) or sys.argv[1] not in ("highest_job", "next_due_po", "business"):
        print("Usage: erp_queries.py <highest_job|next_due_po|business> <example|snapshot> <database> [parameters JSON]", file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == "business":
            if len(sys.argv) != 5:
                raise ValueError("Business query parameters are required.")
            result = query_business(Path(sys.argv[3]), sys.argv[2], json.loads(sys.argv[4]))
        elif sys.argv[1] == "highest_job" and len(sys.argv) == 4:
            result = highest_jobs(Path(sys.argv[3]), sys.argv[2])
        elif sys.argv[1] == "next_due_po" and len(sys.argv) == 4:
            result = next_due_po(Path(sys.argv[3]), sys.argv[2])
        else:
            raise ValueError("Unexpected query parameters.")
        print(json.dumps(result, ensure_ascii=True))
    except (OSError, sqlite3.Error, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
