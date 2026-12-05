"""KPI formulas, denominators, weighting, statuses and the cost bridge."""
import math
import unittest

from dollars_devices.kpis import kpi_value, previous_quarter
from dollars_devices.pipeline import build
from dollars_devices.sql_checks import sql_kpis
from dollars_devices.status import OFF, ON, WATCH, status
from dollars_devices.variance import bridge, cost_bridge

B = build()
KPIS = {k["id"]: k for k in B["kpis"]}


class DenominatorTests(unittest.TestCase):
    def test_match_rate_includes_lots_with_no_receipt(self):
        facts = B["facts"]
        due_without_receipt = facts[facts["is_due"] & (facts["receipt_count"] == 0)]
        self.assertGreater(len(due_without_receipt), 0)
        for q in due_without_receipt["quarter"].unique():
            due = facts[(facts["quarter"] == q) & facts["is_due"]]
            result = kpi_value(KPIS["K3"], B["data"], q)
            self.assertEqual(result["denominator"], len(due))

    def test_certificate_coverage_denominator_is_all_data_bearing_lots_due(self):
        """Lots with no receipt stay in K4's denominator; an inner join would wrongly drop them."""
        facts = B["facts"]
        missing = facts[(facts["contains_data_media"] == "Y") & facts["is_due"] & ~facts["has_receipt"]]
        self.assertGreater(len(missing), 0)
        self.assertTrue(missing["is_certificate_due"].all())
        self.assertFalse(missing["has_certificate"].any())

    def test_duplicate_receipt_does_not_double_count_weight_or_cost(self):
        receipts = B["tables"]["receipts"]
        lot = receipts["lot_id"].value_counts().index[0]
        self.assertEqual(receipts["lot_id"].value_counts().iloc[0], 2)
        first = receipts[receipts["lot_id"] == lot].sort_values(["received_date", "receipt_id"]).iloc[0]
        fact = B["facts"].set_index("lot_id").loc[lot]
        self.assertEqual(fact["received_kg"], first["received_weight_kg"])
        self.assertEqual(fact["disposal_cost_cad"], first["disposal_cost_cad"])
        self.assertFalse(fact["is_matched"])


class WeightingTests(unittest.TestCase):
    def test_portfolio_ratio_is_total_over_total(self):
        money = B["tables"]["quarterly_financials"]
        q = money[money["quarter"] == "2026-Q3"]
        expected = 100 * q["non_interest_expense_cad_m"].sum() / q["revenue_cad_m"].sum()
        simple_average = (100 * q["non_interest_expense_cad_m"] / q["revenue_cad_m"]).mean()
        actual = kpi_value(KPIS["K1"], B["data"], "2026-Q3")["value"]
        self.assertAlmostEqual(actual, expected, places=9)
        self.assertNotAlmostEqual(actual, simple_average, places=6)

    def test_growth_gap_is_in_percentage_points(self):
        money = B["tables"]["quarterly_financials"]
        now, before = money[money["quarter"] == "2026-Q3"], money[money["quarter"] == "2026-Q2"]
        expense = (now["non_interest_expense_cad_m"].sum() / before["non_interest_expense_cad_m"].sum() - 1) * 100
        revenue = (now["revenue_cad_m"].sum() / before["revenue_cad_m"].sum() - 1) * 100
        self.assertAlmostEqual(kpi_value(KPIS["K2"], B["data"], "2026-Q3")["value"], expense - revenue, places=9)

    def test_first_quarter_growth_is_missing_not_zero(self):
        self.assertTrue(math.isnan(kpi_value(KPIS["K2"], B["data"], B["quarters"][0])["value"]))

    def test_previous_quarter_crosses_year(self):
        self.assertEqual(previous_quarter("2026-Q1"), "2025-Q4")
        self.assertEqual(previous_quarter("2026-Q3", 4), "2025-Q3")


class StatusTests(unittest.TestCase):
    def test_boundaries_for_every_kpi(self):
        for kpi in B["kpis"]:
            sign = 1 if kpi["direction"] == "lower" else -1
            with self.subTest(kpi=kpi["id"]):
                self.assertEqual(status(kpi["target"], kpi)[0], ON)
                self.assertEqual(status(kpi["watch_limit"], kpi)[0], WATCH)
                self.assertEqual(status(kpi["watch_limit"] + sign * 0.01, kpi)[0], OFF)

    def test_near_limit_only_for_small_misses(self):
        kpi = KPIS["K3"]                                    # target 98, watch 95, materiality 0.5
        self.assertEqual(status(97.6, kpi), (WATCH, True))
        self.assertEqual(status(96.0, kpi), (WATCH, False))
        self.assertEqual(status(98.0, kpi), (ON, False))
        self.assertEqual(status(float("nan"), kpi)[0], "No data")


class BridgeTests(unittest.TestCase):
    def test_worked_example(self):
        b = bridge(60_000, 84_000, 66_000, 99_000)
        self.assertAlmostEqual(b["volume_effect"], 8_400)
        self.assertAlmostEqual(b["rate_effect"], 6_600)

    def test_effects_always_add_up(self):
        quarters = B["quarters"]
        for before, now in zip(quarters, quarters[1:]):
            b = cost_bridge(B["facts"], now, before)
            self.assertAlmostEqual(b["volume_effect"] + b["rate_effect"], b["change"], places=6)


class SqlCrossCheckTests(unittest.TestCase):
    def test_sql_matches_pandas(self):
        sql = sql_kpis(B["report_date"])
        self.assertEqual(len(sql), 3 * len(B["quarters"]))
        for row in sql.itertuples():
            with self.subTest(kpi=row.kpi, quarter=row.quarter):
                self.assertAlmostEqual(row.value, kpi_value(KPIS[row.kpi], B["data"], row.quarter)["value"], places=9)


if __name__ == "__main__":
    unittest.main()
