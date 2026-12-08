import importlib.util
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path


spec = importlib.util.spec_from_file_location(
    "erp_queries", Path(__file__).resolve().parents[1] / "src" / "erp_queries.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class HighestJobTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "example.sqlite3"
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        self.db.executescript("""
            CREATE TABLE suite_metadata (key TEXT, value TEXT);
            INSERT INTO suite_metadata VALUES ('example_timeline', '1');
            CREATE TABLE jobs (id TEXT, purchase_order_line_item_id TEXT, parent_job_id TEXT,
                part_number TEXT, revision TEXT, quantity INTEGER, due_date TEXT, status TEXT);
            CREATE TABLE purchase_orders (id TEXT, po_number TEXT, order_type TEXT,
                release_number INTEGER, customer TEXT, blanket_order_id TEXT, date_received TEXT);
            CREATE TABLE purchase_order_line_items (id TEXT, purchase_order_id TEXT, position INTEGER,
                part_number TEXT, revision TEXT, quantity INTEGER, due_date TEXT);
            CREATE TABLE purchase_order_line_closures (purchase_order_line_item_id TEXT);
            CREATE TABLE master_schedule_line_notes (purchase_order_line_item_id TEXT, manual_status TEXT);
            CREATE TABLE shop_board_cards (line_id TEXT, location TEXT);
            CREATE TABLE shop_board_steps (line_id TEXT, position INTEGER, completed INTEGER);
            CREATE TABLE quotes (id TEXT, quote_number TEXT, customer TEXT, salesperson_id TEXT);
            CREATE TABLE quote_follow_ups (quote_id TEXT, sent_date TEXT, follow_up_date TEXT, status TEXT);
            CREATE TABLE quote_line_items (id TEXT, quote_id TEXT, position INTEGER, part_number TEXT, revision TEXT);
            CREATE TABLE employees (id TEXT, name TEXT, pay TEXT);
            INSERT INTO employees VALUES ('employee', 'PRIVATE EMPLOYEE', 'PRIVATE PAY');
            CREATE TABLE customers (name TEXT, customer_code TEXT, is_customer INTEGER, inactive INTEGER);
            INSERT INTO customers VALUES ('Example', 'EX', 1, 0);
            CREATE TABLE crystal_ball_parts (id TEXT, customer TEXT, part_number TEXT, revision TEXT, notes TEXT);
            CREATE TABLE crystal_ball_history (part_id TEXT, year INTEGER, quantity INTEGER, revenue REAL);
        """)

    def add_order(self, name, quantity, order_type="Standard"):
        self.db.execute("INSERT INTO purchase_orders VALUES (?, ?, ?, 0, 'Example', '', '')",
                        (name, name, order_type))
        self.db.execute("INSERT INTO purchase_order_line_items VALUES (?, ?, 0, ?, 'A', ?, '')",
                        (name, name, name, quantity))
        self.db.execute("INSERT INTO jobs VALUES (?, ?, '', ?, 'A', ?, '', 'Open')",
                        ("job-" + name, name, name, quantity))

    def query(self):
        self.db.commit()
        return module.highest_jobs(self.path)

    def test_includes_components_and_ties_but_excludes_completed_and_closed(self):
        self.add_order("open", 50)
        self.add_order("closed", 1000)
        self.add_order("complete", 900)
        self.add_order("delivered", 800)
        self.add_order("blanket", 700, "Blanket")
        self.add_order("manual-blanket", 600)
        self.db.execute("INSERT INTO purchase_order_line_closures VALUES ('closed')")
        self.db.execute("INSERT INTO master_schedule_line_notes VALUES ('manual-blanket', 'BLANKET')")
        self.db.executemany("INSERT INTO shop_board_cards VALUES (?, ?)",
                            [("complete", "Mill"), ("delivered", "Delivered")])
        self.db.execute("INSERT INTO shop_board_steps VALUES ('complete', 0, 1)")
        self.db.executemany("INSERT INTO jobs VALUES (?, '', 'job-open', ?, 'A', ?, '', ?)",
                            [("c1", "component-1", 50, "Open"),
                             ("c2", "component-2", 500, "Complete")])
        result = self.query()
        self.assertEqual({job["part_number"] for job in result["jobs"]},
                         {"open", "component-1"})
        self.assertTrue(all(job["ordered_quantity"] == 50 for job in result["jobs"]))
        self.assertFalse(result["more_ties_not_shown"])

    def test_customer_line_uses_current_quantity_and_duplicate_roots_are_flagged(self):
        self.add_order("open", 40)
        self.db.execute("UPDATE jobs SET quantity = 999 WHERE id = 'job-open'")
        self.db.execute("INSERT INTO jobs VALUES ('duplicate', 'open', '', 'open', 'A', 1, '', 'Open')")
        result = self.query()
        self.assertEqual(len(result["jobs"]), 1)
        self.assertEqual(result["jobs"][0]["ordered_quantity"], 40)
        self.assertTrue(result["duplicate_root_jobs_warning"])

    def test_rejects_unmarked_and_missing_database_without_creating_file(self):
        self.db.execute("DELETE FROM suite_metadata")
        with self.assertRaisesRegex(ValueError, "example marker"):
            self.query()
        missing = Path(self.tmp.name) / "missing.sqlite3"
        with self.assertRaises(FileNotFoundError):
            module.highest_jobs(missing)
        self.assertFalse(missing.exists())

    def test_explicit_snapshot_mode_does_not_require_example_marker(self):
        self.add_order("open", 42)
        self.db.execute("DELETE FROM suite_metadata")
        self.db.commit()
        result = module.highest_jobs(self.path, "snapshot")
        self.assertEqual(result["database_mode"], "snapshot")
        self.assertEqual(result["jobs"][0]["ordered_quantity"], 42)
        with self.assertRaisesRegex(ValueError, "Database mode"):
            module.highest_jobs(self.path, "other")

    def test_empty_results_and_component_board_completion(self):
        self.add_order("complete", 20)
        self.db.execute("INSERT INTO shop_board_cards VALUES ('complete', 'Mill')")
        self.db.execute("INSERT INTO shop_board_steps VALUES ('complete', 0, 1)")
        self.db.execute("INSERT INTO jobs VALUES ('child', '', 'job-complete', 'child', 'A', 30, '', 'Open')")
        self.db.execute("INSERT INTO shop_board_cards VALUES ('child', 'Inspection')")
        self.db.execute("INSERT INTO shop_board_steps VALUES ('child', 0, 1)")
        self.assertEqual(self.query()["jobs"], [])

    def test_release_uses_parent_po_number(self):
        self.add_order("parent", 1, "Blanket")
        self.add_order("release", 2, "Release")
        self.db.execute("UPDATE purchase_orders SET blanket_order_id='parent', release_number=3 WHERE id='release'")
        job = self.query()["jobs"][0]
        self.assertEqual((job["po_number"], job["release_number"]), ("parent", 3))

    def test_completed_parent_does_not_hide_unfinished_component(self):
        self.add_order("assembly", 10)
        self.db.execute("INSERT INTO shop_board_cards VALUES ('assembly', 'Complete')")
        self.db.execute("INSERT INTO shop_board_steps VALUES ('assembly', 0, 1)")
        self.db.execute("INSERT INTO jobs VALUES ('child', '', 'job-assembly', 'child', 'A', 30, '', 'Open')")
        result = self.query()
        self.assertEqual([(job["part_number"], job["ordered_quantity"]) for job in result["jobs"]],
                         [("child", 30)])

    def test_next_po_due_includes_overdue_complete_and_lines_without_jobs(self):
        for name in ("overdue", "tie", "delivered", "closed", "blanket", "no-date", "invalid"):
            self.add_order(name, 10, "Blanket" if name == "blanket" else "Standard")
        self.db.execute("UPDATE purchase_order_line_items SET due_date='2026-01-03'")
        self.db.executemany("UPDATE purchase_order_line_items SET due_date=? WHERE id=?",
                            [("2026-01-05", "overdue"), ("2026-01-05", "tie"),
                             ("", "no-date"), ("not-a-date", "invalid")])
        self.db.execute("DELETE FROM jobs WHERE id='job-tie'")
        self.db.execute("INSERT INTO purchase_order_line_closures VALUES ('closed')")
        self.db.executemany("INSERT INTO shop_board_cards VALUES (?, ?)",
                            [("delivered", "Delivered"), ("overdue", "Complete")])
        self.db.commit()
        result = module.next_due_po(self.path, today=date(2026, 1, 10))
        self.assertEqual(result["earliest_due_date"], "2026-01-05")
        self.assertEqual(result["days_until_due"], -5)
        self.assertEqual({line["po_number"] for line in result["lines"]}, {"overdue", "tie"})
        self.assertEqual((result["undated_line_count"], result["invalid_due_date_count"]), (1, 1))

    def test_next_po_due_empty_and_release_parent_number(self):
        self.add_order("parent", 1, "Blanket")
        self.add_order("release", 2, "Release")
        self.db.execute("UPDATE purchase_orders SET blanket_order_id='parent', release_number=3 WHERE id='release'")
        self.db.commit()
        self.assertIsNone(module.next_due_po(self.path)["earliest_due_date"])
        self.db.execute("UPDATE purchase_order_line_items SET due_date='2026-12-01' WHERE id='release'")
        self.db.commit()
        line = module.next_due_po(self.path)["lines"][0]
        self.assertEqual((line["po_number"], line["release_number"]), ("parent", 3))

    def test_business_purchase_orders_filter_date_customer_and_status(self):
        for name in ("due", "later", "closed", "delivered"):
            self.add_order(name, 10)
        self.db.execute("UPDATE purchase_order_line_items SET due_date='2026-01-05'")
        self.db.execute("UPDATE purchase_order_line_items SET due_date='2026-03-01' WHERE id='later'")
        self.db.execute("INSERT INTO purchase_order_line_closures VALUES ('closed')")
        self.db.execute("INSERT INTO shop_board_cards VALUES ('delivered', 'Delivered')")
        self.db.commit()
        result = module.query_business(self.path, "example", {
            "dataset": "purchase_orders", "customer": "example", "date_to": "2026-01-10",
        })
        self.assertEqual([row["po_number"] for row in result["records"]], ["due"])
        self.assertIn("without valid dates", result["date_filter_note"])
        all_rows = module.query_business(self.path, "example", {"dataset": "purchase_orders", "include_closed": True})
        self.assertEqual(len(all_rows["records"]), 4)

    def test_business_customer_code_uses_selected_snapshot_registry(self):
        self.add_order("acme-order", 10)
        self.db.execute("UPDATE purchase_orders SET customer='Acme Tooling' WHERE id='acme-order'")
        self.db.execute("INSERT INTO customers VALUES ('Acme Tooling', 'ACM', 1, 1)")
        self.db.commit()
        options = {"dataset": "purchase_orders", "customer": "ACM"}
        result = module.query_business(self.path, "snapshot", options)
        self.assertEqual([row["po_number"] for row in result["records"]], ["acme-order"])
        self.assertEqual(result["edgar_customer_resolution"][0]["used"], "Acme Tooling")
        self.assertEqual(options["customer"], "ACM")
        with self.assertRaisesRegex(ValueError, "Possible matches.*Acme Tooling.*No customer-filtered search"):
            module.query_business(self.path, "snapshot", {**options, "customer": "AT"})
        with self.assertRaisesRegex(ValueError, "Possible matches.*Acme Tooling.*No customer-filtered search"):
            module.query_business(self.path, "snapshot", {**options, "customer": "Acme Toolng"})
        self.db.execute("INSERT INTO customers VALUES ('Alpine Works', 'ACM', 1, 0)")
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "Possible matches.*Alpine Works.*No customer-filtered search"):
            module.query_business(self.path, "snapshot", options)
        self.db.execute("DELETE FROM customers WHERE name='Alpine Works'")
        self.db.execute("INSERT INTO customers VALUES ('Acme Tooling', 'OTHER', 1, 0)")
        self.db.commit()
        with self.assertRaisesRegex(ValueError, "Possible matches.*OTHER.*No customer-filtered search"):
            module.query_business(self.path, "snapshot", options)

    def test_business_unresolved_customer_requires_explicit_literal_search(self):
        self.add_order("example-order", 10)
        self.db.execute("INSERT INTO customers VALUES ('Example Devices', 'ED', 1, 0)")
        self.db.commit()
        for name in ("Exa", "unknown"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "No customer-filtered search"):
                module.query_business(self.path, "example", {"dataset": "purchase_orders", "customer": name})
        result = module.query_business(self.path, "example", {
            "dataset": "purchase_orders", "customer": "EX", "search_customer_as_entered": True,
        })
        self.assertEqual(result["records"], [])
        self.assertEqual(result["edgar_customer_resolution"][0]["mode"], "as_entered")
        self.assertEqual(result["edgar_customer_resolution"][0]["registry_status"], "resolved")

    def test_business_customer_spelling_suggestions_respect_threshold(self):
        self.db.execute("INSERT INTO customers VALUES ('Acme Robot', 'ARB', 1, 0)")
        self.db.commit()
        options = {"dataset": "purchase_orders", "customer": "Acme Robox"}
        with self.assertRaisesRegex(ValueError, "Possible matches.*Acme Robot"):
            module.query_business(self.path, "snapshot", options)
        with self.assertRaisesRegex(ValueError, r"Possible matches: \[\]"):
            module.query_business(self.path, "snapshot", {**options, "customer": "Acme Rxxot"})

    def test_business_missing_registry_is_reported_and_requires_explicit_literal_search(self):
        self.add_order("example-order", 10)
        self.db.execute("DROP TABLE customers")
        self.db.commit()
        options = {"dataset": "purchase_orders", "customer": "Example"}
        with self.assertRaisesRegex(ValueError, "no usable Contact Registry"):
            module.query_business(self.path, "snapshot", options)
        result = module.query_business(self.path, "snapshot", {**options, "search_customer_as_entered": True})
        self.assertEqual([row["po_number"] for row in result["records"]], ["example-order"])
        self.assertEqual(result["edgar_customer_resolution"][0]["registry_status"], "unavailable")

    def test_business_quote_followups_filter_without_employee_fields(self):
        self.db.executemany("INSERT INTO quotes VALUES (?, ?, 'Example', 'employee')",
                            [("q1", "Q1"), ("q2", "Q2"), ("q3", "Q3")])
        self.db.executemany("INSERT INTO quote_follow_ups VALUES (?, '2026-01-01', ?, ?)",
                            [("q1", "2026-01-05", "Open"), ("q2", "2026-01-06", "Won"),
                             ("q3", "2026-03-01", "Open")])
        self.db.execute("INSERT INTO quote_line_items VALUES ('ql', 'q1', 0, 'PART', 'A')")
        self.db.commit()
        result = module.query_business(self.path, "example", {
            "dataset": "quote_followups", "date_to": "2026-01-10",
        })
        self.assertEqual([row["quote_number"] for row in result["records"]], ["Q1"])
        self.assertNotIn("PRIVATE", str(result))
        all_rows = module.query_business(self.path, "example", {"dataset": "quote_followups", "include_closed": True})
        self.assertEqual({row["quote_number"] for row in all_rows["records"]}, {"Q1", "Q2", "Q3"})

    def test_business_part_history_preserves_customers_revisions_and_closed_orders(self):
        self.add_order("order", 10)
        self.db.execute("UPDATE purchase_order_line_items SET part_number='Part', revision='A' WHERE id='order'")
        self.db.execute("INSERT INTO purchase_order_line_closures VALUES ('order')")
        self.db.execute("INSERT INTO crystal_ball_parts VALUES ('p', 'Example', 'Part', 'A', 'PRIVATE NOTE')")
        self.db.execute("INSERT INTO crystal_ball_history VALUES ('p', 2025, 23, 100.0)")
        self.db.commit()
        result = module.query_business(self.path, "example", {"dataset": "part_history", "part_number": "part"})
        self.assertEqual(result["orders"]["records"][0]["ordered_quantity"], 10)
        self.assertEqual(result["stored_annual_history"]["records"][0]["quantity"], 23)
        self.assertNotIn("PRIVATE", str(result))
        filtered = module.query_business(self.path, "example", {
            "dataset": "part_history", "part_number": "part", "revision": "B",
        })
        self.assertEqual(filtered["orders"]["records"], [])
        self.assertEqual(filtered["stored_annual_history"]["records"], [])

    def test_business_query_rejects_unknown_fields_and_invalid_inputs(self):
        for options in ({"dataset": "employees"}, {"dataset": "purchase_orders", "sql": "SELECT *"},
                        {"dataset": "part_history"}, {"dataset": "purchase_orders", "include_closed": "yes"},
                        {"dataset": "purchase_orders", "date_from": "2026-02-31"},
                        {"dataset": "part_history", "part_number": "P", "date_to": "2026-01-01"}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                module.query_business(self.path, "example", options)

    def test_business_query_signals_truncation(self):
        for index in range(101):
            self.add_order(f"order-{index:03}", 1)
        self.db.commit()
        result = module.query_business(self.path, "example", {"dataset": "purchase_orders"})
        self.assertEqual(len(result["records"]), 100)
        self.assertTrue(result["truncated"])


if __name__ == "__main__":
    unittest.main()
