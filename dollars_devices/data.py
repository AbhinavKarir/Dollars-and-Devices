"""Load the CSV files and check them before any calculation runs.

Two kinds of problem are treated differently:
- Problems that make calculation unsafe (missing columns, blanks, text where a
  number should be, zero or negative weights) are *rejected*: loading stops and
  every problem is listed. This is rule R07.
- Business exceptions (a missing receipt, a weight that does not match) are not
  errors in the file. They load normally and the rules in rules.py report them.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"

# Column types: "text", "date", "optional_date" (may be blank), "quarter", "number",
# "positive", "nonnegative", or a list of allowed values.
SCHEMAS = {
    "institutions": {"key": ["institution_id"],
                     "columns": {"institution_id": "text", "name": "text", "size_tier": "text"}},
    "vendors": {"key": ["vendor_id"],
                "columns": {"vendor_id": "text", "name": "text", "approved": ["Y", "N"]}},
    "quarterly_financials": {"key": ["institution_id", "quarter"],
                             "columns": {"institution_id": "text", "quarter": "quarter",
                                         "revenue_cad_m": "positive", "non_interest_expense_cad_m": "positive",
                                         "net_income_cad_m": "number", "source_note": "text",
                                         "refreshed_at": "date"}},
    "asset_lots": {"key": ["lot_id"],
                   "columns": {"lot_id": "text", "institution_id": "text", "retired_date": "date",
                               "device_type": "text", "quantity": "positive", "expected_weight_kg": "positive",
                               "contains_data_media": ["Y", "N"], "site_type": "text"}},
    "receipts": {"key": ["receipt_id"],
                 "columns": {"receipt_id": "text", "lot_id": "text", "vendor_id": "text", "received_date": "date",
                             "received_weight_kg": "positive", "recycled_weight_kg": "nonnegative",
                             "certificate_received": ["Y", "N", "Not required"],
                             "disposal_cost_cad": "nonnegative", "certificate_date": "optional_date"}},
    "exception_log": {"key": ["exception_id"],
                      "columns": {"exception_id": "text", "status": ["Open", "Investigating", "Resolved"],
                                  "updated_on": "date", "note": "text", "cause": "text"}},
}

AP_SCHEMAS = {
    "purchase_orders": {"key": ["po_id"],
                        "columns": {"po_id": "text", "supplier_id": "text", "po_date": "date",
                                    "amount_cad": "positive", "department": "text"}},
    "invoices": {"key": ["invoice_id"],
                 "columns": {"invoice_id": "text", "po_id": "text", "supplier_id": "text",
                             "invoice_date": "date", "amount_cad": "positive"}},
    "suppliers": {"key": ["supplier_id"], "columns": {"supplier_id": "text", "approved": ["Y", "N"]}},
}


class DataLoadError(ValueError):
    """Raised when a file fails the load checks. `problems` lists every issue found."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__("Data failed the load checks:\n- " + "\n- ".join(problems))


def check_value(value: str, kind) -> bool:
    """Return True if one text value from the CSV fits its column type."""
    if isinstance(kind, list):
        return value in kind
    if kind == "text":
        return True
    if kind in ("date", "optional_date"):
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and not pd.isna(pd.to_datetime(value, errors="coerce"))
    if kind == "quarter":
        return bool(re.fullmatch(r"\d{4}-Q[1-4]", value))
    try:
        number = float(value)
    except ValueError:
        return False
    if number != number or number in (float("inf"), float("-inf")):
        return False                      # rejects "nan" and "inf"
    return {"number": True, "positive": number > 0, "nonnegative": number >= 0}[kind]


def validate(frame: pd.DataFrame, schema: dict, label: str) -> list[str]:
    """List every problem in one table. An empty list means the table is safe to use.

    Row numbers match the line in the CSV file (line 1 is the header).
    """
    problems = []
    missing = [c for c in schema["columns"] if c not in frame.columns]
    if missing:
        return [f"{label}: missing column(s) {', '.join(missing)}"]
    if frame.empty:
        return [f"{label}: the file has no rows"]
    for column, kind in schema["columns"].items():
        for index, value in frame[column].items():
            line = index + 2
            if value.strip() == "" and kind == "optional_date":
                continue                          # allowed to be blank
            if value.strip() == "":
                problems.append(f"{label} line {line}: '{column}' is blank")
            elif not check_value(value.strip(), kind):
                expected = f"one of {kind}" if isinstance(kind, list) else f"a {kind} value"
                problems.append(f"{label} line {line}: '{column}' = '{value}' is not {expected}")
    duplicated = frame[frame.duplicated(schema["key"], keep=False)]
    for index in duplicated.index:
        key = ", ".join(str(frame.loc[index, k]) for k in schema["key"])
        problems.append(f"{label} line {index + 2}: duplicate key ({key})")
    return problems


def read_raw(path: Path) -> pd.DataFrame:
    """Read a CSV keeping every value as text, so nothing is silently converted."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def convert(frame: pd.DataFrame, schema: dict) -> pd.DataFrame:
    """Turn checked text columns into dates and numbers."""
    frame = frame.copy()
    for column, kind in schema["columns"].items():
        if kind in ("date", "optional_date"):
            frame[column] = pd.to_datetime(frame[column].replace("", None))   # blank becomes "no date"
        elif kind in ("number", "positive", "nonnegative"):
            frame[column] = pd.to_numeric(frame[column])
    return frame


def load_tables(folder: Path | str = DATA_DIR, schemas: dict = SCHEMAS) -> dict[str, pd.DataFrame]:
    """Read, check and convert every table. Stops with all problems listed if any check fails."""
    folder = Path(folder)
    raw, problems = {}, []
    for name, schema in schemas.items():
        path = folder / f"{name}.csv"
        if not path.exists():
            problems.append(f"{name}.csv was not found in {folder}")
            continue
        raw[name] = read_raw(path)
        problems += validate(raw[name], schema, f"{name}.csv")
    if problems:
        raise DataLoadError(problems)
    return {name: convert(frame, schemas[name]) for name, frame in raw.items()}


def quarter_of(dates: pd.Series) -> pd.Series:
    """Label each date with its calendar quarter, for example 2026-07-14 -> '2026-Q3'."""
    return dates.dt.year.astype(str) + "-Q" + dates.dt.quarter.astype(str)
