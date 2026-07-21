"""Public-source collectors that write immutable raw snapshots and candidate files."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from france_compute_watch.normalization import normalize_text
from france_compute_watch.safe_io import UnsafeFileError, write_new_regular_file
from france_compute_watch.schemas import CandidateImportEnvelope

PEERINGDB_URL = "https://www.peeringdb.com/api/fac?country=FR&limit=1000&depth=1"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_QUERY = """[out:json][timeout:180];
area["ISO3166-1"="FR"][admin_level=2]->.fr;
(
  nwr["telecom"="data_center"](area.fr);
  nwr["building"="data_center"](area.fr);
  nwr["building"="data_centre"](area.fr);
);
out center tags meta;
"""
USER_AGENT = "FranceComputeWatch/0.1 evidence-first-research"
EQUINIX_PARIS_URL = (
    "https://www.equinix.com/fr/fr/data-centers/europe-colocation/"
    "france-colocation/paris-data-centers"
)
EQUINIX_BORDEAUX_URL = (
    "https://www.equinix.com/fr/fr/data-centers/europe-colocation/"
    "france-colocation/bordeaux-data-centers"
)
DIGITAL_REALTY_PARIS_URL = "https://www.digitalrealty.com/fr/data-centers/emea/paris"
DIGITAL_REALTY_MARSEILLE_URL = "https://www.digitalrealty.com/fr/data-centers/emea/marseille"
DATA4_FRANCE_URL = "https://www.data4group.com/en/data-center-in-paris-france/"
SCALEWAY_AVAILABILITY_URL = "https://www.scaleway.com/en/product-availability-by-region/"
TELEHOUSE_PARIS_URL = "https://www.telehouse.fr/connectivite-data-center-telehouse/france/paris/"
TELEHOUSE_MARSEILLE_URL = (
    "https://www.telehouse.fr/connectivite-data-center-telehouse/france/marseille/"
)
OFFICIAL_OPERATOR_URLS = (
    EQUINIX_PARIS_URL,
    EQUINIX_BORDEAUX_URL,
    DIGITAL_REALTY_PARIS_URL,
    DIGITAL_REALTY_MARSEILLE_URL,
    DATA4_FRANCE_URL,
    SCALEWAY_AVAILABILITY_URL,
    TELEHOUSE_PARIS_URL,
    TELEHOUSE_MARSEILLE_URL,
)
ALLOWED_RESPONSE_HOSTS = {
    urlsplit(url).hostname for url in (PEERINGDB_URL, OVERPASS_URL, *OFFICIAL_OPERATOR_URLS)
} | {
    "cartagene.cerema.fr",
    "ogc.geo-ide.developpement-durable.gouv.fr",
    "www.data.gouv.fr",
}
MAX_HTTP_RESPONSE_BYTES = 128 * 1024 * 1024


class CollectionError(RuntimeError):
    """Raised when a public discovery endpoint cannot be collected safely."""


@dataclass(frozen=True)
class CollectionResult:
    """Files and counts produced by one collector run."""

    source_name: str
    raw_path: Path
    candidate_path: Path
    candidates: int
    excluded_inactive: int


@dataclass(frozen=True)
class HttpResponse:
    """One bounded response with its validated final URL."""

    content: bytes
    final_url: str


def _request_bytes(
    url: str,
    *,
    data: bytes | None = None,
    timeout: int = 240,
    accept: str = "application/json",
    max_bytes: int = MAX_HTTP_RESPONSE_BYTES,
) -> HttpResponse:
    request = Request(
        url,
        data=data,
        headers={
            "Accept": accept,
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": USER_AGENT,
        },
        method="POST" if data is not None else "GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed HTTPS endpoints
            final_url = response.geturl()
            parsed_final_url = urlsplit(final_url)
            if (
                parsed_final_url.scheme != "https"
                or parsed_final_url.hostname not in ALLOWED_RESPONSE_HOSTS
            ):
                raise CollectionError(f"Unsafe redirect destination for {url}: {final_url}")
            content_length = response.headers.get("Content-Length")
            if content_length is not None and int(content_length) > max_bytes:
                raise CollectionError(f"Response from {url} exceeds the {max_bytes} byte limit")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = response.read(min(64 * 1024, max_bytes + 1 - total))
                if not chunk:
                    return HttpResponse(content=b"".join(chunks), final_url=final_url)
                chunks.append(chunk)
                total += len(chunk)
                if total > max_bytes:
                    raise CollectionError(f"Response from {url} exceeds the {max_bytes} byte limit")
    except (TypeError, ValueError) as error:
        raise CollectionError(f"Invalid response metadata from {url}: {error}") from error
    except OSError as error:
        raise CollectionError(f"Could not collect {url}: {error}") from error


def _request_json(url: str, *, data: bytes | None = None, timeout: int = 240) -> HttpResponse:
    return _request_bytes(url, data=data, timeout=timeout)


def _write_collection(
    *,
    source_name: str,
    raw_bytes: bytes,
    candidates: list[dict[str, Any]],
    excluded_inactive: int,
    output_root: Path,
    retrieved_at: datetime,
    retrieval_metadata: dict[str, Any] | None = None,
    raw_suffix: str = ".json",
) -> CollectionResult:
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    raw_content_hash = hashlib.sha256(raw_bytes).hexdigest()
    artifact_stem = f"{source_name}-{stamp}-{raw_content_hash[:12]}"
    if not re.fullmatch(r"\.[a-z0-9]+", raw_suffix):
        raise CollectionError(f"Invalid raw artifact suffix: {raw_suffix}")
    raw_path = output_root / "raw" / f"{artifact_stem}{raw_suffix}"
    candidate_path = output_root / "inbox" / f"{artifact_stem}.json"
    envelope = CandidateImportEnvelope.model_validate(
        {
            "schema_version": 1,
            "source_name": source_name,
            "retrieved_at": retrieved_at,
            "raw_snapshot_path": str(raw_path),
            "raw_content_hash": raw_content_hash,
            "retrieval_metadata": retrieval_metadata or {},
            "excluded_inactive": excluded_inactive,
            "candidates": candidates,
        }
    )
    candidate_bytes = (
        json.dumps(envelope.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n"
    ).encode()
    try:
        write_new_regular_file(raw_path, raw_bytes, label="raw discovery snapshot")
        write_new_regular_file(candidate_path, candidate_bytes, label="candidate envelope")
    except UnsafeFileError as error:
        raise CollectionError(str(error)) from error
    return CollectionResult(
        source_name=source_name,
        raw_path=raw_path,
        candidate_path=candidate_path,
        candidates=len(candidates),
        excluded_inactive=excluded_inactive,
    )


def normalize_peeringdb(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Normalize active PeeringDB facility records without treating them as verified sites."""
    candidates: list[dict[str, Any]] = []
    excluded = 0
    for facility in payload.get("data", []):
        if facility.get("country") != "FR" or facility.get("status") != "ok":
            excluded += 1
            continue
        external_id = str(facility["id"])
        candidates.append(
            {
                "raw_name": facility.get("name") or f"PeeringDB facility {external_id}",
                "raw_operator": facility.get("org_name") or None,
                "raw_address": ", ".join(
                    value for value in (facility.get("address1"), facility.get("address2")) if value
                )
                or None,
                "raw_city": facility.get("city") or None,
                "postal_code": facility.get("zipcode") or None,
                "latitude": facility.get("latitude"),
                "longitude": facility.get("longitude"),
                "source_name": "peeringdb",
                "source_external_id": external_id,
                "source_url": f"https://www.peeringdb.com/fac/{external_id}",
                "source_record_status": facility.get("status"),
                "source_updated_at": facility.get("updated"),
                "raw_payload": facility,
            }
        )
    return candidates, excluded


def _osm_is_inactive(tags: dict[str, Any]) -> bool:
    inactive_values = {"abandoned", "construction", "demolished", "disused", "proposed"}
    if any(str(tags.get(key, "")).casefold() in {"yes", "true", "1"} for key in inactive_values):
        return True
    return any(key.split(":", 1)[0] in inactive_values for key in tags)


def _osm_address(tags: dict[str, Any]) -> str | None:
    if tags.get("addr:full"):
        return str(tags["addr:full"])
    street = " ".join(
        str(value) for value in (tags.get("addr:housenumber"), tags.get("addr:street")) if value
    )
    return street or None


def normalize_osm(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Normalize active-tagged OSM objects, excluding explicit lifecycle records."""
    candidates: list[dict[str, Any]] = []
    excluded = 0
    for element in payload.get("elements", []):
        tags = element.get("tags", {})
        if _osm_is_inactive(tags):
            excluded += 1
            continue
        element_type = str(element["type"])
        external_id = f"{element_type}/{element['id']}"
        center = element.get("center", {})
        latitude = element.get("lat", center.get("lat"))
        longitude = element.get("lon", center.get("lon"))
        operator = tags.get("operator") or tags.get("owner") or None
        candidates.append(
            {
                "raw_name": tags.get("name")
                or tags.get("ref")
                or operator
                or f"OSM data center {external_id}",
                "raw_operator": operator,
                "raw_address": _osm_address(tags),
                "raw_city": tags.get("addr:city") or tags.get("addr:place") or None,
                "postal_code": tags.get("addr:postcode") or None,
                "latitude": latitude,
                "longitude": longitude,
                "source_name": "openstreetmap",
                "source_external_id": external_id,
                "source_url": f"https://www.openstreetmap.org/{external_id}",
                "source_record_status": "active_tagged",
                "source_updated_at": element.get("timestamp"),
                "raw_payload": element,
            }
        )
    return candidates, excluded


def _plain_html(value: str) -> str:
    no_comments = re.sub(r"<!--.*?-->", "", value, flags=re.DOTALL)
    no_tags = re.sub(r"<[^>]+>", " ", no_comments)
    return " ".join(unescape(no_tags).split())


def _official_candidate(
    *,
    operator: str,
    code: str,
    source_url: str,
    raw_payload: dict[str, Any],
    city: str | None = None,
    address: str | None = None,
    postal_code: str | None = None,
    status: str = "officially_listed",
) -> dict[str, Any]:
    operator_id = normalize_text(operator).replace(" ", "-")
    code_id = normalize_text(code).replace(" ", "-")
    return {
        "raw_name": f"{operator} {code}",
        "raw_operator": operator,
        "raw_address": address,
        "raw_city": city,
        "postal_code": postal_code,
        "latitude": None,
        "longitude": None,
        "source_name": "official-operator-portfolios",
        "source_external_id": f"{operator_id}:{code_id}",
        "source_url": source_url,
        "source_record_status": status,
        "source_updated_at": None,
        "raw_payload": raw_payload,
    }


def _normalize_equinix(url: str, html: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    pattern = re.compile(
        r'<a href="(?P<path>[^"]+/(?:pa|bx)[^"]+)"[^>]*>\s*'
        r"<h3[^>]*>(?P<code>(?:PA|BX)\d+[xX]?)\s*</h3>",
        re.IGNORECASE,
    )
    for match in pattern.finditer(html):
        code = match.group("code").upper()
        path = match.group("path")
        source_url = f"https://www.equinix.com{path}" if path.startswith("/") else path
        results.append(
            _official_candidate(
                operator="Equinix",
                code=code,
                city="Bordeaux" if code.startswith("BX") else "Paris",
                source_url=source_url,
                raw_payload={"code": code, "overview_url": url, "href": path},
                status="officially_operated",
            )
        )
    return results


def _normalize_digital_realty(url: str, html: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    pattern = re.compile(
        r'href="(?P<path>/fr/data-centers/emea/'
        r'(?P<metro>paris|marseille)/(?P<code>[a-z0-9-]+))"',
        re.IGNORECASE,
    )
    seen: set[str] = set()
    for match in pattern.finditer(html):
        code = match.group("code").upper()
        if code in seen:
            continue
        seen.add(code)
        nearby = html[match.start() : match.start() + 1200]
        address_match = re.search(r'class="sub-title">(?P<address>.*?)</span>', nearby, re.DOTALL)
        address = _plain_html(address_match.group("address")) if address_match else None
        postal_match = re.search(r"\b(?:0[1-9]|[1-8]\d|9[0-5]|2[ABab])\d{3}\b", address or "")
        results.append(
            _official_candidate(
                operator="Digital Realty",
                code=code,
                city=match.group("metro").title(),
                address=address,
                postal_code=postal_match.group(0).upper() if postal_match else None,
                source_url=f"https://www.digitalrealty.com{match.group('path')}",
                raw_payload={"code": code, "overview_url": url, "address": address},
            )
        )
    return results


def _normalize_data4(url: str, html: str) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    pattern = re.compile(
        r'class="address-line-1">(?P<code>PAR\d+)\s*:\s*(?P<address>.*?)</span>\s*-\s*'
        r'<span[^>]*class="address-line-2">(?P<postal>[^<]+)</span>\s*'
        r"<span[^>]*>(?P<city>[^,<]+),\s*France</span>",
        re.IGNORECASE | re.DOTALL,
    )
    for match in pattern.finditer(html):
        code = match.group("code").upper()
        results.append(
            _official_candidate(
                operator="DATA4",
                code=code,
                city=_plain_html(match.group("city")),
                address=_plain_html(match.group("address")),
                postal_code=_plain_html(match.group("postal")),
                source_url=url,
                raw_payload={
                    "code": code,
                    "address": _plain_html(match.group("address")),
                    "postal_code": _plain_html(match.group("postal")),
                    "city": _plain_html(match.group("city")),
                },
                status="officially_operated",
            )
        )
    return results


def _normalize_scaleway(url: str, html: str) -> list[dict[str, Any]]:
    codes = sorted(set(re.findall(r"\bDC[1-9]\d*\b", _plain_html(html))))
    return [
        _official_candidate(
            operator="Scaleway",
            code=code,
            city="Paris",
            source_url=url,
            raw_payload={"code": code, "product_availability_url": url},
            status="official_product_location",
        )
        for code in codes
    ]


def _normalize_telehouse(url: str, html: str) -> list[dict[str, Any]]:
    if url == TELEHOUSE_MARSEILLE_URL:
        sites = [("THM1 Marseille", "Marseille", ("thm1 marseille",))]
    else:
        sites = [
            ("Paris Jeûneurs", "Paris", ("paris jeûneurs",)),
            ("TH2 Voltaire", "Paris", ("voltaire (th2)", "th2 paris voltaire")),
            (
                "TH3 Magny-Les-Hameaux",
                "Magny-les-Hameaux",
                ("magny-les-hameaux (th3)", "th3 paris magny"),
            ),
        ]
    results: list[dict[str, Any]] = []
    page_text = _plain_html(html).casefold()
    for code, city, markers in sites:
        if not any(marker in page_text for marker in markers):
            continue
        results.append(
            _official_candidate(
                operator="Telehouse",
                code=code,
                city=city,
                source_url=url,
                raw_payload={"site_name": code, "overview_url": url},
                status="officially_operated",
            )
        )
    return results


def normalize_official_operator_pages(pages: dict[str, str]) -> tuple[list[dict[str, Any]], int]:
    """Extract source-listed French locations from five priority operator portfolios."""
    candidates: list[dict[str, Any]] = []
    for url, html in pages.items():
        if url in {EQUINIX_PARIS_URL, EQUINIX_BORDEAUX_URL}:
            candidates.extend(_normalize_equinix(url, html))
        elif url in {DIGITAL_REALTY_PARIS_URL, DIGITAL_REALTY_MARSEILLE_URL}:
            candidates.extend(_normalize_digital_realty(url, html))
        elif url == DATA4_FRANCE_URL:
            candidates.extend(_normalize_data4(url, html))
        elif url == SCALEWAY_AVAILABILITY_URL:
            candidates.extend(_normalize_scaleway(url, html))
        elif url in {TELEHOUSE_PARIS_URL, TELEHOUSE_MARSEILLE_URL}:
            candidates.extend(_normalize_telehouse(url, html))
    unique = {
        (candidate["source_name"], candidate["source_external_id"]): candidate
        for candidate in candidates
    }
    return list(unique.values()), 0


def collect_peeringdb(output_root: Path = Path("data/discovery")) -> CollectionResult:
    """Collect all French PeeringDB facilities in one cached request."""
    retrieved_at = datetime.now(UTC)
    response = _request_json(PEERINGDB_URL)
    raw = response.content
    try:
        candidates, excluded = normalize_peeringdb(json.loads(raw))
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise CollectionError(f"Invalid PeeringDB response: {error}") from error
    return _write_collection(
        source_name="peeringdb",
        raw_bytes=raw,
        candidates=candidates,
        excluded_inactive=excluded,
        output_root=output_root,
        retrieved_at=retrieved_at,
        retrieval_metadata={
            "requests": [{"requested_url": PEERINGDB_URL, "final_url": response.final_url}]
        },
    )


def collect_osm(output_root: Path = Path("data/discovery")) -> CollectionResult:
    """Collect French OSM data-center objects with one sequential Overpass request."""
    retrieved_at = datetime.now(UTC)
    response = _request_json(OVERPASS_URL, data=urlencode({"data": OVERPASS_QUERY}).encode())
    raw = response.content
    try:
        candidates, excluded = normalize_osm(json.loads(raw))
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise CollectionError(f"Invalid Overpass response: {error}") from error
    return _write_collection(
        source_name="openstreetmap",
        raw_bytes=raw,
        candidates=candidates,
        excluded_inactive=excluded,
        output_root=output_root,
        retrieved_at=retrieved_at,
        retrieval_metadata={
            "requests": [{"requested_url": OVERPASS_URL, "final_url": response.final_url}]
        },
    )


def collect_official_operators(output_root: Path = Path("data/discovery")) -> CollectionResult:
    """Collect five priority operator portfolios sequentially without credentials."""
    retrieved_at = datetime.now(UTC)
    pages: dict[str, str] = {}
    retrievals: list[dict[str, str]] = []
    for url in OFFICIAL_OPERATOR_URLS:
        response = _request_bytes(url, accept="text/html")
        pages[url] = response.content.decode("utf-8", errors="replace")
        retrievals.append({"requested_url": url, "final_url": response.final_url})
    candidates, excluded = normalize_official_operator_pages(pages)
    if not candidates:
        raise CollectionError("Official operator pages returned no extractable candidates")
    raw = json.dumps(pages, ensure_ascii=False, sort_keys=True).encode()
    return _write_collection(
        source_name="official-operator-portfolios",
        raw_bytes=raw,
        candidates=candidates,
        excluded_inactive=excluded,
        output_root=output_root,
        retrieved_at=retrieved_at,
        retrieval_metadata={"requests": retrievals},
    )
