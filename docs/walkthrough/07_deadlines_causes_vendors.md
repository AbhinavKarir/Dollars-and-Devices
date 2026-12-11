# 7. Deadlines, root causes and vendors

## What it does

Ageing tells you how old an exception is; a **deadline** tells you whether it is *late*. `add_deadlines` in `rules.py` gives every exception a due date based on its severity. `insights.py` then answers three questions a manager asks next: **what causes the exceptions** (a Pareto of root causes), **is the backlog shrinking**, and **which vendor is best** on cost, recovery and certificate speed.

*Business example:* a Critical certificate gap detected on 1 October has 7 days, so it's due on 8 October. On the 20 October report it is 12 days overdue, and the security lead should hear about it today.

## Where it sits

exception register → **`add_deadlines()`** → register with due dates → **`pareto()`, `backlog()`, `vendor_scorecard()`** → the Controls and Cost pages.

## The key code, line by line

### `add_deadlines`

```python
    days = register["severity"].map(deadline_days)
    register["due_date"] = register["event_date"] + pd.to_timedelta(days, unit="D")
    late = (report_date - register["due_date"]).dt.days.clip(lower=0)
    register["is_overdue"] = (register["status"] != "Resolved") & (late > 0)
    register["days_overdue"] = late.where(register["is_overdue"], 0).astype(int)
```

- `deadline_days` comes from `config/rules.json`: `{"Critical": 7, "High": 14, "Medium": 30, "Low": 45}`. `.map()` looks up each exception's severity and returns its number of days.
- `pd.to_timedelta(days, unit="D")` turns "7" into "7 days", so it can be added to a date. `due_date` = the day it was detected + those days.
- `late` = days between the due date and the report date. `.clip(lower=0)` turns negatives (not yet due) into 0.
- `is_overdue` is `True` only if the exception is **not resolved** *and* it is past its due date. A resolved exception can never be overdue.
- `.where(register["is_overdue"], 0)` keeps the number of days late for overdue rows and puts 0 everywhere else.

**Boundary:** on the due date itself, `late` is 0, so it is *not* overdue. A test checks the day before and the day after.

### `pareto`

```python
    diagnosed = register[register["cause"] != NOT_DIAGNOSED]
    counts = diagnosed.groupby("cause").size().sort_values(ascending=False).reset_index(name="exceptions")
    total = counts["exceptions"].sum()
    counts["share_pct"] = 100 * counts["exceptions"] / total if total else 0.0
    counts["cumulative_pct"] = counts["share_pct"].cumsum()
```

- Line 1 leaves out exceptions nobody has investigated yet; guessing their cause would be making it up.
- Line 2: `groupby("cause").size()` counts exceptions per cause; `sort_values(ascending=False)` puts the biggest first; `reset_index` turns the result back into a normal table with a column called `exceptions`.
- Line 4: each cause's share of the total, as a percentage.
- Line 5: `.cumsum()` is a running total: 20%, then 20 + 20 = 40%, and so on, ending at 100%.

**Why a Pareto?** It is a classic quality tool. If the top two causes are 40% of all exceptions, fixing those two processes removes 40% of the work. With real data you often find the top one or two causes cover most of it, but in this small synthetic set the causes are spread evenly, and the dashboard shows that honestly.

### `backlog`

For each quarter it counts three things:
- **detected**: exceptions whose `event_date` falls inside the quarter
- **resolved**: exceptions whose `resolved_on` date falls inside the quarter
- **open at end**: detected on or before the last day, and not resolved by then

A test checks that the running total adds up: detected so far − resolved so far = open at the end of each period.

### `vendor_scorecard`

One row per vendor, built from the lot facts (first receipt per lot, so duplicates don't double count):
- `cost_per_kg` = total cost ÷ total kg (total over total, as with every KPI)
- `recovery_pct` = recycled kg ÷ received kg × 100
- `median_certificate_days`: the middle value of "certificate date − receipt date". The **median** is used instead of the average, so one very slow certificate doesn't distort it.
- `certificates_on_time_pct`: the share that arrived within the 30-day deadline from rule R05
- `open_exceptions`: unresolved exceptions linked to that vendor's receipts

**A real trade-off it shows:** Tundra Electronics Recovery is the cheapest per kg but the slowest with certificates (median 22 days, 13% late). Coastline is pricier but always on time. Which is "best" depends on whether cost or data-security proof matters more, and that is a business decision, not a calculation.

## How the new data was added without changing the old numbers

Certificate dates and root causes were added to `scripts/make_data.py` using a **second random generator** (`SEED + 1`). The first generator makes exactly the same draws as before, so every earlier lot, receipt, defect and KPI is unchanged. A test regenerates the files and compares them byte for byte.

## Try it

1. **Predict:** in `config/rules.json`, change `"Critical": 7` to `"Critical": 400`. How many exceptions are past their deadline now? Run the app and check the Controls page. Change it back.
2. Find the resolved exception with cause "Vendor paperwork delay" in the register. Why does it show 0 days overdue?
3. **Break it on purpose:** in `add_deadlines`, delete `(register["status"] != "Resolved") &`. Which test fails?

## Check yourself

<details><summary>1. Why are "Not yet diagnosed" exceptions left out of the Pareto?</summary>

Their cause isn't known yet. Putting them in would either create a fake "unknown" category that dominates the chart, or require guessing. The caption says how many were left out.
</details>

<details><summary>2. Why the median for certificate days, not the average?</summary>

One certificate that took 43 days would pull the average up and make a usually fast vendor look slow. The median is the middle value, so a single outlier barely moves it.
</details>

<details><summary>3. What is the difference between "age" and "days overdue"?</summary>

Age counts from when the exception was detected. Days overdue counts from when it was *due*, which depends on its severity. A 20-day-old Medium exception is not late (30 days allowed); a 20-day-old Critical one is 13 days late.
</details>

## In the interview

> "I gave every exception a deadline by severity, used a Pareto of root causes to show which process fixes would remove the most work, and built a vendor scorecard that surfaced a real trade-off between the cheapest vendor and the fastest certificates."
