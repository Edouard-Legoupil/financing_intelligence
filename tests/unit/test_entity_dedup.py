"""Unit tests for entity resolution and deduplication scoring."""

from __future__ import annotations

from datetime import date

from financing_intelligence.domain.dedup import EventFingerprint, score_duplicate
from financing_intelligence.domain.entity_resolution import EntityCandidate, resolve_entity


def test_exact_alias_resolves():
    candidates = [EntityCandidate("1", "European Union", ("EU", "European Commission"))]
    match = resolve_entity("EU", candidates)
    assert match.resolved
    assert match.entity_id == "1"


def test_similar_name_resolves_above_threshold():
    candidates = [EntityCandidate("1", "European Union", ())]
    match = resolve_entity("European Union (EU)", candidates)
    assert match.resolved


def test_unrelated_name_unresolved():
    candidates = [EntityCandidate("1", "European Union", ())]
    match = resolve_entity("Government of Japan", candidates)
    assert not match.resolved
    assert match.entity_id is None


def test_exact_url_is_exact_duplicate():
    left = EventFingerprint(url="https://example.org/a")
    right = EventFingerprint(url="https://example.org/a")
    score = score_duplicate(left, right)
    assert score.is_exact
    assert score.score == 1.0


def test_donor_amount_currency_match_scores_high():
    left = EventFingerprint(
        announcement_date=date(2026, 8, 28),
        amount_value="25000000",
        currency="EUR",
        donor_names=("European Union",),
    )
    right = EventFingerprint(
        announcement_date=date(2026, 8, 28),
        amount_value="25000000",
        currency="EUR",
        donor_names=("European Union",),
    )
    score = score_duplicate(left, right)
    assert score.features.donor_match
    assert score.features.amount_currency_match
    assert score.score > 0.6
