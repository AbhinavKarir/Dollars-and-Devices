"""Format numbers the same way everywhere (cards, tables, findings, report pack)."""
from __future__ import annotations

import math


def is_missing(value) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def kpi(value, unit: str) -> str:
    """Format a KPI value with its unit: 94.7%, +0.22 pp, $1.56/kg, 22."""
    if is_missing(value):
        return "n/a"
    if unit == "%":
        return f"{value:.1f}%"
    if unit == "pp":
        return "0.00 pp" if value == 0 else f"{value:+.2f} pp"
    if unit == "CAD/kg":
        return f"${value:.2f}/kg"
    return f"{value:,.0f}"


def money(value: float, signed: bool = False) -> str:
    if is_missing(value):
        return "n/a"
    text = f"${abs(value):,.0f}"
    if signed:
        return ("+" if value >= 0 else "−") + text
    return text


def kg(value: float) -> str:
    return "n/a" if is_missing(value) else f"{value:,.0f} kg"
