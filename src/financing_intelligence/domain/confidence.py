"""Field-level and record-level confidence aggregation (spec 8.4).

The aggregation formula is versioned and configurable. Confidence scores are
not objective truth; labels are initial defaults calibrated against the
evaluation set.
"""

from __future__ import annotations

from dataclasses import dataclass

from financing_intelligence.config import get_settings
from financing_intelligence.domain.enums import ConfidenceLabel
from financing_intelligence.domain.money import clamp_confidence

CONFIDENCE_FORMULA_VERSION = "1.0"

# Weights applied to each available component. Missing evidence confidence is
# treated as zero, which naturally lowers overall confidence (evidence before
# inference).
DEFAULT_WEIGHTS = {
    "model": 0.40,
    "evidence": 0.30,
    "entity_resolution": 0.15,
    "source": 0.15,
}


@dataclass(frozen=True)
class ConfidenceScore:
    model: float
    evidence: float
    entity_resolution: float
    source: float
    duplicate: float | None = None
    overall: float = 0.0

    def label(self, high: float = 0.85, medium: float = 0.65) -> ConfidenceLabel:
        if self.overall >= high:
            return ConfidenceLabel.HIGH
        if self.overall >= medium:
            return ConfidenceLabel.MEDIUM
        return ConfidenceLabel.LOW


def aggregate_confidence(
    model: float | None,
    evidence: float | None,
    entity_resolution: float | None,
    source: float | None,
    weights: dict[str, float] | None = None,
) -> ConfidenceScore:
    w = weights or DEFAULT_WEIGHTS
    model_c = clamp_confidence(model)
    evidence_c = clamp_confidence(evidence)
    entity_c = clamp_confidence(entity_resolution)
    source_c = clamp_confidence(source)

    total = (
        w.get("model", 0.4) * model_c
        + w.get("evidence", 0.3) * evidence_c
        + w.get("entity_resolution", 0.15) * entity_c
        + w.get("source", 0.15) * source_c
    )
    # Re-normalize when a component is missing entirely (None input).
    active = 0.0
    if model is not None:
        active += w.get("model", 0.4)
    if evidence is not None:
        active += w.get("evidence", 0.3)
    if entity_resolution is not None:
        active += w.get("entity_resolution", 0.15)
    if source is not None:
        active += w.get("source", 0.15)

    overall = total / active if active > 0 else 0.0
    return ConfidenceScore(
        model=model_c,
        evidence=evidence_c,
        entity_resolution=entity_c,
        source=source_c,
        overall=clamp_confidence(overall),
    )


def confidence_label(overall: float) -> ConfidenceLabel:
    settings = get_settings()
    if overall >= settings.confidence_high:
        return ConfidenceLabel.HIGH
    if overall >= settings.confidence_medium:
        return ConfidenceLabel.MEDIUM
    return ConfidenceLabel.LOW
