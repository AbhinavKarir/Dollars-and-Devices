"""The plain-English explanations must use the same numbers as the KPIs, and every term must be defined."""
import re
import unittest
from pathlib import Path

from dollars_devices.explain import kpi_steps, load_glossary, status_sentence
from dollars_devices.findings import build_findings
from dollars_devices.kpis import kpi_value
from dollars_devices.pipeline import build

B = build()
KPIS = {k["id"]: k for k in B["kpis"]}
ROOT = Path(__file__).resolve().parents[1]


class StepTests(unittest.TestCase):
    def test_every_kpi_has_step_labels(self):
        for kpi in B["kpis"]:
            with self.subTest(kpi=kpi["id"]):
                self.assertIn("numerator_label", kpi)
                if kpi["type"] != "count":
                    self.assertIn("denominator_label", kpi)

    def test_steps_show_the_real_numerator_and_denominator(self):
        result = kpi_value(KPIS["K3"], B["data"], "2026-Q3")
        steps = " ".join(kpi_steps(KPIS["K3"], result))
        self.assertIn(f"{result['denominator']:,.0f} lots", steps)
        self.assertIn(f"{result['numerator']:,.0f} lots", steps)
        self.assertIn(f"{result['value']:.1f}%", steps)

    def test_every_kpi_explains_every_quarter_without_error(self):
        for kpi in B["kpis"]:
            for quarter in B["quarters"]:
                with self.subTest(kpi=kpi["id"], quarter=quarter):
                    self.assertTrue(kpi_steps(kpi, kpi_value(kpi, B["data"], quarter)))

    def test_missing_value_is_explained_not_shown_as_zero(self):
        steps = kpi_steps(KPIS["K2"], kpi_value(KPIS["K2"], B["data"], B["quarters"][0]))
        self.assertIn("left blank rather than shown as zero", steps[0])

    def test_status_sentence_matches_status(self):
        self.assertIn("Off target", status_sentence(90.0, KPIS["K3"]))
        self.assertIn("on Watch", status_sentence(96.0, KPIS["K3"]))
        self.assertIn("Near limit", status_sentence(97.6, KPIS["K3"]))
        self.assertIn("On target", status_sentence(99.0, KPIS["K3"]))


class LinkAndGlossaryTests(unittest.TestCase):
    def test_every_finding_links_to_a_real_page(self):
        for finding in build_findings(B, "2026-Q3"):
            with self.subTest(finding=finding["label"]):
                self.assertTrue((ROOT / finding["link"]["page"]).exists())

    def test_exception_finding_filters_the_register_to_its_rule(self):
        finding = build_findings(B, "2026-Q3")[0]
        rule = finding["label"].split(" · ")[1]
        self.assertEqual(finding["link"]["state"], {"register_rules": [rule]})

    def test_every_term_used_by_a_page_is_in_the_glossary(self):
        glossary = load_glossary()
        for page in (ROOT / "views").glob("*.py"):
            for call in re.findall(r"terms_for\(\[(.*?)\]", page.read_text(encoding="utf-8"), flags=re.S):
                for term in re.findall(r'"([^"]+)"', call):
                    with self.subTest(page=page.name, term=term):
                        self.assertIn(term, glossary)


if __name__ == "__main__":
    unittest.main()
