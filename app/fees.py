from decimal import Decimal, ROUND_HALF_EVEN

# ---- Business constants (single source of truth) ---------------------
MIN_AMOUNT = Decimal("10.00")
MAX_AMOUNT = Decimal("1000.00")
MIN_FEE    = Decimal("2.00")
FEE_RATE   = Decimal("0.03")

# Quantizer used for rounding to 2 decimal places.
_CENTS = Decimal("0.01")


def _to_decimal(value) -> Decimal:
    """Convert an int or numeric string to Decimal.

    Floats are rejected on purpose: Decimal(0.1) captures the float's
    binary error (0.1000000000000000055511...), which corrupts money math.
    Use Decimal(str(0.1)) — or just pass a string/int from the caller.
    """
    if isinstance(value, Decimal):
        return value
    if isinstance(value, float):
        raise TypeError(
            "Floats are not allowed for money. Pass Decimal, int, or str."
        )
    return Decimal(str(value))


def validate_amount(amount):
    """Return None if amount is valid for a transfer, else an error string."""
    try:
        amt = _to_decimal(amount)
    except (TypeError, ValueError, ArithmeticError):
        return "amount must be a numeric value"

    if amt < MIN_AMOUNT:
        return f"amount must be at least {MIN_AMOUNT}"
    if amt > MAX_AMOUNT:
        return f"amount must be at most {MAX_AMOUNT}"
    return None


def calculate_fee(amount) -> Decimal:
    """Fee = max(3% of amount rounded HALF_EVEN to 2dp, 2.00).

    Assumes amount has already been validated via validate_amount().
    Rounds with ROUND_HALF_EVEN (banker's rounding) — the standard for
    financial amounts, since it avoids upward bias on ties.
    """
    amt = _to_decimal(amount)
    raw_fee = (amt * FEE_RATE).quantize(_CENTS, rounding=ROUND_HALF_EVEN)
    return max(raw_fee, MIN_FEE)


def calculate_total(amount) -> Decimal:
    """Return amount + fee, rounded to 2dp. For clarity at call sites."""
    amt = _to_decimal(amount)
    return (amt + calculate_fee(amt)).quantize(_CENTS, rounding=ROUND_HALF_EVEN)

