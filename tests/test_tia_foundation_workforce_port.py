import unittest
from types import SimpleNamespace

from group_foundation.models import (
    Assignment, AssignmentStatus, Business, Company, Employee, Group,
    IdentityStatus, JobRole, PrincipalIdentity, Scope,
)
from tia.agents.foundation_workforce_port import RepositoryFoundationWorkforceAdapter


SCOPE = Scope("GROUP-1", "COMPANY-1", "BUSINESS-1")


def repository():
    return SimpleNamespace(
        employees={"EMP-1": Employee("EMP-1", "Agent", workforce_type="virtual")},
        identities={
            "ID-1": PrincipalIdentity(
                "ID-1", "EMP-1", principal_type="virtual_agent",
                status=IdentityStatus.ACTIVE,
            ),
        },
        assignments={
            "ASG-1": Assignment(
                "ASG-1", "EMP-1", "ROLE-1", SCOPE,
                status=AssignmentStatus.ACCEPTED,
            ),
        },
        roles={"ROLE-1": JobRole("ROLE-1", "TIA Discovery", None)},
        groups={"GROUP-1": Group("GROUP-1", "Group")},
        companies={"COMPANY-1": Company("COMPANY-1", "GROUP-1", "Company")},
        businesses={"BUSINESS-1": Business("BUSINESS-1", "GROUP-1", "COMPANY-1", "Business")},
    )


class RepositoryFoundationWorkforceAdapterTests(unittest.TestCase):
    def setUp(self):
        self.repository = repository()
        self.port = RepositoryFoundationWorkforceAdapter(self.repository)

    def test_returns_immutable_employee_and_all_identity_facts(self):
        record = self.port.get_worker_directory_record("EMP-1")
        self.assertEqual(record.employee_id, "EMP-1")
        self.assertEqual(record.workforce_type, "virtual")
        self.assertEqual(len(record.identities), 1)
        self.assertEqual(record.identities[0].identity_id, "ID-1")
        self.assertEqual(record.identities[0].status, IdentityStatus.ACTIVE)
        with self.assertRaises((AttributeError, TypeError)):
            record.employee_id = "EMP-2"

    def test_missing_employee_returns_none(self):
        self.assertIsNone(self.port.get_worker_directory_record("MISSING"))

    def test_principal_resolution_rejects_missing_or_ambiguous_identity(self):
        self.assertEqual(self.port.resolve_principal_ref("EMP-1"), "principal:ID-1")
        self.repository.identities["ID-2"] = PrincipalIdentity(
            "ID-2", "EMP-1", principal_type="virtual_agent",
            status=IdentityStatus.ACTIVE,
        )
        with self.assertRaises(LookupError):
            self.port.resolve_principal_ref("EMP-1")

    def test_assignment_requires_exact_scope_hierarchy_and_single_active_match(self):
        self.assertTrue(self.port.has_active_assignment(
            "EMP-1", scope=SCOPE, allowed_role_ids=("ROLE-1",),
        ))
        widened = Scope("GROUP-1", "COMPANY-1", None)
        self.assertFalse(self.port.has_active_assignment(
            "EMP-1", scope=widened, allowed_role_ids=("ROLE-1",),
        ))
        wrong_role = self.port.has_active_assignment(
            "EMP-1", scope=SCOPE, allowed_role_ids=("ROLE-OTHER",),
        )
        self.assertFalse(wrong_role)

    def test_list_active_business_scopes_returns_only_unique_exact_assignment(self):
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-1", role_id="ROLE-1"),
            (SCOPE,),
        )
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-1", role_id="ROLE-OTHER"),
            (),
        )
        self.repository.assignments["ASG-2"] = Assignment(
            "ASG-2", "EMP-1", "ROLE-1", SCOPE,
            status=AssignmentStatus.IN_PROGRESS,
        )
        self.assertEqual(
            self.port.list_active_business_scopes("EMP-1", role_id="ROLE-1"),
            (),
        )

    def test_assignment_rejects_duplicate_active_matches(self):
        self.repository.assignments["ASG-2"] = Assignment(
            "ASG-2", "EMP-1", "ROLE-1", SCOPE,
            status=AssignmentStatus.IN_PROGRESS,
        )
        self.assertFalse(self.port.has_active_assignment(
            "EMP-1", scope=SCOPE, allowed_role_ids=("ROLE-1",),
        ))

    def test_assignment_rejects_company_business_hierarchy_mismatch(self):
        self.repository.businesses["BUSINESS-1"] = Business(
            "BUSINESS-1", "GROUP-OTHER", "COMPANY-1", "Business",
        )
        self.assertFalse(self.port.has_active_assignment(
            "EMP-1", scope=SCOPE, allowed_role_ids=("ROLE-1",),
        ))

    def test_refresh_read_model_delegates_inside_the_caller_transaction(self):
        calls = []
        connection = SimpleNamespace(in_transaction=True)
        self.repository.connection = connection
        self.repository.refresh_read_model = lambda: calls.append("refreshed")
        self.port.refresh_read_model()
        self.assertEqual(calls, ["refreshed"])

    def test_refresh_read_model_fails_closed_when_transactional_adapter_cannot_refresh(self):
        self.repository.connection = SimpleNamespace(in_transaction=True)
        with self.assertRaisesRegex(RuntimeError, "requires a read-model refresh"):
            self.port.refresh_read_model()

    def test_refresh_read_model_does_not_open_or_own_a_transaction(self):
        calls = []
        self.repository.connection = SimpleNamespace(in_transaction=False)
        self.repository.refresh_read_model = lambda: calls.append("refreshed")
        self.port.refresh_read_model()
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
