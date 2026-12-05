"""Turn a KPI value into a status a manager can read: On target, Watch or Off target.

Boundaries (all set in config/kpis.json):
- "higher is better": value >= target is On target; value >= watch_limit is Watch; below that is Off target.
- "lower is better":  value <= target is On target; value <= watch_limit is Watch; above that is Off target.
A value exactly on the watch limit is Watch, not Off target.

"Near limit" marks a value that only just missed the next better status (by no
more than the KPI's materiality), so a 0.2-point miss is not presented the same
way as a 10-point miss. Values on target are never flagged.
"""
from __future__ import annotations

import math

ON, WATCH, OFF, NO_DATA = "On target", "Watch", "Off target", "No data"
RANK = {OFF: 0, WATCH: 1, NO_DATA: 2, ON: 3}       # used to sort the worst first


def status(value: float, kpi: dict) -> tuple[str, bool]:
    """Return (status label, near_limit flag) for one KPI value."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return NO_DATA, False
    target, watch = kpi["target"], kpi["watch_limit"]
    if kpi["direction"] == "higher":
        label = ON if value >= target else WATCH if value >= watch else OFF
    else:
        label = ON if value <= target else WATCH if value <= watch else OFF
    margin = kpi.get("materiality", 0)
    boundary = target if label == WATCH else watch      # the line it just failed to cross
    near = label != ON and margin > 0 and abs(value - boundary) <= margin
    return label, near


def distance(value: float, kpi: dict) -> float:
    """How far a value is on the wrong side of target, measured in 'watch bands'.

    1.0 means exactly at the watch limit. Used to compare KPIs with different units.
    """
    band = abs(kpi["watch_limit"] - kpi["target"]) or 1
    gap = (kpi["target"] - value) if kpi["direction"] == "higher" else (value - kpi["target"])
    return gap / band
