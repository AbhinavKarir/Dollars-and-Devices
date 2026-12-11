"""Deeper analysis built on the exception register and lot facts.

- pareto: which root causes produce the most exceptions
- backlog: exceptions opened, resolved and still open, period by period
- certificate_turnaround: days from receipt to destruction certificate
- vendor_scorecard: one row per vendor combining cost, recovery, speed and exceptions
"""
from __future__ import annotations

import pandas as pd

from dollars_devices.data import quarter_of

NOT_DIAGNOSED = "Not yet diagnosed"


def pareto(register: pd.DataFrame) -> pd.DataFrame:
    """Diagnosed exceptions counted by root cause, largest first, with the running share.

    Example: if 6 of 15 diagnosed exceptions are data-entry errors, that cause's share is 40%,
    and the cumulative share tells you how much one or two fixes would cover.
    """
    diagnosed = register[register["cause"] != NOT_DIAGNOSED]
    counts = diagnosed.groupby("cause").size().sort_values(ascending=False).reset_index(name="exceptions")
    total = counts["exceptions"].sum()
    counts["share_pct"] = 100 * counts["exceptions"] / total if total else 0.0
    counts["cumulative_pct"] = counts["share_pct"].cumsum()
    return counts


def periods(quarters: list[str], report_date: str) -> list[tuple[str, pd.Timestamp, pd.Timestamp]]:
    """Each quarter as (label, first day, last day), plus the part of a quarter up to the report date."""
    report = pd.Timestamp(report_date)
    result = []
    for quarter in quarters:
        start = pd.Period(quarter, freq="Q").start_time.normalize()
        end = pd.Period(quarter, freq="Q").end_time.normalize()
        result.append((quarter, start, end))
    current = quarter_of(pd.Series([report])).iloc[0]
    if current not in quarters:
        start = pd.Period(current, freq="Q").start_time.normalize()
        result.append((f"{current} to date", start, report))
    return result


def backlog(register: pd.DataFrame, quarters: list[str], report_date: str) -> pd.DataFrame:
    """For each period: exceptions detected, exceptions resolved, and how many were open at the end."""
    rows = []
    for label, start, end in periods(quarters, report_date):
        detected = register["event_date"].between(start, end)
        resolved = register["resolved_on"].between(start, end)
        open_at_end = (register["event_date"] <= end) & ~(register["resolved_on"] <= end)
        rows.append({"period": label, "detected": int(detected.sum()), "resolved": int(resolved.sum()),
                     "open_at_end": int(open_at_end.sum())})
    return pd.DataFrame(rows)


def certificate_turnaround(receipts: pd.DataFrame) -> pd.DataFrame:
    """Receipts with a certificate, and how many days the certificate took after receipt."""
    rows = receipts[receipts["certificate_date"].notna()].copy()
    rows["turnaround_days"] = (rows["certificate_date"] - rows["received_date"]).dt.days
    return rows


def exceptions_by_vendor(register: pd.DataFrame, receipts: pd.DataFrame, facts: pd.DataFrame) -> pd.Series:
    """Open exceptions per vendor. Receipt-based exceptions use the receipt's vendor;
    lot-based ones use the vendor of the lot's first receipt, when there is one."""
    open_rows = register[register["status"] != "Resolved"]
    by_receipt = dict(zip(receipts["receipt_id"], receipts["vendor_id"]))
    by_lot = dict(zip(facts["lot_id"], facts["vendor_id"]))
    vendor = open_rows["record_id"].map(by_receipt).fillna(open_rows["record_id"].map(by_lot))
    return vendor.dropna().value_counts()


def vendor_scorecard(facts: pd.DataFrame, tables: dict, register: pd.DataFrame, deadline_days: int = 30) -> pd.DataFrame:
    """One row per vendor: volume, cost per kg, recovery, certificate speed and open exceptions."""
    received = facts[facts["has_receipt"]]
    card = received.groupby("vendor_id").agg(lots=("lot_id", "size"), received_kg=("received_kg", "sum"),
                                             cost=("disposal_cost_cad", "sum"), recycled_kg=("recycled_kg", "sum"))
    card["cost_per_kg"] = card["cost"] / card["received_kg"]
    card["recovery_pct"] = 100 * card["recycled_kg"] / card["received_kg"]
    turnaround = certificate_turnaround(tables["receipts"]).groupby("vendor_id")["turnaround_days"]
    card["median_certificate_days"] = turnaround.median()
    card["certificates_on_time_pct"] = turnaround.apply(lambda d: 100 * (d <= deadline_days).mean())
    card["open_exceptions"] = exceptions_by_vendor(register, tables["receipts"], facts)
    card["open_exceptions"] = card["open_exceptions"].fillna(0).astype(int)
    vendors = tables["vendors"].set_index("vendor_id")
    card["vendor"] = vendors["name"]
    card["approved"] = vendors["approved"]
    return card.reset_index().sort_values("cost_per_kg")
