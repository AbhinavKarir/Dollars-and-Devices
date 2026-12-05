# Learning log (Days 1–11)

These are the exercises I wrote while learning Python, pandas, Plotly and Streamlit, kept as a record of how the project started. They are separate from the current dashboard and use an older, simpler sample dataset.

In December 2026 the institution labels in this folder were changed from real Canadian bank names to fictional ones (Northlake, Harbourline, Granite Shore, Prairie Lantern, Aurora Ridge, Cedarbrook) so that no invented figure sits next to a real company name. The code is otherwise as written.

Run from the repository root, for example:

```sh
python learning-log/day04_csv.py
python learning-log/day11_ewaste.py
streamlit run learning-log/day09_app.py
```

Each script finds its data relative to its own folder (`learning-log/data/`). Days 04 and 11 write files to `learning-log/data/processed/`; run Day 04 before Days 05, 07, 08 and 09, which read its output. Days 05 and 07 open chart windows. For the current dashboard, run `streamlit run app.py` from the repository root.
