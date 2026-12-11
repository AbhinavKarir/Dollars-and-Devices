"""Deadlines, root causes, backlog, vendor scorecard, certificate turnaround and the three-way cost bridge."""
import unittest

import pandas as pd

from dollars_devices.findings import build_findings
from dollars_devices.insights import NOT_DIAGNOSED, backlog, certificate_turnaround, pareto, vendor_scorecard
from dollars_devices.pipeline import build
from dollars_devices.rules import add_deadlines
from dollars_devices.variance import mix_bridge

B = build()
REGISTER = B["register"]


class DeadlineTests(unittest.TestCase):
    def frame(self, severity, detected, status="Open"):
        return pd.DataFrame({"severity": [severity], "event_date": [pd.Timestamp(detected)], "status": [status]})

    def test_due_date_is_detection_plus_severity_days(self):
        row = add_deadlines(self.frame("Critical", "2026-10-01"), {"Critical": 7}, pd.Timestamp("2026-10-20")).iloc[0]
        self.assertEqual(row["due_date"], pd.Timestamp("2026-10-08"))
        self.assertEqual(row["days_overdue"], 12)

    def test_boundary_on_the_due_date_is_not_overdue(self):
        on_time = add_deadlines(self.frame("High", "2026-10-06"), {"High": 14}, pd.Timestamp("2026-10-20"))
        late = add_deadlines(self.frame("High", "2026-10-05"), {"High": 14}, pd.Timestamp("2026-10-20"))
        self.assertFalse(on_time["is_overdue"].iloc[0])
        self.assertTrue(late["is_overdue"].iloc[0])

    def test_resolved_exceptions_are_never_overdue(self):
        resolved = REGISTER[REGISTER["status"] == "Resolved"]
        self.assertGreater(len(resolved), 0)
        self.assertFalse(resolved["is_overdue"].any())


class ParetoAndBacklogTests(unittest.TestCase):
    def test_pareto_is_sorted_and_reaches_100(self):
        table = pareto(REGISTER)
        self.assertTrue(table["exceptions"].is_monotonic_decreasing)
        self.assertAlmostEqual(table["cumulative_pct"].iloc[-1], 100.0)

    def test_pareto_leaves_out_undiagnosed(self):
        diagnosed = int((REGISTER["cause"] != NOT_DIAGNOSED).sum())
        self.assertEqual(pareto(REGISTER)["exceptions"].sum(), diagnosed)
        self.assertNotIn(NOT_DIAGNOSED, set(pareto(REGISTER)["cause"]))

    def test_open_exceptions_have_no_cause_yet(self):
        self.assertTrue((REGISTER.loc[REGISTER["status"] == "Open", "cause"] == NOT_DIAGNOSED).all())

    def test_backlog_ends_at_the_number_still_unresolved(self):
        rows = backlog(REGISTER, B["quarters"], B["report_date"])
        self.assertEqual(rows["open_at_end"].iloc[-1], int((REGISTER["status"] != "Resolved").sum()))

    def test_backlog_adds_up_period_by_period(self):
        rows = backlog(REGISTER, B["quarters"], B["report_date"])
        running = rows["detected"].cumsum() - rows["resolved"].cumsum()
        self.assertEqual(list(running), list(rows["open_at_end"]))


class VendorTests(unittest.TestCase):
    def test_scorecard_covers_every_receipted_lot_once(self):
        card = vendor_scorecard(B["facts"], B["tables"], REGISTER)
        self.assertEqual(card["lots"].sum(), int(B["facts"]["has_receipt"].sum()))

    def test_certificate_dates_exist_exactly_when_a_certificate_was_received(self):
        receipts = B["tables"]["receipts"]
        self.assertTrue((receipts["certificate_date"].notna() == (receipts["certificate_received"] == "Y")).all())

    def test_turnaround_is_never_negative(self):
        self.assertTrue((certificate_turnaround(B["tables"]["receipts"])["turnaround_days"] >= 0).all())


class MixBridgeTests(unittest.TestCase):
    def facts(self, rows):
        return pd.DataFrame(rows, columns=["quarter", "institution_id", "device_type", "received_kg",
                                           "disposal_cost_cad"])

    def test_hand_worked_example(self):
        """Q1: 100 kg laptops at $2 and 100 kg ATMs at $1. Q2: 50 kg laptops at $2 and 150 kg ATMs at $1.
        Same total weight and same rates, so volume and rate are 0, and the whole change is mix: -$50."""
        facts = self.facts([("Q1", "I", "laptop", 100, 200), ("Q1", "I", "atm", 100, 100),
                            ("Q2", "I", "laptop", 50, 100), ("Q2", "I", "atm", 150, 150)])
        b = mix_bridge(facts, "Q2", "Q1")
        self.assertAlmostEqual(b["volume_effect"], 0)
        self.assertAlmostEqual(b["rate_effect"], 0)
        self.assertAlmostEqual(b["mix_effect"], -50)

    def test_new_device_type_still_adds_up(self):
        facts = self.facts([("Q1", "I", "laptop", 100, 200), ("Q2", "I", "laptop", 100, 220),
                            ("Q2", "I", "atm", 300, 270)])
        b = mix_bridge(facts, "Q2", "Q1")
        self.assertAlmostEqual(b["volume_effect"] + b["mix_effect"] + b["rate_effect"], b["change"])

    def test_three_effects_add_up_in_every_quarter_and_institution(self):
        for before, now in zip(B["quarters"], B["quarters"][1:]):
            for institution in [None, *B["names"]]:
                b = mix_bridge(B["facts"], now, before, institution)
                with self.subTest(quarter=now, institution=institution):
                    total = b["volume_effect"] + b["mix_effect"] + b["rate_effect"]
                    self.assertAlmostEqual(total, b["change"], places=6)


class FindingTests(unittest.TestCase):
    def test_kpi_finding_never_repeats_the_exception_finding(self):
        related = {r["id"]: r.get("kpi") for r in B["rules_config"]["rules"]}
        for quarter in B["quarters"]:
            for institution in [None, *B["names"]]:
                first, second, _ = build_findings(B, quarter, institution)
                kpi = related.get(first.get("rule_id"))
                with self.subTest(quarter=quarter, institution=institution):
                    if kpi:
                        self.assertNotIn(kpi, second["label"])


if __name__ == "__main__":
    unittest.main()
