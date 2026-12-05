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
