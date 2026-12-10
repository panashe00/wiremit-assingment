# Transfer Web UI Implementation Plan

> **For agentic workers:** Execute this plan inline with the Native approach selected by the user. Work task-by-task, test before implementation, and commit each completed task.

**Goal:** Build a small responsive React + Vite page for creating transfers and viewing a customer's transfer history through the existing API.

**Architecture:** Keep request functions in src/api.js, cents-based fee preview in a pure src/feePreview.js module, and UI state in a small page component with separate form, list, and badge components. Use native fetch, plain CSS, and built-in Node tests; do not add a UI or state framework.

**Tech Stack:** React 19.3.1, React DOM 19.3.1, Vite 8.4.2, @vitejs/plugin-react 6.3.1, Node 24, and Node's built-in test runner. Pin package versions and commit package-lock.json.

**Spec:** docs/superpowers/specs/2026-12-10-web-design.md

## Global Constraints

- Use React + Vite; keep dependencies minimal and pinned.
- Read VITE_API_URL from Vite environment, defaulting to http://localhost:8000.
- Treat the API as authoritative for validation, fees, totals, and transfer state.
- Use integer cents for the preview and half-up rounding; label the local result as an estimate.
- Render API/network errors accessibly and keep layout usable on narrow screens.
- Do not add authentication, payment, customer editing, or unrelated features.
- Update docs/assumptions.md and docs/walkthrough.md for this task.

## Review Focus

- Amount inputs with whitespace, signs, exponent notation, or three decimal places should not produce an estimate or be submitted; validate the exact string before converting to cents.
- Half-cent percentages such as USD 100.50 should round up to USD 3.02; the helper test should fail if the arithmetic uses floating point or ties-to-even.
- A customer switch while lookups are in flight must not leave the previous customer's recipients or transfers visible; verify with rapid selection in the browser.
- A network failure or non-JSON API error must show a useful alert rather than a blank page or uncaught error; verify with the API stopped and with a rejected response body.
- Only PENDING rows should expose a cancel action; verify other statuses remain view-only and filtering does not leak rows from another customer.

---

### Task 1: Scaffold the Vite app and test command

**Files:**
- Create: web/package.json
- Create: web/package-lock.json
- Create: web/index.html
- Create: web/vite.config.js
- Create: web/src/main.jsx
- Create: web/.env.example

**Interfaces:**
- Consumes: React + Vite versions and Node runtime in Global Constraints.
- Produces: a minimal app mount and working npm run dev, npm run build, and npm test scripts.

- [ ] Create the Vite React entry, set type to module, add exact dependency versions, and configure npm test to run Node's built-in test discovery.
- [ ] Add web/.env.example with the local API URL variable; ensure the root ignore rules do not ignore it.
- [ ] Generate the lockfile, then run npm ci and a production build.
- [ ] Commit: feat(web): scaffold vite react app.

### Task 2: Add exact-cent fee preview and transfer form

**Files:**
- Create: web/src/feePreview.js
- Create: web/src/feePreview.test.js
- Create: web/src/components/TransferForm.jsx

**Interfaces:**
- Consumes: the minimal Vite app from Task 1.
- Produces: previewFee(amountText) -> { amount, fee, total } or null using formatted two-decimal strings, plus a labeled transfer form component.

- [ ] Write Node tests first for empty input, three decimals, whitespace, exponent notation, USD 10.00 and 1,000.00, USD 66.66 minimum fee, and USD 100.50 half-up fee.
- [ ] Run the fee tests and confirm they fail because feePreview.js is missing.
- [ ] Implement a strict decimal-string parser that returns integer cents; calculate 3% with (amountCents * 3 + 50) / 100, apply the 200-cent minimum, and format all outputs with two decimal places.
- [ ] Build the form with required customer/recipient/amount inputs, clear inline validation, an “Estimate only” preview, disabled/loading submit behavior, and error feedback.
- [ ] Run npm test and npm run build.
- [ ] Commit: feat(web): add transfer form with fee preview.

### Task 3: Connect customer, recipient, and create-transfer flows

**Files:**
- Create: web/src/api.js
- Create: web/src/App.jsx
- Modify: web/src/main.jsx
- Create: web/src/styles.css

**Interfaces:**
- Consumes: TransferForm and fee helper from Task 2.
- Produces: API functions for customers, customer recipients, customer transfers, and transfer creation; page state for selecting a customer and creating a transfer.

- [ ] Implement fetch functions using import.meta.env.VITE_API_URL or the default API URL, JSON request bodies, readable error messages, and a network failure message.
- [ ] Load customers on page startup. Keep customer selection blank until the user chooses one.
- [ ] Load recipients and transfers for the selected customer; clear the previous recipient selection and protect against stale responses after fast customer changes.
- [ ] On submit, send the amount as a string. Show the server-returned values in a confirmation and refresh the selected customer's transfers.
- [ ] Add accessible loading and error states and the base responsive page styling.
- [ ] Run npm test and npm run build.
- [ ] Commit: feat(web): connect customer and transfer creation flows.

### Task 4: Add transfer history, filters, and pending cancellation

**Files:**
- Create: web/src/components/TransferList.jsx
- Create: web/src/components/StatusBadge.jsx
- Modify: web/src/App.jsx
- Modify: web/src/styles.css

**Interfaces:**
- Consumes: transfer API functions and customer state from Task 3.
- Produces: newest-first history with an All/status filter and a cancel action on PENDING rows only.

- [ ] Render recipient, amount, fee, total, status, and created time in readable history rows.
- [ ] Add the status filter and reload history when it changes; preserve server ordering.
- [ ] Add a cancel button only for PENDING rows; call the cancel endpoint, show API errors, disable during the request, and refresh history after success.
- [ ] Finish distinct status colors, visible keyboard focus, narrow-screen layout, and role=alert error regions.
- [ ] Run npm test and npm run build.
- [ ] Commit: feat(web): add transfer history and cancellation.

### Task 5: Document and verify against the running API

**Files:**
- Modify: docs/assumptions.md
- Modify: docs/walkthrough.md

**Interfaces:**
- Consumes: the complete web app and existing real PostgreSQL API.
- Produces: web task notes and recorded build/manual-flow verification.

- [ ] Append assumptions about client-side estimation, string amounts, customer selection, and API/network error handling.
- [ ] Explain each new web file and add 3–5 likely interview questions with short answers to the walkthrough.
- [ ] Run npm ci, npm test, and npm run build from web/.
- [ ] Start npm run dev, verify customer/recipient loading, valid transfer creation, invalid amount feedback, pending cancellation, absence of cancellation for non-pending rows, and status filtering against the running API; capture a screenshot if browser access is available.
- [ ] Run git diff --check, confirm no secrets or node_modules are staged, and inspect the final status.
- [ ] Commit: docs: explain transfer web UI and verification.
