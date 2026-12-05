# Process map: current and future state

*Conceptual. Not an observed process at any organisation.*

## Current state (assumed)

```mermaid
flowchart TD
A[Asset retired; register updated] --> B[Lot shipped to vendor]
B --> C[Vendor emails receipt / certificate]
C --> D[Paperwork filed in a shared folder]
D --> E{Anyone compares register and receipts?}
E -->|Rarely, by hand| F[Gaps found months later, if at all]
E -->|No| G[Unknown exposure]
```

**Pain points:** no single view of missing receipts or certificates, no owner for each gap, no ageing, and vendor cost not compared.

## Future state (this prototype)

```mermaid
flowchart TD
A[Asset register export] --> C[Load checks]
B[Vendor receipts export] --> C
C -->|Unsafe data| X[Stop and list every problem]
C -->|OK| D[Run business rules R01-R10]
D --> E[Exception register: rule, owner, age, next step]
E --> F[Owner investigates]
F --> G[Status updated: Investigating / Resolved]
D --> H[KPIs and cost bridge]
H --> I[Executive summary and report pack]
G --> I
```

**Handoffs:** the IT asset manager chases receipts (R01, R03, R08). The information security lead chases certificates (R05). The operations controller corrects records (R02, R04, R06). Procurement reviews vendors (R09). Finance queries invoices (R10).
