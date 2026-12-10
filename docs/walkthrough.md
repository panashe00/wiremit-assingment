# Candidate walkthrough

This guide is a map of the repository and a short explanation of the decisions that are most likely to come up in a technical discussion.

## File tour

| File or folder | What it does |
|---|---|
| AGENTS.md | Project rules, business constraints, and the required working style for this repository. |
| README.md | Quick start, test instructions, SQL reports, API examples, assumptions, and next steps. |
| .gitignore | Keeps local environment files, virtual environments, caches, build output, editor settings, and OS files out of Git. |
| .env.example | Non-secret local Compose settings, including the host ports and browser API/CORS URLs. Copy it to .env for local use. |
| docker-compose.yml | Starts PostgreSQL, the API, and the web server; mounts initialization SQL and gates startup on health checks. |
| .github/workflows/ci.yml | Defines independent API and web jobs for pushes and pull requests. |
| db/schema.sql | Creates the customer, recipient, and transfer tables, their checks and foreign keys, and the transfer indexes. |
| db/seed.sql | Inserts fake Zimbabwean demo customers, saved recipients, and transfers with relative timestamps and consistent fees. |
| db/queries.sql | Contains the overdue-transfer, current-month totals, and never-sent reports. |
| api/requirements.txt | Pins the FastAPI, Uvicorn, psycopg, Pydantic, pytest, and httpx versions. |
| api/pytest.ini | Makes pytest discover tests and import the app package when run from api/. |
| api/Dockerfile | Builds the API image, reuses the dependency layer, and runs Uvicorn as a non-root user. |
| api/.dockerignore | Keeps local env files, virtualenvs, caches, and test artifacts out of the API build context. |
| api/app/__init__.py | Marks app/ as a Python package. |
| api/app/fees.py | Calculates fees and totals with Decimal, cent quantization, and half-up rounding. |
| api/app/db.py | Reads database configuration and creates/closes the psycopg connection pool. |
| api/app/schemas.py | Validates incoming transfer fields and formats API responses. |
| api/app/repository.py | Holds plain parameterized SQL functions used by the routes. |
| api/app/main.py | Creates the FastAPI app, configures CORS and error handlers, and defines API routes. |
| api/tests/conftest.py | Points integration tests at TEST_DATABASE_URL and resets real PostgreSQL schema and seed data for each test. |
| api/tests/test_fees.py | Tests fee boundaries, rounding, accepted types, totals, and invalid inputs without a database. |
| api/tests/test_api.py | Exercises API routes and database behavior using FastAPI's test client and a real PostgreSQL database. |
| web/package.json and web/package-lock.json | Pin frontend dependencies and define npm run dev, npm test, and npm run build. |
| web/index.html and web/vite.config.js | Provide the page shell and configure Vite's React plugin. |
| web/src/main.jsx | Mounts the React app and its styles. |
| web/src/App.jsx | Loads customers, recipients, and transfer history, and coordinates form and list state. |
| web/src/api.js | Wraps fetch calls and converts HTTP and network failures into readable errors. |
| web/src/api.test.js | Tests request serialization and API/network error handling with Node's built-in test runner. |
| web/src/feePreview.js | Computes the fee estimate using integer cents and BigInt. |
| web/src/feePreview.test.js | Tests fee estimate boundaries, half-up rounding, and invalid input. |
| web/src/components/TransferForm.jsx | Renders labeled customer, recipient, and amount controls and submits transfers. |
| web/src/components/TransferList.jsx | Shows the selected customer's history, status filter, and cancel controls for PENDING rows. |
| web/src/components/StatusBadge.jsx | Renders a readable, color-coded transfer status. |
| web/src/styles.css | Defines responsive layout, colors, visible focus styles, and status/error presentation. |
| web/Dockerfile | Builds Vite assets in Node, then serves only the static output with Nginx. |
| web/.dockerignore | Excludes local environment files, node_modules, dist, and editor/OS artifacts from the build. |
| web/.env.example | Documents the Vite API URL used by a local web development server. |
| docs/assumptions.md | Running record of the assumptions and interpretations made during the tasks. |
| docs/walkthrough.md | This study guide for the candidate. |
| docs/superpowers/specs/2026-12-10-api-design.md and 2026-12-10-database-design.md | Record the agreed API contract and database design. |
| docs/superpowers/specs/2026-12-10-fee-calculation-design.md and 2026-12-10-web-design.md | Record the fee rules and the one-page frontend design. |
| docs/superpowers/specs/2026-12-10-run-it-anywhere-design.md | Records the Docker, Compose, and CI design. |
| docs/superpowers/plans/2026-12-10-database.md and 2026-12-10-fee-calculation.md | Record the database and fee implementation steps. |
| docs/superpowers/plans/2026-12-10-transfers-api.md and 2026-12-10-transfer-web-ui.md | Record the API and web implementation steps. |
| docs/superpowers/plans/2026-12-10-run-it-anywhere.md | Records the Docker, Compose, CI, and final verification steps. |
| db/.gitkeep and .github/workflows/.gitkeep | Empty scaffold files; they have no runtime behavior. The folders now also contain real files. |

## Key decisions

### NUMERIC versus float

PostgreSQL NUMERIC(12,2) stores decimal money values to cents exactly. Binary floating-point cannot exactly represent many decimal fractions, so it is a poor fit for stored money and equality constraints such as total = amount + fee.

### Decimal and ROUND_HALF_UP

The Python fee function converts accepted inputs to Decimal, multiplies by Decimal("0.03"), and quantizes to Decimal("0.01") with ROUND_HALF_UP. The minimum fee is Decimal("2.00"). The original function had four bugs: 0.3 calculates 30%, not 3%; fee == 2 compares instead of assigning, so the minimum never applies; round(fee) discards cents and Python rounds exact halves to the nearest even whole number; floats can introduce binary approximation into money calculations. The fee helper uses Decimal, and float inputs are converted through Decimal(str(value)).

The fee helper does not enforce the USD 10.00–1,000.00 transfer range. The API owns request validation; this keeps amount policy separate from fee arithmetic.

### Composite foreign key

A transfer has both customer_id and recipient_id. Its composite foreign key references recipients(id, customer_id), so PostgreSQL itself rejects a transfer that pairs a customer with somebody else's recipient. The ordinary customer foreign key still ensures the sender exists.

### Indexes

The customer/created_at DESC index helps list a customer's transfers newest first. The partial index on created_at where status is PENDING contains only pending transfers, which is useful for finding old pending rows without indexing every other status.

### Atomic cancel

Cancellation uses one conditional UPDATE with WHERE status = 'PENDING' and RETURNING. PostgreSQL performs the check and state change together, avoiding a race where two requests both read PENDING before either writes. If no row is returned, a lookup distinguishes a missing transfer (404) from a transfer in another state (409).

### 400 versus 422

FastAPI normally returns 422 for request validation. The API overrides that handler and uses 400 for malformed or invalid client input to match the brief. It uses 404 when the requested resource is absent and 409 when the resource exists but cannot be cancelled in its current state.

### Health checks and startup

The PostgreSQL check uses pg_isready over TCP on 127.0.0.1. During initialization the image can run a temporary socket-only server, so a socket check alone could report ready too early. Compose starts the API only after the database reports healthy; the API's own health check calls /health, which runs SELECT 1. The web service waits for the API health check.

### Non-root API image

The API container uses UID/GID 10001. The service needs to read its code and listen on port 8000, not administer the container, so it does not need root privileges. Installing requirements before copying app code lets Docker reuse the dependency layer after source-only changes.

### Real PostgreSQL in tests

The API tests connect to TEST_DATABASE_URL and run the real schema, constraints, SQL, and psycopg behavior. Each test reloads the schema and seed, so the database must be a separate disposable database. Mocks would not prove that PostgreSQL constraints or queries behave as intended.

## Likely interview questions with short answers

1. **What was wrong with the original fee function?** It used 0.3 (30%), compared with fee == 2 instead of assigning the minimum, rounded to whole dollars with ties-to-even, and used floats for money. Decimal with ROUND_HALF_UP fixes the arithmetic and precision problems.
2. **Why is the fee minimum USD 2.00?** The rule is max(3% of amount, USD 2.00); the minimum applies until the rounded percentage fee becomes larger.
3. **Why use NUMERIC(12,2) in PostgreSQL?** It stores exact decimal cents, so database checks and totals do not depend on binary floating-point approximations.
4. **Why use Decimal in Python?** Decimal performs money arithmetic in decimal values rather than binary approximations.
5. **What does ROUND_HALF_UP do?** It rounds a half cent upward; for USD 100.50, the raw fee is USD 3.015 and the stored fee is USD 3.02.
6. **Why not enforce the amount range in calculate_fee?** The helper owns fee arithmetic; request range validation belongs at the API boundary and is also enforced by the database.
7. **How does the database enforce recipient ownership?** A transfer references the pair (recipient_id, customer_id), which must match one recipient row.
8. **Why have both a partial index and a customer history index?** They serve different access patterns: overdue PENDING searches and newest-first per-customer history.
9. **Why does the API return 400 instead of 422?** The brief asks all malformed/invalid input to use 400, so the validation handler converts FastAPI's default response.
10. **Why use parameterized SQL?** It keeps request values separate from SQL syntax, preventing injection and making the queries easier to review.
11. **Why is cancel one UPDATE?** The PENDING check and status change happen atomically in PostgreSQL, so concurrent cancel requests cannot both win.
12. **Why distinguish 404 and 409 on cancel?** 404 means the transfer does not exist; 409 means it exists but is in a state that cannot be cancelled.
13. **What does /health actually check?** It runs SELECT 1 using the connection pool and returns 503 if PostgreSQL cannot be reached.
14. **Why gate startup on health checks?** Container start order does not prove the dependency is ready to accept useful requests.
15. **Why run the API container as non-root?** The app does not need administrative permissions; reducing privileges limits damage if the process is compromised.
16. **Why do tests need a real PostgreSQL instance?** They verify the real SQL, foreign keys, checks, and database failures, rather than only mocked behavior.
17. **Why does the web fee display say estimate?** The browser helps users understand the cost, while the API's returned fee and total are authoritative.
18. **Why does CI have a Postgres service container?** API integration tests need a fresh real database and should not depend on a developer's database or external secrets.

## 10-minute demo script

### Minutes 0–2: Start from a clean database

From the repository root, follow the README quick start:

~~~sh
cp .env.example .env
docker compose down -v
docker compose up --build -d
~~~

Wait until the database and API are healthy:

~~~sh
docker compose ps
curl -i http://localhost:8000/health
~~~

Open http://localhost:5173 and select Tariro Moyo. Select Nyasha Moyo, enter 100.00, and note the fee estimate and total before submitting.

### Minutes 2–5: Create and inspect a transfer

Click Create transfer. The page should show the returned server values: fee 3.00, total 103.00, and PENDING status. The transfer should appear at the top of history.

To show the same API behavior in a terminal, run the create command in the README API reference and use its returned ID for the GET example.

### Minutes 5–7: Invalid amount and cancellation

Try 9.99 in the form. The page should show the API's validation message. Replace it with 100.00, create another pending transfer, and click Cancel on that row. The refreshed history should show CANCELLED and remove the cancel button.

To demonstrate the conflict response, repeat the PATCH cancel command for that same ID; the API returns 409 because the transfer is no longer PENDING.

### Minutes 7–9: Show all three SQL reports

Run the README query command:

~~~sh
docker compose exec -T db sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /workspace/queries.sql'
~~~

Explain that (a) finds pending transfers older than an hour, (b) totals current-month amount and fees while excluding failed and cancelled transfers, and (c) finds customers with no transfers. New demo transfers can change those rows, but the relative-time filters remain meaningful.

### Minute 9–10: Explain a decision and a next improvement

A decision I am proud of is enforcing recipient ownership with a composite foreign key, so correctness does not rely only on an API check. With more time I would add idempotency keys to transfer creation so a client retry cannot create duplicates.
