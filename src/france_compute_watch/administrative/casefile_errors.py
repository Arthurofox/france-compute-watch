"""Shared exceptions for administrative casefile construction."""


class CasefileBuildError(ValueError):
    """Raised when casefiles cannot be built without mixing or weakening provenance."""
