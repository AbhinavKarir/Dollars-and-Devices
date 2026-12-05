"""Load the data once (cached) and read the sidebar filters, for every page."""
from __future__ import annotations

import streamlit as st

from dollars_devices.data import DATA_DIR, ROOT
from dollars_devices.pipeline import build

ALL = "All institutions"


def file_signature() -> tuple:
    """Names and modification times of every input file. If a file changes, the cache refreshes."""
    files = sorted(list(DATA_DIR.glob("*.csv")) + list((ROOT / "config").glob("*.json")))
    return tuple((f.name, f.stat().st_mtime) for f in files)


@st.cache_data(show_spinner="Loading and checking the data…")
def cached_bundle(signature: tuple) -> dict:
    return build()


def bundle() -> dict:
    return cached_bundle(file_signature())


def filters(names: dict) -> tuple[str, str | None, str]:
    """Return (quarter, institution id or None for all, scope label) chosen in the sidebar."""
    quarter = st.session_state["quarter"]
    name = st.session_state.get("institution", ALL)
    institution = next((i for i, n in names.items() if n == name), None)
    return quarter, institution, name
