import { useState } from "react";

import { getAmountError, previewFee } from "../feePreview.js";

export function TransferForm({
  customers,
  recipients,
  selectedCustomerId,
  selectedRecipientId,
  onCustomerChange,
  onRecipientChange,
  onSubmit,
  customersLoading = false,
  recipientsLoading = false,
  recipientsError = "",
  submitting = false,
  locked = false,
  submitError = "",
}) {
  const [amount, setAmount] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [selectionError, setSelectionError] = useState("");
  const amountError = getAmountError(amount);
  const preview = previewFee(amount);

  function handleSubmit(event) {
    event.preventDefault();
    setSubmitted(true);

    if (!selectedCustomerId || !selectedRecipientId || amountError) {
      setSelectionError("Choose a customer and recipient, then enter a valid amount.");
      return;
    }

    setSelectionError("");
    onSubmit({
      customerId: Number(selectedCustomerId),
      recipientId: Number(selectedRecipientId),
      amount,
    });
  }

  function handleCustomerChange(event) {
    setSelectionError("");
    onCustomerChange(event.target.value);
  }

  function handleRecipientChange(event) {
    setSelectionError("");
    onRecipientChange(event.target.value);
  }

  function handleAmountChange(event) {
    setSelectionError("");
    setAmount(event.target.value);
  }

  return (
    <section className="panel transfer-form-panel" aria-labelledby="new-transfer-title">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Send money</p>
          <h2 id="new-transfer-title">New transfer</h2>
        </div>
        <span className="step-label">01 / 02</span>
      </div>

      <form onSubmit={handleSubmit} noValidate>
        <div className="form-field">
          <label htmlFor="customer">Customer</label>
          <select
            id="customer"
            value={selectedCustomerId}
            onChange={handleCustomerChange}
            disabled={customersLoading || submitting || locked}
            required
          >
            <option value="">{customersLoading ? "Loading customers…" : "Select a customer"}</option>
            {customers.map((customer) => (
              <option key={customer.id} value={customer.id}>
                {customer.name}
              </option>
            ))}
          </select>
          {selectedCustomerId && !recipientsLoading && !recipientsError && recipients.length === 0 ? (
            <small>This customer has no saved recipients.</small>
          ) : null}
          {recipientsError ? (
            <p className="field-error" role="alert">{recipientsError}</p>
          ) : null}
        </div>

        <div className="form-field">
          <label htmlFor="recipient">Recipient</label>
          <select
            id="recipient"
            value={selectedRecipientId}
            onChange={handleRecipientChange}
            disabled={!selectedCustomerId || recipientsLoading || submitting || locked}
            required
          >
            <option value="">
              {recipientsLoading ? "Loading recipients…" : "Select a recipient"}
            </option>
            {recipients.map((recipient) => (
              <option key={recipient.id} value={recipient.id}>
                {recipient.name}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label htmlFor="amount">Amount (USD)</label>
          <div className="money-input-wrap">
            <span aria-hidden="true">$</span>
            <input
              id="amount"
              type="text"
              inputMode="decimal"
              autoComplete="off"
              placeholder="0.00"
              value={amount}
              onChange={handleAmountChange}
              disabled={submitting || locked}
              aria-invalid={submitted && Boolean(amountError)}
              aria-describedby="amount-help amount-error"
              required
            />
          </div>
          <small id="amount-help">Send between $10.00 and $1,000.00.</small>
          {submitted && amountError ? (
            <p id="amount-error" className="field-error" role="alert">
              {amountError}
            </p>
          ) : (
            <span id="amount-error" className="visually-hidden" />
          )}
        </div>

        {preview ? (
          <aside className="estimate-card" aria-live="polite">
            <div className="estimate-title-row">
              <strong>Fee estimate</strong>
              <span>Estimate only</span>
            </div>
            <div className="estimate-line">
              <span>Transfer amount</span>
              <span>${preview.amount}</span>
            </div>
            <div className="estimate-line">
              <span>Service fee</span>
              <span>${preview.fee}</span>
            </div>
            <div className="estimate-line estimate-total">
              <span>You pay</span>
              <span>${preview.total}</span>
            </div>
          </aside>
        ) : (
          <aside className="estimate-card estimate-empty" aria-live="polite">
            <strong>Fee estimate</strong>
            <span>Enter a valid amount to see your estimate.</span>
          </aside>
        )}

        {selectionError ? (
          <p className="field-error" role="alert">{selectionError}</p>
        ) : null}
        {submitError ? (
          <p className="form-error" role="alert">{submitError}</p>
        ) : null}

        <button
          className="primary-button submit-button"
          type="submit"
          disabled={submitting || locked}
        >
          {submitting ? "Creating transfer…" : locked ? "Updating transfer…" : "Create transfer"}
        </button>
      </form>
    </section>
  );
}
