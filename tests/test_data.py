"""Load checks, reproducibility and documentation coverage."""
import shutil
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from dollars_devices.data import DATA_DIR, SCHEMAS, DataLoadError, load_tables, validate
from scripts.make_data import make_all


class LoadCheckTests(unittest.TestCase):
    def copy_data(self, folder: Path):
        for name in SCHEMAS:
            shutil.copy(DATA_DIR / f"{name}.csv", folder / f"{name}.csv")

    def test_zero_weight_is_rejected_at_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            self.copy_data(folder)
            lots = pd.read_csv(folder / "asset_lots.csv", dtype=str, keep_default_na=False)
            lots.loc[3, "expected_weight_kg"] = "0"
            lots.to_csv(folder / "asset_lots.csv", index=False)
            with self.assertRaises(DataLoadError) as caught:
                load_tables(folder)
            self.assertTrue(any("line 5" in p and "expected_weight_kg" in p for p in caught.exception.problems))

    def test_all_problems_are_listed_not_just_the_first(self):
        frame = pd.DataFrame({"vendor_id": ["V1", "V1", "V3"], "name": ["A", "", "C"], "approved": ["Y", "N", "maybe"]})
        problems = validate(frame, SCHEMAS["vendors"], "vendors.csv")
        self.assertEqual(len(problems), 4)          # blank name, bad flag, two duplicate-key lines

    def test_missing_column_is_reported(self):
        frame = pd.DataFrame({"vendor_id": ["V1"]})
        self.assertIn("missing column", validate(frame, SCHEMAS["vendors"], "vendors.csv")[0])

    def test_text_inf_and_nan_are_rejected(self):
        for bad in ("inf", "nan", "abc", "-5"):
            frame = pd.DataFrame({"institution_id": ["I"], "quarter": ["2026-Q1"], "revenue_cad_m": [bad],
                                  "non_interest_expense_cad_m": ["1"], "net_income_cad_m": ["1"],
                                  "source_note": ["x"], "refreshed_at": ["2026-04-10"]})
            with self.subTest(value=bad):
                self.assertTrue(validate(frame, SCHEMAS["quarterly_financials"], "f.csv"))


class ReproducibilityTests(unittest.TestCase):
    def test_generator_reproduces_the_committed_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            make_all(Path(tmp))
            for name in list(SCHEMAS) + ["defect_key"]:
                with self.subTest(file=name):
                    self.assertEqual((Path(tmp) / f"{name}.csv").read_text(),
                                     (DATA_DIR / f"{name}.csv").read_text())


class DocumentationTests(unittest.TestCase):
    def test_every_column_is_in_the_data_dictionary(self):
        dictionary = pd.read_csv(DATA_DIR / "data_dictionary.csv")
        for name in list(SCHEMAS) + ["defect_key"]:
            columns = set(pd.read_csv(DATA_DIR / f"{name}.csv", nrows=1).columns)
            documented = set(dictionary.loc[dictionary["table"] == name, "column"])
            with self.subTest(table=name):
                self.assertEqual(columns - documented, set())


if __name__ == "__main__":
    unittest.main()
