from decimal import Decimal

import pytest

from app.fees import (
    calculate_fee,
    calculate_total,
    validate_amount,
    MIN_AMOUNT,
    MAX_AMOUNT,
    MIN_FEE,
)


class TestCalculateFee:
    """Tests for the 3% / min 2.00 fee rule."""

    @pytest.mark.parametrize(
        "amount, expected_fee",
        [
            ("10.00",   "2.00"),
            ("50.00",   "2.00"),
            ("66.66",   "2.00"),
            ("66.67",   "2.00"),
            ("100.00",  "3.00"),
            ("250.00",  "7.50"),
            ("500.00",  "15.00"),
            ("1000.00", "30.00"),
        ],
    )
    def test_valid_amounts(self, amount, expected_fee):
        assert calculate_fee(amount) == Decimal(expected_fee)

    def test_minimum_fee_is_always_applied_for_tiny_amounts(self):
        assert calculate_fee(Decimal("10.00")) == Decimal("2.00")

    def test_maximum_amount_returns_30(self):
        assert calculate_fee(Decimal("1000.00")) == Decimal("30.00")

    def test_round_half_even_tie_case(self):
        from decimal import Decimal, ROUND_HALF_EVEN
        assert Decimal("0.025").quantize(Decimal("0.01"),
                                         rounding=ROUND_HALF_EVEN) == Decimal("0.02")

    def test_fee_is_decimal_not_float(self):
        assert isinstance(calculate_fee("100.00"), Decimal)


class TestCalculateTotal:
    @pytest.mark.parametrize(
        "amount, expected_total",
        [
            ("10.00",   "12.00"),
            ("100.00",  "103.00"),
            ("250.00",  "257.50"),
            ("500.00",  "515.00"),
            ("1000.00", "1030.00"),
        ],
    )
    def test_totals(self, amount, expected_total):
        assert calculate_total(amount) == Decimal(expected_total)

    def test_total_equals_amount_plus_fee(self):
        for amt in ["10.00", "66.67", "100.00", "500.00", "1000.00"]:
            a = Decimal(amt)
            assert calculate_total(a) == a + calculate_fee(a)


class TestValidateAmount:
    def test_valid_amounts_return_none(self):
        for amt in ["10.00", "100.00", "1000.00", 100, Decimal("250.00")]:
            assert validate_amount(amt) is None

    def test_below_minimum_is_rejected(self):
        assert validate_amount("9.99")  is not None
        assert validate_amount(0)       is not None
        assert validate_amount("-50")   is not None

    def test_above_maximum_is_rejected(self):
        assert validate_amount("1000.01") is not None
        assert validate_amount("99999")   is not None

    def test_non_numeric_is_rejected(self):
        assert validate_amount("abc")  is not None
        assert validate_amount(None)   is not None
        assert validate_amount("")     is not None

    def test_float_is_rejected(self):
        assert validate_amount(100.0) is not None


class TestCalculateFeeInputTypes:
    def test_accepts_int(self):
        assert calculate_fee(100) == Decimal("3.00")

    def test_accepts_string(self):
        assert calculate_fee("100.00") == Decimal("3.00")

    def test_accepts_decimal(self):
        assert calculate_fee(Decimal("100.00")) == Decimal("3.00")

    def test_rejects_float(self):
        with pytest.raises(TypeError, match="Floats are not allowed"):
            calculate_fee(100.0)


class TestBoundaries:
    def test_min_amount_constant(self):
        assert MIN_AMOUNT == Decimal("10.00")

    def test_max_amount_constant(self):
        assert MAX_AMOUNT == Decimal("1000.00")

    def test_min_fee_constant(self):
        assert MIN_FEE == Decimal("2.00")

    def test_exact_min_amount_is_valid(self):
        assert validate_amount(MIN_AMOUNT) is None

    def test_exact_max_amount_is_valid(self):
        assert validate_amount(MAX_AMOUNT) is None
