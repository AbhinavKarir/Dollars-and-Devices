"""Calculate the eight KPIs defined in config/kpis.json.

Every ratio is calculated as total numerator / total denominator. That way a
large institution counts more than a small one, which is what a portfolio
figure should do. Averaging six percentages would give each institution the
same weight whatever its size.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from dollars_devices.data import ROOT, quarter_of
from dollars_devices.status import status


def load_kpis(path: Path | str = ROOT / "config" / "kpis.json") -> list[dict]:
    with open(path, encoding="utf-8") as file:
        return json.load(file)["kpis"]


def rule_setting(rules_config: dict, rule_id: str, field: str):
    """Read one setting from a rule, so a KPI and its rule always share the same threshold."""
    return next(r[field] for r in rules_config["rules"] if r["id"] == rule_id)


def lot_facts(tables: dict, rules_config: dict) -> pd.DataFrame:
    """One row per retired lot with yes/no facts that the KPIs add up.

    If a lot has two receipts (a duplicate), weight and cost come from the first
    receipt only, so a double posting cannot double the totals.
    """
    report_date = pd.Timestamp(rules_config["report_date"])
    grace = rule_setting(rules_config, "R01", "grace_days")
    cert_grace = rule_setting(rules_config, "R05", "grace_days")
    tolerance = rule_setting(rules_config, "R03", "tolerance_pct")

    receipts = tables["receipts"].sort_values(["received_date", "receipt_id"])
    first = receipts.drop_duplicates("lot_id", keep="first").set_index("lot_id")
    summary = receipts.groupby("lot_id").agg(receipt_count=("receipt_id", "size"),
                                             any_certificate=("certificate_received", lambda s: (s == "Y").any()))

    lots = tables["asset_lots"].set_index("lot_id")
    facts = lots[["institution_id", "retired_date", "device_type", "expected_weight_kg",
                  "contains_data_media"]].join(summary).join(
        first[["vendor_id", "received_date", "received_weight_kg", "recycled_weight_kg", "disposal_cost_cad"]])
    facts["receipt_count"] = facts["receipt_count"].fillna(0).astype(int)
    facts["any_certificate"] = facts["any_certificate"].astype("boolean").fillna(False).astype(bool)
    facts["quarter"] = quarter_of(facts["retired_date"])
    age = (report_date - facts["retired_date"]).dt.days
    receipt_age = (report_date - facts["received_date"]).dt.days

    facts["is_due"] = age > grace
    facts["has_receipt"] = facts["receipt_count"] >= 1
    facts["is_matched"] = facts["is_due"] & (facts["receipt_count"] == 1)
    gap = ((facts["received_weight_kg"] - facts["expected_weight_kg"]) / facts["expected_weight_kg"] * 100).round(6)
    facts["is_weight_variance"] = facts["has_receipt"] & (gap.abs() > tolerance)
    # A certificate is due for every data-bearing lot retired more than 30 days ago,
    # unless its receipt arrived less than 30 days ago. Lots with NO receipt stay in:
    # with no receipt there is no proof, and leaving them out would flatter the KPI.
    facts["is_certificate_due"] = ((facts["contains_data_media"] == "Y") & facts["is_due"]
                                   & (~facts["has_receipt"] | (receipt_age > cert_grace)))
    facts["has_certificate"] = facts["is_certificate_due"] & facts["any_certificate"]
    facts["received_kg"] = facts["received_weight_kg"].fillna(0)
    facts["recycled_kg"] = facts["recycled_weight_kg"].fillna(0)
    facts["disposal_cost_cad"] = facts["disposal_cost_cad"].fillna(0)
    return facts.reset_index()


def scoped(frame: pd.DataFrame, quarter: str | None = None, institution: str | None = None) -> pd.DataFrame:
    """Filter a table to one quarter and/or one institution (None means all)."""
    if quarter is not None:
        frame = frame[frame["quarter"] == quarter]
    if institution is not None:
        frame = frame[frame["institution_id"] == institution]
    return frame


def previous_quarter(quarter: str, steps: int = 1) -> str:
    """'2026-Q1' with steps=1 -> '2025-Q4'; steps=4 gives the same quarter last year."""
    year, q = int(quarter[:4]), int(quarter[-1])
    index = year * 4 + (q - 1) - steps
    return f"{index // 4}-Q{index % 4 + 1}"


def kpi_value(kpi: dict, data: dict, quarter: str, institution: str | None = None) -> dict:
    """Return the KPI value with the numbers behind it: {value, numerator, denominator}."""
    empty = {"value": float("nan"), "numerator": float("nan"), "denominator": float("nan")}
    if kpi["type"] == "count":
        register = data["exceptions"]
        if institution is not None:
            register = register[register["institution_id"] == institution]
        open_old = register[(register["status"] != "Resolved") & (register["age_days"] > 30)]
        return {"value": float(len(open_old)), "numerator": float(len(open_old)), "denominator": float("nan")}
    source = data[kpi["source"]]
    if kpi["type"] == "growth_gap":
        now, before = scoped(source, quarter, institution), scoped(source, previous_quarter(quarter), institution)
        if now.empty or before.empty:
            return empty
        growth = {c: (now[c].sum() / before[c].sum() - 1) * 100 for c in (kpi["numerator"], kpi["denominator"])}
        value = growth[kpi["numerator"]] - growth[kpi["denominator"]]
        return {"value": value, "numerator": growth[kpi["numerator"]], "denominator": growth[kpi["denominator"]]}
    rows = scoped(source, quarter, institution)
    numerator, denominator = float(rows[kpi["numerator"]].sum()), float(rows[kpi["denominator"]].sum())
    if denominator == 0:
        return empty
    return {"value": kpi["scale"] * numerator / denominator, "numerator": numerator, "denominator": denominator}


def by_institution(kpi: dict, data: dict, quarter: str, names: dict) -> pd.DataFrame:
    """The KPI for each institution in one quarter, best first."""
    rows = []
    for inst_id, name in names.items():
        result = kpi_value(kpi, data, quarter, inst_id)
        label, near = status(result["value"], kpi)
        rows.append({"institution_id": inst_id, "institution": name, **result, "status": label, "near_limit": near})
    frame = pd.DataFrame(rows)
    return frame.sort_values("value", ascending=kpi["direction"] == "lower", na_position="last")


def peer_median(kpi: dict, data: dict, quarter: str, names: dict) -> float:
    return float(by_institution(kpi, data, quarter, names)["value"].median())


def trend(kpi: dict, data: dict, quarters: list[str], institution: str | None = None) -> pd.DataFrame:
    """The KPI for every quarter, for one institution or the whole portfolio."""
    return pd.DataFrame([{"quarter": q, **kpi_value(kpi, data, q, institution)} for q in quarters])


def kpi_histories(kpis: list[dict], data: dict, quarters: list[str], institution: str | None = None) -> dict:
    """Each KPI's value for every quarter, for the small trend lines. K6 is a snapshot, so it has none."""
    return {k["id"]: trend(k, data, quarters, institution)["value"].tolist() for k in kpis if k["type"] != "count"}


def comparisons(kpi: dict, data: dict, quarter: str, institution: str | None, names: dict) -> dict:
    """The four standard comparisons: last quarter, same quarter last year, target, peer median."""
    def value(q):
        return kpi_value(kpi, data, q, institution)["value"]
    return {
        "current": value(quarter),
        "last_quarter": value(previous_quarter(quarter)),
        "last_year": value(previous_quarter(quarter, 4)),
        "target": kpi["target"],
        "peer_median": peer_median(kpi, data, quarter, names),
    }


def kpi_table(kpis: list[dict], data: dict, quarter: str, institution: str | None = None) -> pd.DataFrame:
    """One row per KPI for the chosen scope, with its status."""
    rows = []
    for kpi in kpis:
        result = kpi_value(kpi, data, quarter, institution)
        before = kpi_value(kpi, data, previous_quarter(quarter), institution)["value"]
        label, near = status(result["value"], kpi)
        rows.append({"id": kpi["id"], "name": kpi["name"], "group": kpi["group"], "unit": kpi["unit"],
                     "value": result["value"], "last_quarter": before, "target": kpi["target"],
                     "watch_limit": kpi["watch_limit"], "direction": kpi["direction"],
                     "status": label, "near_limit": near, "owner": kpi["owner"],
                     "numerator": result["numerator"], "denominator": result["denominator"]})
    return pd.DataFrame(rows)
