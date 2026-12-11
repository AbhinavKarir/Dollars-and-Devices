# Code walkthrough: read this before changing anything

This walkthrough explains the dashboard's code one module at a time, in the order the data flows. Each page has:

1. **What it does**, in two sentences, with a business example
2. **Where it sits** in the flow
3. **The key code, line by line**, quoted exactly from the repository
4. **Try it**: predict, run, then break something on purpose
5. **Check yourself**: three questions, with answers hidden until you click
6. **In the interview**: the one sentence to remember

## The whole flow on one page

```mermaid
flowchart LR
    G[scripts/make_data.py<br/>builds synthetic CSVs] --> D[(data/*.csv)]
    D --> L[data.py<br/>load checks]
    L -->|unsafe data| X[Stop: list every problem]
    L -->|clean tables| R[rules.py<br/>business rules]
    C1[(config/rules.json)] --> R
    R --> E[Exception register]
    L --> K[kpis.py<br/>lot facts and KPIs]
    C2[(config/kpis.json)] --> K
    E --> K
    K --> S[status.py<br/>On target / Watch / Off target]
    K --> V[variance.py<br/>cost bridge]
    S --> F[findings.py<br/>three headline findings]
    V --> F
    E --> F
    F --> P[views/*.py<br/>the five pages]
    K --> P
    E --> P
```

In words: **make the data → check it → run the rules → add up the KPIs → judge the status → explain the cost → write the findings → show the pages.**

## Reading order

| # | Page | Module(s) | Time |
|---|---|---|---|
| 1 | [Data and load checks](01_data_and_loading.md) | `scripts/make_data.py`, `dollars_devices/data.py` | 40 min |
| 2 | [The rule engine](02_rule_engine.md) | `dollars_devices/rules.py`, `config/rules.json` | 50 min |
| 3 | [KPIs and status](03_kpis_and_status.md) | `dollars_devices/kpis.py`, `status.py`, `config/kpis.json` | 50 min |
| 4 | [Cost bridge and findings](04_bridge_and_findings.md) | `dollars_devices/variance.py`, `findings.py` | 30 min |
| 5 | [Pages and Streamlit](05_pages_and_streamlit.md) | `app.py`, `app_state.py`, `views/*.py` | 40 min |
| 6 | [Tests](06_tests.md) | `tests/*.py` | 30 min |
| 7 | [Deadlines, root causes and vendors](07_deadlines_causes_vendors.md) | `dollars_devices/insights.py`, `rules.py` (deadlines) | 40 min |

One page per session is plenty. After each session, write three sentences in [my_notes.md](my_notes.md) about what the code does, in your own words. Those notes become your interview answers.

## Words you will see a lot

| Word | Meaning here |
|---|---|
| DataFrame | A table in pandas: rows and named columns, like a sheet in Excel |
| Series | One column of a DataFrame |
| `dict` | A lookup table in Python: `{"K3": ..., "K4": ...}`. You look things up by key |
| function | A named, reusable block of code. `def name(inputs):` starts one; `return` sends the answer back |
| config | Settings kept in a JSON file instead of in the code, so they can change without editing Python |
| boolean | `True` or `False`. A column of booleans can be added up: each `True` counts as 1 |

All glossary terms used on the dashboard (lot, due, exception, near limit…) are in `config/glossary.json` and on the dashboard's *Definitions → Glossary* tab.
