"""The custody chain must tell the same story as the exception register."""
import unittest

from dollars_devices.custody import custody_chain
from dollars_devices.pipeline import build

B = build()


class CustodyChainTests(unittest.TestCase):
    def chain(self, quarter, institution=None):
        return custody_chain(B["facts"], B["tables"]["vendors"], quarter, institution)

    def test_each_break_matches_the_register_for_its_rule(self):
        register = B["register"]
        for quarter in B["quarters"]:
            for step in self.chain(quarter)[1:]:
                with self.subTest(quarter=quarter, rule=step["rule"]):
                    rows = register[(register["quarter"] == quarter) & (register["rule_id"] == step["rule"])]
                    self.assertEqual(step["broken"], len(rows))

    def test_no_step_passes_more_lots_than_it_checks(self):
        for quarter in B["quarters"]:
            for step in self.chain(quarter):
                with self.subTest(quarter=quarter, step=step["step"]):
                    self.assertLessEqual(step["passed"], step["of"])

    def test_one_institution_is_a_subset_of_all(self):
        everyone = self.chain("2026-Q3")[0]["passed"]
        one = self.chain("2026-Q3", "INST-A")[0]["passed"]
        self.assertLess(one, everyone)


if __name__ == "__main__":
    unittest.main()
