"""Tests for explicit Owner-controlled venture idea creator provisioning."""
import unittest
from types import SimpleNamespace

from group_foundation.errors import AccessDeniedError
from group_foundation.models import AssignmentStatus, Scope, RolePermissionGrant, PermissionDefinition, PermissionStatus
from group_operating_systems.strategy.venture_intake_governance import (
    VENTURE_INTAKE_CREATE_PERMISSION,
    VENTURE_INTAKE_CREATOR_ROLES,
    provision_venture_intake_creator_permissions,
)


class FakeFoundation:
    def __init__(self):
        self.access = SimpleNamespace(owner_id="OWNER")
        self.repository = SimpleNamespace(
            groups={"GRP-001": object()},
            roles={role_id: object() for role_id, _ in VENTURE_INTAKE_CREATOR_ROLES},
            assignments={
                f"ASN-{role_id}": SimpleNamespace(
                    role_id=role_id, scope=Scope("GRP-001"),
                    status=AssignmentStatus.ASSIGNED,
                )
                for role_id, _ in VENTURE_INTAKE_CREATOR_ROLES
            },
            permission_catalog={},
            role_permissions={},
        )
        self.calls = []

    def create_permission_definition_as_owner(self, context, **kwargs):
        self.calls.append(("create_permission", kwargs))
        self.repository.permission_catalog[kwargs["permission_id"]] = PermissionDefinition(
            kwargs["permission_id"], kwargs["description"], kwargs["owner_reserved"],
            PermissionStatus.DRAFT, "OWNER",
        )

    def transition_permission_definition_as_owner(self, context, permission_id, **kwargs):
        self.calls.append(("activate_permission", permission_id, kwargs))
        prior = self.repository.permission_catalog[permission_id]
        self.repository.permission_catalog[permission_id] = PermissionDefinition(
            prior.permission_id, prior.description, prior.owner_reserved,
            PermissionStatus.ACTIVE, "OWNER",
        )

    def grant_role_permission_as_owner(self, context, **kwargs):
        self.calls.append(("grant", kwargs))
        mapping = RolePermissionGrant(
            kwargs["mapping_id"], kwargs["role_id"], kwargs["permission"],
            kwargs["scope"], "OWNER",
        )
        self.repository.role_permissions[mapping.mapping_id] = mapping


class VentureIntakeCreatorGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.foundation = FakeFoundation()
        self.owner = SimpleNamespace(principal=SimpleNamespace(principal_id="OWNER"))
        self.scope = Scope("GRP-001")

    def test_provisions_only_ceo_and_d07_creator_roles(self):
        mappings = provision_venture_intake_creator_permissions(
            self.foundation, self.owner, group_scope=self.scope,
        )
        self.assertEqual(len(mappings), 2)
        granted_roles = {
            item.role_id for item in self.foundation.repository.role_permissions.values()
        }
        self.assertEqual(granted_roles, {role_id for role_id, _ in VENTURE_INTAKE_CREATOR_ROLES})
        self.assertTrue(all(
            item.permission == VENTURE_INTAKE_CREATE_PERMISSION
            and item.scope == self.scope
            for item in self.foundation.repository.role_permissions.values()
        ))

    def test_provisioning_is_idempotent(self):
        first = provision_venture_intake_creator_permissions(
            self.foundation, self.owner, group_scope=self.scope,
        )
        second = provision_venture_intake_creator_permissions(
            self.foundation, self.owner, group_scope=self.scope,
        )
        self.assertEqual(first, second)
        self.assertEqual(sum(1 for call in self.foundation.calls if call[0] == "grant"), 2)

    def test_non_owner_cannot_provision(self):
        non_owner = SimpleNamespace(principal=SimpleNamespace(principal_id="EMP-002"))
        with self.assertRaises(AccessDeniedError):
            provision_venture_intake_creator_permissions(
                self.foundation, non_owner, group_scope=self.scope,
            )

    def test_missing_strategy_role_fails_closed_before_any_grant(self):
        del self.foundation.repository.roles["ROLE-EMP-002-DEP-001"]
        with self.assertRaises(Exception):
            provision_venture_intake_creator_permissions(
                self.foundation, self.owner, group_scope=self.scope,
            )
        self.assertFalse(self.foundation.calls)

    def test_company_or_business_scope_is_rejected(self):
        with self.assertRaises(ValueError):
            provision_venture_intake_creator_permissions(
                self.foundation, self.owner,
                group_scope=Scope("GRP-001", company_id="CO-001"),
            )


if __name__ == "__main__":
    unittest.main()
