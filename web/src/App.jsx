import { useEffect, useState } from "react";

import {
  createTransfer,
  getCustomerRecipients,
  getCustomerTransfers,
  getCustomers,
} from "./api.js";
import { TransferForm } from "./components/TransferForm.jsx";

function TransferConfirmation({ transfer }) {
  if (!transfer) return null;

  return (
    <div className="success-message" role="status" aria-live="polite">
      <strong>Transfer created.</strong>
      <span>
        Server confirmed ${transfer.amount} amount + ${transfer.fee} fee = ${transfer.total} total.
      </span>
    </div>
  );
}

export default function App() {
  const [customers, setCustomers] = useState([]);
  const [customersLoading, setCustomersLoading] = useState(true);
  const [customersError, setCustomersError] = useState("");
  const [selectedCustomerId, setSelectedCustomerId] = useState("");
  const [selectedRecipientId, setSelectedRecipientId] = useState("");
  const [recipients, setRecipients] = useState([]);
  const [recipientsLoading, setRecipientsLoading] = useState(false);
  const [recipientsError, setRecipientsError] = useState("");
  const [transfers, setTransfers] = useState([]);
  const [transfersLoading, setTransfersLoading] = useState(false);
  const [transfersError, setTransfersError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [createdTransfer, setCreatedTransfer] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    setCustomersLoading(true);

    getCustomers({ signal: controller.signal })
      .then(setCustomers)
      .catch((error) => {
        if (error.name !== "AbortError") setCustomersError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setCustomersLoading(false);
      });

    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selectedCustomerId) return undefined;

    const controller = new AbortController();
    setRecipientsLoading(true);
    setRecipientsError("");

    getCustomerRecipients(selectedCustomerId, { signal: controller.signal })
      .then(setRecipients)
      .catch((error) => {
        if (error.name !== "AbortError") setRecipientsError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setRecipientsLoading(false);
      });

    return () => controller.abort();
  }, [selectedCustomerId]);

  useEffect(() => {
    if (!selectedCustomerId) return undefined;

    const controller = new AbortController();
    setTransfersLoading(true);
    setTransfersError("");

    getCustomerTransfers(selectedCustomerId, undefined, {
      signal: controller.signal,
    })
      .then(setTransfers)
      .catch((error) => {
        if (error.name !== "AbortError") setTransfersError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setTransfersLoading(false);
      });

    return () => controller.abort();
  }, [selectedCustomerId]);

  function handleCustomerChange(customerId) {
    setSelectedCustomerId(customerId);
    setSelectedRecipientId("");
    setRecipients([]);
    setTransfers([]);
    setRecipientsLoading(Boolean(customerId));
    setTransfersLoading(Boolean(customerId));
    setRecipientsError("");
    setTransfersError("");
    setCreatedTransfer(null);
    setSubmitError("");
  }

  async function handleCreateTransfer(transfer) {
    setSubmitting(true);
    setSubmitError("");
    setCreatedTransfer(null);

    try {
      // Keep the API response as the confirmation; the browser estimate is advisory.
      const created = await createTransfer(transfer);
      setCreatedTransfer(created);
      setTransfersLoading(true);
      setTransfersError("");

      try {
        const updatedTransfers = await getCustomerTransfers(transfer.customerId);
        setTransfers(updatedTransfers);
      } catch (error) {
        setTransfersError(error.message);
      } finally {
        setTransfersLoading(false);
      }
    } catch (error) {
      setSubmitError(error.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <div className="brand-lockup">
          <span className="brand-mark" aria-hidden="true">
            W
          </span>
          <span className="brand-name">wiremit</span>
        </div>
          <span className="header-note">USD transfers</span>
      </header>

      <main className="page-content">
        <div className="page-intro">
          <p className="eyebrow">Transfer desk</p>
          <h1>Send money with confidence.</h1>
          <p>
            Choose a saved recipient, review the estimate, and track every transfer.
          </p>
        </div>

        {customersError ? (
          <div className="form-error page-error" role="alert">
            <span>{customersError}</span>
            <button
              type="button"
              className="text-button"
              onClick={() => {
                setCustomersError("");
                setCustomersLoading(true);
                getCustomers()
                  .then(setCustomers)
                  .catch((error) => setCustomersError(error.message))
                  .finally(() => setCustomersLoading(false));
              }}
            >
              Try again
            </button>
          </div>
        ) : null}

        <div className="workspace-grid">
          <TransferForm
            customers={customers}
            recipients={recipients}
            selectedCustomerId={selectedCustomerId}
            selectedRecipientId={selectedRecipientId}
            onCustomerChange={handleCustomerChange}
            onRecipientChange={setSelectedRecipientId}
            onSubmit={handleCreateTransfer}
            customersLoading={customersLoading}
            recipientsLoading={recipientsLoading}
            recipientsError={recipientsError}
            submitting={submitting}
            submitError={submitError}
          />

          <section className="panel history-panel" aria-labelledby="history-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Your activity</p>
                <h2 id="history-title">Transfer history</h2>
              </div>
              <span className="history-count">
                {selectedCustomerId
                  ? `${transfers.length} transfers`
                  : "No customer selected"}
              </span>
            </div>

            <TransferConfirmation transfer={createdTransfer} />

            {!selectedCustomerId ? (
              <div className="empty-state">
                <span className="empty-mark" aria-hidden="true">01</span>
                <strong>Your transfers will appear here.</strong>
                <span>Select a customer to view their recent activity.</span>
              </div>
            ) : transfersLoading ? (
              <p className="loading-state" role="status">Loading transfers…</p>
            ) : transfersError ? (
              <p className="form-error" role="alert">{transfersError}</p>
            ) : transfers.length === 0 ? (
              <div className="empty-state">
                <strong>No transfers yet.</strong>
                <span>Create the first one with the form.</span>
              </div>
            ) : (
              <p className="loading-state">
                Transfers are ready to review. The history table appears here next.
              </p>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
