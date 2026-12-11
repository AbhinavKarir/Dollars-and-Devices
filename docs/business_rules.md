# Business rules catalogue

The live definitions are in [`config/rules.json`](../config/rules.json). The dashboard's *Business rules* tab reads that file directly, so it is always current. This page explains the rules in plain English.

## Two kinds of check

- **Load checks (R07): reject.** Missing columns, blank required values, unreadable numbers or dates, and zero or negative quantities, weights or amounts stop the load, and every problem is listed with its line number. These make calculation unsafe, so they cannot be reported as ordinary exceptions.
- **Business rules (R01–R10): report.** The file is fine, but the business situation needs attention. These become exceptions in the register.

## Rules

| ID | Rule | Type | Threshold | Severity | Owner | Next step |
|---|---|---|---|---|---|---|
| R01 | Retired lot has no receipt | missing_match | 30 days after retirement | High | IT asset manager | Contact the vendor and request the receipt; if the lot cannot be found, open a lost-asset investigation |
| R02 | Lot receipted more than once | duplicate | more than one receipt | Medium | Operations controller | Check for a double posting and void the duplicate |
| R03 | Received weight differs from expected | tolerance | ±5% | Medium | IT asset manager | Ask the vendor to reweigh; compare lot contents with the register |
| R04 | Receipt dated before retirement | date_order | any | Medium | Operations controller | Check both source records and correct the wrong date |
| R05 | Data-bearing lot has no destruction certificate | required_flag | 30 days after receipt | Critical | Information security lead | Escalate, obtain the certificate, hold payment |
| R06 | Receipt for a lot not in the register | orphan | any | Medium | Operations controller | Find the correct lot or reject the receipt |
| R08 | Weight per unit implausible for device type | range_per_unit | e.g. laptop 1.2–3.5 kg, ATM 300–900 kg | Low | IT asset manager | Check the device type recorded |
| R09 | Vendor not on the approved list | allowed_values | approved = Y | High | Procurement partner | Review how the lot reached this vendor |
| R10 | Cost per kg far above vendor median | outlier_vs_median | more than 3× the vendor's median | Low | Finance partner | Query the invoice before payment |

## Rule types

One function in `dollars_devices/rules.py` handles each type. A new rule of an existing type is a config change only.

| Type | What it checks | Example in another domain |
|---|---|---|
| missing_match | An expected record has no actual record after a grace period | A purchase order with no invoice after 45 days |
| duplicate | A key appears on more than one actual record | An order invoiced twice |
| tolerance | Two amounts differ by more than a percentage | Invoice amount vs order amount, ±2% |
| date_order | An actual record is dated before its expected record | Invoice dated before the order |
| required_flag | A required proof is still missing after a grace period | Goods receipt missing |
| orphan | An actual record points to a key that does not exist | Invoice for an unknown order |
| range_per_unit | A value per unit is outside a plausible range for its category | Hours per timesheet line |
| allowed_values | A value is not on an approved list | Unapproved supplier |
| outlier_vs_median | A ratio is far above its group's median | Freight cost per km by carrier |

## Deadlines and root causes

Each exception gets a due date: the day it was detected plus a number of days set by its severity in `config/rules.json` (Critical 7, High 14, Medium 30, Low 45). These are case-study assumptions. An unresolved exception past its due date is **overdue**; a resolved one never is. When an owner investigates, the root cause is recorded in `data/exception_log.csv` (for example *Data entry error* or *Vendor paperwork delay*). Open exceptions show *Not yet diagnosed*.

## Exception lifecycle

Open → Investigating → Resolved. The status comes from `data/exception_log.csv` (synthetic). The age is counted from the day the exception became due. For R01 and R05 that is the end of the 30-day grace period; for the other rules it is the record date. Resolved exceptions stay in the register as an audit trail until the source record is corrected.
