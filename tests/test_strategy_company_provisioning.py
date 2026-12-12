"""Acceptance tests for exact-approval, atomic Company Factory provisioning."""
import sqlite3
import tempfile
from contextlib import contextmanager
import time
import unittest
from dataclasses import replace

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME

from group_foundation.application import FoundationApplication
from group_foundation.errors import AccessDeniedError
from group_foundation.models import (
    Business, Company, Employee, Group, IdentityStatus, PrincipalIdentity,
    Scope,
)
from group_foundation.sqlite_repository import (
    SQLiteRegistryRepository, SQLiteRepositoryQuarantinedError,
    SQLiteTransactionAbortedError, SQLiteTransactionCleanupError,
)
from group_foundation.trusted_identity import (
    ExternalIdentityBinding, VerifiedIdentityClaims,
)
from group_operating_systems.strategy.company_blueprint import (
    CompanyBlueprintRecord, CompanyBlueprintScopeMode, CompanyBlueprintStatus,
    SQLiteCompanyBlueprintRepository,
)
from group_operating_systems.strategy.company_provisioning import (
    CompanyProvisioningApplicationService, CompanyProvisioningConflict,
    CompanyProvisioningError, CompanyProvisioningStatus,
    SQLiteCompanyProvisioningRepository,
)


class MultiCredentialVerifier:
    def __init__(self):
        self.now = int(time.time())

    def verify(self, credential):
        subjects = {
            "owner-credential": ("owner-subject", "OWNER", "EMP-OWNER"),
            "requester-credential": ("requester-subject", "PRINCIPAL-REQUESTER", "EMP-REQUESTER"),
        }
        subject, _, _ = subjects[credential]
        return VerifiedIdentityClaims(
            "https://issuer.example", subject, "company-factory-tests",
            self.now - 10, self.now + 3600, self.now - 10,
        )


class CommitAckLostConnection(sqlite3.Connection):
    """SQLite connection that commits once, then loses the caller acknowledgement."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.lose_provisioning_commit_ack = False
        self._lose_next_commit_ack_after_provisioning_event = False

    def execute(self, sql, parameters=()):
        statement = sql.strip().lower()
        cursor = super().execute(sql, parameters)
        if (
            self.lose_provisioning_commit_ack
            and statement.startswith("insert into audit_events")
            and len(parameters) > 2
            and parameters[2] == "company_factory.provision"
        ):
            self._lose_next_commit_ack_after_provisioning_event = True
        if (
            self._lose_next_commit_ack_after_provisioning_event
            and statement.upper() == "COMMIT"
        ):
            self._lose_next_commit_ack_after_provisioning_event = False
            self.lose_provisioning_commit_ack = False
            raise sqlite3.OperationalError(
                "simulated provisioning COMMIT acknowledgement lost after durable commit"
            )
        return cursor


class SavepointCleanupFailureConnection(sqlite3.Connection):
    """Inject one failure in a nested SAVEPOINT cleanup statement."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fail_next_rollback_to = False
        self.fail_next_release = False
        self.fail_release_after_rollback = False
        self.fail_next_outer_rollback = False

    def execute(self, sql, parameters=()):
        statement = sql.strip().upper()
        if statement.startswith("ROLLBACK TO SAVEPOINT"):
            if self.fail_next_rollback_to:
                self.fail_next_rollback_to = False
                raise sqlite3.OperationalError("injected ROLLBACK TO SAVEPOINT failure")
            cursor = super().execute(sql, parameters)
            if self.fail_release_after_rollback:
                self.fail_release_after_rollback = False
                self.fail_next_release = True
            return cursor
        if self.fail_next_release and statement.startswith("RELEASE SAVEPOINT"):
            self.fail_next_release = False
            raise sqlite3.OperationalError("injected RELEASE SAVEPOINT failure")
        if self.fail_next_outer_rollback and statement == "ROLLBACK":
            self.fail_next_outer_rollback = False
            raise sqlite3.OperationalError("injected outer ROLLBACK failure")
        return super().execute(sql, parameters)


class CompanyProvisioningAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.repository = SQLiteRegistryRepository(connection=self.db)
        self.repository.add_group(Group("G-1", "AI Group"))
        self.repository.add_company(Company("C-1", "G-1", "Existing Company"))
        for employee_id, name in (
            ("EMP-OWNER", "Owner"), ("EMP-REQUESTER", "Strategy Agent"),
            ("EMP-REVIEWER", "Independent Reviewer"),
        ):
            self.repository.add_employee(Employee(employee_id, name))
        self.repository.add_identity(PrincipalIdentity(
            "OWNER", "EMP-OWNER", status=IdentityStatus.ACTIVE,
        ))
        self.repository.add_identity(PrincipalIdentity(
            "PRINCIPAL-REQUESTER", "EMP-REQUESTER", status=IdentityStatus.ACTIVE,
        ))
        self.verifier = MultiCredentialVerifier()
        self.foundation = FoundationApplication(
            self.repository, credential_verifier=self.verifier,
            expected_issuer="https://issuer.example",
            expected_audience="company-factory-tests",
        )
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "owner-subject", "OWNER", "EMP-OWNER",
        ))
        self.foundation.identity_bindings.add(ExternalIdentityBinding(
            "https://issuer.example", "requester-subject",
            "PRINCIPAL-REQUESTER", "EMP-REQUESTER",
        ))
        self.owner_context = self.foundation.authenticate("owner-credential")
        self.requester_context = self.foundation.authenticate("requester-credential")

        self.foundation.create_permission_definition(
            permission_id="company.registry.create",
            description="Create a platform Company or Business registry scope after Owner approval",
            owner_reserved=True, actor_id="OWNER",
        )
        self.foundation.transition_permission_definition(
            "company.registry.create", target="active", actor_id="OWNER",
        )
        for rule_id, scope_key in (
            ("AR-CF-GROUP", "group:G-1"),
            ("AR-CF-COMPANY", "company:C-1"),
        ):
            self.foundation.create_authority_rule(
                rule_id=rule_id, action="company.registry.create",
                scope_key=scope_key, approver_type="OWNER_ONLY",
                independent_review_required=True, actor_id="OWNER",
            )
            self.foundation.transition_authority_rule(
                rule_id, target="active", actor_id="OWNER",
            )
        self.db.commit()

        self.blueprint_repository = SQLiteCompanyBlueprintRepository(self.db)
        self.provisioning_repository = SQLiteCompanyProvisioningRepository(self.db)
        self.service = CompanyProvisioningApplicationService(
            foundation_application=self.foundation,
            blueprint_repository=self.blueprint_repository,
            repository=self.provisioning_repository,
            clock=lambda: "2026-11-30T12:00:00Z",
        )

    def tearDown(self):
        self.repository.close()
        self.db.close()

    def blueprint(self, *, blueprint_id="CBP-001", scope=None, mode=None):
        scope = scope or Scope("G-1")
        mode = mode or CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY
        record = CompanyBlueprintRecord(
            blueprint_id=blueprint_id, brief_id="VBI-001", report_id="VER-001",
            classification_id="VCL-001", owner_decision_id="VOD-001",
            scope=scope, scope_mode=mode,
            business_proposition="A managed recurring business.",
            target_customers=("SME customers",),
            products_services=("Managed service",),
            value_streams=("Onboarding", "Delivery", "Renewal"),
            workflows=("Lead qualification", "Onboarding", "Delivery"),
            functions=("Operations", "Finance", "Customer success"),
            workforce_roles=("Business lead", "Operations agent"),
            systems=("CRM", "Task management", "Finance ledger"),
            interfaces=("Internal workspace", "Customer portal"),
            data_domains=("Customer data", "Service evidence", "Finance"),
            integrations=("Approved integration adapter",),
            risk_controls=("Least privilege", "Privacy", "Continuity"),
            dependencies=("Foundation identity and approvals",),
            budget_assumptions=("Budget remains a proposal.",),
            evidence_refs=("EV-001",), assumptions=("Demand remains unvalidated.",),
            unknowns=("Unit economics require review.",),
            proposed_company_name="New Platform Company" if mode == CompanyBlueprintScopeMode.PROPOSED_PLATFORM_COMPANY else "",
            pilot_scope="", pilot_success_criteria=(),
            source_refs_independently_verified=False,
            status=CompanyBlueprintStatus.DRAFT, version=1,
            created_by="EMP-STRATEGY", created_at="2026-11-30T10:00:00Z",
            proposed_business_name="Managed Service Business",
        )
        with self.repository.transaction():
            self.blueprint_repository.create(record)
        return record

    def approved_request(self, *, request_id, scope=None, evidence_ref=None, blueprint_id=None):
        if blueprint_id is not None:
            request = self.service.request_approval(
                self.requester_context, blueprint_id, request_id=request_id,
                correlation_id="request:" + request_id,
            )
        else:
            request = self.foundation.create_scoped_approval_request_as(
                self.requester_context, request_id=request_id,
                action="company.registry.create", scope=scope,
                evidence_refs=(evidence_ref,),
            )
        self.foundation.submit_approval_request(
            request.request_id, actor_id="EMP-REQUESTER",
        )
        self.foundation.review_approval_request(
            request.request_id, reviewer_id="EMP-REVIEWER", approved=True,
            reason="Independent review of the exact Company Blueprint and scope.",
        )
        self.foundation.decide_approval_request(
            request.request_id, approver_id="OWNER", approved=True,
            reason="Owner approved planned platform registry provisioning.",
        )
        return request

    def test_platform_company_and_business_are_created_atomically_as_planned(self):
        blueprint = self.blueprint()
        evidence_ref = f"company-blueprint://{blueprint.blueprint_id}@{blueprint.version}"
        request = self.approved_request(
            request_id="APR-CF-001", blueprint_id=blueprint.blueprint_id,
        )
        result = self.service.provision(
            self.owner_context, blueprint.blueprint_id,
            approval_request_id=request.request_id, correlation_id="provision-1",
        )
        self.assertTrue(result.company_created)
        self.assertTrue(result.business_created)
        self.assertEqual(result.status, CompanyProvisioningStatus.REGISTERED_PLANNED)
        provisioning_events = self.repository.list_audit_events(
            resource_type="company_provisioning",
        )
        self.assertEqual(len(provisioning_events), 1)
        event = provisioning_events[0]
        self.assertEqual(event.event_id, f"audit:company-provisioning:{result.provisioning_id}")
        self.assertEqual(event.actor_id, "EMP-OWNER")
        self.assertEqual(event.action, "company_factory.provision")
        self.assertEqual(event.resource_type, "company_provisioning")
        self.assertEqual(event.resource_id, result.provisioning_id)
        self.assertEqual(event.scope_key, "group:G-1")
        self.assertEqual(event.outcome, "registered_planned")
        self.assertEqual(
            event.reason,
            f"Blueprint {blueprint.blueprint_id}@{blueprint.version} provisioned under Owner approval {request.request_id}",
        )
        self.assertEqual(event.occurred_at, "2026-11-30T12:00:00Z")
        self.assertEqual(event.correlation_id, "provision-1")
        company = self.repository.companies[result.company_id]
        business = self.repository.businesses[result.business_id]
        self.assertEqual(company.operating_status, "planned")
        self.assertEqual(business.operating_status, "planned")
        self.assertEqual(business.company_id, company.company_id)
        self.assertFalse(result.legal_entity_created)
        self.assertFalse(result.permissions_granted)
        self.assertFalse(result.workforce_provisioned)
        self.assertFalse(result.systems_provisioned)
        self.assertFalse(result.launch_authorized)
        self.assertEqual(len(self.repository.legal_entities), 0)
        self.assertEqual(len(self.repository.grants), 0)
        self.assertEqual(self.service.provision(
            self.owner_context, blueprint.blueprint_id,
            approval_request_id=request.request_id, correlation_id="provision-retry",
        ), result)
        self.assertEqual(len(self.repository.companies), 2)
        self.assertEqual(len(self.repository.businesses), 1)
        self.assertEqual(
            self.repository.list_audit_events(resource_type="company_provisioning"),
            (event,),
        )

    def test_existing_company_blueprint_creates_business_without_new_company(self):
        blueprint = self.blueprint(
            blueprint_id="CBP-EXISTING", scope=Scope("G-1", "C-1"),
            mode=CompanyBlueprintScopeMode.EXISTING_COMPANY,
        )
        evidence_ref = f"company-blueprint://{blueprint.blueprint_id}@{blueprint.version}"
        request = self.approved_request(
            request_id="APR-CF-EXISTING", blueprint_id=blueprint.blueprint_id,
        )
        result = self.service.provision(
            self.owner_context, blueprint.blueprint_id,
            approval_request_id=request.request_id, correlation_id="existing",
        )
        self.assertFalse(result.company_created)
        self.assertTrue(result.business_created)
        self.assertEqual(result.company_id, "C-1")
        self.assertEqual(self.repository.businesses[result.business_id].company_id, "C-1")
        self.assertEqual(len(self.repository.companies), 1)

    def test_owner_authenticated_api_provisions_exact_approved_blueprint(self):
        blueprint = self.blueprint(blueprint_id="CBP-API")
        app = create_app(
            foundation_application=self.foundation,
            company_provisioning_service=self.service,
        )
        client = TestClient(app)
        try:
            client.cookies.set(SESSION_COOKIE_NAME, self.requester_context.session_id)
            client.cookies.set(CSRF_COOKIE_NAME, self.requester_context.csrf_token)
            request_response = client.post(
                f"/api/v1/company-factory/blueprints/{blueprint.blueprint_id}/provisioning-approval-requests",
                headers={"x-csrf-token": self.requester_context.csrf_token},
                json={"request_id": "APR-CF-API"},
            )
            self.assertEqual(request_response.status_code, 201, request_response.text)
            request = request_response.json()
            self.assertEqual(request["scope_key"], "group:G-1")
            self.assertEqual(
                request["evidence_refs"],
                [f"company-blueprint://{blueprint.blueprint_id}@{blueprint.version}"],
            )
            self.foundation.submit_approval_request(
                request["request_id"], actor_id="EMP-REQUESTER",
            )
            self.foundation.review_approval_request(
                request["request_id"], reviewer_id="EMP-REVIEWER", approved=True,
                reason="Independent review of the exact blueprint.",
            )
            self.foundation.decide_approval_request(
                request["request_id"], approver_id="OWNER", approved=True,
                reason="Owner approved planned registry provisioning.",
            )
            client.cookies.set(SESSION_COOKIE_NAME, self.owner_context.session_id)
            client.cookies.set(CSRF_COOKIE_NAME, self.owner_context.csrf_token)
            response = client.post(
                f"/api/v1/company-factory/blueprints/{blueprint.blueprint_id}/provision",
                headers={"x-csrf-token": self.owner_context.csrf_token},
                json={"approval_request_id": request["request_id"]},
            )
            self.assertEqual(response.status_code, 201, response.text)
            self.assertEqual(response.json()["status"], "registered_planned")
            self.assertTrue(response.json()["company_created"])
            self.assertFalse(response.json()["legal_entity_created"])
            self.assertFalse(response.json()["launch_authorized"])
        finally:
            client.close()

    def test_wrong_blueprint_evidence_reference_fails_closed(self):
        blueprint = self.blueprint(blueprint_id="CBP-WRONG-REF")
        request = self.approved_request(
            request_id="APR-CF-WRONG-REF", scope=Scope("G-1"),
            evidence_ref="company-blueprint://CBP-OTHER@1",
        )
        with self.assertRaises(AccessDeniedError):
            self.service.provision(
                self.owner_context, blueprint.blueprint_id,
                approval_request_id=request.request_id, correlation_id="wrong-ref",
            )
        self.assertEqual(len(self.repository.companies), 1)
        self.assertEqual(len(self.repository.businesses), 0)

    def test_wrong_scope_approval_fails_closed(self):
        blueprint = self.blueprint(blueprint_id="CBP-WRONG-SCOPE")
        request = self.approved_request(
            request_id="APR-CF-WRONG-SCOPE", scope=Scope("G-1", "C-1"),
            evidence_ref=f"company-blueprint://{blueprint.blueprint_id}@1",
        )
        with self.assertRaises(AccessDeniedError):
            self.service.provision(
                self.owner_context, blueprint.blueprint_id,
                approval_request_id=request.request_id, correlation_id="wrong-scope",
            )
        self.assertEqual(len(self.repository.companies), 1)

    def test_superseded_blueprint_version_cannot_be_provisioned(self):
        first = self.blueprint(blueprint_id="CBP-OLD")
        second = replace(
            first, blueprint_id="CBP-NEW", version=2,
            created_at="2026-11-30T10:30:00Z",
        )
        self.blueprint_repository.create(second)
        request = self.approved_request(
            request_id="APR-CF-OLD", scope=Scope("G-1"),
            evidence_ref=f"company-blueprint://{first.blueprint_id}@{first.version}",
        )
        with self.assertRaises(RuntimeError):
            self.service.provision(
                self.owner_context, first.blueprint_id,
                approval_request_id=request.request_id, correlation_id="old-blueprint",
            )
        self.assertEqual(len(self.repository.companies), 1)

    def test_new_blueprint_version_between_validation_and_transaction_blocks_old_version(self):
        blueprint = self.blueprint(blueprint_id="CBP-SUPERSEDED-DURING-VALIDATION")
        request = self.approved_request(
            request_id="APR-SUPERSEDED-DURING-VALIDATION",
            blueprint_id=blueprint.blueprint_id,
        )
        newer = replace(
            blueprint,
            blueprint_id="CBP-SUPERSEDED-DURING-VALIDATION-V2",
            version=2,
            created_at="2026-11-30T10:45:00Z",
        )
        original_transaction = self.repository.transaction
        injected = False

        @contextmanager
        def supersede_before_transaction():
            nonlocal injected
            if not injected:
                injected = True
                with original_transaction():
                    self.blueprint_repository.create(newer)
            with original_transaction():
                yield

        self.repository.transaction = supersede_before_transaction
        try:
            with self.assertRaises(CompanyProvisioningError):
                self.service.provision(
                    self.owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id,
                    correlation_id="superseded-during-validation",
                )
        finally:
            self.repository.transaction = original_transaction

        self.assertEqual(
            self.blueprint_repository.latest_for_brief(
                blueprint.brief_id, scope=blueprint.scope,
            ).version,
            2,
        )
        self.assertEqual(set(self.repository.companies), {"C-1"})
        self.assertEqual(self.repository.businesses, {})
        self.assertIsNone(
            self.provisioning_repository.get_for_blueprint(
                blueprint.blueprint_id, blueprint.version,
            )
        )
        self.assertEqual(
            self.repository.list_audit_events(resource_type="company_provisioning"),
            (),
        )

    def test_non_owner_cannot_execute_approved_company_provisioning(self):
        blueprint = self.blueprint(blueprint_id="CBP-NON-OWNER")
        request = self.approved_request(
            request_id="APR-CF-NON-OWNER", blueprint_id=blueprint.blueprint_id,
        )
        with self.assertRaises(AccessDeniedError):
            self.service.provision(
                self.requester_context, blueprint.blueprint_id,
                approval_request_id=request.request_id, correlation_id="non-owner",
            )
        self.assertEqual(len(self.repository.companies), 1)

    def test_atomic_rollback_removes_company_if_business_creation_fails(self):
        blueprint = self.blueprint(blueprint_id="CBP-ROLLBACK")
        request = self.approved_request(
            request_id="APR-CF-ROLLBACK", blueprint_id=blueprint.blueprint_id,
        )
        original = self.foundation.create_business

        def fail_business(*args, **kwargs):
            raise RuntimeError("synthetic Business registry failure")

        self.foundation.create_business = fail_business
        try:
            with self.assertRaises(RuntimeError):
                self.service.provision(
                    self.owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id, correlation_id="rollback",
                )
        finally:
            self.foundation.create_business = original
        self.assertEqual(len(self.repository.companies), 1)
        self.assertEqual(len(self.repository.businesses), 0)
        self.assertIsNone(self.provisioning_repository.get_for_blueprint(
            blueprint.blueprint_id, blueprint.version,
        ))


    def test_audit_append_rejection_rolls_back_company_business_and_provisioning(self):
        blueprint = self.blueprint(blueprint_id="CBP-AUDIT-REJECT")
        request = self.approved_request(
            request_id="APR-CF-AUDIT-REJECT", blueprint_id=blueprint.blueprint_id,
        )

        def reject_audit(_event):
            raise RuntimeError("synthetic Foundation audit append rejection")

        original_append = self.repository.append_audit
        self.repository.append_audit = reject_audit
        try:
            with self.assertRaisesRegex(RuntimeError, "audit append rejection"):
                self.service.provision(
                    self.owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id,
                    correlation_id="audit-reject",
                )
        finally:
            self.repository.append_audit = original_append

        self.assertEqual(set(self.repository.companies), {"C-1"})
        self.assertEqual(self.repository.businesses, {})
        self.assertIsNone(self.provisioning_repository.get_for_blueprint(
            blueprint.blueprint_id, blueprint.version,
        ))
        self.assertEqual(self.repository.list_audit_events(
            resource_type="company_provisioning",
        ), ())

    def test_audit_append_then_error_rolls_back_all_provisioning_writes(self):
        blueprint = self.blueprint(blueprint_id="CBP-AUDIT-ACK-LOST")
        request = self.approved_request(
            request_id="APR-CF-AUDIT-ACK-LOST", blueprint_id=blueprint.blueprint_id,
        )
        original_append = self.repository.append_audit

        def append_then_raise(event):
            original_append(event)
            raise RuntimeError("synthetic audit acknowledgement lost after append")

        self.repository.append_audit = append_then_raise
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement lost"):
                self.service.provision(
                    self.owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id,
                    correlation_id="audit-ack-lost",
                )
        finally:
            self.repository.append_audit = original_append

        self.assertEqual(set(self.repository.companies), {"C-1"})
        self.assertEqual(self.repository.businesses, {})
        self.assertIsNone(self.provisioning_repository.get_for_blueprint(
            blueprint.blueprint_id, blueprint.version,
        ))
        self.assertEqual(self.repository.list_audit_events(
            resource_type="company_provisioning",
        ), ())


    def test_nested_provisioning_audit_failure_rolls_back_only_nested_savepoint(self):
        blueprint = self.blueprint(blueprint_id="CBP-NESTED-AUDIT-FAIL")
        request = self.approved_request(
            request_id="APR-CF-NESTED-AUDIT-FAIL", blueprint_id=blueprint.blueprint_id,
        )
        original_append = self.repository.append_audit
        baseline_events = self.repository.list_audit_events()

        def append_then_raise_for_provisioning(event):
            original_append(event)
            if event.action == "company_factory.provision":
                raise RuntimeError("nested provisioning audit acknowledgement lost")

        self.repository.append_audit = append_then_raise_for_provisioning
        try:
            with self.repository.transaction():
                self.repository.add_employee(Employee("EMP-OUTER-KEPT", "Outer transaction record"))
                with self.assertRaisesRegex(RuntimeError, "nested provisioning audit acknowledgement"):
                    self.service.provision(
                        self.owner_context, blueprint.blueprint_id,
                        approval_request_id=request.request_id,
                        correlation_id="nested-audit-failure",
                    )
                self.assertIn("EMP-OUTER-KEPT", self.repository.employees)
                self.assertEqual(set(self.repository.companies), {"C-1"})
                self.assertEqual(self.repository.businesses, {})
                self.assertIsNone(self.provisioning_repository.get_for_blueprint(
                    blueprint.blueprint_id, blueprint.version,
                ))
                self.assertEqual(self.repository.list_audit_events(
                    resource_type="company_provisioning",
                ), ())
                self.assertEqual(self.repository.list_audit_events(), baseline_events)
        finally:
            self.repository.append_audit = original_append

        self.assertIn("EMP-OUTER-KEPT", self.repository.employees)
        self.assertEqual(set(self.repository.companies), {"C-1"})
        self.assertEqual(self.repository.businesses, {})
        self.assertIsNone(self.provisioning_repository.get_for_blueprint(
            blueprint.blueprint_id, blueprint.version,
        ))
        self.assertEqual(self.repository.list_audit_events(
            resource_type="company_provisioning",
        ), ())


    def _assert_nested_cleanup_failure_rolls_back_owned_outer(self, failure_kind):
        blueprint = self.blueprint(blueprint_id=f"CBP-CLEANUP-{failure_kind.upper()}")
        request = self.approved_request(
            request_id=f"APR-CLEANUP-{failure_kind.upper()}",
            blueprint_id=blueprint.blueprint_id,
        )

        with tempfile.TemporaryDirectory() as directory:
            database_path = f"{directory}/company-factory-savepoint-cleanup.sqlite3"
            fault_connection = sqlite3.connect(
                database_path, isolation_level=None, check_same_thread=False,
                factory=SavepointCleanupFailureConnection,
            )
            self.db.backup(fault_connection)
            fault_repository = SQLiteRegistryRepository(connection=fault_connection)
            fault_foundation = FoundationApplication(
                fault_repository, credential_verifier=self.verifier,
                expected_issuer="https://issuer.example",
                expected_audience="company-factory-tests",
            )
            fault_owner_context = fault_foundation.authenticate("owner-credential")
            fault_blueprints = SQLiteCompanyBlueprintRepository(fault_connection)
            fault_provisioning = SQLiteCompanyProvisioningRepository(fault_connection)
            fault_service = CompanyProvisioningApplicationService(
                foundation_application=fault_foundation,
                blueprint_repository=fault_blueprints,
                repository=fault_provisioning,
                clock=lambda: "2026-11-30T12:00:00Z",
            )

            original_append = fault_repository.append_audit

            def append_then_raise_for_provisioning(event):
                original_append(event)
                if event.action == "company_factory.provision":
                    raise RuntimeError("original nested provisioning audit failure")

            try:
                with self.assertRaises(SQLiteTransactionAbortedError):
                    with fault_repository.transaction():
                        fault_repository.add_employee(
                            Employee("EMP-OUTER-KEPT", "Outer transaction record"),
                        )
                        fault_repository.append_audit = append_then_raise_for_provisioning
                        if failure_kind == "release":
                            fault_connection.fail_release_after_rollback = True
                        else:
                            fault_connection.fail_next_rollback_to = True
                        with self.assertRaises(SQLiteTransactionCleanupError) as caught:
                            fault_service.provision(
                                fault_owner_context, blueprint.blueprint_id,
                                approval_request_id=request.request_id,
                                correlation_id=f"nested-cleanup-{failure_kind}",
                            )
                        self.assertEqual(caught.exception.stage, failure_kind)
                        self.assertEqual(caught.exception.operation_error_type, "RuntimeError")
                        self.assertEqual(caught.exception.cleanup_error_type, "OperationalError")
                        self.assertNotIn("original nested provisioning audit failure", str(caught.exception))
                        self.assertTrue(fault_connection.in_transaction)
                        with self.assertRaises(SQLiteRepositoryQuarantinedError):
                            with fault_repository.transaction():
                                pass
                self.assertFalse(fault_connection.in_transaction)
                self.assertNotIn("EMP-OUTER-KEPT", fault_repository.employees)
                self.assertEqual(len(fault_repository.companies), 1)
            finally:
                fault_repository.append_audit = original_append
                fault_repository.close()
                fault_connection.close()

            restart_connection = sqlite3.connect(database_path, isolation_level=None)
            try:
                restart_repository = SQLiteRegistryRepository(connection=restart_connection)
                restart_provisioning = SQLiteCompanyProvisioningRepository(restart_connection)
                self.assertNotIn("EMP-OUTER-KEPT", restart_repository.employees)
                self.assertEqual(len(restart_repository.companies), 1)
                self.assertEqual(len(restart_repository.businesses), 0)
                self.assertIsNone(
                    restart_provisioning.get_for_blueprint(
                        blueprint.blueprint_id, blueprint.version,
                    )
                )
                self.assertEqual(
                    restart_repository.list_audit_events(
                        resource_type="company_provisioning",
                    ),
                    (),
                )
            finally:
                restart_connection.close()

    def test_nested_rollback_to_failure_quarantines_and_rolls_back_owned_outer(self):
        self._assert_nested_cleanup_failure_rolls_back_owned_outer("rollback_to")

    def test_nested_release_failure_quarantines_and_rolls_back_owned_outer(self):
        self._assert_nested_cleanup_failure_rolls_back_owned_outer("release")

    def test_nested_cleanup_failure_quarantines_caller_owned_transaction(self):
        blueprint = self.blueprint(blueprint_id="CBP-CALLER-OWNED-CLEANUP-FAIL")
        request = self.approved_request(
            request_id="APR-CALLER-OWNED-CLEANUP-FAIL",
            blueprint_id=blueprint.blueprint_id,
        )

        with tempfile.TemporaryDirectory() as directory:
            database_path = f"{directory}/company-factory-caller-owned-cleanup.sqlite3"
            fault_connection = sqlite3.connect(
                database_path, isolation_level=None, check_same_thread=False,
                factory=SavepointCleanupFailureConnection,
            )
            self.db.backup(fault_connection)
            fault_repository = SQLiteRegistryRepository(connection=fault_connection)
            fault_foundation = FoundationApplication(
                fault_repository, credential_verifier=self.verifier,
                expected_issuer="https://issuer.example",
                expected_audience="company-factory-tests",
            )
            fault_owner_context = fault_foundation.authenticate("owner-credential")
            fault_service = CompanyProvisioningApplicationService(
                foundation_application=fault_foundation,
                blueprint_repository=SQLiteCompanyBlueprintRepository(fault_connection),
                repository=SQLiteCompanyProvisioningRepository(fault_connection),
                clock=lambda: "2026-11-30T12:00:00Z",
            )

            original_append = fault_repository.append_audit

            def append_then_raise_for_provisioning(event):
                original_append(event)
                if event.action == "company_factory.provision":
                    raise RuntimeError("original nested provisioning audit failure")

            try:
                fault_connection.execute("BEGIN IMMEDIATE")
                fault_repository.append_audit = append_then_raise_for_provisioning
                fault_connection.fail_next_rollback_to = True
                with self.assertRaises(SQLiteTransactionCleanupError) as caught:
                    fault_service.provision(
                        fault_owner_context, blueprint.blueprint_id,
                        approval_request_id=request.request_id,
                        correlation_id="caller-owned-savepoint-cleanup",
                    )
                self.assertEqual(caught.exception.stage, "rollback_to")
                self.assertEqual(caught.exception.operation_error_type, "RuntimeError")
                self.assertEqual(caught.exception.cleanup_error_type, "OperationalError")
                self.assertTrue(fault_connection.in_transaction)
                with self.assertRaises(SQLiteRepositoryQuarantinedError):
                    with fault_repository.transaction():
                        pass
                with self.assertRaises(SQLiteRepositoryQuarantinedError):
                    _ = fault_repository.companies
                with self.assertRaises(SQLiteRepositoryQuarantinedError):
                    _ = fault_repository.connection
                with self.assertRaises(SQLiteRepositoryQuarantinedError):
                    fault_repository.add_employee(
                        Employee("EMP-QUARANTINED-WRITE", "Must not be written"),
                    )
                # The raw caller owns this outer transaction; the repository
                # quarantines itself but must not commit or roll it back.
                fault_connection.rollback()
                self.assertFalse(fault_connection.in_transaction)
            finally:
                fault_repository.append_audit = original_append
                fault_repository.close()
                fault_connection.close()

    def test_outer_rollback_failure_keeps_repository_quarantined(self):
        connection = sqlite3.connect(
            ":memory:", isolation_level=None, check_same_thread=False,
            factory=SavepointCleanupFailureConnection,
        )
        repository = SQLiteRegistryRepository(connection=connection)
        try:
            with self.assertRaises(SQLiteRepositoryQuarantinedError):
                with repository.transaction():
                    repository.add_employee(Employee("EMP-ROLLBACK-FAIL", "Outer work"))
                    with self.assertRaises(SQLiteTransactionCleanupError):
                        with repository.transaction():
                            connection.fail_next_rollback_to = True
                            raise RuntimeError("nested operation failed")
                    connection.fail_next_outer_rollback = True
            self.assertTrue(connection.in_transaction)
            with self.assertRaises(SQLiteRepositoryQuarantinedError):
                _ = repository.employees
            with self.assertRaises(SQLiteRepositoryQuarantinedError):
                with repository.transaction():
                    pass
            # The connection owner, not the quarantined repository, resolves
            # the failed full rollback and discards this connection.
            connection.rollback()
            self.assertFalse(connection.in_transaction)
        finally:
            repository.close()
            connection.close()

    def test_successful_commit_with_lost_ack_retries_after_blueprint_supersession(self):
        blueprint = self.blueprint(blueprint_id="CBP-COMMIT-ACK-LOST")
        request = self.approved_request(
            request_id="APR-CF-COMMIT-ACK-LOST", blueprint_id=blueprint.blueprint_id,
        )
        alternate_request = self.approved_request(
            request_id="APR-CF-COMMIT-ACK-LOST-ALT", blueprint_id=blueprint.blueprint_id,
        )

        with tempfile.TemporaryDirectory() as directory:
            database_path = f"{directory}/company-factory-commit-ack-lost.sqlite3"
            fault_connection = sqlite3.connect(
                database_path, isolation_level=None, check_same_thread=False,
                factory=CommitAckLostConnection,
            )
            self.db.backup(fault_connection)
            fault_repository = SQLiteRegistryRepository(connection=fault_connection)
            fault_foundation = FoundationApplication(
                fault_repository, credential_verifier=self.verifier,
                expected_issuer="https://issuer.example",
                expected_audience="company-factory-tests",
            )
            fault_owner_context = fault_foundation.authenticate("owner-credential")
            fault_blueprints = SQLiteCompanyBlueprintRepository(fault_connection)
            fault_provisioning = SQLiteCompanyProvisioningRepository(fault_connection)
            fault_service = CompanyProvisioningApplicationService(
                foundation_application=fault_foundation,
                blueprint_repository=fault_blueprints,
                repository=fault_provisioning,
                clock=lambda: "2026-11-30T12:00:00Z",
            )

            fault_connection.lose_provisioning_commit_ack = True
            try:
                with self.assertRaisesRegex(
                    sqlite3.OperationalError,
                    "simulated provisioning COMMIT acknowledgement lost after durable commit",
                ):
                    fault_service.provision(
                        fault_owner_context, blueprint.blueprint_id,
                        approval_request_id=request.request_id,
                        correlation_id="lost-commit-ack",
                    )
                self.assertFalse(fault_connection.in_transaction)
                self.assertFalse(fault_connection.lose_provisioning_commit_ack)
                self.assertFalse(
                    fault_connection._lose_next_commit_ack_after_provisioning_event,
                )
            finally:
                fault_repository.close()
                fault_connection.close()

            restart_connection = sqlite3.connect(
                database_path, isolation_level=None, check_same_thread=False,
            )
            try:
                restart_repository = SQLiteRegistryRepository(
                    connection=restart_connection,
                )
                restart_foundation = FoundationApplication(
                    restart_repository, credential_verifier=self.verifier,
                    expected_issuer="https://issuer.example",
                    expected_audience="company-factory-tests",
                )
                restart_owner_context = restart_foundation.authenticate(
                    "owner-credential",
                )
                restart_blueprints = SQLiteCompanyBlueprintRepository(
                    restart_connection,
                )
                restart_provisioning = SQLiteCompanyProvisioningRepository(
                    restart_connection,
                )
                restart_service = CompanyProvisioningApplicationService(
                    foundation_application=restart_foundation,
                    blueprint_repository=restart_blueprints,
                    repository=restart_provisioning,
                    clock=lambda: "2026-11-30T12:00:00Z",
                )

                # A newer version becomes latest after the original COMMIT
                # succeeded but its acknowledgement was lost.
                superseding_blueprint = replace(
                    blueprint,
                    blueprint_id="CBP-COMMIT-ACK-LOST-V2",
                    version=2,
                    created_at="2026-11-30T12:30:00Z",
                )
                restart_blueprints.create(superseding_blueprint)
                self.assertEqual(
                    restart_blueprints.latest_for_brief(
                        blueprint.brief_id, scope=blueprint.scope,
                    ).version,
                    2,
                )

                retried = restart_service.provision(
                    restart_owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id,
                    correlation_id="retry-after-lost-commit-ack",
                )
                stored = restart_provisioning.get_for_blueprint(
                    blueprint.blueprint_id, blueprint.version,
                )
                events = restart_repository.list_audit_events(
                    resource_type="company_provisioning",
                )

                self.assertIsNotNone(stored)
                self.assertEqual(retried.provisioning_id, stored.provisioning_id)
                self.assertEqual(len(events), 1)
                event = events[0]
                self.assertEqual(
                    event.event_id,
                    f"audit:company-provisioning:{stored.provisioning_id}",
                )
                self.assertEqual(event.action, "company_factory.provision")
                self.assertEqual(event.resource_type, "company_provisioning")
                self.assertEqual(event.resource_id, stored.provisioning_id)
                self.assertEqual(event.actor_id, "EMP-OWNER")
                self.assertEqual(event.scope_key, "group:G-1")
                self.assertEqual(event.outcome, "registered_planned")
                self.assertEqual(event.correlation_id, "lost-commit-ack")
                self.assertEqual(len(restart_repository.companies), 2)
                self.assertEqual(len(restart_repository.businesses), 1)
                with self.assertRaises(CompanyProvisioningConflict):
                    restart_service.provision(
                        restart_owner_context, blueprint.blueprint_id,
                        approval_request_id=alternate_request.request_id,
                        correlation_id="retry-after-supersession-mismatched-approval",
                    )
                self.assertEqual(
                    len(restart_repository.list_audit_events(
                        resource_type="company_provisioning",
                    )),
                    1,
                )
            finally:
                restart_connection.close()

    def test_committed_retry_survives_fresh_file_backed_composition(self):
        blueprint = self.blueprint(blueprint_id="CBP-FRESH-COMPOSITION")
        request = self.approved_request(
            request_id="APR-CF-FRESH-COMPOSITION", blueprint_id=blueprint.blueprint_id,
        )
        original_result = self.service.provision(
            self.owner_context, blueprint.blueprint_id,
            approval_request_id=request.request_id,
            correlation_id="before-restart",
        )
        original_events = self.repository.list_audit_events(
            resource_type="company_provisioning",
        )
        self.assertEqual(len(original_events), 1)
        original_event = original_events[0]
        alternate_approval = self.approved_request(
            request_id="APR-CF-FRESH-COMPOSITION-ALTERNATE",
            blueprint_id=blueprint.blueprint_id,
        )

        with tempfile.TemporaryDirectory() as directory:
            restart_connection = sqlite3.connect(
                f"{directory}/company-factory-restart.sqlite3",
                isolation_level=None, check_same_thread=False,
            )
            try:
                self.db.backup(restart_connection)
                restart_repository = SQLiteRegistryRepository(
                    connection=restart_connection,
                )
                restart_foundation = FoundationApplication(
                    restart_repository, credential_verifier=self.verifier,
                    expected_issuer="https://issuer.example",
                    expected_audience="company-factory-tests",
                )
                restarted_owner_context = restart_foundation.authenticate(
                    "owner-credential",
                )
                restart_blueprints = SQLiteCompanyBlueprintRepository(
                    restart_connection,
                )
                restart_provisioning = SQLiteCompanyProvisioningRepository(
                    restart_connection,
                )
                restarted_service = CompanyProvisioningApplicationService(
                    foundation_application=restart_foundation,
                    blueprint_repository=restart_blueprints,
                    repository=restart_provisioning,
                    clock=lambda: "2026-11-30T12:00:00Z",
                )

                retried_result = restarted_service.provision(
                    restarted_owner_context, blueprint.blueprint_id,
                    approval_request_id=request.request_id,
                    correlation_id="after-restart",
                )

                self.assertEqual(retried_result, original_result)
                self.assertEqual(
                    restart_repository.list_audit_events(
                        resource_type="company_provisioning",
                    ),
                    original_events,
                )
                self.assertEqual(
                    restart_repository.list_audit_events(
                        resource_type="company_provisioning",
                    )[0].event_id,
                    original_event.event_id,
                )
                self.assertEqual(len(restart_repository.companies), 2)
                self.assertEqual(len(restart_repository.businesses), 1)

                with self.assertRaises(CompanyProvisioningConflict):
                    restarted_service.provision(
                        restarted_owner_context, blueprint.blueprint_id,
                        approval_request_id=alternate_approval.request_id,
                        correlation_id="after-restart-mismatched-approval",
                    )
                self.assertEqual(
                    restart_provisioning.get_for_blueprint(
                        blueprint.blueprint_id, blueprint.version,
                    ),
                    original_result,
                )
                self.assertEqual(
                    restart_repository.list_audit_events(
                        resource_type="company_provisioning",
                    ),
                    original_events,
                )
                self.assertEqual(len(restart_repository.companies), 2)
                self.assertEqual(len(restart_repository.businesses), 1)
            finally:
                restart_connection.close()




    def test_owner_registry_writes_preserve_exact_system_and_owner_event_tuples_for_all_ec06_resources(self):
        self.repository.add_employee(Employee("EMP-REPORT", "Report Employee"))
        operations = (
            ("group", "G-EC06-OWNER", "group:G-EC06-OWNER",
             lambda: self.foundation.create_group_as_owner(
                 self.owner_context, "G-EC06-OWNER", "Owner Group",
             )),
            ("company", "C-EC06-OWNER", "group:G-1",
             lambda: self.foundation.create_company_as_owner(
                 self.owner_context, "C-EC06-OWNER", "G-1", "Owner Company",
             )),
            ("business", "B-EC06-OWNER", "business:B-EC06-OWNER",
             lambda: self.foundation.create_business_as_owner(
                 self.owner_context, "B-EC06-OWNER", "G-1", "C-1", "Owner Business",
             )),
            ("legal_entity", "LE-EC06-OWNER", "company:C-1",
             lambda: self.foundation.create_legal_entity_as_owner(
                 self.owner_context, "LE-EC06-OWNER", "C-1",
                 "Owner Legal Entity", "EG", "evidence://LE-EC06-OWNER",
             )),
            ("department", "DEP-EC06-OWNER", "organization:central",
             lambda: self.foundation.create_department_as_owner(
                 self.owner_context, "DEP-EC06-OWNER", "Owner Department",
             )),
            ("employee", "EMP-EC06-OWNER", "employee:EMP-EC06-OWNER",
             lambda: self.foundation.create_employee_as_owner(
                 self.owner_context, "EMP-EC06-OWNER", "Owner Employee",
             )),
            ("role", "ROLE-EC06-OWNER", "organization:central",
             lambda: self.foundation.create_role_as_owner(
                 self.owner_context, "ROLE-EC06-OWNER", "Owner Role",
             )),
            ("reporting_relationship", "RR-EC06-OWNER", "group:G-1",
             lambda: self.foundation.create_reporting_relationship_as_owner(
                 self.owner_context, "RR-EC06-OWNER", "EMP-OWNER",
                 "EMP-REPORT", "G-1",
             )),
        )
        for resource_type, resource_id, scope_key, create in operations:
            with self.subTest(resource_type=resource_type):
                create()
                events = self.repository.list_audit_events(
                    resource_type=resource_type, resource_id=resource_id,
                )
                self.assertEqual(2, len(events))
                by_action = {event.action: event for event in events}
                system_event = by_action[f"registry.create.{resource_type}"]
                owner_event = by_action[f"registry.owner_write.{resource_type}"]
                self.assertEqual(
                    ("registry:create:" + resource_type + ":" + resource_id,
                     "SYSTEM", f"registry.create.{resource_type}",
                     resource_type, resource_id, scope_key, "created"),
                    (system_event.event_id, system_event.actor_id, system_event.action,
                     system_event.resource_type, system_event.resource_id,
                     system_event.scope_key, system_event.outcome),
                )
                self.assertEqual(
                    ("EMP-OWNER", f"registry.owner_write.{resource_type}",
                     resource_type, resource_id, scope_key, "created"),
                    (owner_event.actor_id, owner_event.action,
                     owner_event.resource_type, owner_event.resource_id,
                     owner_event.scope_key, owner_event.outcome),
                )
                self.assertTrue(owner_event.event_id.startswith(
                    f"registry:owner-write:{resource_type}:{resource_id}:"
                ))

    def test_owner_registry_write_append_rejection_and_append_then_error_roll_back_all_ec06_resources(self):
        self.repository.add_employee(Employee("EMP-REPORT-FAULT", "Report Employee"))
        operations = (
            ("group", "G-EC06-FAULT", lambda: self.foundation.create_group_as_owner(
                self.owner_context, "G-EC06-FAULT", "Fault Group",
            )),
            ("company", "C-EC06-FAULT", lambda: self.foundation.create_company_as_owner(
                self.owner_context, "C-EC06-FAULT", "G-1", "Fault Company",
            )),
            ("business", "B-EC06-FAULT", lambda: self.foundation.create_business_as_owner(
                self.owner_context, "B-EC06-FAULT", "G-1", "C-1", "Fault Business",
            )),
            ("legal_entity", "LE-EC06-FAULT", lambda: self.foundation.create_legal_entity_as_owner(
                self.owner_context, "LE-EC06-FAULT", "C-1", "Fault Legal Entity",
                "EG", "evidence://LE-EC06-FAULT",
            )),
            ("department", "DEP-EC06-FAULT", lambda: self.foundation.create_department_as_owner(
                self.owner_context, "DEP-EC06-FAULT", "Fault Department",
            )),
            ("employee", "EMP-EC06-FAULT", lambda: self.foundation.create_employee_as_owner(
                self.owner_context, "EMP-EC06-FAULT", "Fault Employee",
            )),
            ("role", "ROLE-EC06-FAULT", lambda: self.foundation.create_role_as_owner(
                self.owner_context, "ROLE-EC06-FAULT", "Fault Role",
            )),
            ("reporting_relationship", "RR-EC06-FAULT", lambda: self.foundation.create_reporting_relationship_as_owner(
                self.owner_context, "RR-EC06-FAULT", "EMP-OWNER",
                "EMP-REPORT-FAULT", "G-1",
            )),
        )
        resource_maps = {
            "group": self.repository.groups,
            "company": self.repository.companies,
            "business": self.repository.businesses,
            "legal_entity": self.repository.legal_entities,
            "department": self.repository.departments,
            "employee": self.repository.employees,
            "role": self.repository.roles,
            "reporting_relationship": self.repository.reporting_relationships,
        }
        original_append = self.repository.append_audit
        for failure_mode in ("reject", "append_then_error"):
            for resource_type, resource_id, create in operations:
                with self.subTest(failure_mode=failure_mode, resource_type=resource_type):
                    def injected_append(event):
                        if event.action == f"registry.owner_write.{resource_type}":
                            if failure_mode == "append_then_error":
                                original_append(event)
                            raise RuntimeError(f"injected {failure_mode} for {resource_type}")
                        return original_append(event)
                    self.repository.append_audit = injected_append
                    try:
                        with self.assertRaisesRegex(RuntimeError, f"injected {failure_mode}"):
                            create()
                    finally:
                        self.repository.append_audit = original_append
                    self.assertNotIn(resource_id, resource_maps[resource_type])
                    self.assertEqual((), self.repository.list_audit_events(
                        resource_type=resource_type, resource_id=resource_id,
                    ))

    def test_compound_company_business_owner_write_rolls_back_both_records_and_all_four_events(self):
        original_append = self.repository.append_audit

        def append_then_fail_on_business_owner_event(event):
            if event.action == "registry.owner_write.business":
                original_append(event)
                raise RuntimeError("injected compound Business Owner-event acknowledgement loss")
            return original_append(event)

        self.repository.append_audit = append_then_fail_on_business_owner_event
        try:
            with self.assertRaisesRegex(RuntimeError, "acknowledgement loss"):
                self.foundation.create_company_and_business_as_owner(
                    self.owner_context, company_id="C-EC06-COMPOUND",
                    group_id="G-1", company_name="Compound Company",
                    business_id="B-EC06-COMPOUND", business_name="Compound Business",
                )
        finally:
            self.repository.append_audit = original_append
        self.assertNotIn("C-EC06-COMPOUND", self.repository.companies)
        self.assertNotIn("B-EC06-COMPOUND", self.repository.businesses)
        self.assertEqual((), self.repository.list_audit_events(
            resource_type="company", resource_id="C-EC06-COMPOUND",
        ))
        self.assertEqual((), self.repository.list_audit_events(
            resource_type="business", resource_id="B-EC06-COMPOUND",
        ))


if __name__ == "__main__":
    unittest.main()
