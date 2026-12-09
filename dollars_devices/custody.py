"""The custody chain: how many retired lots made it through each step of disposal.

A lot should be retired, received by a vendor, handled by an approved vendor and,
if it held data, destroyed with a certificate. Each step counts the lots that
passed it and the lots that broke it, using the same facts as the KPIs.
"""
from __future__ import annotations

import pandas as pd


def lots_in_scope(facts: pd.DataFrame, quarter: str, institution=None) -> pd.DataFrame:
    """Lots retired in the chosen quarter, for one institution or all of them."""
    rows = facts[facts["quarter"] == quarter]
    if institution is not None:
        rows = rows[rows["institution_id"] == institution]
    return rows


def custody_chain(facts: pd.DataFrame, vendors: pd.DataFrame, quarter: str, institution=None) -> list[dict]:
    """Four steps, each with lots passed, lots checked, lots broken and the rule that flags a break."""
    lots = lots_in_scope(facts, quarter, institution)
    approved_ids = set(vendors.loc[vendors["approved"] == "Y", "vendor_id"])
    received = lots[lots["has_receipt"]]
    approved = received[received["vendor_id"].isin(approved_ids)]
    cert_due = lots[lots["is_certificate_due"]]
    no_cert = cert_due[~cert_due["has_certificate"]]
    return [
        {"step": "Retired", "passed": len(lots), "of": len(lots), "broken": 0, "rule": None,
         "break_text": ""},
        {"step": "Received by a vendor", "passed": len(received), "of": len(lots),
         "broken": int((lots["is_due"] & ~lots["has_receipt"]).sum()), "rule": "R01",
         "break_text": "overdue with no receipt"},
        {"step": "Handled by an approved vendor", "passed": len(approved), "of": len(received),
         "broken": len(received) - len(approved), "rule": "R09",
         "break_text": "at a vendor not on the approved list"},
        {"step": "Destroyed with certificate", "passed": int(cert_due["has_certificate"].sum()),
         "of": len(cert_due), "broken": int(no_cert["has_receipt"].sum()), "rule": "R05",
         "break_text": "received with no certificate",
         # Lots never received also lack a certificate, but R01 already counts them once.
         "upstream": int((~no_cert["has_receipt"]).sum())},
    ]
