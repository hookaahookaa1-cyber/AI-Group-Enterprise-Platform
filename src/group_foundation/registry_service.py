"""Group/company/business and organizational registry use cases."""

from __future__ import annotations

from .errors import DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (
    Assignment, Business, Company, Department, Employee, Group, JobRole,
    LegalEntity, PrincipalIdentity, ReportingRelationship,
)
from .repository import AuditEvent, RegistryRepository


class RegistryService:
    def __init__(self, repository: RegistryRepository) -> None:
        self.repository = repository

    def _record_registry_creation(self, resource_type: str, resource_id: str, scope_key: str) -> None:
        self.repository.append_audit(AuditEvent(
            event_id=f"registry:create:{resource_type}:{resource_id}",
            actor_id="SYSTEM", action=f"registry.create.{resource_type}",
            resource_type=resource_type, resource_id=resource_id,
            scope_key=scope_key, outcome="created",
        ))

    def register_group(self, record: Group) -> None:
        if not record.group_id.strip() or not record.name.strip():
            raise InvalidRecordError("Group ID and name are required")
        with self.repository.transaction():
            self.repository.add_group(record)
            self._record_registry_creation("group", record.group_id, f"group:{record.group_id}")

    def register_company(self, record: Company) -> None:
        if not record.company_id.strip() or not record.name.strip():
            raise InvalidRecordError("Company ID and name are required")
        if self.repository.get_group(record.group_id) is None:
            raise RecordNotFoundError(f"Group not found: {record.group_id}")
        with self.repository.transaction():
            self.repository.add_company(record)
            self._record_registry_creation("company", record.company_id, f"group:{record.group_id}")

    def register_business(self, record: Business) -> None:
        if not record.business_id.strip() or not record.name.strip():
            raise InvalidRecordError("Business ID and name are required")
        company = self.repository.get_company(record.company_id)
        if company is None:
            raise RecordNotFoundError(f"Company not found: {record.company_id}")
        if company.group_id != record.group_id:
            raise InvalidRecordError("Business and company must belong to the same group")
        with self.repository.transaction():
            self.repository.add_business(record)
            self._record_registry_creation("business", record.business_id, f"business:{record.business_id}")

    def register_legal_entity(self, record: LegalEntity) -> None:
        if self.repository.get_company(record.company_id) is None:
            raise RecordNotFoundError(f"Company not found: {record.company_id}")
        if not all((record.registered_name.strip(), record.jurisdiction.strip(),
                    record.registration_evidence_ref.strip())):
            raise InvalidRecordError(
                "Legal entity requires registered name, jurisdiction and evidence reference"
            )
        with self.repository.transaction():
            self.repository.add_legal_entity(record)
            self._record_registry_creation("legal_entity", record.legal_entity_id, f"company:{record.company_id}")

    def register_department(self, record: Department) -> None:
        if not record.department_id.strip() or not record.name.strip():
            raise InvalidRecordError("Department ID and name are required")
        with self.repository.transaction():
            self.repository.add_department(record)
            self._record_registry_creation("department", record.department_id, "organization:central")

    def register_employee(self, record: Employee) -> None:
        if not record.employee_id.strip() or not record.name.strip():
            raise InvalidRecordError("Employee ID and name are required")
        with self.repository.transaction():
            self.repository.add_employee(record)
            self._record_registry_creation("employee", record.employee_id, f"employee:{record.employee_id}")

    def register_role(self, record: JobRole) -> None:
        if not record.role_id.strip() or not record.title.strip():
            raise InvalidRecordError("Role ID and title are required")
        if record.department_id is not None and self.repository.get_department(record.department_id) is None:
            raise RecordNotFoundError(f"Department not found: {record.department_id}")
        with self.repository.transaction():
            self.repository.add_role(record)
            scope = f"department:{record.department_id}" if record.department_id else "organization:central"
            self._record_registry_creation("role", record.role_id, scope)

    def register_assignment(self, record: Assignment) -> None:
        if self.repository.get_employee(record.employee_id) is None:
            raise RecordNotFoundError(f"Employee not found: {record.employee_id}")
        if self.repository.get_role(record.role_id) is None:
            raise RecordNotFoundError(f"Role not found: {record.role_id}")
        if self.repository.get_group(record.scope.group_id) is None:
            raise RecordNotFoundError(f"Group not found: {record.scope.group_id}")
        if record.scope.company_id:
            company = self.repository.get_company(record.scope.company_id)
            if company is None:
                raise RecordNotFoundError(f"Company not found: {record.scope.company_id}")
            if company.group_id != record.scope.group_id:
                raise InvalidRecordError("Assignment company must belong to its group scope")
        if record.scope.business_id:
            business = self.repository.get_business(record.scope.business_id)
            if business is None:
                raise RecordNotFoundError(f"Business not found: {record.scope.business_id}")
            if business.group_id != record.scope.group_id:
                raise InvalidRecordError("Assignment business must belong to its group scope")
            if record.scope.company_id and business.company_id != record.scope.company_id:
                raise InvalidRecordError("Assignment business must belong to its company scope")
        with self.repository.transaction():
            self.repository.add_assignment(record)
            scope = (f"business:{record.scope.business_id}" if record.scope.business_id
                     else f"company:{record.scope.company_id}" if record.scope.company_id
                     else f"group:{record.scope.group_id}")
            self._record_registry_creation("assignment", record.assignment_id, scope)

    def register_identity(self, record: PrincipalIdentity) -> None:
        if self.repository.get_employee(record.employee_id) is None:
            raise RecordNotFoundError(f"Employee not found: {record.employee_id}")
        if self.repository.list_identities(employee_id=record.employee_id):
            raise DuplicateRecordError(f"An identity is already registered for employee: {record.employee_id}")
        if not record.identity_id.strip() or not record.principal_type.strip() or not record.status.strip():
            raise InvalidRecordError("Identity ID, principal type and status are required")
        with self.repository.transaction():
            self.repository.add_identity(record)
            self._record_registry_creation("principal_identity", record.identity_id, f"employee:{record.employee_id}")

    def register_reporting_relationship(self, record: ReportingRelationship) -> None:
        if record.manager_employee_id == record.report_employee_id:
            raise InvalidRecordError("An employee cannot report to themselves")
        if self.repository.get_employee(record.manager_employee_id) is None:
            raise RecordNotFoundError(f"Manager employee not found: {record.manager_employee_id}")
        if self.repository.get_employee(record.report_employee_id) is None:
            raise RecordNotFoundError(f"Report employee not found: {record.report_employee_id}")
        if self.repository.get_group(record.group_id) is None:
            raise RecordNotFoundError(f"Group not found: {record.group_id}")
        with self.repository.transaction():
            self.repository.add_reporting_relationship(record)
            self._record_registry_creation(
                "reporting_relationship", record.relationship_id, f"group:{record.group_id}"
            )
