"""Provider-neutral domain foundation for the AI Group platform."""

from .models import (
    Assignment,
    AssignmentStatus,
    Business,
    Company,
    Department,
    Employee,
    Group,
    JobRole,
    LegalEntity,
    Scope,
)

__all__ = [
    "Assignment", "AssignmentStatus", "Business", "Company", "Department",
    "Employee", "Group", "JobRole", "LegalEntity", "Scope",
]
