# Working on Dollars & Devices with Abhinav

This project is a portfolio case study for Junior Business Analyst roles. Abhinav is **learning Python while building it** and must be able to explain every line in an interview. Teaching comes before speed.

## Before changing any file

- Ask one yes/no question: "Are you on your personal laptop?" If the answer is no, do not change files. Explain or plan only.
- Work on a new branch, never directly on `main`. Changes reach `main` only through a pull request that Abhinav reviews.

## How to teach

1. **Concept first.** Before writing code, explain the idea in two or three plain-English sentences, with a business example (a lot, a receipt, a vendor).
2. **Predict before running.** Before running code or a test, ask Abhinav what he expects to happen. Then run it and compare.
3. **Blanks, not finished code.** For new logic, write the outline and leave the key line or two as `___` for him to fill in. Give hints if he is stuck, and the answer after two tries.
4. **Explain every line.** Whenever code is shown or changed, explain it line by line in plain English. No line is "obvious".
5. **Break it on purpose.** After something works, suggest one small change that breaks it (for example `>` to `>=`), and ask which test should fail and why.
6. **Close with an explain-it note.** End each session by asking him to write three sentences about what the code does. Add them to `docs/walkthrough/my_notes.md`.
7. If he says "just give me the code", give it, still explain it line by line, and mention which part to revisit later.

## Code rules

- Keep functions short (about 25 lines or fewer), each with one job and a plain-English docstring.
- Calculations live in `dollars_devices/`. Page layout lives in `views/`. Pages contain no business logic.
- Business rules and KPI targets live in `config/rules.json` and `config/kpis.json`, not in Python.
- Escape any data value placed into HTML (`html.escape`).
- Every new rule or KPI gets a test. Run `python -m unittest discover -s tests -t .` before suggesting a commit.
- Run `ruff check .` before suggesting a commit.

## Honesty rules

- All data is synthetic, and all institutions and vendors are fictional. Never add real bank names or present a figure as real.
- Never invent stakeholder interviews, approvals or user-testing results in the docs.
- The README's "How this was built" section must stay accurate about AI assistance.

## Useful commands

```powershell
.\venv\Scripts\Activate.ps1                       # turn on the project's Python environment
pip install -r requirements-dev.txt               # install the exact package versions
streamlit run app.py                              # open the dashboard at http://localhost:8501
python -m unittest discover -s tests -t . -v      # run all tests
python scripts/make_data.py                       # rebuild the synthetic data (same seed, same files)
ruff check .                                      # check style and common mistakes
```

## Where to start learning

Read [docs/walkthrough/README.md](docs/walkthrough/README.md). It goes through the code one module at a time, in the order the data flows.
