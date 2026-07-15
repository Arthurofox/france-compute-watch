"""Tests for transparent non-mutating claim resolution."""

from datetime import UTC, date, datetime

from sqlalchemy.orm import Session

from france_compute_watch.models import Claim, Project, SourceDocument, SourceType
from france_compute_watch.resolution import resolve_claims, score_claim


def make_source(
    *,
    title: str,
    source_type: SourceType,
    authority_score: float,
    is_primary: bool,
    content_hash: str,
) -> SourceDocument:
    return SourceDocument(
        publisher="Fictional Publisher",
        title=title,
        source_type=source_type,
        published_at=date(2025, 1, 1),
        retrieved_at=datetime(2025, 1, 2, tzinfo=UTC),
        is_primary=is_primary,
        authority_score=authority_score,
        content_hash=content_hash,
    )


def test_resolution_prefers_stronger_source_and_preserves_competitor(db_session: Session) -> None:
    project = Project(canonical_name="Example Compute Campus Alpha")
    planning = make_source(
        title="Fictional Planning Decision",
        source_type=SourceType.PLANNING_DOCUMENT,
        authority_score=90,
        is_primary=True,
        content_hash="a" * 64,
    )
    press = make_source(
        title="Fictional Trade Article",
        source_type=SourceType.TRADE_PRESS,
        authority_score=60,
        is_primary=False,
        content_hash="b" * 64,
    )
    first = Claim(
        project=project,
        source_document=planning,
        field_name="announced_it_mw",
        value_number=24,
        unit="MW",
        confidence=0.9,
    )
    second = Claim(
        project=project,
        source_document=press,
        field_name="announced_it_mw",
        value_number=30,
        unit="MW",
        confidence=0.8,
    )
    db_session.add_all((project, planning, press, first, second))
    db_session.flush()

    resolved = resolve_claims(project.claims, "announced_it_mw", as_of=date(2025, 2, 1))

    assert resolved.best is not None
    assert resolved.best.value == 24
    assert [candidate.value for candidate in resolved.competing] == [30]
    assert resolved.has_conflict is True
    assert len(project.claims) == 2


def test_primary_source_bonus_is_part_of_score(db_session: Session) -> None:
    project = Project(canonical_name="Example Building Beta")
    source = make_source(
        title="Fictional Operator Notice",
        source_type=SourceType.COMPANY_DOCUMENT,
        authority_score=70,
        is_primary=True,
        content_hash="c" * 64,
    )
    claim = Claim(
        project=project,
        source_document=source,
        field_name="status",
        value_text="planning",
        confidence=1,
    )
    db_session.add_all((project, source, claim))
    db_session.flush()

    assert score_claim(claim, as_of=date(2025, 1, 1)) == 135


def test_status_resolution_accounts_for_credible_temporal_progression(
    db_session: Session,
) -> None:
    project = Project(canonical_name="Example Campus Status History")
    earlier_source = make_source(
        title="Fictional Early Trade Report",
        source_type=SourceType.TRADE_PRESS,
        authority_score=60,
        is_primary=False,
        content_hash="d" * 64,
    )
    later_source = make_source(
        title="Fictional Later Local Report",
        source_type=SourceType.LOCAL_PRESS,
        authority_score=60,
        is_primary=False,
        content_hash="e" * 64,
    )
    later_source.published_at = date(2025, 1, 1)
    earlier = Claim(
        project=project,
        source_document=earlier_source,
        field_name="status",
        value_text="planning",
        confidence=0.8,
        valid_from=date(2024, 1, 1),
    )
    later = Claim(
        project=project,
        source_document=later_source,
        field_name="status",
        value_text="cancelled",
        confidence=0.9,
        valid_from=date(2025, 1, 1),
    )
    db_session.add_all((project, earlier_source, later_source, earlier, later))
    db_session.flush()

    resolved = resolve_claims(project.claims, "status", as_of=date(2025, 2, 1))

    assert resolved.best is not None
    assert resolved.best.value == "cancelled"
    assert resolved.has_conflict is True
