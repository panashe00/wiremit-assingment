# Fee Calculation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Set up a minimal Python project in `api/` and calculate transfer fees accurately with `Decimal`.

**Architecture:** Keep fee calculations in a small dependency-free `app.fees` module. Normalize and validate the input once, calculate the fee with decimal arithmetic and half-up cent rounding, and return the normalized amount, fee, and total. Pytest tests exercise this public behavior directly.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, psycopg 3, Pydantic, pytest, httpx.

**Spec:** `docs/superpowers/specs/2026-12-10-fee-calculation-design.md`

## Global Constraints

- Amount must be between USD 10 and USD 1,000 inclusive.
- Fee = 3% of the amount, minimum USD 2.00.
- Keep the backend on Python 3.12, FastAPI, psycopg 3, plain SQL, and no ORM.
- Pin project dependencies and keep them minimal.
- Input range validation belongs to the API; the fee helper does fee arithmetic only.
- Never commit `.env`, virtual environments, Python caches, or real data.
- Append assumptions and a candidate walkthrough with 3 to 5 interview questions after this task.

## Review Focus

- Boolean values are Python integers but must be rejected as invalid money input; test `True` raises `ValueError`.
- Unsupported object types must fail clearly; test `None` raises `ValueError`.
- Malformed and blank strings must fail; test `"not-money"` and `""` raise `ValueError`.
- Decimal NaN and infinities must fail; test `Decimal("NaN")`, `Decimal("Infinity")`, and `Decimal("-Infinity")` raise `ValueError`.
- Float NaN and infinities must fail after float normalization; test `float("nan")` and `float("inf")` raise `ValueError`.

---

### Task 1: Set up the Python test project

**Files:**
- Create: `api/requirements.txt`
- Create: `api/pytest.ini`
- Create: `api/app/__init__.py`
- Remove: `api/app/.gitkeep`
- Remove: `api/tests/.gitkeep`

**Interfaces:**
- Consumes: repository scaffold and the Python 3.12 project constraint.
- Produces: installable project requirements, `app` import package, and pytest discovery from `api/`.

- [ ] **Step 1: Pin the required direct dependencies**

  Add exact versions for `fastapi`, `uvicorn[standard]`, `psycopg[binary,pool]`, `pydantic`, `pytest`, and `httpx`. Keep only these requested direct dependencies.

- [ ] **Step 2: Configure pytest from the API directory**

  Add `api/pytest.ini` with test discovery rooted at `tests` and Python imports rooted at the `api/` directory.

- [ ] **Step 3: Make `app` a package**

  Add a short `api/app/__init__.py` and remove the now-unneeded `.gitkeep` markers from `api/app/` and `api/tests/`.

- [ ] **Step 4: Create and populate the ignored virtual environment**

  Run from repository root: `python3.12 -m venv api/.venv` then `api/.venv/bin/python -m pip install -r api/requirements.txt`.

- [ ] **Step 5: Verify the setup**

  Run: `api/.venv/bin/python --version` and `cd api && .venv/bin/pytest --version`.
  Expected: Python 3.12 and a pytest version are printed; `api/.venv/` remains ignored.

- [ ] **Step 6: Commit the project setup**

  ```bash
  git add api/requirements.txt api/pytest.ini api/app/__init__.py api/app/.gitkeep api/tests/.gitkeep
  git commit -m "chore(api): set up Python test project"
  ```

### Task 2: Implement and test decimal fee calculations

**Files:**
- Create: `api/app/fees.py`
- Create: `api/tests/test_fees.py`

**Interfaces:**
- Consumes: Task 1's `app` package and pytest project.
- Produces: `calculate_fee(amount) -> Decimal` and `calculate_total(amount) -> tuple[Decimal, Decimal, Decimal]`, ordered amount, fee, total.

- [ ] **Step 1: Write fee and input tests before implementation**

  Add `test_fees.py` with these assertions:

  ```python
  @pytest.mark.parametrize(
      ("amount", "expected_fee"),
      [
          ("10.00", "2.00"),
          ("50.00", "2.00"),
          ("66.66", "2.00"),
          ("66.67", "2.00"),
          ("100.00", "3.00"),
          ("100.50", "3.02"),
          ("1000.00", "30.00"),
      ],
  )
  def test_calculate_fee(amount, expected_fee): ...
  ```

  Also test that `Decimal("100.50")`, `100`, `"100.00"`, and `100.5` are accepted; float input follows `Decimal(str(value))`; every result exponent is `-2`; `calculate_total("100.50")` returns `(Decimal("100.50"), Decimal("3.02"), Decimal("103.52"))`; booleans, `None`, malformed strings, and non-finite Decimal/float values raise `ValueError`. The percentage is equal to the minimum at 66.66 and first exceeds it at 66.67 before cent quantization.

- [ ] **Step 2: Run the tests and confirm the missing-module failure**

  Run: `cd api && .venv/bin/pytest tests/test_fees.py -q`.
  Expected: collection fails because `app.fees` has not been implemented yet.

- [ ] **Step 3: Implement the fee module**

  In `api/app/fees.py`, normalize accepted types to `Decimal` (use `Decimal(str(value))` for floats); reject booleans, unsupported types, conversion errors, and non-finite values with `ValueError`. Compute `amount * Decimal("0.03")`, quantize with `Decimal("0.01")` and `ROUND_HALF_UP`, then return the greater of that result and `Decimal("2.00")`. `calculate_total` returns the normalized amount quantized to cents, the fee, and their sum quantized to cents. Add comments explaining each bug in the supplied function and clarifying that amount range validation belongs to the API.

- [ ] **Step 4: Run the focused and complete test suite**

  Run: `cd api && .venv/bin/pytest tests/test_fees.py -q`, then `cd api && .venv/bin/pytest`.
  Expected: all fee tests pass with no database required.

- [ ] **Step 5: Commit the fee implementation and tests**

  ```bash
  git add api/app/fees.py api/tests/test_fees.py
  git commit -m "fix(fees): calculate fees with Decimal"
  ```

### Task 3: Document the fee task

**Files:**
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: Task 2's fee behavior and Python setup.
- Produces: a plain-English explanation of decisions, files, and interview answers.

- [ ] **Step 1: Append task assumptions**

  Add one line stating floats are accepted via `Decimal(str(value))`, because the task allows conversion and this avoids directly converting their binary representation; add one line clarifying amount range validation belongs to the API, because the helper is fee math only.

- [ ] **Step 2: Append the candidate explanation and interview questions**

  Explain each new Python file and why it exists. Explicitly describe the four bugs: 0.3 instead of 0.03, `fee == 2` comparison instead of assignment, whole-number rounding and ties-to-even behavior, and unsafe float arithmetic. Include 3 to 5 questions with concise answers about Decimal, half-up rounding, the minimum fee crossover, and API range validation.

- [ ] **Step 3: Run final checks**

  Run: `cd api && .venv/bin/pytest`, `git diff --check`, and `git status --short`.
  Expected: tests pass, no whitespace errors, and no virtualenv or cache is staged.

- [ ] **Step 4: Commit the documentation**

  ```bash
  git add docs/assumptions.md docs/walkthrough.md
  git commit -m "docs: explain fee calculation decisions"
  ```
