"""Domain enumerations.

Values are stable, versioned, and referenced across the API, persistence layer,
and evaluation tooling. Do not rename values once released without a migration
and taxonomy version bump.
"""

from __future__ import annotations

from enum import Enum


class StrEnum(str, Enum):
    """String enum whose members compare naturally with strings."""

    def __str__(self) -> str:  # pragma: no cover - trivial
        return str(self.value)


class EventType(StrEnum):
    """Funding event types (spec 5.3)."""

    NEW_FUNDING = "new_funding"
    FUNDING_UPDATE = "funding_update"
    FUNDING_CORRECTION = "funding_correction"
    FUNDING_CANCELLATION = "funding_cancellation"
    MULTI_DONOR_PACKAGE = "multi_donor_package"
    APPEAL_OR_REQUEST = "appeal_or_request"
    OTHER = "other"


class LifecycleStatus(StrEnum):
    """Funding lifecycle status (spec 5.2)."""

    ANNOUNCED = "announced"
    PLEDGED = "pledged"
    COMMITTED = "committed"
    ALLOCATED = "allocated"
    CONTRIBUTED = "contributed"
    DISBURSED = "disbursed"
    RECEIVED = "received"
    CANCELLED = "cancelled"
    REVISED = "revised"
    UNKNOWN = "unknown"


class DatePrecision(StrEnum):
    DAY = "day"
    MONTH = "month"
    YEAR = "year"
    UNKNOWN = "unknown"


class ReviewState(StrEnum):
    """Funding event review state (spec FR-REV-001)."""

    PROPOSED = "proposed"
    NEEDS_REVIEW = "needs_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    PUBLISHED = "published"
    SUPERSEDED = "superseded"
    WITHDRAWN = "withdrawn"


class PublicationState(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    WITHDRAWN = "withdrawn"


class SourceTrustTier(StrEnum):
    """Source authority tiers (spec 5.4)."""

    PRIMARY_AUTHORITATIVE = "primary_authoritative"
    INSTITUTIONAL_SECONDARY = "institutional_secondary"
    MEDIA_SECONDARY = "media_secondary"
    SIGNAL_ONLY = "signal_only"


class ConnectorType(StrEnum):
    HTML = "html"
    RSS = "rss"
    ATOM = "atom"
    PDF = "pdf"
    PRESS_RELEASE = "press_release"


class PartyRole(StrEnum):
    DONOR = "donor"
    RECIPIENT = "recipient"
    IMPLEMENTING_PARTNER = "implementing_partner"


class Relevance(StrEnum):
    RELEVANT = "relevant"
    NOT_RELEVANT = "not_relevant"
    UNCERTAIN = "uncertain"


class ConfidenceLabel(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ReviewActionType(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"
    MERGE = "merge"
    SPLIT = "split"
    REQUEST_REPROCESSING = "request_reprocessing"
    WITHDRAW = "withdraw"
    UNDO_MERGE = "undo_merge"


class ProcessingStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


class RetrievalStatus(StrEnum):
    SUCCESS = "success"
    UNCHANGED = "unchanged"
    FAILED = "failed"
    BLOCKED = "blocked"


class DocumentStatus(StrEnum):
    RETRIEVED = "retrieved"
    TEXT_EXTRACTED = "text_extracted"
    PROCESSED = "processed"
    FAILED = "failed"
    REJECTED = "rejected"


class SubscriptionFrequency(StrEnum):
    IMMEDIATE = "immediate"
    DAILY_SUMMARY = "daily_summary"


class DeliveryChannel(StrEnum):
    EMAIL = "email"
    TEAMS = "teams"


class DeliveryStatus(StrEnum):
    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    SKIPPED = "skipped"


class DigestStatus(StrEnum):
    DRAFT = "draft"
    APPROVED = "approved"
    PUBLISHED = "published"


class DuplicateStatus(StrEnum):
    PROPOSED = "proposed"
    LINKED = "linked"
    REJECTED = "rejected"


class AuditAction(StrEnum):
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    APPROVE = "approve"
    REJECT = "reject"
    MERGE = "merge"
    SPLIT = "split"
    WITHDRAW = "withdraw"
    UNDO_MERGE = "undo_merge"
    PUBLISH = "publish"
    CONFIG_CHANGE = "config_change"
