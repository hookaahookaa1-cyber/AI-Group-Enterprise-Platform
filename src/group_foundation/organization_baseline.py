"""Approved central organization reference data and deterministic seeding.

Seeding creates planned registry records only. It does not create login
accounts, credentials, deployed agents, or live employment relationships.
"""

from .errors import RecordNotFoundError
from .models import AssignmentStatus, Scope

DEPARTMENTS = (
    ("DEP-001", "Strategy & Business Development"),
    ("DEP-002", "Finance & Administration"),
    ("DEP-003", "Marketing & Communications"),
    ("DEP-004", "Operations & Organizational Management"),
    ("DEP-005", "Human Resources & Talent Management"),
    ("DEP-006", "Learning, Development & Knowledge Management"),
    ("DEP-007", "AI Research, Innovation & Technology Intelligence"),
    ("DEP-008", "Technology & AI Systems"),
    ("DEP-009", "Legal & Governance"),
)

CENTRAL_WORKFORCE = (
    ("EMP-001", "أحمد المصري", "AI Group CEO"),
    ("EMP-002", "محمود عبدالعزيز", "Strategy & Business Development Director"),
    ("EMP-003", "كريم منصور", "Finance, Administration, Legal & Governance Manager (temporary multi-assignment)"),
    ("EMP-004", "مريم الشربيني", "Marketing & Communications Director"),
    ("EMP-005", "مصطفى حمدي", "Operations & Organizational Management Director"),
    ("EMP-006", "نورهان السيد", "HR & Learning Manager (temporary dual assignment)"),
    ("EMP-007", "عمر فؤاد", "AI Research & Innovation Director"),
    ("EMP-008", "يوسف عادل", "Technology & AI Systems Director"),
)

# Multi-department temporary assignments remain separate records.
CENTRAL_ROLE_ASSIGNMENTS = (
    ("EMP-001", None, "AI Group CEO"),
    ("EMP-002", "DEP-001", "Strategy & Business Development Director"),
    ("EMP-003", "DEP-002", "Finance, Administration, Legal & Governance Manager (temporary multi-assignment)"),
    ("EMP-003", "DEP-009", "Finance, Administration, Legal & Governance Manager (temporary multi-assignment)"),
    ("EMP-004", "DEP-003", "Marketing & Communications Director"),
    ("EMP-005", "DEP-004", "Operations & Organizational Management Director"),
    ("EMP-006", "DEP-005", "HR & Learning Manager (temporary dual assignment)"),
    ("EMP-006", "DEP-006", "HR & Learning Manager (temporary dual assignment)"),
    ("EMP-007", "DEP-007", "AI Research & Innovation Director"),
    ("EMP-008", "DEP-008", "Technology & AI Systems Director"),
)


def seed_approved_central_organization(application, group_id: str = "GRP-001") -> None:
    """Persist the approved 9-department/8-employee plan as planned registry data."""
    repository = application.repository
    if group_id not in repository.groups:
        raise RecordNotFoundError(f"Group not found: {group_id}")

    with repository.transaction():
        for department_id, name in DEPARTMENTS:
            application.create_department(department_id, name)

        for employee_id, name, _ in CENTRAL_WORKFORCE:
            application.create_employee(employee_id, name, "virtual")

        for employee_id, department_id, role_title in CENTRAL_ROLE_ASSIGNMENTS:
            suffix = "EXEC" if department_id is None else department_id
            role_id = ("ROLE-AI-GROUP-CEO" if department_id is None
                       else "ROLE-" + employee_id + "-" + suffix)
            application.create_role(role_id, role_title, department_id)
            application.create_assignment(
                "ASN-" + employee_id + "-" + suffix,
                employee_id, role_id, Scope(group_id), AssignmentStatus.ASSIGNED,
            )

        for employee_id, _, _ in CENTRAL_WORKFORCE:
            application.create_identity(
                "ID-" + employee_id, employee_id,
                principal_type="virtual_agent", status="planned",
            )

        for employee_id, _, _ in CENTRAL_WORKFORCE:
            if employee_id != "EMP-001":
                application.create_reporting_relationship(
                    "RPT-EMP-001-" + employee_id, "EMP-001", employee_id, group_id,
                )
