# Requirements and traceability

*Proposed requirements for assumed users. They were not gathered from real stakeholders, and no sign-off took place.*

## Functional requirements

| ID | Priority | Requirement | Acceptance criterion (Given / When / Then) | Page | Rule or KPI | Test |
|---|---|---|---|---|---|---|
| REQ-01 | Must | Reject data that would make calculation unsafe, and list every problem | Given a lot with zero weight, when the data loads, then loading stops and the problem is listed with its CSV line | All (error message) | R07 load checks | `test_data.LoadCheckTests` |
| REQ-02 | Must | Flag lots with no receipt after 30 days | Given a lot retired 31 days ago with no receipt, when rules run, then it appears as R01, High, owner IT asset manager; at 30 days it does not | Asset disposition controls | R01, K3 | `test_rules.test_thirty_day_boundary_for_missing_receipt` |
| REQ-03 | Must | Show certificate coverage for data-bearing lots, counting lots with no receipt | Given a data-bearing lot due a certificate with no receipt, when K4 is calculated, then it is in the denominator and not the numerator | Summary, Controls | R05, K4 | `test_kpis.test_certificate_coverage_denominator_is_all_data_bearing_lots_due` |
| REQ-04 | Must | Find every planted defect and raise no false alarms | Given the synthetic data, when rules run, then flagged records equal `defect_key.csv` exactly, and the clean quarter has zero exceptions | Controls | R01–R10 | `test_rules.PlantedDefectTests` |
| REQ-05 | Must | Give every exception an owner, severity, age and next step | Given any exception, when the register is shown, then these fields are filled | Controls | All rules | `test_rules.test_every_rule_has_an_owner_and_action` |
| REQ-06 | Must | Portfolio KPIs weight larger institutions more | Given six institutions, when K1 is calculated for the portfolio, then it equals total expense ÷ total revenue, not the average of six ratios | Summary, Performance | K1–K8 | `test_kpis.test_portfolio_ratio_is_total_over_total` |
| REQ-07 | Must | Recalculate key KPIs independently | Given the raw CSVs, when K1, K3 and K4 are calculated in SQL, then they match pandas to 9 decimal places | Definitions (KPI proof) | K1, K3, K4 | `test_kpis.test_sql_matches_pandas` |
| REQ-08 | Should | Explain changes in disposal cost | Given two quarters, when the bridge runs, then volume + mix + rate effects = total change | Cost and vendors, Summary | K8 | `test_kpis.BridgeTests` |
| REQ-09 | Should | Show status in words and symbols, with a near-limit flag | Given K3 at 97.6% (target 98, watch 95), then status is Watch and Near limit | All | All | `test_kpis.StatusTests` |
| REQ-10 | Should | A duplicate receipt must not double count weight or cost | Given a lot with two receipts, then weight and cost come from the first receipt only | Cost and vendors | R02, K7, K8 | `test_kpis.test_duplicate_receipt_does_not_double_count_weight_or_cost` |
| REQ-11 | Should | Let a user check a file before loading it | Given an uploaded CSV with three problems, then all three are listed | Definitions (Check a file) | R07 | `test_data.test_all_problems_are_listed_not_just_the_first` |
| REQ-12 | Could | Reuse the rule engine for another domain | Given purchase orders and invoices with planted defects, then the same engine finds exactly those defects | — | A01–A06 | `test_generalization` |
| REQ-13 | Could | Download a one-page report pack and the exception register | Given any selection, when the user clicks download, then an HTML report or CSV is produced | Summary, Controls | — | `test_app` (pages run) |
| REQ-14 | Should | Explain every KPI step by step with the real numbers | Given K3 for 2026-Q3, when the user opens How is this calculated?, then it shows the denominator, numerator, division and the reason for the status | Summary, Controls, Performance, Definitions | All KPIs | `test_explain.StepTests` |
| REQ-16 | Should | Give each exception a deadline by severity and flag the late ones | Given a Critical exception detected 1 October, on a 20 October report date it is due 8 October and 12 days overdue; resolved ones are never overdue | Asset disposition controls | All rules | `test_insights.DeadlineTests` |
| REQ-17 | Should | Show what causes exceptions and whether the backlog is shrinking | Given diagnosed exceptions, the Pareto lists causes largest first ending at 100%; the backlog's last period equals the unresolved count | Asset disposition controls | — | `test_insights.ParetoAndBacklogTests` |
| REQ-18 | Should | Compare vendors on cost, recovery, certificate speed and exceptions | Every receipted lot is counted once; certificate dates exist exactly when a certificate was received | Cost and vendors | K7, K8, R05 | `test_insights.VendorTests` |
| REQ-15 | Should | Link each finding to its evidence, and define every term a page uses | Given the R05 finding, when the user clicks its button, then the register opens filtered to R05; every term listed on a page exists in the glossary | Summary, all pages | — | `test_explain.LinkAndGlossaryTests` |

## Non-functional requirements

| ID | Requirement | How it is met |
|---|---|---|
| NFR-01 | Status is never shown by colour alone | Every badge has a word and a symbol (✓ ▲ ✕) |
| NFR-02 | Institution colours are safe for colour-blind readers and echo no brand | Six hues validated for colour-vision-deficiency separation; tables give exact values |
| NFR-03 | No real company or personal data | Fictional names; synthetic data; banner on every page |
| NFR-04 | Text from data files cannot inject markup | All values placed in HTML are escaped |
| NFR-05 | Reproducible | Fixed seed; a test regenerates the data and compares it with the committed files |
| NFR-06 | Works on Python 3.11 and 3.12 | CI test matrix; pinned dependency versions |
| NFR-07 | Usable on a phone | Responsive CSS; manual check at 375 px still required |
