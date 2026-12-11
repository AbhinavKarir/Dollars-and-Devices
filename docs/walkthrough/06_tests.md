# 6. Tests

## What it does

The `tests/` folder holds 55 automated checks that run in seconds. They prove that the rules find exactly the planted mistakes, that KPIs use the right denominators and weighting, that SQL and pandas agree, and that every page opens without an error. GitHub runs them on every pull request.

*Business example:* if someone "improves" the match rate so that duplicate receipts count as matched, a test fails before that change can reach the live dashboard.

## Where it sits

Tests sit beside the flow and check every step: data → rules → KPIs → bridge → pages.

## The most important test, line by line

```python
    def test_each_planted_defect_is_caught_and_nothing_else(self):
        found = set(zip(REGISTER["rule_id"], REGISTER["record_id"].astype(str)))
        planted = set(zip(KEY["rule_id"], KEY["record_id"]))
        self.assertEqual(found - planted, set(), "rules flagged records that were not planted (false alarms)")
        self.assertEqual(planted - found, set(), "rules missed planted defects")
```

- `def test_...(self):` defines a test. Any method whose name starts with `test_` runs automatically.
- `zip(a, b)` pairs two columns row by row: `("R05", "REC-00217")`, `("R01", "LOT-0064")`, …
- `set(...)` turns those pairs into a set (no order, no repeats), which makes comparing easy.
- `found` = what the rules flagged. `planted` = what `scripts/make_data.py` broke on purpose (from `data/defect_key.csv`).
- `found - planted` = flagged but not planted → **false alarms**. It must be empty.
- `planted - found` = planted but not flagged → **missed problems**. It must be empty.
- `self.assertEqual(x, set(), "message")` fails the test, showing the message, if `x` isn't empty.

Two checks, two business promises: **we catch every real problem, and we don't cry wolf.**

## What each test file protects

| File | Protects |
|---|---|
| `test_rules.py` | Exact defect detection; clean quarter has zero exceptions; 30-day, ±5% and certificate boundaries |
| `test_kpis.py` | K3 and K4 denominators; duplicates not double counted; total-over-total weighting; percentage points; status boundaries; bridge adds up; SQL = pandas |
| `test_data.py` | Unsafe data rejected with line numbers; every problem listed; generator reproduces the files exactly; every column in the data dictionary |
| `test_generalization.py` | The unchanged engine finds exactly the planted accounts-payable defects |
| `test_explain.py` | Explanations use the KPI's real numbers; every finding link opens a real page; every term on a page is in the glossary |
| `test_insights.py` | Deadline boundaries; resolved never overdue; Pareto sorted and ending at 100%; backlog adds up; every receipted lot in the scorecard once; certificate dates match certificates; the three bridge effects add up; findings never repeat |
| `test_app.py` | Every page runs for all institutions and for one institution; the first quarter has no bridge but doesn't crash |

## A boundary test

```python
    def test_weight_boundary(self):
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=105.0), "R03"), 0)
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=105.01), "R03"), 1)
        self.assertEqual(self.flagged(self.tables("2026-01-01", "2026-01-05", weight=94.99), "R03"), 1)
```

- `self.tables(...)` builds a tiny made-up dataset: one lot expected to weigh 100 kg, and one receipt with the weight given.
- `self.flagged(..., "R03")` runs only rule R03 and counts the exceptions.
- 105.0 kg is exactly +5%: allowed, so 0 exceptions. 105.01 kg is just over: 1 exception. 94.99 kg is just under −5%: 1 exception.
- Boundary tests matter because off-by-one mistakes (`>` vs `>=`) are the most common rule bug.

## Try it

1. Run everything: `python -m unittest discover -s tests -t . -v`. Read the test names as they pass; they read like requirements.
2. **Break it on purpose:** in `config/rules.json`, change R03's `tolerance_pct` from `5` to `10`. **Predict** which tests fail, then run them. Change it back.
3. **Write a test:** add a test that a lot with expected weight 100 and received weight 95.0 is *not* flagged by R03. Where does it go, and why should it pass?

## Check yourself

<details><summary>1. Why plant defects on purpose?</summary>

A dataset that is perfectly clean can't prove the checks work. Planting known mistakes, with a key, lets a test confirm each rule finds exactly its defects, and the clean quarter shows it doesn't raise false alarms.
</details>

<details><summary>2. What does a passing test NOT prove?</summary>

That the thresholds are right for a real business, that real data looks like the synthetic data, or that users understand the dashboard. Tests prove the code does what the rules say, not that the rules are the right ones.
</details>

<details><summary>3. Why does the SQL test matter if pandas already gives the answer?</summary>

It gets the same KPI by a different method. If the two agree to nine decimal places, a mistake in one of them is unlikely to go unnoticed.
</details>

## In the interview

> "I planted 29 known defects with a key, and a test proves the rules catch every one and flag nothing else, with boundary tests for the 30-day and ±5% thresholds and an SQL cross-check of the main KPIs."
