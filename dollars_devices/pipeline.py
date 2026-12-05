"""Run everything in order: load -> check -> rules -> KPI facts. Pages call build() once."""
from __future__ import annotations

from pathlib import Path

from dollars_devices.data import DATA_DIR, ROOT, load_tables
from dollars_devices.kpis import load_kpis, lot_facts
from dollars_devices.quality import scorecard
from dollars_devices.rules import load_rules, run_rules


def build(folder: Path | str = DATA_DIR, config_dir: Path | str = ROOT / "config") -> dict:
    config_dir = Path(config_dir)
    tables = load_tables(folder)
    rules_config = load_rules(config_dir / "rules.json")
    register = run_rules(tables, rules_config, tables["exception_log"])
    facts = lot_facts(tables, rules_config)
    financials = tables["quarterly_financials"]
    return {
        "tables": tables,
        "rules_config": rules_config,
        "kpis": load_kpis(config_dir / "kpis.json"),
        "register": register,
        "facts": facts,
        "data": {"financials": financials, "lots": facts, "exceptions": register},
        "names": dict(zip(tables["institutions"]["institution_id"], tables["institutions"]["name"])),
        "quarters": sorted(financials["quarter"].unique()),
        "report_date": rules_config["report_date"],
        "quality": scorecard(tables, rules_config["report_date"]),
    }
