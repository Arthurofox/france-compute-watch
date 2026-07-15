"""Tests for deterministic normalization and duplicate review scoring."""

from france_compute_watch.normalization import (
    candidate_deduplication_key,
    normalize_company_name,
    normalize_municipality,
    normalize_text,
    normalize_url,
    potential_duplicate_score,
)


def test_text_company_and_municipality_normalization() -> None:
    assert normalize_text("  Île-de-France / Énergie  ") == "ile de france energie"
    assert normalize_company_name("Example Compute, S.A.S.") == "example compute"
    assert normalize_municipality("Ville de Saint-Étienne") == "saint etienne"


def test_url_normalization_removes_tracking_and_fragment() -> None:
    url = "HTTPS://Example.Invalid:443//news/item/?utm_source=test&b=2&a=1#section"
    assert normalize_url(url) == "https://example.invalid/news/item?a=1&b=2"


def test_candidate_key_is_stable() -> None:
    left = candidate_deduplication_key("Example SAS", "Évry", "Campus A")
    right = candidate_deduplication_key("example", "Evry", "campus-a")
    assert left == right


def test_potential_duplicate_is_explanatory_and_non_binary() -> None:
    result = potential_duplicate_score(
        left_name="Example Compute Campus Alpha",
        left_operator="Example Compute SAS",
        left_municipality="Example-sur-Seine",
        right_name="Example Compute Campus Alfa",
        right_operator="Example Compute",
        right_municipality="Example-sur-Seine",
    )
    assert result.score > 0.9
    assert "municipality matches" in result.explanation
