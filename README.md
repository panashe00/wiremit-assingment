# Wiremit transfers service

## Overview

This repository contains a small USD transfers service. Customers can send money to their saved recipients, review transfer history, and cancel transfers that are still pending. The service calculates a 3% fee with a USD 2.00 minimum; transfer amounts must be between USD 10.00 and USD 1,000.00.

## Tech stack

- PostgreSQL 16 with plain SQL and database constraints
- Python 3.12, FastAPI, psycopg 3, and a connection pool
- pytest and httpx against a real PostgreSQL database
- React and Vite, with Node's built-in test runner
- Docker Compose and GitHub Actions

## Quick start

After cloning the repository, run these commands from its root:

~~~sh
cp .env.example .env
docker compose up --build
~~~

The sample environment is for local development. The API and web ports bind to loopback by default.

- Web app: http://localhost:5173
- API: http://localhost:8000
- Interactive API documentation: http://localhost:8000/docs
- Health check: http://localhost:8000/health

The database schema and seed data load automatically when PostgreSQL creates a new data volume. To stop the services and delete the volume so the next start reloads the sample data, run:

~~~sh
docker compose down -v
~~~

## Running the tests

### API integration tests

The pytest fixtures recreate the schema and seed before each test, so point them only at a disposable test database. This command starts PostgreSQL 16 in Docker and runs pytest locally with Python 3.12:

~~~sh
docker run --rm -d --name wiremit-test-postgres \
  -e POSTGRES_USER=wiremit_test \
  -e POSTGRES_PASSWORD=local_test_only \
  -e POSTGRES_DB=wiremit_test \
  -p 5434:5432 postgres:16

until docker exec wiremit-test-postgres pg_isready -U wiremit_test -d wiremit_test; do sleep 1; done

export TEST_DATABASE_URL=postgresql://wiremit_test:local_test_only@localhost:5434/wiremit_test
export DATABASE_URL="$TEST_DATABASE_URL"

python3.12 -m venv api/.venv
. api/.venv/bin/activate
python -m pip install -r api/requirements.txt
cd api
pytest
~~~

When pytest finishes, stop the disposable database with:

~~~sh
docker stop wiremit-test-postgres
~~~

The API tests use the real database and reload the schema and sample data for isolation. They will drop and recreate the project tables in the database named by TEST_DATABASE_URL; never point it at a database containing data you need.

### Web tests and build

Run the web checks locally with Node 22.12.0 or newer:

~~~sh
cd web
npm ci
npm test
npm run build
~~~

The GitHub Actions workflow also runs the API tests against a PostgreSQL 16 service container and runs these web checks. Hosted GitHub Actions has not been exercised from this repository because no push was made.

## The SQL queries

The three reports are in db/queries.sql. With the Compose stack running, execute them with:

~~~sh
docker compose exec -T db sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /workspace/queries.sql'
~~~

- (a) Lists PENDING transfers older than one hour with the customer and recipient names.
- (b) Totals current-month amounts and fees per customer, excluding FAILED and CANCELLED transfers; PENDING transfers count.
- (c) Lists customers who have never sent a transfer, using NOT EXISTS.

## API reference

API errors use a JSON object with an error field. Transfer amounts, fees, and totals are returned as strings with two decimal places; timestamps are UTC ISO 8601 strings.

| Method and path | Success | Other responses |
|---|---|---|
| GET /health | 200 | 503 when the database is unavailable |
| POST /transfers | 201 | 400 for malformed or invalid input, unknown customer or recipient, or recipient ownership mismatch |
| GET /transfers/{id} | 200 | 400 for a malformed ID; 404 when missing |
| PATCH /transfers/{id}/cancel | 200 | 400 for a malformed ID; 404 when missing; 409 unless the transfer is PENDING |
| GET /customers/{id}/transfers | 200 | 400 for a malformed ID or invalid status; 404 when the customer is missing |
| GET /customers | 200 | — |
| GET /customers/{id}/recipients | 200 | 400 for a malformed ID; 404 when the customer is missing |

The final two endpoints support the web page. POST expects customerId, recipientId, and amount. The amount can be a JSON number or a numeric string. The API rejects values outside USD 10.00–1,000.00, non-finite values, and amounts with more than two decimal places.

Create a transfer for seeded customer 1 and recipient 1:

~~~sh
API=http://localhost:8000
TRANSFER_ID=$(curl -fsS -X POST "$API/transfers" \
  -H 'Content-Type: application/json' \
  -d '{"customerId":1,"recipientId":1,"amount":"100.00"}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["id"])')
echo "Created transfer $TRANSFER_ID"
~~~

For a fresh database this returns 201 with status PENDING, amount 100.00, fee 3.00, and total 103.00. The command saves the returned ID for the following examples.

An invalid amount returns 400 with a readable message:

~~~sh
curl -i -X POST "$API/transfers" \
  -H 'Content-Type: application/json' \
  -d '{"customerId":1,"recipientId":1,"amount":"9.99"}'
~~~

Expected response body:

~~~json
{"error":"Invalid amount: Value error, amount must be between 10.00 and 1000.00"}
~~~

Read the created transfer, cancel it, and repeat the cancellation to see the 409 response:

~~~sh
curl -i "$API/transfers/$TRANSFER_ID"
curl -i -X PATCH "$API/transfers/$TRANSFER_ID/cancel"
curl -i -X PATCH "$API/transfers/$TRANSFER_ID/cancel"
~~~

List customer 1's pending transfers:

~~~sh
curl -i "$API/customers/1/transfers?status=PENDING"
~~~

## Where I focused and why

I focused on the Python and PostgreSQL backend and the data layer because those are my strongest areas. I put time into database constraints, the composite foreign key that enforces recipient ownership, atomic cancellation, and Decimal-based money handling. I also built a simple React page so the service can be used and demonstrated end to end.

## Assumptions

- Money is USD. PostgreSQL NUMERIC(12,2) and Python Decimal preserve decimal cents; floats are not used for stored money.
- Fees are 3% with a USD 2.00 minimum. ROUND_HALF_UP rounds half cents upward; the fee helper accepts Decimal, integer, string, and float inputs, converting floats through their string representation. Booleans and non-finite values are rejected. calculate_total also rounds the amount, fee, and total to cents.
- Fee calculation handles the arithmetic only. The API validates the inclusive USD 10.00–1,000.00 range, cent precision, and request shape; the database repeats the amount, minimum-fee, total, and status checks as a final guard.
- A transfer starts as PENDING. The database stores statuses as text restricted by a CHECK constraint. Only PENDING transfers can be cancelled; the database performs the state change in one conditional UPDATE.
- Recipient ownership is enforced by a composite foreign key on recipient ID and customer ID, in addition to the direct customer reference.
- Customer email addresses are unique. Seed records use fake Zimbabwean names and example.com email addresses; the seed has four customers, five recipients, and twelve transfers, and one customer has never sent a transfer. Explicit seed IDs make examples stable, then each identity sequence is advanced to avoid collisions.
- Seed timestamps are relative to now. A paid transfer is placed at the beginning of the current month so the monthly report has data; prior-month rows demonstrate the date boundary.
- The monthly report counts PENDING and PAID transfers and excludes FAILED and CANCELLED ones, because the query brief only excluded the latter two statuses. Results sort by total amount.
- The overdue-transfer report filters PENDING rows older than one hour. The partial status/created-time index supports this query; a separate customer/created-time index supports newest-first history.
- API validation errors and invalid POST business inputs return 400; missing resources return 404; attempting an invalid cancellation state returns 409; a failed database health check returns 503. Error responses use an error field. POST unknown-customer, unknown-recipient, and recipient-ownership errors are all 400 responses.
- Transfer money is serialized as two-place strings and timestamps as UTC ISO 8601 ending in Z. Requests accept JSON numbers or strings, but reject booleans, non-finite values, and precision beyond cents.
- API SQL is parameterized plain SQL. CORS allows only the configured WEB_ORIGIN; when it is unset, cross-origin requests are not allowed.
- The fee helper does not apply the API amount range. Decimal values too large to quantize safely raise ValueError. The helper returns amount, fee, and total quantized to cents.
- Tests use a separate TEST_DATABASE_URL and real PostgreSQL. Fixtures recreate schema and seed data for each test, so they must not target a database whose data should be retained.
- The web page starts with no customer selected. It loads that customer's saved recipients and transfer history. Because history returns recipient IDs, recipient names are resolved from the selected customer's existing recipient list. The API owns newest-first ordering; the page only sends a status filter when selected and shows a cancel action only on PENDING rows.
- The web amount is parsed strictly as decimal text and sent as a string. Whitespace, signs, exponent notation, excess decimals, and values outside the valid range are rejected by the browser. The estimate uses integer cents and BigInt; it is labeled an estimate, while success displays server values. Request failures show the API message when available or a connection error otherwise.
- Vite embeds VITE_API_URL at build time. Its default is localhost:8000. Compose defaults to API port 8000 and web port 5173, binds both to host loopback, and derives the browser API URL and CORS origin from those ports. The API CORS setting allows only the configured origin and is disabled when unset.
- PostgreSQL schema and seed scripts run only for a fresh named volume. The query file is mounted separately to run on demand. The API connects to the Compose db service on port 5432. The TCP database health check probes 127.0.0.1; Compose waits for database health before starting the API and for API health before starting the web service.
- The API container uses UID/GID 10001 and copies dependencies before application code to reuse Docker's dependency layer. Nginx serves the built frontend; the Dockerfile uses the rolling nginx:alpine tag.
- CI uses a PostgreSQL 16 service container with fake job-scoped credentials. DATABASE_URL and TEST_DATABASE_URL point to that same disposable database; test fixtures reset it. Python and npm dependencies are pinned, and API and web jobs run independently. CI does not build Docker images.
- The repository targets PostgreSQL 16. An earlier local development task used a separate temporary PostgreSQL 18.7 instance; the final Compose and CI configurations target the fixed project version, PostgreSQL 16.
- This submission has been exercised locally, but the hosted GitHub Actions workflow was not run because no push was made. The checked-in sample credentials are fake values for local and isolated CI databases, not production secrets.
- The README's test recipe uses host port 5434 for its throwaway PostgreSQL container to avoid the Compose database's internal port mapping and common local development port 5433.

## Not finished

- Hosted GitHub Actions has not been run; the workflow YAML and equivalent API/web commands were checked locally.
- The runtime web image uses the rolling nginx:alpine tag rather than a pinned patch or digest.

## What I would do next

- Add authentication and authorization for customer data.
- Add idempotency keys to POST /transfers so a retried request cannot create duplicates.
- Add Alembic migrations instead of relying on the initial database scripts for schema setup.
- Paginate transfer history as a customer's records grow.
- Add an audit log for status changes and a defined PAID/FAILED transition flow.
- Add structured application logging and operational metrics.
- Expand frontend tests around the main user flow, accessibility, and error states.
