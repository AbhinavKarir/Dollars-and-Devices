# 4. Cost bridge and findings

## What it does

`variance.py` explains **why** disposal cost changed between two quarters by splitting the change into a **volume effect** (we sent more or less weight) and a **rate effect** (we paid more or less per kilogram). `findings.py` turns the exceptions, KPIs and bridge into three headline findings from a fixed template, so the summary page never claims a cause the data can't show.

*Business example:* cost rose $16,799. $14,873 came from sending more weight and $2,932 from a shift towards device types that cost more per kilogram, while like-for-like prices actually **fell** by $1,007. Without the mix effect, that shift looked like a $1,926 price rise.

## Where it sits

lot facts → **`cost_bridge()`** → **`build_findings()`** (with the register and KPIs) → the Executive summary and report pack.

## The key code, line by line

### `bridge`

```python
def bridge(previous_quantity: float, previous_total: float, current_quantity: float, current_total: float) -> dict:
    """Split the change in a total into volume and rate effects that add up exactly."""
    previous_rate = previous_total / previous_quantity if previous_quantity else 0.0
    current_rate = current_total / current_quantity if current_quantity else 0.0
    volume_effect = (current_quantity - previous_quantity) * previous_rate
    rate_effect = (current_rate - previous_rate) * current_quantity
    return {
        "previous_total": previous_total, "current_total": current_total,
        "previous_quantity": previous_quantity, "current_quantity": current_quantity,
        "previous_rate": previous_rate, "current_rate": current_rate,
        "volume_effect": volume_effect, "rate_effect": rate_effect,
        "change": current_total - previous_total,
    }
```

- The function takes four numbers: weight and cost for last quarter, and weight and cost for this quarter.
- `previous_rate = previous_total / previous_quantity if previous_quantity else 0.0`: cost per kg last quarter. The `if ... else 0.0` part avoids dividing by zero when nothing was received.
- `volume_effect = (current_quantity - previous_quantity) * previous_rate`: the extra kilograms, priced at **last** quarter's rate. This isolates "how much more we sent".
- `rate_effect = (current_rate - previous_rate) * current_quantity`: the change in rate, applied to **this** quarter's kilograms. This isolates "how much more we paid per kg".
- The two always add up to the total change. Here is the algebra in words: volume effect + rate effect = (new kg × old rate − old kg × old rate) + (new rate × new kg − old rate × new kg) = new cost − old cost.
- It returns a dict with all the pieces, so the page can show every step.

### Worked example (the one in the docstring)

| | Kg | Rate | Cost |
|---|---|---|---|
| Last quarter | 60,000 | $1.40 | $84,000 |
| This quarter | 66,000 | $1.50 | $99,000 |

- Volume effect = (66,000 − 60,000) × $1.40 = **$8,400**
- Rate effect = ($1.50 − $1.40) × 66,000 = **$6,600**
- Total = $8,400 + $6,600 = **$15,000** = $99,000 − $84,000 ✓

**An honest limit:** the "rate" here also absorbs changes in mix. If we sent more ATMs (cheap per kg) and fewer laptops, the average rate moves even if no vendor changed its price. The page says so, and a third "mix effect" is a good future improvement.

### `mix_bridge`: adding a third effect

The two-way bridge above has an honest limit: its "rate" also absorbs changes in **mix**. `mix_bridge` splits it out by device type. The key lines:

```python
    old_average = old_cost / old_kg if old_kg else 0.0
    old_rate = (before["disposal_cost_cad"] / before["received_kg"]).reindex(now.index).fillna(old_average)
    new_rate = now["disposal_cost_cad"] / now["received_kg"]
    volume_effect = (new_kg - old_kg) * old_average
    mix_effect = float((now["received_kg"] * old_rate).sum()) - new_kg * old_average
    rate_effect = float((now["received_kg"] * (new_rate - old_rate)).sum())
```

- `before` and `now` are small tables with one row per device type (atm, desktop, laptop…) holding kg and cost.
- `old_average` is last quarter's overall cost per kg.
- `old_rate` is last quarter's cost per kg **for each device type**. `.reindex(now.index)` lines it up with this quarter's types, and `.fillna(old_average)` gives a type that didn't exist last quarter the old average rate, so the sum still works.
- `new_rate` is this quarter's cost per kg for each type.
- `volume_effect`: the change in total kg at the old average rate, exactly as before.
- `mix_effect`: what this quarter's kg *would* have cost at last quarter's type rates, minus the same kg at last quarter's average. If the blend moved towards pricier types, this is positive.
- `rate_effect`: for each type, its rate change × its kg this quarter, added up. This is the like-for-like price change.

**Hand-check (from `test_hand_worked_example`):** Q1 has 100 kg of laptops at $2/kg and 100 kg of ATMs at $1/kg, so $300 in total. Q2 has 50 kg of laptops and 150 kg of ATMs at the same rates, so $250. Total weight is unchanged (volume = 0) and rates are unchanged (rate = 0), so the whole −$50 is mix. A two-way bridge would have called it a "rate" drop, which is wrong.

### The finding template

Every finding answers the same questions: **what changed, by how much, compared with what, who owns it, what next.** For example, the KPI finding's body is built like this:

```python
        "body": (f"Last quarter {fmt.kpi(c['last_quarter'], unit)}; same quarter last year "
                 f"{fmt.kpi(c['last_year'], unit)}; peer median {fmt.kpi(c['peer_median'], unit)}.{near_text} "
                 f"Owner: {kpi['owner']}."),
```

- Each `f"..."` fills real numbers into a fixed sentence.
- `fmt.kpi(value, unit)` formats a number the same way everywhere (94.7%, $1.56/kg, +0.22 pp).
- There's no "because…" in the template. The only driver the findings name comes from the bridge, which is arithmetic, not a guess.

Each finding also carries a `link` (for example "Open the R05 exceptions"). On the summary page, clicking it pre-filters the next page; see the pages walkthrough.

## Try it

1. Check the worked example yourself in Python: `python -c "from dollars_devices.variance import bridge; print(bridge(60000, 84000, 66000, 99000))"`.
2. **Predict:** what happens if last quarter had 0 kg? Try `bridge(0, 0, 100, 150)`. Is the result sensible? Why does it not crash?
3. On the *Cost and vendors* page, check that volume + rate equals the total change shown.

## Check yourself

<details><summary>1. Why is the volume effect priced at last quarter's rate?</summary>

To separate the two causes. Holding the rate at last quarter's level shows the cost of the extra weight alone; the rate effect then captures the price change on this quarter's weight. Together they add up exactly to the total change.
</details>

<details><summary>2. What can the rate effect hide, and how does mix_bridge fix it?</summary>

A change in mix. A higher average rate can come from sending more of an expensive device type, not from any vendor raising prices. `mix_bridge` prices this quarter's weight at last quarter's rate for each device type, which separates the mix effect from the like-for-like rate effect. Vendor mix is still inside the rate effect.
</details>

<details><summary>3. Why are findings built from a template instead of written freely?</summary>

So every finding gives the same essentials (what, how much, compared with what, owner, next step) and never claims a cause the data can't support.
</details>

## In the interview

> "I split the cost change into volume, mix and rate effects that add up exactly. In Q3 that showed the apparent price rise was really a shift towards pricier device types; like-for-like prices fell."
