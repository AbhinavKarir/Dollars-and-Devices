"""Page 5: where does each number come from, and can I trust it?"""
import inspect
import io

import pandas as pd
import streamlit as st

from dollars_devices import fmt
from dollars_devices.app_state import bundle, filters
from dollars_devices.data import DATA_DIR, SCHEMAS, validate
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.kpis import kpi_value, scoped
from dollars_devices.rules import RULE_TYPES
from dollars_devices.sql_checks import sql_kpis
from dollars_devices.ui import page_header, show_steps, table

data = bundle()
quarter, institution, scope = filters(data["names"])

page_header("Definitions and data quality", "Where does each number come from, and can I trust it?",
            "Every KPI and rule shown here is read from the same configuration files the dashboard runs on, "
            "so these definitions cannot drift away from the calculations.")

proof, catalogue, rules_tab, quality_tab, dictionary_tab, glossary_tab, upload_tab = st.tabs(
    ["KPI proof", "KPI catalogue", "Business rules", "Data quality", "Data dictionary", "Glossary", "Check a file"])

with proof:
    st.markdown("Pick a KPI to see the numbers behind it, then check it against an independent SQL calculation.")
    kpis = {k["id"]: k for k in data["kpis"]}
    kpi_id = st.selectbox("KPI", list(kpis), format_func=lambda k: f"{k} {kpis[k]['name']}")
    kpi = kpis[kpi_id]
    result = kpi_value(kpi, data["data"], quarter, institution)
    st.markdown(f"**{scope}, {quarter}.** Formula: `{kpi['formula']}`")
    if kpi["type"] == "ratio":
        st.markdown(f"{result['numerator']:,.2f} ÷ {result['denominator']:,.2f} × {kpi['scale']} = "
                    f"**{fmt.kpi(result['value'], kpi['unit'])}**")
    elif kpi["type"] == "growth_gap":
        st.markdown(f"Expense growth {result['numerator']:.2f}% − revenue growth {result['denominator']:.2f}% = "
                    f"**{fmt.kpi(result['value'], kpi['unit'])}**")
    else:
        st.markdown(f"Count at the report date = **{fmt.kpi(result['value'], kpi['unit'])}**")
    with st.expander("Explain the calculation step by step", expanded=True):
        show_steps(kpi, result)

    sql = sql_kpis(data["report_date"])
    match = sql[(sql["kpi"] == kpi_id) & (sql["quarter"] == quarter)]
    if institution is None and not match.empty:
        sql_value = float(match["value"].iloc[0])
        agrees = abs(sql_value - result["value"]) < 1e-9
        st.markdown(f"SQL cross-check: {fmt.kpi(sql_value, kpi['unit'])} → "
                    f"**{'✓ matches' if agrees else '✕ does not match'}** the pandas result.")
    elif kpi_id in ("K1", "K3", "K4"):
        st.caption("The SQL cross-check runs at portfolio level. Choose All institutions to see it.")
    else:
        st.caption("This KPI is checked by the automated tests rather than an in-app SQL query.")

    if kpi["source"] == "lots":
        rows = scoped(data["facts"], quarter, institution)
        st.markdown("**The lots behind this KPI** (each yes/no column is added up)")
        st.dataframe(rows[["lot_id", "institution_id", "device_type", "retired_date", "receipt_count",
                           "is_due", "is_matched", "has_receipt", "is_weight_variance", "is_certificate_due",
                           "has_certificate", "received_kg", "recycled_kg", "disposal_cost_cad"]],
                     hide_index=True, width="stretch")
    elif kpi["source"] == "financials":
        st.dataframe(scoped(data["tables"]["quarterly_financials"], quarter, institution),
                     hide_index=True, width="stretch")

with catalogue:
    st.markdown("Targets and limits are case-study assumptions stored in `config/kpis.json`.")
    table(pd.DataFrame(data["kpis"])[["id", "name", "question", "formula", "unit", "direction", "target",
                                      "watch_limit", "materiality", "owner"]])

with rules_tab:
    st.markdown("Rules are stored in `config/rules.json`. One function handles each rule *type*, "
                "so the same engine also runs an accounts-payable example in `config/ap/`.")
    rules = pd.DataFrame(data["rules_config"]["rules"])
    table(rules[["id", "name", "type", "severity", "owner", "action"]])
    st.markdown(f"**Load checks (R07):** {data['rules_config']['load_checks']}")

    st.markdown("#### How a rule works")
    by_id = {r["id"]: r for r in data["rules_config"]["rules"]}
    rule_id = st.selectbox("Rule", list(by_id), format_func=lambda r: f"{r} {by_id[r]['name']}", key="explain_rule")
    rule = by_id[rule_id]
    check = RULE_TYPES[rule["type"]]
    st.markdown(f"**What it checks:** {inspect.getdoc(check)}")
    settings = {k: v for k, v in rule.items() if k not in ("id", "name", "type", "severity", "owner", "action")}
    if settings:
        st.markdown("**Settings from config/rules.json:** " + "; ".join(f"`{k}` = {v}" for k, v in settings.items()))
    st.markdown(f"**If it fires:** {rule['severity']} severity, owned by the {rule['owner']}. Next step: {rule['action']}")
    example = data["register"][data["register"]["rule_id"] == rule_id].head(1)
    if example.empty:
        st.markdown("**Example from the data:** this rule has not fired.")
    else:
        row = example.iloc[0]
        st.markdown(f"**Example from the data:** `{row['record_id']}`: {row['detail']}.")
    st.markdown(f"**The code that runs every `{rule['type']}` rule** (in `dollars_devices/rules.py`; explained line "
                "by line in `docs/walkthrough/02_rule_engine.md`):")
    st.code(inspect.getsource(check), language="python")

with quality_tab:
    st.markdown("Each table is scored on standard data-quality dimensions. Scores below 100% point to "
                "something to investigate, not a load failure.")
    card = data["quality"].copy()
    card["newest_record"] = card["newest_record"].dt.date
    st.dataframe(card, hide_index=True, width="stretch", column_config={
        dim: st.column_config.NumberColumn(dim.capitalize(), format="%.1f%%")
        for dim in ("completeness", "validity", "uniqueness", "consistency")})
    st.caption("Validity: lots not retired after the report date; recycled weight not above received weight; "
               "expense below revenue. Consistency: every receipt links to a lot, every lot and financial row "
               "to a known institution. Timeliness: newest record within 45 days of the report date.")

with dictionary_tab:
    st.dataframe(pd.read_csv(DATA_DIR / "data_dictionary.csv"), hide_index=True, width="stretch")

with glossary_tab:
    st.markdown("Plain-English meanings of the terms used across the dashboard (from `config/glossary.json`).")
    st.markdown(terms_for(list(load_glossary()), load_glossary()))

with upload_tab:
    st.markdown("Upload a CSV to check it against the same load rules the dashboard uses. "
                "Every problem is listed, not just the first one. Nothing is saved.")
    table_name = st.selectbox("Which table is it?", ["asset_lots", "receipts", "quarterly_financials", "vendors"])
    upload = st.file_uploader("CSV file", type="csv")
    if upload is not None:
        if upload.size > 2_000_000:
            st.error("The file is larger than 2 MB. Upload a smaller extract.")
        else:
            frame = pd.read_csv(io.BytesIO(upload.getvalue()), dtype=str, keep_default_na=False)
            problems = validate(frame, SCHEMAS[table_name], upload.name)
            if problems:
                st.error(f"{len(problems)} problem(s) found.")
                st.code("\n".join(problems[:200]))
            else:
                st.success(f"No problems found in {len(frame)} rows.")
