"""Immutable, versioned records for operational readiness assessments."""
from __future__ import annotations

from dataclasses import dataclass

from group_foundation.models import Scope
from tia.requests.models import OperationalModule

from .operational import OperationalAnalysisResult, OperationalInput


@dataclass(frozen=True, slots=True)
class OperationalAssessmentRecord:
    assessment_id: str
    request_id: str
    scope: Scope
    version: int
    assessed_at: str
    inputs: tuple[OperationalInput, ...]
    results: tuple[OperationalAnalysisResult, ...]
    module_fingerprints: tuple[tuple[str, str], ...]
    input_fingerprint: str

    def __post_init__(self) -> None:
        for name in ("assessment_id", "request_id", "assessed_at", "input_fingerprint"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if not isinstance(self.scope, Scope) or not self.scope.group_id.strip() or not self.scope.business_id:
            raise ValueError("An exact Group and Business scope is required")
        if isinstance(self.version, bool) or not isinstance(self.version, int) or self.version < 1:
            raise ValueError("version must be a positive integer")
        if any(not isinstance(item, OperationalInput) for item in self.inputs):
            raise ValueError("inputs must contain OperationalInput records")
        if any(not isinstance(item, OperationalAnalysisResult) for item in self.results):
            raise ValueError("results must contain OperationalAnalysisResult records")
        modules = tuple(item.module for item in self.results)
        expected = tuple(OperationalModule)
        if len(modules) != len(expected) or set(modules) != set(expected):
            raise ValueError("Every operational module must have exactly one result")
        fingerprint_modules = tuple(key for key, _ in self.module_fingerprints)
        if set(fingerprint_modules) != {item.value for item in expected} or len(fingerprint_modules) != len(expected):
            raise ValueError("A fingerprint is required for every operational module")
        if any(not isinstance(value, str) or not value.strip() for _, value in self.module_fingerprints):
            raise ValueError("Module fingerprints must be non-empty")
