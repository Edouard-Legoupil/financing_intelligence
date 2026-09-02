"""Unit tests for confidence aggregation (spec 8.4)."""

from __future__ import annotations

from financing_intelligence.domain.confidence import aggregate_confidence
from financing_intelligence.domain.enums import ConfidenceLabel


def test_high_confidence_label():
    score = aggregate_confidence(0.95, 0.95, 0.9, 0.95)
    assert score.overall > 0.9
    assert score.label() is ConfidenceLabel.HIGH


def test_missing_evidence_lowers_confidence():
    full = aggregate_confidence(0.9, 0.9, 0.8, 0.8)
    missing = aggregate_confidence(0.9, None, 0.8, 0.8)
    assert missing.overall < full.overall


def test_confidence_clamped_to_unit_interval():
    score = aggregate_confidence(2.0, -1.0, 0.5, 0.5)
    assert 0.0 <= score.overall <= 1.0


def test_label_thresholds():
    assert (
        aggregate_confidence(0.9, 0.9, 0.9, 0.9).label(high=0.85, medium=0.65)
        is ConfidenceLabel.HIGH
    )
    assert (
        aggregate_confidence(0.7, 0.7, 0.7, 0.7).label(high=0.85, medium=0.65)
        is ConfidenceLabel.MEDIUM
    )
    assert (
        aggregate_confidence(0.4, 0.4, 0.4, 0.4).label(high=0.85, medium=0.65)
        is ConfidenceLabel.LOW
    )
