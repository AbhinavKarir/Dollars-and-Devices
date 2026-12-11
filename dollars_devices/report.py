"""Build the one-page report pack: a self-contained HTML page a manager can open or print to PDF."""
from __future__ import annotations

from html import escape

from dollars_devices import fmt
from dollars_devices.findings import build_findings, open_exceptions
from dollars_devices.kpis import kpi_table

STYLE = """
body{font-family:"Public Sans",Segoe UI,Arial,sans-serif;color:#172B45;max-width:900px;margin:32px auto;
     padding:0 24px;line-height:1.5}
h1{font-family:"Source Serif 4",Georgia,serif;font-size:26px;font-weight:600;margin:0}
h2{font-size:16px;margin:28px 0 8px;border-bottom:1px solid #CFD9E6;padding-bottom:4px}
.banner{background:#E6EDF7;padding:8px 12px;font-size:13px;margin:12px 0}
.card{border:1px solid #D6DFEA;border-left:4px solid #2459B8;padding:10px 14px;margin:10px 0}
.label{font-size:11px;letter-spacing:.08em;color:#52657A;font-weight:600}
table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:6px;border-bottom:1px solid #E2E8F0}
td.num{text-align:right;font-variant-numeric:tabular-nums}
"""


def report_pack_html(bundle: dict, quarter: str, institution: str | None = None) -> str:
    scope = bundle["names"].get(institution, "All institutions")
    findings = build_findings(bundle, quarter, institution)
    table = kpi_table(bundle["kpis"], bundle["data"], quarter, institution)
    exceptions = open_exceptions(bundle["register"], institution).head(10)

    cards = "".join(
        f'<div class="card"><div class="label">{escape(f["label"])}</div>'
        f'<strong>{escape(f["headline"])}</strong><div>{escape(f["body"])}</div></div>' for f in findings)
    kpi_rows = "".join(
        f"<tr><td>{escape(r.id)} {escape(r.name)}</td><td class='num'>{fmt.kpi(r.value, r.unit)}</td>"
        f"<td class='num'>{fmt.kpi(r.target, r.unit)}</td><td>{escape(r.status)}{' (near limit)' if r.near_limit else ''}</td>"
        f"<td>{escape(r.owner)}</td></tr>" for r in table.itertuples())
    exception_rows = "".join(
        f"<tr><td>{escape(r.exception_id)}</td><td>{escape(r.rule_name)}</td><td>{escape(r.severity)}</td>"
        f"<td class='num'>{r.age_days}</td><td>{escape(r.owner)}</td><td>{escape(r.status)}</td></tr>"
        for r in exceptions.itertuples())
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>Dollars &amp; Devices report pack: {escape(quarter)}</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Public+Sans:wght@400;600&family=Source+Serif+4:opsz,wght@8..60,600&display=swap">
<style>{STYLE}</style></head><body>
<h1>Asset disposition controls: report pack</h1>
<div>{escape(scope)}, {escape(quarter)}, report date {escape(bundle['report_date'])}</div>
<div class="banner">All data is synthetic and every institution and vendor is fictional. Targets are case-study assumptions.</div>
<h2>Findings</h2>{cards}
<h2>KPIs ({escape(quarter)})</h2>
<table><tr><th>KPI</th><th>Value</th><th>Target</th><th>Status</th><th>Owner</th></tr>{kpi_rows}</table>
<h2>Top open exceptions (all quarters)</h2>
<table><tr><th>ID</th><th>Rule</th><th>Severity</th><th>Age (days)</th><th>Owner</th><th>Status</th></tr>{exception_rows}</table>
</body></html>"""
