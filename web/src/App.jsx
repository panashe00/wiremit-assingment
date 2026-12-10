import { useEffect, useState } from "react";

import {
  cancelTransfer,
  createTransfer,
  getCustomerRecipients,
  getCustomerTransfers,
  getCustomers,
} from "./api.js";
import { TransferForm } from "./components/TransferForm.jsx";
import { TransferList } from "./components/TransferList.jsx";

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
  const [statusFilter, setStatusFilter] = useState("All");
  const [cancellingId, setCancellingId] = useState(null);
  const [actionError, setActionError] = useState("");
  const [actionMessage, setActionMessage] = useState("");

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

    getCustomerTransfers(
      selectedCustomerId,
      statusFilter === "All" ? undefined : statusFilter,
      {
      signal: controller.signal,
      },
    )
      .then(setTransfers)
      .catch((error) => {
        if (error.name !== "AbortError") setTransfersError(error.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setTransfersLoading(false);
      });

    return () => controller.abort();
  }, [selectedCustomerId, statusFilter]);

  function handleCustomerChange(customerId) {
    setSelectedCustomerId(customerId);
    setSelectedRecipientId("");
    setStatusFilter("All");
    setRecipients([]);
    setTransfers([]);
    setRecipientsLoading(Boolean(customerId));
    setTransfersLoading(Boolean(customerId));
    setRecipientsError("");
    setTransfersError("");
    setCreatedTransfer(null);
    setSubmitError("");
    setActionError("");
    setActionMessage("");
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
        const updatedTransfers = await getCustomerTransfers(
          transfer.customerId,
          statusFilter === "All" ? undefined : statusFilter,
        );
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

  async function handleCancelTransfer(transferId) {
    setCancellingId(String(transferId));
    setActionError("");
    setActionMessage("");

    try {
      const cancelled = await cancelTransfer(transferId);
      setActionMessage(`Transfer #${cancelled.id} cancelled successfully.`);
      const updatedTransfers = await getCustomerTransfers(
        selectedCustomerId,
        statusFilter === "All" ? undefined : statusFilter,
      );
      setTransfers(updatedTransfers);
      setTransfersError("");
    } catch (error) {
      setActionError(error.message);
    } finally {
      setCancellingId(null);
    }
  }

  function handleStatusFilterChange(nextStatus) {
    setStatusFilter(nextStatus);
    setActionError("");
    setActionMessage("");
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
            locked={Boolean(cancellingId)}
            submitError={submitError}
          />

          <div className="history-column">
            <TransferConfirmation transfer={createdTransfer} />
            <TransferList
              customerSelected={Boolean(selectedCustomerId)}
              transfers={transfers}
              recipients={recipients}
              loading={transfersLoading}
              error={transfersError}
              statusFilter={statusFilter}
              onStatusFilterChange={handleStatusFilterChange}
              onCancel={handleCancelTransfer}
              cancellingId={cancellingId}
              busy={submitting || Boolean(cancellingId)}
              actionError={actionError}
              actionMessage={actionMessage}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
