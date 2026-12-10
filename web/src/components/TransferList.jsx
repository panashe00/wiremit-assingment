import { StatusBadge } from "./StatusBadge.jsx";

const STATUS_OPTIONS = ["PENDING", "PAID", "FAILED", "CANCELLED"];

function formatCreatedAt(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Date unavailable";

  return new Intl.DateTimeFormat("en", {
    timeZone: "UTC",
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

function recipientNameFor(transfer, recipients) {
  const recipient = recipients.find(
    (item) => String(item.id) === String(transfer.recipientId),
  );
  return recipient?.name || `Recipient #${transfer.recipientId}`;
}

function TransferRow({ transfer, recipients, onCancel, cancellingId, busy }) {
  const cancelling = String(cancellingId) === String(transfer.id);

  return (
    <article className="transfer-row">
      <div className="transfer-row-heading">
        <div className="recipient-details">
          <strong>{recipientNameFor(transfer, recipients)}</strong>
          <span>
            Transfer #{transfer.id} <span aria-hidden="true">·</span>{" "}
            <time dateTime={transfer.createdAt}>
              {formatCreatedAt(transfer.createdAt)} UTC
            </time>
          </span>
        </div>
        <StatusBadge status={transfer.status} />
      </div>

      <div className="transfer-values">
        <div>
          <span>Amount</span>
          <strong>${transfer.amount}</strong>
        </div>
        <div>
          <span>Fee</span>
          <strong>${transfer.fee}</strong>
        </div>
        <div>
          <span>Total</span>
          <strong>${transfer.total}</strong>
        </div>
      </div>

      {transfer.status === "PENDING" ? (
        <div className="transfer-row-footer">
          <button
            type="button"
            className="cancel-button"
            onClick={() => onCancel(transfer.id)}
            disabled={busy}
            aria-label={`Cancel transfer ${transfer.id}`}
          >
            {cancelling ? "Cancelling…" : "Cancel transfer"}
          </button>
        </div>
      ) : null}
    </article>
  );
}

export function TransferList({
  customerSelected,
  transfers,
  recipients,
  loading,
  error,
  statusFilter,
  onStatusFilterChange,
  onCancel,
  cancellingId,
  busy,
  actionError,
  actionMessage,
}) {
  return (
    <section className="panel history-panel" aria-labelledby="history-title">
      <div className="panel-heading history-heading">
        <div>
          <p className="eyebrow">Your activity</p>
          <h2 id="history-title">Transfer history</h2>
          <span className="history-count">
            {customerSelected ? `${transfers.length} transfers` : "No customer selected"}
          </span>
        </div>
        <div className="filter-field">
          <label htmlFor="status-filter">Filter status</label>
          <select
            id="status-filter"
            value={statusFilter}
            onChange={(event) => onStatusFilterChange(event.target.value)}
            disabled={!customerSelected || busy}
          >
            <option value="All">All statuses</option>
            {STATUS_OPTIONS.map((status) => (
              <option value={status} key={status}>
                {status}
              </option>
            ))}
          </select>
        </div>
      </div>

      {actionMessage ? (
        <p className="success-message" role="status">{actionMessage}</p>
      ) : null}
      {actionError ? (
        <p className="form-error" role="alert">{actionError}</p>
      ) : null}

      {!customerSelected ? (
        <div className="empty-state">
          <span className="empty-mark" aria-hidden="true">01</span>
          <strong>Your transfers will appear here.</strong>
          <span>Select a customer to view their recent activity.</span>
        </div>
      ) : loading ? (
        <p className="loading-state" role="status">Loading transfers…</p>
      ) : error ? (
        <p className="form-error" role="alert">{error}</p>
      ) : transfers.length === 0 ? (
        <div className="empty-state">
          <strong>No transfers for this filter.</strong>
          <span>Choose another status or create a new transfer.</span>
        </div>
      ) : (
        <div className="transfer-list" aria-label="Transfers newest first">
          {transfers.map((transfer) => (
            <TransferRow
              key={transfer.id}
              transfer={transfer}
              recipients={recipients}
              onCancel={onCancel}
              cancellingId={cancellingId}
              busy={busy}
            />
          ))}
        </div>
      )}
    </section>
  );
}
