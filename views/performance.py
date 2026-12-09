"""Page 2: how do institutions compare, and how has each KPI moved over eight quarters?"""
from html import escape

import plotly.graph_objects as go
import streamlit as st

from dollars_devices import fmt
from dollars_devices.app_state import bundle, filters
from dollars_devices.explain import load_glossary, terms_for
from dollars_devices.kpis import by_institution, comparisons, kpi_value, trend
from dollars_devices.status import status
from dollars_devices.ui import (
    BLUE,
    INSTITUTION_COLOURS,
    MUTED,
    NAVY,
    NEUTRAL_BAR,
    badge,
    chart_layout,
    page_header,
    show_chart,
    show_steps,
    table,
)

data = bundle()
quarter, institution, scope = filters(data["names"])
choices = {k["id"]: k for k in data["kpis"] if k["type"] != "count"}

page_header(f"Performance for {scope}, {quarter}", "How do institutions compare?",
            "Pick a KPI to rank the six institutions against the target and the peer median, then see the trend.")

st.session_state.setdefault("perf_kpi", "K3")     # K3 first, unless a finding link chose another KPI
kpi_id = st.segmented_control("KPI", list(choices), key="perf_kpi",
                              format_func=lambda k: f"{k} {choices[k]['name']}") or "K3"
kpi = choices[kpi_id]
unit = kpi["unit"]
st.markdown(f"**{kpi['question']}**  \nFormula: `{kpi['formula']}`.  \n"
            f"{'Higher' if kpi['direction'] == 'higher' else 'Lower'} is better. Owner: {kpi['owner']}.")

c = comparisons(kpi, data["data"], quarter, institution, data["names"])
with st.popover(f"How is {kpi_id} calculated for {scope}?"):
    show_steps(kpi, kpi_value(kpi, data["data"], quarter, institution))
label, near = status(c["current"], kpi)
cols = st.columns(5)
cols[0].html(f'<div class="card tile"><div class="name">{escape(scope)}</div><div class="value">'
             f'{fmt.kpi(c["current"], unit)}</div>{badge(label, near)}</div>')
for col, (name, key) in zip(cols[1:], [("Last quarter", "last_quarter"), ("Same quarter last year", "last_year"),
                                        ("Target", "target"), ("Peer median", "peer_median")]):
    col.html(f'<div class="card tile"><div class="name">{name}</div>'
             f'<div class="value">{fmt.kpi(c[key], unit)}</div></div>')

# ---- ranking
st.subheader(f"Ranking in {quarter}")
ranks = by_institution(kpi, data["data"], quarter, data["names"]).iloc[::-1]
median = ranks["value"].median()
colours = [BLUE if i == institution or institution is None else NEUTRAL_BAR for i in ranks["institution_id"]]
fig = go.Figure(go.Bar(x=ranks["value"], y=ranks["institution"], orientation="h", marker_color=colours,
                       text=[fmt.kpi(v, unit) for v in ranks["value"]], textposition="outside",
                       hovertemplate="%{y}: %{text}<extra></extra>"))
fig.add_vline(x=kpi["target"], line=dict(color=NAVY, width=2, dash="dash"),
              annotation_text=f"Target {fmt.kpi(kpi['target'], unit)}", annotation_position="top")
fig.add_vline(x=median, line=dict(color=MUTED, width=1, dash="dot"),
              annotation_text=f"Peer median {fmt.kpi(median, unit)}", annotation_position="bottom")
show_chart(chart_layout(fig, height=340, showlegend=False, margin=dict(l=8, r=70, t=34, b=30)))
st.caption("Best at the top. The dashed line is the target and the dotted line the peer median. "
           "Figures for the latest quarter can move as lots still in transit are receipted.")

# ---- trend
st.subheader("Eight-quarter trend")
fig = go.Figure()
for inst_id, name in data["names"].items():
    series = trend(kpi, data["data"], data["quarters"], inst_id)
    focus = institution is None or inst_id == institution
    fig.add_trace(go.Scatter(
        x=series["quarter"], y=series["value"], name=name, mode="lines+markers",
        line=dict(color=INSTITUTION_COLOURS[inst_id] if focus else "#D3DCE7", width=2),
        marker=dict(size=7), hovertemplate=f"{name} %{{x}}: %{{y:.2f}}<extra></extra>"))
portfolio = trend(kpi, data["data"], data["quarters"])
fig.add_trace(go.Scatter(x=portfolio["quarter"], y=portfolio["value"], name="Portfolio (weighted)",
                         mode="lines", line=dict(color=NAVY, width=3, dash="solid"),
                         hovertemplate="Portfolio %{x}: %{y:.2f}<extra></extra>"))
fig.add_hline(y=kpi["target"], line=dict(color=NAVY, width=1, dash="dash"))
show_chart(chart_layout(fig, height=400))
st.caption("Each line is one institution; the thick navy line is the weighted portfolio. "
           "The dashed line is the target. Use the table below for exact values.")

with st.expander("Terms used on this page"):
    st.markdown(terms_for(["Target", "Watch limit", "Near limit", "Materiality", "Peer median",
                           "Weighted (total over total)", "Percentage point (pp)"], load_glossary()))

with st.expander("Show the data"):
    table(ranks.iloc[::-1][["institution", "value", "numerator", "denominator", "status", "near_limit"]],
          value=st.column_config.NumberColumn(f"Value ({unit})", format="%.2f"))
    table(portfolio, value=st.column_config.NumberColumn(f"Portfolio ({unit})", format="%.2f"))
