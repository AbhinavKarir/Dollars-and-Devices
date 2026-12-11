"""A reusable rule engine: compare an "expected" table with an "actual" table.

The rules themselves live in config/rules.json. This file has one small function
per rule *type*, so ten rules need nine functions, and a new domain (for example
purchase orders vs invoices in config/ap/rules.json) needs no new code.

Every rule function returns the same four columns:
  record_id   the row that broke the rule
  key         the matching key (lot_id or po_id), used to look up context
  event_date  the date from which the exception's age is counted
  detail      a plain-English description of what is wrong
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from dollars_devices.data import ROOT, quarter_of

COLUMNS = ["record_id", "key", "event_date", "detail"]
SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def load_rules(path: Path | str = ROOT / "config" / "rules.json") -> dict:
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def make_context(tables: dict, config: dict) -> SimpleNamespace:
    """Collect the names and tables every rule needs in one place."""
    exp, act = config["expected"], config["actual"]
    return SimpleNamespace(
        tables=tables, key=config["key"], report_date=pd.Timestamp(config["report_date"]),
        expected=tables[exp["table"]], exp_id=exp["id"], exp_date=exp["date"], exp_label=exp["label"],
        exp_when=exp.get("date_label", exp["date"]),
        actual=tables[act["table"]], act_id=act["id"], act_date=act["date"], act_label=act["label"],
        act_when=act.get("date_label", act["date"]),
    )


def joined(ctx) -> pd.DataFrame:
    """Each actual record next to the expected record it claims to match (unmatched ones drop out)."""
    return ctx.actual.merge(ctx.expected, on=ctx.key, how="inner", suffixes=("_actual", "_expected"))


def result(record_id, key, event_date, detail) -> pd.DataFrame:
    return pd.DataFrame({"record_id": record_id, "key": key, "event_date": event_date,
                         "detail": detail}, columns=COLUMNS)


# ---------------------------------------------------------------- rule types
def missing_match(rule, ctx):
    """Expected records with no actual record after a grace period (e.g. a lot with no receipt)."""
    age = (ctx.report_date - ctx.expected[ctx.exp_date]).dt.days
    rows = ctx.expected[~ctx.expected[ctx.key].isin(ctx.actual[ctx.key]) & (age > rule["grace_days"])]
    return result(rows[ctx.exp_id], rows[ctx.key], rows[ctx.exp_date] + pd.Timedelta(days=rule["grace_days"]),
                  f"No {ctx.act_label.lower()} more than {rule['grace_days']} days after {ctx.exp_when}")


def duplicate(rule, ctx):
    """Keys that appear on more than one actual record (e.g. a lot receipted twice)."""
    counts = ctx.actual.groupby(ctx.key)[ctx.act_date].agg(["size", "max"])
    rows = counts[counts["size"] > 1]
    return result(rows.index, rows.index, rows["max"],
                  [f"{n} {ctx.act_label.lower()}s for the same {ctx.key}" for n in rows["size"]])


def tolerance(rule, ctx):
    """Matched records whose amounts differ by more than the allowed percentage."""
    j = joined(ctx)
    exp_col, act_col = rule["expected_column"], rule["actual_column"]
    if exp_col == act_col:
        exp_col, act_col = f"{exp_col}_expected", f"{act_col}_actual"
    gap_pct = ((j[act_col] - j[exp_col]) / j[exp_col] * 100).round(6)
    rows, gap = j[gap_pct.abs() > rule["tolerance_pct"]], gap_pct[gap_pct.abs() > rule["tolerance_pct"]]
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date],
                  [f"{g:+.1f}% vs expected (limit ±{rule['tolerance_pct']}%)" for g in gap])


def date_order(rule, ctx):
    """Actual records dated before the expected record they match."""
    j = joined(ctx)
    rows = j[j[ctx.act_date] < j[ctx.exp_date]]
    gap = (rows[ctx.exp_date] - rows[ctx.act_date]).dt.days
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date],
                  [f"Dated {d} days before the {ctx.exp_label.lower()}" for d in gap])


def required_flag(rule, ctx):
    """Matched records that need a flag (e.g. a certificate) but still lack it after a grace period."""
    j = joined(ctx)
    age = (ctx.report_date - j[ctx.act_date]).dt.days
    rows = j[(j[rule["when_column"]] == rule["when_value"]) & (j[rule["flag_column"]] != rule["flag_value"])
             & (age > rule["grace_days"])]
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date] + pd.Timedelta(days=rule["grace_days"]),
                  f"No {rule.get('flag_label', rule['flag_column'])} {rule['grace_days']} days after {ctx.act_when}")


def orphan(rule, ctx):
    """Actual records pointing to a key that does not exist in the expected table."""
    rows = ctx.actual[~ctx.actual[ctx.key].isin(ctx.expected[ctx.key])]
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date],
                  [f"{k} is not in the {ctx.exp_label.lower()} register" for k in rows[ctx.key]])


def range_per_unit(rule, ctx):
    """Expected records whose value per unit is outside the plausible range for their category."""
    e = ctx.expected
    per_unit = e[rule["value_column"]] / e[rule["count_column"]]
    low = e[rule["category_column"]].map(lambda c: rule["ranges"].get(c, [0, float("inf")])[0])
    high = e[rule["category_column"]].map(lambda c: rule["ranges"].get(c, [0, float("inf")])[1])
    bad = (per_unit < low) | (per_unit > high)
    rows = e[bad]
    return result(rows[ctx.exp_id], rows[ctx.key], rows[ctx.exp_date],
                  [f"{v:,.1f} per unit is outside {lo:g}–{hi:g} for '{c}'"
                   for v, lo, hi, c in zip(per_unit[bad], low[bad], high[bad], rows[rule["category_column"]])])


def allowed_values(rule, ctx):
    """Actual records whose value is not on an approved reference list."""
    reference = ctx.tables[rule["reference_table"]]
    for column, value in rule.get("reference_filter", {}).items():
        reference = reference[reference[column] == value]
    rows = ctx.actual[~ctx.actual[rule["column"]].isin(reference[rule["reference_column"]])]
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date],
                  [f"{v} is not approved" for v in rows[rule["column"]]])


def outlier_vs_median(rule, ctx):
    """Actual records whose ratio is far above the median for their group (e.g. cost per kg by vendor)."""
    a = ctx.actual
    ratio = a[rule["numerator"]] / a[rule["denominator"]]
    median = ratio.groupby(a[rule["group_column"]]).transform("median")
    bad = ratio > rule["multiple"] * median
    rows = a[bad]
    return result(rows[ctx.act_id], rows[ctx.key], rows[ctx.act_date],
                  [f"{r:.2f} per unit vs median {m:.2f} ({r / m:.1f}x)" for r, m in zip(ratio[bad], median[bad])])


RULE_TYPES = {f.__name__: f for f in (missing_match, duplicate, tolerance, date_order, required_flag,
                                      orphan, range_per_unit, allowed_values, outlier_vs_median)}


# ---------------------------------------------------------------- the register
def run_rules(tables: dict, config: dict, log: pd.DataFrame | None = None) -> pd.DataFrame:
    """Run every rule in the config and return one exception register."""
    ctx = make_context(tables, config)
    found = []
    for rule in config["rules"]:
        rows = RULE_TYPES[rule["type"]](rule, ctx)
        for field in ("id", "name", "severity", "owner", "action"):
            rows[f"rule_{field}" if field in ("id", "name") else field] = rule[field]
        found.append(rows)
    register = pd.concat(found, ignore_index=True)
    register["event_date"] = pd.to_datetime(register["event_date"])
    register["exception_id"] = register["rule_id"] + ":" + register["record_id"].astype(str)
    register["age_days"] = (ctx.report_date - register["event_date"]).dt.days.clip(lower=0)
    register["age_band"] = pd.cut(register["age_days"], [-1, 15, 30, float("inf")],
                                  labels=["0–15 days", "16–30 days", "Over 30 days"]).astype(str)
    register = add_context(register, ctx, config.get("context_columns", []))
    register = add_status(register, log)
    return add_deadlines(register, config.get("deadline_days"), ctx.report_date)


def add_deadlines(register: pd.DataFrame, deadline_days: dict | None, report_date: pd.Timestamp) -> pd.DataFrame:
    """Give each exception a due date by severity, and flag unresolved ones that are past it.

    Example: a Critical exception detected on 1 October with a 7-day deadline is due on
    8 October; on a 20 October report date it is 12 days overdue.
    """
    if not deadline_days:
        return register
    days = register["severity"].map(deadline_days)
    register["due_date"] = register["event_date"] + pd.to_timedelta(days, unit="D")
    late = (report_date - register["due_date"]).dt.days.clip(lower=0)
    register["is_overdue"] = (register["status"] != "Resolved") & (late > 0)
    register["days_overdue"] = late.where(register["is_overdue"], 0).astype(int)
    return register


def add_context(register: pd.DataFrame, ctx, columns: list[str]) -> pd.DataFrame:
    """Attach context (such as institution) from the expected record, and the quarter it belongs to."""
    lookup = ctx.expected[[ctx.key, ctx.exp_date] + columns].rename(columns={ctx.key: "key"})
    register = register.merge(lookup, on="key", how="left")
    for column in columns:
        register[column] = register[column].fillna("Unassigned")
    when = register[ctx.exp_date].fillna(register["event_date"])
    register["quarter"] = quarter_of(when)
    return register.drop(columns=ctx.exp_date)


def add_status(register: pd.DataFrame, log: pd.DataFrame | None) -> pd.DataFrame:
    """Bring in the workflow status (Open / Investigating / Resolved). Exceptions not in the log are Open."""
    if log is None or log.empty:
        log = pd.DataFrame(columns=["exception_id", "status", "note", "updated_on", "cause"])
    if "cause" not in log.columns:
        log = log.assign(cause="Not yet diagnosed")
    log = log.rename(columns={"note": "status_note"})[["exception_id", "status", "status_note", "updated_on", "cause"]]
    register = register.merge(log, on="exception_id", how="left")
    register["status"] = register["status"].fillna("Open")
    register["status_note"] = register["status_note"].fillna("")
    register["cause"] = register["cause"].fillna("Not yet diagnosed")
    register["resolved_on"] = pd.to_datetime(register["updated_on"].where(register["status"] == "Resolved"))
    register = register.drop(columns="updated_on")
    order = register["severity"].map(SEVERITY_ORDER)
    return register.assign(_order=order).sort_values(["_order", "age_days"], ascending=[True, False]) \
        .drop(columns="_order").reset_index(drop=True)
