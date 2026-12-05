# Adapting the design to another domain

Under the asset details, this dashboard follows a pattern most operations teams use: **expected vs actual → KPIs against targets → exceptions with owners → explanation of what changed.**

| General concept | Asset disposition (this project) | Retail returns | Logistics | Accounts payable |
|---|---|---|---|---|
| Expected record | Retired asset lot | Return authorisation | Shipment manifest | Purchase order |
| Actual record | Vendor receipt | Item received back | Delivery confirmation | Invoice |
| Tolerance check | Weight within ±5% | Refund equals item price | Quantity delivered | Invoice vs order amount |
| Proof required | Destruction certificate | Restock inspection | Proof of delivery | Goods receipt |
| Key KPI | Asset match rate | Return processing rate | On-time-in-full % | Three-way match rate |

## Three steps to switch

1. **Swap the data.** Provide an expected table, an actual table and any reference lists (approved suppliers, for example). Add their columns to a schema in `dollars_devices/data.py`, so the load checks apply.
2. **Edit the config.** In a new `rules.json`, name the two tables, their ID and date columns, and the matching key. Then list the rules, choosing from the nine rule types in [business_rules.md](business_rules.md).
3. **Run the tests.** Plant a few defects, list them in a defect key, and check that the engine finds exactly those.

## Worked example in this repository

`config/ap/rules.json` and `data/ap/` contain 40 purchase orders and their invoices, with six planted defects: a missing invoice, a duplicate invoice, an amount 8% off, an invoice dated before its order, an invoice for an order that does not exist, and an unapproved supplier. `tests/test_generalization.py` runs the **unchanged** rule engine on them and checks that it finds exactly those six. No Python code was written for this domain.

The dashboard pages are written for the asset case. A second domain would reuse the engine, the KPI logic and the page layouts, but needs its own page text.
