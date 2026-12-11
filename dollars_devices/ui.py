"""Shared look and feel: colours, CSS, chart defaults and small HTML building blocks.

Every piece of text placed into HTML goes through html.escape, so a value in a
data file can never inject markup into the page.
"""
from __future__ import annotations

import base64
from html import escape

import plotly.graph_objects as go
import streamlit as st

from dollars_devices import fmt
from dollars_devices.explain import kpi_steps

# Each colour has one job. Teal only ever means "proof exists".
NAVY, BLUE, TEAL = "#13294B", "#2F5FA8", "#0E7C74"
INK, MUTED, LINE, SURFACE = "#13294B", "#4F627A", "#C9D4E2", "#FBFCFE"
RED, AMBER = "#B3261E", "#9A6300"
NEUTRAL_BAR = "#A9BBD1"
# Institution colours: fixed order, never brand colours, checked for colour-blind separation.
INSTITUTION_COLOURS = {"INST-A": "#257de0", "INST-B": "#f47230", "INST-C": "#00b894",
                       "INST-D": "#f2a600", "INST-E": "#ee7fac", "INST-F": "#6a4ce2"}
STATUS_STYLE = {  # (icon, css class) — status is never shown by colour alone
    "On target": ("✓", "good"), "Watch": ("▲", "watch"), "Off target": ("✕", "bad"), "No data": ("–", "none"),
}
TONE_ICON = {"good": "✓", "watch": "▲", "bad": "✕", "neutral": ""}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;500;600;700&family=Source+Serif+4:opsz,wght@8..60,600&display=swap');
.stApp *:not([data-testid="stIconMaterial"]) {font-family: "Public Sans", "Segoe UI", Arial, sans-serif;}
.stApp {background: #FBFCFE; color: #13294B;}
.block-container {max-width: 1240px; padding-top: 3.5rem; padding-bottom: 3rem;}
h1, h2, h3 {color: #13294B; letter-spacing: -0.01em;}
h1 {font-size: 2rem !important; font-weight: 700 !important; line-height: 1.2 !important;}
h2 {font-size: 1.25rem !important; font-weight: 600 !important; margin-top: 1.6rem !important;}
h3 {font-size: 1.05rem !important; font-weight: 600 !important;}
[data-testid="stSidebar"] {background: #EEF2F8; border-right: 1px solid #C9D4E2;}

.page-head {margin-bottom: 28px;}
.page-head .context {color: #4F627A; font-size: .9rem;}
.page-head h1 {margin: 2px 0 8px; padding: 0;}
.page-head p {color: #4F627A; margin: 0; max-width: 68ch; line-height: 1.55;}
.brand {font-family: "Source Serif 4", Georgia, serif !important; font-weight: 600; font-size: 1.2rem; color: #13294B;}
.synthetic {border-left: 3px solid #2F5FA8; color: #33475F; padding: 2px 0 2px 10px; font-size: .8rem; line-height: 1.5;}
.note {font-size: .84rem; color: #4F627A;}

/* The custody chain: the one bold element. A line runs through four steps;
   each segment is teal when every lot passed, red when any broke. */
.chain {display: grid; grid-template-columns: repeat(4, 1fr); margin: 4px 0 36px;}
.step {position: relative; border-top: 4px solid #13294B; padding: 22px 24px 0 0;}
.step::before {content: ""; position: absolute; top: -11px; left: 0; width: 12px; height: 12px;
               border-radius: 50%; background: #FBFCFE; border: 3px solid currentColor;}
.step.start {color: #13294B;} .step.proven {color: #0E7C74; border-top-color: #0E7C74;}
.step.broken {color: #B3261E; border-top-color: #B3261E;}
.step .name {color: #4F627A; font-size: .88rem; font-weight: 500;}
.step .value {color: #13294B; font-size: 2.6rem; font-weight: 600; line-height: 1.1; margin: 4px 0 2px;
              font-variant-numeric: tabular-nums;}
.step .of {color: #4F627A; font-size: .88rem; font-weight: 400; margin-left: 4px;}
.step .result {font-size: .86rem; font-weight: 600; margin-top: 6px; line-height: 1.45;}
.step .upstream {color: #4F627A; font-size: .8rem; margin-top: 2px;}

/* Findings read like an audit memo: a rule above, a serif headline, plain text. */
.finding {border-top: 1px solid #13294B; padding-top: 12px; height: 100%;}
.finding .label {font-size: .82rem; color: #4F627A; font-weight: 500;}
.finding .label .icon {font-weight: 700; margin-right: 4px;}
.finding.bad .icon {color: #B3261E;} .finding.watch .icon {color: #9A6300;} .finding.good .icon {color: #0E7C74;}
.finding .headline {font-family: "Source Serif 4", Georgia, serif !important; font-size: 1.22rem; font-weight: 600;
                    color: #13294B; margin: 6px 0 8px; line-height: 1.3;}
.finding .body {font-size: .9rem; color: #33475F; line-height: 1.6;}
.action {border-left: 4px solid #2F5FA8; background: #EEF2F8; padding: 14px 18px; margin-top: 18px;}
.action .label {font-size: .84rem; color: #4F627A; font-weight: 600;}
.action .text {font-size: 1rem; margin-top: 4px; line-height: 1.5; color: #13294B;}

/* KPI tiles: ledger columns divided by a hairline, not floating cards. */
.tile {border-left: 1px solid #C9D4E2; padding: 4px 0 6px 16px; min-height: 150px;}
.tile .name {font-size: .84rem; color: #4F627A; font-weight: 500; min-height: 2.4em;}
.tile .value {font-size: 1.75rem; font-weight: 600; color: #13294B; font-variant-numeric: tabular-nums; margin: 4px 0 8px;}
.tile .spark {display: block; margin: 10px 0 2px;}
.tile .change {font-size: .78rem; font-weight: 600; font-variant-numeric: tabular-nums; margin-top: 2px;}
.tile .change.better {color: #0B5F59;} .tile .change.worse {color: #8E1F18;} .tile .change.same {color: #4F627A;}
.tile .foot {font-size: .78rem; color: #4F627A; margin-top: 8px; font-variant-numeric: tabular-nums; line-height: 1.5;}
.badge {display: inline-block; font-size: .76rem; font-weight: 600; border-radius: 2px; padding: 2px 7px; margin-right: 4px;}
.badge.good {color: #0B5F59; background: #DDF0EE;} .badge.watch {color: #6B4700; background: #FBEFD2;}
.badge.bad {color: #8E1F18; background: #F9E3E1;} .badge.none {color: #4F627A; background: #EEF2F8;}
.badge.near {color: #33475F; background: transparent; border: 1px solid #A9BBD1;}

.stButton > button, .stDownloadButton > button {border-radius: 3px; font-weight: 600;}
.stDownloadButton > button {background: #2F5FA8; color: #fff; border: 1px solid #2F5FA8;}
.stDownloadButton > button:hover {background: #234A86; color: #fff;}
button:focus-visible, a:focus-visible {outline: 3px solid #0E7C74 !important; outline-offset: 2px;}
@media (max-width: 760px) {
  .block-container {padding: 3.5rem 1rem 2rem;} h1 {font-size: 1.55rem !important;}
  .chain {grid-template-columns: 1fr; gap: 26px;} .step .value {font-size: 2rem;}
  .tile .value {font-size: 1.4rem;}
}
@media (prefers-reduced-motion: reduce) {* {transition: none !important; animation: none !important;}}
</style>
"""


def apply_theme() -> None:
    st.html(CSS)


def page_header(context: str, title: str, intro: str) -> None:
    """Page title as a question, with a plain line above saying what is being shown."""
    st.html(f'<div class="page-head"><div class="context">{escape(context)}</div>'
            f'<h1>{escape(title)}</h1><p>{escape(intro)}</p></div>')


def badge(label: str, near: bool = False) -> str:
    icon, css = STATUS_STYLE.get(label, ("–", "none"))
    near_html = '<span class="badge near">Near limit</span>' if near else ""
    return f'<span class="badge {css}">{icon} {escape(label)}</span>{near_html}'


def finding_card(finding: dict) -> str:
    tone = finding.get("tone", "neutral")
    icon = TONE_ICON.get(tone, "")
    icon_html = f'<span class="icon">{icon}</span>' if icon else ""
    return (f'<div class="finding {escape(tone)}">'
            f'<div class="label">{icon_html}{escape(finding["label"])}</div>'
            f'<div class="headline">{escape(finding["headline"])}</div>'
            f'<div class="body">{escape(finding["body"])}</div></div>')


def sparkline(values: list[float], min_span: float = 0.0, width: int = 110, height: int = 26) -> str:
    """A tiny line of the KPI over the eight quarters, embedded as an SVG image. The last point is marked.

    `min_span` stops a flat KPI from looking jumpy: the vertical scale always covers at least that
    range (we pass the gap between target and watch limit). Gaps are skipped; fewer than two points
    gives "".
    """
    points = [(i, v) for i, v in enumerate(values) if not fmt.is_missing(v)]
    if len(points) < 2:
        return ""
    low, high = min(v for _, v in points), max(v for _, v in points)
    if high - low < min_span:                       # widen the scale around the middle
        middle = (high + low) / 2
        low, high = middle - min_span / 2, middle + min_span / 2
    spread = (high - low) or 1
    step = width / max(len(values) - 1, 1)

    def xy(i, v):
        return f"{i * step:.1f},{height - 3 - (v - low) / spread * (height - 6):.1f}"

    line = " ".join(xy(i, v) for i, v in points)
    last_x, last_y = xy(*points[-1]).split(",")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="-3 0 {width + 6} '
           f'{height}"><polyline points="{line}" fill="none" stroke="#8193AB" stroke-width="1.5"/>'
           f'<circle cx="{last_x}" cy="{last_y}" r="2.5" fill="#13294B"/></svg>')
    encoded = base64.b64encode(svg.encode()).decode()
    return (f'<img class="spark" src="data:image/svg+xml;base64,{encoded}" width="{width + 6}" height="{height}" '
            f'alt="Trend over {len(values)} quarters">')


def change_line(row) -> str:
    """Change against last quarter, with an arrow and a word saying whether it is better or worse."""
    if row.unit == "count" or fmt.is_missing(row.value) or fmt.is_missing(row.last_quarter):
        return ""
    change = row.value - row.last_quarter
    if abs(change) < 1e-9:
        return '<div class="change same">No change vs last quarter</div>'
    better = (change > 0) == (row.direction == "higher")
    arrow = "▲" if change > 0 else "▼"
    amount = f"${abs(change):.2f}/kg" if row.unit == "CAD/kg" else f"{abs(change):.2f} pp"
    css, word = ("better", "better") if better else ("worse", "worse")
    return f'<div class="change {css}">{arrow} {amount} vs last quarter ({word})</div>'


def kpi_tile(row, question: str = "", history: list[float] | None = None) -> str:
    """One KPI card: name, value, status, an eight-quarter trend line and the change vs last quarter.

    Hovering over the name shows the business question the KPI answers.
    """
    if row.unit == "count":
        foot = f"Target {fmt.kpi(row.target, row.unit)}<br>Counted at the report date"
    else:
        foot = f"Target {fmt.kpi(row.target, row.unit)}"
    return (f'<div class="tile"><div class="name" title="{escape(question)}">{escape(row.id)} {escape(row.name)}</div>'
            f'<div class="value">{fmt.kpi(row.value, row.unit)}</div>{badge(row.status, row.near_limit)}'
            f'{sparkline(history or [], abs(row.watch_limit - row.target))}{change_line(row)}'
            f'<div class="foot">{foot}</div></div>')


def tiles(rows, kpis: dict | None = None, histories: dict | None = None, show_calc: bool = False,
          per_row: int = 4) -> None:
    """Show KPI cards in rows. `histories` maps KPI id -> eight quarterly values for the trend line.
    With show_calc on, each card also lists its calculation step by step with the real numbers."""
    rows = list(rows)
    for start in range(0, len(rows), per_row):
        columns = st.columns(per_row)
        for column, row in zip(columns, rows[start:start + per_row]):
            kpi = (kpis or {}).get(row.id)
            column.html(kpi_tile(row, kpi["question"] if kpi else "", (histories or {}).get(row.id)))
            if kpi and show_calc:
                with column.container(border=False):
                    steps = kpi_steps(kpi, {"value": row.value, "numerator": row.numerator,
                                            "denominator": row.denominator})
                    st.markdown("\n".join(f"{n}. {step}" for n, step in enumerate(steps, start=1)))


def calculation_switch(key: str) -> bool:
    """One quiet switch instead of a button on every card."""
    return st.toggle("Show how each number is calculated", key=key,
                     help="Lists each KPI's calculation with the real numbers under its card.")


def show_steps(kpi: dict, result: dict) -> None:
    """The plain-English calculation for one KPI, as a numbered list."""
    st.markdown(f"**{kpi['id']} {kpi['name']}**: {kpi['question']}")
    st.markdown("\n".join(f"{n}. {step}" for n, step in enumerate(kpi_steps(kpi, result), start=1)))
    st.caption(f"Formula: {kpi['formula']}. Owner: {kpi['owner']}.")


def chain_step(step: dict) -> str:
    """One step of the custody chain: lots that passed, and what broke (with its rule)."""
    lots = "lot" if step["of"] == 1 else "lots"
    if step["rule"] is None:
        css, result = "start", ""
    elif step["broken"]:
        css = "broken"
        result = f'✕ {step["broken"]} {escape(step["break_text"])} ({escape(step["rule"])})'
    else:
        css, result = "proven", "✓ Nothing missing"
    upstream = step.get("upstream", 0)
    extra = f'<div class="upstream">{upstream} more have no receipt yet (counted in R01)</div>' if upstream else ""
    of_text = lots if step["rule"] is None else f"of {step['of']} {lots}"
    return (f'<div class="step {css}"><div class="name">{escape(step["step"])}</div>'
            f'<div class="value">{step["passed"]}<span class="of">{of_text}</span></div>'
            f'<div class="result">{result}</div>{extra}</div>')


def custody_chain_html(steps: list[dict]) -> str:
    """The four steps side by side, joined by one line."""
    return '<div class="chain">' + "".join(chain_step(s) for s in steps) + "</div>"


def chart_layout(fig: go.Figure, height: int = 360, **kwargs) -> go.Figure:
    """Quiet axes and grid so the data stands out."""
    settings = dict(
        height=height, margin=dict(l=8, r=24, t=16, b=8), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Public Sans, Segoe UI, Arial, sans-serif", size=13, color=INK),
        hoverlabel=dict(font_family="Public Sans, Arial, sans-serif", bgcolor="#FFFFFF"),
        legend=dict(orientation="h", y=-0.15, x=0, title=None))
    settings.update(kwargs)          # a page can override any default, e.g. a wider margin
    fig.update_layout(**settings)
    fig.update_xaxes(gridcolor="#E6ECF4", zerolinecolor="#C9D4E2", linecolor="#C9D4E2")
    fig.update_yaxes(gridcolor="#E6ECF4", zerolinecolor="#C9D4E2", linecolor="#C9D4E2")
    return fig


def bridge_chart(b: dict, previous: str, quarter: str, height: int = 340, compact: bool = False) -> go.Figure:
    """Waterfall from last quarter's cost to this quarter's: volume, then mix, then rate.

    Increases are orange (worse for cost) and decreases blue. Teal is kept for "proof exists" only.
    """
    labels = ([previous, "Volume", "Mix", "Rate", quarter] if compact
              else [f"{previous} cost", "Volume effect", "Mix effect", "Rate effect", f"{quarter} cost"])
    values = [b["previous_total"], b["volume_effect"], b["mix_effect"], b["rate_effect"], b["current_total"]]
    text = [fmt.money(values[0]), fmt.money(values[1], True), fmt.money(values[2], True),
            fmt.money(values[3], True), fmt.money(values[4])]
    fig = go.Figure(go.Waterfall(
        x=labels, measure=["absolute", "relative", "relative", "relative", "total"], y=values,
        text=None if compact else text, textposition="outside", connector=dict(line=dict(color="#C9D4E2")),
        increasing=dict(marker=dict(color="#C2571A")), decreasing=dict(marker=dict(color=BLUE)),
        totals=dict(marker=dict(color=NAVY)), customdata=text, hovertemplate="%{x}: %{customdata}<extra></extra>"))
    fig = chart_layout(fig, height=height, showlegend=False)
    fig.update_yaxes(rangemode="tozero")            # bars start at zero so their heights are honest
    if compact:
        fig.update_layout(margin=dict(l=0, r=0, t=4, b=0), font=dict(size=11))
        fig.update_yaxes(visible=False)
    return fig


def show_chart(fig: go.Figure) -> None:
    st.plotly_chart(fig, config={"displayModeBar": False}, width="stretch")


# Friendly column headings used by every table on every page
COLUMN_LABELS = {
    "exception_id": "Exception", "rule_id": "Rule ID", "rule_name": "Rule", "severity": "Severity",
    "institution": "Institution", "institution_id": "Institution ID", "quarter": "Quarter",
    "age_days": "Age (days)", "status": "Status", "owner": "Owner", "detail": "What is wrong",
    "action": "Next step", "status_note": "Latest note", "vendor": "Vendor", "approved": "Approved",
    "lots": "Lots", "near_limit": "Near limit", "numerator": "Numerator", "denominator": "Denominator",
    "id": "ID", "name": "Name", "type": "Type", "question": "Question it answers", "formula": "Formula",
    "unit": "Unit", "direction": "Better when", "target": "Target", "watch_limit": "Watch limit",
    "materiality": "Materiality", "days_overdue": "Days overdue", "cause": "Root cause",
}


def table(frame, **column_config) -> None:
    """Show a table with readable headings; pass extra column settings to override."""
    config = {c: COLUMN_LABELS[c] for c in frame.columns if c in COLUMN_LABELS}
    config.update(column_config)
    st.dataframe(frame, hide_index=True, width="stretch", column_config=config)
