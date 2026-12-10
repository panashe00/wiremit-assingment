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

## Task 1: PostgreSQL schema, sample data, and queries

`db/schema.sql` creates `customers`, `recipients`, and `transfers`. It can be run again because it drops transfer and recipient tables before their parent tables, then recreates them. All primary keys are `BIGINT` identities. Money uses `NUMERIC(12,2)`, which stores decimal cents exactly; a binary float can approximate values such as 0.10 and can make equality checks unreliable. Named checks enforce the amount range, minimum fee, total calculation, and four allowed statuses.

Each recipient has a unique `(id, customer_id)` pair. A transfer has a direct customer foreign key and a composite foreign key to `(recipient_id, customer_id)`. That composite reference makes PostgreSQL reject a transfer if its recipient belongs to a different customer. The customer/created-time index supports customer history in newest-first order. The partial pending-created-time index stores only PENDING transfers and supports query (a)'s status and age filters.

`db/seed.sql` adds four fake customers with generic Zimbabwean names and `example.com` emails, five saved recipients, and twelve transfers. The fees are calculated at 3% with a USD 2.00 minimum, rounded to cents; each total equals amount plus fee. Relative timestamps keep overdue and recent pending examples available, and a timestamp at the current month's start ensures query (b) has current-month data even near a month boundary. Earlier-month rows demonstrate the date filter. The seed advances each identity sequence past its explicit example IDs.

`db/queries.sql` contains three labeled reports:

- **(a)** Finds PENDING transfers older than one hour and shows customer and recipient names with the money values and timestamp. It can use `idx_transfers_pending_created_at`.
- **(b)** Sums transfer amounts and fees per customer for the current month. It includes pending and paid transfers, excludes failed and cancelled transfers, and sorts by amount sent from highest to lowest.
- **(c)** Uses `NOT EXISTS` to find customers with no transfers; the example returns Farai Chikore.

Likely interview questions:

1. **Why use `NUMERIC(12,2)` instead of float for money?** Numeric keeps cents exact, so the fee and total checks compare decimal values reliably.
2. **Why is the recipient foreign key composite?** It checks both recipient ID and customer ID together, preventing one customer from transferring to another customer's saved recipient.
3. **What does the partial index do?** It indexes creation times only for PENDING transfers, which keeps query (a)'s overdue search focused on rows it can return.
4. **Why use `NOT EXISTS` for customers with no transfers?** It directly checks for the absence of a matching transfer and returns each customer at most once.
5. **Why do monthly totals include pending transfers?** The task excludes only FAILED and CANCELLED statuses, so pending and paid transfers count under that stated assumption.

## Task 3: FastAPI transfers API

`api/app/db.py` builds a psycopg 3 connection pool from `DATABASE_URL`, or from the `POSTGRES_*` environment variables when a URL is not supplied. The FastAPI lifespan opens the pool at startup and closes it at shutdown. There are no credentials embedded in the source. `api/tests/conftest.py` points tests at `TEST_DATABASE_URL`, then reloads the real schema and seed before each test; it uses a separate database because those SQL files deliberately recreate tables.

`api/app/schemas.py` defines the POST request shape and transfer response shape. IDs must be integers. Amounts may be JSON numbers or numeric strings; they are converted with `Decimal(str(value))`, must be finite, use at most two decimal places, and stay in the USD 10.00–1,000.00 range. The fee helper remains responsible for fee arithmetic. Transfer money is rendered as a two-decimal string, and timestamps are converted to UTC ISO 8601 with a `Z` suffix.

`api/app/repository.py` contains the SQL. Every user-supplied value is sent separately as a psycopg `%s` parameter, so an ID or status string is never pasted into SQL. Separate fixed queries handle status-filtered and unfiltered lists. Inserts and state changes use PostgreSQL `RETURNING` so the API returns the row PostgreSQL actually stored.

`api/app/main.py` owns the app factory, CORS, validation/error handlers, and routes. The validation handler changes FastAPI's default 422 response to 400 so malformed JSON, missing fields, wrong types, and invalid amounts share the requested client-error behavior. POST also returns 400 for an unknown customer, unknown recipient, or a recipient belonging to another customer. Reads return 404 for missing rows; cancellation returns 409 when a row exists but is no longer PENDING; `/health` returns 503 when its database check fails.

Cancellation runs one conditional statement: `UPDATE transfers SET status='CANCELLED' WHERE id=%s AND status='PENDING' RETURNING ...`. PostgreSQL checks and changes the state in that one operation, so two requests cannot both cancel the same pending transfer. If the update finds no row, a follow-up lookup distinguishes a missing transfer (404) from an existing transfer in another status (409).

`api/tests/test_api.py` uses FastAPI's test client and a real PostgreSQL database. It covers successful and invalid transfers, decimal parsing, each route, error codes, status filtering, list ordering, cancellation, and database unavailability. The `WEB_ORIGIN` setting enables CORS for one origin; with it unset, the API does not allow cross-origin browser requests.

Likely interview questions:

1. **Why does the API return 400 instead of FastAPI's default 422?** The task requires malformed and invalid client input to use 400, and the shared handler gives those errors a readable, consistent body.
2. **Why use SQL parameters instead of building query strings?** Parameters keep values separate from SQL syntax, prevent injection, and let PostgreSQL handle the correct data types.
3. **Why is cancellation a conditional `UPDATE`?** It makes the PENDING check and state change atomic, which prevents a race between concurrent cancel requests.
4. **Why does a missing transfer return 404 but an already-paid cancellation return 409?** The first means the resource does not exist; the second means it exists but cannot perform the requested state change.
5. **Why keep a separate test database?** Each API test reloads schema and seed data, so isolation prevents the test fixture from resetting the demo database.
