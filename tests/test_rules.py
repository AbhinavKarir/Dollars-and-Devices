"""The rules must find every planted defect, and nothing else."""
import unittest

import pandas as pd

from dollars_devices.data import DATA_DIR, load_tables
from dollars_devices.rules import load_rules, run_rules

TABLES = load_tables()
CONFIG = load_rules()
REGISTER = run_rules(TABLES, CONFIG, TABLES["exception_log"])
KEY = pd.read_csv(DATA_DIR / "defect_key.csv")


class PlantedDefectTests(unittest.TestCase):
    def test_each_planted_defect_is_caught_and_nothing_else(self):
        found = set(zip(REGISTER["rule_id"], REGISTER["record_id"].astype(str)))
        planted = set(zip(KEY["rule_id"], KEY["record_id"]))
        self.assertEqual(found - planted, set(), "rules flagged records that were not planted (false alarms)")
        self.assertEqual(planted - found, set(), "rules missed planted defects")

    def test_clean_quarter_has_zero_exceptions(self):
        self.assertEqual(len(REGISTER[REGISTER["quarter"] == "2024-Q4"]), 0)

    def test_every_rule_has_an_owner_and_action(self):
        for rule in CONFIG["rules"]:
            self.assertTrue(rule["owner"] and rule["action"], rule["id"])

    def test_unknown_lot_is_unassigned_not_dropped(self):
        orphans = REGISTER[REGISTER["rule_id"] == "R06"]
        self.assertTrue((orphans["institution_id"] == "Unassigned").all())


class BoundaryTests(unittest.TestCase):
    """Small hand-made tables so the boundary behaviour is obvious."""

    def tables(self, retired, received=None, expected=100.0, weight=100.0, certificate="Y", data="Y"):
        lots = pd.DataFrame({"lot_id": ["L1"], "institution_id": ["I1"], "retired_date": [pd.Timestamp(retired)],
                             "device_type": ["desktop"], "quantity": [10], "expected_weight_kg": [expected],
                             "contains_data_media": [data]})
        receipts = pd.DataFrame(columns=["receipt_id", "lot_id", "vendor_id", "received_date", "received_weight_kg",
                                         "certificate_received", "disposal_cost_cad"])
        if received:
            receipts = pd.DataFrame({"receipt_id": ["R1"], "lot_id": ["L1"], "vendor_id": ["V1"],
                                     "received_date": [pd.Timestamp(received)], "received_weight_kg": [weight],
                                     "certificate_received": [certificate], "disposal_cost_cad": [100.0]})
            receipts["received_date"] = pd.to_datetime(receipts["received_date"])
        vendors = pd.DataFrame({"vendor_id": ["V1"], "approved": ["Y"]})
        return {"asset_lots": lots, "receipts": receipts, "vendors": vendors}

    def flagged(self, tables, rule_id):
        config = dict(CONFIG, rules=[r for r in CONFIG["rules"] if r["id"] == rule_id])
        return len(run_rules(tables, config))

    def test_thirty_day_boundary_for_missing_receipt(self):
        report = pd.Timestamp(CONFIG["report_date"])
        self.assertEqual(self.flagged(self.tables(report - pd.Timedelta(days=30)), "R01"), 0)
        self.assertEqual(self.flagged(self.tables(report - pd.Timedelta(days=31)), "R01"), 1)

    def test_weight_boundary(self):
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=105.0), "R03"), 0)
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=105.01), "R03"), 1)
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=94.99), "R03"), 1)

    def test_certificate_only_required_for_data_bearing_lots_after_grace(self):
        report = pd.Timestamp(CONFIG["report_date"])
        recent = (report - pd.Timedelta(days=30)).date().isoformat()
        old = (report - pd.Timedelta(days=31)).date().isoformat()
        self.assertEqual(self.flagged(self.tables("2025-01-01", recent, certificate="N"), "R05"), 0)
        self.assertEqual(self.flagged(self.tables("2025-01-01", old, certificate="N"), "R05"), 1)
        self.assertEqual(self.flagged(self.tables("2025-01-01", old, certificate="Not required", data="N"), "R05"), 0)


if __name__ == "__main__":
    unittest.main()
