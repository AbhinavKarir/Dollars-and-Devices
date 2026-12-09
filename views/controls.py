"""Page 3: which retired lots are not accounted for, and who owns the fix?"""
import plotly.graph_objects as go
import streamlit as st

from dollars_devices.app_state import bundle, filters
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.kpis import kpi_table
from dollars_devices.ui import BLUE, chart_layout, page_header, show_chart, table, tiles

data = bundle()
quarter, institution, scope = filters(data["names"])
register = data["register"].copy()
register["institution"] = register["institution_id"].map(data["names"]).fillna("Unassigned")
if institution is not None:
    register = register[register["institution_id"] == institution]

page_header(f"Asset disposition controls for {scope}", "Which retired lots are not accounted for, and who owns the fix?",
            "Each business rule compares the asset register with vendor receipts. Every break becomes an exception "
            "with a rule, an owner, an age and a next step.")

kpis = kpi_table(data["kpis"], data["data"], quarter, institution).set_index("id")
tiles(kpis.loc[["K3", "K4", "K5", "K6"]].reset_index().itertuples(), {k["id"]: k for k in data["kpis"]})
st.caption(f"K3 to K5 are for lots retired in {quarter}. The register below covers every quarter.")

open_rows = register[register["status"] != "Resolved"]
left, right = st.columns(2)
with left:
    st.subheader("Open exceptions by rule")
    counts = open_rows.groupby(["rule_id", "rule_name", "severity"]).size().reset_index(name="count")
    counts["label"] = counts["rule_id"] + " (" + counts["severity"] + ")"
    counts = counts.sort_values("count")
    fig = go.Figure(go.Bar(x=counts["count"], y=counts["label"], orientation="h", marker_color=BLUE,
                           text=counts["count"], textposition="outside", customdata=counts["rule_name"],
                           hovertemplate="%{customdata}: %{x}<extra></extra>"))
    show_chart(chart_layout(fig, height=320, showlegend=False))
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
    show_chart(chart_layout(fig, height=320, barmode="stack", bargap=0.35))

st.subheader("Exception register")
f1, f2, f3, f4 = st.columns(4)
rules = f1.multiselect("Rule", sorted(register["rule_id"].unique()), key="register_rules")
severities = f2.multiselect("Severity", ["Critical", "High", "Medium", "Low"])
statuses = f3.multiselect("Status", ["Open", "Investigating", "Resolved"], default=["Open", "Investigating"])
ages = f4.multiselect("Age", ["0–15 days", "16–30 days", "Over 30 days"])
view = register
for column, chosen in [("rule_id", rules), ("severity", severities), ("status", statuses), ("age_band", ages)]:
    if chosen:
        view = view[view[column].isin(chosen)]

columns = ["exception_id", "rule_name", "severity", "institution", "quarter", "age_days", "status",
           "owner", "detail", "action", "status_note"]
if view.empty:
    st.info("No exceptions match these filters. Clear a filter to see more.")
else:
    table(view[columns])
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
                           "Orphan receipt", "Severity", "Owner", "Report date"], load_glossary()))

st.caption("Statuses come from a synthetic workflow log (data/exception_log.csv). Resolved exceptions stay "
           "in the register until the source record is corrected, so the audit trail is kept.")
