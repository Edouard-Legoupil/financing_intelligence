"""Duplicate candidate generation and scoring (spec 7.5, FR-DED-001..006).

Scoring is deterministic and feature-transparent: every suggestion carries the
features that contributed so analysts can audit why two records were proposed
as duplicates. Exact content or URL duplicates may be linked automatically.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from financing_intelligence.config import get_settings
from financing_intelligence.domain.entity_resolution import name_similarity, token_set


@dataclass
class DuplicateFeatures:
    url_match: bool = False
    content_hash_match: bool = False
    donor_match: bool = False
    amount_currency_match: bool = False
    date_proximity_match: bool = False
    title_similarity: float = 0.0

    def to_dict(self) -> dict[str, object]:
        return {
            "url_match": self.url_match,
            "content_hash_match": self.content_hash_match,
            "donor_match": self.donor_match,
            "amount_currency_match": self.amount_currency_match,
            "date_proximity_match": self.date_proximity_match,
            "title_similarity": round(self.title_similarity, 4),
        }


@dataclass
class DuplicateScore:
    score: float
    features: DuplicateFeatures = field(default_factory=DuplicateFeatures)

    @property
    def is_exact(self) -> bool:
        return self.features.url_match or self.features.content_hash_match

    def to_dict(self) -> dict[str, object]:
        return {"score": round(self.score, 4), "features": self.features.to_dict()}


@dataclass(frozen=True)
class EventFingerprint:
    """The comparable fields used during candidate generation."""

    url: str | None = None
    content_hash: str | None = None
    title: str | None = None
    announcement_date: date | None = None
    amount_value: str | None = None
    currency: str | None = None
    donor_names: tuple[str, ...] = ()


def _donors_overlap(a: tuple[str, ...], b: tuple[str, ...]) -> bool:
    if not a or not b:
        return False
    for left in a:
        for right in b:
            if name_similarity(left, right) >= 0.9:
                return True
    return False


def score_duplicate(left: EventFingerprint, right: EventFingerprint) -> DuplicateScore:
    features = DuplicateFeatures()

    if left.url and right.url and left.url == right.url:
        features.url_match = True
        return DuplicateScore(1.0, features)

    if left.content_hash and right.content_hash and left.content_hash == right.content_hash:
        features.content_hash_match = True
        return DuplicateScore(1.0, features)

    weights = {
        "donor": 0.35,
        "amount_currency": 0.30,
        "date": 0.20,
        "title": 0.15,
    }
    score = 0.0

    if _donors_overlap(left.donor_names, right.donor_names):
        features.donor_match = True
        score += weights["donor"]

    if (
        left.amount_value
        and right.amount_value
        and left.amount_value == right.amount_value
        and left.currency
        and right.currency
        and left.currency == right.currency
    ):
        features.amount_currency_match = True
        score += weights["amount_currency"]

    if left.announcement_date and right.announcement_date:
        delta = abs((left.announcement_date - right.announcement_date).days)
        if delta <= 14:
            features.date_proximity_match = True
            score += weights["date"] * (1.0 - delta / 15.0)

    if left.title and right.title:
        features.title_similarity = _title_similarity(left.title, right.title)
        score += weights["title"] * features.title_similarity

    return DuplicateScore(round(min(score, 0.999), 4), features)


def _title_similarity(a: str, b: str) -> float:
    tokens_a = token_set(a)
    tokens_b = token_set(b)
    if not tokens_a or not tokens_b:
        return 0.0
    return len(tokens_a & tokens_b) / len(tokens_a | tokens_b)


def date_window(days: int) -> timedelta:
    return timedelta(days=days)


def classify_duplicate(score: DuplicateScore) -> str:
    """Map a score to auto-link, review, or not-a-duplicate."""
    settings = get_settings()
    if score.is_exact or score.score >= settings.duplicate_auto_link_threshold:
        return "auto_link"
    if score.score >= settings.duplicate_review_threshold:
        return "review"
    return "ignore"
