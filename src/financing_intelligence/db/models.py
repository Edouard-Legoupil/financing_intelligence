"""Operational relational model (spec 9.2, 9.3).

The operational repository uses Azure Database for PostgreSQL in production and
SQLite for local development and tests. Column types are chosen to be portable
across both engines (String UUIDs, Decimal Numeric, JSON, string-backed Enums).
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from financing_intelligence.db.base import (
    Base,
    TimestampMixin,
    UTCDateTime,
    UUIDPrimaryKeyMixin,
    enum_column,
    utc_now,
)
from financing_intelligence.domain.enums import (
    AuditAction,
    ConnectorType,
    DeliveryChannel,
    DeliveryStatus,
    DigestStatus,
    DocumentStatus,
    DuplicateStatus,
    EventType,
    LifecycleStatus,
    PartyRole,
    ProcessingStatus,
    PublicationState,
    RetrievalStatus,
    ReviewActionType,
    ReviewState,
    SourceTrustTier,
    SubscriptionFrequency,
)

UUID = String(36)


class Source(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sources"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    connector_type: Mapped[ConnectorType] = mapped_column(
        enum_column(ConnectorType, length=40), nullable=False
    )
    schedule: Mapped[str | None] = mapped_column(String(255))
    trust_tier: Mapped[SourceTrustTier] = mapped_column(
        enum_column(SourceTrustTier, length=40),
        nullable=False,
        default=SourceTrustTier.MEDIA_SECONDARY,
    )
    language_hints: Mapped[list[str] | None] = mapped_column(JSON)
    rate_limit: Mapped[str | None] = mapped_column(String(255))
    terms_notes: Mapped[str | None] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_success_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    last_failure_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    consecutive_failures: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    runs: Mapped[list[SourceRun]] = relationship(back_populates="source")


class SourceRun(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "source_runs"

    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"), nullable=False, index=True)
    status: Mapped[ProcessingStatus] = mapped_column(
        enum_column(ProcessingStatus, length=20), default=ProcessingStatus.PENDING, nullable=False
    )
    triggered_by: Mapped[str | None] = mapped_column(String(255))
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    documents_discovered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error: Mapped[str | None] = mapped_column(Text)

    source: Mapped[Source] = relationship(back_populates="runs")
    retrievals: Mapped[list[Retrieval]] = relationship(back_populates="source_run")


class Retrieval(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "retrievals"

    source_run_id: Mapped[str] = mapped_column(
        ForeignKey("source_runs.id"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    canonical_url: Mapped[str | None] = mapped_column(String(2048))
    status: Mapped[RetrievalStatus] = mapped_column(
        enum_column(RetrievalStatus, length=20), default=RetrievalStatus.SUCCESS, nullable=False
    )
    status_code: Mapped[int | None] = mapped_column(Integer)
    content_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    headers: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)
    retrieved_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    source_run: Mapped[SourceRun] = relationship(back_populates="retrievals")
    documents: Mapped[list[Document]] = relationship(back_populates="retrieval")


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    source_id: Mapped[str] = mapped_column(ForeignKey("sources.id"), nullable=False, index=True)
    retrieval_id: Mapped[str | None] = mapped_column(ForeignKey("retrievals.id"))
    canonical_url: Mapped[str | None] = mapped_column(String(2048), index=True)
    title: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str | None] = mapped_column(String(16))
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content_type: Mapped[str | None] = mapped_column(String(255))
    size_bytes: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[DocumentStatus] = mapped_column(
        enum_column(DocumentStatus, length=30), default=DocumentStatus.RETRIEVED, nullable=False
    )
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    source: Mapped[Source] = relationship()
    retrieval: Mapped[Retrieval | None] = relationship(back_populates="documents")
    versions: Mapped[list[DocumentVersion]] = relationship(back_populates="document")
    processing_runs: Mapped[list[ProcessingRun]] = relationship(back_populates="document")


class DocumentVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "document_versions"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    storage_uri: Mapped[str] = mapped_column(String(2048), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    document: Mapped[Document] = relationship(back_populates="versions")
    __table_args__ = (UniqueConstraint("document_id", "version", name="uq_document_version"),)


class ProcessingRun(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "processing_runs"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False, index=True)
    status: Mapped[ProcessingStatus] = mapped_column(
        enum_column(ProcessingStatus, length=20), default=ProcessingStatus.PENDING, nullable=False
    )
    pipeline_version: Mapped[str | None] = mapped_column(String(64))
    started_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    finished_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    error: Mapped[str | None] = mapped_column(Text)

    document: Mapped[Document] = relationship(back_populates="processing_runs")
    model_runs: Mapped[list[ModelRun]] = relationship(back_populates="processing_run")


class ModelRun(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "model_runs"

    processing_run_id: Mapped[str] = mapped_column(
        ForeignKey("processing_runs.id"), nullable=False, index=True
    )
    stage: Mapped[str] = mapped_column(String(64), nullable=False)
    model_deployment: Mapped[str | None] = mapped_column(String(255))
    prompt_version: Mapped[str | None] = mapped_column(String(64))
    parameters: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    response: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    latency_ms: Mapped[int | None] = mapped_column(Integer)
    token_usage: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    processing_run: Mapped[ProcessingRun] = relationship(back_populates="model_runs")


class FundingEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "funding_events"

    canonical_event_id: Mapped[str | None] = mapped_column(
        ForeignKey("funding_events.id"), nullable=True, index=True
    )
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    event_type: Mapped[EventType] = mapped_column(
        enum_column(EventType, length=40), default=EventType.NEW_FUNDING, nullable=False
    )
    title: Mapped[str | None] = mapped_column(Text)
    announcement_date: Mapped[date | None] = mapped_column(Date)
    announcement_date_precision: Mapped[str] = mapped_column(
        String(16), default="day", nullable=False
    )
    effective_date: Mapped[date | None] = mapped_column(Date)
    effective_date_precision: Mapped[str | None] = mapped_column(String(16))
    amount_value: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    amount_min: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    amount_max: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    currency: Mapped[str | None] = mapped_column(String(8))
    amount_usd: Mapped[Decimal | None] = mapped_column(Numeric(30, 6))
    exchange_rate_id: Mapped[str | None] = mapped_column(ForeignKey("exchange_rates.id"))
    status_normalized: Mapped[LifecycleStatus | None] = mapped_column(
        enum_column(LifecycleStatus, length=30)
    )
    status_source_text: Mapped[str | None] = mapped_column(Text)
    modality_normalized: Mapped[str | None] = mapped_column(String(64))
    modality_source_text: Mapped[str | None] = mapped_column(Text)
    source_url: Mapped[str | None] = mapped_column(String(2048))
    review_state: Mapped[ReviewState] = mapped_column(
        enum_column(ReviewState, length=30), default=ReviewState.PROPOSED, nullable=False
    )
    publication_state: Mapped[PublicationState] = mapped_column(
        enum_column(PublicationState, length=30), default=PublicationState.DRAFT, nullable=False
    )
    overall_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    model_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    evidence_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    entity_resolution_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    source_confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duplicate_confidence: Mapped[float | None] = mapped_column(Float)
    validation_errors: Mapped[list[dict[str, Any]] | None] = mapped_column(JSON)
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    canonical_event: Mapped[FundingEvent | None] = relationship(remote_side="FundingEvent.id")
    parties: Mapped[list[FundingEventParty]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    geographies: Mapped[list[FundingEventGeography]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    crises: Mapped[list[FundingEventCrisis]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    sectors: Mapped[list[FundingEventSector]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    relations: Mapped[list[FundingEventRelation]] = relationship(
        back_populates="event",
        foreign_keys="FundingEventRelation.event_id",
        cascade="all, delete-orphan",
    )
    evidence_spans: Mapped[list[EvidenceSpan]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )
    versions: Mapped[list[FundingEventVersion]] = relationship(
        back_populates="event", cascade="all, delete-orphan"
    )


class FundingEventVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_versions"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_by: Mapped[str | None] = mapped_column(String(255))
    change_reason: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    event: Mapped[FundingEvent] = relationship(back_populates="versions")
    __table_args__ = (UniqueConstraint("event_id", "version", name="uq_event_version"),)


class FundingEventParty(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_parties"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    role: Mapped[PartyRole] = mapped_column(enum_column(PartyRole, length=40), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)  # donor | recipient
    entity_id: Mapped[str | None] = mapped_column(UUID, index=True)
    name: Mapped[str] = mapped_column(String(512), nullable=False)
    source_text: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    event: Mapped[FundingEvent] = relationship(back_populates="parties")


class FundingEventGeography(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_geographies"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    geography_id: Mapped[str | None] = mapped_column(ForeignKey("geographies.id"), index=True)
    source_text: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    event: Mapped[FundingEvent] = relationship(back_populates="geographies")
    geography: Mapped[Geography | None] = relationship()


class FundingEventCrisis(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_crises"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    crisis_id: Mapped[str | None] = mapped_column(ForeignKey("crises.id"), index=True)
    source_text: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    event: Mapped[FundingEvent] = relationship(back_populates="crises")
    crisis: Mapped[Crisis | None] = relationship()


class FundingEventSector(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_sectors"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    sector_id: Mapped[str | None] = mapped_column(ForeignKey("sectors.id"), index=True)
    weight: Mapped[float | None] = mapped_column(Float)
    source_text: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    event: Mapped[FundingEvent] = relationship(back_populates="sectors")
    sector: Mapped[Sector | None] = relationship()


class FundingEventRelation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "funding_event_relations"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    related_event_id: Mapped[str] = mapped_column(ForeignKey("funding_events.id"), nullable=False)
    relation_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # package_of | component_of | supersedes | related

    event: Mapped[FundingEvent] = relationship(foreign_keys=[event_id], back_populates="relations")
    related_event: Mapped[FundingEvent] = relationship(foreign_keys=[related_event_id])


class Donor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "donors"

    canonical_name: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)


class Recipient(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "recipients"

    canonical_name: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)


class EntityAlias(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "entity_aliases"

    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)  # donor | recipient
    entity_id: Mapped[str] = mapped_column(UUID, nullable=False, index=True)
    alias: Mapped[str] = mapped_column(String(512), nullable=False)
    language: Mapped[str | None] = mapped_column(String(16))
    source_id: Mapped[str | None] = mapped_column(ForeignKey("sources.id"))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    __table_args__ = (
        Index("ix_entity_alias_entity", "entity_type", "entity_id"),
        UniqueConstraint("entity_type", "alias", name="uq_entity_alias"),
    )


class Crisis(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "crises"

    name: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    code: Mapped[str | None] = mapped_column(String(64), index=True)


class Geography(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "geographies"

    code: Mapped[str] = mapped_column(String(64), nullable=False)
    code_system: Mapped[str] = mapped_column(String(32), nullable=False, default="ISO3166-1")
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    __table_args__ = (UniqueConstraint("code", "code_system", name="uq_geography_code"),)


class Sector(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sectors"

    name: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    taxonomy_version: Mapped[str] = mapped_column(String(32), default="1.0", nullable=False)


class EvidenceSpan(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "evidence_spans"

    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"), nullable=False, index=True)
    funding_event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    field_name: Mapped[str | None] = mapped_column(String(64))
    page_number: Mapped[int | None] = mapped_column(Integer)
    block_id: Mapped[str | None] = mapped_column(String(128))
    start_offset: Mapped[int | None] = mapped_column(Integer)
    end_offset: Mapped[int | None] = mapped_column(Integer)
    quote: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str | None] = mapped_column(String(16))

    document: Mapped[Document] = relationship()
    event: Mapped[FundingEvent] = relationship(back_populates="evidence_spans")


class DuplicateCandidate(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "duplicate_candidates"

    event_a_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    event_b_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    features: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[DuplicateStatus] = mapped_column(
        enum_column(DuplicateStatus, length=20), default=DuplicateStatus.PROPOSED, nullable=False
    )
    resolution: Mapped[str | None] = mapped_column(String(32))
    resolved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    resolved_by: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)


class Review(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "reviews"

    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    action: Mapped[ReviewActionType] = mapped_column(
        enum_column(ReviewActionType, length=40), nullable=False
    )
    reason: Mapped[str | None] = mapped_column(Text)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    reviewer_id: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    changes: Mapped[list[ReviewChange]] = relationship(
        back_populates="review", cascade="all, delete-orphan"
    )


class ReviewChange(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "review_changes"

    review_id: Mapped[str] = mapped_column(ForeignKey("reviews.id"), nullable=False, index=True)
    field_name: Mapped[str] = mapped_column(String(128), nullable=False)
    old_value: Mapped[str | None] = mapped_column(Text)
    new_value: Mapped[str | None] = mapped_column(Text)

    review: Mapped[Review] = relationship(back_populates="changes")


class AlertSubscription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "alert_subscriptions"

    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    frequency: Mapped[SubscriptionFrequency] = mapped_column(
        enum_column(SubscriptionFrequency, length=30),
        default=SubscriptionFrequency.IMMEDIATE,
        nullable=False,
    )
    channels: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    filters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class AlertDelivery(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "alert_deliveries"

    subscription_id: Mapped[str] = mapped_column(
        ForeignKey("alert_subscriptions.id"), nullable=False, index=True
    )
    event_id: Mapped[str] = mapped_column(
        ForeignKey("funding_events.id"), nullable=False, index=True
    )
    event_version: Mapped[int] = mapped_column(Integer, nullable=False)
    channel: Mapped[DeliveryChannel] = mapped_column(
        enum_column(DeliveryChannel, length=20), nullable=False
    )
    status: Mapped[DeliveryStatus] = mapped_column(
        enum_column(DeliveryStatus, length=20), default=DeliveryStatus.PENDING, nullable=False
    )
    idempotency_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    delivered_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    subscription: Mapped[AlertSubscription] = relationship()


class Digest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "digests"

    title: Mapped[str] = mapped_column(String(512), nullable=False)
    date_from: Mapped[date] = mapped_column(Date, nullable=False)
    date_to: Mapped[date] = mapped_column(Date, nullable=False)
    audience: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[DigestStatus] = mapped_column(
        enum_column(DigestStatus, length=20), default=DigestStatus.DRAFT, nullable=False
    )
    created_by: Mapped[str | None] = mapped_column(String(255))
    approved_at: Mapped[datetime | None] = mapped_column(UTCDateTime())
    approved_by: Mapped[str | None] = mapped_column(String(255))
    published_at: Mapped[datetime | None] = mapped_column(UTCDateTime())

    versions: Mapped[list[DigestVersion]] = relationship(
        back_populates="digest", cascade="all, delete-orphan"
    )


class DigestVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "digest_versions"

    digest_id: Mapped[str] = mapped_column(ForeignKey("digests.id"), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    references: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_by: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    digest: Mapped[Digest] = relationship(back_populates="versions")
    __table_args__ = (UniqueConstraint("digest_id", "version", name="uq_digest_version"),)


class AuditEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "audit_events"

    actor_id: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[AuditAction] = mapped_column(enum_column(AuditAction, length=40), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(128), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(UUID, index=True)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    reason: Mapped[str | None] = mapped_column(Text)
    correlation_id: Mapped[str | None] = mapped_column(String(255), index=True)
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime, default=utc_now, nullable=False, index=True
    )


class TaxonomyVersion(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "taxonomy_versions"

    taxonomy_name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    values: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    __table_args__ = (UniqueConstraint("taxonomy_name", "version", name="uq_taxonomy_version"),)


class ExchangeRate(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "exchange_rates"

    base_currency: Mapped[str] = mapped_column(String(8), nullable=False)
    quote_currency: Mapped[str] = mapped_column(String(8), nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(30, 12), nullable=False)
    rate_date: Mapped[date] = mapped_column(Date, nullable=False)
    provider: Mapped[str] = mapped_column(String(255), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utc_now, nullable=False)

    __table_args__ = (
        UniqueConstraint("base_currency", "quote_currency", "rate_date", name="uq_exchange_rate"),
    )
