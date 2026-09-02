"""Shared contract primitives: money, dates, pagination, problem details."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")


class ORMModel(BaseModel):
    """Base for API models; serializes decimal/date values consistently."""

    model_config = ConfigDict(from_attributes=True, extra="forbid")


class DateValue(BaseModel):
    """A date plus its precision (spec FR-EXT-006)."""

    value: date
    precision: str = "day"


class MoneyValue(BaseModel):
    value: Decimal
    currency: str
    amountUsd: Decimal | None = None
    exchangeRateDate: date | None = None


class ConfidenceBlock(BaseModel):
    overall: float
    label: str
    model: float = 0.0
    evidence: float = 0.0
    entityResolution: float = 0.0
    source: float = 0.0


class Page(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: str | None = None
    total: int | None = None


class ProblemDetails(BaseModel):
    """RFC 7807 problem details."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str | None = None
    correlation_id: str | None = None


class CursorParams(BaseModel):
    limit: int = Field(default=50, ge=1, le=200)
    cursor: str | None = None


class ErrorCode(BaseModel):
    code: str
    message: str
