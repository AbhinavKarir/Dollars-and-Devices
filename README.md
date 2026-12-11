# Dollars & Devices

**Asset disposition controls: a Junior Business Analyst case study** · Python, pandas, SQL (SQLite), Streamlit

**[Open the live dashboard](https://dollars-and-devices-abhinav.streamlit.app/)** · All data is synthetic, and every institution and vendor is fictional.

![Executive summary](docs/images/executive_summary.png)

## The business question

When an organisation retires desktops, laptops and ATMs, three things must be true. Every device is accounted for. Anything that held customer data is destroyed, with proof. The cost is reasonable.

> *Can we prove that every retired device was received by an approved vendor and, where it held data, destroyed with a certificate? And what did that cost?*

The dashboard answers this for six fictional institutions over eight quarters (2024-Q4 to 2026-Q3). It compares the **asset register** (what we retired) with **vendor receipts** (what the vendor says it received), using ten documented business rules. Every break becomes an exception with an owner, an age and a next step.

## What it shows

| Page | Question it answers |
|---|---|
| Executive summary | What needs attention this quarter? Three findings, one recommended action, eight KPIs, a downloadable report pack |
| Performance | How do institutions compare? Ranking against target and peer median, 8-quarter trend, four standard comparisons |
| Asset disposition controls | Which lots are not accounted for, and who owns the fix? Deadlines by severity, root-cause Pareto, backlog trend, exception register with ageing, filters, evidence and CSV export |
| Cost and vendors | What drove the change in cost? Volume, mix and rate bridge, vendor scorecard, certificate turnaround, invoices to query |
| Definitions and data quality | Where does each number come from? KPI proof with an SQL cross-check, KPI and rule catalogues, how each rule works (with its code), data quality scorecard, data dictionary, glossary, file checker |

![Asset disposition controls](docs/images/controls.png)

**Built to be understood:** every KPI card has a *How is this calculated?* button that walks through the calculation with the real numbers. Each finding links to the evidence behind it, and each page lists the terms it uses.

## How it works

```
data/*.csv ──► load checks ──► rule engine ──► exception register ──► pages
 (synthetic)   (reject unsafe    (config/rules.json:   (owner, age,
               data, list every   one function per      status)
               problem)           rule type)
                         └──────► KPI facts ──► KPIs (config/kpis.json) ──► SQL cross-check
```

- **Rules and KPIs live in config files**, not code. A stakeholder can review the exact definitions the system runs. A threshold can change without a code change.
- **The rule engine is reusable.** The same code runs an accounts-payable example (purchase orders vs invoices) in `config/ap/`, and a test proves it. See [docs/adapting.md](docs/adapting.md).
- **The data contains planted defects.** `scripts/make_data.py` builds the data from a fixed seed and plants 29 defects, recorded in `data/defect_key.csv`. A test checks that the rules find every one of them and nothing else, and that a clean control quarter raises zero exceptions.
- **Portfolio figures divide totals by totals**, so larger institutions count for more. Key KPIs are recalculated in SQL and must match pandas exactly.

## Run it

```sh
python -m pip install -r requirements-dev.txt
streamlit run app.py
python -m unittest discover -s tests -t . -v     # 55 tests
python scripts/make_data.py                      # rebuild the synthetic data (same seed, same files)
```

## Documents

**New to the code? Start with the [code walkthrough](docs/walkthrough/README.md):** one plain-English page per module, with line-by-line explanations and self-test questions.

[Case study](docs/case_study.md) · [Business case](docs/business_case.md) · [Requirements and traceability](docs/requirements.md) · [Business rules](docs/business_rules.md) · [Process map](docs/process_map.md) · [Decisions, assumptions and risks](docs/decision_log.md) · [UAT script](docs/uat_script.md) · [Adapting to another domain](docs/adapting.md) · [Data dictionary](data/data_dictionary.csv)

## Limits

The data is synthetic, and the users and their decisions are assumed. No stakeholder interviews, sign-off or user acceptance testing took place. Targets and thresholds are case-study assumptions, not banking standards. A receipt proves a handover and a certificate proves a document exists; neither proves what a vendor actually did.

## How this was built

I set the direction and made the key decisions: the business question, who the dashboard is for, the focus on making every number readable for a non-technical audience, the visual style (navy and blue palette, no bank logos, an editorial feel), and which of the proposed KPIs, rules and features to keep. That thinking draws on my Bachelor of Business Administration in Project Management and my internship experience.

I used AI coding tools to help build the code, tests and documentation, working from my direction. I review every change before it is merged. I think using today's tools well is part of the job: they let one analyst deliver more, provided the analyst understands and can explain the result. [`learning-log/`](learning-log/) holds the Python, pandas, Plotly and Streamlit exercises I wrote by hand while learning (Days 1–11), and I am working through every module line by line using the [code walkthrough](docs/walkthrough/README.md). Design decisions, assumptions and limitations are documented in `docs/`.

**Project by Abhinav Karir.**
