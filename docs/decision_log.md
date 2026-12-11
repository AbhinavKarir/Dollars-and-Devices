# Decisions, assumptions and risks

## Decision log

| # | Date | Decision | Reason | Alternatives considered |
|---|---|---|---|---|
| D1 | 2026-12 | Reframe from "bank profitability + e-waste" to "asset disposition controls" | The original pairing supported no decision. In the old data, device weight tracked revenue almost exactly (r = 0.998), and efficiency and recycling showed no relationship (r = −0.10). | Keep the original; a sustainability-reporting data-quality case |
| D2 | 2026-12 | Use fictional institution names | Real bank names next to invented "Off target" results could be mistaken for real performance | Bank A–F; real names with disclaimers |
| D3 | 2026-12 | Keep rules and KPIs in config files | Business owners can review the exact definitions, and thresholds change without code | Hard-coding in Python |
| D4 | 2026-12 | Reject unsafe data at load; report business exceptions | Unsafe data would corrupt every KPI; business exceptions are the point of the dashboard | Report everything; reject everything |
| D5 | 2026-12 | Portfolio KPIs = total ÷ total | A portfolio figure should weight large institutions more | Simple average of institution ratios |
| D6 | 2026-12 | K4 keeps data-bearing lots with no receipt in the denominator | With no receipt there is no proof; dropping them would flatter the KPI | Count only receipted lots |
| D7 | 2026-12 | Weight and cost come from a lot's first receipt | A duplicate receipt must not double count | Sum all receipts |
| D8 | 2026-12 | Plant defects with a seed and a key; test exact detection | Proves that the rules work and do not raise false alarms | Hand-made bad rows; no planted defects |
| D10 | 2026-12 | Add a mix effect to the cost bridge | The two-way bridge called a shift towards pricier device types a "rate" increase; like-for-like prices actually fell | Keep the two-way bridge with a caveat |
| D11 | 2026-12 | Deadlines by severity (Critical 7, High 14, Medium 30, Low 45 days) | Ageing alone doesn't say what is late; a deadline creates accountability | One deadline for all exceptions |
| D12 | 2026-12 | Generate new fields (certificate dates, root causes) from a second random seed | Adding columns must not change any existing number, so earlier findings stay valid | Regenerate everything from one seed |
| D9 | 2026-12 | Replace the household cash-reconciliation lab | It addressed a different audience; the asset-to-receipt reconciliation shows the same skill in the business context | Keep both |

## Assumptions

| # | Assumption | Effect if wrong |
|---|---|---|
| A1 | Disposal vendors receive equipment in lots (batches of one device type) | Rules would need a device-level grain |
| A2 | A receipt is due within 30 days of retirement, and a certificate within 30 days of receipt | Ageing and K3/K4 would shift |
| A3 | ±5% is a fair weight tolerance | Too tight gives false alarms; too loose hides losses |
| A4 | Desktops, laptops and ATMs hold data; monitors and printers do not | Printers with drives would be missed by R05 |
| A5 | Targets in `config/kpis.json` reflect management's appetite | Statuses would be misleading |
| A6 | Lots are reported in the quarter they were retired | Latest-quarter figures move as receipts arrive |

## Risks and limits

| # | Risk | Mitigation |
|---|---|---|
| X1 | Synthetic data is mistaken for real performance | Fictional names, a banner on every page, statements in README |
| X2 | Thresholds were never validated with real owners | All thresholds labelled as assumptions; first step with real data is validation |
| X3 | A certificate proves a document exists, not that drives were destroyed | Stated in limits; real process would sample lots and audit vendors |
| X4 | The bridge separates device-type mix from price, but not vendor mix | Device-type mix effect added (Dec 2026); vendor mix stays inside the rate effect |
| X5 | The exception status log is synthetic, so ageing reflects invented workflow | Stated on the Controls page |
