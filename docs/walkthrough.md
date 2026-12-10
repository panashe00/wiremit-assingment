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


## Web frontend: React and Vite

The web app is a single page for creating transfers and reviewing one customer's transfer history. The layout places a labeled transfer form beside the history on wide screens and stacks the sections on narrow screens. It uses plain CSS and native form controls, keeping the dependencies small.

The web/package.json file pins React, React DOM, Vite, and the React Vite plugin and defines the dev, build, and test commands. package-lock.json makes npm ci repeatable. index.html supplies the page title, responsive viewport, and React mount. vite.config.js enables the React plugin. web/.env.example documents VITE_API_URL without containing a secret.

In src/main.jsx, React mounts the page and its stylesheet. src/App.jsx owns the customer selection and loading state. It loads customers first, then loads recipients and transfer history for the selected customer. Separate AbortControllers stop stale lookup responses from replacing data after the customer changes. A successful create shows the values returned by the API and refreshes history.

src/api.js keeps fetch calls in one place. It uses VITE_API_URL or defaults to the local API. HTTP failures show the API's error message; a failed network request shows a connection message, and a non-JSON error falls back to an HTTP status message. The amount is sent as a string.

src/feePreview.js parses the amount text into BigInt cents. It calculates the percentage fee with integer math and half-up rounding, then applies the USD 2.00 minimum. It formats the amount, fee, and total to two decimals. The form labels this result as an estimate; the server response is shown after creation. src/feePreview.test.js covers the minimum and maximum amounts, USD 66.66, USD 100.50, and invalid formatting. src/api.test.js checks the string request body, API error messages, and network failure using Node's built-in test runner.

src/components/TransferForm.jsx contains the labeled customer, recipient, and amount controls, client-side validation, the fee estimate, and the create button. src/components/TransferList.jsx renders server-ordered history, the status filter, and a cancel button only for PENDING transfers. src/components/StatusBadge.jsx gives each status a distinct color while keeping its text visible. src/styles.css supplies the responsive layout, readable colors, visible focus rings, and compact status and error styles.

Likely interview questions:

1. **Why does the browser use integer cents for its fee estimate?** JavaScript floating-point values can represent decimal fractions approximately; integer cents make the preview's half-up rounding predictable.
2. **Why is the amount sent as a string?** It preserves the user's decimal text until the API parses it as Decimal, avoiding a floating-point conversion in the browser.
3. **Why does the page show an estimate and then a server confirmation?** The local calculation helps the user understand the expected cost, while the API validates and stores the authoritative values.
4. **Why abort requests when the customer changes?** It prevents a slow response for the previous customer from replacing the current customer's recipients or transfers.
5. **Why is there no cancel button on PAID, FAILED, or CANCELLED transfers?** The service only permits cancellation from PENDING; hiding the action keeps the page aligned with that state rule.

## Task 4: API Docker image

`api/Dockerfile` builds the existing FastAPI app on `python:3.12-slim`. It copies and installs the pinned `requirements.txt` before copying the app, so ordinary code edits do not force Docker to reinstall dependencies. `api/.dockerignore` keeps local credentials, virtual environments, caches, and tests out of the build context. The image sets Python's no-bytecode and unbuffered-output flags, runs Uvicorn on `0.0.0.0:8000`, and switches to UID/GID 10001 before starting the server.

Likely interview questions:

1. **Why copy requirements before app code?** Docker can reuse the dependency installation layer when only application files change.
2. **Why run as a non-root user?** The API only needs to listen on its port and read its files, so root privileges add unnecessary risk.
3. **Why use `python:3.12-slim`?** It provides the required Python runtime with a smaller base image than the full distribution.
4. **What does `PYTHONUNBUFFERED=1` do?** It makes logs appear promptly in the container output.

## Task 4: Web Docker image

`web/Dockerfile` uses a Node 22 Alpine stage to install the lockfile's dependencies and build Vite assets. Its `VITE_API_URL` build argument sets the API origin that Vite embeds in those static assets. A second Nginx Alpine stage serves only `dist/`, so Node and npm are not part of the serving image. `web/.dockerignore` excludes local dependency trees, prior builds, credentials, editor files, and Git metadata.

Likely interview questions:

1. **Why is the web image multi-stage?** Only the compiled static files are needed to serve the app; the build tools stay out of the final image.
2. **Why is `VITE_API_URL` a build argument?** Vite resolves environment variables while compiling, so changing the browser API origin requires rebuilding the static assets.
3. **Why does Nginx listen on port 80?** It is the standard HTTP port inside the static serving container; Compose can map it to any chosen host port.
4. **Why copy the lockfile before source files?** Dependency installation can be cached while frontend source changes.

## Task 4: Environment and Compose stack

`.env.example` lists the Compose settings with local placeholders and a reminder to replace the password outside local use. Copy it to the ignored `.env` file before running Compose. `docker-compose.yml` builds the API and web images, starts PostgreSQL 16, and maps the API and Nginx ports to the host. The DB health check uses `pg_isready`; Compose waits for it before starting the API, whose own health check calls `/health`, and waits for the API before starting the web container.

The schema and seed files are read-only mounts under PostgreSQL's initialization directory. PostgreSQL runs them only for a new, empty data volume, so ordinary `docker compose down` preserves rows and `docker compose down -v` deletes the volume so a later `up` reloads the demo data. `queries.sql` is mounted read-only at `/workspace/queries.sql`, away from the initialization directory, so each report can be run manually with `docker compose exec db psql ... -f /workspace/queries.sql`.

The database health check probes TCP on `127.0.0.1`, so it does not report ready while PostgreSQL is running its socket-only initialization server. Published API and web ports bind to host loopback because the demo API has no authentication. In `.env.example`, the browser API URL follows `API_PORT` and the allowed CORS origin follows `WEB_PORT`; override those values when using a non-local hostname.

Likely interview questions:

1. **Why does the API wait for the database health check?** A started database container may not yet accept connections; the check waits for PostgreSQL readiness.
2. **When do the schema and seed SQL files run?** Only when PostgreSQL initializes an empty data directory; deleting the named volume triggers a fresh demo database.
3. **Why is `queries.sql` mounted separately?** It is a report to run when requested, not a script that should run automatically at DB startup.
4. **Why does the web build get its API URL through an argument?** The browser JavaScript is compiled into static files, so the URL has to be included during the image build.

## Task 4: GitHub Actions CI

`.github/workflows/ci.yml` runs on every push and pull request with read-only repository permissions. The `api-tests` job starts a PostgreSQL 16 service container with `pg_isready`, sets CI-only database URLs, loads the existing schema and seed with `psql`, installs pinned API dependencies, and runs pytest against the real service. The `web-build` job installs Node 22.12.0 with npm caching, runs `npm ci` and the existing web tests, then builds the Vite app. These jobs are independent, so each reports its own result.

Likely interview questions:

1. **Why does CI start a PostgreSQL service instead of mocking database calls?** The API tests exercise SQL constraints, transactions, and queries against the real database implementation.
2. **Why load schema and seed before pytest if tests reload them?** It verifies the checked-in SQL files can initialize a fresh CI database; the test fixture then resets data to keep each test deterministic.
3. **Why use fake credentials in the workflow?** They are temporary values for an isolated CI service and do not grant access to any external database.
4. **Why split API and web into separate jobs?** Their checks use different tools and can run independently, which keeps failures easy to identify.
