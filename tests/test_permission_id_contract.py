"""D04-W1-EC02-002 permission identifier boundary tests."""

import tempfile
import unittest
from pathlib import Path

from group_foundation.access_control import AccessController
from group_foundation.errors import AccessDeniedError, InvalidRecordError
from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group, JobRole,
    PermissionDefinition, PermissionStatus, RolePermissionGrant, Scope,
)
from group_foundation.permission_ids import (
    MAX_PERMISSION_ID_UTF8_BYTES, is_valid_permission_id,
)
from group_foundation.repository import InMemoryRegistryRepository, PermissionGrant, ScopedPermissionGrant
from group_foundation.sqlite_repository import SQLiteRegistryRepository
from group_foundation.usage_approval import provider_usage_approval_action


OWNER = "OWNER-PRINCIPAL"
ACTOR = "EMP-001"
BUSINESS_ID = "BUS-001"
PERMISSION = "business:read"


def seeded_access():
    repository = InMemoryRegistryRepository()
    repository.add_group(Group("GRP-001", "AI Group"))
    repository.add_company(Company("CO-001", "GRP-001", "Operations", "active"))
    repository.add_business(Business(BUSINESS_ID, "GRP-001", "CO-001", "TIA", "active"))
    repository.add_employee(Employee(ACTOR, "Test Employee"))
    repository.add_role(JobRole("ROLE-001", "Operations", None))
    repository.add_assignment(Assignment(
        "ASN-001", ACTOR, "ROLE-001", Scope("GRP-001"), AssignmentStatus.ACCEPTED,
    ))
    repository.add_permission_definition(PermissionDefinition(
        PERMISSION, "Read business records", False, PermissionStatus.ACTIVE, OWNER,
    ))
    repository.add_role_permission(RolePermissionGrant(
        "RPM-001", "ROLE-001", PERMISSION, Scope("GRP-001"), OWNER, True,
    ))
    repository.add_grant(PermissionGrant(
        "GRANT-001", ACTOR, PERMISSION, BUSINESS_ID, OWNER, True,
    ))
    return repository, AccessController(repository, owner_id=OWNER)


class PermissionIdContractTests(unittest.TestCase):
    def test_known_permission_forms_and_128_byte_boundary_are_valid(self):
        known = (
            "business:read",
            "finance.commit",
            "company.factory.post_preflight_decide",
            "incident:manage",
            "platform.schedule.audit.read",
            "tia.request.create",
            "provider_usage:AI-01:classification",
            "Finance.Commit",
            "service-v2:Read_Only",
            "read",
        )
        for value in known:
            with self.subTest(value=value):
                self.assertTrue(is_valid_permission_id(value))
        self.assertTrue(is_valid_permission_id("a" * MAX_PERMISSION_ID_UTF8_BYTES))
        self.assertFalse(is_valid_permission_id("a" * (MAX_PERMISSION_ID_UTF8_BYTES + 1)))

    def test_provider_usage_action_preserves_existing_case_and_hyphen_components(self):
        self.assertEqual(
            provider_usage_approval_action("AI-01", "classification"),
            "provider_usage:AI-01:classification",
        )
        with self.assertRaises(ValueError):
            provider_usage_approval_action("AI 01", "classification")
        with self.assertRaises(ValueError):
            provider_usage_approval_action("AI-01", "classification:admin")
        with self.assertRaises(ValueError):
            provider_usage_approval_action("A" * 60, "B" * 60)

    def test_malformed_permission_forms_are_rejected_without_normalization(self):
        invalid = (
            "", "white space", "a..b", "a::b", ".a", ":a",
            "a.", "a:", "a/b", "a\\b", "é.permission", "a\n",
            "-a", "_a", "a__b..c",
        )
        for value in invalid:
            with self.subTest(value=value):
                self.assertFalse(is_valid_permission_id(value))
        self.assertFalse(is_valid_permission_id(None))
        self.assertFalse(is_valid_permission_id(123))

    def test_invalid_permission_is_rejected_before_business_lookup_or_audit(self):
        repository, access = seeded_access()
        with self.assertRaisesRegex(InvalidRecordError, "Permission identifier is invalid"):
            access.require(ACTOR, "invalid permission", "BUSINESS-DOES-NOT-EXIST")
        self.assertEqual(repository.audit_events, [])

    def test_invalid_scoped_permission_is_rejected_before_authorization_snapshot_or_audit(self):
        repository, access = seeded_access()
        with self.assertRaisesRegex(InvalidRecordError, "Permission identifier is invalid"):
            access.require_scope(ACTOR, "BAD.Permission", Scope("GRP-001"))
        self.assertEqual(repository.audit_events, [])

    def test_invalid_permission_catalogue_entry_is_not_created_or_audited(self):
        repository, access = seeded_access()
        with self.assertRaisesRegex(InvalidRecordError, "Permission identifier is invalid"):
            access.create_permission_definition(
                permission_id="bad permission", description="bad", owner_reserved=False,
                actor_id=OWNER,
            )
        self.assertNotIn("bad permission", repository.permission_catalog)
        self.assertEqual(repository.audit_events, [])

    def test_invalid_permission_transition_is_rejected_before_lookup_or_audit(self):
        repository, access = seeded_access()
        with self.assertRaisesRegex(InvalidRecordError, "Permission identifier is invalid"):
            access.transition_permission_definition(
                "bad permission", target="active", actor_id=OWNER,
            )
        self.assertEqual(repository.audit_events, [])

    def test_authorization_denial_event_id_does_not_interpolate_actor_permission_or_business(self):
        repository, access = seeded_access()
        with self.assertRaises(AccessDeniedError):
            access.require("RAW-ACTOR-SECRET", PERMISSION, BUSINESS_ID)
        event = repository.audit_events[-1]
        self.assertEqual(event.action, PERMISSION)
        for raw in ("RAW-ACTOR-SECRET", PERMISSION, BUSINESS_ID):
            self.assertNotIn(raw, event.event_id)

    def test_authorization_allowed_event_id_is_opaque(self):
        repository, access = seeded_access()
        access.require(ACTOR, PERMISSION, BUSINESS_ID)
        event = repository.audit_events[-1]
        self.assertEqual(event.action, PERMISSION)
        self.assertEqual(event.outcome, "allowed")
        for raw in (ACTOR, PERMISSION, BUSINESS_ID):
            self.assertNotIn(raw, event.event_id)

    def test_owner_permission_and_grant_operations_share_the_same_validator(self):
        repository, access = seeded_access()
        invalid_mapping = RolePermissionGrant(
            "RPM-BAD", "ROLE-001", "bad permission", Scope("GRP-001"), OWNER, True,
        )
        with self.assertRaises(InvalidRecordError):
            access.grant_role_permission(invalid_mapping)
        with self.assertRaises(InvalidRecordError):
            access.grant_business_access(PermissionGrant(
                "GRANT-BAD", ACTOR, "bad permission", BUSINESS_ID, OWNER, True,
            ))
        with self.assertRaises(InvalidRecordError):
            access.grant_scoped_permission(
                grant_id="SGR-BAD", subject_id=ACTOR, permission="bad permission",
                scope=Scope("GRP-001"), approved_by=OWNER,
            )
        self.assertNotIn("RPM-BAD", repository.role_permissions)
        self.assertNotIn("GRANT-BAD", repository.grants)
        self.assertNotIn("SGR-BAD", repository.scoped_grants)
        self.assertEqual(len(repository.audit_events), 0)

    def test_sqlite_repository_rejects_invalid_permission_ids_before_persisting(self):
        with tempfile.TemporaryDirectory() as directory:
            repository = SQLiteRegistryRepository(Path(directory) / "foundation.sqlite")
            with self.assertRaises(InvalidRecordError):
                repository.add_permission_definition(PermissionDefinition(
                    "bad permission", "bad", False, PermissionStatus.DRAFT, OWNER,
                ))
            with self.assertRaises(InvalidRecordError):
                repository.add_scoped_grant(ScopedPermissionGrant(
                    "SGR-BAD", ACTOR, "bad permission", Scope("GRP-001"), OWNER, True,
                ))
            self.assertIsNone(repository.get_permission_definition("bad permission"))
            self.assertEqual(repository.list_scoped_grants(), ())
            repository.close()

    def test_repository_write_boundaries_reject_invalid_catalogue_grant_and_mapping_ids(self):
        repository = InMemoryRegistryRepository()
        with self.assertRaises(InvalidRecordError):
            repository.add_permission_definition(PermissionDefinition(
                "bad permission", "bad", False, PermissionStatus.DRAFT, OWNER,
            ))
        with self.assertRaises(InvalidRecordError):
            repository.add_grant(PermissionGrant(
                "G-1", ACTOR, "bad permission", BUSINESS_ID, OWNER,
            ))
        with self.assertRaises(InvalidRecordError):
            repository.add_role_permission(RolePermissionGrant(
                "R-1", "ROLE-1", "bad permission", Scope("GRP-001"), OWNER,
            ))
        self.assertEqual(repository.permission_catalog, {})
        self.assertEqual(repository.grants, {})
        self.assertEqual(repository.role_permissions, {})


    def test_tia_requirements_update_permission_registration_is_draft_and_not_authorizing(self):
        repository, access = seeded_access()
        permission_id = "tia.request.requirements.update"

        definition = access.create_permission_definition(
            permission_id=permission_id,
            description="Update editable progressive product requirements on a TradeRequest.",
            owner_reserved=False,
            actor_id=OWNER,
        )

        self.assertEqual(definition.permission_id, permission_id)
        self.assertEqual(PermissionStatus(definition.status), PermissionStatus.DRAFT)
        self.assertIs(repository.get_permission_definition(permission_id), definition)
        self.assertEqual(repository.audit_events[-1].action, "permission_catalog.create")
        self.assertEqual(repository.audit_events[-1].outcome, "draft")

        with self.assertRaisesRegex(AccessDeniedError, "active permission catalogue"):
            access.require(ACTOR, permission_id, BUSINESS_ID)

        self.assertEqual(
            repository.audit_events[-1].outcome,
            "denied",
        )
        self.assertEqual(repository.audit_events[-1].action, permission_id)

    def test_tia_requirements_update_draft_permission_cannot_receive_role_mapping_or_grant(self):
        repository, access = seeded_access()
        permission_id = "tia.request.requirements.update"
        access.create_permission_definition(
            permission_id=permission_id,
            description="Update editable progressive product requirements on a TradeRequest.",
            owner_reserved=False,
            actor_id=OWNER,
        )

        with self.assertRaisesRegex(AccessDeniedError, "active permission catalogue"):
            access.grant_role_permission(RolePermissionGrant(
                "RPM-TIA-REQUIREMENTS-UPDATE",
                "ROLE-001",
                permission_id,
                Scope("GRP-001", "CO-001", BUSINESS_ID),
                OWNER,
                True,
            ))

        with self.assertRaisesRegex(AccessDeniedError, "active permission catalogue"):
            access.grant_business_access(PermissionGrant(
                "GRANT-TIA-REQUIREMENTS-UPDATE",
                ACTOR,
                permission_id,
                BUSINESS_ID,
                OWNER,
                True,
            ))

        self.assertNotIn("RPM-TIA-REQUIREMENTS-UPDATE", repository.role_permissions)
        self.assertNotIn("GRANT-TIA-REQUIREMENTS-UPDATE", repository.grants)


if __name__ == "__main__":
    unittest.main()
