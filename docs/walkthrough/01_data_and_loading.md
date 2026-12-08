# 1. Data and load checks

## What it does

`scripts/make_data.py` invents all the data: six fictional institutions, 360 retired lots, their vendor receipts, and 29 deliberate mistakes. `dollars_devices/data.py` reads those files and checks them **before** any calculation, so a typo such as a weight of `0` or `abc` stops the dashboard with a clear list of problems instead of producing a wrong number.

*Business example:* if a vendor file says a pallet weighed `-120 kg`, every later KPI that divides by weight would be wrong. It is safer to stop and say "receipts.csv line 57: received_weight_kg = '-120' is not a positive value".

## Where it sits

`make_data.py` → **CSV files** → **`load_tables()` checks them** → clean tables go to the rules and KPIs.

## Two kinds of problem (the key idea)

| Kind | Example | What happens | Why |
|---|---|---|---|
| **Unsafe data** (rule R07) | blank value, text in a number column, zero weight | Loading **stops**, and every problem is listed | Calculating with it would give wrong KPIs silently |
| **Business exception** | lot with no receipt, wrong weight | Loads normally; the **rules** report it | It's not a broken file; it's the business situation we want to see |

## The key code, line by line

### `check_value`: is one value OK for its column?

```python
def check_value(value: str, kind) -> bool:
    """Return True if one text value from the CSV fits its column type."""
    if isinstance(kind, list):
        return value in kind
    if kind == "text":
        return True
    if kind == "date":
        return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)) and not pd.isna(pd.to_datetime(value, errors="coerce"))
    if kind == "quarter":
        return bool(re.fullmatch(r"\d{4}-Q[1-4]", value))
    try:
        number = float(value)
    except ValueError:
        return False
    if number != number or number in (float("inf"), float("-inf")):
        return False                      # rejects "nan" and "inf"
    return {"number": True, "positive": number > 0, "nonnegative": number >= 0}[kind]
```

- `def check_value(value: str, kind) -> bool:` defines a function that takes one value (as text) and the column's type, and answers `True` or `False`. The `-> bool` is a note saying "this returns True/False".
- `if isinstance(kind, list): return value in kind`: some columns allow a fixed list of values, like `["Y", "N"]`. If the type is a list, the value is OK only if it is in that list.
- `if kind == "text": return True`: any text is fine for a text column (blanks are caught elsewhere).
- The `date` line has two checks joined by `and`. `re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)` checks the *shape* is four digits, dash, two digits, dash, two digits (like `2026-07-14`). `pd.to_datetime(..., errors="coerce")` checks it is a *real* date: `2026-02-31` has the right shape but doesn't exist, so it becomes "not a time" (`NaT`), and `not pd.isna(...)` turns that into `False`.
- The `quarter` line: the shape must be `2026-Q3`, where `Q[1-4]` means the letter Q followed by 1, 2, 3 or 4.
- `try: number = float(value)` / `except ValueError: return False`: try to turn the text into a number. If Python can't (for example `abc`), it raises a `ValueError`; we catch it and answer `False` instead of crashing.
- `if number != number ...`: a surprising trick. "Not a number" (`nan`) is the only value that is not equal to itself, so `number != number` is `True` only for `nan`. Together with the infinity check, this stops `"nan"` and `"inf"` being accepted as numbers.
- The last line is a small lookup: for `"positive"` the answer is `number > 0`; for `"nonnegative"` it's `number >= 0`; for `"number"` anything goes.

### `load_tables`: read, check, then convert

```python
    for name, schema in schemas.items():
        path = folder / f"{name}.csv"
        if not path.exists():
            problems.append(f"{name}.csv was not found in {folder}")
            continue
        raw[name] = read_raw(path)
        problems += validate(raw[name], schema, f"{name}.csv")
    if problems:
        raise DataLoadError(problems)
    return {name: convert(frame, schemas[name]) for name, frame in raw.items()}
```

- `for name, schema in schemas.items():` loops over every table we expect (`asset_lots`, `receipts`…), together with its rules (`schema`).
- `path = folder / f"{name}.csv"` builds the file path. The `/` joins folder and file name; the `f"..."` puts the table name into the text.
- If the file is missing, add a problem and `continue` (skip to the next table) instead of stopping at once.
- `read_raw(path)` reads the CSV **keeping every value as text**, so pandas cannot quietly turn `"N/A"` into a blank or `"007"` into `7` before we check it.
- `problems += validate(...)` adds this table's problems to the full list. This is why the error shows *every* problem, not just the first.
- `if problems: raise DataLoadError(problems)` stops everything if anything is wrong. The app catches this and shows the list.
- The last line runs only if nothing was wrong. It converts each checked table (dates become dates, numbers become numbers) and returns them in a `dict` by name.

### One bug that taught us something

The first version wrote `N/A` in the certificate column. Pandas treats the text `N/A` as "missing" by default, so 113 rows silently became blanks. The fix was twofold: use the clearer value `Not required`, and read files with `keep_default_na=False` so text stays text. Lesson: **check what the library does to your data before trusting it.**

## Try it

1. **Predict:** in `data/asset_lots.csv`, change the `quantity` on line 5 to `0`. What will the dashboard show?
2. **Run** `streamlit run app.py` and compare with your prediction.
3. Change it to `abc`, then to an empty value. Do the messages differ?
4. **Undo** your changes (`git checkout data/asset_lots.csv`).
5. **Break it on purpose:** in `check_value`, change `number > 0` to `number >= 0`. Run `python -m unittest tests.test_data -v`. Which test fails, and why is that the right test to fail?

## Check yourself

<details><summary>1. Why do we read the CSV as text first, then convert?</summary>

So that nothing is changed before we check it. Pandas might turn odd values into blanks or numbers on its own. Reading as text lets `validate` see exactly what is in the file and report it with the line number.
</details>

<details><summary>2. Why does a zero weight stop the load, while a missing receipt does not?</summary>

A zero weight makes calculations unsafe (dividing by it, or a cost per kg of infinity), so it is rejected. A missing receipt is a real business situation the dashboard exists to show, so it loads and rule R01 reports it.
</details>

<details><summary>3. What line number does the error show for the first data row, and why?</summary>

Line 2. Line 1 of the CSV is the header, and pandas counts rows from 0, so the code uses `index + 2` to match what you see when you open the file.
</details>

## In the interview

> "I separated unsafe data, which stops the load and lists every problem, from business exceptions, which load normally and are reported by rules, because silently correcting a source file hides the problem from its owner."
