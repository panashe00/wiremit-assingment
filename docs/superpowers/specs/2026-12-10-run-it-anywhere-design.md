# Run It Anywhere: Docker and CI Design

## Goal and scope

Package the existing PostgreSQL, FastAPI, and React/Vite application so one `docker compose up --build` command starts the full local service, and add GitHub Actions checks for the real PostgreSQL API suite and web build. Keep the existing application behavior and data model unchanged. Do not add production deployment services or new product features.

## Approach

Use PostgreSQL 16, the existing API and web packages, and one root `.env.example` as the Compose configuration source. Compose will expose configurable host ports, pass database settings to the API, and pass `VITE_API_URL` as a web image build argument. Defaults target local browser access (`http://localhost:8000` for the API and `http://localhost:5173` for the web app); the sample password is explicitly local-only and `.env` remains ignored.

The database service will initialize schema and sample data by mounting the existing SQL files read-only into the official image's initialization directory. A named volume preserves data on ordinary restarts; initialization scripts therefore run only when that volume has no database data. Mount `db/queries.sql` read-only elsewhere in the container so the documented queries can be run through Compose without triggering them during initialization. Gate API startup on `pg_isready`; give the API a health check that calls `/health`; start the web service after the API.

Build the API from `python:3.12-slim`, install pinned requirements before copying application files, set the requested Python environment flags, and run Uvicorn as an unprivileged user on all interfaces. Build the web assets in a Node stage and serve them from Nginx; configure the API URL at build time, since Vite embeds environment variables in static assets. Add narrow Docker ignore files to avoid sending local caches and secrets into build contexts.

GitHub Actions will run two independent jobs on pushes and pull requests. The API job will use a PostgreSQL 16 service container with a readiness check, load schema and seed SQL, set both database URL variables to CI-only credentials, install Python 3.12 dependencies with pip caching, and run pytest. The web job will set up Node with npm caching, run `npm ci`, run the existing web tests, and build the production assets. An image-build CI job is outside scope.

## Files

- `api/Dockerfile`, `api/.dockerignore`: cached Python dependency layer, non-root runtime, and API build context exclusions.
- `web/Dockerfile`, `web/.dockerignore`: Node build stage, Nginx runtime, build-time API URL, and web build context exclusions.
- `docker-compose.yml`: database initialization and health, API runtime/health, web build/runtime, ports, and read-only query mount.
- `.env.example`: documented placeholder values for every Compose variable; `.env` stays git-ignored.
- `.github/workflows/ci.yml`: PostgreSQL-backed API tests and web tests/build on pushes and pull requests.
- `docs/assumptions.md`, `docs/walkthrough.md`: append this task's choices, file explanations, and interview questions.

## Verification

Run `docker compose down -v` and `docker compose up --build` using a copied `.env.example`; wait for healthy services. Verify health, create/list/cancel a transfer, reject an invalid request, execute all three SQL queries inside the DB container, and inspect the API container user. Check that the workflow YAML is syntactically valid with `actionlint` when available, otherwise review it and parse it with an available YAML parser. Verify `.env` is ignored, no secret is tracked, and the working tree contains only intended committed files.

## Decisions and rationale

- Host defaults and placeholder credentials are for local development only; users must replace the password beyond local use.
- The `db` service name is the API's in-network hostname; host port mappings remain configurable for a developer's machine.
- Named database storage survives `docker compose down`; `down -v` deliberately deletes it so initialization scripts can recreate the sample dataset.
- Nginx serves the built static app on container port 80, while Compose publishes it on the configurable web host port.
- CI uses a PostgreSQL service container because API integration tests require actual database behavior and must not use mocks.
- Do not change application code unless verification reveals that a listed container requirement cannot be met otherwise; record any such necessary change explicitly before implementation.
