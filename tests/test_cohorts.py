import sqlite3
import unittest
from datetime import date, timedelta

from analyze import build, check

END = date(2020, 5, 31)


def line(buyer, ago, invoice, *, country="United Kingdom", sku="12345A", qty=1, price=3):
    timestamp = (END - timedelta(days=ago)).isoformat() + " 12:00:00"
    return invoice, sku, qty, timestamp, price, buyer, country


def compute(rows):
    conn = sqlite3.connect(":memory:")
    try:
        metrics, audit, shapes = build(conn, rows, END.isoformat())
        check(metrics, audit, shapes)
        total = {r["horizon"]: r for r in metrics if r["segment"] == "all" and r["period"] == "total"}
        return total, {r["reason"]: r["line_count"] for r in audit}, shapes[0]
    finally:
        conn.close()


class CohortTests(unittest.TestCase):
    def test_same_day_orders_and_duplicate_lines(self):
        rows = [line("A", 100, "1"), line("A", 100, "1"), line("A", 100, "2")]
        total, _, counts = compute(rows)
        self.assertEqual((counts["invoices"], counts["purchase_days"], counts["buyers"]), (2, 1, 1))
        self.assertEqual((total[30]["hits"], total[30]["same_day_multi"]), (0, 1))

    def test_repeat_on_day_30_is_included(self):
        total, _, _ = compute([line("A", 30, "1"), line("A", 0, "2")])
        self.assertEqual((total[30]["hits"], total[30]["mature_pct"]), (1, 100))
        self.assertIsNone(total[60]["mature_pct"])

    def test_early_repeat_without_full_followup_stays_out_of_mature_sample(self):
        total, _, _ = compute([line("A", 15, "1"), line("A", 10, "2"), line("B", 120, "3")])
        self.assertEqual((total[90]["observed_pct"], total[90]["mature_pct"]), (50, 0))

    def test_fixed_panel_and_market_by_first_invoice(self):
        total, _, _ = compute([
            line("A", 100, "1", country="France"), line("A", 69, "2"),
            line("B", 45, "3"), line("B", 41, "4"),
        ])
        self.assertEqual([total[h]["panel_hits"] for h in (30, 60, 90)], [0, 1, 1])
        self.assertEqual([total[h]["eligible"] for h in (30, 60, 90)], [2, 1, 1])

    def test_exclusions_are_mutually_exclusive(self):
        total, audit, _ = compute([line("A", 100, "1"), line("A", 99, "C1", qty=-1),
                                   line("A", 98, "2", price=0), line(None, 96, "3"),
                                   line("A", 90, "4", sku="POST"), line("A", -1, "5")])
        self.assertEqual(len(audit), 6)
        self.assertEqual(sum(audit.values()), 6)
        self.assertEqual(total[90]["hits"], 0)

    def test_conflicting_invoice_dates_fail(self):
        with self.assertRaises(ValueError):
            compute([line("A", 95, "1"), line("A", 94, "1")])

    def test_90_day_right_boundary_and_day_91(self):
        total, _, _ = compute([line("A", 90, "1"), line("A", 0, "2"),
                               line("B", 91, "3"), line("B", 0, "4")])
        self.assertEqual((total[90]["eligible"], total[90]["hits"]), (2, 1))
