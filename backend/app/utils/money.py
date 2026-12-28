"""Decimal-safe money handling for financial operations"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Union


def to_decimal(value: Union[str, int, float, Decimal]) -> Decimal:
    """Convert value to Decimal safely"""
    return Decimal(str(value))


def money_add(*values: Union[str, int, float, Decimal]) -> Decimal:
    """Add money values and return rounded to 2 decimal places"""
    return sum(to_decimal(v) for v in values).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def money_subtract(a: Union[str, int, float, Decimal], b: Union[str, int, float, Decimal]) -> Decimal:
    """Subtract money values and return rounded to 2 decimal places"""
    result = to_decimal(a) - to_decimal(b)
    return result.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def money_multiply(value: Union[str, int, float, Decimal], multiplier: Union[str, int, float, Decimal]) -> Decimal:
    """Multiply money value and return rounded to 2 decimal places"""
    result = to_decimal(value) * to_decimal(multiplier)
    return result.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def money_divide(value: Union[str, int, float, Decimal], divisor: Union[str, int, float, Decimal]) -> Decimal:
    """Divide money value and return rounded to 2 decimal places"""
    result = to_decimal(value) / to_decimal(divisor)
    return result.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def money_compare(a: Union[str, int, float, Decimal], b: Union[str, int, float, Decimal]) -> int:
    """Compare two money values. Returns -1, 0, or 1"""
    da, db = to_decimal(a), to_decimal(b)
    if da < db:
        return -1
    elif da > db:
        return 1
    return 0


def money_abs(value: Union[str, int, float, Decimal]) -> Decimal:
    """Return absolute value of money"""
    return abs(to_decimal(value))