"""AI provider adapters.

Model access goes through Azure OpenAI in production. The offline/fake provider
is a deterministic, rule-based extractor used for local development, fixtures,
and tests so the pipeline remains runnable without network access.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Protocol

from financing_intelligence.domain.types import (
    EvidenceSpan,
    ExtractedEvent,
    PartyExtraction,
    SectorExtraction,
)

_AMOUNT_PATTERNS = [
    re.compile(r"(?i)(?:USD|US\$|\$)\s*([\d][\d,.]*(?:\.\d+)?)\s*(million|billion|m|bn)?"),
    re.compile(r"(?i)(?:EUR|€)\s*([\d][\d,.]*(?:\.\d+)?)\s*(million|billion|m|bn)?"),
    re.compile(
        r"(?i)([\d][\d,.]*(?:\.\d+)?)\s*(million|billion|m|bn)?\s*(?:USD|US\$|EUR|€|GBP|CHF|SEK|NOK|DKK)"
    ),
]
_DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_CURRENCY_RE = re.compile(r"(?i)\b(USD|EUR|GBP|CHF|SEK|NOK|DKK|CAD|AUD|JPY)\b")

DONOR_KEYWORDS = [
    "United States",
    "United Kingdom",
    "European Union",
    "Germany",
    "Sweden",
    "Norway",
    "Denmark",
    "Netherlands",
    "Canada",
    "Japan",
    "Switzerland",
    "France",
    "Belgium",
    "UNHCR",
    "WFP",
    "UNICEF",
    "WHO",
    "World Bank",
]

SECTOR_KEYWORDS = {
    "education": ["education", "school"],
    "health": ["health", "medical", "hospital"],
    "shelter": ["shelter", "housing"],
    "wash": ["water", "sanitation", "hygiene", "wash"],
    "food_security": ["food", "nutrition", "hunger"],
    "protection": ["protection", "child protection"],
}


@dataclass
class ClassificationResult:
    relevance: str
    confidence: float
    rationale: str | None = None


class AIProvider(Protocol):
    def classify(self, text: str) -> ClassificationResult: ...

    def extract(
        self, text: str, *, document_id: str, source_url: str | None, language: str | None
    ) -> list[ExtractedEvent]: ...


def _evidence(text: str, quote: str, document_id: str, language: str | None) -> EvidenceSpan | None:
    start = text.find(quote)
    if start < 0:
        return None
    return EvidenceSpan(
        document_id=document_id,
        quote=quote,
        language=language,
        start_offset=start,
        end_offset=start + len(quote),
    )


class FakeProvider:
    """Deterministic offline provider for fixtures and tests."""

    def classify(self, text: str) -> ClassificationResult:
        lowered = text.lower()
        signals = [
            "funding",
            "financing",
            "donation",
            "allocated",
            "committed",
            "contributed",
            "pledged",
            "disbursed",
            "million",
            "billion",
        ]
        hits = sum(1 for s in signals if s in lowered)
        if hits == 0:
            return ClassificationResult("not_relevant", 0.9, "No financing vocabulary detected.")
        return ClassificationResult("relevant", min(0.9, 0.5 + hits * 0.1), None)

    def extract(
        self, text: str, *, document_id: str, source_url: str | None, language: str | None
    ) -> list[ExtractedEvent]:
        amount, currency = _extract_amount(text)
        status = _extract_status(text)
        donors = _extract_donors(text)
        sectors = _extract_sectors(text)
        announcement = _extract_date(text)

        if amount is None and not donors:
            return []

        evidence_quote = _pick_quote(text, amount, currency)
        span = _evidence(text, evidence_quote, document_id, language) if evidence_quote else None
        evidence = [span] if span else []

        event = ExtractedEvent(
            event_type="new_funding",
            title=source_url,
            announcement_date=announcement,
            announcement_date_precision="day" if announcement else "unknown",
            amount_value=Decimal(amount) if amount is not None else None,
            currency=currency,
            status_normalized=status,
            status_source_text=status,
            modality_normalized=None,
            source_url=source_url,
            model_confidence=0.7,
            evidence_confidence=0.9 if evidence else 0.0,
            entity_resolution_confidence=0.5,
            parties=[
                PartyExtraction(name=d, role="donor", source_text=d, confidence=0.8) for d in donors
            ],
            geographies=[],
            crises=[],
            sectors=[SectorExtraction(name=s, source_text=s, confidence=0.7) for s in sectors],
            evidence=evidence,
        )
        return [event]


def _extract_amount(text: str) -> tuple[str | None, str | None]:
    for pattern in _AMOUNT_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        value = _parse_number(match.group(1))
        if value is None:
            continue
        unit = (match.group(2) or "").lower() if match.lastindex and match.lastindex >= 2 else ""
        if unit in {"million", "m"}:
            value *= 1_000_000
        elif unit in {"billion", "bn"}:
            value *= 1_000_000_000
        currency_match = _CURRENCY_RE.search(text)
        currency = currency_match.group(1).upper() if currency_match else None
        if "€" in text and currency is None:
            currency = "EUR"
        if "$" in text and currency is None:
            currency = "USD"
        return str(int(value)), currency
    return None, None


def _parse_number(raw: str) -> float | None:
    s = raw.strip().replace(" ", "")
    if not s:
        return None
    has_comma = "," in s
    has_dot = "." in s
    if has_comma and has_dot:
        # The last separator is the decimal separator.
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif has_comma:
        if s.count(",") == 1 and len(s.rsplit(",", 1)[1]) != 3:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def _extract_status(text: str) -> str | None:
    lowered = text.lower()
    mapping = [
        ("disbursed", "disbursed"),
        ("received", "received"),
        ("committed", "committed"),
        ("allocated", "allocated"),
        ("contributed", "contributed"),
        ("pledged", "pledged"),
        ("announced", "announced"),
        ("cancelled", "cancelled"),
    ]
    for keyword, status in mapping:
        if keyword in lowered:
            return status
    return "unknown"


def _extract_donors(text: str) -> list[str]:
    return [d for d in DONOR_KEYWORDS if d.lower() in text.lower()]


def _extract_sectors(text: str) -> list[str]:
    lowered = text.lower()
    found: list[str] = []
    for sector, keywords in SECTOR_KEYWORDS.items():
        if any(k in lowered for k in keywords):
            found.append(sector)
    return found


def _extract_date(text: str) -> str | None:
    match = _DATE_RE.search(text)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3))).isoformat()
        except ValueError:
            return None
    return None


def _pick_quote(text: str, amount: str | None, currency: str | None) -> str | None:
    if amount is None:
        return None
    for pattern in _AMOUNT_PATTERNS:
        match = pattern.search(text)
        if match:
            start = max(0, match.start() - 40)
            end = min(len(text), match.end() + 40)
            return text[start:end].strip()
    return None


class AzureOpenAIProvider:
    """Azure OpenAI provider (spec 8.2).

    Deployment names are configuration values, never hard-coded. Structured
    output uses JSON-schema constrained mode when supported by the deployment.
    """

    def __init__(self) -> None:
        from financing_intelligence.config import get_settings

        settings = get_settings()
        if not settings.azure_openai_endpoint or not settings.azure_openai_api_key:
            raise RuntimeError(
                "AzureOpenAIProvider requires AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY."
            )
        self.endpoint = settings.azure_openai_endpoint
        self.api_key = settings.azure_openai_api_key
        self.api_version = settings.azure_openai_api_version
        self.deployment_classify = settings.azure_openai_deployment_classify
        self.deployment_extract = settings.azure_openai_deployment_extract

    def classify(self, text: str) -> ClassificationResult:
        raise NotImplementedError(
            "Azure OpenAI calls require network access and are disabled in this environment."
        )

    def extract(
        self, text: str, *, document_id: str, source_url: str | None, language: str | None
    ) -> list[ExtractedEvent]:
        raise NotImplementedError(
            "Azure OpenAI calls require network access and are disabled in this environment."
        )


def get_provider() -> AIProvider:
    from financing_intelligence.config import get_settings

    settings = get_settings()
    if settings.ai_provider == "azure_openai":
        return AzureOpenAIProvider()  # type: ignore[return-value]
    return FakeProvider()
