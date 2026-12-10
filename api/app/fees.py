"""Fee calculations for USD transfers."""

from decimal import Decimal, DecimalException, ROUND_HALF_UP


CENT = Decimal("0.01")
FEE_RATE = Decimal("0.03")
MINIMUM_FEE = Decimal("2.00")


def _to_decimal(amount: Decimal | int | str | float) -> Decimal:
    """Convert supported money inputs to a finite Decimal value."""
    if isinstance(amount, bool) or not isinstance(amount, (Decimal, int, str, float)):
        raise ValueError("amount must be a Decimal, int, str, or float")

    try:
        # Converting a float through str avoids copying its binary approximation.
        if isinstance(amount, float):
            value = Decimal(str(amount))
        else:
            value = Decimal(amount)
    except (DecimalException, TypeError, ValueError) as error:
        raise ValueError("amount must be a finite number") from error

    if not value.is_finite():
        raise ValueError("amount must be a finite number")

    return value


def calculate_fee(amount: Decimal | int | str | float) -> Decimal:
    """Return three percent of the amount, with a USD 2.00 minimum."""
    # The API validates the USD 10.00–1,000.00 range; this helper does fee math only.
    value = _to_decimal(amount)

    # The old 0.3 value meant 30%; Decimal("0.03") is the correct 3% rate.
    try:
        percentage_fee = (value * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    except DecimalException as error:
        raise ValueError("amount cannot be represented to cents") from error

    # The old `fee == 2` compared values and never applied the minimum fee.
    fee = max(percentage_fee, MINIMUM_FEE)

    # Python round() drops cents and uses ties-to-even; round money half-up to cents.
    # Decimal keeps the calculation safe from binary floating-point errors.
    return fee


def calculate_total(
    amount: Decimal | int | str | float,
) -> tuple[Decimal, Decimal, Decimal]:
    """Return the amount, fee, and total, each represented to two decimal places."""
    value = _to_decimal(amount)

    try:
        rounded_amount = value.quantize(CENT, rounding=ROUND_HALF_UP)
        fee = calculate_fee(value)
        total = (rounded_amount + fee).quantize(CENT, rounding=ROUND_HALF_UP)
    except DecimalException as error:
        raise ValueError("amount cannot be represented to cents") from error

    return rounded_amount, fee, total
