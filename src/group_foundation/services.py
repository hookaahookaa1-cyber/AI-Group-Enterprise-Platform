"""Use cases for registry creation, scoped authorization and audit evidence."""

from __future__ import annotations

from uuid import uuid4
from datetime import datetime, timezone
from typing import Callable

from .errors import AccessDeniedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError
from .models import (Assignment, AssignmentStatus, Business, Company, Department, Employee, Group, JobRole, LegalEntity, PrincipalIdentity, IdentityStatus, ReportingRelationship, RolePermissionGrant, PermissionDefinition, PermissionStatus, ApprovalAuthorityRule, AuthorityRuleStatus, ApprovalRequestStatus, EvidenceStatus)
from .repository import ApprovalRecord, ApprovalRequest, AuditEvent, PermissionGrant, RegistryRepository
from .workforce_identity import IdentityLifecycleService
from .registry_service import RegistryService

OWNER_RESERVED_ACTIONS = frozenset({
    "finance.commit", "legal.execute", "contract.bind",
    "subscription.activate", "strategy.restructure", "production.launch",
})



