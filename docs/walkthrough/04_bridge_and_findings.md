# 4. Cost bridge and findings

## What it does

`variance.py` explains **why** disposal cost changed between two quarters by splitting the change into a **volume effect** (we sent more or less weight) and a **rate effect** (we paid more or less per kilogram). `findings.py` turns the exceptions, KPIs and bridge into three headline findings from a fixed template, so the summary page never claims a cause the data can't show.

*Business example:* cost rose $16,799. About $14,873 came from sending more weight, and only $1,926 from a higher rate. So it's not mainly a pricing problem.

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

<details><summary>2. What can the rate effect hide?</summary>

A change in mix (device types or vendors). A higher average rate can come from sending more of an expensive device type, not from any vendor raising prices.
</details>

<details><summary>3. Why are findings built from a template instead of written freely?</summary>

So every finding gives the same essentials (what, how much, compared with what, owner, next step) and never claims a cause the data can't support.
</details>

## In the interview

> "I split the cost change into volume and rate effects that add up exactly, so a manager knows whether to question how much we sent or negotiate the price, and I note that mix is still inside the rate effect."
