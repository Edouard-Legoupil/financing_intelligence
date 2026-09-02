"""Money and date value objects and helpers (spec FR-EXT-006..008, FR-EXT-007).

Monetary values use `Decimal` throughout; binary floating point is never used
for money. Dates are ISO 8601 strings with an explicit precision.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any


def parse_decimal(value: Any) -> Decimal | None:
    """Parse a monetary value into Decimal, returning None when not parseable."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    if isinstance(value, int | float):
        return Decimal(str(value))
    try:
        return Decimal(str(value).strip().replace(",", ""))
    except (InvalidOperation, ValueError):
        return None


def utc_now() -> datetime:
    """UTC timestamp helper; presentation stays at the boundary (spec 19.4)."""
    return datetime.now(timezone.utc)


def today_utc() -> date:
    return utc_now().date()


@dataclass(frozen=True)
class MoneyAmount:
    """A monetary amount expressed in a single currency."""

    value: Decimal
    currency: str

    @classmethod
    def from_raw(cls, value: Any, currency: str | None) -> MoneyAmount | None:
        parsed = parse_decimal(value)
        if parsed is None or currency is None:
            return None
        return cls(parsed, currency.upper())

    def is_non_negative(self) -> bool:
        return self.value >= 0


@dataclass(frozen=True)
class AmountRange:
    """Lower and upper bounds for a stated range (spec FR-EXT-008)."""

    min_value: Decimal
    max_value: Decimal
    currency: str

    @classmethod
    def from_raw(cls, min_value: Any, max_value: Any, currency: str | None) -> AmountRange | None:
        lo = parse_decimal(min_value)
        hi = parse_decimal(max_value)
        if lo is None or hi is None or currency is None:
            return None
        if hi < lo:
            return None
        return cls(lo, hi, currency.upper())

    def is_non_negative(self) -> bool:
        return self.min_value >= 0


def clamp_confidence(value: float | Decimal | None) -> float:
    """Clamp a confidence score to [0, 1], returning 0.0 for missing values."""
    if value is None:
        return 0.0
    return max(0.0, min(1.0, float(value)))
