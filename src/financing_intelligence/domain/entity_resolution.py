"""Deterministic entity resolution helpers (spec 7.4).

Name matching combines exact normalized-alias matching with a token-level
similarity. Scores above the configured auto-match threshold may be accepted
automatically; scores between the review and auto thresholds enter review;
anything below is treated as unresolved.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from financing_intelligence.config import get_settings

_NON_ALNUM = re.compile(r"[^a-z0-9\s]+", re.UNICODE)
_WS = re.compile(r"\s+")


def normalize_name(name: str) -> str:
    lowered = name.lower()
    lowered = _NON_ALNUM.sub(" ", lowered)
    return _WS.sub(" ", lowered).strip()


def token_set(name: str) -> set[str]:
    normalized = normalize_name(name)
    return set(normalized.split()) if normalized else set()


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    if not union:
        return 0.0
    return len(a & b) / len(union)


def name_similarity(left: str, right: str) -> float:
    a = normalize_name(left)
    b = normalize_name(right)
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    # Whole token-sequence containment (e.g. "European Union (EU)" contains
    # "european union") is a strong signal short of an exact match.
    if a in b or b in a:
        return 0.95
    return jaccard(token_set(a), token_set(b))


@dataclass(frozen=True)
class EntityCandidate:
    entity_id: str
    name: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class EntityMatch:
    entity_id: str | None
    score: float
    resolved: bool
    needs_review: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "entity_id": self.entity_id,
            "score": self.score,
            "resolved": self.resolved,
            "needs_review": self.needs_review,
        }


def resolve_entity(name: str, candidates: list[EntityCandidate]) -> EntityMatch:
    """Return the best entity match for a source mention."""
    settings = get_settings()
    best_id: str | None = None
    best_score = 0.0

    target = normalize_name(name)
    if not target:
        return EntityMatch(None, 0.0, False, False)

    for candidate in candidates:
        names = [candidate.name, *candidate.aliases]
        for candidate_name in names:
            score = name_similarity(name, candidate_name)
            if score > best_score:
                best_score = score
                best_id = candidate.entity_id

    resolved = best_score >= settings.entity_auto_match_threshold and best_id is not None
    needs_review = (
        settings.entity_review_threshold <= best_score < settings.entity_auto_match_threshold
    )
    return EntityMatch(best_id if resolved else None, best_score, resolved, needs_review)
