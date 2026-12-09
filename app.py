"""Dollars & Devices: asset disposition controls dashboard (synthetic case study).

Run:  streamlit run app.py
This file sets up the page, the sidebar filters and the navigation. Each page's
layout lives in views/; every calculation lives in dollars_devices/.
"""
import streamlit as st

from dollars_devices.app_state import ALL, bundle
from dollars_devices.data import DataLoadError
from dollars_devices.ui import apply_theme

st.set_page_config(page_title="Dollars & Devices", page_icon=":material/inventory_2:", layout="wide")
apply_theme()

try:
    data = bundle()
except DataLoadError as error:
    st.error("The data files could not be loaded because they failed the load checks. "
             "Fix the source files listed below, then reload the page.")
    st.code("\n".join(error.problems[:50]))
    st.stop()
except FileNotFoundError as error:
    st.error(f"A configuration file is missing: {error}. Check that the config/ folder exists, then reload.")
    st.stop()

with st.sidebar:
    st.html('<div class="brand">Dollars &amp; Devices</div>'
            '<div class="note">An asset disposition controls case study</div>')
    st.selectbox("Quarter", data["quarters"], index=len(data["quarters"]) - 1, key="quarter",
                 help="Lots are counted in the quarter they were retired.")
    st.selectbox("Institution", [ALL] + list(data["names"].values()), key="institution")
    st.caption(f"Report date: {data['report_date']}")
    st.html('<div class="synthetic"><strong>Synthetic data.</strong> All institutions, vendors and figures '
            'are invented for this portfolio case study. Targets are assumptions, not banking standards.</div>')

pages = st.navigation([
    st.Page("views/summary.py", url_path="summary", title="Executive summary", icon=":material/dashboard:", default=True),
    st.Page("views/performance.py", url_path="performance", title="Performance", icon=":material/leaderboard:"),
    st.Page("views/controls.py", url_path="controls", title="Asset disposition controls", icon=":material/fact_check:"),
    st.Page("views/costs.py", url_path="costs", title="Cost and vendors", icon=":material/payments:"),
    st.Page("views/definitions.py", url_path="definitions", title="Definitions and data quality", icon=":material/menu_book:"),
])
pages.run()
