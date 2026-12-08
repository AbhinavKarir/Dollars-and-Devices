"""Recalculate key KPIs in SQL, separately from the pandas code.

If SQL and pandas agree, a mistake in one of them is unlikely to go unnoticed.
The raw CSV files are loaded into a temporary in-memory SQLite database; no
pandas KPI code is used. This is a cross-check, not a production database.
"""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from dollars_devices.data import DATA_DIR

QUARTER = "strftime('%Y', {d}) || '-Q' || ((CAST(strftime('%m', {d}) AS INTEGER) + 2) / 3)"
AGE = "julianday(:report_date) - julianday({d})"

SQL = {
    # K1: total expense / total revenue, per quarter (weighted by revenue)
    "K1": """
        SELECT quarter, 100.0 * SUM(non_interest_expense_cad_m) / SUM(revenue_cad_m) AS value
        FROM quarterly_financials GROUP BY quarter""",
    # K3: lots retired over 30 days ago with exactly one receipt / all lots retired over 30 days ago
    "K3": f"""
        WITH receipt_counts AS (SELECT lot_id, COUNT(*) AS n FROM receipts GROUP BY lot_id)
        SELECT {QUARTER.format(d='l.retired_date')} AS quarter,
               100.0 * SUM(CASE WHEN COALESCE(r.n, 0) = 1 THEN 1 ELSE 0 END) / COUNT(*) AS value
        FROM asset_lots l LEFT JOIN receipt_counts r ON r.lot_id = l.lot_id
        WHERE {AGE.format(d='l.retired_date')} > 30
        GROUP BY quarter""",
    # K4: LEFT JOIN keeps data-bearing lots that have no receipt in the denominator
    "K4": f"""
        WITH r AS (SELECT lot_id, MIN(received_date) AS first_received,
                          MAX(CASE WHEN certificate_received = 'Y' THEN 1 ELSE 0 END) AS has_certificate
                   FROM receipts GROUP BY lot_id)
        SELECT {QUARTER.format(d='l.retired_date')} AS quarter,
               100.0 * SUM(COALESCE(r.has_certificate, 0)) / COUNT(*) AS value
        FROM asset_lots l LEFT JOIN r ON r.lot_id = l.lot_id
        WHERE l.contains_data_media = 'Y'
          AND {AGE.format(d='l.retired_date')} > 30
          AND (r.first_received IS NULL OR {AGE.format(d='r.first_received')} > 30)
        GROUP BY quarter""",
}


def sql_kpis(report_date: str, folder: Path | str = DATA_DIR) -> pd.DataFrame:
    """Return one row per (kpi, quarter) with the SQL result."""
    folder = Path(folder)
    with closing(sqlite3.connect(":memory:")) as connection:   # closing() really closes the database
        for name in ("quarterly_financials", "asset_lots", "receipts"):
            pd.read_csv(folder / f"{name}.csv", dtype=str, keep_default_na=False).to_sql(name, connection, index=False)
        frames = []
        for kpi_id, query in SQL.items():
            frame = pd.read_sql_query(query, connection, params={"report_date": report_date})
            frames.append(frame.assign(kpi=kpi_id))
    return pd.concat(frames, ignore_index=True)[["kpi", "quarter", "value"]]
