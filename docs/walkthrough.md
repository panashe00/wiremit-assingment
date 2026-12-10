# Candidate walkthrough

This file explains the repository as it is built, in plain English.

This task adds the initial folders, ignore rules, and documentation placeholders. `.gitignore` keeps local secrets, generated files, editor settings, and operating-system files out of commits; its exact `/.env` entry leaves `.env.example` available to commit. `.gitkeep` files preserve required folders until real files are added. `README.md` provides the requested sections for future setup and service documentation. `docs/assumptions.md` tracks decisions made during the practical, and this file will grow into the candidate's explanation guide.

Likely interview questions:

1. **Why use `.gitkeep`?** Git does not track empty folders, so the marker keeps the requested folder structure visible.
2. **Why ignore `.env`?** It commonly contains local credentials; `.env.example` can safely document required variable names without real secrets.
3. **Why is there no application code yet?** This scaffold task explicitly asks for structure and starter documentation only.
