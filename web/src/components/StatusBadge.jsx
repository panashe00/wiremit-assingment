const STATUS_CLASS = {
  PENDING: "status-badge--pending",
  PAID: "status-badge--paid",
  FAILED: "status-badge--failed",
  CANCELLED: "status-badge--cancelled",
};

export function StatusBadge({ status }) {
  return (
    <span className={`status-badge ${STATUS_CLASS[status] || ""}`}>
      <span className="status-dot" aria-hidden="true" />
      {status}
    </span>
  );
}
