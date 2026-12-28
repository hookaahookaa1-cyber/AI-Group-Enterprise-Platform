"""Application-boundary tests for Foundation-authorized catalog approvals.

These tests complement the SQLite repository tests with authorization, role
separation, package freshness, transition and audit-atomicity coverage.
"""
import hashlib
import sqlite3
import unittest
from contextlib import contextmanager

from group_foundation.models import Scope
from group_foundation.repository import AuditEvent
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.catalog.approval_application import (
    CatalogApprovalApplicationError,
    CatalogApprovalConcurrencyConflict,
    CatalogPackageSnapshot,
    CatalogApprovalApplicationService,
    CatalogApprovalPermissionDenied,
    SQLiteCatalogApprovalRepository,
)

SCOPE = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
PACKAGE_REF = "OPS-TASK-001@1.0.0"


def context(principal_id, employee_id=None):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id,
            employee_id=employee_id or "EMP-" + principal_id,
            issuer="https://test.invalid",
            subject=principal_id,
        ),
        authenticated_at="2026-11-29T10:00:00Z",
        authentication_method="test-fixture",
        expires_at=1_900_000_000,
        session_id="session-" + principal_id,
    )


class FakeFoundationRepository:
    def __init__(self, connection):
        self.connection = connection
        self.fail_audit = False
        self.reject_audit = False
        self.connection.execute(
            """CREATE TABLE foundation_audit (
                event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL,
                action TEXT NOT NULL, resource_type TEXT NOT NULL,
                resource_id TEXT NOT NULL, scope_key TEXT NOT NULL,
                outcome TEXT NOT NULL
            )"""
        )

    @contextmanager
    def transaction(self):
        with self.connection:
            yield

    def append_audit(self, event: AuditEvent):
        if self.reject_audit:
            raise RuntimeError("simulated Foundation audit append rejection")
        self.connection.execute(
            """INSERT INTO foundation_audit
               (event_id, actor_id, action, resource_type, resource_id, scope_key, outcome)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (event.event_id, event.actor_id, event.action, event.resource_type,
             event.resource_id, event.scope_key, event.outcome),
        )
        if self.fail_audit:
            raise RuntimeError("simulated Foundation audit failure")


class FakeFoundation:
    def __init__(self, connection):
        self.repository = FakeFoundationRepository(connection)
        self.allowed = {}
        self.authorization_calls = []

    def check_scope_access_as(self, request_context, *, permission, scope):
        self.authorization_calls.append(
            (request_context.principal.principal_id, permission, scope)
        )
        allowed = self.allowed.get(permission, set())
        if request_context.principal.principal_id not in allowed:
            raise PermissionError("explicit Foundation grant missing")


class MutablePackageResolver:
    def __init__(self):
        self.canonical_payload = "authoritative package graph v1"
        self.package_ref = PACKAGE_REF
        self.scope = SCOPE
        self.department_id = "D01"

    def resolve(self, package_ref, scope):
        payload = self.canonical_payload
        return CatalogPackageSnapshot(
            package_ref=self.package_ref,
            department_id=self.department_id,
            scope=self.scope,
            canonical_payload=payload,
            fingerprint=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
        )


class FakeAuthorityResolver:
    def resolve_preparer(self, employee_id, scope, department_id):
        return "PREPARER"

    def resolve_independent_reviewer(self, preparer_principal_id, scope, department_id):
        return "REVIEWER"

    def resolve_ceo(self, scope):
        return "CEO"

    def resolve_department_director(self, scope, department_id):
        return "DIRECTOR"


class CatalogApprovalApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.connection = sqlite3.connect(":memory:")
        self.foundation = FakeFoundation(self.connection)
        self.packages = MutablePackageResolver()
        self.authority = FakeAuthorityResolver()
        self.service = CatalogApprovalApplicationService(
            foundation=self.foundation,
            repository=SQLiteCatalogApprovalRepository(self.connection),
            package_resolver=self.packages,
            authority_resolver=self.authority,
            clock=lambda: "2026-11-29T10:01:00Z",
        )
        self.foundation.allowed = {
            permission: {"PREPARER", "REVIEWER", "CEO", "DIRECTOR", "READER"}
            for permission in (
                "catalog.approval.create", "catalog.approval.read",
                "catalog.approval.submit", "catalog.approval.review",
                "catalog.approval.ceo", "catalog.approval.department",
                "catalog.approval.withdraw",
            )
        }

    def tearDown(self):
        self.connection.close()

    def create_case(self):
        return self.service.create(
            context("PREPARER", "EMP-PREPARER"),
            package_ref=PACKAGE_REF, scope=SCOPE,
        )

    def test_create_binds_exact_package_scope_and_audits(self):
        case, version = self.create_case()
        self.assertEqual(1, version)
        self.assertEqual(PACKAGE_REF, case.package_ref)
        self.assertEqual(SCOPE, case.scope)
        self.assertEqual("PREPARER", case.preparer_principal_id)
        self.assertEqual(
            hashlib.sha256(self.packages.canonical_payload.encode()).hexdigest(),
            case.package_fingerprint,
        )
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_case_events"
        ).fetchone()[0])
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])
        self.assertEqual(
            ("PREPARER", "catalog.approval.create", SCOPE),
            self.foundation.authorization_calls[-1],
        )

    def test_create_fails_closed_without_explicit_foundation_grant(self):
        self.foundation.allowed["catalog.approval.create"] = set()
        with self.assertRaises(PermissionError):
            self.create_case()
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_cases"
        ).fetchone()[0])

    def test_create_rejects_resolver_scope_or_package_mismatch(self):
        self.packages.package_ref = "OTHER-TASK@1.0.0"
        with self.assertRaises(CatalogApprovalApplicationError):
            self.create_case()
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_cases"
        ).fetchone()[0])

    def test_optional_functional_assessment_and_joint_approval_lifecycle(self):
        case, version = self.create_case()
        case, version = self.service.submit(
            context("PREPARER"), case.case_id, expected_version=version,
        )
        self.assertEqual(2, version)
        case, version = self.service.review(
            context("REVIEWER"), case.case_id, expected_version=version,
            approved=True, reason="Evidence and package checks passed",
        )
        self.assertEqual(3, version)
        case, version = self.service.approve_as_ceo(
            context("CEO"), case.case_id, expected_version=version,
            approved=True, reason="CEO approval",
        )
        self.assertEqual(4, version)
        case, version = self.service.approve_as_department_director(
            context("DIRECTOR"), case.case_id, expected_version=version,
            approved=True, reason="Department accountability approval",
        )
        self.assertEqual("approved", case.status.value)
        self.assertEqual(5, version)
        self.assertEqual(5, len(self.service.events(
            context("READER"), case.case_id,
        )))

    def test_same_authorized_actor_can_assess_and_make_its_functional_decision(self):
        case, version = self.create_case()
        case, version = self.service.submit(
            context("PREPARER"), case.case_id, expected_version=version,
        )
        case, version = self.service.review(
            context("CEO"), case.case_id, expected_version=version,
            approved=True, reason="Integrated functional assessment.",
        )
        case, version = self.service.approve_as_ceo(
            context("CEO"), case.case_id, expected_version=version,
            approved=True, reason="CEO functional approval.",
        )
        self.assertEqual("awaiting_approvals", case.status.value)
        with self.assertRaises(CatalogApprovalPermissionDenied):
            self.service.approve_as_department_director(
                context("CEO"), case.case_id, expected_version=version,
                approved=True,
            )

    def test_stale_package_snapshot_blocks_approval_without_state_change(self):
        case, version = self.create_case()
        case, version = self.service.submit(
            context("PREPARER"), case.case_id, expected_version=version,
        )
        self.packages.canonical_payload = "authoritative package graph v2"
        with self.assertRaises(CatalogApprovalConcurrencyConflict):
            self.service.review(
                context("REVIEWER"), case.case_id, expected_version=version,
                approved=True,
            )
        restored, restored_version = self.service.repository.get(case.case_id)
        self.assertEqual(2, restored_version)
        self.assertEqual("awaiting_approvals", restored.status.value)

    def test_stale_expected_version_is_rejected(self):
        case, _ = self.create_case()
        with self.assertRaises(CatalogApprovalConcurrencyConflict):
            self.service.submit(
                context("PREPARER"), case.case_id, expected_version=99,
            )
        restored, version = self.service.repository.get(case.case_id)
        self.assertEqual(1, version)
        self.assertEqual("draft", restored.status.value)

    def test_audit_failure_rolls_back_case_and_transition_event(self):
        self.foundation.repository.fail_audit = True
        with self.assertRaises(RuntimeError):
            self.create_case()
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_cases"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_case_events"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])

    def test_read_requires_scoped_permission_and_is_audited(self):
        case, _ = self.create_case()
        self.foundation.allowed["catalog.approval.read"] = set()
        with self.assertRaises(PermissionError):
            self.service.get(context("READER"), case.case_id)
        self.foundation.allowed["catalog.approval.read"] = {"READER"}
        loaded, version = self.service.get(context("READER"), case.case_id)
        self.assertEqual(case, loaded)
        self.assertEqual(1, version)
        self.assertEqual(2, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])


    def test_transition_append_then_error_rolls_back_case_version_events_and_foundation_audit(self):
        case, version = self.create_case()
        self.assertEqual(1, version)
        self.foundation.repository.fail_audit = True

        with self.assertRaisesRegex(RuntimeError, "simulated Foundation audit failure"):
            self.service.submit(
                context("PREPARER"), case.case_id, expected_version=version,
            )

        restored, restored_version = self.service.repository.get(case.case_id)
        self.assertEqual(1, restored_version)
        self.assertEqual("draft", restored.status.value)
        self.assertEqual(["created"], [
            event["event_type"]
            for event in self.service.repository.list_events(case.case_id)
        ])
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])
        self.assertFalse(self.connection.in_transaction)



    def test_get_read_audit_append_then_error_rolls_back_audit_and_blocks_response(self):
        case, version = self.create_case()
        original_append = self.foundation.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "catalog.approval.case.read":
                raise RuntimeError("case read audit append completed then acknowledgement failed")

        self.foundation.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.service.get(context("READER"), case.case_id)
        finally:
            self.foundation.repository.append_audit = original_append

        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])
        restored, restored_version = self.service.repository.get(case.case_id)
        self.assertEqual(case, restored)
        self.assertEqual(version, restored_version)
        self.assertFalse(self.connection.in_transaction)

    def test_events_read_audit_append_then_error_rolls_back_audit_and_blocks_response(self):
        case, _ = self.create_case()
        original_append = self.foundation.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "catalog.approval.events.read":
                raise RuntimeError("events read audit append completed then acknowledgement failed")

        self.foundation.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement failed"):
                self.service.events(context("READER"), case.case_id)
        finally:
            self.foundation.repository.append_audit = original_append

        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])
        self.assertEqual(["created"], [
            event["event_type"] for event in self.service.repository.list_events(case.case_id)
        ])
        self.assertFalse(self.connection.in_transaction)


    def test_create_and_full_lifecycle_persist_exact_foundation_mirror_tuples(self):
        case, version = self.create_case()

        def assert_mirror(action, actor_id, current_case, outcome):
            rows = self.connection.execute(
                """SELECT event_id, actor_id, action, resource_type, resource_id,
                          scope_key, outcome
                   FROM foundation_audit WHERE action = ? AND resource_id = ?""",
                (action, current_case.case_id),
            ).fetchall()
            self.assertEqual(1, len(rows), (action, current_case.case_id))
            event_id, actor, saved_action, resource_type, resource_id, scope_key, saved_outcome = rows[0]
            self.assertTrue(event_id.startswith("audit:catalog-approval:"))
            self.assertEqual(
                (
                    actor_id, action, "catalog_approval_case", current_case.case_id,
                    "group:GRP-001|company:CO-001|business:BUS-001", outcome,
                ),
                (actor, saved_action, resource_type, resource_id, scope_key, saved_outcome),
            )

        assert_mirror("catalog.approval.case.created", "EMP-PREPARER", case, "created")

        case, version = self.service.submit(
            context("PREPARER"), case.case_id, expected_version=version,
        )
        assert_mirror("catalog.approval.submitted", "EMP-PREPARER", case, case.status.value)

        case, version = self.service.review(
            context("REVIEWER"), case.case_id, expected_version=version,
            approved=True, reason="Independent review",
        )
        assert_mirror("catalog.approval.functional_assessment", "EMP-REVIEWER", case, case.status.value)

        case, version = self.service.approve_as_ceo(
            context("CEO"), case.case_id, expected_version=version,
            approved=True, reason="CEO approval",
        )
        assert_mirror("catalog.approval.ceo_decision", "EMP-CEO", case, case.status.value)

        case, version = self.service.approve_as_department_director(
            context("DIRECTOR"), case.case_id, expected_version=version,
            approved=True, reason="Department accountability approval",
        )
        assert_mirror("catalog.approval.director_decision", "EMP-DIRECTOR", case, case.status.value)

        domain_events = self.service.repository.list_events(case.case_id)
        self.assertEqual(
            ["created", "submitted", "functional_assessment", "ceo_decision", "director_decision"],
            [event["event_type"] for event in domain_events],
        )
        self.assertEqual(5, len(domain_events))
        self.assertEqual(5, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit WHERE resource_id = ?",
            (case.case_id,),
        ).fetchone()[0])

    def test_create_append_then_error_rolls_back_case_domain_event_and_foundation_mirror(self):
        self.foundation.repository.fail_audit = True
        with self.assertRaisesRegex(RuntimeError, "simulated Foundation audit failure"):
            self.create_case()
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_cases"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM catalog_approval_case_events"
        ).fetchone()[0])
        self.assertEqual(0, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit"
        ).fetchone()[0])



    def test_create_append_rejection_rolls_back_case_domain_event_and_foundation_mirror(self):
        self.foundation.repository.reject_audit = True
        with self.assertRaisesRegex(RuntimeError, "append rejection"):
            self.create_case()
        for table in ("catalog_approval_cases", "catalog_approval_case_events", "foundation_audit"):
            self.assertEqual(0, self.connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0])

    def test_transition_append_rejection_rolls_back_case_version_and_domain_event(self):
        case, version = self.create_case()
        self.foundation.repository.reject_audit = True
        with self.assertRaisesRegex(RuntimeError, "append rejection"):
            self.service.submit(context("PREPARER"), case.case_id, expected_version=version)
        restored, restored_version = self.service.repository.get(case.case_id)
        self.assertEqual(version, restored_version)
        self.assertEqual("draft", restored.status.value)
        self.assertEqual(["created"], [
            event["event_type"] for event in self.service.repository.list_events(case.case_id)
        ])
        self.assertEqual(1, self.connection.execute(
            "SELECT COUNT(*) FROM foundation_audit WHERE resource_id = ?",
            (case.case_id,),
        ).fetchone()[0])



if __name__ == "__main__":
    unittest.main()
