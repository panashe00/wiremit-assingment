# Task 3: Transfers API design

## Goal

Add a small FastAPI service that reads and writes transfers in PostgreSQL using psycopg 3, plain parameterized SQL, and the existing decimal fee helper.

## Scope

- Create `api/app/main.py`, `api/app/db.py`, `api/app/schemas.py`, `api/app/repository.py`, and `api/tests/test_api.py`.
- Use the existing pinned FastAPI, psycopg, Pydantic, pytest, and httpx dependencies; add no ORM or unrelated service.
- Support the requested health, transfer create/read/cancel/list, customers, and recipient-list endpoints.
- Append this task's assumptions and walkthrough to the project docs.

## Application and database structure

- `main.py` creates the FastAPI app, registers routes, maps validation and HTTP errors to `{"error": "..."}`, and configures CORS for only `WEB_ORIGIN` when set.
- `db.py` resolves either `DATABASE_URL` or `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB`. It creates a psycopg `ConnectionPool` during app lifespan, opens it without blocking startup, and closes it at shutdown. An app factory accepts optional connection-string and web-origin overrides for real-database tests.
- `schemas.py` defines camelCase request/response models. IDs are strict integers. Amount accepts JSON number or string, normalizes with `Decimal(str(value))`, rejects booleans, non-finite values, negative values, and more than two fractional places, then enforces 10.00 through 1000.00 inclusive.
- `repository.py` owns short SQL functions. Every value is passed with psycopg `%s` placeholders; no user value is inserted into SQL text. Create uses a transaction and `RETURNING`. List-status filters use fixed parameterized query forms.
- API transfer responses contain `id`, `customerId`, `recipientId`, `amount`, `fee`, `total`, `status`, and `createdAt`; money is a two-decimal string and timestamps are ISO 8601 UTC.

## Endpoint behavior

- `GET /health` runs `SELECT 1`, returns `{"status":"ok"}`, and returns 503 with a clear error if the database cannot be reached.
- `POST /transfers` validates input, returns distinct 400 messages for unknown customer, unknown recipient, recipient/customer mismatch, or invalid amount, calls the existing `calculate_fee`, inserts a PENDING row, and returns 201.
- `GET /transfers/{id}` returns one transfer, 404 if absent, and 400 for a malformed path ID via the custom validation handler.
- `PATCH /transfers/{id}/cancel` performs one atomic `UPDATE ... WHERE status='PENDING' RETURNING ...`; if no row returns, a lookup distinguishes 404 from 409.
- `GET /customers/{id}/transfers` checks the customer exists, returns newest first, accepts an optional case-insensitive status from the four allowed values, returns 400 for invalid status, and 404 for an unknown customer.
- `GET /customers` returns the customer list for the UI.
- `GET /customers/{id}/recipients` returns that customer's recipients and 404 for an unknown customer.

## Tests and operations

Use a real PostgreSQL database identified only by `TEST_DATABASE_URL`. A fixture reloads `db/schema.sql` and `db/seed.sql` for deterministic isolated API tests. Use `TestClient` with the app factory; use a separate app pointed at a non-listening address to prove health returns 503. Cover every endpoint, error status and message category, amount boundary, sorting/filter behavior, and cancellation conflict. Run the complete pytest suite, start Uvicorn with environment-provided database settings, and exercise every endpoint with curl. Do not commit any development or test password.
