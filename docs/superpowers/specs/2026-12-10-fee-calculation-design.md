# Task 2: Fee calculation and Python project setup

## Goal

Correct the transfer fee calculation using decimal arithmetic and establish a minimal, testable Python project under `api/`. The implementation must stay small and easy for the candidate to explain.

## Scope

- Add a pinned `api/requirements.txt` for FastAPI, Uvicorn with standard extras, psycopg with binary and pool extras, Pydantic, pytest, and httpx.
- Add pytest configuration, make `api/app/` a Python package, and create an ignored local virtual environment with the dependencies installed.
- Add `api/app/fees.py` and `api/tests/test_fees.py`.
- Append this task's assumptions and candidate explanation to `docs/assumptions.md` and `docs/walkthrough.md`.
- Do not add API endpoints, database code, or other application features in this task.

## Fee calculation behavior

- Accept `Decimal`, `int`, `str`, and `float` inputs. Convert floats using `Decimal(str(value))` to avoid importing their binary approximation into the money calculation.
- Reject booleans, non-numeric inputs, malformed numeric strings, NaN, and positive or negative infinity with a clear `ValueError`.
- Calculate 3% (`Decimal("0.03")`) of the amount, quantize to cents with `ROUND_HALF_UP`, and apply a minimum fee of `Decimal("2.00")`.
- `calculate_total(amount)` returns `(amount, fee, total)` as `Decimal` values quantized to two decimal places.
- The helper performs fee arithmetic only. The USD 10–1,000 transaction amount range is API validation and is out of scope here.

## Tests

Use direct unit tests without database mocks. Cover the specified fee values (10, 50, 66.67, 100, 1000), 66.66, half-up rounding at 100.50, the minimum-fee crossover at 66.67, all accepted input types, invalid and non-finite values, total calculation, and two-decimal results. Run pytest from `api/` using the configured test command.

## Documentation

The walkthrough will explain the four defects in the supplied function: using 0.3 instead of 0.03; comparing with `==` instead of assigning the minimum; rounding to a whole dollar (including Python's ties-to-even behavior); and using floats for money. It will also explain the created files and include three to five likely interview questions with short answers.
