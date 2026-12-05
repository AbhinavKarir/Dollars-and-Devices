"""The same rule engine, unchanged, runs a second domain: purchase orders vs invoices."""
import unittest

import pandas as pd

from dollars_devices.data import AP_SCHEMAS, DATA_DIR, ROOT, load_tables
from dollars_devices.rules import load_rules, run_rules


class AccountsPayableTests(unittest.TestCase):
    def test_engine_finds_exactly_the_planted_ap_defects(self):
        tables = load_tables(DATA_DIR / "ap", AP_SCHEMAS)
        register = run_rules(tables, load_rules(ROOT / "config" / "ap" / "rules.json"))
        key = pd.read_csv(DATA_DIR / "ap" / "defect_key.csv")
        found = set(zip(register["rule_id"], register["record_id"].astype(str)))
        self.assertEqual(found, set(zip(key["rule_id"], key["record_id"])))


if __name__ == "__main__":
    unittest.main()
