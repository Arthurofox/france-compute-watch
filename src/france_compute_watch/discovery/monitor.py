"""Deterministic, quarantine-only recurring source monitoring and change detection."""

from __future__ import annotations

import hashlib
import html
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlsplit

from france_compute_watch.safe_http import SafeHttpError, SafeHttpResponse, request_http
from france_compute_watch.safe_io import (
    UnsafeFileError,
    read_regular_file,
    write_new_regular_file,
)
from france_compute_watch.source_registry import (
    CollectionMethod,
    DiscoveryCadence,
    DiscoverySource,
    SourceRegistry,
)

MONITOR_SCHEMA_VERSION = 1
MONITOR_USER_AGENT = "FranceComputeWatch/0.1 recurring-quarantine-monitor"
MONITOR_TIMEOUT_SECONDS = 20
MONITOR_MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MONITOR_MAX_STATE_BYTES = 16 * 1024 * 1024
MONITOR_ATTEMPTS = 2
MONITOR_DEFAULT_METHODS = (CollectionMethod.RSS, CollectionMethod.WEBPAGE)
MONITOR_MAX_LINKS_PER_SOURCE = 200
MONITOR_MAX_RSS_ITEMS_PER_SOURCE = 200
REGULATORY_LINK_KEYWORDS = (
    ".pdf",
    "arrete",
    "arrêté",
    "autorisation",
    "avis",
    "calendrier",
    "cndp",
    "concertation",
    "datacenter",
    "data-center",
    "data_center",
    "decision",
    "décision",
    "enquete",
    "enquête",
    "icpe",
    "permis",
    "plu",
    "raccordement",
)

_SCRIPT_STYLE_RE = re.compile(
    r"<(script|style|noscript)\b[^>]*>.*?</\1>|<!--.*?-->",
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")
_TITLE_RE = re.compile(r"<title\b[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_ANCHOR_RE = re.compile(
    r"""<a\b[^>]*\bhref\s*=\s*(?:"([^"]+)"|'([^']+)')[^>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)
_WHITESPACE_RE = re.compile(r"\s+")
_UNSAFE_XML_RE = re.compile(rb"<!(?:DOCTYPE|ENTITY)\b", re.IGNORECASE)


class MonitorError(RuntimeError):
    """Raised when recurring monitoring cannot be configured, executed, or persisted safely."""


@dataclass(frozen=True)
class MonitorFetchResponse:
    """Bounded response returned by a monitor fetcher."""

    content: bytes
    final_url: str
    content_type: str = ""


MonitorFetcher = Callable[[DiscoverySource], MonitorFetchResponse]


def _default_fetcher(source: DiscoverySource) -> MonitorFetchResponse:
    hostname = urlsplit(source.url).hostname
    if not hostname:
        raise MonitorError(f"Source {source.id} has no valid hostname: {source.url}")
    accept = (
        "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.1"
        if source.collection_method is CollectionMethod.RSS
        else "text/html, application/xhtml+xml, application/xml;q=0.9, */*;q=0.1"
    )
    try:
        response: SafeHttpResponse = request_http(
            source.url,
            allowed_hosts={hostname},
            accept=accept,
            user_agent=MONITOR_USER_AGENT,
            timeout=MONITOR_TIMEOUT_SECONDS,
            max_bytes=MONITOR_MAX_RESPONSE_BYTES,
            attempts=MONITOR_ATTEMPTS,
        )
    except SafeHttpError as error:
        raise MonitorError(str(error)) from error
    return MonitorFetchResponse(
        content=response.content,
        final_url=response.final_url,
    )


def assess_registry_health(
    registry: SourceRegistry,
    *,
    as_of: date | None = None,
    warn_days: int = 30,
) -> dict[str, Any]:
    """Inspect enabled/disabled sources, cadence coverage, and upcoming review dates."""
    if warn_days < 0:
        raise MonitorError("warn_days must not be negative")
    reference_date = as_of or datetime.now(UTC).date()
    warning_cutoff = reference_date + timedelta(days=warn_days)
    enabled_sources = [source for source in registry.sources if source.enabled]
    disabled_sources = [source for source in registry.sources if not source.enabled]
    cadence_counts = Counter(source.cadence.value for source in enabled_sources)
    method_counts = Counter(source.collection_method.value for source in enabled_sources)

    overdue_review: list[dict[str, Any]] = []
    due_soon_review: list[dict[str, Any]] = []
    for source in sorted(
        registry.sources, key=lambda item: (item.review_after or date.max, item.id)
    ):
        if source.review_after is None:
            continue
        days_remaining = (source.review_after - reference_date).days
        entry = {
            "id": source.id,
            "name": source.name,
            "enabled": source.enabled,
            "review_after": source.review_after.isoformat(),
            "days_remaining": days_remaining,
            "url": source.url,
            "notes": source.notes,
        }
        if source.review_after < reference_date:
            overdue_review.append(entry)
        elif source.review_after <= warning_cutoff:
            due_soon_review.append(entry)

    return {
        "as_of": reference_date.isoformat(),
        "warn_days": warn_days,
        "registry_version": registry.version,
        "registry_updated_at": registry.updated_at.isoformat(),
        "total_sources": len(registry.sources),
        "enabled_sources": len(enabled_sources),
        "disabled_sources": len(disabled_sources),
        "enabled_by_cadence": dict(sorted(cadence_counts.items())),
        "enabled_by_method": dict(sorted(method_counts.items())),
        "overdue_review": overdue_review,
        "due_soon_review": due_soon_review,
    }


def select_monitor_sources(
    registry: SourceRegistry,
    *,
    cadence: DiscoveryCadence | None = None,
    priority_min: int = 1,
    methods: tuple[CollectionMethod, ...] = MONITOR_DEFAULT_METHODS,
    source_ids: tuple[str, ...] | None = None,
) -> list[DiscoverySource]:
    """Select enabled monitorable sources in deterministic priority order."""
    if not 1 <= priority_min <= 5:
        raise MonitorError("priority_min must be between 1 and 5")
    requested_ids = set(source_ids) if source_ids else None
    if requested_ids is not None:
        known_ids = {source.id for source in registry.sources}
        unknown = sorted(requested_ids - known_ids)
        if unknown:
            raise MonitorError(f"Unknown source id(s): {', '.join(unknown)}")
    selected = [
        source
        for source in registry.selected_sources(enabled_only=True)
        if source.priority >= priority_min
        and source.collection_method in methods
        and (cadence is None or source.cadence is cadence)
        and (requested_ids is None or source.id in requested_ids)
    ]
    return selected


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1].casefold()
    return tag.casefold()


def _child_text(element: ET.Element, *names: str) -> str | None:
    wanted = {name.casefold() for name in names}
    for child in element:
        if _local_tag(child.tag) in wanted:
            text = _WHITESPACE_RE.sub(" ", (child.text or "").strip())
            if text:
                return text
    return None


def _entry_link(element: ET.Element, *, base_url: str) -> str | None:
    for child in element:
        if _local_tag(child.tag) != "link":
            continue
        href = (child.attrib.get("href") or "").strip()
        if href:
            return urljoin(base_url, href)
        text = (child.text or "").strip()
        if text:
            return urljoin(base_url, text)
    return None


def parse_rss_feed(raw_bytes: bytes, *, source_url: str) -> list[dict[str, Any]]:
    """Parse RSS 2.0 or Atom XML safely without external entity resolution."""
    if _UNSAFE_XML_RE.search(raw_bytes):
        raise MonitorError("Refused XML feed containing DOCTYPE or ENTITY declaration")
    try:
        root = ET.fromstring(raw_bytes)
    except ET.ParseError as error:
        raise MonitorError(f"Invalid RSS/Atom XML: {error}") from error

    items: list[dict[str, Any]] = []
    seen_fingerprints: set[str] = set()
    for element in root.iter():
        tag_name = _local_tag(element.tag)
        if tag_name not in {"item", "entry"}:
            continue
        title = _child_text(element, "title")
        link = _entry_link(element, base_url=source_url)
        guid = _child_text(element, "guid", "id")
        published = _child_text(element, "pubDate", "published", "updated")
        publisher = _child_text(element, "source", "author")
        if not title and not link:
            continue
        fingerprint_basis = guid or link or title or ""
        fingerprint = hashlib.sha256(fingerprint_basis.encode("utf-8")).hexdigest()[:24]
        if fingerprint in seen_fingerprints:
            continue
        seen_fingerprints.add(fingerprint)
        items.append(
            {
                "fingerprint": fingerprint,
                "title": title or "(untitled)",
                "link": link,
                "published": published,
                "publisher": publisher,
                "guid": guid,
            }
        )
        if len(items) >= MONITOR_MAX_RSS_ITEMS_PER_SOURCE:
            break
    return items


def extract_webpage_digest(
    raw_bytes: bytes,
    *,
    base_url: str,
    search_terms: list[str],
) -> dict[str, Any]:
    """Normalize webpage text and extract relevant links for deterministic diffing."""
    decoded = raw_bytes.decode("utf-8", errors="replace")
    title_match = _TITLE_RE.search(decoded)
    page_title = (
        _WHITESPACE_RE.sub(" ", html.unescape(title_match.group(1))).strip()
        if title_match
        else None
    )
    cleaned_html = _SCRIPT_STYLE_RE.sub(" ", decoded)
    normalized_text = _WHITESPACE_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", cleaned_html))).strip()
    normalized_sha256 = hashlib.sha256(normalized_text.encode("utf-8")).hexdigest()

    normalized_terms = [term.casefold() for term in search_terms if term.strip()]
    match_tokens = tuple(dict.fromkeys([*normalized_terms, *REGULATORY_LINK_KEYWORDS]))

    links: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for href_double, href_single, raw_label in _ANCHOR_RE.findall(cleaned_html):
        href = html.unescape((href_double or href_single).strip())
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        absolute_url = urljoin(base_url, href)
        parsed = urlsplit(absolute_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            continue
        label = _WHITESPACE_RE.sub(" ", html.unescape(_TAG_RE.sub(" ", raw_label))).strip()
        haystack = f"{absolute_url} {label}".casefold()
        if not any(token in haystack for token in match_tokens):
            continue
        if absolute_url in seen_urls:
            continue
        seen_urls.add(absolute_url)
        links.append({"url": absolute_url, "label": label[:180] or absolute_url})
        if len(links) >= MONITOR_MAX_LINKS_PER_SOURCE:
            break

    links.sort(key=lambda item: item["url"])
    return {
        "page_title": page_title[:200] if page_title else None,
        "normalized_chars": len(normalized_text),
        "normalized_sha256": normalized_sha256,
        "matching_links": links,
    }


def load_previous_monitor_state(path: Path) -> dict[str, dict[str, Any]]:
    """Load per-source baseline state from a prior schema-v1 monitor manifest."""
    try:
        raw_bytes = read_regular_file(
            path, max_bytes=MONITOR_MAX_STATE_BYTES, label="previous monitor state"
        )
        payload = json.loads(raw_bytes.decode("utf-8"))
    except (UnsafeFileError, OSError, json.JSONDecodeError, UnicodeDecodeError) as error:
        raise MonitorError(f"Could not read previous monitor state {path}: {error}") from error

    if not isinstance(payload, dict) or payload.get("schema_version") != MONITOR_SCHEMA_VERSION:
        raise MonitorError(f"Unsupported previous monitor state schema in {path}")
    results = payload.get("results")
    if not isinstance(results, list):
        raise MonitorError(f"Previous monitor state {path} is missing results list")

    baseline: dict[str, dict[str, Any]] = {}
    for entry in results:
        if not isinstance(entry, dict) or not isinstance(entry.get("source_id"), str):
            continue
        baseline[entry["source_id"]] = entry
    return baseline


def run_source_monitor(
    registry: SourceRegistry,
    *,
    output_root: Path = Path("data/discovery"),
    cadence: DiscoveryCadence | None = None,
    priority_min: int = 1,
    methods: tuple[CollectionMethod, ...] = MONITOR_DEFAULT_METHODS,
    source_ids: tuple[str, ...] | None = None,
    previous_state: dict[str, dict[str, Any]] | None = None,
    fetcher: MonitorFetcher | None = None,
    generated_at: datetime | None = None,
    dry_run: bool = False,
    warn_days: int = 30,
) -> dict[str, Any]:
    """Execute one bounded, quarantine-only recurring monitoring sweep."""
    timestamp = generated_at or datetime.now(UTC)
    if timestamp.tzinfo is None:
        raise MonitorError("generated_at must include a timezone")
    timestamp_utc = timestamp.astimezone(UTC)
    stamp = timestamp_utc.strftime("%Y%m%dT%H%M%SZ")

    selected = select_monitor_sources(
        registry,
        cadence=cadence,
        priority_min=priority_min,
        methods=methods,
        source_ids=source_ids,
    )
    baseline = previous_state or {}
    active_fetcher = fetcher or _default_fetcher

    results: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    changed_count = 0
    unchanged_count = 0
    failed_count = 0
    total_new_rss_items = 0
    total_new_links = 0

    for source in selected:
        prev = baseline.get(source.id)
        if dry_run:
            results.append(
                {
                    "source_id": source.id,
                    "source_name": source.name,
                    "collection_method": source.collection_method.value,
                    "cadence": source.cadence.value,
                    "priority": source.priority,
                    "url": source.url,
                    "status": "planned",
                    "changed": False,
                }
            )
            continue

        try:
            response = active_fetcher(source)
            raw_hash = hashlib.sha256(response.content).hexdigest()
            raw_suffix = ".xml" if source.collection_method is CollectionMethod.RSS else ".html"
            raw_path = (
                output_root / "raw" / f"monitor-{source.id}-{stamp}-{raw_hash[:12]}{raw_suffix}"
            )
            write_new_regular_file(raw_path, response.content, label="monitor raw snapshot")

            if source.collection_method is CollectionMethod.RSS:
                items = parse_rss_feed(response.content, source_url=response.final_url)
                prev_fingerprints = set(prev.get("seen_fingerprints", [])) if prev else set()
                current_fingerprints = [item["fingerprint"] for item in items]
                new_items = [item for item in items if item["fingerprint"] not in prev_fingerprints]
                changed = bool(new_items) if prev is not None else bool(items)
                if changed:
                    changed_count += 1
                else:
                    unchanged_count += 1
                total_new_rss_items += len(new_items)
                results.append(
                    {
                        "source_id": source.id,
                        "source_name": source.name,
                        "publisher": source.publisher,
                        "collection_method": source.collection_method.value,
                        "cadence": source.cadence.value,
                        "priority": source.priority,
                        "url": source.url,
                        "final_url": response.final_url,
                        "status": "changed" if changed else "unchanged",
                        "changed": changed,
                        "is_first_baseline": prev is None,
                        "raw_snapshot_path": str(raw_path),
                        "raw_sha256": raw_hash,
                        "total_items": len(items),
                        "new_items_count": len(new_items),
                        "new_items": new_items,
                        "seen_fingerprints": sorted(prev_fingerprints | set(current_fingerprints)),
                    }
                )
            else:
                digest = extract_webpage_digest(
                    response.content,
                    base_url=response.final_url,
                    search_terms=source.search_terms,
                )
                prev_hash = prev.get("normalized_sha256") if prev else None
                prev_link_urls = set(prev.get("seen_link_urls", [])) if prev else set()
                current_link_urls = [link["url"] for link in digest["matching_links"]]
                new_links = [
                    link for link in digest["matching_links"] if link["url"] not in prev_link_urls
                ]
                changed = (
                    (digest["normalized_sha256"] != prev_hash or bool(new_links))
                    if prev is not None
                    else False
                )
                if changed:
                    changed_count += 1
                else:
                    unchanged_count += 1
                total_new_links += len(new_links)
                results.append(
                    {
                        "source_id": source.id,
                        "source_name": source.name,
                        "publisher": source.publisher,
                        "collection_method": source.collection_method.value,
                        "cadence": source.cadence.value,
                        "priority": source.priority,
                        "url": source.url,
                        "final_url": response.final_url,
                        "status": "changed"
                        if changed
                        else ("baseline" if prev is None else "unchanged"),
                        "changed": changed,
                        "is_first_baseline": prev is None,
                        "raw_snapshot_path": str(raw_path),
                        "raw_sha256": raw_hash,
                        "page_title": digest["page_title"],
                        "normalized_chars": digest["normalized_chars"],
                        "normalized_sha256": digest["normalized_sha256"],
                        "matching_links_count": len(digest["matching_links"]),
                        "new_matching_links_count": len(new_links),
                        "new_matching_links": new_links,
                        "seen_link_urls": sorted(prev_link_urls | set(current_link_urls)),
                    }
                )
        except (MonitorError, UnsafeFileError, OSError) as error:
            failed_count += 1
            error_message = str(error)
            errors.append({"source_id": source.id, "url": source.url, "error": error_message})
            carried: dict[str, Any] = {
                "source_id": source.id,
                "source_name": source.name,
                "publisher": source.publisher,
                "collection_method": source.collection_method.value,
                "cadence": source.cadence.value,
                "priority": source.priority,
                "url": source.url,
                "status": "error",
                "changed": False,
                "error": error_message,
            }
            if prev is not None:
                for preserve_key in (
                    "normalized_sha256",
                    "seen_fingerprints",
                    "seen_link_urls",
                ):
                    if preserve_key in prev:
                        carried[preserve_key] = prev[preserve_key]
            results.append(carried)

    health = assess_registry_health(registry, as_of=timestamp_utc.date(), warn_days=warn_days)
    return {
        "schema_version": MONITOR_SCHEMA_VERSION,
        "mode": "quarantine_monitor",
        "canonical_mutations": False,
        "dry_run": dry_run,
        "generated_at": timestamp_utc.isoformat(),
        "registry_version": registry.version,
        "filters": {
            "cadence": cadence.value if cadence else None,
            "priority_min": priority_min,
            "methods": [method.value for method in methods],
            "source_ids": list(source_ids) if source_ids else None,
        },
        "registry_health": health,
        "summary": {
            "sources_selected": len(selected),
            "sources_checked": 0 if dry_run else len(selected) - failed_count,
            "sources_changed": changed_count,
            "sources_unchanged": unchanged_count,
            "sources_failed": failed_count,
            "new_rss_items": total_new_rss_items,
            "new_matching_links": total_new_links,
        },
        "results": results,
        "errors": errors,
    }


def build_monitor_digest_markdown(manifest: dict[str, Any]) -> str:
    """Render a concise human-review Markdown digest from a monitor run manifest."""
    summary = manifest["summary"]
    health = manifest["registry_health"]
    lines = [
        "# France Compute Watch — Recurring Monitor Digest",
        "",
        f"Generated at: `{manifest['generated_at']}`  ",
        f"Registry version: `{manifest['registry_version']}` | Dry run: `{manifest['dry_run']}` | "
        "Canonical mutations: `false`",
        "",
        "## Run summary",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Sources selected | {summary['sources_selected']} |",
        f"| Sources checked | {summary['sources_checked']} |",
        f"| Sources changed | {summary['sources_changed']} |",
        f"| Sources unchanged / baseline | {summary['sources_unchanged']} |",
        f"| Sources failed | {summary['sources_failed']} |",
        f"| New RSS leads | {summary['new_rss_items']} |",
        f"| New matching webpage links | {summary['new_matching_links']} |",
        "",
        "## Actionable changes requiring human review",
        "",
    ]

    changed_results = [
        item for item in manifest["results"] if item.get("changed") or item.get("new_items_count")
    ]
    if not changed_results:
        lines.append("- No new leads or webpage changes detected in this run.")
    else:
        for item in changed_results:
            lines.append(f"### {item['source_name']} (`{item['source_id']}`, P{item['priority']})")
            lines.append("")
            lines.append(f"- Source URL: {item['url']}")
            if item["collection_method"] == CollectionMethod.RSS.value:
                lines.append(
                    f"- New RSS items: {item['new_items_count']} of {item['total_items']} fetched"
                )
                for entry in item.get("new_items", [])[:15]:
                    pub = f" ({entry['published']})" if entry.get("published") else ""
                    url_part = f" — {entry['link']}" if entry.get("link") else ""
                    lines.append(f"  - {entry['title']}{pub}{url_part}")
            else:
                lines.append(
                    f"- Status: `{item['status']}` | Normalized SHA-256: "
                    f"`{item['normalized_sha256'][:16]}` | "
                    f"New matching links: {item['new_matching_links_count']}"
                )
                for link in item.get("new_matching_links", [])[:15]:
                    lines.append(f"  - [{link['label']}]({link['url']})")
            lines.append("")

    overdue = health.get("overdue_review", [])
    due_soon = health.get("due_soon_review", [])
    lines.extend(["## Registry maintenance alerts", ""])
    if not overdue and not due_soon:
        lines.append(
            "- No registry `review_after` dates are overdue or due within the warning window."
        )
    else:
        for entry in overdue:
            lines.append(
                f"- **OVERDUE** `{entry['id']}` (review_after `{entry['review_after']}`, "
                f"{abs(entry['days_remaining'])} days overdue): {entry['notes'] or entry['url']}"
            )
        for entry in due_soon:
            lines.append(
                f"- **DUE SOON** `{entry['id']}` (review_after `{entry['review_after']}`, "
                f"{entry['days_remaining']} days remaining): {entry['notes'] or entry['url']}"
            )

    errors = manifest.get("errors", [])
    if errors:
        lines.extend(["", "## Fetch errors", ""])
        for err in errors:
            lines.append(f"- `{err['source_id']}` ({err['url']}): {err['error']}")

    lines.extend(
        [
            "",
            "---",
            "Quarantine boundary preserved: this monitor never creates or updates canonical "
            "projects, sources, or claims automatically.",
            "",
        ]
    )
    return "\n".join(lines)


def write_monitor_manifest(path: Path, manifest: dict[str, Any]) -> None:
    """Write a schema-v1 monitor manifest once without overwriting prior evidence."""
    content = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        write_new_regular_file(path, content, label="monitor run manifest")
    except (OSError, UnsafeFileError) as error:
        raise MonitorError(f"Could not write monitor manifest {path}: {error}") from error


def write_monitor_digest(path: Path, markdown: str) -> None:
    """Write a Markdown monitoring digest once without overwriting prior digests."""
    try:
        write_new_regular_file(path, markdown.encode("utf-8"), label="monitor digest")
    except (OSError, UnsafeFileError) as error:
        raise MonitorError(f"Could not write monitor digest {path}: {error}") from error
