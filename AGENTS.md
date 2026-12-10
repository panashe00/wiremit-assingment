# Project: Wiremit transfers service (Graduate Trainee take-home practical)

## Role and goal

You are helping a graduate-trainee candidate complete a take-home practical for Wiremit (a payments company): build the first version of a **transfers service**. The candidate must be able to explain every line they submit on a live call, so write simple, readable, well-commented code and avoid cleverness. A smaller service that runs and is well explained beats a large one that doesn't.

Do not push anything and do not touch git remotes.

## Business rules

- Customers send money in USD to recipients they have saved.
- Fee = 3% of the amount, minimum USD 2.00. The customer pays total = amount + fee.
- Amount must be between USD 10 and USD 1,000 inclusive.
- Transfer status is one of PENDING, PAID, FAILED, CANCELLED. New transfers are PENDING.

## Tech stack (fixed)

- Database: PostgreSQL 16
- Backend: Python 3.12, FastAPI, psycopg 3 (with a connection pool), **plain SQL, no ORM**
- Tests: pytest (+ httpx/TestClient) against a **real Postgres database**, no DB mocks
- Frontend: React + Vite (JavaScript or TypeScript, keep it simple)
- Docker, docker-compose, GitHub Actions

## Repository layout

```
db/            schema.sql, seed.sql, queries.sql
api/           app/ (main.py, fees.py, db.py, ...), tests/, Dockerfile, requirements.txt
web/           React app (+ Dockerfile serving the build with nginx)
docker-compose.yml
.env.example
.gitignore
.github/workflows/ci.yml
README.md
docs/assumptions.md    (running list of assumptions, appended to as you go)
docs/walkthrough.md    (explainer for the candidate, appended to as you go)
```

The brief asks for files named `schema.sql` and `queries.sql`; keep those exact names in `db/`. Sample data lives in `db/seed.sql`.

## Global rules for every task

1. **Commit as you go** with small, meaningful messages (for example `feat(db): add schema with composite FK`, `fix(fees): use Decimal and apply minimum fee`). The reviewers read the commit history.
2. **Actually run things**: execute SQL against a real Postgres, run pytest, build the web app, run Docker if available. If something cannot be run in your environment, say so plainly. Never claim something works unless you ran it.
3. **Do not add features beyond the brief.** The only allowed extras are `GET /customers` and `GET /customers/{id}/recipients` (needed by the web UI). No auth, no payment gateway, no extra services.
4. **Never commit secrets**, `.env`, `node_modules`, `__pycache__`, virtualenvs or real data. Use obviously fake data only (example.com emails, fake names).
5. Keep dependencies minimal and pin versions.
6. Config comes from **environment variables**, never hard-coded credentials.
7. **Maintain two docs as you go**:
   - `docs/assumptions.md`: after each task, append every assumption or interpretation you made (one line each, with the reason).
   - `docs/walkthrough.md`: after each task, append a plain-English explanation for the candidate: what each new file does, why each decision was made, and 3 to 5 likely interview questions with short answers.
8. **At the end of every task**: run the checks, commit, then give a short summary (what you built, how to verify it, any decision the candidate should understand) and **stop and wait** for the candidate to say "continue".