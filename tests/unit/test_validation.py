"""Unit tests for deterministic validation (spec 8.5)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from financing_intelligence.domain.types import EvidenceSpan, ExtractedEvent
from financing_intelligence.domain.validation import validate_extracted_event


def _event(**kwargs) -> ExtractedEvent:
    defaults = {
        "event_type": "new_funding",
        "currency": "EUR",
        "amount_value": Decimal("25000000"),
        "announcement_date": "2026-08-28",
    }
    defaults.update(kwargs)
    return ExtractedEvent(**defaults)


def test_valid_currency_accepted():
    result = validate_extracted_event(_event(currency="EUR"))
    assert result.is_valid


def test_invalid_currency_rejected():
    result = validate_extracted_event(_event(currency="EURX"))
    assert not result.is_valid
    assert any(i.code == "currency.unknown_code" for i in result.errors)


def test_negative_amount_rejected_unless_correction():
    result = validate_extracted_event(_event(amount_value=Decimal("-100")))
    assert any(i.code == "amount.negative" for i in result.errors)

    correction = validate_extracted_event(
        _event(event_type="funding_correction", amount_value=Decimal("-100"))
    )
    assert not any(i.code == "amount.negative" for i in correction.errors)


def test_evidence_quote_must_match_text():
    span = EvidenceSpan(document_id="d", quote="EUR 25 million", start_offset=0, end_offset=14)
    event = _event(evidence=[span])
    result = validate_extracted_event(event, document_text="a different text")
    assert any(i.code == "evidence.offset_mismatch" for i in result.errors)


def test_evidence_offsets_out_of_bounds():
    span = EvidenceSpan(document_id="d", quote="x", start_offset=0, end_offset=999)
    event = _event(evidence=[span])
    result = validate_extracted_event(event, document_text="short")
    assert any(i.code == "evidence.offset_out_of_bounds" for i in result.errors)


def test_future_announcement_date_is_warning():
    result = validate_extracted_event(
        _event(announcement_date="2027-01-01"), retrieval_date=date(2026, 9, 1)
    )
    assert result.is_valid
    assert any(i.code == "date.future" and i.severity == "warning" for i in result.warnings)


def test_unknown_sector_rejected():
    from financing_intelligence.domain.types import SectorExtraction

    event = _event(sectors=[SectorExtraction(name="not_a_sector")])
    result = validate_extracted_event(event)
    assert any(i.code == "sector.unknown" for i in result.errors)
