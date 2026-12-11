"""Page 1: what needs attention this quarter? Three findings, one action, eight KPIs."""
from html import escape

import streamlit as st

from dollars_devices.app_state import bundle, filters
from dollars_devices.custody import custody_chain
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.findings import build_findings
from dollars_devices.kpis import kpi_histories, kpi_table
from dollars_devices.quality import weakest
from dollars_devices.report import report_pack_html
from dollars_devices.ui import bridge_chart, calculation_switch, custody_chain_html, finding_card, page_header, tiles

data = bundle()
quarter, institution, scope = filters(data["names"])

page_header(f"Executive summary for {scope}, lots retired in {quarter}", "What needs attention this quarter?",
            "Can the organisation prove that every retired device was received by an approved vendor and, "
            "where it held data, destroyed with a certificate? And what did that cost?")

chain = custody_chain(data["facts"], data["tables"]["vendors"], quarter, institution)
st.html(custody_chain_html(chain))
for column, step in zip(st.columns(4), chain):               # a button under each broken step
    lots = "lot" if step["broken"] == 1 else "lots"
    if step["rule"] and step["broken"] and column.button(f"Show the {step['broken']} {lots} ({step['rule']})",
                                                         key=f"chain_{step['rule']}", width="stretch"):
        st.session_state["register_rules"] = [step["rule"]]
        st.switch_page("views/controls.py")

findings = build_findings(data, quarter, institution)
for number, (column, finding) in enumerate(zip(st.columns(3), findings)):
    column.html(finding_card(finding))
    if finding.get("bridge"):                                 # the cost finding gets a small waterfall
        column.plotly_chart(bridge_chart(finding["bridge"], finding["previous"], quarter, height=150, compact=True),
                            config={"displayModeBar": False}, width="stretch", key="mini_bridge")
    link = finding.get("link")
    if link and column.button(link["label"], key=f"finding_link_{number}", width="stretch"):
        st.session_state.update(link["state"])      # pre-set the filters on the next page
        st.switch_page(link["page"])

action = findings[0].get("action")
if action:
    st.html(f'<div class="action"><div class="label">Recommended action</div>'
            f'<div class="text">{escape(action)}</div></div>')

st.subheader(f"KPIs for lots retired in {quarter}")
show_calc = calculation_switch("summary_calc")
table = kpi_table(data["kpis"], data["data"], quarter, institution).set_index("id")
kpis = {k["id"]: k for k in data["kpis"]}
histories = kpi_histories(data["kpis"], data["data"], data["quarters"], institution)
tiles(table.loc[["K3", "K4", "K5", "K6"]].reset_index().itertuples(), kpis, histories, show_calc)
tiles(table.loc[["K7", "K8", "K1", "K2"]].reset_index().itertuples(), kpis, histories, show_calc)
st.caption("K6 counts exceptions open more than 30 days at the report date, across all quarters. "
           "K1 and K2 are cost context from quarterly financials.")

table_name, dimension, score = weakest(data["quality"])
left, right = st.columns([3, 1])
left.html(f'<div class="note"><strong>Data quality:</strong> lowest score {score:.1f}% '
          f'({dimension} of {table_name}). Every KPI can be traced and recalculated on the '
          'Definitions and data quality page.</div>')
right.download_button("Download report pack", report_pack_html(data, quarter, institution),
                      file_name=f"report_pack_{quarter}.html", mime="text/html",
                      help="A one-page summary you can open in a browser or print to PDF.")

with st.expander("Terms used on this page"):
    st.markdown(terms_for(["Lot", "Due", "Custody chain", "Data-bearing", "Destruction certificate", "Exception", "Near limit",
                           "Weighted (total over total)", "Volume effect", "Mix effect", "Rate effect", "Synthetic data"],
                          load_glossary()))

with st.expander("How to read this page"):
    st.markdown(
        "- **The custody chain** follows this quarter's lots through each step of disposal. "
        "A step shows ✓ when every lot passed it, or ✕ with the number that broke it and the rule that flags them.\n"
        "- **Findings** are written from a fixed template: what changed, by how much, compared with what, "
        "who owns it and the next step. They never claim a cause the data cannot show.\n"
        "- **Show how each number is calculated** lists every KPI's calculation with the real numbers. "
        "Hover over a KPI's name to see the question it answers. The small line on each card is its trend "
        "over eight quarters, and the arrow compares it with last quarter.\n"
        "- **Status** uses a word and a symbol, not colour alone: ✓ On target, ▲ Watch, ✕ Off target. "
        "*Near limit* means the KPI missed the next better status by less than its materiality threshold.\n"
        "- **Portfolio figures** divide totals by totals, so larger institutions count for more.\n"
        "- All data is synthetic. Targets are assumptions you can change in `config/kpis.json`.")
