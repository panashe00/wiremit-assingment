from decimal import Decimal

import pytest

from app.fees import calculate_fee, calculate_total


@pytest.mark.parametrize(
    ("amount", "expected_fee"),
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.66", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("100.50", "3.02"),
        ("1000.00", "30.00"),
    ],
)
def test_calculate_fee_uses_three_percent_and_two_dollar_minimum(amount, expected_fee):
    fee = calculate_fee(amount)

    assert fee == Decimal(expected_fee)
    assert fee.as_tuple().exponent == -2


def test_percentage_starts_to_exceed_minimum_above_crossover():
    crossover = Decimal("2.00") / Decimal("0.03")
    just_below = Decimal("66.666666666666666666")
    just_above = Decimal("66.666666666666666667")

    assert just_below * Decimal("0.03") < Decimal("2.00")
    assert just_above * Decimal("0.03") > Decimal("2.00")
    assert crossover == Decimal("66.66666666666666666666666667")
    assert calculate_fee(just_below) == Decimal("2.00")
    assert calculate_fee(just_above) == Decimal("2.00")


def test_fee_helper_does_not_enforce_api_amount_range():
    assert calculate_fee("9.00") == Decimal("2.00")


@pytest.mark.parametrize(
    ("amount", "expected_fee"),
    [
        (Decimal("100.50"), Decimal("3.02")),
        (100, Decimal("3.00")),
        ("100.00", Decimal("3.00")),
        (100.5, Decimal("3.02")),
    ],
)
def test_calculate_fee_accepts_decimal_integer_string_and_float(amount, expected_fee):
    fee = calculate_fee(amount)

    assert fee == expected_fee
    assert fee.as_tuple().exponent == -2


def test_calculate_fee_uses_half_up_rounding_for_half_cent():
    assert Decimal("100.50") * Decimal("0.03") == Decimal("3.0150")
    assert calculate_fee("100.50") == Decimal("3.02")


def test_calculate_total_returns_amount_fee_and_total_with_two_decimal_places():
    amount, fee, total = calculate_total("100.50")

    assert (amount, fee, total) == (
        Decimal("100.50"),
        Decimal("3.02"),
        Decimal("103.52"),
    )
    assert all(value.as_tuple().exponent == -2 for value in (amount, fee, total))


@pytest.mark.parametrize(
    "amount",
    [
        True,
        None,
        "",
        "not-money",
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_calculate_fee_rejects_invalid_and_non_finite_inputs(amount):
    with pytest.raises(ValueError, match="amount"):
        calculate_fee(amount)


def test_calculate_total_rejects_invalid_amount():
    with pytest.raises(ValueError, match="amount"):
        calculate_total("not-money")


def test_calculate_fee_turns_decimal_overflow_into_value_error():
    with pytest.raises(ValueError, match="amount cannot be represented to cents"):
        calculate_fee(Decimal("1e999999999"))
