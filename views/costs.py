"""Page 4: is disposal cost in line, and what drove the change?"""
import plotly.graph_objects as go
import streamlit as st

from dollars_devices import fmt
from dollars_devices.app_state import bundle, filters
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.kpis import previous_quarter
from dollars_devices.ui import BLUE, NAVY, NEUTRAL_BAR, TEAL, chart_layout, page_header, show_chart, table
from dollars_devices.variance import cost_bridge

data = bundle()
quarter, institution, scope = filters(data["names"])
facts = data["facts"] if institution is None else data["facts"][data["facts"]["institution_id"] == institution]
k8 = next(k for k in data["kpis"] if k["id"] == "K8")

page_header(f"Cost and vendors for {scope}, {quarter}", "Is disposal cost in line, and what drove the change?",
            "The bridge splits the change in cost into a volume effect (more or less weight) and a rate effect "
            "(more or less paid per kilogram), so you know which lever to pull.")

before = previous_quarter(quarter)
st.subheader(f"Cost bridge: {before} to {quarter}")
if before not in data["quarters"]:
    st.info(f"{quarter} is the first quarter in the data, so there is no earlier quarter to compare with.")
else:
    b = cost_bridge(data["facts"], quarter, before, institution)
    fig = go.Figure(go.Waterfall(
        x=[f"{before} cost", "Volume effect", "Rate effect", f"{quarter} cost"],
        measure=["absolute", "relative", "relative", "total"],
        y=[b["previous_total"], b["volume_effect"], b["rate_effect"], b["current_total"]],
        text=[fmt.money(b["previous_total"]), fmt.money(b["volume_effect"], True),
              fmt.money(b["rate_effect"], True), fmt.money(b["current_total"])],
        textposition="outside", connector=dict(line=dict(color="#CFD9E6")),
        increasing=dict(marker=dict(color="#C2571A")), decreasing=dict(marker=dict(color=TEAL)),
        totals=dict(marker=dict(color=NAVY))))
    show_chart(chart_layout(fig, height=360, showlegend=False))
    st.markdown(
        f"- **Volume effect** = change in kg × last quarter's rate = ({fmt.kg(b['current_quantity'])} − "
        f"{fmt.kg(b['previous_quantity'])}) × ${b['previous_rate']:.2f} = **{fmt.money(b['volume_effect'], True)}**\n"
        f"- **Rate effect** = change in rate × this quarter's kg = (${b['current_rate']:.2f} − "
        f"${b['previous_rate']:.2f}) × {fmt.kg(b['current_quantity'])} = **{fmt.money(b['rate_effect'], True)}**\n"
        f"- Check: {fmt.money(b['volume_effect'], True)} {fmt.money(b['rate_effect'], True)} = "
        f"{fmt.money(b['change'], True)}, the whole change.")
    st.caption("Increases are orange (unfavourable for cost), decreases teal. The rate effect also includes "
               "changes in device and vendor mix. Lots still in transit are not yet costed.")

st.subheader(f"Cost per kg by vendor ({quarter})")
q = facts[(facts["quarter"] == quarter) & facts["has_receipt"]]
vendors = data["tables"]["vendors"].set_index("vendor_id")
by_vendor = q.groupby("vendor_id").agg(cost=("disposal_cost_cad", "sum"), kg=("received_kg", "sum"),
                                       recycled=("recycled_kg", "sum"), lots=("lot_id", "size")).reset_index()
if by_vendor.empty:
    st.info("No receipted lots for this selection.")
else:
    by_vendor["cost_per_kg"] = by_vendor["cost"] / by_vendor["kg"]
    by_vendor["recovery_pct"] = 100 * by_vendor["recycled"] / by_vendor["kg"]
    by_vendor["vendor"] = by_vendor["vendor_id"].map(vendors["name"])
    by_vendor["approved"] = by_vendor["vendor_id"].map(vendors["approved"])
    by_vendor = by_vendor.sort_values("cost_per_kg")
    labels = [f"{v} (not approved)" if a == "N" else v for v, a in zip(by_vendor["vendor"], by_vendor["approved"])]
    fig = go.Figure(go.Bar(x=by_vendor["cost_per_kg"], y=labels, orientation="h",
                           marker_color=[BLUE if a == "Y" else NEUTRAL_BAR for a in by_vendor["approved"]],
                           text=[f"${v:.2f}" for v in by_vendor["cost_per_kg"]], textposition="outside",
                           hovertemplate="%{y}: %{text} per kg<extra></extra>"))
    fig.add_vline(x=k8["target"], line=dict(color=NAVY, dash="dash"),
                  annotation_text=f"Target ${k8['target']:.2f}", annotation_position="top")
    show_chart(chart_layout(fig, height=60 + 55 * len(by_vendor), showlegend=False))
    table(by_vendor[["vendor", "approved", "lots", "kg", "cost", "cost_per_kg", "recovery_pct"]],
          kg=st.column_config.NumberColumn("Received kg", format="%,.0f"),
          cost=st.column_config.NumberColumn("Cost (CAD)", format="$%,.0f"),
          cost_per_kg=st.column_config.NumberColumn("CAD per kg", format="$%.2f"),
          recovery_pct=st.column_config.NumberColumn("Recovery rate (K7)", format="%.1f%%"))

with st.expander("Terms used on this page"):
    st.markdown(terms_for(["Volume effect", "Rate effect", "Recovery rate", "Lot"], load_glossary()))

st.subheader("Invoices and vendors to query")
register = data["register"]
if institution is not None:
    register = register[register["institution_id"] == institution]
flagged = register[register["rule_id"].isin(["R09", "R10"]) & (register["status"] != "Resolved")]
if flagged.empty:
    st.info("No open cost or vendor exceptions for this selection.")
else:
    table(flagged[["exception_id", "rule_name", "quarter", "detail", "owner", "action", "status"]])
st.caption("Rule R10 flags a receipt costing more than three times its vendor's median per kg. "
           "Rule R09 flags vendors not on the approved list. Muted bars are unapproved vendors. "
           "Cost figures use the first receipt for each lot, so a duplicate receipt cannot double count.")
