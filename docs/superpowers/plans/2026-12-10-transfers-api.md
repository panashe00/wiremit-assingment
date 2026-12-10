# Transfers API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement and verify the FastAPI transfers API against real PostgreSQL using psycopg 3 and the existing fee helper.

**Architecture:** Keep environment and connection-pool setup in `db.py`, request/response models in `schemas.py`, parameterized SQL functions in `repository.py`, and routes/error handling in `main.py`. Use synchronous route functions with the psycopg pool, real PostgreSQL integration tests, and an app factory for the unreachable-database test.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, psycopg 3 with pool, pytest, httpx, PostgreSQL.

**Spec:** `docs/superpowers/specs/2026-12-10-api-design.md`

## Global Constraints

- Database: PostgreSQL 16.
- Backend: Python 3.12, FastAPI, psycopg 3 (with a connection pool), plain SQL, no ORM.
- Tests: pytest (+ httpx/TestClient) against a real Postgres database, no DB mocks.
- Amount must be between USD 10 and USD 1,000 inclusive.
- Fee = 3% of the amount, minimum USD 2.00. The customer pays total = amount + fee.
- Transfer status is one of PENDING, PAID, FAILED, CANCELLED. New transfers are PENDING.
- Use `DATABASE_URL` or `POSTGRES_HOST/PORT/USER/PASSWORD/DB`; tests use `TEST_DATABASE_URL`; CORS only allows `WEB_ORIGIN`.
- Never commit credentials, `.env`, virtual environments, caches, or real data.
- Append API assumptions and a walkthrough with 3 to 5 interview questions.

## Review Focus

- Boolean `true` is not a valid amount even though Python treats `bool` as an integer; test it returns 400.
- A JSON numeric amount such as `100.50` must pass through `Decimal(str(value))` and calculate fee 3.02; test the number form, not only a string.
- A decimal string with extra trailing precision such as `"10.000"` must return 400 even though its numeric value is ten; test it.
- Unknown recipient and recipient owned by another customer must produce distinct 400 errors; test both.
- Malformed path IDs, malformed JSON, and SQL-looking status values must return safe 400 responses rather than 422 or SQL execution; test these inputs.

---

### Task 1: Add database pool, app setup, and health endpoint

**Files:**
- Create: `api/app/db.py`
- Create: `api/app/main.py`
- Create: `api/tests/conftest.py`
- Create: `api/tests/test_api.py`

**Interfaces:**
- Consumes: existing `api/app/fees.py`, API dependencies, and the real test database selected by `TEST_DATABASE_URL`.
- Produces: `create_app(database_url: str | None = None, web_origin: str | None = None) -> FastAPI`, pool dependency, HTTP error envelope, and working `GET /health`.

- [ ] **Step 1: Write the failing health and CORS tests**

  Add tests named `test_health_runs_select_one_and_returns_ok`, `test_health_returns_503_when_database_is_unreachable`, and `test_cors_allows_only_the_configured_origin`. Tests use `TestClient` with the app factory; the bad-database test uses a separate app pointed at `127.0.0.1:1`.

- [ ] **Step 2: Run the tests to verify RED**

  Run: `cd api && TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest tests/test_api.py -q`.
  Expected: collection fails because `app.main` does not exist yet.

- [ ] **Step 3: Implement pool configuration and app lifespan**

  In `db.py`, resolve `DATABASE_URL` first, otherwise read the `POSTGRES_*` settings; create a `ConnectionPool` with `open=False`, open it using `open(wait=False)` at startup, expose it through a request dependency, and close it at shutdown. Do not use embedded credentials or a global open connection.

- [ ] **Step 4: Implement health, CORS, and error responses**

  In `main.py`, implement the app factory, CORS for one configured origin, a `RequestValidationError` handler that responds 400 with a clear `{"error": ...}` body, a matching HTTP error envelope, and synchronous `GET /health` that executes `SELECT 1`. Return 503 with a clear error if acquiring a connection or executing the query fails.

- [ ] **Step 5: Add real-Postgres test fixtures and run health tests**

  In `conftest.py`, require `TEST_DATABASE_URL`, reload `db/schema.sql` and `db/seed.sql` before each API test using psycopg, and provide a `TestClient` using `create_app(database_url=TEST_DATABASE_URL)`. Run the three tests above.
  Expected: database health returns 200, bad URL returns 503, configured CORS origin is allowed and a different origin is not.

- [ ] **Step 6: Commit the health foundation**

  ```bash
  git add api/app/db.py api/app/main.py api/tests/conftest.py api/tests/test_api.py
  git commit -m "feat(api): add db pool and health endpoint"
  ```

### Task 2: Validate requests and create transfers

**Files:**
- Create: `api/app/schemas.py`
- Create: `api/app/repository.py`
- Modify: `api/app/main.py`
- Modify: `api/tests/test_api.py`

**Interfaces:**
- Consumes: Task 1's app factory, pool dependency, validation handler, and real-database fixtures.
- Produces: camelCase `TransferCreate` and `TransferResponse` models, repository customer/recipient/create functions, and `POST /transfers`.

- [ ] **Step 1: Write failing transfer-creation tests**

  Add tests named `test_create_transfer_calculates_fee_and_returns_201`, `test_create_transfer_accepts_minimum_and_maximum_amounts`, `test_create_transfer_rejects_invalid_amounts`, `test_create_transfer_rejects_missing_fields_and_wrong_types`, `test_create_transfer_rejects_unknown_customer`, `test_create_transfer_rejects_unknown_recipient`, and `test_create_transfer_rejects_recipient_owned_by_another_customer`.

  Assert 100.00 returns status PENDING, fee `"3.00"`, total `"103.00"`; 10.00 returns `"2.00"` and `"12.00"`; 1000.00 is accepted. Verify 9.99, 1000.01, 0, negative values, `"abc"`, `"NaN"`, `"Infinity"`, `"10.000"`, boolean true, missing fields, wrong ID types, unknown customer, unknown recipient, and recipient/customer mismatch return 400 with a clear message. Send 100.50 as a JSON number and check fee `"3.02"` and total `"103.52"`.

- [ ] **Step 2: Run the POST tests to verify RED**

  Run: `cd api && TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest tests/test_api.py -q`.
  Expected: the existing health tests pass and creation tests fail because `POST /transfers` is not registered.

- [ ] **Step 3: Implement request and response models**

  In `schemas.py`, use strict integer fields aliased as `customerId` and `recipientId`. Parse `amount` from JSON number or string using `Decimal(str(value))`; reject bool, malformed/non-finite values, negative values, more than two fractional places, and values outside inclusive 10.00–1000.00. Define transfer response fields with camelCase aliases, money string fields, and UTC ISO 8601 `createdAt`.

- [ ] **Step 4: Implement parameterized repository functions**

  In `repository.py`, add functions to check customer existence, retrieve a recipient's customer, and insert a transfer with `RETURNING`. Use `%s` parameters for every value and a transaction for the insert. Map the returned row to the response schema. Do not construct SQL from request strings.

- [ ] **Step 5: Implement `POST /transfers` with the fee helper**

  Validate customer, recipient existence, and recipient ownership with distinct 400 errors. Normalize amount to cents, call the existing `calculate_fee`, compute total, insert status PENDING, and return 201. Catch a foreign-key violation from a concurrent change and return a clear 400 response.

- [ ] **Step 6: Run POST tests and commit**

  Run: `cd api && TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest tests/test_api.py -q`.
  Expected: all health and creation tests pass.

  ```bash
  git add api/app/schemas.py api/app/repository.py api/app/main.py api/tests/test_api.py
  git commit -m "feat(api): create transfer endpoint"
  ```

### Task 3: Add transfer reads, cancellation, lists, and UI lookups

**Files:**
- Modify: `api/app/repository.py`
- Modify: `api/app/main.py`
- Modify: `api/tests/test_api.py`

**Interfaces:**
- Consumes: prior tasks' pool, response models, validation handler, and transfer creation functions.
- Produces: the remaining requested GET and PATCH endpoints using the same camelCase response shapes.

- [ ] **Step 1: Write failing read, cancel, and list tests**

  Add tests for transfer get success/unknown/malformed IDs; cancel pending, already-cancelled, paid, and unknown transfers; customer transfer list newest-first; valid and invalid status filters; unknown customer; customer list; and recipient list success/unknown customer. Also test a SQL-looking status string is rejected as 400 without exposing unrelated rows.

- [ ] **Step 2: Run those tests to verify RED**

  Run: `cd api && TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest tests/test_api.py -q`.
  Expected: the creation and health tests pass; newly added routes return 404 until implemented.

- [ ] **Step 3: Implement repository read and list functions**

  Use fixed SQL with `%s` values for ID and status filters. Provide newest-first transfer ordering by `created_at DESC, id DESC`. Use separate fixed queries with and without status rather than formatting status into SQL. Add customer and owned-recipient select functions.

- [ ] **Step 4: Implement the remaining routes**

  Add `GET /transfers/{id}`, atomic `PATCH /transfers/{id}/cancel` using `UPDATE transfers SET status='CANCELLED' WHERE id=%s AND status='PENDING' RETURNING ...`, then lookup to distinguish 404 from 409; `GET /customers/{id}/transfers`; `GET /customers`; and `GET /customers/{id}/recipients`. Normalize a valid status filter case-insensitively. The validation handler maps malformed integer paths to 400.

- [ ] **Step 5: Run API tests and commit**

  Run: `cd api && TEST_DATABASE_URL="$TEST_DATABASE_URL" .venv/bin/pytest tests/test_api.py -q`.
  Expected: all endpoint and error behavior tests pass.

  ```bash
  git add api/app/repository.py api/app/main.py api/tests/test_api.py
  git commit -m "feat(api): add transfer reads and cancellation"
  ```

### Task 4: Document and verify the complete API

**Files:**
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: complete API behavior and real-database test setup.
- Produces: task assumptions, candidate explanation, and live endpoint verification output.

- [ ] **Step 1: Append API assumptions**

  Explain the consistent 400 response for malformed/invalid input, the 400 handling for unknown POST customer/recipient per task requirements, the separate test database selected by `TEST_DATABASE_URL`, the `WEB_ORIGIN` CORS rule, and the UTC/string response formatting choices.

- [ ] **Step 2: Append the candidate walkthrough**

  Explain each new API file, why raw SQL uses parameters, why input validation errors are 400 instead of FastAPI's default 422, how the atomic cancel update avoids races, how statuses map to HTTP codes, and 3 to 5 interview questions with short answers.

- [ ] **Step 3: Run complete tests and live curl checks**

  Run the full suite with `TEST_DATABASE_URL` set to the real test database; start Uvicorn with `DATABASE_URL` pointed at the seeded development database; use curl once for every endpoint, including successful POST, GET, cancel, filters, customer list, and recipient list. Capture and inspect every response. Stop the server, then run `git diff --check` and inspect `git status`.
  Expected: every test passes, all curl calls return the documented status and camelCase response, and no credentials are staged.

- [ ] **Step 4: Commit documentation**

  ```bash
  git add docs/assumptions.md docs/walkthrough.md
  git commit -m "docs: explain API design and status codes"
  ```
