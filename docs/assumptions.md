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
