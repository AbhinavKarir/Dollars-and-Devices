"""Page 4: is disposal cost in line, and what drove the change?"""
import plotly.graph_objects as go
import streamlit as st

from dollars_devices import fmt
from dollars_devices.app_state import bundle, filters
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.insights import certificate_turnaround, vendor_scorecard
from dollars_devices.kpis import previous_quarter
from dollars_devices.ui import BLUE, NAVY, NEUTRAL_BAR, bridge_chart, chart_layout, page_header, show_chart, table
from dollars_devices.variance import mix_bridge

data = bundle()
quarter, institution, scope = filters(data["names"])
facts = data["facts"] if institution is None else data["facts"][data["facts"]["institution_id"] == institution]
k8 = next(k for k in data["kpis"] if k["id"] == "K8")

page_header(f"Cost and vendors for {scope}, {quarter}", "Is disposal cost in line, and what drove the change?",
            "The bridge splits the change in cost into volume (more or less weight), mix (a different blend of "
            "device types) and rate (each type's price per kilogram), so you know which lever to pull.")

before = previous_quarter(quarter)
st.subheader(f"Cost bridge: {before} to {quarter}")
if before not in data["quarters"]:
    st.info(f"{quarter} is the first quarter in the data, so there is no earlier quarter to compare with.")
else:
    b = mix_bridge(data["facts"], quarter, before, institution)
    show_chart(bridge_chart(b, before, quarter))
    old_rate = b["previous_total"] / b["previous_quantity"] if b["previous_quantity"] else 0.0
    st.markdown(
        f"- **Volume effect** = change in total kg × last quarter's average rate = ({fmt.kg(b['current_quantity'])} − "
        f"{fmt.kg(b['previous_quantity'])}) × ${old_rate:.2f} = **{fmt.money(b['volume_effect'], True)}**\n"
        f"- **Mix effect** = what this quarter's weight would have cost at last quarter's rate for each device type, "
        f"minus the same weight at last quarter's average rate = **{fmt.money(b['mix_effect'], True)}**. "
        "Positive means the blend shifted towards device types that cost more per kg.\n"
        f"- **Rate effect** = each device type's change in rate × this quarter's kg of that type = "
        f"**{fmt.money(b['rate_effect'], True)}**. This is the like-for-like price change.\n"
        f"- Check: {fmt.money(b['volume_effect'], True)} {fmt.money(b['mix_effect'], True)} "
        f"{fmt.money(b['rate_effect'], True)} = {fmt.money(b['change'], True)}, the whole change.")
    st.caption("Increases are orange (unfavourable for cost), decreases blue. Lots still in transit are not yet costed.")

st.subheader("Vendor scorecard (all quarters)")
card = vendor_scorecard(facts, data["tables"], data["register"])
if card.empty:
    st.info("No receipted lots for this selection.")
else:
    table(card[["vendor", "approved", "lots", "cost_per_kg", "recovery_pct", "median_certificate_days",
                "certificates_on_time_pct", "open_exceptions"]],
          cost_per_kg=st.column_config.NumberColumn("CAD per kg", format="$%.2f"),
          recovery_pct=st.column_config.NumberColumn("Recovery rate", format="%.1f%%"),
          median_certificate_days=st.column_config.NumberColumn("Days to certificate (median)", format="%.0f"),
          certificates_on_time_pct=st.column_config.NumberColumn("Certificates within 30 days", format="%.0f%%"),
          open_exceptions=st.column_config.NumberColumn("Open exceptions"))
    st.caption("One row per vendor across every quarter. Days to certificate counts from the receipt date to the "
               "destruction certificate; the 30-day mark is rule R05's deadline. Open exceptions are counted against "
               "the vendor named on the receipt.")

    st.subheader("How long do certificates take?")
    turnaround = certificate_turnaround(data["tables"]["receipts"])
    if institution is not None:
        turnaround = turnaround[turnaround["lot_id"].isin(facts["lot_id"])]
    names = data["tables"]["vendors"].set_index("vendor_id")["name"]
    fig = go.Figure()
    for vendor_id, rows in turnaround.groupby("vendor_id"):
        fig.add_trace(go.Box(x=rows["turnaround_days"], name=names[vendor_id], marker_color=BLUE, boxpoints="all",
                             jitter=0.4, pointpos=0, line=dict(width=1.5), fillcolor="rgba(47,95,168,0.08)",
                             hovertemplate="%{x} days<extra></extra>"))
    fig.add_vline(x=30, line=dict(color=NAVY, dash="dash"), annotation_text="30-day deadline (R05)",
                  annotation_position="top")
    show_chart(chart_layout(fig, height=300, showlegend=False, xaxis_title="Days from receipt to certificate"))
    st.caption("Each dot is one certificate; the box shows the middle half and the line inside it the median. "
               "Dots right of the dashed line arrived late, even though they did arrive.")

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

with st.expander("Terms used on this page"):
    st.markdown(terms_for(["Volume effect", "Mix effect", "Rate effect", "Recovery rate", "Certificate turnaround",
                           "Lot"], load_glossary()))
