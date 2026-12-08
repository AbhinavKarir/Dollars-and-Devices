"""Plain-English explanations: how a KPI was calculated, step by step, and what terms mean.

These functions only build sentences from numbers the KPI code already produced.
They never recalculate anything, so an explanation cannot disagree with the KPI.
"""
from __future__ import annotations

import json
from pathlib import Path

from dollars_devices import fmt
from dollars_devices.data import ROOT
from dollars_devices.status import ON, WATCH, status


def load_glossary(path: Path | str = ROOT / "config" / "glossary.json") -> dict[str, str]:
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def amount(value: float, unit: str) -> str:
    """Format a numerator or denominator in its own unit: 68 lots, 25,626 kg, $39,920."""
    if fmt.is_missing(value):
        return "n/a"
    if unit == "CAD":
        return fmt.money(value)
    if unit == "CAD m":
        return f"${value:,.0f} million"
    if unit == "%":
        return f"{value:.2f}%"
    if unit == "kg":
        return fmt.kg(value)
    return f"{value:,.0f} {unit}"


def plain(value: float, unit: str) -> str:
    """A number without its unit, for the division step: whole numbers for counts, kg and CAD millions."""
    return f"{value:,.2f}" if unit == "CAD" else f"{value:,.0f}"


def status_sentence(value: float, kpi: dict) -> str:
    """Explain why the KPI got its status, using the target and watch limit."""
    label, near = status(value, kpi)
    if label == "No data":
        return "There is no value to compare, so no status is given."
    unit, better = kpi["unit"], "Higher" if kpi["direction"] == "higher" else "Lower"
    limits = (f"The target is {fmt.kpi(kpi['target'], unit)} and the watch limit is "
              f"{fmt.kpi(kpi['watch_limit'], unit)}. {better} is better.")
    if label == ON:
        verdict = "It meets the target, so it is On target."
    elif label == WATCH:
        verdict = "It misses the target but is within the watch limit, so it is on Watch."
    else:
        verdict = "It is beyond the watch limit, so it is Off target."
    near_text = (f" It missed the next better status by no more than {kpi['materiality']:g}, "
                 "so it is also marked Near limit.") if near else ""
    return f"{limits} {verdict}{near_text}"


def kpi_steps(kpi: dict, result: dict) -> list[str]:
    """The calculation as numbered steps, using the real numbers behind the KPI."""
    value, num, den = result["value"], result["numerator"], result["denominator"]
    if kpi["type"] == "count":
        return [f"Count the {kpi['numerator_label']}: **{amount(num, kpi['numerator_unit'])}**.",
                status_sentence(value, kpi)]
    if fmt.is_missing(value):
        return ["There is not enough data for this selection (for example, no earlier quarter to "
                "compare with, or nothing due yet), so the KPI is left blank rather than shown as zero."]
    if kpi["type"] == "growth_gap":
        return [f"Work out {kpi['numerator_label']}: **{amount(num, '%')}**.",
                f"Work out {kpi['denominator_label']}: **{amount(den, '%')}**.",
                f"Subtract: {num:.2f} − {den:.2f} = **{fmt.kpi(value, kpi['unit'])}** "
                "(percentage points, because both are percentages).",
                status_sentence(value, kpi)]
    scale = f" × {kpi['scale']}" if kpi["scale"] != 1 else ""
    return [f"Add up the {kpi['denominator_label']}: **{amount(den, kpi['denominator_unit'])}**.",
            f"Add up the {kpi['numerator_label']}: **{amount(num, kpi['numerator_unit'])}**.",
            f"Divide: {plain(num, kpi['numerator_unit'])} ÷ {plain(den, kpi['denominator_unit'])}{scale} "
            f"= **{fmt.kpi(value, kpi['unit'])}**.",
            status_sentence(value, kpi)]


def terms_for(names: list[str], glossary: dict[str, str]) -> str:
    """A short markdown list of the chosen glossary terms."""
    return "\n".join(f"- **{name}**: {glossary[name]}" for name in names if name in glossary)
