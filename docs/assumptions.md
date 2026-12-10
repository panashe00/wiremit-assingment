# Assumptions

This file records the assumptions made while building the Wiremit transfers service.

- This task creates repository structure and starter documentation only, because application code is explicitly out of scope.
- Empty required directories use `.gitkeep` files so Git preserves the requested layout.
- README section text is placeholder content, because this task requests a skeleton rather than implementation details.
- Task 2: Float inputs are accepted through `Decimal(str(value))`, because the task permits conversion and this avoids importing their binary approximation into the fee calculation.
- Task 2: Boolean inputs are rejected even though `bool` is an `int` subclass, because `True` and `False` are not meaningful money amounts.
- Task 2: `calculate_total` rounds the returned amount to cents with `ROUND_HALF_UP`, because transfer amounts and totals are expressed in USD cents.
- Task 2: The fee helper does not enforce the USD 10.00–1,000.00 amount range, because the task assigns that validation to the API.
- Task 2: Finite amounts that exceed Decimal's capacity to quantize to cents raise `ValueError`, because the fee cannot be represented safely at the required precision.
- Task 1: The project database target remains PostgreSQL 16, while this task's disposable development database runs PostgreSQL 18.7, because the project instructions fix 16 and the task requested 18 for local verification.
- Task 1: Transfer statuses use a text column with a CHECK constraint, because it restricts the allowed values while keeping the drop-and-recreate schema simple to rerun.
- Task 1: Customer totals are ordered by summed transfer amount, because amount sent and fees are reported as separate totals.
- Task 1: Pending transfers count toward current-month activity, while cancelled and failed transfers are excluded, because the task explicitly excludes only those two statuses.
- Task 1: Seed customers use generic Zimbabwean names and `example.com` emails, because the sample records must be obviously fake while matching the requested names.
- Task 1: Seed rows use explicit small IDs and advance identity sequences afterward, because stable IDs make the examples easy to inspect without causing future insert collisions.
- Task 1: One paid transfer is timestamped at the start of the current month, because that guarantees the monthly report has a row even if the demo runs near the first minute of a new month.
- Task 3: API integration tests use the separate `wiremit_test` database via `TEST_DATABASE_URL`, because fixtures drop and recreate the project tables for deterministic state.
- Task 3: API amount inputs accept JSON numbers and numeric strings and convert through `Decimal(str(value))`, because both forms are in the brief and conversion avoids importing binary float approximation.
- Task 3: Boolean amounts and amounts with more than two decimal places are rejected, because booleans are not money and the database stores cents only.
- Task 3: Malformed requests and invalid POST business inputs return 400, while missing resources on read routes return 404 and invalid cancellation state returns 409, because the endpoint brief calls for these specific distinctions.
- Task 3: A POST with an unknown customer or recipient returns 400, including recipient ownership mismatch, because the POST requirements explicitly classify these as invalid input.
- Task 3: API errors use a single `{"error": ...}` shape, because callers need a readable message for every non-success response.
- Task 3: CORS allows only the configured `WEB_ORIGIN`, and is disabled when that variable is unset, because browser access should be limited to the configured web app.
- Task 3: Transfer money is returned as two-decimal strings and timestamps as UTC ISO 8601 ending in `Z`, because JSON numbers can lose decimal formatting and the API contract asks for UTC timestamps.
- Task 3: The development database from the previous task remains the live demo target while tests use a separate disposable database, because tests recreate schema and seed data.

- Web UI: No customer is selected by default, because the sender should choose whose transfers to view and create explicitly.
- Web UI: Recipient names in history are resolved from the selected customer's existing recipient list, because the transfer history API returns recipient IDs and no extra endpoint is permitted.
- Web UI: Amount text is parsed strictly as a decimal string and sent to the API as a string, because currency values should not pass through JavaScript floating-point arithmetic.
- Web UI: The fee preview is labeled as an estimate and the successful confirmation uses the server response, because the API remains the source of truth.
- Web UI: The browser rejects whitespace, signs, exponent notation, excess decimal places, and values outside USD 10.00 to USD 1,000.00, because those formats do not match the accepted money input.
- Web UI: History uses the API's newest-first ordering and sends a status filter only when the user chooses one, because the backend owns ordering and filtering.
- Web UI: A cancel action is shown only for PENDING rows, because the API permits cancellation only in that state.
- Web UI: Failed fetch requests show the API's error field when available and a generic connection message otherwise, because the page needs to remain usable when the backend is unavailable.
- Web UI: The fee helper uses BigInt cents and Node's built-in test runner, because exact cent arithmetic and a small test suite do not need additional libraries.
- Web UI: VITE_API_URL defaults to http://localhost:8000, because the local development API runs there and deployments can override the URL.

- Task 4: The API container runs as UID/GID 10001, because the process does not need root privileges to serve requests.
- Task 4: The API image excludes tests and local Python environments, because only the app and pinned runtime dependencies are needed to serve requests.
- Task 4: `requirements.txt` is copied and installed before `app/`, because code changes should be able to reuse Docker's cached dependency layer.
- Task 4: The Vite API URL is supplied at image build time, because Vite substitutes `VITE_*` variables into static JavaScript during compilation.
- Task 4: Nginx serves the web build on container port 80, because the frontend is a static single-page app after Vite builds it.
- Task 4: The Node build image uses the Node 22 Alpine line, because the existing Vite version requires a recent Node 22 runtime and this stage is discarded from the final image.
- Task 4: The Compose API connects to host `db` on container port 5432, because Compose's service DNS name is reachable from the API container.
- Task 4: PostgreSQL schema and seed mounts are initialization scripts and run only when the named data volume is empty, because the official image does not rerun init scripts on existing databases.
- Task 4: `db/queries.sql` is mounted separately from the init directory, because report queries should be runnable on demand without executing during database initialization.
- Task 4: The API starts only after the database health check succeeds, and the web starts only after the API health check succeeds, because startup ordering alone does not prove dependencies can serve requests.
- Task 4: Host ports default to 8000 and 5173 and database defaults are local-only, because the example file should work on a developer machine without pretending to be production configuration.
- Task 4 review fix: The PostgreSQL health check probes `127.0.0.1` over TCP, because the official image uses a socket-only temporary server while initialization scripts run.
- Task 4 review fix: Published API and web ports bind only to host loopback, because the local demo has no authentication and should not be exposed to the network by default.
- Task 4 review fix: Example `WEB_ORIGIN` and `VITE_API_URL` derive from their host port variables, because changing a port to avoid a collision should keep browser requests and CORS aligned.
- Task 4: CI uses the same disposable PostgreSQL service database for `DATABASE_URL` and `TEST_DATABASE_URL`, because the API tests create their own app with the test URL while the runtime configuration still needs a valid URL.
- Task 4: CI credentials are fixed fake values scoped to the workflow job, because CI needs deterministic database access but must not depend on repository secrets for an isolated test database.
- Task 4: The workflow has separate API and web jobs and does not build container images, because the brief makes image building optional and the two checks do not depend on one another.
- Final documentation: The local API test recipe uses PostgreSQL 16 in a disposable Docker container on host port 5434, because the tests require a real database and recreate its tables.
- Final documentation: Hosted GitHub Actions remains unverified because this repository was not pushed; README wording distinguishes local YAML/test checks from a hosted CI run.
