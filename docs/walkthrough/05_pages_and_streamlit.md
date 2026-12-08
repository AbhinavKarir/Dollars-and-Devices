# 5. Pages and Streamlit

## What it does

`app.py` sets up the page, the sidebar filters (quarter and institution) and the navigation between the five pages in `views/`. Each page reads the cached data, applies the filters and draws cards, charts and tables. **Pages only display; every calculation lives in `dollars_devices/`.**

*Business example:* a manager picks "Harbourline Bank" in the sidebar, and every page now shows only Harbourline's lots and exceptions.

## Where it sits

everything before → **`app.py` + `views/*.py`** → what the user sees.

## How Streamlit runs (the one idea to grasp)

Streamlit **runs your whole script from top to bottom every time the user clicks anything**. Two tools stop that from being slow or forgetful:

- **`@st.cache_data`** remembers a function's result, so the data is loaded and checked once, not on every click.
- **`st.session_state`** is a dict that survives between runs. It remembers the quarter you picked, even when you change page.

## The key code, line by line

### Loading once, refreshing when a file changes (`app_state.py`)

```python
def file_signature() -> tuple:
    """Names and modification times of every input file. If a file changes, the cache refreshes."""
    files = sorted(list(DATA_DIR.glob("*.csv")) + list((ROOT / "config").glob("*.json")))
    return tuple((f.name, f.stat().st_mtime) for f in files)


@st.cache_data(show_spinner="Loading and checking the data…")
def cached_bundle(signature: tuple) -> dict:
    return build()
```

- `DATA_DIR.glob("*.csv")` finds every CSV in `data/`; the same for JSON files in `config/`.
- `f.stat().st_mtime` is the time the file was last changed.
- `file_signature()` returns a list of (file name, last-changed time) pairs.
- `@st.cache_data` above `cached_bundle` means: "if I've been called before with the **same arguments**, return the saved answer."
- The trick: we pass the signature as the argument. If you edit `config/kpis.json`, its time changes, the argument changes, and the cache runs `build()` again. Without this, Streamlit would keep showing old numbers after you edit a file.

### The sidebar and navigation (`app.py`)

```python
    st.selectbox("Quarter", data["quarters"], index=len(data["quarters"]) - 1, key="quarter",
                 help="Lots are counted in the quarter they were retired.")
```

- `st.selectbox` draws a drop-down. The options are the eight quarters.
- `index=len(...) - 1` picks the last option (the latest quarter) by default.
- `key="quarter"` stores the choice in `st.session_state["quarter"]`, so every page can read it.

```python
pages = st.navigation([
    st.Page("views/summary.py", url_path="summary", title="Executive summary", icon=":material/dashboard:", default=True),
    ...
])
pages.run()
```

- `st.navigation` builds the page menu from a list of `st.Page` objects.
- `pages.run()` runs whichever page the user chose. The sidebar code above it runs on every page, which is why the filters are shared.

### Click-through from a finding (`views/summary.py`)

```python
    link = finding.get("link")
    if link and column.button(link["label"] + " →", key=f"finding_link_{number}", width="stretch"):
        st.session_state.update(link["state"])      # pre-set the filters on the next page
        st.switch_page(link["page"])
```

- `finding.get("link")` reads the link the finding carries (or `None` if it has none).
- `column.button(...)` draws a button and returns `True` only on the run right after it's clicked.
- `st.session_state.update(link["state"])` writes, for example, `{"register_rules": ["R05"]}`. The *Rule* filter on the controls page has `key="register_rules"`, so it starts with R05 already selected.
- `st.switch_page(...)` jumps to that page.

### Safety: escaping text in HTML

The cards are written in HTML for styling. Any value from data goes through `escape()` first, e.g. `escape(row.name)`. That way, if a data file ever contained `<script>`, it would be shown as text instead of running.

## Try it

1. Run `streamlit run app.py`, click **Open the R05 exceptions →**, and check the Rule filter.
2. **Predict:** remove `@st.cache_data` from `cached_bundle`. Will the app still work? What will feel different? (Try clicking filters quickly.) Then put it back.
3. **Exercise:** add one more term to the "Terms used on this page" list on the Performance page. Which file holds the definitions? What test checks that every term exists?

## Check yourself

<details><summary>1. Why do pages contain no calculations?</summary>

So each number is calculated in one place, tested once, and shown the same way everywhere. If a page calculated its own version, two pages could disagree.
</details>

<details><summary>2. What would go wrong without the file signature?</summary>

Streamlit would cache the first result forever (until restart), so editing a threshold in config would not change the dashboard, which is confusing and looks like a bug.
</details>

<details><summary>3. How does the R05 button pre-filter the register?</summary>

It writes `register_rules = ["R05"]` into session state and switches page. The Rule filter on that page uses the same key, so it starts with R05 selected.
</details>

## In the interview

> "Streamlit reruns the script on every click, so I cache the checked data with a key based on file timestamps, keep filters in session state, and keep all calculations out of the pages."
