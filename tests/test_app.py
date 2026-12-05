"""Every page runs without an error, for the whole portfolio and for one institution."""
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")
PAGES = ["views/summary.py", "views/performance.py", "views/controls.py", "views/costs.py", "views/definitions.py"]


class AppTests(unittest.TestCase):
    def test_every_page_runs(self):
        app = AppTest.from_file(APP, default_timeout=60).run()
        for institution in ["All institutions", "Harbourline Bank"]:
            app.sidebar.selectbox[1].select(institution).run()
            for page in PAGES:
                app.switch_page(page).run()
                with self.subTest(page=page, institution=institution):
                    self.assertEqual(len(app.exception), 0, [e.message for e in app.exception])

    def test_first_quarter_has_no_bridge_but_does_not_crash(self):
        app = AppTest.from_file(APP, default_timeout=60).run()
        app.sidebar.selectbox[0].select("2024-Q4").run()
        app.switch_page("views/costs.py").run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("first quarter" in i.value for i in app.info))

    def test_summary_shows_synthetic_data_notice(self):
        app = AppTest.from_file(APP, default_timeout=60).run()
        html = " ".join(str(h.proto) for h in app.get("html"))
        self.assertIn("Synthetic data", html)


if __name__ == "__main__":
    unittest.main()
