"""Write the three headline findings from a fixed template.

Every finding says what changed, by how much, compared with what, the owner and
the next step. The template never claims a cause the data cannot show: the only
"driver" it names comes from the volume/rate bridge, which is arithmetic.
"""
from __future__ import annotations

from dollars_devices import fmt
from dollars_devices.kpis import comparisons, kpi_value, previous_quarter
from dollars_devices.rules import SEVERITY_ORDER
from dollars_devices.status import ON, RANK, distance, status
from dollars_devices.variance import cost_bridge

FINDING_KPIS = ["K3", "K4", "K5", "K7", "K8", "K1"]


def open_exceptions(register, institution=None):
    rows = register[register["status"] != "Resolved"]
    if institution is not None:
        rows = rows[rows["institution_id"] == institution]
    return rows


def exception_finding(bundle: dict, institution=None) -> dict:
    """The most severe group of open exceptions."""
    rows = open_exceptions(bundle["register"], institution)
    if rows.empty:
        return {"label": "FINDING 01 · CONTROLS · CLEAR", "tone": "good",
                "headline": "No open exceptions",
                "body": "Every rule passed or every exception has been resolved for this selection."}
    groups = rows.groupby(["rule_id", "rule_name", "severity", "owner", "action"]).agg(
        count=("exception_id", "size"), oldest=("age_days", "max")).reset_index()
    groups["order"] = groups["severity"].map(SEVERITY_ORDER)
    top = groups.sort_values(["order", "count"], ascending=[True, False]).iloc[0]
    plural = "exception" if top["count"] == 1 else "exceptions"
    return {
        "label": f"FINDING 01 · {top['rule_id']} · OLDEST OPEN {top['oldest']} DAYS",
        "tone": "bad" if top["severity"] in ("Critical", "High") else "watch",
        "headline": f"{top['rule_name']}: {top['count']} open {plural}",
        "body": f"{top['severity']} severity. Owner: {top['owner']}. Next step: {top['action']}",
        "action": top["action"],
        "link": {"page": "views/controls.py", "label": f"Open the {top['rule_id']} exceptions",
                 "state": {"register_rules": [top["rule_id"]]}},
    }


def kpi_finding(bundle: dict, quarter: str, institution=None) -> dict:
    """The KPI furthest on the wrong side of its target this quarter."""
    candidates = []
    for kpi in bundle["kpis"]:
        if kpi["id"] in FINDING_KPIS:
            value = kpi_value(kpi, bundle["data"], quarter, institution)["value"]
            label, near = status(value, kpi)
            if not fmt.is_missing(value):
                candidates.append((RANK[label], -distance(value, kpi), kpi, value, label, near))
    rank, _, kpi, value, label, near = sorted(candidates, key=lambda c: (c[0], c[1]))[0]
    c = comparisons(kpi, bundle["data"], quarter, institution, bundle["names"])
    unit = kpi["unit"]
    near_text = " It missed by less than its materiality threshold." if near else ""
    if label == ON:
        headline = f"All headline KPIs are on target in {quarter}"
    else:
        headline = f"{kpi['name']} is {fmt.kpi(value, unit)} in {quarter} against a {fmt.kpi(kpi['target'], unit)} target"
    return {
        "label": f"FINDING 02 · {kpi['id']} · {label.upper()}",
        "tone": {"Off target": "bad", "Watch": "watch"}.get(label, "good"),
        "headline": headline,
        "body": (f"Last quarter {fmt.kpi(c['last_quarter'], unit)}; same quarter last year "
                 f"{fmt.kpi(c['last_year'], unit)}; peer median {fmt.kpi(c['peer_median'], unit)}.{near_text} "
                 f"Owner: {kpi['owner']}."),
        "link": {"page": "views/performance.py", "label": f"Compare institutions on {kpi['id']}",
                 "state": {"perf_kpi": kpi["id"]}},
    }


def cost_finding(bundle: dict, quarter: str, institution=None) -> dict:
    """Why disposal cost changed: volume effect vs rate effect."""
    before = previous_quarter(quarter)
    if before not in bundle["quarters"]:
        return {"label": "FINDING 03 · K8 · COST BRIDGE", "tone": "neutral",
                "headline": "No earlier quarter to compare with",
                "body": f"{quarter} is the first quarter in the data, so no cost bridge can be calculated."}
    b = cost_bridge(bundle["facts"], quarter, before, institution)
    direction = "rose" if b["change"] >= 0 else "fell"
    lever = "volume (how much weight was sent)" if abs(b["volume_effect"]) >= abs(b["rate_effect"]) \
        else "rate (what was paid per kg)"
    return {
        "label": "FINDING 03 · K8 · COST BRIDGE", "tone": "neutral",
        "headline": f"Disposal cost {direction} {fmt.money(abs(b['change']))} against {before}",
        "body": (f"Volume effect {fmt.money(b['volume_effect'], True)} ({fmt.kg(b['previous_quantity'])} → "
                 f"{fmt.kg(b['current_quantity'])}). Rate effect {fmt.money(b['rate_effect'], True)} "
                 f"(${b['previous_rate']:.2f} → ${b['current_rate']:.2f} per kg). The larger driver is {lever}. "
                 "The rate effect also includes changes in device and vendor mix, and lots still in transit "
                 "are not yet costed."),
        "link": {"page": "views/costs.py", "label": "See the cost bridge", "state": {}},
    }


def build_findings(bundle: dict, quarter: str, institution=None) -> list[dict]:
    return [exception_finding(bundle, institution), kpi_finding(bundle, quarter, institution),
            cost_finding(bundle, quarter, institution)]
