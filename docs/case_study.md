# Case study: asset disposition controls

*One page. All data is synthetic; institutions, vendors and users are fictional or assumed.*

**Problem.** When an organisation retires IT equipment, it must be able to show that every device reached an approved vendor, that devices holding customer data were destroyed with proof, and that disposal cost was reasonable. If any of these cannot be shown, the organisation has a data-security exposure, a possible lost asset, or overpayment.

**Assumed users and their decisions.**

| Role (assumed) | Decision the dashboard supports |
|---|---|
| IT asset manager | Which retired lots to chase with vendors this week |
| Operations controller | Whether the disposition process is under control this quarter |
| Information security lead | Whether any data-bearing device lacks destruction proof |
| Finance partner | Whether disposal cost and vendor rates are in line |
| Procurement partner | Whether a vendor relationship needs review |

**Data and its limits.** 360 retired lots and 359 vendor receipts across six fictional institutions and eight quarters, plus quarterly financials as cost context. The data comes from a seeded generator with 29 deliberately planted defects. It is useful for testing method; it says nothing about any real organisation.

**Method.**
1. Load checks reject data that would make calculation unsafe and list every problem at once.
2. Ten business rules compare the asset register with receipts. Each break becomes an exception with a rule, severity, owner, age and next step.
3. Eight KPIs are calculated as totals over totals. Three are recalculated independently in SQL.
4. A volume/rate bridge explains why cost changed.
5. Tests prove that the rules catch every planted defect and nothing else.

**Findings (2026-Q3, all institutions; figures from the synthetic data).**
1. **Certificate coverage (K4) is 87.0% against a 100% target.** Three data-bearing lots have had no destruction certificate for more than 30 days. One has been open for 338 days. This is the most serious exposure.
2. **Asset match rate (K3) is 94.7% against 98%.** Harbourline Bank is at 75%, and every other institution is at 100%. This points to one institution's process, not a system-wide one.
3. **Disposal cost rose $16,799 against 2026-Q2.** Volume (more weight retired) explains +$14,873 and a shift towards device types that cost more per kg explains +$2,932. Like-for-like prices actually fell by $1,007. The cost increase is mostly a volume story, not a pricing one.

**Recommendation.** Escalate the three open certificate gaps to the vendor and hold payment until the certificates arrive. Ask Harbourline Bank's asset manager to explain its unmatched lots before the next quarter closes. No vendor price action is needed yet, but query the two invoices flagged by rule R10.

**With real data, I would first:** validate the rules, thresholds and owners with the asset manager and the security lead; request the data dictionary of the asset system; check how "data-bearing" is decided; and set thresholds from the historical distribution of weight differences and receipt delays.

**How this was built.** See the README. AI assistance is stated there once.
