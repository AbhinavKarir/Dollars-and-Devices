"""Shared look and feel: colours, CSS, chart defaults and small HTML building blocks.

Every piece of text placed into HTML goes through html.escape, so a value in a
data file can never inject markup into the page.
"""
from __future__ import annotations

from html import escape

import plotly.graph_objects as go
import streamlit as st

from dollars_devices import fmt
from dollars_devices.explain import kpi_steps

NAVY, BLUE, TEAL = "#142D4E", "#2459B8", "#087F78"
INK, MUTED, LINE, SURFACE = "#172B45", "#52657A", "#D6DFEA", "#F5F7FA"
NEUTRAL_BAR = "#A9BBD1"
# Institution colours: fixed order, never brand colours, checked for colour-blind separation.
INSTITUTION_COLOURS = {"INST-A": "#257de0", "INST-B": "#f47230", "INST-C": "#00b894",
                       "INST-D": "#f2a600", "INST-E": "#ee7fac", "INST-F": "#6a4ce2"}
STATUS_STYLE = {  # (icon, css class) — status is never shown by colour alone
    "On target": ("✓", "good"), "Watch": ("▲", "watch"), "Off target": ("✕", "bad"), "No data": ("–", "none"),
}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
.stApp *:not([data-testid="stIconMaterial"]) {font-family: Inter, "Segoe UI", Arial, sans-serif;}
.stApp {background: #F5F7FA; color: #172B45;}
.block-container {max-width: 1280px; padding-top: 4rem; padding-bottom: 3rem;}
h1, h2, h3 {color: #142D4E; letter-spacing: -0.015em;}
h1 {font-size: 1.9rem !important; font-weight: 700 !important;}
h2 {font-size: 1.3rem !important; font-weight: 650 !important; margin-top: 1.4rem !important;}
h3 {font-size: 1.05rem !important; font-weight: 650 !important;}
[data-testid="stSidebar"] {background: #EAF0F7; border-right: 1px solid #CFD9E6;}
.eyebrow {color: #52657A; text-transform: uppercase; letter-spacing: .1em; font-size: .72rem; font-weight: 600;}
.page-head {border-bottom: 2px solid #142D4E; padding-bottom: 14px; margin-bottom: 18px;}
.page-head h1 {margin: 4px 0 6px; padding: 0;}
.page-head p {color: #52657A; margin: 0; max-width: 820px;}
.brand {font-weight: 700; letter-spacing: .12em; font-size: .8rem; color: #142D4E;}
.synthetic {background: #E6EDF7; color: #334E6E; border-radius: 4px; padding: 8px 10px; font-size: .78rem; line-height: 1.45;}
.card {background: #fff; border: 1px solid #D6DFEA; border-radius: 6px; padding: 16px 18px; height: 100%;}
.finding {border-left: 4px solid #2459B8;}
.finding.bad {border-left-color: #B42335;} .finding.watch {border-left-color: #B7791F;}
.finding.good {border-left-color: #0F7B5F;} .finding.neutral {border-left-color: #087F78;}
.finding .label {font-size: .68rem; letter-spacing: .12em; color: #52657A; font-weight: 700;}
.finding .headline {font-size: 1.02rem; font-weight: 650; color: #142D4E; margin: 8px 0 6px; line-height: 1.35;}
.finding .body {font-size: .86rem; color: #3D5068; line-height: 1.55;}
.tile {min-height: 178px;}
.tile .name {font-size: .8rem; color: #52657A; font-weight: 500; min-height: 2.2em;}
.tile .value {font-size: 1.7rem; font-weight: 650; color: #142D4E; font-variant-numeric: tabular-nums; margin: 4px 0 8px;}
.tile .foot {font-size: .76rem; color: #52657A; margin-top: 8px; font-variant-numeric: tabular-nums;}
.badge {display: inline-block; font-size: .72rem; font-weight: 650; border-radius: 3px; padding: 3px 8px; margin-right: 4px;}
.badge.good {color: #075B50; background: #DCF1EB;} .badge.watch {color: #6B4700; background: #FFF0CC;}
.badge.bad {color: #9B2632; background: #FBE6E8;} .badge.none {color: #465A72; background: #EAF0F7;}
.badge.near {color: #334E6E; background: #fff; border: 1px solid #A9BBD1;}
.action {background: #142D4E; color: #fff; border-radius: 6px; padding: 14px 18px;}
.action .label {font-size: .68rem; letter-spacing: .12em; color: #B9CBE3; font-weight: 700;}
.action .text {font-size: .95rem; margin-top: 6px; line-height: 1.5;}
.note {font-size: .82rem; color: #52657A;}
.stDownloadButton > button {background: #2459B8; color: #fff; border: 1px solid #2459B8; border-radius: 4px; font-weight: 600;}
.stDownloadButton > button:hover {background: #173E86; color: #fff;}
button:focus-visible, a:focus-visible {outline: 3px solid #087F78 !important; outline-offset: 2px;}
@media (max-width: 760px) {.block-container {padding: 1rem;} h1 {font-size: 1.5rem !important;} .tile .value {font-size: 1.4rem;}}
</style>
"""


def apply_theme() -> None:
    st.html(CSS)


def page_header(eyebrow: str, title: str, intro: str) -> None:
    st.html(f'<div class="page-head"><div class="eyebrow">{escape(eyebrow)}</div>'
            f'<h1>{escape(title)}</h1><p>{escape(intro)}</p></div>')


def badge(label: str, near: bool = False) -> str:
    icon, css = STATUS_STYLE.get(label, ("–", "none"))
    near_html = '<span class="badge near">Near limit</span>' if near else ""
    return f'<span class="badge {css}">{icon} {escape(label)}</span>{near_html}'


def finding_card(finding: dict) -> str:
    return (f'<div class="card finding {escape(finding.get("tone", "neutral"))}">'
            f'<div class="label">{escape(finding["label"])}</div>'
            f'<div class="headline">{escape(finding["headline"])}</div>'
            f'<div class="body">{escape(finding["body"])}</div></div>')


def kpi_tile(row, question: str = "") -> str:
    """One KPI card: name, value, status badge, and target / last quarter underneath.

    Hovering over the name shows the business question the KPI answers.
    """
    if row.unit == "count":
        foot = f"Target {fmt.kpi(row.target, row.unit)} · at the report date"
    else:
        foot = f"Target {fmt.kpi(row.target, row.unit)} · Last quarter {fmt.kpi(row.last_quarter, row.unit)}"
    return (f'<div class="card tile"><div class="name" title="{escape(question)}">{escape(row.id)} · {escape(row.name)}</div>'
            f'<div class="value">{fmt.kpi(row.value, row.unit)}</div>{badge(row.status, row.near_limit)}'
            f'<div class="foot">{foot}</div></div>')


def tiles(rows, kpis: dict | None = None, per_row: int = 4) -> None:
    """Show KPI cards in rows. With `kpis` (id -> config), each card gets a
    "How is this calculated?" button that lists the steps with the real numbers."""
    rows = list(rows)
    for start in range(0, len(rows), per_row):
        columns = st.columns(per_row)
        for column, row in zip(columns, rows[start:start + per_row]):
            kpi = (kpis or {}).get(row.id)
            column.html(kpi_tile(row, kpi["question"] if kpi else ""))
            if kpi:
                with column.popover("How is this calculated?", width="stretch"):
                    show_steps(kpi, {"value": row.value, "numerator": row.numerator,
                                     "denominator": row.denominator})


def show_steps(kpi: dict, result: dict) -> None:
    """The plain-English calculation for one KPI, as a numbered list."""
    st.markdown(f"**{kpi['id']} {kpi['name']}**: {kpi['question']}")
    st.markdown("\n".join(f"{n}. {step}" for n, step in enumerate(kpi_steps(kpi, result), start=1)))
    st.caption(f"Formula: {kpi['formula']}. Owner: {kpi['owner']}.")


def chart_layout(fig: go.Figure, height: int = 360, **kwargs) -> go.Figure:
    """Quiet axes and grid so the data stands out."""
    settings = dict(
        height=height, margin=dict(l=8, r=24, t=16, b=8), paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF",
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=13, color=INK),
        hoverlabel=dict(font_family="Inter, Arial, sans-serif", bgcolor="#FFFFFF"),
        legend=dict(orientation="h", y=-0.15, x=0, title=None))
    settings.update(kwargs)          # a page can override any default, e.g. a wider margin
    fig.update_layout(**settings)
    fig.update_xaxes(gridcolor="#E8EEF5", zerolinecolor="#CFD9E6", linecolor="#CFD9E6")
    fig.update_yaxes(gridcolor="#E8EEF5", zerolinecolor="#CFD9E6", linecolor="#CFD9E6")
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
    "materiality": "Materiality",
}


def table(frame, **column_config) -> None:
    """Show a table with readable headings; pass extra column settings to override."""
    config = {c: COLUMN_LABELS[c] for c in frame.columns if c in COLUMN_LABELS}
    config.update(column_config)
    st.dataframe(frame, hide_index=True, width="stretch", column_config=config)
