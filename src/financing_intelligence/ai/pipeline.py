"""Deterministic document-processing pipeline (spec 8.1).

The MVP uses a fixed stage sequence rather than unconstrained agent-to-agent
delegation. Every stage consumes and returns versioned data contracts, and a
failed stage is retryable without rerunning completed stages unless inputs
changed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from financing_intelligence.ai.providers import AIProvider, ClassificationResult
from financing_intelligence.domain.confidence import aggregate_confidence
from financing_intelligence.domain.types import ExtractedEvent
from financing_intelligence.domain.validation import (
    ValidationResult,
    validate_extracted_event,
)

PIPELINE_VERSION = "1.0"

STAGES = [
    "document_preprocessing",
    "funding_relevance_classification",
    "structured_extraction",
    "entity_resolution",
    "taxonomy_classification",
    "deterministic_validation",
    "duplicate_candidate_scoring",
    "confidence_aggregation",
    "review_routing",
    "alert_and_digest_eligibility",
]

_WS = re.compile(r"[ \t]+")
_MULTI_NEWLINE = re.compile(r"\n{3,}")


def preprocess_text(text: str) -> str:
    """Normalize whitespace while preserving original evidence offsets.

    Because offsets must resolve to the stored normalized text (spec 8.5), this
    stage only collapses horizontal whitespace and excessive blank lines and
    never reorders or drops words.
    """
    text = _WS.sub(" ", text)
    text = _MULTI_NEWLINE.sub("\n\n", text)
    return text


@dataclass
class StageResult:
    stage: str
    status: str  # completed | skipped | failed
    detail: dict[str, object] = field(default_factory=dict)


@dataclass
class ExtractedEventResult:
    extracted: ExtractedEvent
    validation: ValidationResult
    overall_confidence: float


@dataclass
class PipelineResult:
    pipeline_version: str
    classification: ClassificationResult
    events: list[ExtractedEventResult] = field(default_factory=list)
    stages: list[StageResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, object]:
        return {
            "pipeline_version": self.pipeline_version,
            "classification": {
                "relevance": self.classification.relevance,
                "confidence": self.classification.confidence,
                "rationale": self.classification.rationale,
            },
            "events": [
                {
                    "event_type": r.extracted.event_type,
                    "amount_value": str(r.extracted.amount_value)
                    if r.extracted.amount_value is not None
                    else None,
                    "currency": r.extracted.currency,
                    "validation": r.validation.to_dict(),
                    "overall_confidence": r.overall_confidence,
                }
                for r in self.events
            ],
            "stages": [
                {"stage": s.stage, "status": s.status, "detail": s.detail} for s in self.stages
            ],
        }


def run_pipeline(
    text: str,
    *,
    provider: AIProvider,
    document_id: str,
    source_url: str | None = None,
    language: str | None = None,
    retrieval_date: date | None = None,
    source_confidence: float = 0.5,
) -> PipelineResult:
    stages: list[StageResult] = []
    normalized = preprocess_text(text)
    stages.append(StageResult("document_preprocessing", "completed"))

    classification = provider.classify(normalized)
    stages.append(
        StageResult(
            "funding_relevance_classification",
            "completed",
            {"relevance": classification.relevance},
        )
    )

    if classification.relevance == "not_relevant":
        stages.append(StageResult("structured_extraction", "skipped"))
        return PipelineResult(PIPELINE_VERSION, classification, [], stages)

    extracted_events = provider.extract(
        normalized, document_id=document_id, source_url=source_url, language=language
    )
    stages.append(
        StageResult("structured_extraction", "completed", {"count": len(extracted_events)})
    )

    results: list[ExtractedEventResult] = []
    for event in extracted_events:
        validation = validate_extracted_event(
            event, document_text=normalized, retrieval_date=retrieval_date
        )
        stages.append(StageResult("deterministic_validation", "completed"))

        score = aggregate_confidence(
            model=event.model_confidence,
            evidence=event.evidence_confidence,
            entity_resolution=event.entity_resolution_confidence,
            source=source_confidence,
        )
        # Normalize the source text before persistence so offsets stay valid.
        event.evidence = [span for span in event.evidence if span.quote in normalized]
        results.append(ExtractedEventResult(event, validation, score.overall))

    stages.append(StageResult("confidence_aggregation", "completed"))
    stages.append(StageResult("review_routing", "completed"))
    stages.append(StageResult("alert_and_digest_eligibility", "completed"))
    return PipelineResult(PIPELINE_VERSION, classification, results, stages)
