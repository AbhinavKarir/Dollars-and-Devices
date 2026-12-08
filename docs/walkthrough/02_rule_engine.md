# 2. The rule engine

## What it does

The rule engine compares two records of the same thing: the **asset register** (what we retired, the *expected* side) and **vendor receipts** (what the vendor says it got, the *actual* side). Every rule is written in `config/rules.json`; Python has one small function per rule *type*, so new rules usually need no new code.

*Business example:* rule R01 says "a lot retired more than 30 days ago must have a receipt". LOT-0064 was retired months ago and has none, so it becomes exception `R01:LOT-0064`, owned by the IT asset manager.

## Where it sits

clean tables + `config/rules.json` → **`run_rules()`** → the **exception register** (one row per problem).

## A rule in config

```json
{
  "id": "R01", "name": "Retired lot has no receipt", "type": "missing_match",
  "grace_days": 30, "severity": "High", "owner": "IT asset manager",
  "action": "Contact the vendor and request the receipt; if the lot cannot be found, open a lost-asset investigation."
}
```

- `"id"` is the short name used everywhere (register, tests, docs).
- `"type": "missing_match"` tells the engine **which Python function** runs this rule.
- `"grace_days": 30` is this rule's setting: how long a receipt may be missing before it counts.
- `"severity"`, `"owner"` and `"action"` don't change the check; they are copied onto every exception so it says who acts and what to do.

## The key code, line by line

### One rule type: `missing_match`

```python
def missing_match(rule, ctx):
    """Expected records with no actual record after a grace period (e.g. a lot with no receipt)."""
    age = (ctx.report_date - ctx.expected[ctx.exp_date]).dt.days
    rows = ctx.expected[~ctx.expected[ctx.key].isin(ctx.actual[ctx.key]) & (age > rule["grace_days"])]
    return result(rows[ctx.exp_id], rows[ctx.key], rows[ctx.exp_date] + pd.Timedelta(days=rule["grace_days"]),
                  f"No {ctx.act_label.lower()} more than {rule['grace_days']} days after {ctx.exp_when}")
```

First, what `ctx` is: a "context" object holding everything rules need. `ctx.expected` is the lots table, `ctx.actual` is the receipts table, `ctx.key` is `"lot_id"`, `ctx.exp_date` is `"retired_date"`, and `ctx.report_date` is 2026-10-20. Using names from `ctx` instead of typing `"lot_id"` is what lets the same function work for purchase orders (`"po_id"`).

- **Line 3**, `age = ...`: for every lot, the report date minus the retired date gives a time difference; `.dt.days` turns it into a whole number of days. Result: one age per lot.
- **Line 4** is the heart of the rule. Read it inside out:
  - `ctx.actual[ctx.key]` is the list of lot IDs that appear on receipts.
  - `ctx.expected[ctx.key].isin(...)` gives, for each lot, `True` if its ID is on a receipt.
  - `~` means **not**, so now it's `True` for lots with **no** receipt.
  - `& (age > rule["grace_days"])` adds "and older than 30 days". `&` means both must be true.
  - `ctx.expected[ ... ]` keeps only the rows where the whole condition is `True`.
- **Line 5**, `return result(...)` builds the standard four columns every rule returns:
  - `record_id`: the lot ID that broke the rule
  - `key`: the lot ID again (used to look up the institution)
  - `event_date`: retired date + 30 days, the day it became overdue. Age is counted from here, not from retirement.
  - `detail`: a plain-English sentence: "No vendor receipt more than 30 days after retirement".

**Boundary:** `age > 30`, not `>=`. A lot exactly 30 days old is still within its grace period. A test (`test_thirty_day_boundary_for_missing_receipt`) checks both sides.

### The engine: `run_rules`

```python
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
    return add_status(register, log)
```

- `ctx = make_context(tables, config)` gathers tables and column names once.
- `found = []` is an empty list that will collect each rule's results.
- `for rule in config["rules"]:` goes through R01, R02, … R10 in turn.
- `RULE_TYPES[rule["type"]]` is the clever line. `RULE_TYPES` is a dict from type name to function: `{"missing_match": missing_match, "duplicate": duplicate, ...}`. Looking up `"missing_match"` gives the function; the `(rule, ctx)` after it calls it.
- The inner `for field ...` loop copies the rule's ID, name, severity, owner and action onto every row it found. (`id` and `name` become `rule_id` and `rule_name` so they don't clash with other columns.)
- `pd.concat(found, ...)` stacks all the rules' results into one table: the register.
- `exception_id` joins rule and record, e.g. `R05:REC-00217`. It's unique, and it's how the status log finds each exception.
- `age_days` counts days since the exception became due. `.clip(lower=0)` makes sure it is never negative.
- `pd.cut(...)` sorts each age into a band: 0–15, 16–30, or over 30 days, for the ageing chart.
- `add_context` attaches the institution from the lot (orphan receipts get "Unassigned"), and `add_status` brings in Open / Investigating / Resolved from `data/exception_log.csv`.

## The nine rule types

| Type | Plain English | Rule here |
|---|---|---|
| missing_match | expected record with nothing on the actual side after the grace period | R01 |
| duplicate | same key on more than one actual record | R02 |
| tolerance | two amounts differ by more than X% | R03 |
| date_order | actual dated before expected | R04 |
| required_flag | a required proof still missing after a grace period | R05 |
| orphan | actual record pointing to a key that doesn't exist | R06 |
| range_per_unit | value per unit impossible for its category | R08 |
| allowed_values | value not on an approved list | R09 |
| outlier_vs_median | ratio far above its group's median | R10 |

On the dashboard, *Definitions → Business rules → How a rule works* shows each rule's settings, a real example and the code of its type.

## Try it

1. **Predict:** in `config/rules.json`, change R01's `grace_days` from `30` to `60`. Will there be more or fewer R01 exceptions?
2. Run the app and check the register. Then run `python -m unittest tests.test_rules -v`. Why does `test_each_planted_defect_is_caught_and_nothing_else` now fail? (Hint: the planted defects were designed for 30 days.) Change it back.
3. **Break it on purpose:** in `missing_match`, change `age > rule["grace_days"]` to `age >= rule["grace_days"]`. Which test fails?
4. **Write a rule with no Python:** copy the R03 entry in `config/rules.json`, change its `id` to `R11`, its `name` to "Weight differs by more than 2%" and `tolerance_pct` to `2`. **Predict** roughly how many new exceptions appear, then run the app and check. Then run the tests: why does the planted-defect test now fail? Remove R11 afterwards.

## Check yourself

<details><summary>1. Why are rules in a JSON file instead of in Python?</summary>

A business owner can read and review the exact rule the system runs, a threshold can change without editing code, and one tested function serves every rule of its type. The same engine runs the accounts-payable example with a different config and no new code.
</details>

<details><summary>2. What does <code>~</code> do in the missing_match line?</summary>

It flips `True`/`False`. `isin` gives `True` for lots that **are** on a receipt; `~` turns that into `True` for lots that are **not**, which are the ones we want.
</details>

<details><summary>3. Why is the age counted from retired date + 30 days, not from the retired date?</summary>

Because the exception only exists once the grace period is over. A lot retired 45 days ago has been *overdue* for 15 days. Counting from retirement would make every exception look 30 days older than it is.
</details>

## In the interview

> "Each business rule is a config entry with an owner and next step; the engine has one function per rule type, so the same code reconciled assets to receipts and purchase orders to invoices."
