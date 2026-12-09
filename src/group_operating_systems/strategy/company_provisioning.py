"""Owner-approved, atomic platform Company/Business registry provisioning."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import StrEnum
from typing import Callable
from uuid import uuid4

from group_foundation.errors import AccessDeniedError, RecordNotFoundError
from group_foundation.models import (
    ApprovalRequestStatus, AuthorityRuleStatus, PermissionStatus, Scope,
)
from group_foundation.repository import AuditEvent, RegistryRepository
from group_foundation.trusted_identity import TrustedRequestContext
from .company_blueprint import (
    CompanyBlueprintNotFound, CompanyBlueprintRecord,
    CompanyBlueprintScopeMode, CompanyBlueprintStatus,
    SQLiteCompanyBlueprintRepository,
)


COMPANY_REGISTRY_CREATE_ACTION = "company.registry.create"


class CompanyProvisioningError(RuntimeError):
    pass


class CompanyProvisioningConflict(CompanyProvisioningError):
    pass


class CompanyProvisioningStatus(StrEnum):
    REGISTERED_PLANNED = "registered_planned"


@dataclass(frozen=True, slots=True)
class CompanyProvisioningRecord:
    provisioning_id: str
    blueprint_id: str
    blueprint_version: int
    approval_request_id: str
    scope_mode: CompanyBlueprintScopeMode
    group_id: str
    company_id: str
    business_id: str
    company_created: bool
    business_created: bool
    status: CompanyProvisioningStatus
    created_by: str
    created_at: str
    legal_entity_created: bool = False
    permissions_granted: bool = False
    workforce_provisioned: bool = False
    systems_provisioned: bool = False
    launch_authorized: bool = False

    def __post_init__(self) -> None:
        for name in (
            "provisioning_id", "blueprint_id", "approval_request_id",
            "group_id", "company_id", "business_id", "created_by", "created_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} is required")
        if isinstance(self.blueprint_version, bool) or not isinstance(self.blueprint_version, int) or self.blueprint_version < 1:
            raise ValueError("blueprint_version must be a positive integer")
        object.__setattr__(self, "scope_mode", CompanyBlueprintScopeMode(self.scope_mode))
        object.__setattr__(self, "status", CompanyProvisioningStatus(self.status))
        if not all(value is False for value in (
            self.legal_entity_created, self.permissions_granted,
            self.workforce_provisioned, self.systems_provisioned,
            self.launch_authorized,
        )):
            raise ValueError("Registry provisioning cannot form legal entities, grant permissions, provision workforce/systems or launch")


class SQLiteCompanyProvisioningRepository:
    """Durable provisioning ledger sharing the Foundation transaction connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        if not isinstance(connection, sqlite3.Connection):
            raise TypeError("SQLite connection required")
        self.connection = connection
        connection.execute(
            """CREATE TABLE IF NOT EXISTS group_company_provisionings (
                provisioning_id TEXT PRIMARY KEY,
                blueprint_id TEXT NOT NULL,
                blueprint_version INTEGER NOT NULL,
                approval_request_id TEXT NOT NULL,
                scope_mode TEXT NOT NULL,
                group_id TEXT NOT NULL,
                company_id TEXT NOT NULL,
                business_id TEXT NOT NULL,
                company_created INTEGER NOT NULL,
                business_created INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_by TEXT NOT NULL,
                created_at TEXT NOT NULL,
                legal_entity_created INTEGER NOT NULL CHECK(legal_entity_created = 0),
                permissions_granted INTEGER NOT NULL CHECK(permissions_granted = 0),
                workforce_provisioned INTEGER NOT NULL CHECK(workforce_provisioned = 0),
                systems_provisioned INTEGER NOT NULL CHECK(systems_provisioned = 0),
                launch_authorized INTEGER NOT NULL CHECK(launch_authorized = 0),
                UNIQUE(blueprint_id, blueprint_version),
                FOREIGN KEY(group_id) REFERENCES groups(group_id),
                FOREIGN KEY(company_id) REFERENCES companies(company_id),
                FOREIGN KEY(business_id) REFERENCES businesses(business_id)
            )"""
        )

    @staticmethod
    def _serialize(record: CompanyProvisioningRecord) -> str:
        data = asdict(record)
        data["scope_mode"] = record.scope_mode.value
        data["status"] = record.status.value
        return json.dumps(data, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _deserialize(raw: str) -> CompanyProvisioningRecord:
        data = json.loads(raw)
        data["scope_mode"] = CompanyBlueprintScopeMode(data["scope_mode"])
        data["status"] = CompanyProvisioningStatus(data["status"])
        return CompanyProvisioningRecord(**data)

    def create(self, record: CompanyProvisioningRecord) -> CompanyProvisioningRecord:
        try:
            self.connection.execute(
                """INSERT INTO group_company_provisionings VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                )""",
                (
                    record.provisioning_id, record.blueprint_id, record.blueprint_version,
                    record.approval_request_id, record.scope_mode.value, record.group_id,
                    record.company_id, record.business_id, int(record.company_created),
                    int(record.business_created), record.status.value, record.created_by,
                    record.created_at, int(record.legal_entity_created),
                    int(record.permissions_granted), int(record.workforce_provisioned),
                    int(record.systems_provisioned), int(record.launch_authorized),
                ),
            )
        except sqlite3.IntegrityError as exc:
            raise CompanyProvisioningConflict(record.blueprint_id) from exc
        return record

    def get_for_blueprint(self, blueprint_id: str, version: int) -> CompanyProvisioningRecord | None:
        row = self.connection.execute(
            """SELECT * FROM group_company_provisionings
               WHERE blueprint_id=? AND blueprint_version=?""",
            (blueprint_id, version),
        ).fetchone()
        if row is None:
            return None
        return CompanyProvisioningRecord(
            provisioning_id=row["provisioning_id"],
            blueprint_id=row["blueprint_id"],
            blueprint_version=row["blueprint_version"],
            approval_request_id=row["approval_request_id"],
            scope_mode=CompanyBlueprintScopeMode(row["scope_mode"]),
            group_id=row["group_id"], company_id=row["company_id"],
            business_id=row["business_id"], company_created=bool(row["company_created"]),
            business_created=bool(row["business_created"]),
            status=CompanyProvisioningStatus(row["status"]),
            created_by=row["created_by"], created_at=row["created_at"],
            legal_entity_created=bool(row["legal_entity_created"]),
            permissions_granted=bool(row["permissions_granted"]),
            workforce_provisioned=bool(row["workforce_provisioned"]),
            systems_provisioned=bool(row["systems_provisioned"]),
            launch_authorized=bool(row["launch_authorized"]),
        )


class FoundationCompanyProvisioningApprovalVerifier:
    """Fail-closed verifier for exact blueprint-bound Group/Company Owner approvals."""

    def __init__(self, repository: RegistryRepository, *, owner_id: str) -> None:
        if not isinstance(owner_id, str) or not owner_id.strip():
            raise ValueError("Owner principal ID is required")
        self.repository = repository
        self.owner_id = owner_id

    def verify(
        self, request_id: str, *, scope_key: str, evidence_ref: str,
        action: str = COMPANY_REGISTRY_CREATE_ACTION,
    ) -> bool:
        if not all(isinstance(value, str) and value.strip() for value in (
            request_id, scope_key, evidence_ref, action,
        )):
            return False
        try:
            snapshot = self.repository.get_approval_verification_snapshot(
                request_id, action=action, scope_key=scope_key, owner_id=self.owner_id,
            )
        except (RecordNotFoundError, ValueError):
            return False
        request, approval, permission = snapshot.request, snapshot.approval, snapshot.permission
        rule = next((
            item for item in snapshot.authority_rules
            if AuthorityRuleStatus(item.status) == AuthorityRuleStatus.ACTIVE
        ), None)
        owner_employee_ids = snapshot.owner_employee_ids
        if request is None or approval is None:
            return False
        return (
            ApprovalRequestStatus(request.status) == ApprovalRequestStatus.APPROVED
            and request.action == action and request.scope_key == scope_key
            and request.approver_id == self.owner_id
            and request.reviewer_outcome == "approved"
            and bool(request.reviewer_id)
            and request.preparer_id != request.reviewer_id
            and request.requester_id != request.reviewer_id
            and request.reviewer_id != self.owner_id
            and request.preparer_id != self.owner_id
            and request.requester_id not in owner_employee_ids
            and request.preparer_id not in owner_employee_ids
            and request.reviewer_id not in owner_employee_ids
            and evidence_ref in request.evidence_refs
            and approval.action == action and approval.scope_key == scope_key
            and approval.approver_id == self.owner_id and approval.approved is True
            and approval.preparer_id == request.preparer_id
            and approval.reviewer_id == request.reviewer_id
            and permission is not None and permission.permission_id == action
            and PermissionStatus(permission.status) == PermissionStatus.ACTIVE
            and permission.owner_reserved is True
            and rule is not None and rule.action == action and rule.scope_key == scope_key
            and rule.approver_type == "OWNER_ONLY"
            and rule.independent_review_required is True
        )


class CompanyProvisioningApplicationService:
    """Create only planned Company/Business registry scopes after exact Owner approval."""

    def __init__(
        self, *, foundation_application, blueprint_repository: SQLiteCompanyBlueprintRepository,
        repository: SQLiteCompanyProvisioningRepository,
        clock: Callable[[], str] | None = None,
    ) -> None:
        foundation_repository = getattr(foundation_application, "repository", None)
        foundation_connection = getattr(foundation_repository, "connection", None)
        if (
            not isinstance(foundation_connection, sqlite3.Connection)
            or repository.connection is not foundation_connection
            or blueprint_repository.connection is not foundation_connection
        ):
            raise ValueError("Foundation, blueprint and provisioning stores must share one SQLite transaction connection")
        self.foundation = foundation_application
        self.blueprint_repository = blueprint_repository
        self.repository = repository
        self.clock = clock or (lambda: datetime.now(timezone.utc).isoformat())
        self.approval_verifier = FoundationCompanyProvisioningApprovalVerifier(
            foundation_repository, owner_id=self.foundation.access.owner_id,
        )

    def _approval_scope(self, blueprint: CompanyBlueprintRecord) -> str:
        if blueprint.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY:
            if blueprint.scope.company_id is not None or blueprint.scope.business_id is not None:
                raise CompanyProvisioningError("A proposed platform Company must originate from Group scope")
            return f"group:{blueprint.scope.group_id}"
        if not blueprint.scope.company_id:
            raise CompanyProvisioningError("An existing-company blueprint requires explicit Company scope")
        return f"company:{blueprint.scope.company_id}"

    def request_approval(
        self, context: TrustedRequestContext, blueprint_id: str, *,
        request_id: str, correlation_id: str,
    ):
        """Create a non-executing, exact-scope Owner approval request for one blueprint version."""
        try:
            blueprint = self.blueprint_repository.get(blueprint_id)
        except CompanyBlueprintNotFound:
            raise
        latest = self.blueprint_repository.latest_for_brief(
            blueprint.brief_id, scope=blueprint.scope,
        )
        if latest.blueprint_id != blueprint.blueprint_id or latest.version != blueprint.version:
            raise CompanyProvisioningError("Only the latest Company Blueprint version may request provisioning approval")
        if blueprint.status != CompanyBlueprintStatus.DRAFT:
            raise CompanyProvisioningError("Only a DRAFT Company Blueprint can request provisioning approval")
        if not blueprint.proposed_business_name.strip():
            raise CompanyProvisioningError("A proposed Business name is required")
        if blueprint.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY:
            if not blueprint.proposed_company_name.strip():
                raise CompanyProvisioningError("A proposed platform Company name is required")
            scope = Scope(blueprint.scope.group_id)
        else:
            if not blueprint.scope.company_id or blueprint.scope.business_id is not None:
                raise CompanyProvisioningError("A new Business under an existing Company requires Company scope without an existing Business")
            scope = Scope(blueprint.scope.group_id, company_id=blueprint.scope.company_id)
        return self.foundation.create_scoped_approval_request_as(
            context, request_id=request_id, action=COMPANY_REGISTRY_CREATE_ACTION,
            scope=scope,
            evidence_refs=(f"company-blueprint://{blueprint.blueprint_id}@{blueprint.version}",),
        )

    def provision(
        self, context: TrustedRequestContext, blueprint_id: str, *,
        approval_request_id: str, correlation_id: str,
    ) -> CompanyProvisioningRecord:
        employee_id = self.foundation._require_owner_context(context)
        try:
            blueprint = self.blueprint_repository.get(blueprint_id)
        except CompanyBlueprintNotFound:
            raise
        # Resolve an already committed intent before checking whether its
        # Blueprint is still the latest version. A retry is a read-only replay,
        # not a new provisioning action.
        prior = self.repository.get_for_blueprint(blueprint.blueprint_id, blueprint.version)
        if prior is not None:
            if prior.approval_request_id != approval_request_id:
                raise CompanyProvisioningConflict("This blueprint version was already provisioned under another approval request")
            return prior

        latest = self.blueprint_repository.latest_for_brief(
            blueprint.brief_id, scope=blueprint.scope,
        )
        if latest.blueprint_id != blueprint.blueprint_id or latest.version != blueprint.version:
            raise CompanyProvisioningError("Only the latest Company Blueprint version may be provisioned")
        if blueprint.status != CompanyBlueprintStatus.DRAFT:
            raise CompanyProvisioningError("Only a DRAFT Company Blueprint is eligible for explicit provisioning approval")
        if not blueprint.proposed_business_name.strip():
            raise CompanyProvisioningError("A proposed Business name is required")
        if (
            blueprint.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY
            and not blueprint.proposed_company_name.strip()
        ):
            raise CompanyProvisioningError("A proposed platform Company name is required")

        scope_key = self._approval_scope(blueprint)
        evidence_ref = f"company-blueprint://{blueprint.blueprint_id}@{blueprint.version}"
        if not self.approval_verifier.verify(
            approval_request_id, scope_key=scope_key, evidence_ref=evidence_ref,
        ):
            raise AccessDeniedError("An active exact-scope Owner approval bound to this blueprint version is required")

        with self.foundation.repository.transaction():
            # Resolve a concurrent/retried commit before current-version gates.
            prior = self.repository.get_for_blueprint(blueprint.blueprint_id, blueprint.version)
            if prior is not None:
                if prior.approval_request_id != approval_request_id:
                    raise CompanyProvisioningConflict("Blueprint version already provisioned under another approval")
                return prior

            # Revalidate the exact Blueprint snapshot and latest-version gate
            # inside the transaction before creating any new registry records.
            current_blueprint = self.blueprint_repository.get(blueprint_id)
            if current_blueprint != blueprint:
                raise CompanyProvisioningConflict(
                    "Company Blueprint changed after initial validation; retry with the current version"
                )
            latest = self.blueprint_repository.latest_for_brief(
                current_blueprint.brief_id, scope=current_blueprint.scope,
            )
            if (
                latest.blueprint_id != current_blueprint.blueprint_id
                or latest.version != current_blueprint.version
            ):
                raise CompanyProvisioningError(
                    "Only the latest Company Blueprint version may be provisioned"
                )
            if current_blueprint.status != CompanyBlueprintStatus.DRAFT:
                raise CompanyProvisioningError(
                    "Only a DRAFT Company Blueprint is eligible for explicit provisioning approval"
                )
            if not self.approval_verifier.verify(
                approval_request_id, scope_key=scope_key, evidence_ref=evidence_ref,
            ):
                raise AccessDeniedError("Owner approval is absent, stale, revoked or mismatched")

            if blueprint.scope_mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY:
                company_id = "CO-" + uuid4().hex[:20].upper()
                business_id = "BUS-" + uuid4().hex[:20].upper()
                self.foundation.create_company_and_business_as_owner(
                    context, company_id=company_id, group_id=blueprint.scope.group_id,
                    company_name=blueprint.proposed_company_name,
                    business_id=business_id, business_name=blueprint.proposed_business_name,
                    operating_status="planned",
                )
                company_created = True
                business_created = True
            else:
                if blueprint.scope.business_id is not None:
                    raise CompanyProvisioningError("The Business already has a registry scope; use its governed change workflow instead of creating a duplicate Business")
                company_id = blueprint.scope.company_id
                company = self.foundation.repository.companies.get(company_id)
                if company is None or company.group_id != blueprint.scope.group_id:
                    raise CompanyProvisioningError("The target Company scope does not exist in the supplied Group")
                business_id = "BUS-" + uuid4().hex[:20].upper()
                self.foundation.create_business_as_owner(
                    context, business_id, blueprint.scope.group_id, company_id,
                    blueprint.proposed_business_name, "planned",
                )
                business_created = True
                company_created = False

            record = CompanyProvisioningRecord(
                provisioning_id="PRV-" + uuid4().hex.upper(),
                blueprint_id=blueprint.blueprint_id,
                blueprint_version=blueprint.version,
                approval_request_id=approval_request_id,
                scope_mode=blueprint.scope_mode,
                group_id=blueprint.scope.group_id,
                company_id=company_id,
                business_id=business_id,
                company_created=company_created,
                business_created=business_created,
                status=CompanyProvisioningStatus.REGISTERED_PLANNED,
                created_by=employee_id,
                created_at=self.clock(),
            )
            saved = self.repository.create(record)
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:company-provisioning:{record.provisioning_id}",
                actor_id=employee_id, action="company_factory.provision",
                resource_type="company_provisioning", resource_id=record.provisioning_id,
                scope_key=scope_key, outcome=record.status.value,
                reason=f"Blueprint {blueprint.blueprint_id}@{blueprint.version} provisioned under Owner approval {approval_request_id}",
                occurred_at=record.created_at, correlation_id=correlation_id,
            ))
        return saved
