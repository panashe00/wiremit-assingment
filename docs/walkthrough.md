# Candidate walkthrough

This file explains the repository as it is built, in plain English.

This task adds the initial folders, ignore rules, and documentation placeholders. `.gitignore` keeps local secrets, generated files, editor settings, and operating-system files out of commits; its exact `/.env` entry leaves `.env.example` available to commit. `.gitkeep` files preserve required folders until real files are added. `README.md` provides the requested sections for future setup and service documentation. `docs/assumptions.md` tracks decisions made during the practical, and this file will grow into the candidate's explanation guide.

Likely interview questions:

1. **Why use `.gitkeep`?** Git does not track empty folders, so the marker keeps the requested folder structure visible.
2. **Why ignore `.env`?** It commonly contains local credentials; `.env.example` can safely document required variable names without real secrets.
3. **Why is there no application code yet?** This scaffold task explicitly asks for structure and starter documentation only.

## Task 2: Decimal fee calculation and Python setup

`api/requirements.txt` pins FastAPI, Uvicorn, psycopg, Pydantic, pytest, and httpx so installs use known versions. `api/pytest.ini` makes pytest discover tests and import `app` when run from `api/`. `api/app/__init__.py` marks `app` as a Python package.

`api/app/fees.py` converts Decimal, integer, string, or float inputs to a finite `Decimal`. Floats go through `Decimal(str(value))`; booleans, unsupported values, malformed strings, NaN, and infinities raise `ValueError`. `calculate_fee` multiplies by `Decimal("0.03")`, rounds to cents with `ROUND_HALF_UP`, and applies the USD 2.00 minimum. `calculate_total` returns the amount, fee, and total as two-place Decimal values. The helper only does fee arithmetic; the API will check that a transfer amount is between USD 10 and USD 1,000.

`api/tests/test_fees.py` covers the stated fee examples, the minimum fee boundary, half-up rounding, accepted and rejected inputs, totals, and two-decimal-place results. Its tests do not need a database.

The original function had four separate problems:

- `amount * 0.3` calculates 30%, while `0.03` is 3%.
- `fee == 2` compares `fee` to 2 and does not assign the minimum fee.
- `round(fee)` removes cents; Python also rounds exact halves to the nearest even whole number. Quantizing a `Decimal` to `0.01` with `ROUND_HALF_UP` keeps cents and rounds a half cent up.
- Floats store many decimal fractions approximately in binary. `Decimal` keeps the fee calculation in decimal arithmetic, and converting a float through its string avoids copying its binary approximation.

Likely interview questions:

1. **Why use `Decimal` for money?** It represents decimal amounts predictably, so fees do not inherit binary floating-point approximation.
2. **Why use `ROUND_HALF_UP`?** It makes a half-cent round up in the usual way; for example, 3% of USD 100.50 is USD 3.015, which becomes USD 3.02.
3. **Where does the percentage exceed the USD 2.00 minimum?** At amounts above USD 66.666…, so USD 66.67 is the first cent amount above the raw crossover; cent rounding still leaves its fee at USD 2.00. The first cent amount whose rounded percentage fee is above USD 2.00 is USD 66.84.
4. **Why does the fee helper not check the USD 10–1,000 limit?** That is API input validation; keeping it out of the fee helper makes the helper responsible only for fee math.

The fee helper also converts Decimal arithmetic overflow into a clear `ValueError` when an extreme finite input cannot be represented to cents. This keeps callers from receiving a low-level Decimal exception.
