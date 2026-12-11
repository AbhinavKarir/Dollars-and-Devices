"""Page 3: which retired lots are not accounted for, and who owns the fix?"""
from html import escape

import plotly.graph_objects as go
import streamlit as st

from dollars_devices.app_state import bundle, filters
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.insights import NOT_DIAGNOSED, backlog, pareto
from dollars_devices.kpis import kpi_histories, kpi_table
from dollars_devices.ui import BLUE, NAVY, TEAL, calculation_switch, chart_layout, page_header, show_chart, table, tiles

data = bundle()
quarter, institution, scope = filters(data["names"])
register = data["register"].copy()
register["institution"] = register["institution_id"].map(data["names"]).fillna("Unassigned")
if institution is not None:
    register = register[register["institution_id"] == institution]

page_header(f"Asset disposition controls for {scope}", "Which retired lots are not accounted for, and who owns the fix?",
            "Each business rule compares the asset register with vendor receipts. Every break becomes an exception "
            "with a rule, an owner, an age and a next step.")

show_calc = calculation_switch("controls_calc")
kpis = kpi_table(data["kpis"], data["data"], quarter, institution).set_index("id")
histories = kpi_histories(data["kpis"], data["data"], data["quarters"], institution)
tiles(kpis.loc[["K3", "K4", "K5", "K6"]].reset_index().itertuples(), {k["id"]: k for k in data["kpis"]},
      histories, show_calc)
st.caption(f"K3 to K5 are for lots retired in {quarter}. Everything below covers every quarter.")

# ---- deadlines
unresolved = register[register["status"] != "Resolved"]
late = unresolved[unresolved["is_overdue"]]
deadlines = data["rules_config"]["deadline_days"]
st.html(f'<div class="action"><div class="label">Deadlines</div><div class="text">'
        f'<strong>{len(late)} of {len(unresolved)}</strong> unresolved exceptions are past their deadline '
        f'(Critical {deadlines["Critical"]} days, High {deadlines["High"]}, Medium {deadlines["Medium"]}, '
        f'Low {deadlines["Low"]} after detection). The most overdue is '
        f'{escape(str(late.sort_values("days_overdue").iloc[-1]["exception_id"])) if len(late) else "none"}'
        f'{f", {late.days_overdue.max()} days late" if len(late) else ""}.</div></div>')

open_rows = register[register["status"] != "Resolved"]
left, right = st.columns(2)
with left:
    st.subheader("What causes the exceptions?")
    causes = pareto(register)
    if causes.empty:
        st.info("No exception has been diagnosed yet for this selection.")
    else:
        causes = causes.iloc[::-1]                       # largest at the top of a horizontal bar chart
        fig = go.Figure(go.Bar(
            x=causes["exceptions"], y=causes["cause"], orientation="h", marker_color=BLUE,
            text=[f"{n}  (running {c:.0f}%)" for n, c in zip(causes["exceptions"], causes["cumulative_pct"])],
            textposition="outside", cliponaxis=False, hovertemplate="%{y}: %{x}<extra></extra>"))
        fig = chart_layout(fig, height=320, showlegend=False, margin=dict(l=8, r=8, t=10, b=8))
        fig.update_xaxes(range=[0, causes["exceptions"].max() * 1.9], dtick=1)   # room for the labels
        show_chart(fig)
    undiagnosed = int((register["cause"] == NOT_DIAGNOSED).sum())
    st.caption(f"Pareto view of diagnosed exceptions, largest cause first; the running share shows how much one "
               f"or two fixes would cover. {undiagnosed} exceptions are not yet diagnosed and are left out.")
with right:
    st.subheader("Is the backlog shrinking?")
    trend_rows = backlog(register, data["quarters"], data["report_date"])
    # "2025-Q3" becomes "Q3" over "2025" so the labels fit; the period running to the report date gets a *
    trend_rows["period"] = [f"{p[5:7]}{'*' if 'to date' in p else ''}<br>{p[:4]}" for p in trend_rows["period"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=trend_rows["period"], y=trend_rows["detected"], name="Detected", marker_color="#8193AB"))
    fig.add_trace(go.Bar(x=trend_rows["period"], y=trend_rows["resolved"], name="Resolved", marker_color=TEAL))
    fig.add_trace(go.Scatter(x=trend_rows["period"], y=trend_rows["open_at_end"], name="Open at period end",
                             mode="lines+markers", line=dict(color=NAVY, width=3)))
    fig = chart_layout(fig, height=340, barmode="group", bargap=0.3, margin=dict(l=8, r=24, t=16, b=8),
                       legend=dict(orientation="h", y=-0.32, x=0, title=None))
    fig.update_xaxes(tickangle=0, tickfont=dict(size=11))
    show_chart(fig)
    st.caption("Bars count exceptions detected and resolved in each period; the line is the backlog left open. "
               "The last period (marked *) runs to the report date. Resolutions in this synthetic workflow only "
               "begin in the current quarter.")

left, right = st.columns(2)
with left:
    st.subheader("Open exceptions by rule")
    counts = open_rows.groupby(["rule_id", "rule_name", "severity"]).size().reset_index(name="count")
    counts["label"] = counts["rule_id"] + " (" + counts["severity"] + ")"
    counts = counts.sort_values("count")
    fig = go.Figure(go.Bar(x=counts["count"], y=counts["label"], orientation="h", marker_color=BLUE,
                           text=counts["count"], textposition="outside", customdata=counts["rule_name"],
                           hovertemplate="%{customdata}: %{x}<extra></extra>"))
    show_chart(chart_layout(fig, height=300, showlegend=False))
with right:
    st.subheader("How long they have been open")
    bands = ["0–15 days", "16–30 days", "Over 30 days"]
    shades = {"Open": "#142D4E", "Investigating": "#5B7FB5", "Resolved": "#C9D6E6"}
    fig = go.Figure()
    for status_name, colour in shades.items():
        rows = register[register["status"] == status_name]
        values = [int((rows["age_band"] == band).sum()) for band in bands]
        fig.add_trace(go.Bar(x=bands, y=values, name=status_name, marker_color=colour,
                             hovertemplate=f"{status_name}, %{{x}}: %{{y}}<extra></extra>"))
    show_chart(chart_layout(fig, height=300, barmode="stack", bargap=0.35))

st.subheader("Exception register")
f1, f2, f3, f4, f5 = st.columns(5)
rules = f1.multiselect("Rule", sorted(register["rule_id"].unique()), key="register_rules")
severities = f2.multiselect("Severity", ["Critical", "High", "Medium", "Low"])
statuses = f3.multiselect("Status", ["Open", "Investigating", "Resolved"], default=["Open", "Investigating"])
ages = f4.multiselect("Age", ["0–15 days", "16–30 days", "Over 30 days"])
only_late = f5.toggle("Past deadline only", key="register_late")
view = register[register["is_overdue"]] if only_late else register
for column, chosen in [("rule_id", rules), ("severity", severities), ("status", statuses), ("age_band", ages)]:
    if chosen:
        view = view[view[column].isin(chosen)]

columns = ["exception_id", "rule_name", "severity", "institution", "quarter", "age_days", "due_date",
           "days_overdue", "status", "cause", "owner", "detail", "action", "status_note"]
if view.empty:
    st.info("No exceptions match these filters. Clear a filter to see more.")
else:
    table(view[columns], due_date=st.column_config.DateColumn("Due by", format="YYYY-MM-DD"))
st.download_button("Download exceptions (CSV)", view[columns].to_csv(index=False),
                   file_name="exception_register.csv", mime="text/csv")

with st.expander("Inspect the evidence behind an exception"):
    if view.empty:
        st.write("Choose filters that return at least one exception.")
    else:
        chosen = st.selectbox("Exception", view["exception_id"])
        key = view.loc[view["exception_id"] == chosen, "key"].iloc[0]
        lots, receipts = data["tables"]["asset_lots"], data["tables"]["receipts"]
        st.markdown("**Asset register (expected)**")
        lot_rows = lots[lots["lot_id"] == key]
        if lot_rows.empty:
            st.write(f"No lot {key} in the asset register.")
        else:
            st.dataframe(lot_rows, hide_index=True, width="stretch")
        st.markdown("**Vendor receipts (actual)**")
        receipt_rows = receipts[receipts["lot_id"] == key]
        if receipt_rows.empty:
            st.write(f"No vendor receipt for {key}.")
        else:
            st.dataframe(receipt_rows, hide_index=True, width="stretch")

with st.expander("Terms used on this page"):
    st.markdown(terms_for(["Asset register", "Vendor receipt", "Lot", "Due", "Grace period", "Matched", "Exception",
                           "Orphan receipt", "Severity", "Owner", "Deadline", "Root cause", "Pareto chart", "Backlog",
                           "Report date"], load_glossary()))

st.caption("Statuses come from a synthetic workflow log (data/exception_log.csv). Resolved exceptions stay "
           "in the register until the source record is corrected, so the audit trail is kept.")
