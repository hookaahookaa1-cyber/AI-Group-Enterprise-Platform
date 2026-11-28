"""Departmental operating-system catalogs and reference contracts."""

from .catalog import DepartmentCapabilityCatalog, CatalogReferenceError
from .models import (
    CatalogStatus,
    DepartmentServiceDefinition,
    DepartmentTaskDefinition,
    EvaluationCaseCategory,
    EvaluationCaseDefinition,
    EvaluationSuiteDefinition,
    PromptPackageDefinition,
    ScopePolicy,
    ToolEffect,
    ToolManifestDefinition,
)
from .task_binding import (
    BoundDepartmentTaskPackage,
    TaskEnvelopeCatalogBinder,
    TaskPackageBindingError,
)

__all__ = [
    "BoundDepartmentTaskPackage",
    "CatalogReferenceError",
    "CatalogStatus",
    "DepartmentCapabilityCatalog",
    "DepartmentServiceDefinition",
    "DepartmentTaskDefinition",
    "EvaluationCaseCategory",
    "EvaluationCaseDefinition",
    "EvaluationSuiteDefinition",
    "PromptPackageDefinition",
    "ScopePolicy",
    "TaskEnvelopeCatalogBinder",
    "TaskPackageBindingError",
    "ToolEffect",
    "ToolManifestDefinition",
]
