"""Entity and taxonomy lookup contracts."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DonorOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str
    aliases: list[str] = []
    createdAt: datetime | None = None


class GeographyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    code: str
    codeSystem: str = Field(validation_alias="code_system")
    name: str
    createdAt: datetime | None = Field(default=None, validation_alias="created_at")


class CrisisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    code: str | None = None
    createdAt: datetime | None = Field(default=None, validation_alias="created_at")


class SectorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    name: str
    taxonomyVersion: str = Field(validation_alias="taxonomy_version")
    createdAt: datetime | None = Field(default=None, validation_alias="created_at")


class EntityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    aliases: list[str] = []


class GeographyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    codeSystem: str = "ISO3166-1"
    name: str


class CrisisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    code: str | None = None
