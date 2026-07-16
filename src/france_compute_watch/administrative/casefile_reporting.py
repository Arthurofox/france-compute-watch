"""Safe Markdown reporting for consolidated administrative casefiles."""

from __future__ import annotations

import hashlib
import html
import re
import tempfile
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

from pydantic import ValidationError

from france_compute_watch.administrative.casefile_catalog import verify_snapshot_reference
from france_compute_watch.administrative.casefile_io import (
    UnsafeCasefileInput,
    read_regular_bytes,
)
from france_compute_watch.administrative.casefile_schemas import CasefileManifest


class CasefileReportError(ValueError):
    """Raised when a casefile report cannot be generated from coherent snapshots."""


MAX_CASEFILE_MANIFEST_BYTES = 100 * 1024 * 1024


def _read_manifest(path: Path) -> CasefileManifest:
    try:
        _, raw = read_regular_bytes(path, "casefile manifest", MAX_CASEFILE_MANIFEST_BYTES)
        manifest = CasefileManifest.model_validate_json(raw)
    except UnsafeCasefileInput as error:
        raise CasefileReportError(str(error)) from error
    except ValidationError as error:
        raise CasefileReportError(f"Invalid casefile manifest {path}: {error}") from error
    for input_snapshot in manifest.inputs:
        input_path = Path(input_snapshot.path)
        try:
            _, input_raw = read_regular_bytes(
                input_path, "casefile input", MAX_CASEFILE_MANIFEST_BYTES
            )
            actual_hash = hashlib.sha256(input_raw).hexdigest()
        except UnsafeCasefileInput as error:
            raise CasefileReportError(str(error)) from error
        if actual_hash != input_snapshot.content_hash:
            raise CasefileReportError(
                f"Casefile input hash mismatch for {input_path}; refusing stale report"
            )
    manifest_path_by_hash = {item.content_hash: Path(item.path) for item in manifest.inputs}
    verified_raw: set[tuple[str, str, str]] = set()
    for record in manifest.evidence_catalog:
        if record.source_kind == "discovery_inventory":
            continue
        key = (
            record.raw_snapshot_path,
            record.raw_snapshot_hash,
            record.source_manifest_hash,
        )
        if key in verified_raw:
            continue
        source_manifest_path = manifest_path_by_hash.get(record.source_manifest_hash)
        if source_manifest_path is None:
            raise CasefileReportError("Evidence references an unknown source manifest hash")
        try:
            verify_snapshot_reference(
                record.raw_snapshot_path,
                record.raw_snapshot_hash,
                source_manifest_path,
                f"{record.source_kind} report provenance",
            )
        except ValueError as error:
            raise CasefileReportError(str(error)) from error
        verified_raw.add(key)

    input_by_kind = {item.kind: Path(item.path) for item in manifest.inputs}
    try:
        from france_compute_watch.administrative.casefiles import build_casefiles

        with tempfile.TemporaryDirectory(prefix="fcw-casefile-verify-") as temporary:
            rebuilt_path = Path(temporary) / "casefiles.json"
            build_casefiles(
                input_by_kind["inventory"],
                input_by_kind["carto"],
                input_by_kind["icpe"],
                input_by_kind["sitadel"],
                rebuilt_path,
                now=manifest.generated_at,
            )
            rebuilt = CasefileManifest.model_validate_json(rebuilt_path.read_text(encoding="utf-8"))
    except (OSError, ValidationError, ValueError) as error:
        raise CasefileReportError(f"Could not reproduce casefile derivation: {error}") from error
    if rebuilt.model_dump(mode="json") != manifest.model_dump(mode="json"):
        raise CasefileReportError(
            "Casefile derived content mismatch; refusing a modified or stale report"
        )
    return manifest


def _markdown_text(value: object) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    escaped = html.escape(text, quote=True)
    for character in ("\\", "|", "`", "[", "]", "*", "_"):
        escaped = escaped.replace(character, f"\\{character}")
    return escaped or "—"


def _safe_link(label: object, url: str | None) -> str:
    safe_label = _markdown_text(label)
    if not url:
        return safe_label
    if any(ord(character) < 32 or ord(character) == 127 for character in url):
        return safe_label
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return safe_label
    try:
        port = parsed.port
    except ValueError:
        return safe_label
    del port
    safe_url = urlunsplit(
        (
            "https",
            parsed.netloc,
            quote(parsed.path, safe="/%:@-._~!$&'*,;=+"),
            quote(parsed.query, safe="=&%:@/?-._~!$'*,;+"),
            quote(parsed.fragment, safe="=&%:@/?-._~!$'*,;+"),
        )
    )
    return f"[{safe_label}]({safe_url})"


def _evidence_label(record) -> str:
    payload = record.factual_payload
    if record.source_kind == "sitadel":
        label = f"{payload.get('permit_type', '')} {payload.get('permit_number', '')}".strip()
    elif record.source_kind == "icpe":
        label = f"AIOT {record.natural_key}"
    elif record.source_kind == "carto":
        label = record.natural_key
    else:
        label = payload.get("name") or record.natural_key
    return _safe_link(label, record.source_url)


def write_casefile_report(manifest_path: Path, output_path: Path) -> None:
    """Write a human-review report and recheck every input manifest hash."""
    manifest = _read_manifest(manifest_path)
    catalog = {record.evidence_id: record for record in manifest.evidence_catalog}
    axis_counts: dict[str, dict[str, int]] = {}
    for casefile in manifest.casefiles:
        for axis in casefile.evidence_axes:
            axis_counts.setdefault(axis.axis, {})[axis.signal] = (
                axis_counts.setdefault(axis.axis, {}).get(axis.signal, 0) + 1
            )
    lines = [
        "# Administrative Evidence Casefiles",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Generated: `{manifest.generated_at.isoformat()}`  ",
        f"Casefiles: {manifest.casefile_count}  ",
        f"Deduplicated evidence records: {manifest.evidence_record_count}  ",
        f"Shared administrative records: {manifest.shared_record_count}",
        "",
        "This consolidation created no canonical claim or status change. Evidence-axis labels "
        "are review signals, not verified project states. Shared records are review links, not "
        "merge instructions.",
        "",
        "## Input snapshots",
        "",
        "| Kind | Run | SHA-256 | Path |",
        "| --- | --- | --- | --- |",
    ]
    for input_snapshot in manifest.inputs:
        lines.append(
            f"| {_markdown_text(input_snapshot.kind)} | "
            f"{_markdown_text(input_snapshot.run_id or '—')} | "
            f"`{input_snapshot.content_hash}` | {_markdown_text(input_snapshot.path)} |"
        )
    lines.extend(
        [
            "",
            "## Evidence-axis coverage",
            "",
            "| Axis | Strong leads | Leads | Conflicted | No signal |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for axis in ("location", "existence", "construction", "completion", "operation"):
        counts = axis_counts.get(axis, {})
        lines.append(
            f"| `{axis}` | {counts.get('strong_lead', 0)} | {counts.get('lead', 0)} | "
            f"{counts.get('conflicted', 0)} | {counts.get('no_signal', 0)} |"
        )
    lines.extend(
        [
            "",
            "## Review queue",
            "",
            "The score ranks analyst urgency; it is not a confidence or truth probability.",
            "",
            "| Rank | Score | Site proposal | Main reasons |",
            "| ---: | ---: | --- | --- |",
        ]
    )
    for item in manifest.review_queue:
        reasons = "; ".join(_markdown_text(reason) for reason in item.reasons) or "—"
        lines.append(
            f"| {item.rank} | {item.review_priority_score} | `{_markdown_text(item.site_id)}` | "
            f"{reasons} |"
        )
    lines.extend(
        [
            "",
            "## Shared administrative records",
            "",
            "| Source | Record | Site proposals | Scope result |",
            "| --- | --- | --- | --- |",
        ]
    )
    if not manifest.shared_records:
        lines.append("| — | — | — | No shared administrative record |")
    for overlap in manifest.shared_records:
        record = catalog[overlap.evidence_id]
        sites = ", ".join(f"`{_markdown_text(site_id)}`" for site_id in overlap.site_ids)
        lines.append(
            f"| `{overlap.source_kind}` | {_evidence_label(record)} | {sites} | "
            f"{_markdown_text(overlap.review_note)} |"
        )
    lines.extend(["", "## Casefile details", ""])
    for casefile in manifest.casefiles:
        names = ", ".join(_markdown_text(name) for name in casefile.candidate_names[:4]) or "—"
        lines.extend(
            [
                f"### `{_markdown_text(casefile.site_id)}`",
                "",
                f"Candidates: {names}  ",
                f"Review priority: {casefile.review_priority_score}/100  ",
                f"Upstream assessment: `{_markdown_text(casefile.upstream_status_assessment)}`",
                "",
                "| Axis | Signal | Rationale |",
                "| --- | --- | --- |",
            ]
        )
        for axis in casefile.evidence_axes:
            lines.append(f"| `{axis.axis}` | `{axis.signal}` | {_markdown_text(axis.rationale)} |")
        evidence_labels = [
            _evidence_label(catalog[evidence_id])
            for evidence_id in casefile.evidence_refs
            if catalog[evidence_id].source_kind in {"icpe", "sitadel"}
        ]
        lines.extend(
            [
                "",
                "Administrative records: " + (", ".join(evidence_labels) or "none"),
                "",
                "Contradictions: "
                + (
                    "; ".join(_markdown_text(value) for value in casefile.contradictions)
                    or "none recorded"
                ),
                "",
                "Research gaps: "
                + "; ".join(_markdown_text(value) for value in casefile.research_gaps),
                "",
            ]
        )
    lines.extend(
        [
            "## Interpretation boundary",
            "",
            "A parcel, permit, DOC, DAACT, ICPE record, PeeringDB facility, OSM object, or "
            "operator portfolio entry remains scoped to its source. DOC is a work-start lead; "
            "DAACT is an administrative-completion lead. Neither proves commissioning. ICPE "
            "state applies only to the named regulated installation. No automatic merge was "
            "performed and no operational status was promoted.",
            "",
            f"Machine-readable provenance is retained in `{_markdown_text(manifest_path)}`.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
