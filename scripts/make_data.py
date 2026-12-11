"""Create every synthetic data file used by the dashboard.

Run:  python scripts/make_data.py

All records are invented. The six institutions and four vendors are fictional.
A fixed random seed means the same files are produced every time, so anyone can
reproduce the data. Deliberate defects are planted in the asset data and listed
in data/defect_key.csv, which only the tests use, so we can prove that every
business rule finds exactly the problems it should.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SEED = 2026
AS_OF = date(2026, 10, 20)          # the "report date" the dashboard is run on
QUARTERS = ["2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3",
            "2025-Q4", "2026-Q1", "2026-Q2", "2026-Q3"]
CLEAN_QUARTER = "2024-Q4"           # control quarter: no defects are planted here

INSTITUTIONS = [
    # id, name, size tier, quarterly revenue (CAD millions), lots retired per quarter
    ("INST-A", "Northlake Bank", "Large", 4200, 10),
    ("INST-B", "Harbourline Bank", "Large", 3900, 9),
    ("INST-C", "Granite Shore Bank", "Mid", 2500, 8),
    ("INST-D", "Prairie Lantern Bank", "Mid", 2300, 7),
    ("INST-E", "Aurora Ridge Bank", "Mid", 1900, 6),
    ("INST-F", "Cedarbrook Bank", "Small", 900, 5),
]
# Starting efficiency ratio and how much it drifts each quarter (percentage points)
EFFICIENCY_START = {"INST-A": 53.0, "INST-B": 55.0, "INST-C": 57.5,
                    "INST-D": 56.0, "INST-E": 57.0, "INST-F": 52.0}
EFFICIENCY_DRIFT = {"INST-A": -0.15, "INST-B": 0.05, "INST-C": 0.30,
                    "INST-D": -0.10, "INST-E": 0.10, "INST-F": -0.05}

VENDORS = [
    # id, name, approved?, base disposal rate (CAD per kg)
    ("VEN-1", "Coastline Recovery Ltd.", "Y", 1.35),
    ("VEN-2", "Greyfield Asset Services", "Y", 1.55),
    ("VEN-3", "Tundra Electronics Recovery", "Y", 1.20),
    ("VEN-4", "QuickHaul Disposal", "N", 1.40),
]
PREFERRED_VENDOR = {"INST-A": "VEN-1", "INST-B": "VEN-2", "INST-C": "VEN-3",
                    "INST-D": "VEN-1", "INST-E": "VEN-3", "INST-F": "VEN-2"}

# device type: (chance of being picked, min units, max units, kg per unit, holds data?)
DEVICES = {
    "desktop": (0.30, 20, 80, 9.0, "Y"),
    "laptop": (0.30, 30, 120, 2.3, "Y"),
    "monitor": (0.20, 20, 90, 5.5, "N"),
    "printer": (0.10, 3, 15, 15.0, "N"),
    "atm": (0.10, 1, 6, 550.0, "Y"),
}


# ---------------------------------------------------------------- helpers
def quarter_bounds(quarter: str) -> tuple[date, date]:
    """Return the first and last day of a quarter such as '2025-Q3'."""
    year, q = int(quarter[:4]), int(quarter[-1])
    start = date(year, 3 * q - 2, 1)
    end = date(year + (q == 4), (3 * q) % 12 + 1, 1) - timedelta(days=1)
    return start, end


def random_day(rng, start: date, end: date) -> date:
    """Pick a random date between start and end, inclusive."""
    return start + timedelta(days=int(rng.integers(0, (end - start).days + 1)))


# ---------------------------------------------------------------- tables
def make_institutions() -> pd.DataFrame:
    rows = [{"institution_id": i, "name": n, "size_tier": t} for i, n, t, _, _ in INSTITUTIONS]
    return pd.DataFrame(rows)


def make_vendors() -> pd.DataFrame:
    rows = [{"vendor_id": v, "name": n, "approved": a} for v, n, a, _ in VENDORS]
    return pd.DataFrame(rows)


def make_financials(rng) -> pd.DataFrame:
    """Quarterly revenue, non-interest expense and net income per institution."""
    rows = []
    for inst_id, _, _, base_revenue, _ in INSTITUTIONS:
        growth = rng.uniform(0.005, 0.015)                 # 0.5% to 1.5% a quarter
        for t, quarter in enumerate(QUARTERS):
            revenue = base_revenue * (1 + growth) ** t * rng.uniform(0.99, 1.01)
            ratio = EFFICIENCY_START[inst_id] + EFFICIENCY_DRIFT[inst_id] * t + rng.uniform(-0.3, 0.3)
            expense = revenue * ratio / 100
            net_income = (revenue - expense) * 0.52         # after provisions and tax
            _, quarter_end = quarter_bounds(quarter)
            rows.append({
                "institution_id": inst_id, "quarter": quarter,
                "revenue_cad_m": round(revenue), "non_interest_expense_cad_m": round(expense),
                "net_income_cad_m": round(net_income),
                "source_note": "Synthetic: scripts/make_data.py",
                "refreshed_at": (quarter_end + timedelta(days=int(rng.integers(10, 20)))).isoformat(),
            })
    return pd.DataFrame(rows)


def make_lots(rng) -> pd.DataFrame:
    """One row per retired lot (a batch of the same device type)."""
    names, weights = list(DEVICES), [d[0] for d in DEVICES.values()]
    rows, number = [], 1
    for quarter in QUARTERS:
        start, end = quarter_bounds(quarter)
        for inst_id, _, _, _, lots_per_quarter in INSTITUTIONS:
            for _ in range(lots_per_quarter):
                device = str(rng.choice(names, p=weights))
                _, low, high, kg_each, data = DEVICES[device]
                quantity = int(rng.integers(low, high + 1))
                site = "ATM network" if device == "atm" else str(
                    rng.choice(["Branch", "Head office", "Data centre"], p=[0.6, 0.3, 0.1]))
                rows.append({
                    "lot_id": f"LOT-{number:04d}", "institution_id": inst_id,
                    "retired_date": random_day(rng, start, end).isoformat(),
                    "device_type": device, "quantity": quantity,
                    "expected_weight_kg": round(quantity * kg_each * rng.uniform(0.97, 1.03), 1),
                    "contains_data_media": data, "site_type": site,
                })
                number += 1
    return pd.DataFrame(rows)


def make_receipts(rng, lots: pd.DataFrame) -> pd.DataFrame:
    """One vendor receipt per lot, except lots still in transit."""
    rates = {v: r for v, _, _, r in VENDORS}
    rows, number = [], 1
    for lot in lots.itertuples():
        retired = date.fromisoformat(lot.retired_date)
        received = retired + timedelta(days=int(rng.integers(3, 19)))
        if (AS_OF - retired).days < 20 or received > AS_OF:
            continue                                         # still in transit: no receipt yet
        vendor = PREFERRED_VENDOR[lot.institution_id]
        if rng.random() < 0.25:
            vendor = str(rng.choice(["VEN-1", "VEN-2", "VEN-3"]))
        quarter_index = QUARTERS.index(f"{retired.year}-Q{(retired.month - 1) // 3 + 1}")
        rate = rates[vendor] * (1 + 0.012 * quarter_index)  # vendors raise prices slowly
        received_kg = round(lot.expected_weight_kg * rng.uniform(0.985, 1.015), 1)
        if lot.contains_data_media == "N":
            certificate = "Not required"
        elif (AS_OF - received).days <= 30 and rng.random() < 0.5:
            certificate = "N"                                # not yet due, so not an exception
        else:
            certificate = "Y"
        rows.append({
            "receipt_id": f"REC-{number:05d}", "lot_id": lot.lot_id, "vendor_id": vendor,
            "received_date": received.isoformat(), "received_weight_kg": received_kg,
            "recycled_weight_kg": round(received_kg * rng.uniform(0.86, 0.96), 1),
            "certificate_received": certificate,
            "disposal_cost_cad": round(received_kg * rate * rng.uniform(0.92, 1.08), 2),
        })
        number += 1
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- defects
def plant_defects(rng, lots: pd.DataFrame, receipts: pd.DataFrame):
    """Break a small number of records on purpose and record each one in a key."""
    lots, receipts = lots.copy(), receipts.copy()
    key = []

    def note(defect, rule, record, text):
        key.append({"defect_id": f"{defect}-{sum(k['defect_type'] == defect for k in key) + 1}",
                    "defect_type": defect, "rule_id": rule, "record_id": record, "description": text})

    # Candidate lots: outside the clean quarter, at least 38 days old, with one receipt
    retired = pd.to_datetime(lots["retired_date"]).dt.date
    age = retired.map(lambda d: (AS_OF - d).days)
    old_enough = age >= 38
    clean = lots["retired_date"].between(*[d.isoformat() for d in quarter_bounds(CLEAN_QUARTER)])
    pool = lots[old_enough & ~clean & lots["lot_id"].isin(receipts["lot_id"])]
    order = list(rng.permutation(pool["lot_id"].to_numpy()))
    # certificates are only due 30 days after receipt, so these lots must be older
    data_lots = set(pool.loc[(pool["contains_data_media"] == "Y") & (age[pool.index] >= 60), "lot_id"])
    atm_lots = set(pool.loc[pool["device_type"] == "atm", "lot_id"])
    recent = set(pool.loc[age[pool.index] < 60, "lot_id"])   # gives the register some young exceptions

    def take(count, allowed=None):
        chosen = [lot for lot in order if allowed is None or lot in allowed][:count]
        for lot in chosen:
            order.remove(lot)
        return chosen

    def receipt_index(lot_id):
        return receipts.index[receipts["lot_id"] == lot_id][0]

    for lot in take(2, atm_lots):                            # D08 mislabelled device type
        lots.loc[lots["lot_id"] == lot, "device_type"] = "laptop"
        note("D08", "R08", lot, "ATM lot recorded as laptops; weight per unit is impossible for a laptop")
    for lot in take(2, recent) + take(4):                    # D01 receipt never arrived
        receipts = receipts.drop(index=receipt_index(lot))
        note("D01", "R01", lot, "Retired lot has no vendor receipt")
    for lot in take(3):                                      # D02 the same lot receipted twice
        copy = receipts.loc[receipt_index(lot)].copy()
        copy["received_date"] = (date.fromisoformat(copy["received_date"]) + timedelta(days=2)).isoformat()
        copy["receipt_id"] = f"REC-9{len(key):04d}"
        receipts = pd.concat([receipts, copy.to_frame().T], ignore_index=True)
        note("D02", "R02", lot, "Lot has two receipts (possible double posting)")
    for lot in take(2, recent) + take(3):                    # D03 weight does not match
        i = receipt_index(lot)
        factor = float(rng.choice([0.82, 0.88, 1.09, 1.12]))
        expected = lots.loc[lots["lot_id"] == lot, "expected_weight_kg"].iloc[0]
        receipts.loc[i, "received_weight_kg"] = round(expected * factor, 1)
        receipts.loc[i, "recycled_weight_kg"] = round(expected * factor * 0.9, 1)
        note("D03", "R03", receipts.loc[i, "receipt_id"], f"Received weight is {factor:.0%} of expected")
    for lot in take(2):                                      # D04 receipt dated before retirement
        i = receipt_index(lot)
        retired_day = date.fromisoformat(lots.loc[lots["lot_id"] == lot, "retired_date"].iloc[0])
        receipts.loc[i, "received_date"] = (retired_day - timedelta(days=int(rng.integers(2, 7)))).isoformat()
        note("D04", "R04", receipts.loc[i, "receipt_id"], "Receipt date is earlier than the retirement date")
    for lot in take(4, data_lots):                           # D05 no destruction certificate
        i = receipt_index(lot)
        receipts.loc[i, "certificate_received"] = "N"
        note("D05", "R05", receipts.loc[i, "receipt_id"], "Data-bearing lot has no destruction certificate")
    for lot in take(2):                                      # D09 vendor not approved
        i = receipt_index(lot)
        receipts.loc[i, "vendor_id"] = "VEN-4"
        note("D09", "R09", receipts.loc[i, "receipt_id"], "Lot sent to a vendor that is not approved")
    for lot in take(1, recent) + take(2):                    # D10 invoice far above normal rate
        i = receipt_index(lot)
        receipts.loc[i, "disposal_cost_cad"] = round(receipts.loc[i, "disposal_cost_cad"] * rng.uniform(3.6, 4.2), 2)
        note("D10", "R10", receipts.loc[i, "receipt_id"], "Cost per kg is more than three times the vendor median")
    for n in range(2):                                       # D06 receipt for a lot that does not exist
        orphan = {"receipt_id": f"REC-8{n:04d}", "lot_id": f"LOT-99{n:02d}", "vendor_id": "VEN-1",
                  "received_date": (AS_OF - timedelta(days=int(rng.integers(40, 200)))).isoformat(),
                  "received_weight_kg": 410.0, "recycled_weight_kg": 372.0,
                  "certificate_received": "Not required", "disposal_cost_cad": 590.0}
        receipts = pd.concat([receipts, pd.DataFrame([orphan])], ignore_index=True)
        note("D06", "R06", orphan["receipt_id"], "Receipt points to a lot that is not in the asset register")

    receipts = receipts.sort_values("receipt_id").reset_index(drop=True)
    return lots, receipts, pd.DataFrame(key)


# How long each vendor usually takes to send a destruction certificate (days: average, spread)
CERTIFICATE_DAYS = {"VEN-1": (8, 3), "VEN-2": (15, 5), "VEN-3": (22, 7), "VEN-4": (12, 4)}

# Plausible root causes for each kind of planted defect, found when an owner investigates
CAUSES = {
    "D01": ["Vendor paperwork delay", "Lost or untraceable lot"], "D02": ["Data entry error"],
    "D03": ["Vendor weighing error", "Data entry error"], "D04": ["Data entry error"],
    "D05": ["Vendor paperwork delay"], "D06": ["Data entry error"], "D08": ["Device mislabelled"],
    "D09": ["Approved-vendor process bypassed"], "D10": ["Invoice error"],
}
NOT_DIAGNOSED = "Not yet diagnosed"


def add_certificate_dates(rng, receipts: pd.DataFrame) -> pd.DataFrame:
    """Date each certificate arrived: the receipt date plus the vendor's usual turnaround.

    Uses its own random generator, so adding this column does not change any other number.
    """
    receipts = receipts.copy()
    dates = []
    for row in receipts.itertuples():
        if row.certificate_received != "Y":
            dates.append("")                                 # no certificate, so no date
            continue
        average, spread = CERTIFICATE_DAYS[row.vendor_id]
        days = max(1, int(round(rng.normal(average, spread))))
        received = date.fromisoformat(row.received_date)
        dates.append(min(received + timedelta(days=days), AS_OF).isoformat())
    receipts["certificate_date"] = dates
    return receipts


def add_causes(rng, key: pd.DataFrame, log: pd.DataFrame) -> pd.DataFrame:
    """Give every planted exception a log row with a root cause.

    Open exceptions have not been investigated yet, so their cause is "Not yet diagnosed".
    """
    log = log.set_index("exception_id")
    rows = []
    for defect in key.itertuples():
        exception_id = f"{defect.rule_id}:{defect.record_id}"
        if exception_id in log.index:
            entry = log.loc[exception_id]
            rows.append({"exception_id": exception_id, "status": entry["status"], "updated_on": entry["updated_on"],
                         "note": entry["note"], "cause": str(rng.choice(CAUSES[defect.defect_type]))})
        else:
            rows.append({"exception_id": exception_id, "status": "Open",
                         "updated_on": (AS_OF - timedelta(days=int(rng.integers(1, 20)))).isoformat(),
                         "note": "Logged; not yet assigned", "cause": NOT_DIAGNOSED})
    return pd.DataFrame(rows)


def make_exception_log(rng, key: pd.DataFrame) -> pd.DataFrame:
    """Synthetic workflow history: what status each planted exception has reached."""
    notes = {"Investigating": "Owner contacted; awaiting response", "Resolved": "Evidence received and filed"}
    rows = []
    for defect in key.itertuples():
        status = str(rng.choice(["Open", "Investigating", "Resolved"], p=[0.45, 0.35, 0.20]))
        if status != "Open":
            rows.append({"exception_id": f"{defect.rule_id}:{defect.record_id}", "status": status,
                         "updated_on": (AS_OF - timedelta(days=int(rng.integers(1, 10)))).isoformat(),
                         "note": notes[status]})
    return pd.DataFrame(rows, columns=["exception_id", "status", "updated_on", "note"])


# ---------------------------------------------------------------- second domain
def make_accounts_payable(rng) -> dict[str, pd.DataFrame]:
    """A small accounts-payable data set that reuses the same rule engine (purchase orders vs invoices)."""
    suppliers = pd.DataFrame({"supplier_id": ["SUP-1", "SUP-2", "SUP-3", "SUP-4"],
                              "approved": ["Y", "Y", "Y", "N"]})
    orders, invoices = [], []
    for n in range(1, 41):
        po_date = AS_OF - timedelta(days=int(rng.integers(50, 220)))
        amount = round(float(rng.uniform(800, 25000)), 2)
        supplier = f"SUP-{int(rng.integers(1, 4))}"
        orders.append({"po_id": f"PO-{n:03d}", "supplier_id": supplier,
                       "po_date": po_date.isoformat(), "amount_cad": amount, "department": "Operations"})
        invoices.append({"invoice_id": f"INV-{n:03d}", "po_id": f"PO-{n:03d}", "supplier_id": supplier,
                         "invoice_date": (po_date + timedelta(days=int(rng.integers(5, 30)))).isoformat(),
                         "amount_cad": amount})
    orders, invoices = pd.DataFrame(orders), pd.DataFrame(invoices)
    key = [("D01", "A01", "PO-004"), ("D02", "A02", "PO-011"), ("D03", "A03", "INV-017"),
           ("D04", "A04", "INV-023"), ("D06", "A05", "INV-900"), ("D09", "A06", "INV-031")]
    invoices = invoices[invoices["po_id"] != "PO-004"]                        # missing invoice
    duplicate = invoices[invoices["po_id"] == "PO-011"].assign(invoice_id="INV-011B")
    invoices = pd.concat([invoices, duplicate])                              # duplicate invoice
    invoices.loc[invoices["invoice_id"] == "INV-017", "amount_cad"] *= 1.08  # amount off by 8%
    po_date = orders.loc[orders["po_id"] == "PO-023", "po_date"].iloc[0]
    invoices.loc[invoices["invoice_id"] == "INV-023", "invoice_date"] = (
        date.fromisoformat(po_date) - timedelta(days=3)).isoformat()         # invoice before order
    invoices = pd.concat([invoices, pd.DataFrame([{"invoice_id": "INV-900", "po_id": "PO-999",
                          "supplier_id": "SUP-1", "invoice_date": (AS_OF - timedelta(days=60)).isoformat(),
                          "amount_cad": 1200.0}])])                          # no matching order
    invoices.loc[invoices["invoice_id"] == "INV-031", "supplier_id"] = "SUP-4"  # unapproved supplier
    invoices["amount_cad"] = invoices["amount_cad"].round(2)
    defect_key = pd.DataFrame(key, columns=["defect_type", "rule_id", "record_id"])
    return {"purchase_orders": orders, "invoices": invoices.sort_values("invoice_id"),
            "suppliers": suppliers, "defect_key": defect_key}


# ---------------------------------------------------------------- main
def make_all(out_dir: Path = ROOT / "data") -> None:
    """Build every table and write it to out_dir."""
    rng = np.random.default_rng(SEED)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ap").mkdir(exist_ok=True)
    extra = np.random.default_rng(SEED + 1)  # a second generator for fields added later, so old numbers stay the same
    lots = make_lots(rng)
    lots, receipts, key = plant_defects(rng, lots, make_receipts(rng, lots))
    tables = {
        "institutions": make_institutions(), "vendors": make_vendors(),
        "quarterly_financials": make_financials(rng), "asset_lots": lots,
        "receipts": add_certificate_dates(extra, receipts),
        "defect_key": key, "exception_log": add_causes(extra, key, make_exception_log(rng, key)),
    }
    for name, frame in tables.items():
        frame.to_csv(out_dir / f"{name}.csv", index=False)
    for name, frame in make_accounts_payable(rng).items():
        frame.to_csv(out_dir / "ap" / f"{name}.csv", index=False)


if __name__ == "__main__":
    make_all()
    print(f"Synthetic data written to {ROOT / 'data'} (seed {SEED}, report date {AS_OF})")
