const MINIMUM_FEE_CENTS = 200n;
const MINIMUM_AMOUNT_CENTS = 1_000n;
const MAXIMUM_AMOUNT_CENTS = 100_000n;
const AMOUNT_PATTERN = /^(\d+)(?:\.(\d{1,2}))?$/;

function parseCents(amountText) {
  if (typeof amountText !== "string") return null;

  const match = AMOUNT_PATTERN.exec(amountText);
  if (!match) return null;

  const dollars = BigInt(match[1]);
  const centsText = (match[2] ?? "").padEnd(2, "0");
  const cents = dollars * 100n + BigInt(centsText || "0");

  if (cents < MINIMUM_AMOUNT_CENTS || cents > MAXIMUM_AMOUNT_CENTS) {
    return null;
  }

  return cents;
}

function formatCents(cents) {
  const dollars = cents / 100n;
  const remainder = String(cents % 100n).padStart(2, "0");
  return `${dollars}.${remainder}`;
}

/** Return a two-decimal fee estimate, or null when the amount text is invalid. */
export function previewFee(amountText) {
  const amountCents = parseCents(amountText);
  if (amountCents === null) return null;

  // Work in integer cents; adding half the divisor implements ROUND_HALF_UP.
  const percentageFeeCents = (amountCents * 3n + 50n) / 100n;
  const feeCents =
    percentageFeeCents > MINIMUM_FEE_CENTS
      ? percentageFeeCents
      : MINIMUM_FEE_CENTS;

  return {
    amount: formatCents(amountCents),
    fee: formatCents(feeCents),
    total: formatCents(amountCents + feeCents),
  };
}

/** Return the form message for an invalid amount, or an empty string if valid. */
export function getAmountError(amountText) {
  if (amountText === "") return "Enter an amount.";
  if (!AMOUNT_PATTERN.test(amountText)) {
    return "Enter dollars with no more than two decimal places.";
  }
  if (parseCents(amountText) === null) {
    return "Amount must be between USD 10.00 and USD 1,000.00.";
  }
  return "";
}
