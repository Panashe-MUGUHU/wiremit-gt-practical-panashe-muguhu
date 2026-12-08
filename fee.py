"""Exact USD fee calculation for the Wiremit transfer practical."""

from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
MINIMUM_FEE = Decimal("2.00")
FEE_RATE = Decimal("0.03")


def calculate_fee(amount: Decimal | str | int) -> Decimal:
    """Return 3% of amount, rounded to cents, with a USD 2.00 minimum."""
    value = amount if isinstance(amount, Decimal) else Decimal(str(amount))
    if not value.is_finite():
        raise ValueError("Amount must be a finite number")
    fee = (value * FEE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)
    return max(MINIMUM_FEE, fee)
