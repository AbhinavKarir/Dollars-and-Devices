# 3. KPIs and status

## What it does

`kpis.py` builds one row per lot with simple yes/no facts ("is it due?", "is it matched?") and then adds them up to make the eight KPIs. `status.py` compares each KPI with its target and watch limit and says **On target**, **Watch** or **Off target**, plus **Near limit** for small misses.

*Business example:* 38 lots were due in 2026-Q3, and 36 of them had exactly one receipt. 36 ÷ 38 = 94.7%. The target is 98% and the watch limit 95%, so the match rate (K3) is Off target, but only by 0.3 points, so it's also Near limit.

## Where it sits

clean tables → **`lot_facts()`** → **`kpi_value()`** → **`status()`** → tiles, charts and findings.

## The key idea: facts first, then add up

Instead of writing a separate calculation for every KPI, each lot gets columns of `True`/`False`. In Python, `True` counts as 1 when you add, so:

| lot | is_due | is_matched |
|---|---|---|
| LOT-0301 | True | True |
| LOT-0302 | True | False |
| LOT-0303 | False | False |
| **sum** | **2** | **1** |

Match rate = sum of `is_matched` ÷ sum of `is_due` = 1 ÷ 2 = 50%. Every ratio KPI in `config/kpis.json` is just "add up this column, add up that column, divide".

## The key code, line by line

### Four facts from `lot_facts`

```python
    facts["is_due"] = age > grace
    facts["has_receipt"] = facts["receipt_count"] >= 1
    facts["is_matched"] = facts["is_due"] & (facts["receipt_count"] == 1)
    facts["is_certificate_due"] = ((facts["contains_data_media"] == "Y") & facts["is_due"]
                                   & (~facts["has_receipt"] | (receipt_age > cert_grace)))
```

- `is_due`: retired more than 30 days ago (`grace` is read from rule R01, so the KPI and the rule can never disagree).
- `has_receipt`: at least one receipt.
- `is_matched`: due **and** exactly one receipt. Two receipts (a duplicate) does *not* count as matched.
- `is_certificate_due` is the trickiest. It's `True` when all three hold:
  - the lot holds data (`contains_data_media == "Y"`)
  - it is due
  - it has **no** receipt (`~has_receipt`), **or** (`|`) its receipt is more than 30 days old

**Why lots with no receipt stay in (the "K4 trap"):** with no receipt there is no proof of destruction. If we only counted receipted lots, the missing ones would vanish from both the top and the bottom of the fraction, and the coverage would look *better* than reality. `test_certificate_coverage_denominator_is_all_data_bearing_lots_due` protects this.

**Why weight comes from the first receipt only:**

```python
    receipts = tables["receipts"].sort_values(["received_date", "receipt_id"])
    first = receipts.drop_duplicates("lot_id", keep="first").set_index("lot_id")
```

Sorting by date, then keeping the first receipt per lot, means a duplicate receipt can't double the weight or cost.

### `kpi_value`: one function for every ratio KPI

```python
    rows = scoped(source, quarter, institution)
    numerator, denominator = float(rows[kpi["numerator"]].sum()), float(rows[kpi["denominator"]].sum())
    if denominator == 0:
        return empty
    return {"value": kpi["scale"] * numerator / denominator, "numerator": numerator, "denominator": denominator}
```

- `scoped(...)` filters to the chosen quarter and institution (or all of them).
- `kpi["numerator"]` is a column name from the config, e.g. `"is_matched"`. `.sum()` adds it up.
- `if denominator == 0: return empty`: if nothing is due, the KPI is left blank instead of dividing by zero or pretending it's 0%.
- `kpi["scale"]` is 100 for percentages and 1 for things like cost per kg.
- It returns the value **and** the two numbers behind it, so the dashboard can show "36 ÷ 38".

**Weighted, not averaged:** for "All institutions", `scoped` returns every institution's lots and we divide the totals. A big institution with 10 lots counts more than a small one with 5. Averaging six percentages would give each the same weight, which is wrong for a portfolio figure.

### `status`: three outcomes and a near-limit flag

```python
    target, watch = kpi["target"], kpi["watch_limit"]
    if kpi["direction"] == "higher":
        label = ON if value >= target else WATCH if value >= watch else OFF
    else:
        label = ON if value <= target else WATCH if value <= watch else OFF
    margin = kpi.get("materiality", 0)
    boundary = target if label == WATCH else watch      # the line it just failed to cross
    near = label != ON and margin > 0 and abs(value - boundary) <= margin
    return label, near
```

- Read the "higher is better" line as: *if value ≥ target, On target; otherwise, if value ≥ watch, Watch; otherwise Off target.*
- "Lower is better" KPIs (cost per kg, efficiency ratio) use `<=` instead.
- `boundary` is the line the KPI just failed to cross: the target if it's on Watch, the watch limit if it's Off target.
- `near` is `True` only if it isn't On target and it missed that line by no more than the KPI's materiality (0.5 points for K3).

Example: K3 = 94.7%. It's not ≥ 98, not ≥ 95, so Off target. The boundary is 95 and |94.7 − 95| = 0.3 ≤ 0.5, so Near limit = True.

## Try it

1. On the dashboard, click **How is this calculated?** under K3. Check the numbers against this page.
2. **Predict:** change K3's `target` in `config/kpis.json` from `98` to `94`. What status will K3 show? Run and check. Then change it back.
3. **Break it on purpose:** in `lot_facts`, change `(facts["receipt_count"] == 1)` to `(facts["receipt_count"] >= 1)`. Which test fails? What business mistake would that change have caused?
4. **Exercise:** `lot_facts` is about 40 lines, longer than our 25-line rule. Plan how you'd split it into two functions (hint: one for receipts, one for the yes/no facts). Write the plan in `my_notes.md` before touching code.

## Check yourself

<details><summary>1. Why is each fact a True/False column?</summary>

Because `True` adds up as 1, every ratio KPI becomes "sum this column ÷ sum that column". One small function (`kpi_value`) then serves every ratio KPI, and the dashboard can show exactly which lots were counted.
</details>

<details><summary>2. What is the difference between 94.7% being Off target and Near limit?</summary>

Off target says it is beyond the watch limit (95%). Near limit adds that it missed by less than the materiality (0.5 points), so it is a small miss, not a 10-point one. A manager should treat them differently.
</details>

<details><summary>3. Why divide totals instead of averaging the institutions' percentages?</summary>

A portfolio figure should weight large institutions more. Averaging gives a small institution with 5 lots the same say as a large one with 10. The test `test_portfolio_ratio_is_total_over_total` checks this.
</details>

## In the interview

> "Each lot gets yes/no facts, every ratio KPI is total over total from the config, and the status rules plus a near-limit flag separate a 0.3-point miss from a 10-point one."
