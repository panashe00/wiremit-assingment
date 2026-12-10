import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { createTransfer } from "./api.js";

async function withFetch(fetchImplementation, run) {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = fetchImplementation;
  try {
    await run();
  } finally {
    globalThis.fetch = originalFetch;
  }
}

describe("createTransfer", () => {
  it("sends the decimal amount string unchanged", async () => {
    await withFetch(async (url, options) => {
      assert.equal(url, "http://localhost:8000/transfers");
      assert.equal(options.method, "POST");
      assert.deepEqual(JSON.parse(options.body), {
        customerId: 1,
        recipientId: 2,
        amount: "100.50",
      });
      return new Response(JSON.stringify({ id: 12, status: "PENDING" }), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      });
    }, async () => {
      const transfer = await createTransfer({
        customerId: 1,
        recipientId: 2,
        amount: "100.50",
      });
      assert.equal(transfer.status, "PENDING");
    });
  });

  it("shows the API error message for a conflict response", async () => {
    await withFetch(
      async () =>
        new Response(JSON.stringify({ error: "Only a PENDING transfer can be cancelled" }), {
          status: 409,
          headers: { "Content-Type": "application/json" },
        }),
      async () => {
        await assert.rejects(
          createTransfer({ customerId: 1, recipientId: 2, amount: "10.00" }),
          /Only a PENDING transfer can be cancelled/,
        );
      },
    );
  });

  it("turns a network failure into a readable connection message", async () => {
    await withFetch(
      async () => {
        throw new TypeError("connection refused");
      },
      async () => {
        await assert.rejects(
          createTransfer({ customerId: 1, recipientId: 2, amount: "10.00" }),
          /unable to reach/i,
        );
      },
    );
  });
});
