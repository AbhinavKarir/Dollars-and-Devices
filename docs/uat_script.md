# User acceptance test script

**Status: not executed by business users.** This is the script a real user would follow. The automated tests cover the calculations; this script covers whether a person can use the dashboard to make the decision.

| # | Role | Steps | Expected result | Pass/Fail | Notes |
|---|---|---|---|---|---|
| UAT-01 | Executive sponsor | Open the Executive summary for the latest quarter | Within 30 seconds you can say what needs attention, who owns it and the next step | | |
| UAT-02 | Information security lead | On Asset disposition controls, filter Rule = R05 | Every data-bearing lot without a certificate is listed with its age and owner | | |
| UAT-03 | IT asset manager | Inspect the evidence for an R01 exception | The lot appears in the asset register and has no vendor receipt | | |
| UAT-04 | Operations controller | Filter Status = Open and Age = Over 30 days, then download the CSV | The CSV contains exactly the rows on screen | | |
| UAT-05 | Finance partner | On Cost and vendors, read the bridge for the latest quarter | Volume effect + rate effect equals the total change shown | | |
| UAT-06 | Any | Choose one institution in the sidebar and visit every page | Every page shows only that institution, and nothing errors | | |
| UAT-07 | Reviewer | On Definitions, KPI proof, pick K3 for All institutions | The numerator ÷ denominator shown equals the KPI, and the SQL cross-check says it matches | | |
| UAT-08 | Reviewer | Upload a CSV with a blank value and a negative weight | Both problems are listed with their line numbers | | |
| UAT-09 | Any | Use the dashboard on a phone (375 px wide) | Cards stack, and text and tables stay readable | | |
| UAT-10 | Any | Read the status badges with colour turned off (greyscale) | Status is still clear from the words and symbols | | |
