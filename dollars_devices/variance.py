"""Explain why a total changed: a volume effect and a rate effect (a "bridge").

Example: disposal cost went from 60,000 kg x $1.40 = $84,000 to 66,000 kg x $1.50 = $99,000.
  volume effect = (66,000 - 60,000) x $1.40 = $8,400   (we sent more weight)
  rate effect   = ($1.50 - $1.40)   x 66,000 = $6,600   (we paid more per kg)
  8,400 + 6,600 = 15,000, the whole change.

The same two lines work for any "quantity x price" total: sales, payroll, freight.
Note: the rate effect here also absorbs changes in device and vendor mix; this
simple bridge does not separate them.
"""
from __future__ import annotations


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


def cost_bridge(facts, quarter: str, previous: str, institution: str | None = None) -> dict:
    """Disposal-cost bridge between two quarters, using lots retired in each quarter."""
    def totals(q):
        rows = facts[facts["quarter"] == q]
        if institution is not None:
            rows = rows[rows["institution_id"] == institution]
        return float(rows["received_kg"].sum()), float(rows["disposal_cost_cad"].sum())

    previous_kg, previous_cost = totals(previous)
    current_kg, current_cost = totals(quarter)
    return bridge(previous_kg, previous_cost, current_kg, current_cost)


def mix_bridge(facts, quarter: str, previous: str, institution: str | None = None,
               by: str = "device_type") -> dict:
    """Split a cost change into three effects that add up exactly: volume, mix and rate.

    - volume: more or less total weight, at last quarter's average rate
    - mix:    a different blend of device types (ATMs are cheap per kg, laptops are not),
              at last quarter's rate for each type
    - rate:   each type's own rate changing, on this quarter's weight

    A type with no weight last quarter is priced at last quarter's average rate, so the
    three effects still add up to the whole change.
    """
    rows = facts if institution is None else facts[facts["institution_id"] == institution]

    def by_type(q):
        part = rows[rows["quarter"] == q].groupby(by)[["received_kg", "disposal_cost_cad"]].sum()
        return part[part["received_kg"] > 0]

    before, now = by_type(previous), by_type(quarter)
    old_kg, old_cost = float(before["received_kg"].sum()), float(before["disposal_cost_cad"].sum())
    new_kg, new_cost = float(now["received_kg"].sum()), float(now["disposal_cost_cad"].sum())
    old_average = old_cost / old_kg if old_kg else 0.0
    old_rate = (before["disposal_cost_cad"] / before["received_kg"]).reindex(now.index).fillna(old_average)
    new_rate = now["disposal_cost_cad"] / now["received_kg"]
    volume_effect = (new_kg - old_kg) * old_average
    mix_effect = float((now["received_kg"] * old_rate).sum()) - new_kg * old_average
    rate_effect = float((now["received_kg"] * (new_rate - old_rate)).sum())
    return {"previous_total": old_cost, "current_total": new_cost, "previous_quantity": old_kg,
            "current_quantity": new_kg, "volume_effect": volume_effect, "mix_effect": mix_effect,
            "rate_effect": rate_effect, "change": new_cost - old_cost}
