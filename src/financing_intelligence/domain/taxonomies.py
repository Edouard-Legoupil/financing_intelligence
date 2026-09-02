"""Controlled vocabularies and taxonomy helpers (spec 7.4, 8.5).

Values here are initial defaults and must be treated as *versioned* data, not
code constants. In production these load from `taxonomy_versions` with an
explicit version identifier; the in-code tables below provide the local and
test baseline and are exported so fixtures and evaluation sets share one source
of truth.
"""

from __future__ import annotations

# ISO 4217 active currency codes. `unknown` is a platform value, not an ISO code.
ISO_4217_CURRENCIES: frozenset[str] = frozenset(
    {
        "AED",
        "AFN",
        "ALL",
        "AMD",
        "ANG",
        "AOA",
        "ARS",
        "AUD",
        "AWG",
        "AZN",
        "BAM",
        "BBD",
        "BDT",
        "BGN",
        "BHD",
        "BIF",
        "BMD",
        "BND",
        "BOB",
        "BOV",
        "BRL",
        "BSD",
        "BTN",
        "BWP",
        "BYN",
        "BZD",
        "CAD",
        "CDF",
        "CHE",
        "CHF",
        "CHW",
        "CLF",
        "CLP",
        "CNY",
        "COP",
        "COU",
        "CRC",
        "CUC",
        "CUP",
        "CVE",
        "CZK",
        "DJF",
        "DKK",
        "DOP",
        "DZD",
        "EGP",
        "ERN",
        "ETB",
        "EUR",
        "FJD",
        "FKP",
        "GBP",
        "GEL",
        "GHS",
        "GIP",
        "GMD",
        "GNF",
        "GTQ",
        "GYD",
        "HKD",
        "HNL",
        "HRK",
        "HTG",
        "HUF",
        "IDR",
        "ILS",
        "INR",
        "IQD",
        "IRR",
        "ISK",
        "JMD",
        "JOD",
        "JPY",
        "KES",
        "KGS",
        "KHR",
        "KMF",
        "KPW",
        "KRW",
        "KWD",
        "KYD",
        "KZT",
        "LAK",
        "LBP",
        "LKR",
        "LRD",
        "LSL",
        "LYD",
        "MAD",
        "MDL",
        "MGA",
        "MKD",
        "MMK",
        "MNT",
        "MOP",
        "MRU",
        "MUR",
        "MVR",
        "MWK",
        "MXN",
        "MXV",
        "MYR",
        "MZN",
        "NAD",
        "NGN",
        "NIO",
        "NOK",
        "NPR",
        "NZD",
        "OMR",
        "PAB",
        "PEN",
        "PGK",
        "PHP",
        "PKR",
        "PLN",
        "PYG",
        "QAR",
        "RON",
        "RSD",
        "RUB",
        "RWF",
        "SAR",
        "SBD",
        "SCR",
        "SDG",
        "SEK",
        "SGD",
        "SHP",
        "SLL",
        "SOS",
        "SRD",
        "SSP",
        "STN",
        "SVC",
        "SYP",
        "SZL",
        "THB",
        "TJS",
        "TMT",
        "TND",
        "TOP",
        "TRY",
        "TTD",
        "TWD",
        "TZS",
        "UAH",
        "UGX",
        "USD",
        "USN",
        "UYI",
        "UYU",
        "UYW",
        "UZS",
        "VES",
        "VND",
        "VUV",
        "WST",
        "XAF",
        "XAG",
        "XAU",
        "XBA",
        "XBB",
        "XBC",
        "XBD",
        "XCD",
        "XDR",
        "XOF",
        "XPD",
        "XPF",
        "XPT",
        "XSU",
        "XTS",
        "XUA",
        "XXX",
        "YER",
        "ZAR",
        "ZMW",
        "ZWL",
    }
)

# Versioned sector taxonomy (initial MVP baseline). Weights are optional and
# stored per event; the plain name list is used for schema validation.
SECTOR_TAXONOMY_VERSION = "1.0"
SECTORS: frozenset[str] = frozenset(
    {
        "basic_needs",
        "camp_management",
        "cccm",
        "coordination",
        "education",
        "food_security",
        "health",
        "livelihoods",
        "logistics",
        "nutrition",
        "protection",
        "shelter",
        "wash",
        "water_sanitation_hygiene",
        "cash_and_voucher",
        "energy",
        "environment",
        "gbv",
        "child_protection",
        "mine_action",
        "telecommunications",
        "multi_sector",
        "other",
    }
)

# Funding modality taxonomy. `unknown` is a platform value.
MODALITIES: frozenset[str] = frozenset(
    {
        "bilateral",
        "multilateral",
        "core_funding",
        "earmarked_funding",
        "soft_earmarked",
        "unearmarked",
        "pooled_fund",
        "grant",
        "loan",
        "concessional_loan",
        "in_kind",
        "technical_assistance",
        "humanitarian",
        "development",
        "nexus",
        "unknown",
    }
)

# Code systems used for geography. The chosen system must be stored explicitly
# (spec FR-ENT-005).
GEOGRAPHY_CODE_SYSTEMS: frozenset[str] = frozenset({"ISO3166-1", "UN_M49", "ISO3166-2"})

# Source trust tier ordering for source-confidence computation. Higher is more
# authoritative. Index is the ranking weight.
SOURCE_TIER_RANKING: dict[str, int] = {
    "primary_authoritative": 4,
    "institutional_secondary": 3,
    "media_secondary": 2,
    "signal_only": 1,
}

# Event types disabled by default (spec 5.3). The feature flag governs whether
# `appeal_or_request` is treated as a supported event type.
DEFAULT_DISABLED_EVENT_TYPES: frozenset[str] = frozenset({"appeal_or_request"})


def is_valid_currency(code: str | None) -> bool:
    if code is None:
        return False
    return code == "unknown" or code.upper() in ISO_4217_CURRENCIES


def is_valid_sector(name: str) -> bool:
    return name in SECTORS


def is_valid_modality(name: str) -> bool:
    return name in MODALITIES


def source_tier_rank(tier: str | None) -> int:
    return SOURCE_TIER_RANKING.get(tier or "", 0)
