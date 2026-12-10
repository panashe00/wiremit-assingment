# Run It Anywhere Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Package the existing transfers service in Docker Compose and add PostgreSQL-backed API and web build CI.

**Architecture:** Build the API in a Python 3.12 slim image with an unprivileged runtime user and build the Vite app in a Node stage served by Nginx. Compose will own local database initialization, health-gated startup, host ports, and environment wiring; GitHub Actions will validate the API against a PostgreSQL 16 service and build/test the web package.

**Tech Stack:** Docker, Docker Compose, PostgreSQL 16, Python 3.12, FastAPI, Uvicorn, psycopg 3, React, Vite, Nginx, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-10-run-it-anywhere-design.md`

## Global Constraints

- Database: PostgreSQL 16.
- Backend: Python 3.12, FastAPI, psycopg 3 (with a connection pool), plain SQL, no ORM.
- Tests: pytest (+ httpx/TestClient) against a real Postgres database, no DB mocks.
- Frontend: React + Vite (JavaScript or TypeScript, keep it simple).
- Docker, docker-compose, GitHub Actions.
- Config comes from environment variables, never hard-coded credentials.
- Never commit secrets, `.env`, `node_modules`, `__pycache__`, virtualenvs or real data. Use obviously fake data only (`example.com` emails, fake names).
- Keep dependencies minimal and pin versions.
- Do not add production deployment services or new product features.

## Review Focus

- Fresh Compose volume: schema and seed load exactly once; an existing named volume keeps its data until `down -v` removes it.
- Service startup race: the API waits for the database health check, and its own `/health` check reports healthy only after a successful DB query.
- Browser API address: `VITE_API_URL` is baked into the web build and defaults to a URL reachable from the host browser.
- Environment file handling: `.env.example` has every Compose variable, `.env` is ignored, and no local password becomes tracked.
- CI database isolation: CI URLs target the Postgres service container and never a developer database; the test fixture can recreate tables safely.

---

### Task 1: Build the API image

**Files:**
- Create: `api/Dockerfile`
- Create: `api/.dockerignore`
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: `api/requirements.txt`; Uvicorn entry point `app.main:app`.
- Produces: an API image that listens on container port `8000` as a non-root user.

- [ ] **Step 1: Add the API Dockerfile.** Use `python:3.12-slim`; set `PYTHONDONTWRITEBYTECODE=1` and `PYTHONUNBUFFERED=1`; copy `requirements.txt` and install it before copying `app/`; create and select an unprivileged user; expose `8000`; run `uvicorn app.main:app --host 0.0.0.0 --port 8000`.
- [ ] **Step 2: Add API build-context exclusions.** Ignore `.env*`, `.venv/`, Python caches, pytest cache, Git metadata, and local test/build artifacts that are not copied into the runtime image.
- [ ] **Step 3: Build and inspect the image.** Run `docker build -t wiremit-api:local ./api`; then assert `docker image inspect --format '{{.Config.User}}' wiremit-api:local` reports a non-root identity and inspect image configuration for port `8000`.
- [ ] **Step 4: Append API image assumptions and walkthrough.** Explain the requirements-first layer cache, slim base, non-root runtime, and include 3–5 interview Q&As for the image setup.
- [ ] **Step 5: Commit.** `git add api/Dockerfile api/.dockerignore docs/assumptions.md docs/walkthrough.md && git commit -m "build(api): add non-root container image"`.

### Task 2: Build the web image

**Files:**
- Create: `web/Dockerfile`
- Create: `web/.dockerignore`
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: the pinned `web/package-lock.json` and Vite build script.
- Produces: a static Nginx image on container port `80`, with `VITE_API_URL` inserted at build time.

- [ ] **Step 1: Add the multi-stage web Dockerfile.** Use a Node 22 Alpine build stage; copy package manifest and lockfile before `npm ci`; accept `ARG VITE_API_URL` defaulting to `http://localhost:8000`; build with that value in the environment; copy `dist/` into an Nginx Alpine runtime and expose port `80`.
- [ ] **Step 2: Add web build-context exclusions.** Ignore local `.env*`, `node_modules/`, `dist/`, Git metadata, and OS/editor files.
- [ ] **Step 3: Build and serve the image.** Run `docker build --build-arg VITE_API_URL=http://localhost:8000 -t wiremit-web:local ./web`; run the image on a free local port and verify `curl` returns the built page and the compiled JS contains the configured API URL.
- [ ] **Step 4: Append web image assumptions and walkthrough.** Explain why Vite configuration is a build argument and Nginx serves static output; include 3–5 interview Q&As.
- [ ] **Step 5: Commit.** `git add web/Dockerfile web/.dockerignore docs/assumptions.md docs/walkthrough.md && git commit -m "build(web): serve Vite build with nginx"`.

### Task 3: Add environment configuration and Compose stack

**Files:**
- Create: `.env.example`
- Create: `docker-compose.yml`
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: images from Tasks 1–2 and `db/schema.sql`, `db/seed.sql`, and `db/queries.sql`.
- Produces: `db`, `api`, and `web` services; host defaults `8000` and `5173`; a named database volume; database/API health checks.

- [ ] **Step 1: Add `.env.example`.** List every interpolated setting: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_HOST`, `POSTGRES_PORT`, `API_PORT`, `WEB_PORT`, `WEB_ORIGIN`, and `VITE_API_URL`. Use working local placeholders and include a comment to change the password before any non-local use.
- [ ] **Step 2: Add Compose services and data mounts.** Use `postgres:16`, a named data volume, read-only schema and seed mounts under `/docker-entrypoint-initdb.d/`, and mount `queries.sql` read-only outside that directory. Add `pg_isready` health checking.
- [ ] **Step 3: Wire API and web startup.** Build from `api/` and `web/`; give API the `POSTGRES_*` settings with `POSTGRES_HOST=db`, gate it on healthy DB, publish configurable ports, and check API `/health`; pass `VITE_API_URL` as the web build arg, publish Nginx on the web host port, and make web depend on healthy API.
- [ ] **Step 4: Validate Compose configuration.** Confirm the worktree has no existing `.env`, copy `.env.example` to an untracked `.env`, and run `docker compose config --quiet`; verify `git check-ignore .env` succeeds and `.env` is absent from `git ls-files`.
- [ ] **Step 5: Exercise a clean stack.** Run `docker compose down -v` then `docker compose up --build -d`; wait for DB and API health checks and confirm web is running. Verify `GET /health`, create a USD 100.00 transfer for seeded customer `1`/recipient `1`, list customer `1` transfers, cancel the created transfer, and submit an invalid amount to confirm the API error. Check the API container reports a non-root identity with `docker compose exec api id`.
- [ ] **Step 6: Run SQL reports and prove volume behavior.** Execute `docker compose exec -T db sh -lc 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -f /workspace/queries.sql'`; capture all three report outputs for the final summary and confirm each returns rows. Run `docker compose down` followed by `docker compose up -d`; wait for DB/API health and verify the created transfer still exists. Then run `docker compose down -v` and `docker compose up -d`; wait for health and verify the four demo customers and 12 seeded transfers were reloaded. Stop the stack and remove only the task-created `.env` file.
- [ ] **Step 7: Append Compose assumptions and walkthrough.** Explain health-gated startup, init scripts on an empty volume, configurable ports, local-only credentials, and the named-volume reset; include 3–5 interview Q&As.
- [ ] **Step 8: Commit.** `git add .env.example docker-compose.yml docs/assumptions.md docs/walkthrough.md && git commit -m "build: add compose stack with health checks"`.

### Task 4: Add GitHub Actions CI

**Files:**
- Create: `.github/workflows/ci.yml`
- Modify: `docs/assumptions.md`
- Modify: `docs/walkthrough.md`

**Interfaces:**
- Consumes: root `db/` SQL files, `api/requirements.txt`, `api/tests/`, and the web npm lockfile/scripts.
- Produces: `api-tests` and `web-build` jobs for every push and pull request.

- [ ] **Step 1: Define workflow triggers and API database service.** Add push and pull-request triggers. Configure `api-tests` with `postgres:16`, fake CI-only user/password/database, `pg_isready` health options, `DATABASE_URL`, and `TEST_DATABASE_URL` pointed at the service.
- [ ] **Step 2: Add the API test steps.** Check out source with `actions/checkout@v7`; configure Python 3.12 with `actions/setup-python@v7` and pip cache keyed by `api/requirements.txt`; load schema and seed using `psql`; install pinned requirements and run `pytest` from `api/`.
- [ ] **Step 3: Add the web build job.** Check out source; configure Node 22.12.0 and npm caching with `actions/setup-node@v7` keyed by `web/package-lock.json`; run `npm ci`, `npm test`, and `npm run build` from `web/`.
- [ ] **Step 4: Validate workflow configuration and commands.** Run `actionlint` if installed; otherwise parse the YAML with an installed YAML parser and inspect triggers, job names, service health, environment URLs, working directories, and command order. Run the API and web commands locally against a real PostgreSQL database where available.
- [ ] **Step 5: Append CI assumptions and walkthrough.** Explain the PostgreSQL service container and CI-only credentials, pip/npm caches, and why CI installs SQL before pytest; include 3–5 interview Q&As.
- [ ] **Step 6: Commit.** `git add .github/workflows/ci.yml docs/assumptions.md docs/walkthrough.md && git commit -m "ci: add postgres API and web build checks"`.

### Task 5: Final verification and review

**Files:**
- Verify: all files from Tasks 1–4 and both running documentation files.

- [ ] **Step 1: Re-run required checks.** Run the API integration suite against real PostgreSQL and `npm ci`, `npm test`, and `npm run build` in `web/`.
- [ ] **Step 2: Verify repository hygiene.** Run `git diff --check`, inspect `git status`, confirm `.env` is ignored and untracked, verify no actual development password is tracked, and confirm the non-secret example password and fake CI password appear only in `.env.example` and `.github/workflows/ci.yml` respectively.
- [ ] **Step 3: Review changes.** Inspect the full task diff for all requested Dockerfile, Compose, env, CI, docs, and verification requirements; fix any missed requirements within the owning task before completion.
