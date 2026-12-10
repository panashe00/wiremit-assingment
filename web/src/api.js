const API_BASE_URL = (
  import.meta.env?.VITE_API_URL || "http://localhost:8000"
).replace(/\/+$/, "");

async function request(path, options = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? { "Content-Type": "application/json" } : {}),
        ...options.headers,
      },
    });
  } catch (error) {
    if (error?.name === "AbortError") throw error;
    throw new Error(
      "Unable to reach the transfer service. Check your connection and try again.",
    );
  }

  let result = null;
  try {
    result = await response.json();
  } catch {
    // A non-JSON server response still gets a useful status-based message below.
  }

  if (!response.ok) {
    throw new Error(
      result?.error || `The request failed with status ${response.status}.`,
    );
  }

  return result;
}

export function getCustomers({ signal } = {}) {
  return request("/customers", { signal });
}

export function getCustomerRecipients(customerId, { signal } = {}) {
  return request(`/customers/${encodeURIComponent(customerId)}/recipients`, {
    signal,
  });
}

export function getCustomerTransfers(customerId, status, { signal } = {}) {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return request(
    `/customers/${encodeURIComponent(customerId)}/transfers${query}`,
    { signal },
  );
}

export function createTransfer(transfer) {
  return request("/transfers", {
    method: "POST",
    body: JSON.stringify(transfer),
  });
}

export function cancelTransfer(transferId) {
  return request(`/transfers/${encodeURIComponent(transferId)}/cancel`, {
    method: "PATCH",
  });
}
