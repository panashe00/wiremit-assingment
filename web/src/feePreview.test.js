import assert from "node:assert/strict";
import { describe, it } from "node:test";

import { previewFee } from "./feePreview.js";

describe("previewFee", () => {
  it("returns the minimum fee at the lower amount boundary", () => {
    assert.deepEqual(previewFee("10.00"), {
      amount: "10.00",
      fee: "2.00",
      total: "12.00",
    });
  });

  it("returns 3 percent for the upper amount boundary", () => {
    assert.deepEqual(previewFee("1000.00"), {
      amount: "1000.00",
      fee: "30.00",
      total: "1030.00",
    });
  });

  it("keeps the minimum fee at USD 66.66", () => {
    assert.deepEqual(previewFee("66.66"), {
      amount: "66.66",
      fee: "2.00",
      total: "68.66",
    });
  });

  it("rounds the USD 100.50 fee half up to cents", () => {
    assert.deepEqual(previewFee("100.50"), {
      amount: "100.50",
      fee: "3.02",
      total: "103.52",
    });
  });

  it("does not preview empty, malformed, excess precision, or out-of-range input", () => {
    for (const amount of ["", " ", " 10.00", "+10.00", "-10", "1e2", "10.000", "9.99", "1000.01", "abc"]) {
      assert.equal(previewFee(amount), null, `${JSON.stringify(amount)} should be invalid`);
    }
  });
});
