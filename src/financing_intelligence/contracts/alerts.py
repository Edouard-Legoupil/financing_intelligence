"""Alert subscription and delivery contracts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AlertSubscriptionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    frequency: str = "immediate"
    channels: list[str] = Field(default_factory=list)
    filters: dict[str, Any] = Field(default_factory=dict)
    active: bool = True


class AlertSubscriptionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    frequency: str | None = None
    channels: list[str] | None = None
    filters: dict[str, Any] | None = None
    active: bool | None = None


class AlertSubscriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    userId: str = Field(validation_alias="user_id")
    name: str
    frequency: str
    channels: list[str]
    filters: dict[str, Any]
    active: bool
    createdAt: datetime = Field(validation_alias="created_at")
    updatedAt: datetime = Field(validation_alias="updated_at")


class AlertTestOut(BaseModel):
    ok: bool
    matchedEventCount: int = 0
    channels: list[str] = []
    error: str | None = None


class AlertDeliveryOut(BaseModel):
    id: str
    subscriptionId: str
    eventId: str
    eventVersion: int
    channel: str
    status: str
    deliveredAt: datetime | None = None
    error: str | None = None
