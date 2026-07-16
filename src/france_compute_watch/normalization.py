"""Normalization and non-destructive duplicate detection."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

COMPANY_SUFFIXES = {
    "sas",
    "sasu",
    "sa",
    "sarl",
    "eurl",
    "ltd",
    "limited",
    "inc",
    "incorporated",
    "llc",
    "gmbh",
    "holding",
    "holdings",
}
TRACKING_QUERY_PREFIXES = ("utm_",)
TRACKING_QUERY_KEYS = {"fbclid", "gclid"}

# Historical and successor brands are an identity signal only. Callers must not use this
# normalization by itself to merge projects or discovery records.
OPERATOR_FAMILY_ALIASES = {
    "digital realty": "digital realty",
    "euclyde": "nlighten",
    "interxion": "digital realty",
    "nlighten": "nlighten",
    "op core": "opcore",
    "opcore": "opcore",
    "scaleway": "opcore",
}


def normalize_text(value: str | None) -> str:
    """Normalize accents, punctuation, case, and whitespace for comparisons."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(
        character for character in decomposed if not unicodedata.combining(character)
    )
    alphanumeric = re.sub(r"[^a-zA-Z0-9]+", " ", ascii_text.casefold())
    return " ".join(alphanumeric.split())


def normalize_company_name(value: str | None) -> str:
    """Normalize a company name and remove common legal suffixes."""
    tokens = normalize_text(value).split()
    while tokens:
        if tokens[-1] in COMPANY_SUFFIXES:
            tokens.pop()
            continue
        dotted_suffix_removed = False
        for width in range(2, min(4, len(tokens)) + 1):
            suffix_tokens = tokens[-width:]
            if all(len(token) == 1 for token in suffix_tokens):
                joined_suffix = "".join(suffix_tokens)
                if joined_suffix in COMPANY_SUFFIXES:
                    del tokens[-width:]
                    dotted_suffix_removed = True
                    break
        if not dotted_suffix_removed:
            break
    return " ".join(tokens)


def normalize_operator_family(value: str | None) -> str:
    """Resolve a small, explicit set of historical operator brands for review scoring."""
    normalized = normalize_company_name(value)
    direct = OPERATOR_FAMILY_ALIASES.get(normalized)
    if direct:
        return direct
    for alias, family in OPERATOR_FAMILY_ALIASES.items():
        if normalized.startswith(f"{alias} "):
            return family
    return normalized


def normalize_municipality(value: str | None) -> str:
    """Normalize a French municipality name for matching."""
    normalized = normalize_text(value)
    return re.sub(r"^(commune|ville) (de |du |des |d )?", "", normalized).strip()


def normalize_url(value: str | None) -> str | None:
    """Normalize a URL while retaining meaningful query parameters."""
    if not value or not value.strip():
        return None
    raw = value.strip()
    if "://" not in raw:
        raw = f"https://{raw}"
    parts = urlsplit(raw)
    scheme = parts.scheme.casefold()
    hostname = (parts.hostname or "").casefold()
    port = parts.port
    if (scheme == "https" and port == 443) or (scheme == "http" and port == 80):
        port = None
    netloc = hostname if port is None else f"{hostname}:{port}"
    path = re.sub(r"/{2,}", "/", parts.path).rstrip("/") or "/"
    query_items = [
        (key, item)
        for key, item in parse_qsl(parts.query, keep_blank_values=True)
        if key.casefold() not in TRACKING_QUERY_KEYS
        and not key.casefold().startswith(TRACKING_QUERY_PREFIXES)
    ]
    return urlunsplit((scheme, netloc, path, urlencode(sorted(query_items)), ""))


def candidate_deduplication_key(
    operator_name: str | None, municipality: str | None, project_name: str | None
) -> str:
    """Create a stable candidate key without merging any records."""
    return "|".join(
        (
            normalize_company_name(operator_name),
            normalize_municipality(municipality),
            normalize_text(project_name),
        )
    )


@dataclass(frozen=True)
class DuplicateCandidate:
    """A review-only indication that two project records may match."""

    score: float
    explanation: str


def potential_duplicate_score(
    *,
    left_name: str,
    left_operator: str | None,
    left_municipality: str | None,
    right_name: str,
    right_operator: str | None,
    right_municipality: str | None,
) -> DuplicateCandidate:
    """Score two projects for human review without modifying either project."""
    name_score = SequenceMatcher(
        None, normalize_text(left_name), normalize_text(right_name)
    ).ratio()
    operator_left = normalize_company_name(left_operator)
    operator_right = normalize_company_name(right_operator)
    operator_score = (
        SequenceMatcher(None, operator_left, operator_right).ratio()
        if operator_left and operator_right
        else 0.0
    )
    municipality_match = bool(
        normalize_municipality(left_municipality)
        and normalize_municipality(left_municipality) == normalize_municipality(right_municipality)
    )
    municipality_score = 1.0 if municipality_match else 0.0
    score = round((name_score * 0.55) + (operator_score * 0.25) + (municipality_score * 0.20), 3)
    explanation = (
        f"name similarity {name_score:.0%}; operator similarity {operator_score:.0%}; "
        f"municipality {'matches' if municipality_match else 'differs or is missing'}"
    )
    return DuplicateCandidate(score=score, explanation=explanation)
