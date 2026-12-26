"""Shared errors for non-blocking TIA reference-data enrichment."""


class TIAResearchReferenceResolutionError(ValueError):
    """The exact product identity or approved reference snapshot is unavailable."""
