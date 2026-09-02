"""Domain package.

Pure domain rules: enums, taxonomies, validation, confidence, entity
resolution, and deduplication. This package has no web or persistence
dependencies and can be unit-tested in isolation.
"""

from financing_intelligence.domain.enums import (
    AuditAction,
    ConfidenceLabel,
    ConnectorType,
    DatePrecision,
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
    Relevance,
    RetrievalStatus,
    ReviewActionType,
    ReviewState,
    SourceTrustTier,
    SubscriptionFrequency,
)

__all__ = [
    "AuditAction",
    "ConfidenceLabel",
    "ConnectorType",
    "DatePrecision",
    "DeliveryChannel",
    "DeliveryStatus",
    "DigestStatus",
    "DocumentStatus",
    "DuplicateStatus",
    "EventType",
    "LifecycleStatus",
    "PartyRole",
    "ProcessingStatus",
    "PublicationState",
    "Relevance",
    "RetrievalStatus",
    "ReviewActionType",
    "ReviewState",
    "SourceTrustTier",
    "SubscriptionFrequency",
]
