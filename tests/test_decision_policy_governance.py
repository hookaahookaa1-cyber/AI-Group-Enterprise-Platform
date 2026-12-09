import sqlite3
import tempfile
import unittest
from pathlib import Path

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError, InvalidRecordError, RecordNotFoundError
from group_foundation.governance import DecisionStatus, PolicyStatus
from group_foundation.models import Employee
from group_foundation.sqlite_repository import SQLiteRegistryRepository


class DecisionPolicyGovernanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "governance.sqlite3"
        self.repository = SQLiteRegistryRepository(self.path)
        self.app = FoundationApplication(self.repository)
        self.app.create_group("G-1", "Group")
        self.app.create_company("C-1", "G-1", "Company")
        self.app.create_business("B-1", "G-1", "C-1", "Business")

    def tearDown(self):
        self.repository.close()
        self.temp.cleanup()

    def test_decision_lifecycle_is_separate_from_approval_workflow(self):
        record = self.app.create_decision(
            decision_id="DEC-1", decision_type="operating",
            scope_key="business:B-1", requester_id="EMP-1", preparer_id="EMP-2",
            content="Adopt process X", rationale="Improves control",
            evidence_refs=("evidence://one",), linked_requirement_ids=("REQ-X",),
        )
        self.assertEqual(DecisionStatus.DRAFT, record.status)
        submitted = self.app.transition_decision("DEC-1", target="submitted", actor_id="EMP-2")
        reviewed = self.app.transition_decision("DEC-1", target="under_review", actor_id="EMP-3")
        self.assertEqual("EMP-3", reviewed.reviewer_id)
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision("DEC-1", target="approved", actor_id="EMP-3")
        approved = self.app.transition_decision(
            "DEC-1", target="approved", actor_id="OWNER", rationale="Approved"
        )
        self.assertEqual(DecisionStatus.APPROVED, approved.status)
        self.assertEqual("OWNER", approved.approver_id)
        self.assertEqual(1, approved.version)

    def test_preparer_cannot_review_or_approve_own_decision(self):
        self.app.create_decision(
            decision_id="DEC-SOD-1", decision_type="operating",
            scope_key="business:B-1", requester_id="REQUESTER",
            preparer_id="PREPARER", content="Controlled decision", rationale="Test SoD",
        )
        self.app.transition_decision(
            "DEC-SOD-1", target="submitted", actor_id="PREPARER"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-SOD-1", target="under_review", actor_id="PREPARER"
            )
        reviewed = self.app.transition_decision(
            "DEC-SOD-1", target="under_review", actor_id="REVIEWER"
        )
        self.assertEqual("REVIEWER", reviewed.reviewer_id)
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-SOD-1", target="approved", actor_id="PREPARER"
            )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-SOD-1", target="approved", actor_id="REVIEWER"
            )

    def test_reviewer_identity_cannot_be_spoofed_by_caller_parameter(self):
        self.app.create_decision(
            decision_id="DEC-SOD-2", decision_type="operating",
            scope_key="business:B-1", requester_id="REQUESTER",
            preparer_id="PREPARER", content="Controlled decision", rationale="Test SoD",
        )
        self.app.transition_decision(
            "DEC-SOD-2", target="submitted", actor_id="PREPARER"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-SOD-2", target="under_review", actor_id="CALLER",
                reviewer_id="IMPERSONATED-REVIEWER",
            )

    def test_owner_linked_workforce_employee_cannot_prepare_or_review_owner_final_decision(self):
        self.app.create_employee("EMP-OWNER", "Owner Workforce Record")
        self.app.create_identity("OWNER", "EMP-OWNER", status="active")

        self.app.create_decision(
            decision_id="DEC-OWNER-PREPARER", decision_type="operating",
            scope_key="business:B-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-OWNER", content="Owner-prepared decision",
            rationale="Test Owner workforce SoD",
        )
        self.app.transition_decision(
            "DEC-OWNER-PREPARER", target="submitted", actor_id="EMP-OWNER",
        )
        self.app.transition_decision(
            "DEC-OWNER-PREPARER", target="under_review", actor_id="EMP-REVIEWER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-OWNER-PREPARER", target="approved", actor_id="OWNER",
                rationale="Owner decision",
            )

        self.app.create_decision(
            decision_id="DEC-OWNER-REVIEWER", decision_type="operating",
            scope_key="business:B-1", requester_id="EMP-REQUESTER",
            preparer_id="EMP-PREPARER", content="Owner-reviewed decision",
            rationale="Test Owner workforce SoD",
        )
        self.app.transition_decision(
            "DEC-OWNER-REVIEWER", target="submitted", actor_id="EMP-PREPARER",
        )
        self.app.transition_decision(
            "DEC-OWNER-REVIEWER", target="under_review", actor_id="EMP-OWNER",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-OWNER-REVIEWER", target="approved", actor_id="OWNER",
                rationale="Owner decision",
            )

        self.assertEqual(
            DecisionStatus.UNDER_REVIEW,
            self.repository.decisions["DEC-OWNER-PREPARER"].status,
        )
        self.assertEqual(
            DecisionStatus.UNDER_REVIEW,
            self.repository.decisions["DEC-OWNER-REVIEWER"].status,
        )

    def test_owner_cannot_review_and_then_approve_same_decision(self):
        self.app.create_decision(
            decision_id="DEC-SOD-3", decision_type="operating",
            scope_key="business:B-1", requester_id="REQUESTER",
            preparer_id="PREPARER", content="Controlled decision", rationale="Test SoD",
        )
        self.app.transition_decision(
            "DEC-SOD-3", target="submitted", actor_id="PREPARER"
        )
        self.app.transition_decision(
            "DEC-SOD-3", target="under_review", actor_id="OWNER"
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_decision(
                "DEC-SOD-3", target="approved", actor_id="OWNER"
            )

    def test_invalid_transition_and_missing_scope_are_rejected(self):
        with self.assertRaises(RecordNotFoundError):
            self.app.create_decision(
                decision_id="DEC-X", decision_type="x", scope_key="business:MISSING",
                requester_id="A", preparer_id="B", content="x", rationale="x",
            )
        self.app.create_decision(
            decision_id="DEC-2", decision_type="x", scope_key="group:G-1",
            requester_id="A", preparer_id="B", content="x", rationale="x",
        )
        with self.assertRaises(InvalidRecordError):
            self.app.transition_decision("DEC-2", target="approved", actor_id="OWNER")

    def test_policy_owner_control_and_lifecycle(self):
        self.app.create_policy(
            policy_id="POL-1", title="Access Policy", scope_key="group:G-1",
            owner_id="EMP-001", statement="Least privilege", rationale="Security baseline",
        )
        with self.assertRaises(AccessDeniedError):
            self.app.transition_policy("POL-1", target="active", actor_id="EMP-001")
        active = self.app.transition_policy("POL-1", target="active", actor_id="OWNER")
        self.assertEqual(PolicyStatus.ACTIVE, active.status)
        inactive = self.app.transition_policy(
            "POL-1", target="inactive", actor_id="OWNER", rationale="Review required"
        )
        self.assertEqual(PolicyStatus.INACTIVE, inactive.status)

    def test_decisions_policies_and_audit_metadata_survive_reopen(self):
        self.app.create_decision(
            decision_id="DEC-3", decision_type="strategy", scope_key="business:B-1",
            requester_id="A", preparer_id="B", content="Decision content", rationale="Reason",
            evidence_refs=("ref-1", "ref-2"), linked_requirement_ids=("TR-1",),
        )
        self.app.create_policy(
            policy_id="POL-3", title="Data Handling", scope_key="company:C-1",
            owner_id="EMP-3", statement="Protect data", rationale="Governance",
        )
        self.app.transition_policy("POL-3", target="active", actor_id="OWNER")
        events = self.repository.audit_events
        self.assertTrue(all(event.occurred_at for event in events))
        self.assertTrue(all(event.correlation_id for event in events if event.action.startswith(("decision.", "policy."))))
        self.repository.close()
        self.repository = SQLiteRegistryRepository(self.path)
        self.app = FoundationApplication(self.repository)
        decision = self.repository.decisions["DEC-3"]
        self.assertEqual(("ref-1", "ref-2"), decision.evidence_refs)
        self.assertEqual(("TR-1",), decision.linked_requirement_ids)
        self.assertEqual(PolicyStatus.ACTIVE, self.repository.policies["POL-3"].status)
        governance_events = [e for e in self.repository.audit_events if e.action.startswith(("decision.", "policy."))]
        self.assertGreaterEqual(len(governance_events), 3)
        self.assertTrue(all(e.occurred_at and e.correlation_id for e in governance_events))

    def test_supersession_requires_prior_terminal_record_and_increments_version(self):
        self.app.create_decision(
            decision_id="DEC-OLD", decision_type="operating", scope_key="business:B-1",
            requester_id="A", preparer_id="B", content="Old", rationale="Old rationale",
        )
        self.app.transition_decision("DEC-OLD", target="submitted", actor_id="B")
        self.app.transition_decision("DEC-OLD", target="under_review", actor_id="C")
        self.app.transition_decision("DEC-OLD", target="approved", actor_id="OWNER")
        replacement = self.app.create_decision(
            decision_id="DEC-NEW", decision_type="operating", scope_key="business:B-1",
            requester_id="A", preparer_id="B", content="New", rationale="New rationale",
            supersedes_decision_id="DEC-OLD",
        )
        self.assertEqual(2, replacement.version)
        self.assertEqual("DEC-OLD", replacement.supersedes_decision_id)

        self.app.create_policy(
            policy_id="POL-OLD", title="Old policy", scope_key="group:G-1",
            owner_id="EMP-3", statement="Old rule", rationale="Initial",
        )
        self.app.transition_policy(
            "POL-OLD", target="retired", actor_id="OWNER", rationale="Replaced",
        )
        replacement_policy = self.app.create_policy(
            policy_id="POL-NEW", title="New policy", scope_key="group:G-1",
            owner_id="EMP-3", statement="New rule", rationale="Updated",
            supersedes_policy_id="POL-OLD",
        )
        self.assertEqual(2, replacement_policy.version)
        self.assertEqual("POL-OLD", replacement_policy.supersedes_policy_id)

    def test_existing_audit_schema_is_migrated_without_losing_events(self):
        legacy = Path(self.temp.name) / "legacy.sqlite3"
        connection = sqlite3.connect(legacy)
        connection.execute("""CREATE TABLE audit_events (
            event_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL, action TEXT NOT NULL,
            resource_type TEXT NOT NULL, resource_id TEXT NOT NULL, scope_key TEXT NOT NULL,
            outcome TEXT NOT NULL, reason TEXT NOT NULL
        )""")
        connection.execute(
            "INSERT INTO audit_events VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            ("legacy-1", "OWNER", "legacy.action", "test", "resource-1", "group:G-1", "ok", ""),
        )
        connection.commit()
        connection.close()
        migrated = SQLiteRegistryRepository(legacy)
        try:
            event = next(e for e in migrated.audit_events if e.event_id == "legacy-1")
            self.assertTrue(event.occurred_at)
            self.assertIsNone(event.correlation_id)
        finally:
            migrated.close()

    def test_failed_transaction_rolls_back_governance_and_audit(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.repository.transaction():
                self.app.create_decision(
                    decision_id="DEC-ROLLBACK", decision_type="x", scope_key="business:B-1",
                    requester_id="A", preparer_id="B", content="x", rationale="x",
                )
                self.repository._connection.execute(
                    "INSERT INTO decisions (decision_id) VALUES (?)", ("DEC-ROLLBACK",)
                )
        self.assertNotIn("DEC-ROLLBACK", self.repository.decisions)
        self.assertFalse(any(e.resource_id == "DEC-ROLLBACK" for e in self.repository.audit_events))


    def test_nested_savepoint_rolls_back_audit_failure_but_outer_transaction_can_commit(self):
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "decision.create" and event.resource_id == "DEC-NESTED-FAIL":
                raise RuntimeError("audit append acknowledgement lost")

        self.repository.append_audit = append_then_raise
        try:
            with self.repository.transaction():
                self.app.create_decision(
                    decision_id="DEC-OUTER-KEEP", decision_type="operating",
                    scope_key="business:B-1", requester_id="A", preparer_id="B",
                    content="Outer decision", rationale="Must remain in outer unit",
                )
                with self.assertRaisesRegex(RuntimeError, "acknowledgement lost"):
                    self.app.create_decision(
                        decision_id="DEC-NESTED-FAIL", decision_type="operating",
                        scope_key="business:B-1", requester_id="A", preparer_id="B",
                        content="Nested decision", rationale="Must roll back with failed audit",
                    )
                self.assertIn("DEC-OUTER-KEEP", self.repository.decisions)
                self.assertNotIn("DEC-NESTED-FAIL", self.repository.decisions)
                self.assertFalse(any(
                    event.resource_id == "DEC-NESTED-FAIL"
                    for event in self.repository.audit_events
                ))
        finally:
            self.repository.append_audit = original_append

        self.assertIn("DEC-OUTER-KEEP", self.repository.decisions)
        self.assertNotIn("DEC-NESTED-FAIL", self.repository.decisions)
        self.assertFalse(any(
            event.resource_id == "DEC-NESTED-FAIL"
            for event in self.repository.audit_events
        ))

    def test_nested_success_remains_subject_to_outer_rollback(self):
        with self.assertRaisesRegex(RuntimeError, "outer rollback"):
            with self.repository.transaction():
                self.app.create_decision(
                    decision_id="DEC-NESTED-SUCCESS", decision_type="operating",
                    scope_key="business:B-1", requester_id="A", preparer_id="B",
                    content="Nested success", rationale="Outer rollback still owns commit",
                )
                self.assertIn("DEC-NESTED-SUCCESS", self.repository.decisions)
                raise RuntimeError("outer rollback")

        self.assertNotIn("DEC-NESTED-SUCCESS", self.repository.decisions)
        self.assertFalse(any(
            event.resource_id == "DEC-NESTED-SUCCESS"
            for event in self.repository.audit_events
        ))

    def test_nested_savepoint_supports_caller_owned_connection_transaction(self):
        connection = self.repository.connection
        connection.execute("BEGIN IMMEDIATE")
        self.app.create_decision(
            decision_id="DEC-CALLER-OWNED", decision_type="operating",
            scope_key="business:B-1", requester_id="A", preparer_id="B",
            content="Caller-owned transaction", rationale="Nested savepoint released",
        )
        self.assertTrue(connection.in_transaction)
        connection.execute("COMMIT")
        self.assertIn("DEC-CALLER-OWNED", self.repository.decisions)
        self.assertTrue(any(
            event.resource_id == "DEC-CALLER-OWNED"
            for event in self.repository.audit_events
        ))


    def test_nested_failure_isolated_inside_caller_owned_connection_transaction(self):
        connection = self.repository.connection
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            if event.action == "decision.create" and event.resource_id == "DEC-CALLER-NESTED-FAIL":
                raise RuntimeError("caller-owned nested audit acknowledgement lost")

        connection.execute("BEGIN IMMEDIATE")
        self.repository.append_audit = append_then_raise
        try:
            self.app.create_decision(
                decision_id="DEC-CALLER-OUTER-KEEP", decision_type="operating",
                scope_key="business:B-1", requester_id="A", preparer_id="B",
                content="Caller outer decision", rationale="Must remain committable",
            )
            with self.assertRaisesRegex(RuntimeError, "caller-owned nested audit"):
                self.app.create_decision(
                    decision_id="DEC-CALLER-NESTED-FAIL", decision_type="operating",
                    scope_key="business:B-1", requester_id="A", preparer_id="B",
                    content="Caller nested failure", rationale="Must roll back to savepoint",
                )
            self.assertTrue(connection.in_transaction)
            self.assertIn("DEC-CALLER-OUTER-KEEP", self.repository.decisions)
            self.assertNotIn("DEC-CALLER-NESTED-FAIL", self.repository.decisions)
            self.assertFalse(any(
                event.resource_id == "DEC-CALLER-NESTED-FAIL"
                for event in self.repository.audit_events
            ))
            connection.execute("COMMIT")
        finally:
            self.repository.append_audit = original_append
            if connection.in_transaction:
                connection.execute("ROLLBACK")

        self.assertIn("DEC-CALLER-OUTER-KEEP", self.repository.decisions)
        self.assertNotIn("DEC-CALLER-NESTED-FAIL", self.repository.decisions)
        self.assertFalse(any(
            event.resource_id == "DEC-CALLER-NESTED-FAIL"
            for event in self.repository.audit_events
        ))



    def test_nested_savepoint_isolates_all_four_governance_audit_callers(self):
        scenarios = (
            ("decision.create", "DEC-NESTED-CREATE", "create_decision"),
            ("decision.transition", "DEC-NESTED-TRANSITION", "transition_decision"),
            ("policy.create", "POL-NESTED-CREATE", "create_policy"),
            ("policy.transition", "POL-NESTED-TRANSITION", "transition_policy"),
        )

        for action, resource_id, operation in scenarios:
            with self.subTest(action=action):
                if operation == "transition_decision":
                    self.app.create_decision(
                        decision_id=resource_id, decision_type="operating",
                        scope_key="business:B-1", requester_id="A", preparer_id="B",
                        content="Existing decision", rationale="Seed before nested failure",
                    )
                elif operation == "transition_policy":
                    self.app.create_policy(
                        policy_id=resource_id, title="Existing policy",
                        scope_key="group:G-1", owner_id="EMP-OWNER",
                        statement="Seed policy", rationale="Seed before nested failure",
                    )

                baseline_events = self.repository.audit_events
                outer_employee = f"EMP-OUTER-{operation}"

                def append_then_raise(event):
                    original_append(event)
                    if event.action == action and event.resource_id == resource_id:
                        raise RuntimeError(f"{action} audit acknowledgement lost")

                original_append = self.repository.append_audit
                self.repository.append_audit = append_then_raise
                try:
                    with self.repository.transaction():
                        self.repository.add_employee(Employee(
                            outer_employee, "Outer transaction record",
                        ))
                        with self.assertRaisesRegex(
                            RuntimeError, f"{action} audit acknowledgement lost",
                        ):
                            if operation == "create_decision":
                                self.app.create_decision(
                                    decision_id=resource_id, decision_type="operating",
                                    scope_key="business:B-1", requester_id="A", preparer_id="B",
                                    content="Nested decision", rationale="Nested create",
                                )
                            elif operation == "transition_decision":
                                self.app.transition_decision(
                                    resource_id, target="submitted", actor_id="B",
                                )
                            elif operation == "create_policy":
                                self.app.create_policy(
                                    policy_id=resource_id, title="Nested policy",
                                    scope_key="group:G-1", owner_id="EMP-OWNER",
                                    statement="Nested policy", rationale="Nested create",
                                )
                            else:
                                self.app.transition_policy(
                                    resource_id, target="active", actor_id="OWNER",
                                )

                        self.assertIn(outer_employee, self.repository.employees)
                        self.assertEqual(self.repository.audit_events, baseline_events)
                        if operation == "transition_decision":
                            self.assertEqual(
                                DecisionStatus.DRAFT,
                                self.repository.decisions[resource_id].status,
                            )
                        elif operation == "transition_policy":
                            self.assertEqual(
                                PolicyStatus.DRAFT,
                                self.repository.policies[resource_id].status,
                            )
                        else:
                            self.assertNotIn(resource_id, (
                                self.repository.decisions if operation == "create_decision"
                                else self.repository.policies
                            ))
                finally:
                    self.repository.append_audit = original_append

                self.assertIn(outer_employee, self.repository.employees)
                self.assertEqual(self.repository.audit_events, baseline_events)
                if operation == "transition_decision":
                    self.assertEqual(
                        DecisionStatus.DRAFT, self.repository.decisions[resource_id].status,
                    )
                elif operation == "transition_policy":
                    self.assertEqual(
                        PolicyStatus.DRAFT, self.repository.policies[resource_id].status,
                    )
                else:
                    self.assertNotIn(resource_id, (
                        self.repository.decisions if operation == "create_decision"
                        else self.repository.policies
                    ))


if __name__ == "__main__":
    unittest.main()
