"""Score each source table on five standard data-quality dimensions.

- Completeness: share of cells that are filled in.
- Validity: share of rows whose values make sense (e.g. recycled weight not above received weight).
- Uniqueness: share of rows whose key appears only once.
- Consistency: share of rows that link correctly to another table.
- Timeliness: whether the newest record is recent enough for the report date.

The load checks in data.py already reject the worst problems, so most scores are
high. A score below 100% here is something to investigate, not a load failure.
"""
from __future__ import annotations

import pandas as pd

from dollars_devices.data import SCHEMAS

FRESHNESS_DAYS = 45


def pct(part: float, whole: float) -> float:
    return 100.0 * part / whole if whole else float("nan")


def completeness(frame: pd.DataFrame) -> float:
    cells = frame.size
    blank = frame.isna().sum().sum() + (frame.astype(str).apply(lambda s: s.str.strip() == "")).sum().sum()
    return pct(cells - blank, cells)


def uniqueness(frame: pd.DataFrame, key: list[str]) -> float:
    return pct((~frame.duplicated(key, keep=False)).sum(), len(frame))


def scorecard(tables: dict, report_date: str) -> pd.DataFrame:
    """One row per table with a score for each dimension."""
    report = pd.Timestamp(report_date)
    lots, receipts, money = tables["asset_lots"], tables["receipts"], tables["quarterly_financials"]
    institutions = set(tables["institutions"]["institution_id"])
    rows = [
        {"table": "asset_lots", "completeness": completeness(lots),
         "validity": pct((lots["retired_date"] <= report).sum(), len(lots)),
         "uniqueness": uniqueness(lots, SCHEMAS["asset_lots"]["key"]),
         "consistency": pct(lots["institution_id"].isin(institutions).sum(), len(lots)),
         "newest_record": lots["retired_date"].max()},
        {"table": "receipts", "completeness": completeness(receipts),
         "validity": pct((receipts["recycled_weight_kg"] <= receipts["received_weight_kg"]).sum(), len(receipts)),
         "uniqueness": uniqueness(receipts, SCHEMAS["receipts"]["key"]),
         "consistency": pct(receipts["lot_id"].isin(lots["lot_id"]).sum(), len(receipts)),
         "newest_record": receipts["received_date"].max()},
        {"table": "quarterly_financials", "completeness": completeness(money),
         "validity": pct((money["non_interest_expense_cad_m"] < money["revenue_cad_m"]).sum(), len(money)),
         "uniqueness": uniqueness(money, SCHEMAS["quarterly_financials"]["key"]),
         "consistency": pct(money["institution_id"].isin(institutions).sum(), len(money)),
         "newest_record": money["refreshed_at"].max()},
    ]
    frame = pd.DataFrame(rows)
    frame["days_since_newest"] = (report - frame["newest_record"]).dt.days
    frame["timely"] = frame["days_since_newest"] <= FRESHNESS_DAYS
    return frame


def weakest(card: pd.DataFrame) -> tuple[str, str, float]:
    """The lowest single score: (table, dimension, score)."""
    melted = card.melt(id_vars="table", value_vars=["completeness", "validity", "uniqueness", "consistency"])
    worst = melted.loc[melted["value"].idxmin()]
    return worst["table"], worst["variable"], float(worst["value"])
