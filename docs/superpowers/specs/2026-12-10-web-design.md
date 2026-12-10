# Transfer Web UI Design

## Purpose

Build one responsive React page that lets a customer create transfers and review their transfer history through the existing FastAPI service. The API remains authoritative for validation, fee calculation, stored values, and transfer status.

## Scope

- Load customers from `GET /customers`.
- After a customer is selected, load that customer's recipients and transfers from `GET /customers/{id}/recipients` and `GET /customers/{id}/transfers`.
- Let the user select a recipient, enter a USD amount, see an estimate, and submit the transfer to `POST /transfers`.
- Display the server's returned amount, fee, total, status, and creation time after success, then refresh the selected customer's history.
- Filter history by All, PENDING, PAID, FAILED, or CANCELLED.
- Show a cancel action only for PENDING transfers. Call `PATCH /transfers/{id}/cancel` and refresh history after success.
- Show loading states, readable API errors, and a clear network-failure message without crashing the page.
- Validate empty values, amounts outside USD 10.00–1,000.00, and amounts with more than two decimal places in the browser; retain all API validation.

## Page and interaction design

Use a single page with a clear title and short explanation. On wide screens, put a “New transfer” form card beside or above a larger “Transfer history” card. On narrow screens, stack those sections vertically. Keep customer and recipient controls native selects, use a text-based decimal amount input, and use ordinary buttons for actions.

The form starts with no customer selected. Selecting a customer loads only that customer's recipients and transfers and clears any previously selected recipient. Changing the status filter reloads the selected customer's history. Disable the submit or cancel button while its request is in flight to avoid duplicate requests.

Show fee and total under an explicit “Estimate only” label. After a successful POST, show a confirmation using the response values from the server, then refresh the list. Do not substitute the local estimate for the server result.

Each history row shows recipient, amount, fee, total, status, and creation time. Status badges use distinct colors and include the status text so color is not the only signal. Display a cancel button only on PENDING rows. A successful cancel updates history from the API response.

## Money preview

Keep the input as a decimal string. Parse valid whole-dollar or cent values into integer cents, without converting the money amount to a JavaScript floating-point number. For positive `amountCents`, calculate the percentage fee in cents as `(amountCents * 3 + 50) / 100` using integer division, then apply a minimum of 200 cents. This is 3% rounded half up to a cent. Total cents equal amount cents plus fee cents. The helper returns display strings with exactly two decimal places. Invalid input has no preview.

## API and state handling

Keep HTTP calls in a small `api.js` module. Read `VITE_API_URL` from the Vite environment and default to `http://localhost:8000`. Send the amount to the API as a string to preserve decimal input. Parse the API's `{"error": ...}` response body for HTTP errors and show a generic connection message when `fetch` fails before receiving a response.

Maintain separate loading and error state for initial customers, recipients, transfer history, form submission, and cancellation so one failed request does not silently erase another part of the page. When customer selection changes, ignore or abort stale recipient/history requests so a late response cannot overwrite the currently selected customer's data.

## Components and dependencies

Use small components such as `TransferForm`, `TransferList`, and `StatusBadge`; keep request orchestration in the page component and HTTP calls in `api.js`. Use React and Vite with minimal pinned dependencies. Use plain CSS rather than a UI framework. Add a small built-in Node test for the pure integer-cent preview helper, including 10.00, 66.66, 100.50, and 1,000.00. The Vite development server and production build must be available through `npm run dev` and `npm run build`, with a committed lockfile.

## Accessibility and visual direction

Use a restrained, readable visual style with a light neutral canvas, dark text, one clear accent color, subtle borders, and generous spacing. Use a responsive layout that remains legible on mobile. Every input has a visible label; buttons remain keyboard-operable native buttons; focus indicators are visible; errors use `role="alert"`; loading state is announced where it affects the current interaction; and status badges retain textual labels.

## Out of scope

No authentication, payment gateway, customer or recipient management, routing framework, global state library, UI framework, or features beyond the specified transfer flow and history.
