"""PostgreSQL Foundation workforce write repository and cross-store UoW tests."""
from tia.website_intelligence.postgres_retrieval_limiter import InMemoryRetrievalReservationLimiter

import os
import hashlib
import sqlite3
import time
import unittest
from datetime import datetime, timezone
from contextlib import nullcontext
from types import SimpleNamespace
from contextlib import contextmanager
from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

try:
    import psycopg
except ImportError:  # pragma: no cover
    psycopg = None

from ai_group_platform.unit_of_work import PostgresRepositoryUnitOfWorkFactory
from group_foundation.access_control import AccessController
from group_foundation.errors import (
    AccessDeniedError, AuditAppendNotConfirmedError, DuplicateRecordError, InvalidRecordError, RecordNotFoundError,
)
from group_operating_systems.research.retrieval_policy import (
    PolicyVerification, SourceRetrievalAuthorizationGrant,
    SourcePolicyVerificationReceipt,
)
from group_operating_systems.research.model_processing_policy import (
    ModelProcessingSourceAuthorization, ProviderTransferDisposition,
)
from group_operating_systems.research.models import (
    ResearchSource, ResearchSourceType, ResearchTrustTier, ResearchStatus,
    ResearchProject, ResearchEvidence, ResearchEvidenceStatus,
)
from group_operating_systems.research.postgres_repository import (
    PostgreSQLResearchRepository,
    apply_research_postgres_migrations,
    verify_research_postgres_migrations,
)
from group_operating_systems.research.service import ResearchIntelligenceApplicationService
from group_foundation.models import (
    ApprovalAuthorityRule, Assignment, AssignmentStatus, Business, Company,
    Department, Employee, Group, IdentityStatus, JobRole, LegalEntity,
    PermissionDefinition, PermissionStatus, ReportingRelationship,
    PrincipalIdentity, RolePermissionGrant, Scope, ApprovalRequestStatus,
    AuthorityRuleStatus,
)
from group_foundation.postgres_audit_store import PostgreSQLFoundationAuditStore
from group_foundation.postgres_identity_stores import (
    PostgreSQLIdentityBindingStore, PostgreSQLIdentitySessionStore,
)
from group_foundation.postgres_workforce_repository import PostgreSQLFoundationWorkforceRepository
from group_foundation.registry_service import RegistryService
from group_foundation.evidence import EvidenceRegistryService, InMemoryEvidenceContentStore
from group_foundation.workforce_separation_of_duties import SeparationOfDutiesResult
from group_operating_systems.workforce.foundation_candidate_verification import FoundationCandidateVerificationAdapter
from group_foundation.application import FoundationApplication
from group_foundation.postgres_identity_stores import PostgreSQLIdentityBindingStore, PostgreSQLIdentitySessionStore
from group_foundation.postgres_trusted_identity import PostgreSQLWorkloadCredentialReplayStore
from group_foundation.repository import (
    ApprovalRecord, AuditAppendStatus, AuditEvent, AuditEventLookupStatus,
    PermissionGrant, ScopedPermissionGrant, audit_event_content_sha256,
)
from group_foundation.workforce_identity import (
    FoundationActiveWorkforceAssignmentVerifier, IdentityLifecycleService,
)
from group_foundation.trusted_identity import AuthenticationError, ExternalIdentityBinding, IdentitySession, VerifiedIdentityClaims
from group_operating_systems.workforce.agent_models import (
    AgentCapabilityEvidence, AgentCapabilityProfile, AgentCapabilityStatus,
    AgentCompetencyEvidence, AgentEvidenceStatus,
)
from group_operating_systems.workforce.competency import ProficiencyLevel
from group_operating_systems.workforce.postgres_agent_repository import PostgreSQLAgentCapabilityRepository
from tia.agents.postgres_foundation_workforce_port import PostgreSQLFoundationWorkforcePort
from tia.application import (
    TIAApplication, TIAAuthorizationError, TIARequestIdempotencyConflict,
    _tia_idempotent_request_id,
)
from tia.requests.postgres_repository import (
    PostgreSQLTradeRequestRepository, TRADE_REQUEST_POSTGRES_MIGRATIONS,
)
from tia.requests.models import TradeRequestStatus
from tia.requests.repository import TradeRequestNotFound
from tests.test_tia_trade_requests import sample_request
from tia.postgres_migrations import apply_tia_business_postgres_migrations
from tia.postgres_runtime import build_postgres_tia_composition
from tia.research_integration.postgres_link_repository import PostgreSQLResearchProjectLinkRepository
from tia.analysis import (
    CostComponent, LandedCostScenario, RiskDisposition, RiskFlag, RiskSeverity,
)
from tia.provenance.models import (
    AnalysisInputKind, AnalysisInputProvenance, AnalysisInputValueState,
    AnalysisInputEvidenceLink, FieldMappingState, OfferFactEvidenceLink, OfferFactKey,
)
from tia.provenance.validation import ProvenanceReferenceError
from tia.provenance.d03_receipt_binding import build_tia_evidence_d03_receipt_binding
from tia.provenance.d03_receipt_binding_service import TIAEvidenceD03ReceiptBindingReadError
from tia.provenance.d03_receipt_binding_repository import TIAEvidenceD03ReceiptBindingAlreadyExists
from tia.agents.task_payload_provenance import (
    D03EvidenceIntegrityReceipt,
    UNPAID_EXTERNAL_MODEL_DESTINATION,
)
from tia.research_integration.contracts import (
    D03EvidenceStatus, ResearchEvidenceReference, ResearchProjectReference,
    ResearchSourceMetadata,
)
from tia.research_integration.link_models import ResearchProjectLink
from tia.analysis.operational import OperationalInput
from tia.companies import CounterpartyProfile, CounterpartyRole
from tia.discovery import CandidateSeed
from tia.evidence import EvidenceItem, EvidencePolarity
from tia.evidence.repository import EvidenceNotFound
from tia.offers import Offer, OfferQualitySpec
from tia.outreach import RFQDraft, RFQStatus
from tia.requests import (
    BuyerMode, OperationalModule, ProductRequirements, TradeRequest,
    TradeRequestLifecycle, TradeRequestStatus,
)
from tia.verification import VerificationOutcome
from tia.website_intelligence import (
    ExtractedWebsiteFact, PinnedWebsiteHTTPFetcher,
    WebsiteInspectionContent, WebsiteInspectionService,
)
from tia.website_intelligence.inspection import WebsiteInspectionError


DSN = os.environ.get("TIA_POSTGRES_DSN")
OWNER = "OWNER-PRINCIPAL"
EMPLOYEE = "EMP-001"
PERMISSION = "tia.request.read"
NOW = "2026-12-11T12:00:00+00:00"
EXPIRES = "2027-12-11T12:00:00+00:00"


@unittest.skipUnless(DSN and psycopg, "requires psycopg and disposable TIA_POSTGRES_DSN")
class PostgreSQLFoundationWorkforceRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.connection = psycopg.connect(DSN)
        self.schema = "foundation_workforce_write_" + uuid4().hex
        self.connection.execute(f'CREATE SCHEMA "{self.schema}"')
        self.connection.execute(f'SET search_path TO "{self.schema}"')
        self.connection.commit()
        self.repository = PostgreSQLFoundationWorkforceRepository(self.connection)
        self.workforce_port = PostgreSQLFoundationWorkforcePort(self.connection)
        self.binding_store = PostgreSQLIdentityBindingStore(self.connection)
        self.session_store = PostgreSQLIdentitySessionStore(self.connection)
        self.capability_store = PostgreSQLAgentCapabilityRepository(self.connection)
        self.audit_store = PostgreSQLFoundationAuditStore(self.connection)

    def tearDown(self):
        self.connection.rollback()
        self.connection.execute("SET search_path TO public")
        self.connection.execute(f'DROP SCHEMA IF EXISTS "{self.schema}" CASCADE')
        self.connection.commit()
        self.connection.close()

    @staticmethod
    def capability_profile(*, version=1, status=AgentCapabilityStatus.ACTIVE):
        capability = AgentCapabilityEvidence(
            "tia.trade.research", "suite:capability-v1", "run:capability-001",
            ("D03-EVIDENCE-001",), AgentEvidenceStatus.VERIFIED, NOW, EXPIRES,
        )
        competency = AgentCompetencyEvidence(
            "trade.research", ProficiencyLevel.BASIC, "suite:competency-v1",
            "run:competency-001", ("D03-EVIDENCE-002",),
            AgentEvidenceStatus.VERIFIED, NOW, EXPIRES,
        )
        return AgentCapabilityProfile(
            employee_id=EMPLOYEE, principal_ref="principal:IDENT-001",
            scope=Scope("GRP-001"), status=status,
            capability_evidence=(capability,), tool_evidence=(),
            competencies=(competency,), supported_locales=("en", "ar"),
            max_concurrent_tasks=2, last_evaluated_at=NOW, updated_at=NOW,
            model_profile_ref="model-profile:trade-agent-v1", version=version,
        )

    def seed_workforce(self):
        self.repository.add_group(Group("GRP-001", "Group One"))
        self.repository.add_company(Company("CO-001", "GRP-001", "Company One", "active"))
        self.repository.add_business(Business("BUS-001", "GRP-001", "CO-001", "Business One", "active"))
        self.repository.add_department(Department("DEP-001", "Trade"))
        self.repository.add_employee(Employee(EMPLOYEE, "Agent One", "virtual"))
        self.repository.add_role(JobRole("ROLE-001", "Trade Analyst", "DEP-001"))
        self.repository.add_assignment(Assignment(
            "ASN-001", EMPLOYEE, "ROLE-001",
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            AssignmentStatus.ACCEPTED,
        ))
        self.repository.add_identity(PrincipalIdentity(
            "IDENT-001", EMPLOYEE, "virtual_agent", IdentityStatus.ACTIVE,
        ))

    def seed_permission(self):
        self.repository.add_permission_definition(PermissionDefinition(
            PERMISSION, "Read TIA request", False, PermissionStatus.ACTIVE, OWNER,
        ))
        self.repository.add_role_permission(RolePermissionGrant(
            "RPM-001", "ROLE-001", PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            OWNER, True,
        ))
        self.repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-001", EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            OWNER, True,
        ))





    def _workload_application_for_subject(self, subject):
        issuer = "https://workload.example"
        audience = "tia-workload"

        class VerifiedCredential:
            def verify(inner_self, credential):
                now = int(time.time())
                return VerifiedIdentityClaims(
                    issuer=issuer,
                    subject=subject,
                    audience=audience,
                    issued_at=now - 1,
                    expires_at=now + 300,
                    credential_id=f"credential:{credential}",
                )

        return FoundationApplication(
            self.repository,
            workload_credential_verifier=VerifiedCredential(),
            workload_expected_issuer=issuer,
            workload_expected_audience=audience,
        ), issuer

    def test_workforce_repository_returns_exact_staged_append_receipt_inside_uow(self):
        self.seed_workforce()
        event = AuditEvent(
            event_id=f"staged-audit:{uuid4().hex}",
            actor_id=EMPLOYEE,
            action=PERMISSION,
            resource_type="business",
            resource_id="BUS-001",
            scope_key="business:BUS-001",
            outcome="allowed",
            reason="authorized",
            occurred_at=NOW,
            correlation_id=None,
        )
        with self.repository.transaction():
            direct_receipt = self.audit_store.append_audit_once(event)
            self.assertIs(direct_receipt.status, AuditAppendStatus.UNKNOWN)
            receipt = self.repository.append_audit_once_staged(event)
            self.assertIs(receipt.status, AuditAppendStatus.STAGED)
            self.assertEqual(receipt.schema, "tia.foundation.audit-append.v1")
            self.assertEqual(receipt.event_id, event.event_id)
            self.assertEqual(receipt.content_sha256, audit_event_content_sha256(event))
            self.assertEqual(receipt.result_code, "STAGED_IN_CALLER_UNIT_OF_WORK")
            self.assertTrue(receipt.transaction_ref)
            self.assertIs(
                self.repository.lookup_audit_event(event).status,
                AuditEventLookupStatus.FOUND_EXACT,
            )
        self.assertIs(
            self.repository.lookup_audit_event(event).status,
            AuditEventLookupStatus.FOUND_EXACT,
        )

    def test_allowed_scoped_authorization_stages_audit_in_same_workforce_uow(self):
        self.seed_workforce()
        self.seed_permission()
        self.repository.add_grant(PermissionGrant(
            "GRANT-UOW", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True,
        ))
        controller = AccessController(self.repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.repository.transaction():
            controller.require(EMPLOYEE, PERMISSION, "BUS-001", allow_staged=True)
            controller.require_scope(EMPLOYEE, PERMISSION, scope, allow_staged=True)
            self.repository.add_department(Department("DEP-STAGED", "Staged Operation"))
            staged = [
                event for event in self.repository.list_audit_events()
                if event.action == PERMISSION and event.outcome == "allowed"
            ]
            self.assertEqual(len(staged), 2)

        committed = [
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
        ]
        self.assertEqual(len(committed), 2)
        self.assertIsNotNone(self.repository.get_department("DEP-STAGED"))

    def test_allowed_scoped_authorization_and_audit_roll_back_together(self):
        self.seed_workforce()
        self.seed_permission()
        self.repository.add_grant(PermissionGrant(
            "GRANT-UOW-ROLLBACK", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True,
        ))
        controller = AccessController(self.repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaisesRegex(RuntimeError, "force UoW rollback"):
            with self.repository.transaction():
                controller.require(EMPLOYEE, PERMISSION, "BUS-001", allow_staged=True)
                controller.require_scope(EMPLOYEE, PERMISSION, scope, allow_staged=True)
                self.repository.add_department(Department("DEP-ROLLBACK", "Rollback Operation"))
                raise RuntimeError("force UoW rollback")

        committed = [
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
        ]
        self.assertEqual(committed, [])
        self.assertIsNone(self.repository.get_department("DEP-ROLLBACK"))

    def test_allowed_scoped_authorization_requires_explicit_staged_opt_in(self):
        self.seed_workforce()
        self.seed_permission()
        self.repository.add_grant(PermissionGrant(
            "GRANT-UOW-DEFAULT", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True,
        ))
        controller = AccessController(self.repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AuditAppendNotConfirmedError):
            with self.repository.transaction():
                controller.require(EMPLOYEE, PERMISSION, "BUS-001")
        with self.assertRaises(AuditAppendNotConfirmedError):
            with self.repository.transaction():
                controller.require_scope(EMPLOYEE, PERMISSION, scope)

        allowed = [
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
        ]
        self.assertEqual(allowed, [])

    def test_denied_scoped_authorization_does_not_claim_staged_audit_durability(self):
        self.seed_workforce()
        self.seed_permission()
        controller = AccessController(self.repository, owner_id=OWNER)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AccessDeniedError):
            with self.repository.transaction():
                controller.require_scope("UNKNOWN-EMPLOYEE", PERMISSION, scope)

        denied = [
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "denied"
        ]
        self.assertEqual(denied, [])

    def test_access_permission_and_identity_services_use_postgres_query_ports(self):
        self.seed_workforce()
        controller = AccessController(self.repository, owner_id=OWNER)
        controller.create_permission_definition(
            permission_id=PERMISSION, description="Read TIA request",
            owner_reserved=False, actor_id=OWNER,
        )
        controller.transition_permission_definition(
            PERMISSION, target=PermissionStatus.ACTIVE, actor_id=OWNER,
        )
        controller.grant_role_permission(RolePermissionGrant(
            "RPM-READ-PORT", "ROLE-001", PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            OWNER, True,
        ))
        grant = PermissionGrant("GRANT-READ-PORT", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True)
        controller.grant_business_access(grant)
        # End the setup/grant transaction before the adapter-owned synchronous audit append.
        self.connection.commit()
        controller.require(EMPLOYEE, PERMISSION, "BUS-001")
        controller.revoke_business_access("GRANT-READ-PORT", OWNER)
        with self.assertRaises(AccessDeniedError):
            controller.require(EMPLOYEE, PERMISSION, "BUS-001")

        verifier = FoundationActiveWorkforceAssignmentVerifier(self.repository)
        requested_scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        self.assertTrue(verifier.has_active_assignment(
            EMPLOYEE, scope=requested_scope, allowed_role_ids=("ROLE-001",),
        ))
        controller.grant_business_access(PermissionGrant(
            "GRANT-IDENTITY-LIFECYCLE", EMPLOYEE, PERMISSION, "BUS-001", OWNER, True,
        ))
        lifecycle = IdentityLifecycleService(self.repository, owner_id=OWNER)
        lifecycle.transition(
            "IDENT-001", target=IdentityStatus.SUSPENDED,
            actor_id=OWNER, reason="Test suspension",
        )
        self.assertEqual(IdentityStatus.SUSPENDED, self.repository.get_identity("IDENT-001").status)
        self.assertFalse(verifier.has_active_assignment(
            EMPLOYEE, scope=requested_scope, allowed_role_ids=("ROLE-001",),
        ))
        self.assertFalse(any(
            item.active for item in self.repository.list_permission_grants(subject_id=EMPLOYEE)
        ))
        self.connection.commit()

    def test_approval_workflow_uses_postgres_request_rule_and_owner_reads(self):
        self.seed_workforce()
        controller = AccessController(self.repository, owner_id=OWNER)
        action = "finance.approve"
        controller.create_permission_definition(
            permission_id=action, description="Owner-controlled finance approval",
            owner_reserved=True, actor_id=OWNER,
        )
        controller.transition_permission_definition(
            action, target=PermissionStatus.ACTIVE, actor_id=OWNER,
        )
        controller.create_authority_rule(
            rule_id="RULE-FINANCE-READ-PORT", action=action,
            scope_key="business:BUS-001", approver_type="OWNER_ONLY",
            independent_review_required=True, actor_id=OWNER,
        )
        controller.transition_authority_rule(
            "RULE-FINANCE-READ-PORT", target=AuthorityRuleStatus.ACTIVE, actor_id=OWNER,
        )
        request = controller.create_approval_request(
            request_id="REQ-FINANCE-READ-PORT", action=action, business_id="BUS-001",
            requester_id=EMPLOYEE, preparer_id=EMPLOYEE,
        )
        submitted = controller.submit_approval_request(
            request.request_id, actor_id=EMPLOYEE,
        )
        self.assertEqual(ApprovalRequestStatus.SUBMITTED, submitted.status)
        self.repository.add_employee(Employee("EMP-OWNER-REVIEW", "Independent Reviewer", "human"))
        reviewed = controller.review_approval_request(
            request.request_id, reviewer_id="EMP-OWNER-REVIEW", approved=True,
        )
        self.assertEqual(ApprovalRequestStatus.REVIEWED, reviewed.status)
        approved = controller.decide_approval_request(
            request.request_id, approver_id=OWNER, approved=True,
            reason="Owner approved",
        )
        self.assertEqual(ApprovalRequestStatus.APPROVED, approved.status)
        self.assertEqual(ApprovalRequestStatus.APPROVED,
                         self.repository.get_approval_request(request.request_id).status)
        approvals = self.repository.list_approvals(scope_key="business:BUS-001")
        self.assertTrue(any(item.approval_id == f"approval:{request.request_id}" for item in approvals))
        self.connection.commit()



    def test_identity_binding_read_joins_caller_owned_transaction(self):
        with self.connection.transaction():
            self.binding_store.add(ExternalIdentityBinding(
                "https://workload.example", "joined-subject",
                "IDENT-JOINED", EMPLOYEE, True,
            ))
            binding = self.binding_store.get(
                "https://workload.example", "joined-subject",
            )
            self.assertIsNotNone(binding)
            self.assertEqual(2, self.connection.info.transaction_status)
        self.assertEqual(0, self.connection.info.transaction_status)

    def test_foundation_application_composes_postgres_identity_and_replay_participants(self):
        app = FoundationApplication(self.repository)
        self.assertIsInstance(app.identity_bindings, PostgreSQLIdentityBindingStore)
        self.assertIsInstance(app.sessions, PostgreSQLIdentitySessionStore)
        self.assertIsInstance(app.workload_replays, PostgreSQLWorkloadCredentialReplayStore)
        self.assertIs(app.identity_bindings, self.repository.identity_binding_store)
        self.assertIs(app.sessions, self.repository.identity_session_store)
        self.assertEqual(0, self.connection.info.transaction_status)

    def test_foundation_application_authenticates_authorizes_and_revokes_on_postgres(self):
        self.seed_workforce()
        self.seed_permission()
        issuer = "https://workload.example"
        audience = "tia-workload"
        subject = "virtual-agent-subject"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()

        class VerifiedCredential:
            def verify(self, credential):
                now = int(time.time())
                return VerifiedIdentityClaims(
                    issuer=issuer,
                    subject=subject,
                    audience=audience,
                    issued_at=now - 1,
                    expires_at=now + 300,
                    credential_id=f"credential:{credential}",
                )

        app = FoundationApplication(
            self.repository,
            workload_credential_verifier=VerifiedCredential(),
            workload_expected_issuer=issuer,
            workload_expected_audience=audience,
        )
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        context = app.authenticate_virtual_agent(
            "one-time-credential", role_id="ROLE-001", scope=scope,
        )
        self.assertEqual(EMPLOYEE, context.principal.employee_id)
        self.assertEqual("IDENT-001", context.principal.principal_id)
        self.assertIsNotNone(context.session_id)
        # Authentication owns the binding read and the session+audit commit.
        # It must return idle; callers must not need an undocumented commit.
        self.assertEqual(0, self.connection.info.transaction_status)
        with psycopg.connect(DSN) as observer:
            observer.execute(f'SET search_path TO "{self.schema}"')
            persisted_session = observer.execute(
                "SELECT session_id FROM identity_sessions WHERE session_id=%s",
                (context.session_id,),
            ).fetchone()
            persisted_auth_audit = observer.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.success'
                     AND resource_id=%s""",
                (context.principal.principal_id,),
            ).fetchone()[0]
            self.assertIsNotNone(persisted_session)
            self.assertEqual(1, persisted_auth_audit)

        # Trusted-context validation must own/close its read transaction when
        # called standalone, otherwise the following committed audit append
        # would be misclassified as an unconfirmed caller-owned transaction.
        self.assertEqual(EMPLOYEE, app._trusted_employee_id(context))
        self.assertEqual(0, self.connection.info.transaction_status)

        with self.connection.transaction():
            with self.assertRaises(AuditAppendNotConfirmedError):
                app.check_scope_access_as(context, permission=PERMISSION, scope=scope)

        # Standalone authorization must use the committed append path. Make
        # the staged-only adapter unavailable so any accidental allow_staged
        # opt-in fails this regression test.
        staged_append = self.repository.append_audit_once_staged
        self.repository.append_audit_once_staged = None
        try:
            app.check_scope_access_as(context, permission=PERMISSION, scope=scope)
        finally:
            self.repository.append_audit_once_staged = staged_append
        self.assertEqual(0, self.connection.info.transaction_status)
        allowed_events = [
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
        ]
        self.assertEqual(1, len(allowed_events))
        app.revoke_current_session_as(
            context, reason="postgres_workload_authorization_acceptance",
        )

        session = app.sessions.get(context.session_id)
        self.assertIsNotNone(session)
        self.assertFalse(session.active)
        actions = [event.action for event in self.repository.list_audit_events()]
        self.assertIn("identity.workload.authentication.success", actions)
        self.assertIn(PERMISSION, actions)
        self.assertIn("identity_session.revoke_self", actions)

        with self.assertRaises(AuthenticationError):
            app.resume_session(context.session_id)
        self.connection.commit()

    def test_workload_credential_validation_denial_audit_failures_preserve_replay_state(self):
        self.seed_workforce()
        self.connection.commit()
        issuer = "https://workload.example"
        audience = "tia-workload"

        class ScenarioVerifier:
            def verify(inner_self, credential):
                now = int(time.time())
                if credential == "verifier-error":
                    raise RuntimeError("synthetic verifier outage")
                if credential == "malformed-claims":
                    return object()
                claim_issuer = "https://untrusted.example" if credential == "wrong-issuer" else issuer
                claim_audience = "wrong-audience" if credential == "wrong-audience" else audience
                issued_at = now + 1 if credential == "future-issued-at" else now - 10
                if credential == "excessive-lifetime":
                    issued_at = now - 901
                expires_at = now - 1 if credential == "expired-credential" else now + 300
                not_before = now + 60 if credential == "future-not-before" else None
                subject = "replay-subject" if credential == "replay-credential" else f"subject:{credential}"
                credential_id = "" if credential == "missing-credential-id" else f"credential:{credential}"
                return VerifiedIdentityClaims(
                    issuer=claim_issuer,
                    subject=subject,
                    audience=claim_audience,
                    issued_at=issued_at,
                    expires_at=expires_at,
                    credential_id=credential_id,
                    not_before=not_before,
                )

        app = FoundationApplication(
            self.repository,
            workload_credential_verifier=ScenarioVerifier(),
            workload_expected_issuer=issuer,
            workload_expected_audience=audience,
        )
        now = int(time.time())
        # Pre-consume the replay identity. The later duplicate attempt must
        # fail validation without deleting or replacing this marker.
        self.assertTrue(app.workload_replays.consume(
            issuer, "replay-subject", "credential:replay-credential", now + 300,
        ))

        self.connection.execute(
            """CREATE FUNCTION reject_workload_validation_denial_audit()
               RETURNS trigger LANGUAGE plpgsql AS $workload_validation_denial$
               BEGIN
                   IF NEW.action = 'identity.workload.authentication.failure' THEN
                       RAISE EXCEPTION 'injected workload validation denial audit failure';
                   END IF;
                   RETURN NEW;
               END;
               $workload_validation_denial$"""
        )
        self.connection.execute(
            """CREATE TRIGGER reject_workload_validation_denial_audit
               BEFORE INSERT ON audit_events
               FOR EACH ROW EXECUTE FUNCTION reject_workload_validation_denial_audit()"""
        )
        self.connection.commit()

        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        for credential in (
            "verifier-error", "malformed-claims", "wrong-issuer", "wrong-audience",
            "expired-credential", "future-issued-at", "future-not-before",
            "excessive-lifetime", "missing-credential-id", "replay-credential", "",
        ):
            with self.subTest(credential=credential or "missing"):
                with self.assertRaises(psycopg.errors.RaiseException):
                    app.authenticate_virtual_agent(
                        credential, role_id="ROLE-001", scope=scope,
                    )
                self.assertEqual(0, self.connection.info.transaction_status)

        self.assertEqual(
            1,
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject='replay-subject'
                     AND credential_id='credential:replay-credential'""",
                (issuer,),
            ).fetchone()[0],
        )
        self.assertEqual(
            1,
            self.connection.execute("SELECT COUNT(*) FROM workload_credential_replays").fetchone()[0],
        )
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.failure'
                     AND outcome='denied'"""
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_workload_auth_rejects_unmapped_subject_and_persists_failure_audit(self):
        self.seed_workforce()
        self.connection.commit()
        app, issuer = self._workload_application_for_subject("unmapped-subject")
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AccessDeniedError):
            app.authenticate_virtual_agent(
                "unmapped-credential", role_id="ROLE-001", scope=scope,
            )

        events = self.repository.list_audit_events()
        self.assertTrue(any(
            event.action == "identity.workload.authentication.failure"
            and event.outcome == "denied" for event in events
        ))
        self.assertFalse(any(
            event.action == "identity.workload.authentication.success"
            for event in events
        ))
        replay_count = self.connection.execute(
            """SELECT COUNT(*) FROM workload_credential_replays
               WHERE issuer=%s AND subject=%s AND credential_id=%s""",
            (issuer, "unmapped-subject", "credential:unmapped-credential"),
        ).fetchone()[0]
        session_count = self.connection.execute(
            "SELECT COUNT(*) FROM identity_sessions"
        ).fetchone()[0]
        self.assertEqual(replay_count, 1)
        self.assertEqual(session_count, 0)
        self.connection.commit()

    def test_workload_denial_audit_commit_ack_loss_leaves_durable_denial_but_unknown_caller(self):
        self.seed_workforce()
        self.connection.commit()
        app, issuer = self._workload_application_for_subject("unmapped-commit-ack-loss-subject")
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        original_transaction = self.repository.transaction

        @contextmanager
        def commit_then_lose_denial_acknowledgement():
            with original_transaction():
                yield
            raise psycopg.OperationalError("injected denial-audit commit acknowledgement loss")

        # The replay marker commits in its independent adapter transaction.
        # The denial event then commits in the Foundation repository transaction,
        # but the caller loses that COMMIT acknowledgement before AccessDeniedError
        # can be returned. No session is created on this path.
        self.repository.transaction = commit_then_lose_denial_acknowledgement
        try:
            with self.assertRaises(psycopg.OperationalError):
                app.authenticate_virtual_agent(
                    "denial-commit-ack-loss-credential",
                    role_id="ROLE-001", scope=scope,
                )
        finally:
            self.repository.transaction = original_transaction

        self.assertEqual(0, self.connection.info.transaction_status)
        self.assertEqual(
            1,
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (
                    issuer, "unmapped-commit-ack-loss-subject",
                    "credential:denial-commit-ack-loss-credential",
                ),
            ).fetchone()[0],
        )
        denial_rows = self.connection.execute(
            """SELECT event_id, actor_id, resource_type, resource_id, scope_key, outcome
               FROM audit_events
               WHERE action='identity.workload.authentication.failure'"""
        ).fetchall()
        self.assertEqual(1, len(denial_rows))
        self.assertEqual("SYSTEM", denial_rows[0][1])
        self.assertEqual("workload_credential", denial_rows[0][2])
        self.assertEqual("credential_attempt", denial_rows[0][3])
        self.assertEqual("identity:workload", denial_rows[0][4])
        self.assertEqual("denied", denial_rows[0][5])
        self.assertTrue(denial_rows[0][0].startswith("audit:workload-authentication:failure:"))
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
        )
        self.connection.commit()

    def test_workload_principal_and_assignment_denial_commit_ack_loss_preserve_unknown_outcomes(self):
        self.seed_workforce()
        self.repository.add_employee(Employee("EMP-HUMAN-ACK", "Human Worker", "human"))
        self.repository.add_identity(PrincipalIdentity(
            "IDENT-HUMAN-ACK", "EMP-HUMAN-ACK", "virtual_agent", IdentityStatus.ACTIVE,
        ))
        issuer = "https://workload.example"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, "human-denial-ack-subject", "IDENT-HUMAN-ACK", "EMP-HUMAN-ACK", True,
        ))
        self.binding_store.add(ExternalIdentityBinding(
            issuer, "assignment-denial-ack-subject", "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()

        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        cases = (
            {
                "subject": "human-denial-ack-subject",
                "credential": "human-denial-ack-credential",
                "role_id": "ROLE-001",
                "action": "identity.workload.authentication.denied",
                "event_prefix": "audit:workload-authentication:principal-denied:",
                "actor_id": "SYSTEM",
                "resource_id": "IDENT-HUMAN-ACK",
                "scope_key": "employee:EMP-HUMAN-ACK",
            },
            {
                "subject": "assignment-denial-ack-subject",
                "credential": "assignment-denial-ack-credential",
                "role_id": "ROLE-NOT-ASSIGNED",
                "action": "identity.workload.assignment.denied",
                "event_prefix": "audit:workload-authentication:assignment-denied:",
                "actor_id": EMPLOYEE,
                "resource_id": "IDENT-001",
                "scope_key": "business:BUS-001",
            },
        )

        original_transaction = self.repository.transaction
        for case in cases:
            # End any read transaction left by the preceding case before composing
            # a new PostgreSQL-backed application (composition requires idle state).
            self.connection.rollback()
            app, _ = self._workload_application_for_subject(case["subject"])

            @contextmanager
            def commit_then_lose_denial_acknowledgement():
                with original_transaction():
                    yield
                raise psycopg.OperationalError(
                    "injected principal/assignment denial-audit commit acknowledgement loss"
                )

            self.repository.transaction = commit_then_lose_denial_acknowledgement
            try:
                with self.assertRaises(psycopg.OperationalError):
                    app.authenticate_virtual_agent(
                        case["credential"], role_id=case["role_id"], scope=scope,
                    )
            finally:
                self.repository.transaction = original_transaction

            self.assertEqual(0, self.connection.info.transaction_status)
            replay_count = self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (
                    issuer, case["subject"], f"credential:{case['credential']}",
                ),
            ).fetchone()[0]
            self.assertEqual(1, replay_count)

            denial_rows = self.connection.execute(
                """SELECT event_id, actor_id, resource_type, resource_id, scope_key, outcome
                   FROM audit_events WHERE action=%s""",
                (case["action"],),
            ).fetchall()
            self.assertEqual(1, len(denial_rows))
            self.assertTrue(denial_rows[0][0].startswith(case["event_prefix"]))
            self.assertEqual(case["actor_id"], denial_rows[0][1])
            self.assertEqual("workload_identity", denial_rows[0][2])
            self.assertEqual(case["resource_id"], denial_rows[0][3])
            self.assertEqual(case["scope_key"], denial_rows[0][4])
            self.assertEqual("denied", denial_rows[0][5])
            self.assertEqual(
                0, self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
            )

        self.connection.commit()

    def test_workload_auth_denial_audit_failure_preserves_replay_but_surfaces_sink_error(self):
        self.seed_workforce()
        self.connection.commit()
        app, issuer = self._workload_application_for_subject("unmapped-audit-failure-subject")
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        self.connection.execute(
            """CREATE FUNCTION reject_workload_denial_audit()
               RETURNS trigger LANGUAGE plpgsql AS $workload_denial_audit$
               BEGIN
                   IF NEW.action = 'identity.workload.authentication.failure' THEN
                       RAISE EXCEPTION 'injected workload denial audit failure';
                   END IF;
                   RETURN NEW;
               END;
               $workload_denial_audit$"""
        )
        self.connection.execute(
            """CREATE TRIGGER reject_workload_denial_audit
               BEFORE INSERT ON audit_events
               FOR EACH ROW EXECUTE FUNCTION reject_workload_denial_audit()"""
        )
        self.connection.commit()

        # The replay marker is consumed before workforce resolution. The
        # subsequent denial-audit append fails, so the sink exception escapes
        # instead of the intended AccessDeniedError; the audit transaction rolls
        # back, but the independently committed replay marker remains.
        with self.assertRaises(psycopg.errors.RaiseException):
            app.authenticate_virtual_agent(
                "denial-audit-failure-credential",
                role_id="ROLE-001", scope=scope,
            )

        self.assertEqual(0, self.connection.info.transaction_status)
        self.assertEqual(
            1,
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (
                    issuer, "unmapped-audit-failure-subject",
                    "credential:denial-audit-failure-credential",
                ),
            ).fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.failure'
                     AND outcome='denied'"""
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_workload_auth_rejects_inactive_binding_and_persists_failure_audit(self):
        self.seed_workforce()
        issuer = "https://workload.example"
        subject = "inactive-subject"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-INACTIVE", EMPLOYEE, False,
        ))
        self.connection.commit()
        app, _ = self._workload_application_for_subject(subject)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AccessDeniedError):
            app.authenticate_virtual_agent(
                "inactive-credential", role_id="ROLE-001", scope=scope,
            )

        events = self.repository.list_audit_events()
        self.assertTrue(any(
            event.action == "identity.workload.authentication.failure"
            and event.outcome == "denied" for event in events
        ))
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (issuer, subject, "credential:inactive-credential"),
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

    def test_workload_principal_and_assignment_denial_audit_failures_preserve_replay(self):
        self.seed_workforce()
        self.repository.add_employee(Employee("EMP-HUMAN", "Human Worker", "human"))
        self.repository.add_identity(PrincipalIdentity(
            "IDENT-HUMAN", "EMP-HUMAN", "virtual_agent", IdentityStatus.ACTIVE,
        ))
        self.binding_store.add(ExternalIdentityBinding(
            "https://workload.example", "human-denied-subject", "IDENT-HUMAN",
            "EMP-HUMAN", True,
        ))
        self.binding_store.add(ExternalIdentityBinding(
            "https://workload.example", "assignment-denied-subject", "IDENT-001",
            EMPLOYEE, True,
        ))
        self.connection.commit()

        self.connection.execute(
            """CREATE FUNCTION reject_workload_principal_assignment_denial()
               RETURNS trigger LANGUAGE plpgsql AS $workload_denial_matrix$
               BEGIN
                   IF NEW.action IN (
                       'identity.workload.authentication.denied',
                       'identity.workload.assignment.denied'
                   ) THEN
                       RAISE EXCEPTION 'injected workload principal/assignment denial audit failure';
                   END IF;
                   RETURN NEW;
               END;
               $workload_denial_matrix$"""
        )
        self.connection.execute(
            """CREATE TRIGGER reject_workload_principal_assignment_denial
               BEFORE INSERT ON audit_events
               FOR EACH ROW EXECUTE FUNCTION reject_workload_principal_assignment_denial()"""
        )
        self.connection.commit()

        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        human_app, issuer = self._workload_application_for_subject("human-denied-subject")
        with self.assertRaises(psycopg.errors.RaiseException):
            human_app.authenticate_virtual_agent(
                "principal-denial-audit-failure",
                role_id="ROLE-001", scope=scope,
            )
        self.assertEqual(0, self.connection.info.transaction_status)

        assignment_app, _ = self._workload_application_for_subject("assignment-denied-subject")
        with self.assertRaises(psycopg.errors.RaiseException):
            assignment_app.authenticate_virtual_agent(
                "assignment-denial-audit-failure",
                role_id="ROLE-NOT-ASSIGNED", scope=scope,
            )
        self.assertEqual(0, self.connection.info.transaction_status)

        replay_rows = self.connection.execute(
            """SELECT subject, credential_id FROM workload_credential_replays
               WHERE issuer=%s AND subject IN (%s, %s)
               ORDER BY subject""",
            (
                issuer, "human-denied-subject", "assignment-denied-subject",
            ),
        ).fetchall()
        self.assertEqual(
            [
                ("assignment-denied-subject", "credential:assignment-denial-audit-failure"),
                ("human-denied-subject", "credential:principal-denial-audit-failure"),
            ],
            replay_rows,
        )
        self.assertEqual(
            0, self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
        )
        self.assertEqual(
            0,
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action IN (
                       'identity.workload.authentication.denied',
                       'identity.workload.assignment.denied'
                   ) AND outcome='denied'"""
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_workload_auth_rejects_role_scope_assignment_mismatch_and_audits_denial(self):
        self.seed_workforce()
        issuer = "https://workload.example"
        subject = "assigned-agent"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()
        app, _ = self._workload_application_for_subject(subject)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AccessDeniedError):
            app.authenticate_virtual_agent(
                "wrong-role-credential", role_id="ROLE-NOT-ASSIGNED", scope=scope,
            )

        events = self.repository.list_audit_events()
        self.assertTrue(any(
            event.action == "identity.workload.assignment.denied"
            and event.outcome == "denied" for event in events
        ))
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (issuer, subject, "credential:wrong-role-credential"),
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

    def test_workload_auth_rejects_human_workforce_binding_and_audits_denial(self):
        self.seed_workforce()
        issuer = "https://workload.example"
        subject = "human-subject"
        self.repository.add_employee(Employee("EMP-HUMAN", "Human Worker", "human"))
        self.repository.add_identity(PrincipalIdentity(
            "IDENT-HUMAN", "EMP-HUMAN", "virtual_agent", IdentityStatus.ACTIVE,
        ))
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-HUMAN", "EMP-HUMAN", True,
        ))
        self.connection.commit()
        app, _ = self._workload_application_for_subject(subject)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(AccessDeniedError):
            app.authenticate_virtual_agent(
                "human-credential", role_id="ROLE-001", scope=scope,
            )

        events = self.repository.list_audit_events()
        self.assertTrue(any(
            event.action == "identity.workload.authentication.denied"
            and event.outcome == "denied" for event in events
        ))
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (issuer, subject, "credential:human-credential"),
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

    def test_workload_auth_commit_ack_loss_leaves_caller_outcome_unknown_without_blind_replay(self):
        self.seed_workforce()
        issuer = "https://workload.example"
        subject = "commit-ack-loss-subject"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()
        app, _ = self._workload_application_for_subject(subject)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        original_transaction = self.repository.transaction

        @contextmanager
        def commit_then_lose_acknowledgement():
            with self.connection.transaction():
                yield
            raise psycopg.OperationalError("injected lost commit acknowledgement")

        # Characterize the current boundary: the database commits session+audit,
        # but the application call receives an exception before returning context.
        self.repository.transaction = commit_then_lose_acknowledgement
        try:
            with self.assertRaises(psycopg.OperationalError):
                app.authenticate_virtual_agent(
                    "commit-ack-loss-credential", role_id="ROLE-001", scope=scope,
                )
        finally:
            self.repository.transaction = original_transaction

        self.assertEqual(self.connection.info.transaction_status, 0)
        committed_session = self.connection.execute(
            """SELECT session_id FROM identity_sessions
               WHERE issuer=%s AND subject=%s AND employee_id=%s""",
            (issuer, subject, EMPLOYEE),
        ).fetchone()
        self.assertIsNotNone(committed_session)
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.success'
                     AND resource_id='IDENT-001'"""
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (issuer, subject, "credential:commit-ack-loss-credential"),
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

        # A blind retry is rejected by the already-committed replay marker; it
        # does not create a replacement session or repeat the success audit.
        with self.assertRaises(AccessDeniedError):
            app.authenticate_virtual_agent(
                "commit-ack-loss-credential", role_id="ROLE-001", scope=scope,
            )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM identity_sessions
                   WHERE issuer=%s AND subject=%s AND employee_id=%s""",
                (issuer, subject, EMPLOYEE),
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.success'
                     AND resource_id='IDENT-001'"""
            ).fetchone()[0],
            1,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.failure'
                     AND outcome='denied'"""
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

    def test_workload_success_audit_failure_rolls_back_session_but_keeps_replay_marker(self):
        self.seed_workforce()
        issuer = "https://workload.example"
        subject = "audit-failure-subject"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()
        self.connection.execute(
            """CREATE FUNCTION reject_workload_success_audit()
               RETURNS trigger LANGUAGE plpgsql AS $workload_audit$
               BEGIN
                   IF NEW.action='identity.workload.authentication.success' THEN
                       RAISE EXCEPTION 'injected workload success audit failure';
                   END IF;
                   RETURN NEW;
               END;
               $workload_audit$"""
        )
        self.connection.execute(
            """CREATE TRIGGER reject_workload_success_audit
               BEFORE INSERT ON audit_events
               FOR EACH ROW EXECUTE FUNCTION reject_workload_success_audit()"""
        )
        self.connection.commit()
        app, _ = self._workload_application_for_subject(subject)
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")

        with self.assertRaises(psycopg.errors.RaiseException):
            app.authenticate_virtual_agent(
                "audit-failure-credential", role_id="ROLE-001", scope=scope,
            )

        self.assertEqual(self.connection.info.transaction_status, 0)
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM identity_sessions").fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM audit_events
                   WHERE action='identity.workload.authentication.success'"""
            ).fetchone()[0],
            0,
        )
        self.assertEqual(
            self.connection.execute(
                """SELECT COUNT(*) FROM workload_credential_replays
                   WHERE issuer=%s AND subject=%s AND credential_id=%s""",
                (issuer, subject, "credential:audit-failure-credential"),
            ).fetchone()[0],
            1,
        )
        self.connection.commit()

    def test_foundation_application_rejects_postgres_composition_inside_caller_transaction(self):
        self.connection.execute("BEGIN")
        with self.assertRaises(ValueError):
            FoundationApplication(self.repository)
        self.connection.rollback()



    def test_tia_foundation_candidate_verifier_uses_postgres_read_ports(self):
        self.seed_workforce()
        content_store = InMemoryEvidenceContentStore()
        evidence = EvidenceRegistryService(self.repository, content_store)
        identity_evidence = evidence.register(
            evidence_id="EVD-CANDIDATE-IDENTITY", resource_type="employee",
            resource_id=EMPLOYEE, filename="identity.pdf",
            declared_media_type="application/pdf", content=b"synthetic identity evidence",
            uploaded_by=EMPLOYEE,
        )
        sod_evidence = evidence.register(
            evidence_id="EVD-CANDIDATE-SOD", resource_type="employee",
            resource_id=EMPLOYEE, filename="sod.json",
            declared_media_type="application/json", content=b"synthetic sod evidence",
            uploaded_by=EMPLOYEE,
        )
        evidence.verify_integrity(identity_evidence.evidence_id, actor_id=EMPLOYEE)
        evidence.verify_integrity(sod_evidence.evidence_id, actor_id=EMPLOYEE)
        self.connection.commit()

        class StaticSeparationOfDutiesVerifier:
            def verify(self, *, employee_id, role_id, scope):
                return SeparationOfDutiesResult(
                    clear=True, evidence_ref=sod_evidence.evidence_ref,
                    policy_ref="foundation-sod-policy://policy:sod:test-v1",
                )

        adapter = FoundationCandidateVerificationAdapter(
            repository=self.repository,
            separation_of_duties_verifier=StaticSeparationOfDutiesVerifier(),
            evidence_integrity_verifier=evidence.check_integrity,
        )
        result = adapter.verify(
            employee_id=EMPLOYEE, role_title="Trade Analyst",
            scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            evidence_ref=identity_evidence.evidence_ref,
        )
        self.assertTrue(result.identity_verified)
        self.assertTrue(result.active)
        self.assertTrue(result.role_assignment_active)
        self.assertEqual("Trade Analyst", result.assigned_role_title)
        self.assertEqual("ASN-001", result.role_assignment_ref)
        self.assertTrue(result.separation_of_duties_clear)
        self.assertEqual("foundation-sod-policy://policy:sod:test-v1", result.separation_of_duties_policy_ref)
        self.connection.commit()

    def test_registry_service_uses_postgres_read_ports_for_all_workforce_preconditions(self):
        registry = RegistryService(self.repository)
        registry.register_group(Group("GRP-READ", "Read Port Group"))
        registry.register_company(Company("CO-READ", "GRP-READ", "Read Port Company", "active"))
        registry.register_business(Business("BUS-READ", "GRP-READ", "CO-READ", "Read Port Business", "active"))
        registry.register_legal_entity(LegalEntity(
            "LE-READ", "CO-READ", "Read Port Legal Entity", "Egypt", "D03-REG-READ",
        ))
        registry.register_department(Department("DEP-READ", "Read Port Department"))
        registry.register_employee(Employee("EMP-READ-MGR", "Read Port Manager", "human"))
        registry.register_employee(Employee("EMP-READ-REPORT", "Read Port Report", "virtual"))
        registry.register_role(JobRole("ROLE-READ", "Read Port Analyst", "DEP-READ"))
        registry.register_assignment(Assignment(
            "ASN-READ", "EMP-READ-REPORT", "ROLE-READ",
            Scope("GRP-READ", "CO-READ", "BUS-READ"), AssignmentStatus.ACCEPTED,
        ))
        registry.register_identity(PrincipalIdentity(
            "IDENT-READ", "EMP-READ-REPORT", "virtual_agent", IdentityStatus.ACTIVE,
        ))
        registry.register_reporting_relationship(ReportingRelationship(
            "REL-READ", "EMP-READ-MGR", "EMP-READ-REPORT", "GRP-READ",
        ))
        self.connection.commit()

        self.assertEqual("Read Port Legal Entity", self.repository.get_legal_entity("LE-READ").registered_name)
        self.assertEqual("Read Port Department", self.repository.get_department("DEP-READ").name)
        self.assertEqual("Read Port Analyst", self.repository.get_role("ROLE-READ").title)
        self.assertEqual("ASN-READ", self.repository.get_assignment("ASN-READ").assignment_id)
        self.assertEqual("IDENT-READ", self.repository.get_identity("IDENT-READ").identity_id)
        self.assertEqual(("IDENT-READ",), tuple(
            item.identity_id for item in self.repository.list_identities(employee_id="EMP-READ-REPORT")
        ))

    def test_workforce_and_authorization_write_methods_round_trip(self):
        self.seed_workforce()
        self.seed_permission()
        self.connection.commit()

        self.assertEqual("Group One", self.repository.get_group("GRP-001").name)
        self.assertEqual("Company One", self.repository.get_company("CO-001").name)
        self.assertEqual("Business One", self.repository.get_business("BUS-001").name)
        self.assertEqual("Agent One", self.repository.get_employee(EMPLOYEE).name)
        self.assertEqual(PERMISSION, self.repository.get_permission_definition(PERMISSION).permission_id)
        self.assertTrue(self.repository.get_scoped_grant("SGR-001").active)
        self.assertEqual("principal:IDENT-001", self.workforce_port.resolve_principal_ref(EMPLOYEE))
        self.assertTrue(self.workforce_port.has_active_assignment(
            EMPLOYEE, scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))
        controller = AccessController(self.repository, owner_id=OWNER)
        controller.require_scope(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.connection.commit()

    def test_duplicate_and_missing_parent_writes_map_to_domain_errors(self):
        self.repository.add_group(Group("GRP-001", "Group One"))
        with self.assertRaises(DuplicateRecordError):
            with self.connection.transaction():
                self.repository.add_group(Group("GRP-001", "Duplicate"))
        self.connection.commit()

        with self.assertRaises(RecordNotFoundError):
            with self.connection.transaction():
                self.repository.add_company(Company("CO-001", "GRP-MISSING", "Company", "active"))
        self.connection.rollback()

        with self.assertRaises(RecordNotFoundError):
            with self.connection.transaction():
                self.repository.add_employee(Employee(EMPLOYEE, "Agent One", "virtual"))
                self.repository.add_role(JobRole("ROLE-001", "Trade Analyst", None))
                self.repository.add_assignment(Assignment(
                    "ASN-ORPHAN", EMPLOYEE, "ROLE-001",
                    Scope("GRP-MISSING", company_id="CO-MISSING", business_id="BUS-MISSING"),
                    AssignmentStatus.ACCEPTED,
                ))
        self.connection.rollback()

    def test_owner_approval_write_is_exactly_scoped(self):
        self.seed_workforce()
        self.repository.add_permission_definition(PermissionDefinition(
            "group.finance.approve", "Finance approval", True, PermissionStatus.ACTIVE, OWNER,
        ))
        self.repository.add_role_permission(RolePermissionGrant(
            "RPM-FIN", "ROLE-001", "group.finance.approve",
            Scope("GRP-001"), OWNER, True,
        ))
        self.repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-FIN", EMPLOYEE, "group.finance.approve",
            Scope("GRP-001"), OWNER, True,
        ))
        self.repository.add_assignment(Assignment(
            "ASN-GROUP", EMPLOYEE, "ROLE-001", Scope("GRP-001"), AssignmentStatus.ACCEPTED,
        ))
        self.connection.commit()
        controller = AccessController(self.repository, owner_id=OWNER)
        with self.assertRaises(AccessDeniedError):
            controller.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))

        self.repository.add_approval(ApprovalRecord(
            "APR-FIN", "group.finance.approve", "group:GRP-001", OWNER, True,
            preparer_id="EMP-PREPARER", reviewer_id="EMP-REVIEWER",
        ))
        self.connection.commit()
        controller.require_scope(EMPLOYEE, "group.finance.approve", Scope("GRP-001"))
        self.connection.commit()

    def test_company_and_business_approval_records_use_their_canonical_tables(self):
        self.seed_workforce()
        self.repository.add_approval(ApprovalRecord(
            "APR-CO", "company.finance.approve", "company:CO-001", OWNER, True,
        ))
        self.repository.add_approval(ApprovalRecord(
            "APR-BUS", "business.finance.approve", "business:BUS-001", OWNER, True,
        ))
        self.connection.commit()
        company_snapshot = self.repository.get_scope_authorization_snapshot(
            EMPLOYEE, "company.finance.approve",
            Scope("GRP-001", company_id="CO-001"), owner_id=OWNER,
        )
        business_snapshot = self.repository.get_scope_authorization_snapshot(
            EMPLOYEE, "business.finance.approve",
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"), owner_id=OWNER,
        )
        self.assertTrue(company_snapshot.owner_approval_exists)
        self.assertTrue(business_snapshot.owner_approval_exists)
        self.connection.commit()

    def test_scoped_grant_and_audit_rollback_together_on_append_then_error(self):
        self.seed_workforce()
        self.repository.add_permission_definition(PermissionDefinition(
            PERMISSION, "Read TIA request", False, PermissionStatus.ACTIVE, OWNER,
        ))
        self.connection.commit()
        controller = AccessController(self.repository, owner_id=OWNER)
        original = self.repository.append_audit

        def append_then_fail(event):
            original(event)
            raise RuntimeError("simulated acknowledgement loss after append")

        self.repository.append_audit = append_then_fail
        with self.assertRaises(RuntimeError):
            controller.grant_scoped_permission(
                grant_id="SGR-NEW", subject_id=EMPLOYEE, permission=PERMISSION,
                scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
                approved_by=OWNER,
            )
        self.repository.append_audit = original
        self.connection.commit()
        self.assertIsNone(self.repository.get_scoped_grant("SGR-NEW"))
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE action='permission.grant'"
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_scoped_revoke_and_audit_rollback_together_on_append_failure(self):
        self.seed_workforce()
        self.seed_permission()
        self.connection.commit()
        controller = AccessController(self.repository, owner_id=OWNER)
        original = self.repository.append_audit

        def fail(event):
            raise RuntimeError("audit append unavailable")

        self.repository.append_audit = fail
        with self.assertRaises(RuntimeError):
            controller.revoke_scoped_permission("SGR-001", revoked_by=OWNER)
        self.repository.append_audit = original
        self.connection.commit()
        self.assertTrue(self.repository.get_scoped_grant("SGR-001").active)
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE action='permission.revoke'"
            ).fetchone()[0],
        )
        self.connection.commit()

    def test_identity_session_workforce_capability_uow_and_separate_typed_authorization_audit(self):
        uow = PostgresRepositoryUnitOfWorkFactory(
            self.connection,
            repositories={
                "foundation_workforce_repository": self.repository,
                "foundation_authorization": self.repository.authorization_store,
                "identity_binding": self.binding_store,
                "identity_session": self.session_store,
                "agent_capability": self.capability_store,
                "foundation_audit": self.audit_store,
                "tia_workforce_port": self.workforce_port,
            },
        )
        profile = self.capability_profile()
        session = IdentitySession(
            "SESSION-001", "PRINCIPAL-001", EMPLOYEE, "issuer", "subject",
            NOW, 1900000000, csrf_token_digest="csrf-digest",
        )
        with uow.transaction() as committed:
            self.seed_workforce()
            self.seed_permission()
            self.binding_store.add(ExternalIdentityBinding(
                "issuer", "subject", "PRINCIPAL-001", EMPLOYEE, True,
            ))
            self.session_store.create(session)
            self.capability_store.create(profile)
            self.audit_store.append_audit(AuditEvent(
                "foundation-workforce-created", OWNER, "foundation.workforce.create",
                "employee", EMPLOYEE, "group:GRP-001", "allowed", "", NOW, "corr-uow-1",
            ))
        self.assertEqual("COMMITTED", committed.outcome.value)
        # Synchronous authorization owns its append transaction and must run outside this UoW.
        AccessController(self.repository, owner_id=OWNER).require_scope(
            EMPLOYEE, PERMISSION,
            Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
        )
        self.assertEqual("PRINCIPAL-001", self.binding_store.get("issuer", "subject").principal_id)
        self.assertTrue(self.session_store.get("SESSION-001").active)
        self.assertEqual(1, self.capability_store.get(EMPLOYEE).version)
        self.assertTrue(self.workforce_port.has_active_assignment(
            EMPLOYEE, scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-001"),
            allowed_role_ids=("ROLE-001",),
        ))
        self.connection.commit()

        with self.assertRaises(RuntimeError):
            with uow.transaction() as rolled_back:
                self.binding_store.set_active("issuer", "subject", False)
                self.session_store.revoke("SESSION-001", reason="test rollback")
                self.repository.update_identity(PrincipalIdentity(
                    "IDENT-001", EMPLOYEE, "virtual_agent", IdentityStatus.SUSPENDED,
                ))
                updated = replace(profile, version=2, updated_at="2026-12-11T13:00:00+00:00")
                self.capability_store.save(updated, expected_version=1)
                self.audit_store.append_audit(AuditEvent(
                    "foundation-workforce-rollback", OWNER, "foundation.workforce.rollback",
                    "employee", EMPLOYEE, "group:GRP-001", "allowed", "",
                    "2026-12-11T13:00:00+00:00", "corr-uow-2",
                ))
                raise RuntimeError("force cross-participant rollback")
        self.assertEqual("ROLLED_BACK", rolled_back.outcome.value)
        self.assertTrue(self.binding_store.get("issuer", "subject").active)
        self.assertTrue(self.session_store.get("SESSION-001").active)
        self.assertEqual(1, self.capability_store.get(EMPLOYEE).version)
        self.assertEqual(IdentityStatus.ACTIVE, self.workforce_port.get_worker_directory_record(EMPLOYEE).identities[0].status)
        self.assertEqual(
            0, self.connection.execute(
                "SELECT COUNT(*) FROM audit_events WHERE event_id='foundation-workforce-rollback'"
            ).fetchone()[0],
        )
        self.connection.commit()


    def _compose_postgres_tia_request_application(self):
        self.seed_workforce()
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        permission = "tia.request.create"
        self.repository.add_permission_definition(PermissionDefinition(
            permission, "Create TIA trade requests", False, PermissionStatus.ACTIVE, OWNER,
        ))
        self.repository.add_role_permission(RolePermissionGrant(
            "RPM-TIA-CREATE", "ROLE-001", permission, scope, OWNER, True,
        ))
        self.repository.add_scoped_grant(ScopedPermissionGrant(
            "SGR-TIA-CREATE", EMPLOYEE, permission, scope, OWNER, True,
        ))
        for statement in TRADE_REQUEST_POSTGRES_MIGRATIONS[0].statements:
            self.connection.execute(statement)
        issuer = "https://tia-workload.example"
        audience = "tia-postgres-integration"
        subject = "tia-agent-subject"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()

        class VerifiedCredential:
            def verify(inner_self, credential):
                now = int(time.time())
                return VerifiedIdentityClaims(
                    issuer=issuer, subject=subject, audience=audience,
                    issued_at=now - 1, expires_at=now + 300,
                    credential_id=f"credential:{credential}",
                )

        foundation = FoundationApplication(
            self.repository,
            workload_credential_verifier=VerifiedCredential(),
            workload_expected_issuer=issuer,
            workload_expected_audience=audience,
        )
        context = foundation.authenticate_virtual_agent(
            "tia-create-request-credential", role_id="ROLE-001", scope=scope,
        )
        self.connection.commit()
        requests = PostgreSQLTradeRequestRepository(self.connection)
        tia = TIAApplication(
            foundation, trade_requests=requests, counterparties=None,
            evidence=None, discovery=None, verification=None,
            website_inspection=None,
        )
        request = sample_request(
            request_id=f"REQ-TIA-UOW-{uuid4().hex}",
            scope=scope,
        )
        return tia, context, requests, request

    def test_tia_protected_scope_authorization_rejects_standalone_call(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        with self.assertRaises(AuditAppendNotConfirmedError):
            tia.foundation.check_scope_access_for_protected_operation_as(
                context, permission=PERMISSION, scope=request.scope,
            )
        self.assertEqual(0, self.connection.info.transaction_status)
        self.assertEqual((), tuple(event for event in self.repository.list_audit_events() if event.action == "tia.request.create"))

    def test_tia_request_write_and_foundation_action_audit_share_exact_postgres_uow(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        created = tia.create_trade_request_as(context, request)
        self.assertEqual(0, self.connection.info.transaction_status)
        self.assertEqual(EMPLOYEE, created.created_by)
        self.assertEqual(created, requests.get(created.request_id))
        events = self.repository.list_audit_events(
            resource_type="trade_request", resource_id=created.request_id,
        )
        self.assertEqual(1, len(events))
        self.assertEqual("tia.request.create", events[0].action)
        self.assertEqual(EMPLOYEE, events[0].actor_id)
        self.assertEqual("business:BUS-001", events[0].scope_key)
        authorization_events = tuple(
            event for event in self.repository.list_audit_events()
            if event.action == "tia.request.create" and event.outcome == "allowed"
            and event.resource_type == "business" and event.resource_id == "BUS-001"
        )
        self.assertEqual(1, len(authorization_events))
        self.assertEqual("scope-authz-allowed", authorization_events[0].event_id.split(":")[0])
        self.connection.commit()

    def test_tia_request_idempotent_create_recovers_after_lost_commit_ack(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        idempotency_key = "tia-postgres-create-ack-001"
        self.connection.commit()
        expected_request_id = _tia_idempotent_request_id(
            context.principal.employee_id, request.scope, idempotency_key,
        )
        self.assertIsNone(self.connection.execute(
            "SELECT request_id FROM tia_trade_requests WHERE request_id = %s",
            (expected_request_id,),
        ).fetchone())
        self.connection.commit()
        original_transaction = tia.foundation.repository.transaction
        lost_commit_acknowledgement = False
        transaction_depth = 0

        @contextmanager
        def lose_one_commit_acknowledgement():
            nonlocal lost_commit_acknowledgement, transaction_depth
            is_outermost = transaction_depth == 0
            transaction_depth += 1
            try:
                with original_transaction():
                    yield
            finally:
                transaction_depth -= 1
            # Foundation calls transaction() recursively while authorizing. Only
            # inject after the outermost UoW has really committed, not a savepoint.
            if is_outermost and not lost_commit_acknowledgement:
                committed = self.connection.execute(
                    "SELECT request_id FROM tia_trade_requests WHERE request_id = %s",
                    (expected_request_id,),
                ).fetchone()
                self.connection.rollback()
                if committed is not None:
                    lost_commit_acknowledgement = True
                    raise OSError("simulated lost PostgreSQL commit acknowledgement")

        tia.foundation.repository.transaction = lose_one_commit_acknowledgement
        try:
            with self.assertRaisesRegex(OSError, "lost PostgreSQL commit acknowledgement"):
                tia.create_trade_request_idempotently_as(
                    context, request, idempotency_key=idempotency_key,
                )
        finally:
            tia.foundation.repository.transaction = original_transaction

        self.assertTrue(lost_commit_acknowledgement)
        self.assertEqual(0, self.connection.info.transaction_status)
        committed_rows = self.connection.execute(
            "SELECT request_id FROM tia_trade_requests WHERE business_id = %s",
            ("BUS-001",),
        ).fetchall()
        self.assertEqual(1, len(committed_rows))
        committed_request_id = committed_rows[0][0]
        self.connection.commit()

        replay = tia.create_trade_request_idempotently_as(
            context, request, idempotency_key=idempotency_key,
        )
        self.assertTrue(replay.idempotent_replay)
        self.assertEqual(committed_request_id, replay.request_id)
        self.assertIsNone(replay.request)
        self.assertEqual(0, self.connection.info.transaction_status)
        self.assertEqual(1, len(self.connection.execute(
            "SELECT request_id FROM tia_trade_requests WHERE business_id = %s",
            ("BUS-001",),
        ).fetchall()))

        action_events = self.repository.list_audit_events(
            resource_type="trade_request", resource_id=committed_request_id,
        )
        self.assertEqual(1, len(action_events))
        self.assertEqual("tia.request.create", action_events[0].action)

        with self.assertRaises(TIARequestIdempotencyConflict):
            tia.create_trade_request_idempotently_as(
                context, replace(request, title="Changed after lost acknowledgement"),
                idempotency_key=idempotency_key,
            )
        self.assertEqual(1, len(self.connection.execute(
            "SELECT request_id FROM tia_trade_requests WHERE business_id = %s",
            ("BUS-001",),
        ).fetchall()))
        action_events_after_conflict = self.repository.list_audit_events(
            resource_type="trade_request", resource_id=committed_request_id,
        )
        self.assertEqual(1, len(action_events_after_conflict))
        self.connection.commit()

    def test_tia_request_write_rolls_back_when_foundation_action_audit_fails(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        original_append = self.repository.append_audit

        def fail_audit(event):
            raise RuntimeError("simulated Foundation audit append failure")

        self.repository.append_audit = fail_audit
        try:
            with self.assertRaisesRegex(RuntimeError, "audit append failure"):
                tia.create_trade_request_as(context, request)
        finally:
            self.repository.append_audit = original_append

        with self.assertRaises(TradeRequestNotFound):
            requests.get(request.request_id)
        events = self.repository.list_audit_events(
            resource_type="trade_request", resource_id=request.request_id,
        )
        self.assertEqual((), events)
        authorization_events = tuple(
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
            and event.resource_type == "business" and event.resource_id == "BUS-001"
        )
        self.assertEqual((), authorization_events)
        self.connection.commit()

    def test_tia_request_write_rolls_back_staged_authorization_if_business_write_fails(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        original_create = requests.create

        def fail_business_write(record):
            raise RuntimeError("simulated TIA business write failure")

        requests.create = fail_business_write
        try:
            with self.assertRaisesRegex(RuntimeError, "business write failure"):
                tia.create_trade_request_as(context, request)
        finally:
            requests.create = original_create

        with self.assertRaises(TradeRequestNotFound):
            requests.get(request.request_id)
        authorization_events = tuple(
            event for event in self.repository.list_audit_events()
            if event.action == PERMISSION and event.outcome == "allowed"
            and event.resource_type == "business" and event.resource_id == "BUS-001"
        )
        business_events = self.repository.list_audit_events(
            resource_type="trade_request", resource_id=request.request_id,
        )
        self.assertEqual((), authorization_events)
        self.assertEqual((), business_events)
        self.connection.commit()

    def test_tia_request_write_denies_wrong_business_scope_before_persistence(self):
        tia, context, requests, request = self._compose_postgres_tia_request_application()
        wrong_scope_request = replace(
            request, scope=Scope("GRP-001", company_id="CO-001", business_id="BUS-OTHER"),
        )
        with self.assertRaises(TIAAuthorizationError):
            tia.create_trade_request_as(context, wrong_scope_request)
        with self.assertRaises(TradeRequestNotFound):
            requests.get(request.request_id)
        self.assertEqual(
            (), self.repository.list_audit_events(
                resource_type="trade_request", resource_id=request.request_id,
            ),
        )
        self.connection.commit()


    def test_full_tia_postgres_request_to_report_journey_uses_shared_foundation_connection(self):
        self.seed_workforce()
        scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
        permission_ids = (
            "tia.request.create",
            "tia.request.read",
            "tia.request.transition",
            "tia.discovery.run",
            "tia.counterparty.create",
            "tia.website.inspect",
            "tia.verification.record",
            "tia.rfq.create",
            "tia.rfq.submit",
            "tia.offer.receive",
            "tia.offer.read",
            "tia.analysis.run",
            "tia.risk.review",
            "tia.report.generate",
        )
        for index, permission in enumerate(permission_ids):
            self.repository.add_permission_definition(PermissionDefinition(
                permission, f"TIA journey permission {permission}", False,
                PermissionStatus.ACTIVE, OWNER,
            ))
            self.repository.add_role_permission(RolePermissionGrant(
                f"RPM-TIA-JOURNEY-{index}", "ROLE-001", permission,
                scope, OWNER, True,
            ))
            self.repository.add_scoped_grant(ScopedPermissionGrant(
                f"SGR-TIA-JOURNEY-{index}", EMPLOYEE, permission,
                scope, OWNER, True,
            ))
        self.repository.add_permission_definition(PermissionDefinition(
            "tia.rfq.dispatch", "Dispatch RFQ", True,
            PermissionStatus.ACTIVE, OWNER,
        ))
        self.repository.add_authority_rule(ApprovalAuthorityRule(
            "AR-TIA-RFQ-DISPATCH", "tia.rfq.dispatch",
            "business:BUS-001", "OWNER_ONLY", True,
            AuthorityRuleStatus.ACTIVE, OWNER,
        ))
        self.connection.commit()

        apply_tia_business_postgres_migrations(self.connection)

        issuer = "https://tia-postgres-journey.example"
        audience = "tia-postgres-journey"
        subject = "tia-journey-agent"
        self.binding_store.add(ExternalIdentityBinding(
            issuer, subject, "IDENT-001", EMPLOYEE, True,
        ))
        self.connection.commit()

        class VerifiedCredential:
            def verify(inner_self, credential):
                now = int(time.time())
                return VerifiedIdentityClaims(
                    issuer=issuer, subject=subject, audience=audience,
                    issued_at=now - 1, expires_at=now + 300,
                    credential_id=f"credential:{credential}",
                )

        foundation = FoundationApplication(
            self.repository,
            workload_credential_verifier=VerifiedCredential(),
            workload_expected_issuer=issuer,
            workload_expected_audience=audience,
        )
        context = foundation.authenticate_virtual_agent(
            "tia-postgres-journey-credential", role_id="ROLE-001", scope=scope,
        )
        self.connection.commit()

        # D03's canonical research records live on a separate disposable
        # PostgreSQL connection/schema. They are deliberately outside the
        # shared TIA/Foundation transaction and have independent lifecycle.
        d03_schema = "tia_d03_receipt_binding_" + uuid4().hex
        d03_connection = psycopg.connect(DSN)
        d03_connection.execute(f'CREATE SCHEMA "{d03_schema}"')
        d03_connection.execute(f'SET search_path TO "{d03_schema}"')
        d03_connection.commit()

        def cleanup_d03_postgres():
            try:
                d03_connection.rollback()
            finally:
                d03_connection.close()
                with psycopg.connect(DSN) as admin:
                    admin.execute(f'DROP SCHEMA IF EXISTS "{d03_schema}" CASCADE')

        self.addCleanup(cleanup_d03_postgres)
        d03_migrations = apply_research_postgres_migrations(d03_connection)
        self.assertEqual(1, d03_migrations.current_version)
        self.assertEqual((1,), d03_migrations.applied_versions)
        self.assertEqual(1, verify_research_postgres_migrations(d03_connection).current_version)
        d03_repository = PostgreSQLResearchRepository(d03_connection)
        self.assertIsNot(d03_connection, self.connection)
        d03_expected_scope = scope
        d03_audit_events = []

        class D03ContextVerifier:
            def verify(inner_self, candidate):
                return candidate

        class D03Authorizer:
            def require_scope(inner_self, employee_id, permission_ref, requested_scope):
                if (
                    employee_id != EMPLOYEE
                    or permission_ref not in {"permission:research.read", "permission:model_processing.transfer"}
                    and not permission_ref.startswith("permission:retrieval_grant.")
                    or requested_scope != scope
                ):
                    raise PermissionError("D03 retrieval-grant scope authorization denied")

        class D03QualifiedReviewer:
            def is_qualified_reviewer(inner_self, employee_id, *, review_type, scope):
                return (
                    employee_id == EMPLOYEE
                    and review_type == "source_retrieval_grant"
                    and scope == d03_expected_scope
                )

        class D03ApprovalVerifier:
            def verify_approved_request(inner_self, approval_ref, *, task_id, scope):
                return approval_ref == f"APR-{task_id}" and scope == d03_expected_scope

        class D03SourcePolicyVerifier:
            def verify_source_policy(
                inner_self, locator, *, source_id, source_version, scope,
                permitted_use, retrieval_mode, purpose, terms_ref, license_ref,
                access_policy_ref, robots_policy_ref, now,
            ):
                return SourcePolicyVerificationReceipt(
                    verification_ref="policy-verification:" + source_id + ":v" + str(source_version),
                    verifier_id="synthetic-d03-policy-verifier",
                    source_id=source_id, source_version=source_version, scope=scope,
                    source_locator=locator, permitted_use=permitted_use,
                    retrieval_mode=retrieval_mode, purpose=purpose,
                    terms_ref=terms_ref, license_ref=license_ref,
                    access_policy_ref=access_policy_ref, robots_policy_ref=robots_policy_ref,
                    terms_verification=PolicyVerification.VERIFIED,
                    license_verification=PolicyVerification.VERIFIED,
                    access_verification=PolicyVerification.VERIFIED,
                    robots_verification=PolicyVerification.VERIFIED,
                    terms_evidence_ref="evidence://terms",
                    license_evidence_ref="evidence://license",
                    access_evidence_ref="evidence://access",
                    robots_evidence_ref="evidence://robots",
                    verified_at=now, expires_at="2099-12-31T23:59:59Z",
                )

        class D03DocumentStorage:
            verifier_id = "synthetic-d03-document-storage-reader-v1"

            def __init__(inner_self):
                inner_self.objects = {}
                inner_self.on_read = None

            def read_evidence_object(inner_self, document_ref, *, scope):
                if scope != d03_expected_scope or document_ref not in inner_self.objects:
                    raise ValueError("exact synthetic D03 document and Business scope required")
                callback = inner_self.on_read
                inner_self.on_read = None
                if callback is not None:
                    callback()
                return inner_self.objects[document_ref]

        class D03ModelProcessingSourceAuthorizer:
            def authorize_model_processing_source(
                inner_self, candidate_context, *, source_id, source_version,
                scope, project_id, project_version, evidence_ids, evidence_versions,
                evidence_content_hashes, destination_class, correlation_id,
            ):
                if (
                    candidate_context is not context
                    or scope != d03_expected_scope
                    or source_id != "SRC-POSTGRES-TEST"
                    or source_version not in {3, 4, 5}
                    or project_id != "D03-PROJECT-PG-001"
                    or not evidence_ids
                    or len(evidence_versions) != len(evidence_ids)
                    or len(evidence_content_hashes) != len(evidence_ids)
                    or destination_class != UNPAID_EXTERNAL_MODEL_DESTINATION
                ):
                    raise PermissionError("synthetic exact-source transfer authorization denied")
                return ModelProcessingSourceAuthorization(
                    authorization_ref=(
                        "transfer:synthetic:" + source_id + ":" + ",".join(evidence_ids)
                        + ":source-version:" + str(source_version)
                    ),
                    authorizer_id="synthetic-d03-transfer-authorizer-v1",
                    source_id=source_id,
                    source_version=source_version,
                    scope=scope,
                    project_id=project_id,
                    project_version=project_version,
                    evidence_ids=evidence_ids,
                    evidence_versions=evidence_versions,
                    evidence_content_hashes=evidence_content_hashes,
                    purpose="model_processing",
                    destination_class=destination_class,
                    disposition=ProviderTransferDisposition.ALLOW,
                    policy_verification_ref=(
                        "policy-verification:" + source_id + ":v" + str(source_version)
                    ),
                    verified_evidence_refs=(
                        "evidence://terms", "evidence://license",
                        "evidence://access", "evidence://robots",
                    ),
                    issued_at=NOW,
                    expires_at="2027-01-01T00:00:00+00:00",
                )

        d03_document_storage = D03DocumentStorage()

        class D03AuditSink:
            def record_research_event(inner_self, **event):
                d03_audit_events.append(event)

        d03_service = ResearchIntelligenceApplicationService(
            context_verifier=D03ContextVerifier(),
            authorizer=D03Authorizer(),
            source_policy_verifier=D03SourcePolicyVerifier(),
            evidence_capture_verifier=object(),
            document_storage_verifier=d03_document_storage,
            qualified_reviewer=D03QualifiedReviewer(),
            finding_verifier=object(),
            report_verifier=object(),
            approval_verifier=D03ApprovalVerifier(),
            repository=d03_repository,
            audit_sink=D03AuditSink(),
            transaction_context=nullcontext,
            permission_refs={
                key: f"permission:{key}" for key in (
                    "source.create", "source.review", "source.approve",
                    "project.create", "project.activate", "evidence.capture",
                    "evidence.verify", "finding.create", "finding.review",
                    "report.create", "report.review", "report.approve", "research.read",
                )
            },
            clock=lambda: NOW,
            retrieval_grant_permission_refs={
                "create": "permission:retrieval_grant.create",
                "read": "permission:retrieval_grant.read",
                "revoke": "permission:retrieval_grant.revoke",
            },
            model_processing_transfer_permission_ref="permission:model_processing.transfer",
            model_processing_source_authorizer=D03ModelProcessingSourceAuthorizer(),
        )
        d03_source = ResearchSource(
            source_id="SRC-POSTGRES-TEST",
            scope=scope,
            name="Synthetic supplier website",
            source_type=ResearchSourceType.COMPANY_PRIMARY,
            trust_tier=ResearchTrustTier.TIER_2,
            source_locator="https://supplier.example",
            permitted_use="public research",
            terms_ref="terms-v1",
            license_ref="license-v1",
            access_policy_ref="access-v1",
            robots_policy_ref="robots-v1",
            retrieval_mode="automated_http_v1",
            rate_limit_per_minute=10,
            created_by=EMPLOYEE,
            created_at=NOW,
        )
        d03_repository.create("source", d03_source)
        d03_reviewed_source = replace(
            d03_source, status=ResearchStatus.REVIEWED,
            reviewed_by=EMPLOYEE, reviewed_at=NOW, version=2,
        )
        d03_repository.save("source", d03_reviewed_source, expected_version=1)
        d03_approved_source = replace(
            d03_reviewed_source, status=ResearchStatus.APPROVED,
            owner_approval_ref="APR-SRC-POSTGRES-TEST", version=3,
        )
        d03_repository.save("source", d03_approved_source, expected_version=2)
        d03_project_draft = ResearchProject(
            project_id="D03-PROJECT-PG-001",
            scope=scope,
            title="Synthetic TIA commercial evidence project",
            research_question="Does the synthetic carrier quote support the mapped freight input?",
            decision_context="Controlled integration conformance only",
            market="Synthetic freight",
            geography="Synthetic route",
            period_start="2026-01-01",
            period_end="2026-12-31",
            methodology="Deterministic synthetic fixture",
            source_ids=("SRC-POSTGRES-TEST",),
            created_by=EMPLOYEE,
            created_at=NOW,
        )
        d03_repository.create("project", d03_project_draft)
        d03_project = replace(
            d03_project_draft,
            status=ResearchStatus.ACTIVE,
            approval_ref="APR-D03-PROJECT-PG-001",
            version=2,
        )
        d03_repository.save("project", d03_project, expected_version=1)
        d03_freight_bytes = b"synthetic D03 freight evidence object bytes"
        d03_freight_document_ref = "object://d03/PG/FREIGHT-001"
        d03_document_storage.objects[d03_freight_document_ref] = d03_freight_bytes
        d03_evidence_draft = ResearchEvidence(
            evidence_id="D03-EVD-TIA-FREIGHT-001",
            project_id=d03_project.project_id,
            source_id="SRC-POSTGRES-TEST",
            scope=scope,
            source_url="https://carrier.example/quote-001",
            publisher="Synthetic carrier",
            title="Synthetic carrier freight quote",
            published_at=NOW,
            retrieved_at=NOW,
            document_ref=d03_freight_document_ref,
            content_hash=hashlib.sha256(d03_freight_bytes).hexdigest(),
            source_version="carrier-quote-revision-1",
            extraction_method="synthetic_fixture",
            prepared_by=EMPLOYEE,
        )
        d03_repository.create("evidence", d03_evidence_draft)
        d03_repository.save(
            "evidence",
            replace(
                d03_evidence_draft,
                status=ResearchEvidenceStatus.VERIFIED,
                verified_by="EMP-REVIEWER",
                verified_at=NOW,
                version=2,
            ),
            expected_version=1,
        )
        grant = SourceRetrievalAuthorizationGrant(
            grant_id="GRANT-POSTGRES-TEST", source_id="SRC-POSTGRES-TEST",
            source_version=3, scope=scope, origin="https://supplier.example",
            path_prefix="/", purpose="tia.website.inspect", permitted_use="public research",
            terms_verification=PolicyVerification.VERIFIED,
            license_verification=PolicyVerification.VERIFIED,
            access_verification=PolicyVerification.VERIFIED,
            robots_verification=PolicyVerification.VERIFIED,
            policy_verification_ref="policy-verification://synthetic",
            terms_ref="terms-v1", license_ref="license-v1",
            access_policy_ref="access-v1", robots_policy_ref="robots-v1",
            approval_ref="APR-GRANT-POSTGRES-TEST", approved_by=EMPLOYEE,
            approved_at=NOW, effective_at=NOW, expires_at="2099-12-31T23:59:59Z",
        )
        d03_service.create_source_retrieval_grant(
            context, grant, correlation_id="tia-postgres-journey-grant-create",
        )
        self.assertEqual(
            "research.source.retrieval_grant.created",
            d03_audit_events[-1]["action"],
        )

        project_links = PostgreSQLResearchProjectLinkRepository(self.connection)
        composition = build_postgres_tia_composition(
            self.connection,
            foundation_application=foundation,
            research_project_links=project_links,
            d03_research_application_service=d03_service,
        )
        tia = composition.tia_application

        self.assertEqual(
            "D03ResearchApplicationServiceAdapter",
            type(tia.research_read_port).__name__,
        )
        self.assertEqual(
            "TIAEvidenceD03ReceiptBindingReadService",
            type(tia.d03_receipt_binding_reader).__name__,
        )
        self.assertIs(tia.research_read_port._service, d03_service)

        def assert_connection_idle(label):
            self.assertEqual(
                0, self.connection.info.transaction_status,
                f"PostgreSQL connection must be idle {label}",
            )

        assert_connection_idle("after application composition")
        self.assertTrue(all(
            repository.connection is self.connection
            for repository in composition.repositories.values()
        ))

        class FakeDiscoveryAdapter:
            def discover(inner_self, request):
                return (
                    CandidateSeed(
                        "Acme Grain Trading LLC", "United Arab Emirates",
                        (CounterpartyRole.SUPPLIER,),
                        "https://registry.example/acme-grain-trading",
                        "test-provider", NOW, "https://supplier.example",
                    ),
                )

        class FakeWebsiteAdapter:
            def __init__(inner_self):
                inner_self.calls = 0

            def inspect_document(inner_self, document):
                inner_self.calls += 1
                return WebsiteInspectionContent(
                    page_title="Acme Grain Trading LLC",
                    inspected_at=NOW,
                    facts=(
                        ExtractedWebsiteFact(
                            "legal_identity", "Acme Grain Trading LLC",
                            EvidencePolarity.SUPPORTS, "company profile",
                        ),
                        ExtractedWebsiteFact(
                            "export_activity", "The public profile describes export activity.",
                            EvidencePolarity.NEUTRAL, "services page",
                        ),
                    ),
                )

        fetcher = PinnedWebsiteHTTPFetcher(
            resolver=lambda _: ("93.184.216.34",),
            automated_retrieval_enabled=True,
            activated_source_ids={"SRC-POSTGRES-TEST"},
            retrieval_limiter=InMemoryRetrievalReservationLimiter(),
        )
        fetcher._request_once = lambda url, ip, *, deadline: (
            200, {"content-type": "text/html"},
            b"<html><body>Acme Grain Trading LLC wheat supplier</body></html>",
        )
        tia.website_inspection = WebsiteInspectionService(
            composition.repositories["evidence"], fetcher=fetcher,
        )

        request = TradeRequest(
            request_id=f"REQ-TIA-PG-JOURNEY-{uuid4().hex}",
            scope=scope,
            title="Wheat import requirement",
            buyer_mode=BuyerMode.BUYER_FIRST,
            product=ProductRequirements(
                product_name="wheat",
                grade_or_intended_use="Milling wheat",
                other_requirements=("HS code 1001", "12.5 protein"),
            ),
            target_countries=("AE",),
            annual_quantity_tonnes=Decimal("5000"),
            trial_lot_min_tonnes=Decimal("500"),
            trial_lot_max_tonnes=Decimal("1000"),
            destination_ports=("Jebel Ali",),
            open_questions=("Confirm final shipment window",),
            selected_operational_modules=(
                OperationalModule.SHIPPING_FEASIBILITY,
                OperationalModule.LANDED_COST,
                OperationalModule.PROFITABILITY,
            ),
            created_by="UNTRUSTED-CALLER",
            created_at=NOW,
        )
        created = tia.create_trade_request_as(context, request)
        ready = tia.transition_trade_request_as(
            context, request_id=created.request_id, business_id="BUS-001",
            target=TradeRequestStatus.READY_FOR_DISCOVERY,
            expected_version=created.version, occurred_at=NOW,
        )
        assert_connection_idle("after first TradeRequest transition")
        discovering = tia.transition_trade_request_as(
            context, request_id=ready.request_id, business_id="BUS-001",
            target=TradeRequestStatus.IN_DISCOVERY,
            expected_version=ready.version, occurred_at=NOW,
        )
        assert_connection_idle("after second TradeRequest transition")
        discovery_result = tia.run_discovery_as(
            context, request_id=discovering.request_id,
            business_id="BUS-001", adapter=FakeDiscoveryAdapter(),
        )
        self.assertEqual(1, discovery_result.accepted_count)
        assert_connection_idle("after discovery ingestion")
        candidates = tia.list_discovery_candidates_as(
            context, request_id=request.request_id, business_id="BUS-001",
        )
        self.assertEqual(1, len(candidates))
        assert_connection_idle("after discovery candidate listing")
        candidate_id = candidates[0].candidate_id

        # Candidate promotion is one caller-owned UoW spanning Counterparty
        # creation, candidate status transition, and two Foundation audit events.
        expected_counterparty_id = "CP-" + candidate_id.removeprefix("DCR-")
        original_candidate_append = foundation.repository.append_audit

        def assert_candidate_promotion_rolled_back():
            with self.repository.transaction():
                unchanged = tia.discovery.repository.get_for_request(
                    candidate_id, request_id=request.request_id, business_id="BUS-001",
                )
                counterparties_after_failure = composition.repositories["counterparties"].list_for_business(
                    "BUS-001",
                )
                audit_after_failure = self.repository.list_audit_events()
            self.assertEqual("discovered", unchanged.status.value)
            self.assertFalse(any(
                item.counterparty_id == expected_counterparty_id
                for item in counterparties_after_failure
            ))
            return audit_after_failure

        def reject_counterparty_create_audit(event):
            if (
                event.action == "tia.counterparty.create"
                and event.resource_id == expected_counterparty_id
            ):
                raise RuntimeError("injected candidate counterparty audit failure")
            return original_candidate_append(event)

        foundation.repository.append_audit = reject_counterparty_create_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected candidate counterparty audit failure",
            ):
                tia.decide_discovery_candidate_as(
                    context, request_id=request.request_id, candidate_id=candidate_id,
                    business_id="BUS-001", decision="accept",
                )
        finally:
            foundation.repository.append_audit = original_candidate_append
        audit_after_first_failure = assert_candidate_promotion_rolled_back()
        assert_connection_idle("after first candidate-promotion audit rollback")

        appended_counterparty_events = []

        def reject_candidate_decision_audit(event):
            if (
                event.action == "tia.counterparty.create"
                and event.resource_id == expected_counterparty_id
            ):
                original_candidate_append(event)
                appended_counterparty_events.append(event)
                return
            if (
                event.action == "tia.discovery.run"
                and event.resource_type == "discovery_candidate"
                and event.resource_id == candidate_id
            ):
                raise RuntimeError("injected candidate decision audit failure")
            return original_candidate_append(event)

        foundation.repository.append_audit = reject_candidate_decision_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected candidate decision audit failure",
            ):
                tia.decide_discovery_candidate_as(
                    context, request_id=request.request_id, candidate_id=candidate_id,
                    business_id="BUS-001", decision="accept",
                )
        finally:
            foundation.repository.append_audit = original_candidate_append
        self.assertEqual(1, len(appended_counterparty_events))
        audit_after_second_failure = assert_candidate_promotion_rolled_back()
        persisted_audit_ids = {event.event_id for event in audit_after_second_failure}
        self.assertNotIn(
            appended_counterparty_events[0].event_id, persisted_audit_ids,
        )
        self.assertEqual(
            {
                event.event_id for event in audit_after_first_failure
                if event.action in {"tia.counterparty.create", "tia.discovery.run"}
                and event.resource_id in {candidate_id, expected_counterparty_id}
            },
            {
                event.event_id for event in audit_after_second_failure
                if event.action in {"tia.counterparty.create", "tia.discovery.run"}
                and event.resource_id in {candidate_id, expected_counterparty_id}
            },
        )
        assert_connection_idle("after second candidate-promotion audit rollback")

        accepted_candidate, counterparty = tia.decide_discovery_candidate_as(
            context, request_id=request.request_id, candidate_id=candidate_id,
            business_id="BUS-001", decision="accept",
        )
        self.assertEqual("accepted", accepted_candidate.status.value)
        assert_connection_idle("after discovery candidate acceptance")
        website_adapter = FakeWebsiteAdapter()
        evidence = tia.inspect_counterparty_website_as(
            context, counterparty_id=counterparty.counterparty_id,
            business_id="BUS-001", adapter=website_adapter,
            grant_id="GRANT-POSTGRES-TEST", source_id="SRC-POSTGRES-TEST",
            source_version=3,
        )
        self.assertTrue(evidence)
        self.assertEqual(1, website_adapter.calls)
        self.assertIn(
            "research.source.retrieval_grant.read",
            {event["action"] for event in d03_audit_events},
        )
        assert_connection_idle("after website evidence capture")

        # A second inspection reaches the external fetch/parser and persists
        # two local evidence rows. If the final overall-inspection audit append
        # fails, both per-evidence audit rows and both TIA evidence rows must
        # roll back; the external fetch itself is not reversible.
        with self.repository.transaction():
            before_website_evidence = composition.repositories["evidence"].list_for_subject(
                counterparty.counterparty_id, business_id=scope.business_id,
            )
        assert_connection_idle("after reading pre-inspection evidence snapshot")
        original_website_append = foundation.repository.append_audit
        appended_website_events = []

        def reject_overall_website_audit(event):
            if event.action == "tia.evidence.add.website_inspection":
                original_website_append(event)
                appended_website_events.append(event)
                return
            if event.action == "tia.website.inspect":
                raise RuntimeError("injected overall website inspection audit failure")
            return original_website_append(event)

        foundation.repository.append_audit = reject_overall_website_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected overall website inspection audit failure",
            ):
                tia.inspect_counterparty_website_as(
                    context, counterparty_id=counterparty.counterparty_id,
                    business_id="BUS-001", adapter=website_adapter,
                    grant_id="GRANT-POSTGRES-TEST", source_id="SRC-POSTGRES-TEST",
                    source_version=3,
                )
        finally:
            foundation.repository.append_audit = original_website_append

        self.assertEqual(2, website_adapter.calls)
        self.assertEqual(2, len(appended_website_events))
        with self.repository.transaction():
            after_website_evidence = composition.repositories["evidence"].list_for_subject(
                counterparty.counterparty_id, business_id=scope.business_id,
            )
            after_website_audit_events = self.repository.list_audit_events()
        self.assertEqual(
            {item.evidence_id for item in before_website_evidence},
            {item.evidence_id for item in after_website_evidence},
        )
        persisted_website_audit_ids = {
            item.event_id for item in after_website_audit_events
        }
        self.assertTrue(all(
            event.event_id not in persisted_website_audit_ids
            for event in appended_website_events
        ))
        assert_connection_idle("after verifying website multi-event audit rollback")

        revoked_grant = d03_service.revoke_source_retrieval_grant(
            context, "GRANT-POSTGRES-TEST", scope=scope,
            correlation_id="tia-postgres-journey-grant-revoke",
        )
        self.assertTrue(revoked_grant.revoked)
        self.assertEqual(
            "research.source.retrieval_grant.revoked",
            d03_audit_events[-1]["action"],
        )
        with self.assertRaisesRegex(WebsiteInspectionError, "revoked"):
            tia.inspect_counterparty_website_as(
                context, counterparty_id=counterparty.counterparty_id,
                business_id="BUS-001", adapter=website_adapter,
                grant_id="GRANT-POSTGRES-TEST", source_id="SRC-POSTGRES-TEST",
                source_version=3,
            )
        self.assertEqual(
            2, website_adapter.calls,
            "a revoked D03 grant must block inspection before another adapter invocation",
        )
        self.assertIn(
            "research.source.retrieval_grant.read",
            {event["action"] for event in d03_audit_events},
        )
        assert_connection_idle("after revoked website inspection denial")
        legal_evidence = next(item for item in evidence if item.claim_key == "legal_identity")
        export_evidence = next(item for item in evidence if item.claim_key == "export_activity")

        verification = tia.record_verification_as(
            context,
            counterparty_id=counterparty.counterparty_id,
            business_id="BUS-001",
            criterion_key="legal_identity",
            outcome=VerificationOutcome.CONFIRMED,
            evidence_ids=(legal_evidence.evidence_id,),
            rationale="Company identity is supported by the captured company profile.",
            reviewed_at=NOW,
        )
        self.assertEqual(VerificationOutcome.CONFIRMED, verification.outcome)
        assert_connection_idle("after verification recording")

        rfq = tia.create_rfq_as(context, RFQDraft(
            rfq_id="RFQ-TIA-PG-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            subject="Request for quotation: milling wheat",
            body="Please quote 750 tonnes of milling wheat delivered CIF Jebel Ali.",
            requested_quantity_tonnes=Decimal("750"),
            requested_delivery_terms="CIF Incoterms 2020",
            destination_port="Jebel Ali",
            requested_documents=("COA", "Phytosanitary certificate"),
            open_questions=("Confirm shipment window",),
            created_by="UNTRUSTED-CALLER",
            created_at=NOW,
            reply_by="2026-12-20T12:00:00+00:00",
            status=RFQStatus.DRAFT,
        ))
        assert_connection_idle("after RFQ creation")
        submitted_rfq = tia.submit_rfq_for_approval_as(
            context, rfq_id=rfq.rfq_id,
            business_id="BUS-001", occurred_at=NOW,
        )
        self.assertEqual(RFQStatus.READY_FOR_APPROVAL, submitted_rfq.status)
        assert_connection_idle("after RFQ approval submission")
        with self.repository.transaction():
            approval = self.repository.get_approval_request(
                submitted_rfq.approval_request_id,
            )
        self.assertEqual(ApprovalRequestStatus.SUBMITTED, approval.status)
        assert_connection_idle("after approval request read-back")

        # A separate RFQ exercises the same outer UoW with audit failure after
        # Foundation approval creation/submission and RFQ state transition.
        rfq_audit_failure = tia.create_rfq_as(context, RFQDraft(
            rfq_id="RFQ-TIA-PG-AUDIT-FAIL",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            subject="Request for quotation: milling wheat — rollback test",
            body="Synthetic internal approval rollback test.",
            requested_quantity_tonnes=Decimal("750"),
            requested_delivery_terms="CIF Incoterms 2020",
            destination_port="Jebel Ali",
            requested_documents=("COA",),
            open_questions=("Confirm shipment window",),
            created_by="UNTRUSTED-CALLER",
            created_at=NOW,
            reply_by="2026-12-20T12:00:00+00:00",
            status=RFQStatus.DRAFT,
        ))
        assert_connection_idle("after rollback-test RFQ creation")
        original_rfq_audit_append = foundation.repository.append_audit

        def reject_rfq_submission_audit(event):
            if (
                event.action == "tia.rfq.submit_for_approval"
                and event.resource_id == rfq_audit_failure.rfq_id
            ):
                raise RuntimeError("injected RFQ submission audit failure")
            return original_rfq_audit_append(event)

        foundation.repository.append_audit = reject_rfq_submission_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected RFQ submission audit failure",
            ):
                tia.submit_rfq_for_approval_as(
                    context, rfq_id=rfq_audit_failure.rfq_id,
                    business_id="BUS-001", occurred_at=NOW,
                )
        finally:
            foundation.repository.append_audit = original_rfq_audit_append

        with self.repository.transaction():
            rolled_back_rfq = composition.repositories["rfqs"].get_for_business(
                rfq_audit_failure.rfq_id, business_id=scope.business_id,
            )
            rolled_back_approval = self.repository.get_approval_request(
                f"APR-RFQ-{rfq_audit_failure.rfq_id}",
            )
            rfq_audit_events = self.repository.list_audit_events()
        self.assertEqual(RFQStatus.DRAFT, rolled_back_rfq.status)
        self.assertIsNone(rolled_back_rfq.approval_request_id)
        self.assertIsNone(rolled_back_approval)
        self.assertFalse(any(
            event.action == "tia.rfq.submit_for_approval"
            and event.resource_id == rfq_audit_failure.rfq_id
            for event in rfq_audit_events
        ))
        assert_connection_idle("after verifying RFQ approval/audit rollback")

        # Offer intake is a local TIA write: if its Foundation audit append
        # fails, the supplier-offer row must not be committed. This does not
        # imply an external supplier communication or offer confirmation.
        failed_offer_id = "OFF-TIA-PG-AUDIT-FAIL"
        original_offer_audit_append = foundation.repository.append_audit

        def reject_offer_receive_audit(event):
            if (
                event.action == "tia.offer.receive"
                and event.resource_id == failed_offer_id
            ):
                raise RuntimeError("injected offer receive audit failure")
            return original_offer_audit_append(event)

        foundation.repository.append_audit = reject_offer_receive_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected offer receive audit failure",
            ):
                tia.receive_offer_as(context, Offer(
                    offer_id=failed_offer_id,
                    request_id=request.request_id,
                    counterparty_id=counterparty.counterparty_id,
                    scope=scope,
                    source_reference="supplier-quote-audit-failure",
                    quoted_at=NOW,
                    price_per_tonne=Decimal("320"),
                    currency="USD",
                    quantity_min_tonnes=Decimal("500"),
                    quantity_max_tonnes=Decimal("1000"),
                    incoterm_code="CIF",
                    delivery_port="Jebel Ali",
                    quality_specs=(OfferQualitySpec("protein", "12.5", "%"),),
                    source_evidence_ids=(legal_evidence.evidence_id,),
                    created_by="UNTRUSTED-CALLER",
                    created_at=NOW,
                    valid_until="2027-01-31",
                    payment_terms="Letter of credit at sight",
                ))
        finally:
            foundation.repository.append_audit = original_offer_audit_append

        with self.repository.transaction():
            offers_after_failed_intake = composition.repositories["offers"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
            failed_offer_audit_events = self.repository.list_audit_events()
        self.assertFalse(any(
            item.offer_id == failed_offer_id for item in offers_after_failed_intake
        ))
        self.assertFalse(any(
            event.action == "tia.offer.receive" and event.resource_id == failed_offer_id
            for event in failed_offer_audit_events
        ))
        assert_connection_idle("after verifying Offer intake/audit rollback")

        offer = tia.receive_offer_as(context, Offer(
            offer_id="OFF-TIA-PG-001",
            request_id=request.request_id,
            counterparty_id=counterparty.counterparty_id,
            scope=scope,
            source_reference="supplier-quote-001",
            quoted_at=NOW,
            price_per_tonne=Decimal("320"),
            currency="USD",
            quantity_min_tonnes=Decimal("500"),
            quantity_max_tonnes=Decimal("1000"),
            incoterm_code="CIF",
            delivery_port="Jebel Ali",
            quality_specs=(OfferQualitySpec("protein", "12.5", "%"),),
            source_evidence_ids=(legal_evidence.evidence_id,),
            created_by="UNTRUSTED-CALLER",
            created_at=NOW,
            valid_until="2027-01-31",
            payment_terms="Letter of credit at sight",
        ))
        assert_connection_idle("after offer intake")
        invalid_price_mapping = OfferFactEvidenceLink(
            link_id="OFL-TIA-PG-INVALID-PRICE",
            scope=scope,
            offer_id=offer.offer_id,
            offer_version=offer.version,
            fact_key=OfferFactKey.PRICE,
            fact_value_snapshot="999",
            evidence_id=legal_evidence.evidence_id,
            source_locator=legal_evidence.source_url,
            extraction_method="owner_reviewed_source_field_mapping",
            linked_by="UNTRUSTED-CALLER",
            linked_at=NOW,
            state=FieldMappingState.MAPPING_REVIEWED,
            mapping_reviewed_by="UNTRUSTED-CALLER",
            mapping_reviewed_at=NOW,
        )
        with self.assertRaises(ProvenanceReferenceError):
            tia.record_offer_fact_evidence_link_as(context, invalid_price_mapping)
        assert_connection_idle("after rejected mismatched Offer fact mapping")

        other_business_evidence = replace(
            legal_evidence,
            evidence_id="EVID-TIA-PG-OTHER-BUSINESS",
            scope=Scope(scope.group_id, scope.company_id, "BUS-OTHER"),
        )
        with self.repository.transaction():
            tia.evidence.add_evidence(other_business_evidence)
        assert_connection_idle("after seeding cross-Business evidence")
        cross_business_offer_link = OfferFactEvidenceLink(
            link_id="OFL-TIA-PG-CROSS-BUSINESS",
            scope=scope,
            offer_id=offer.offer_id,
            offer_version=offer.version,
            fact_key=OfferFactKey.PRICE,
            fact_value_snapshot=str(offer.price_per_tonne),
            evidence_id=other_business_evidence.evidence_id,
            source_locator=other_business_evidence.source_url,
            extraction_method="owner_reviewed_source_field_mapping",
            linked_by="UNTRUSTED-CALLER",
            linked_at=NOW,
            state=FieldMappingState.MAPPING_REVIEWED,
            mapping_reviewed_by="UNTRUSTED-CALLER",
            mapping_reviewed_at=NOW,
        )
        with self.assertRaises(EvidenceNotFound):
            tia.record_offer_fact_evidence_link_as(context, cross_business_offer_link)
        assert_connection_idle("after rejected cross-Business Offer/Evidence link")

        cross_business_analysis_link = AnalysisInputEvidenceLink(
            link_id="AIL-TIA-PG-CROSS-BUSINESS",
            scope=scope,
            offer_id=offer.offer_id,
            offer_version=offer.version,
            input_key="freight_cost",
            input_kind=AnalysisInputKind.FREIGHT,
            input_value_snapshot="12.50",
            evidence_id=other_business_evidence.evidence_id,
            source_locator=other_business_evidence.source_url,
            extraction_method="owner_reviewed_source_field_mapping",
            linked_by="UNTRUSTED-CALLER",
            linked_at=NOW,
            unit="USD",
            currency="USD",
            base_currency="USD",
            state=FieldMappingState.MAPPING_REVIEWED,
            mapping_reviewed_by="UNTRUSTED-CALLER",
            mapping_reviewed_at=NOW,
        )
        with self.assertRaises(EvidenceNotFound):
            tia.record_analysis_input_evidence_link_as(context, cross_business_analysis_link)
        assert_connection_idle("after rejected cross-Business Analysis/Evidence link")
        offer_fact_mappings = (
            (OfferFactKey.PRICE, None, "320"),
            (OfferFactKey.CURRENCY, None, "USD"),
            (OfferFactKey.QUANTITY_MIN, None, "500"),
            (OfferFactKey.QUANTITY_MAX, None, "1000"),
            (OfferFactKey.INCOTERM, None, "CIF Incoterms 2020"),
            (OfferFactKey.DELIVERY_PORT, None, "Jebel Ali"),
            (OfferFactKey.QUOTED_AT, None, NOW),
            (OfferFactKey.VALID_UNTIL, None, "2027-01-31"),
            (OfferFactKey.PAYMENT_TERMS, None, "Letter of credit at sight"),
            (OfferFactKey.QUALITY_SPEC, "protein", "12.5 %"),
        )
        for index, (fact_key, fact_subkey, fact_value) in enumerate(offer_fact_mappings):
            tia.record_offer_fact_evidence_link_as(context, OfferFactEvidenceLink(
                link_id=f"OFL-TIA-PG-{index:03d}",
                scope=scope,
                offer_id=offer.offer_id,
                offer_version=offer.version,
                fact_key=fact_key,
                fact_subkey=fact_subkey,
                fact_value_snapshot=fact_value,
                evidence_id=legal_evidence.evidence_id,
                source_locator=legal_evidence.source_url,
                extraction_method="owner_reviewed_source_field_mapping",
                linked_by="UNTRUSTED-CALLER",
                linked_at=NOW,
                state=FieldMappingState.MAPPING_REVIEWED,
                mapping_reviewed_by="UNTRUSTED-CALLER",
                mapping_reviewed_at=NOW,
            ))
            assert_connection_idle(f"after offer evidence mapping {index}")
        verified_offer_mappings = tia.validate_offer_evidence_coverage_as(
            context, offer_id=offer.offer_id, business_id=scope.business_id,
        )
        self.assertEqual(10, len(verified_offer_mappings))
        freight_evidence = EvidenceItem(
            evidence_id="EV-TIA-PG-FREIGHT-001",
            scope=scope,
            subject_type="counterparty",
            subject_id=counterparty.counterparty_id,
            claim_key="freight_quote",
            source_url="https://carrier.example/quote-001",
            source_name="Synthetic carrier quote",
            collected_at=NOW,
            observation="Synthetic quote states USD 100 per tonne freight.",
            polarity=EvidencePolarity.SUPPORTS,
        )
        with self.repository.transaction():
            composition.repositories["evidence"].add_evidence(freight_evidence)
        assert_connection_idle("after freight evidence capture")
        tia.record_analysis_input_evidence_link_as(
            context, AnalysisInputEvidenceLink(
                link_id="AIEL-TIA-PG-FREIGHT-001",
                scope=scope,
                offer_id=offer.offer_id,
                offer_version=offer.version,
                input_key="freight",
                input_kind=AnalysisInputKind.FREIGHT,
                input_value_snapshot="100",
                evidence_id=freight_evidence.evidence_id,
                source_locator=freight_evidence.source_url,
                extraction_method="owner_reviewed_carrier_quote_mapping",
                linked_by="UNTRUSTED-CALLER",
                linked_at=NOW,
                unit="per_tonne",
                currency="USD",
                base_currency="USD",
                state=FieldMappingState.MAPPING_REVIEWED,
                mapping_reviewed_by="UNTRUSTED-CALLER",
                mapping_reviewed_at=NOW,
            ),
        )
        assert_connection_idle("after freight input evidence mapping")
        with self.repository.transaction():
            binding_request_snapshot = composition.repositories["trade_requests"].get_for_business(
                request.request_id, business_id=scope.business_id,
            )
            project_links.create(ResearchProjectLink(
                link_id="TIA-D03-LINK-PG-001",
                request_id=binding_request_snapshot.request_id,
                request_version=binding_request_snapshot.version,
                project_id="D03-PROJECT-PG-001",
                project_version=2,
                scope=scope,
                created_by=EMPLOYEE,
                created_at=NOW,
            ))
        assert_connection_idle("after exact immutable TIA-to-D03 project link")
        read_offer, read_fact_links, read_input_links = tia.list_offer_evidence_mappings_as(
            context, request_id=offer.request_id, business_id=scope.business_id,
            offer_id=offer.offer_id,
        )
        self.assertEqual(offer.version, read_offer.version)
        self.assertEqual(10, len(read_fact_links))
        self.assertEqual(1, len(read_input_links))
        assert_connection_idle("after offer evidence mapping history read-back")
        self.assertTrue(all(
            item.state is FieldMappingState.MAPPING_REVIEWED
            and item.linked_by == EMPLOYEE
            and item.mapping_reviewed_by == EMPLOYEE
            for item in verified_offer_mappings
        ))
        assert_connection_idle("after exact offer evidence coverage validation")

        # The five exact EC-08 actions are distinct from the permissions used
        # to authorize their source operations. Verify their persisted event
        # shape against the current PostgreSQL Foundation store.
        expected_tia_actions = {
            ("tia.offer.evidence.map", "offer_fact_evidence_link"),
            ("tia.offer.evidence.coverage.read", "supplier_offer"),
            ("tia.analysis.input.evidence.map", "analysis_input_evidence_link"),
            ("tia.offer.evidence_mappings.read", "supplier_offer"),
        }
        with self.repository.transaction():
            persisted_tia_events = self.repository.list_audit_events()
        assert_connection_idle("after reading exact TIA action audit events")
        for action, resource_type in expected_tia_actions:
            self.assertTrue(any(
                event.action == action
                and event.resource_type == resource_type
                and event.actor_id == EMPLOYEE
                and event.scope_key == f"business:{scope.business_id}"
                and event.outcome == "completed"
                for event in persisted_tia_events
            ), f"missing exact TIA audit event {action}/{resource_type}")

        original_append = foundation.repository.append_audit

        def reject_offer_mapping_append(event):
            if event.action == "tia.offer.evidence.map" and event.resource_id == "OFL-TIA-PG-AUDIT-FAIL":
                raise RuntimeError("injected Offer mapping audit rejection")
            return original_append(event)

        foundation.repository.append_audit = reject_offer_mapping_append
        try:
            with self.assertRaisesRegex(RuntimeError, "injected Offer mapping audit rejection"):
                tia.record_offer_fact_evidence_link_as(context, OfferFactEvidenceLink(
                    link_id="OFL-TIA-PG-AUDIT-FAIL",
                    scope=scope,
                    offer_id=offer.offer_id,
                    offer_version=offer.version,
                    fact_key=OfferFactKey.PRICE,
                    fact_value_snapshot=str(offer.price_per_tonne),
                    evidence_id=legal_evidence.evidence_id,
                    source_locator=legal_evidence.source_url,
                    extraction_method="owner_reviewed_source_field_mapping",
                    linked_by="UNTRUSTED-CALLER",
                    linked_at=NOW,
                ))
        finally:
            foundation.repository.append_audit = original_append
        with self.repository.transaction():
            rolled_back_offer_links = composition.repositories["offer_fact_evidence_links"].list_for_offer(
                offer.offer_id, business_id=scope.business_id, offer_version=offer.version,
            )
        self.assertNotIn("OFL-TIA-PG-AUDIT-FAIL", {item.link_id for item in rolled_back_offer_links})
        assert_connection_idle("after Offer mapping audit rejection rollback")

        def reject_input_mapping_append(event):
            if event.action == "tia.analysis.input.evidence.map" and event.resource_id == "AIEL-TIA-PG-AUDIT-FAIL":
                raise RuntimeError("injected analysis-input mapping audit rejection")
            return original_append(event)

        foundation.repository.append_audit = reject_input_mapping_append
        try:
            with self.assertRaisesRegex(RuntimeError, "injected analysis-input mapping audit rejection"):
                tia.record_analysis_input_evidence_link_as(context, AnalysisInputEvidenceLink(
                    link_id="AIEL-TIA-PG-AUDIT-FAIL",
                    scope=scope,
                    offer_id=offer.offer_id,
                    offer_version=offer.version,
                    input_key="audit_failure_test",
                    input_kind=AnalysisInputKind.FREIGHT,
                    input_value_snapshot="100",
                    evidence_id=freight_evidence.evidence_id,
                    source_locator=freight_evidence.source_url,
                    extraction_method="owner_reviewed_carrier_quote_mapping",
                    linked_by="UNTRUSTED-CALLER",
                    linked_at=NOW,
                    unit="per_tonne",
                    currency="USD",
                    base_currency="USD",
                ))
        finally:
            foundation.repository.append_audit = original_append
        with self.repository.transaction():
            rolled_back_input_links = composition.repositories["analysis_input_evidence_links"].list_for_offer(
                offer.offer_id, business_id=scope.business_id, offer_version=offer.version,
            )
        self.assertNotIn("AIEL-TIA-PG-AUDIT-FAIL", {item.link_id for item in rolled_back_input_links})
        assert_connection_idle("after analysis-input mapping audit rejection rollback")

        def reject_mapping_read_append(event):
            if event.action == "tia.offer.evidence_mappings.read":
                raise RuntimeError("injected offer mapping read audit rejection")
            return original_append(event)

        foundation.repository.append_audit = reject_mapping_read_append
        try:
            with self.assertRaisesRegex(RuntimeError, "injected offer mapping read audit rejection"):
                tia.list_offer_evidence_mappings_as(
                    context, request_id=offer.request_id,
                    business_id=scope.business_id, offer_id=offer.offer_id,
                )
        finally:
            foundation.repository.append_audit = original_append
        assert_connection_idle("after offer mapping read audit rejection")

        def reject_coverage_read_append(event):
            if event.action == "tia.offer.evidence.coverage.read":
                raise RuntimeError("injected offer coverage read audit rejection")
            return original_append(event)

        foundation.repository.append_audit = reject_coverage_read_append
        try:
            with self.assertRaisesRegex(RuntimeError, "injected offer coverage read audit rejection"):
                tia.validate_offer_evidence_coverage_as(
                    context, offer_id=offer.offer_id, business_id=scope.business_id,
                )
        finally:
            foundation.repository.append_audit = original_append
        assert_connection_idle("after offer coverage read audit rejection")

        analysis_kwargs = dict(
            scenarios=(LandedCostScenario(
                offer=offer,
                base_currency="USD",
                offer_fx_rate_to_base=Decimal("1"),
                required_component_keys=("freight", "insurance"),
                cost_components=(
                    CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                    CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
                ),
                analyst_id="UNTRUSTED-CALLER",
                analyzed_at=NOW,
                selling_price_per_tonne=Decimal("1600"),
                selling_price_currency="USD",
                selling_price_fx_rate_to_base=Decimal("1"),
                assumptions=("Test market resale quote",),
                excluded_costs=("Inland transport",),
            ),),
            analyzed_at=NOW,
            operational_inputs=(
                OperationalInput("origin_port", "Callao", "SRC-ORIGIN", NOW),
                OperationalInput("destination_port", "Jebel Ali", "SRC-DEST", NOW),
                OperationalInput("cargo_description", "Milling wheat", "SRC-CARGO", NOW),
                OperationalInput("cargo_quantity", "750", "SRC-QUANTITY", NOW),
                OperationalInput("ready_date", "2027-01-15", "SRC-READY-DATE", NOW),
                OperationalInput("transport_mode", "sea", "SRC-MODE", NOW),
                OperationalInput("offer_price", "320"),
                OperationalInput("offer_currency", "USD"),
                OperationalInput("offer_fx_rate", "1"),
                OperationalInput("required_cost_components", "freight,insurance"),
                OperationalInput("selling_price", "1600"),
                OperationalInput("selling_currency", "USD"),
                OperationalInput("selling_fx_rate", "1"),
                OperationalInput("saleable_quantity", "750"),
            ),
            assessed_at=NOW,
            input_provenance=(
                AnalysisInputProvenance(
                    provenance_id="AIP-PG-JOURNEY-FREIGHT",
                    scope=scope,
                    analysis_id="PENDING_SERVER_ASSIGNMENT",
                    offer_id=offer.offer_id,
                    input_key="freight",
                    input_kind=AnalysisInputKind.FREIGHT,
                    value_state=AnalysisInputValueState.SOURCE_STATED,
                    value_text="100",
                    recorded_by="UNTRUSTED-CALLER",
                    recorded_at=NOW,
                    unit="per_tonne",
                    currency="USD",
                    base_currency="USD",
                    source_reference=freight_evidence.source_url,
                    source_evidence_ids=(freight_evidence.evidence_id,),
                    source_observed_at=NOW,
                    collected_at=NOW,
                ),
                AnalysisInputProvenance(
                    provenance_id="AIP-PG-JOURNEY-INSURANCE",
                    scope=scope,
                    analysis_id="PENDING_SERVER_ASSIGNMENT",
                    offer_id=offer.offer_id,
                    input_key="insurance",
                    input_kind=AnalysisInputKind.INSURANCE,
                    value_state=AnalysisInputValueState.ASSUMPTION,
                    value_text="20",
                    recorded_by="UNTRUSTED-CALLER",
                    recorded_at=NOW,
                    unit="per_tonne",
                    currency="USD",
                    base_currency="USD",
                    assumption_rationale="Synthetic PostgreSQL journey insurance assumption.",
                ),
                AnalysisInputProvenance(
                    provenance_id="AIP-PG-JOURNEY-FX",
                    scope=scope,
                    analysis_id="PENDING_SERVER_ASSIGNMENT",
                    offer_id=offer.offer_id,
                    input_key="offer_fx_rate_to_base",
                    input_kind=AnalysisInputKind.FX_RATE,
                    value_state=AnalysisInputValueState.ASSUMPTION,
                    value_text="1",
                    recorded_by="UNTRUSTED-CALLER",
                    recorded_at=NOW,
                    currency="USD",
                    base_currency="USD",
                    assumption_rationale="Synthetic USD identity conversion for the PostgreSQL journey.",
                ),
            ),
        )
        original_append_audit = foundation.repository.append_audit

        def reject_analysis_audit(event):
            if event.action == "tia.analysis.run":
                raise RuntimeError("injected Foundation audit append failure")
            return original_append_audit(event)

        foundation.repository.append_audit = reject_analysis_audit
        with self.assertRaisesRegex(RuntimeError, "injected Foundation audit append failure"):
            tia.analyze_offers_and_assess_as(context, **analysis_kwargs)
        foundation.repository.append_audit = original_append_audit
        assert_connection_idle("after injected Foundation audit append failure")
        with self.repository.transaction():
            rolled_back_bindings = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            rolled_back_analyses = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual((), rolled_back_bindings)
        self.assertEqual((), rolled_back_analyses)
        assert_connection_idle("after verifying binding and analysis rollback")

        # Exercise the second append in the two-event source transaction:
        # the commercial-analysis audit append succeeds inside the UoW, then
        # the operational-assessment audit append fails. Both audit events
        # and every source write must roll back together.
        appended_analysis_events = []

        def reject_second_combined_audit(event):
            if event.action == "tia.analysis.run":
                original_append_audit(event)
                appended_analysis_events.append(event)
                return
            if event.action in {
                "tia.operational_analysis.run",
                "tia.operational_analysis.reuse",
            }:
                raise RuntimeError("injected second Foundation audit append failure")
            return original_append_audit(event)

        foundation.repository.append_audit = reject_second_combined_audit
        try:
            with self.assertRaisesRegex(
                RuntimeError, "injected second Foundation audit append failure",
            ):
                tia.analyze_offers_and_assess_as(context, **analysis_kwargs)
        finally:
            foundation.repository.append_audit = original_append_audit

        self.assertEqual(1, len(appended_analysis_events))
        with self.repository.transaction():
            audit_after_second_append_failure = self.repository.list_audit_events()
            bindings_after_second_append_failure = composition.repositories[
                "d03_receipt_bindings"
            ].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            analyses_after_second_append_failure = composition.repositories[
                "commercial_analyses"
            ].list_for_request(request.request_id, business_id=scope.business_id)
            assessments_after_second_append_failure = composition.repositories[
                "operational_assessments"
            ].list_for_request(request.request_id, business_id=scope.business_id)
        self.assertNotIn(
            appended_analysis_events[0].event_id,
            {event.event_id for event in audit_after_second_append_failure},
            "the first audit append must roll back when the second append fails",
        )
        self.assertEqual((), bindings_after_second_append_failure)
        self.assertEqual((), analyses_after_second_append_failure)
        self.assertEqual((), assessments_after_second_append_failure)
        assert_connection_idle("after verifying second audit append rollback")

        combined = tia.analyze_offers_and_assess_as(context, **analysis_kwargs)
        analysis = combined.analysis
        self.assertTrue(analysis.results)
        self.assertEqual((offer.offer_id,), analysis.ranked_offer_ids)
        self.assertEqual(EMPLOYEE, analysis.analyst_id)
        self.assertEqual(3, len(analysis.input_provenance))
        freight_analysis_provenance = next(
            item for item in analysis.input_provenance if item.input_key == "freight"
        )
        self.assertEqual(
            ("AIEL-TIA-PG-FREIGHT-001",),
            freight_analysis_provenance.source_mapping_refs,
        )
        self.assertEqual(1, len(freight_analysis_provenance.d03_receipt_binding_refs))
        binding_id = freight_analysis_provenance.d03_receipt_binding_refs[0]
        self.assertTrue(binding_id.startswith("TIA-D03-BIND-"))
        with self.repository.transaction():
            persisted_d03_bindings = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
        self.assertEqual((binding_id,), tuple(item.binding_id for item in persisted_d03_bindings))
        self.assertEqual(discovering.request_id, persisted_d03_bindings[0].tia_request_id)
        self.assertEqual(binding_request_snapshot.version, persisted_d03_bindings[0].tia_request_version)
        self.assertEqual("TIA-D03-LINK-PG-001", persisted_d03_bindings[0].tia_project_link_id)
        self.assertTrue(all(
            item.analysis_id == analysis.analysis_id
            for item in analysis.input_provenance
        ))
        self.assertTrue(all(
            item.recorded_by == EMPLOYEE and item.recorded_at == analysis.analyzed_at
            for item in analysis.input_provenance
        ))
        with self.repository.transaction():
            persisted_analysis = composition.repositories["commercial_analyses"].get_for_business(
                analysis.analysis_id, business_id="BUS-001",
            )
        self.assertEqual(analysis.input_provenance, persisted_analysis.input_provenance)
        persisted_freight_provenance = next(
            item for item in persisted_analysis.input_provenance
            if item.input_key == "freight"
        )
        self.assertEqual(
            ("AIEL-TIA-PG-FREIGHT-001",),
            persisted_freight_provenance.source_mapping_refs,
        )
        self.assertEqual(
            {
                "freight": AnalysisInputValueState.SOURCE_STATED,
                "insurance": AnalysisInputValueState.ASSUMPTION,
                "offer_fx_rate_to_base": AnalysisInputValueState.ASSUMPTION,
            },
            {item.input_key: item.value_state for item in persisted_analysis.input_provenance},
        )
        assert_connection_idle("after commercial analysis and provenance read-back")

        risk_review = tia.record_offer_risk_review_as(
            context,
            offer_id=offer.offer_id,
            business_id="BUS-001",
            disposition=RiskDisposition.HOLD_FOR_CLARIFICATION,
            rationale="Export activity requires one additional confirmation.",
            flags=(RiskFlag(
                "export_activity", RiskSeverity.MEDIUM,
                "Confirm the supplier's export activity.",
                (export_evidence.evidence_id,), "Obtain an independent registry confirmation.",
            ),),
            reviewed_at=NOW,
        )
        self.assertEqual(offer.offer_id, risk_review.offer_id)
        assert_connection_idle("after risk review")

        operational_assessment = combined.assessment
        self.assertFalse(operational_assessment.reused)
        self.assertEqual(1, operational_assessment.record.version)
        shipping_result = next(
            item for item in operational_assessment.record.results
            if item.module is OperationalModule.SHIPPING_FEASIBILITY
        )
        self.assertEqual("ready_for_analyst", shipping_result.status.value)
        landed_cost_result = next(
            item for item in operational_assessment.record.results
            if item.module is OperationalModule.LANDED_COST
        )
        profitability_result = next(
            item for item in operational_assessment.record.results
            if item.module is OperationalModule.PROFITABILITY
        )
        self.assertEqual("ready_for_analyst", landed_cost_result.status.value)
        self.assertEqual("ready_for_analyst", profitability_result.status.value)
        self.assertEqual("complete", landed_cost_result.calculation_status.value)
        self.assertEqual("complete", profitability_result.calculation_status.value)
        self.assertEqual(analysis.analysis_id, landed_cost_result.calculation_ref)
        self.assertEqual(analysis.analysis_id, profitability_result.calculation_ref)
        self.assertIn(
            ("landed_cost_analysis_ref", analysis.analysis_id),
            tuple((item.key, item.value) for item in operational_assessment.record.inputs),
        )
        assert_connection_idle("after atomic commercial/operational assessment")
        first_analysis_id = analysis.analysis_id
        self.assertEqual(2, analysis.result_contract_version)
        self.assertEqual("tia.landed_cost", analysis.landed_cost_calculator_id)
        self.assertEqual("tia.profitability", analysis.profitability_calculator_id)
        self.assertEqual(64, len(analysis.landed_cost_input_fingerprint))
        self.assertEqual(64, len(analysis.profitability_input_fingerprint))
        self.assertEqual(Decimal("1160"), analysis.profitability_results[0].gross_margin_per_tonne)

        # Change selling terms only: the landed-cost calculator output is reused,
        # while the dependent per-tonne profitability result is recalculated.
        second_scenario = LandedCostScenario(
            offer=offer,
            base_currency="USD",
            offer_fx_rate_to_base=Decimal("1"),
            required_component_keys=("freight", "insurance"),
            cost_components=(
                CostComponent("freight", Decimal("100"), "USD", Decimal("1")),
                CostComponent("insurance", Decimal("20"), "USD", Decimal("1")),
            ),
            analyst_id="UNTRUSTED-CALLER",
            analyzed_at=NOW,
            selling_price_per_tonne=Decimal("1700"),
            selling_price_currency="USD",
            selling_price_fx_rate_to_base=Decimal("1"),
            assumptions=("Test market resale quote",),
            excluded_costs=("Inland transport",),
        )
        second_inputs = tuple(
            replace(item, value="1700") if item.key == "selling_price" else item
            for item in operational_assessment.record.inputs
            if item.key not in {"landed_cost_analysis_ref", "saleable_quantity"}
        )
        second_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=analysis.input_provenance,
        )
        self.assertEqual(
            first_analysis_id,
            second_combined.analysis.landed_cost_reused_from_analysis_id,
        )
        self.assertIsNone(second_combined.analysis.profitability_reused_from_analysis_id)
        self.assertEqual(Decimal("440"), second_combined.analysis.results[0].total_landed_cost_per_tonne)
        self.assertEqual(Decimal("1260"), second_combined.analysis.profitability_results[0].gross_margin_per_tonne)
        second_profitability_readiness = next(
            item for item in second_combined.assessment.record.results
            if item.module is OperationalModule.PROFITABILITY
        )
        self.assertEqual("incomplete", second_profitability_readiness.status.value)
        self.assertEqual("complete", second_profitability_readiness.calculation_status.value)
        self.assertEqual(second_combined.analysis.analysis_id, second_profitability_readiness.calculation_ref)
        self.assertEqual(
            (f"LANDED_COST:{second_combined.analysis.analysis_id}",),
            second_profitability_readiness.dependency_calculation_refs,
        )
        with self.repository.transaction():
            prior_analysis = composition.repositories["commercial_analyses"].get_for_business(
                first_analysis_id, business_id="BUS-001",
            )
            persisted_second_analysis = composition.repositories["commercial_analyses"].get_for_business(
                second_combined.analysis.analysis_id, business_id="BUS-001",
            )
        self.assertEqual(analysis, prior_analysis)
        self.assertEqual(second_combined.analysis, persisted_second_analysis)
        analysis = second_combined.analysis
        operational_assessment = second_combined.assessment
        assert_connection_idle("after module-local calculation reuse and PostgreSQL read-back")

        report = tia.generate_report_as(
            context, request_id=request.request_id,
            business_id="BUS-001", generated_at=NOW,
        )
        assert_connection_idle("after report generation")
        with self.repository.transaction():
            persisted_report = composition.repositories["reports"].get_for_business(
                report.report_id, business_id="BUS-001",
            )
        self.assertEqual(report, persisted_report)
        self.assertEqual(EMPLOYEE, report.generated_by)
        operational_section = next(
            section for section in report.sections
            if section.heading == "7A. Operational Analysis Readiness & History"
        )
        self.assertIn("shipping_feasibility: ready_for_analyst", operational_section.body)
        self.assertIn("SRC-QUANTITY", operational_section.body)
        calculation_section = next(
            section for section in report.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(analysis.analysis_id, calculation_section.body)
        self.assertIn("440 USD/tonne", calculation_section.body)
        self.assertIn("1260 USD/tonne", calculation_section.body)
        self.assertIn("Operational readiness: incomplete", calculation_section.body)
        self.assertIn("calculation state: complete", calculation_section.body)
        self.assertIn("freshness: unknown", calculation_section.body)
        self.assertIn("Calculation freshness unknown for:", calculation_section.body)
        self.assertIn("Result contract v2", calculation_section.body)
        self.assertIn("AIEL-TIA-PG-FREIGHT-001", calculation_section.body)
        self.assertIn(binding_id, calculation_section.body)
        self.assertIn("D03-EVD-TIA-FREIGHT-001 v2", calculation_section.body)
        self.assertIn("D03 project D03-PROJECT-PG-001 v2", calculation_section.body)
        self.assertIn("source SRC-POSTGRES-TEST record v3", calculation_section.body)
        self.assertIn("object://d03/PG/FREIGHT-001", calculation_section.body)
        self.assertIn(hashlib.sha256(d03_freight_bytes).hexdigest(), calculation_section.body)
        self.assertIn(f"bytes {len(d03_freight_bytes)}", calculation_section.body)
        self.assertIn("synthetic-d03-document-storage-reader-v1", calculation_section.body)
        self.assertIn("policy-verification:SRC-POSTGRES-TEST", calculation_section.body)
        self.assertIn("transfer:synthetic:SRC-POSTGRES-TEST:D03-EVD-TIA-FREIGHT-001", calculation_section.body)
        self.assertIn("Mapping review records field-to-evidence association only", calculation_section.body)
        self.assertIn("Landed Cost calculator tia.landed_cost@1.0.0", calculation_section.body)
        self.assertIn("Profitability calculator tia.profitability@1.0.0", calculation_section.body)
        assert_connection_idle("after report read-back")

        # Advance only the exact currently APPROVED D03 source-record
        # version. Evidence bytes, evidence identity/version, active project,
        # TIA request, immutable project link, mapping and numeric inputs remain
        # unchanged; the new typed receipt must still get a distinct binding.
        prior_binding_id = binding_id
        prior_analysis = analysis
        prior_operational_assessment = operational_assessment
        prior_report = report
        prior_report_snapshot = persisted_report
        current_approved_source = d03_repository.get(
            "source", "SRC-POSTGRES-TEST",
        )
        revised_approved_source = replace(
            current_approved_source,
            version=current_approved_source.version + 1,
        )
        d03_repository.save(
            "source", revised_approved_source,
            expected_version=current_approved_source.version,
        )

        revised_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=prior_analysis.input_provenance,
        )
        revised_analysis = revised_combined.analysis
        revised_assessment = revised_combined.assessment
        revised_freight_provenance = next(
            item for item in revised_analysis.input_provenance
            if item.input_key == "freight"
        )
        self.assertEqual(1, len(revised_freight_provenance.d03_receipt_binding_refs))
        revised_binding_id = revised_freight_provenance.d03_receipt_binding_refs[0]
        self.assertNotEqual(prior_binding_id, revised_binding_id)
        self.assertNotEqual(
            prior_analysis.landed_cost_input_fingerprint,
            revised_analysis.landed_cost_input_fingerprint,
        )
        self.assertNotEqual(
            prior_analysis.profitability_input_fingerprint,
            revised_analysis.profitability_input_fingerprint,
        )
        self.assertIsNone(revised_analysis.landed_cost_reused_from_analysis_id)
        self.assertIsNone(revised_analysis.profitability_reused_from_analysis_id)
        self.assertFalse(revised_assessment.reused)
        self.assertEqual(
            (OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY),
            revised_assessment.changed_modules,
        )
        prior_results = {
            item.module: item for item in prior_operational_assessment.record.results
        }
        revised_results = {
            item.module: item for item in revised_assessment.record.results
        }
        self.assertEqual(
            prior_results[OperationalModule.SHIPPING_FEASIBILITY],
            revised_results[OperationalModule.SHIPPING_FEASIBILITY],
        )
        self.assertEqual(
            prior_results[OperationalModule.LANDED_COST].status,
            revised_results[OperationalModule.LANDED_COST].status,
        )
        self.assertEqual(
            prior_results[OperationalModule.LANDED_COST].required_inputs,
            revised_results[OperationalModule.LANDED_COST].required_inputs,
        )
        self.assertEqual(
            prior_results[OperationalModule.LANDED_COST].missing_inputs,
            revised_results[OperationalModule.LANDED_COST].missing_inputs,
        )
        self.assertNotEqual(
            prior_results[OperationalModule.LANDED_COST].calculation_ref,
            revised_results[OperationalModule.LANDED_COST].calculation_ref,
        )
        self.assertNotEqual(
            prior_results[OperationalModule.PROFITABILITY],
            revised_results[OperationalModule.PROFITABILITY],
        )
        self.assertEqual(
            revised_analysis.analysis_id,
            revised_results[OperationalModule.LANDED_COST].calculation_ref,
        )
        self.assertEqual(
            revised_analysis.landed_cost_input_fingerprint,
            revised_results[OperationalModule.LANDED_COST].calculation_input_fingerprint,
        )
        self.assertEqual(
            revised_analysis.analysis_id,
            revised_results[OperationalModule.PROFITABILITY].calculation_ref,
        )
        self.assertEqual(
            revised_analysis.profitability_input_fingerprint,
            revised_results[OperationalModule.PROFITABILITY].calculation_input_fingerprint,
        )
        with self.repository.transaction():
            revised_binding_history = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            persisted_prior_analysis = composition.repositories["commercial_analyses"].get_for_business(
                prior_analysis.analysis_id, business_id=scope.business_id,
            )
            persisted_revised_analysis = composition.repositories["commercial_analyses"].get_for_business(
                revised_analysis.analysis_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {prior_binding_id, revised_binding_id},
            {item.binding_id for item in revised_binding_history},
        )
        revised_binding = next(
            item for item in revised_binding_history
            if item.binding_id == revised_binding_id
        )
        self.assertEqual(2, revised_binding.d03_evidence_version)
        self.assertEqual(4, revised_binding.d03_source_record_version)
        self.assertEqual("carrier-quote-revision-1", revised_binding.d03_source_version_label)
        self.assertEqual(d03_freight_document_ref, revised_binding.document_ref)
        self.assertEqual(
            hashlib.sha256(d03_freight_bytes).hexdigest(),
            revised_binding.content_hash,
        )
        self.assertEqual(prior_analysis, persisted_prior_analysis)
        self.assertEqual(revised_analysis, persisted_revised_analysis)
        assert_connection_idle("after receipt-sensitive analysis and history read-back")

        revised_report = tia.generate_report_as(
            context, request_id=request.request_id,
            business_id="BUS-001", generated_at="2026-12-11T12:01:00+00:00",
        )
        revised_report_section = next(
            section for section in revised_report.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(revised_binding_id, revised_report_section.body)
        self.assertIn("D03-EVD-TIA-FREIGHT-001 v2", revised_report_section.body)
        self.assertIn("source SRC-POSTGRES-TEST record v4", revised_report_section.body)
        self.assertIn(d03_freight_document_ref, revised_report_section.body)
        self.assertIn(hashlib.sha256(d03_freight_bytes).hexdigest(), revised_report_section.body)
        self.assertNotIn(prior_binding_id, revised_report_section.body)
        with self.repository.transaction():
            persisted_prior_report_after_revision = composition.repositories["reports"].get_for_business(
                prior_report.report_id, business_id=scope.business_id,
            )
            persisted_revised_report = composition.repositories["reports"].get_for_business(
                revised_report.report_id, business_id=scope.business_id,
            )
            analysis_history = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual(prior_report_snapshot, persisted_prior_report_after_revision)
        self.assertIn(prior_binding_id, next(
            section for section in persisted_prior_report_after_revision.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        ).body)
        self.assertIn("D03-EVD-TIA-FREIGHT-001 v2", next(
            section for section in persisted_prior_report_after_revision.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        ).body)
        self.assertEqual(revised_report, persisted_revised_report)
        self.assertEqual(
            {first_analysis_id, prior_analysis.analysis_id, revised_analysis.analysis_id},
            {item.analysis_id for item in analysis_history},
        )
        assert_connection_idle("after immutable historical report read-back")

        # TOCTOU: change the approved D03 source version only after the exact
        # byte object has been read, but before the TIA reader re-reads D03's
        # authoritative source snapshot. The receipt must not be persisted.
        def advance_source_during_byte_read():
            source_before_race = d03_repository.get("source", "SRC-POSTGRES-TEST")
            d03_repository.save(
                "source",
                replace(source_before_race, version=source_before_race.version + 1),
                expected_version=source_before_race.version,
            )

        d03_document_storage.on_read = advance_source_during_byte_read
        with self.repository.transaction():
            analysis_audit_count_before_race = sum(
                event.action == "tia.analysis.run"
                for event in self.repository.list_audit_events()
            )
        assert_connection_idle("before D03 source-version TOCTOU attempt")
        with self.assertRaisesRegex(
            TIAEvidenceD03ReceiptBindingReadError,
            "D03 approved source version changed during receipt verification",
        ):
            tia.analyze_offers_and_assess_as(
                context,
                scenarios=(second_scenario,),
                analyzed_at=NOW,
                operational_inputs=second_inputs,
                assessed_at=NOW,
                input_provenance=revised_analysis.input_provenance,
            )
        current_source_after_race = d03_repository.get("source", "SRC-POSTGRES-TEST")
        self.assertEqual(5, current_source_after_race.version)
        self.assertIsNone(d03_document_storage.on_read)
        with self.repository.transaction():
            bindings_after_race = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            analyses_after_race = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
            prior_report_after_race = composition.repositories["reports"].get_for_business(
                prior_report.report_id, business_id=scope.business_id,
            )
            revised_report_after_race = composition.repositories["reports"].get_for_business(
                revised_report.report_id, business_id=scope.business_id,
            )
            analysis_audit_count_after_race = sum(
                event.action == "tia.analysis.run"
                for event in self.repository.list_audit_events()
            )
        self.assertEqual(
            {binding_id, revised_binding_id},
            {item.binding_id for item in bindings_after_race},
        )
        self.assertEqual(
            {first_analysis_id, prior_analysis.analysis_id, revised_analysis.analysis_id},
            {item.analysis_id for item in analyses_after_race},
        )
        self.assertEqual(prior_report_snapshot, prior_report_after_race)
        self.assertEqual(revised_report, revised_report_after_race)
        # Foundation records the authorized attempt, while the protected TIA
        # binding/analysis/report writes remain absent.
        self.assertEqual(analysis_audit_count_before_race + 1, analysis_audit_count_after_race)
        assert_connection_idle("after D03 source-version TOCTOU rejection")

        # Once the current source snapshot is stable, the same authenticated
        # operation succeeds with a new v5 binding and preserves v3/v4 history.
        recovered_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=revised_analysis.input_provenance,
        )
        recovered_analysis = recovered_combined.analysis
        recovered_assessment = recovered_combined.assessment
        recovered_freight_provenance = next(
            item for item in recovered_analysis.input_provenance
            if item.input_key == "freight"
        )
        recovered_binding_id = recovered_freight_provenance.d03_receipt_binding_refs[0]
        self.assertNotIn(recovered_binding_id, {binding_id, revised_binding_id})
        self.assertEqual(
            (OperationalModule.LANDED_COST, OperationalModule.PROFITABILITY),
            recovered_assessment.changed_modules,
        )
        self.assertIsNone(recovered_analysis.landed_cost_reused_from_analysis_id)
        self.assertIsNone(recovered_analysis.profitability_reused_from_analysis_id)
        with self.repository.transaction():
            final_binding_history = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            final_analysis_history = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {binding_id, revised_binding_id, recovered_binding_id},
            {item.binding_id for item in final_binding_history},
        )
        recovered_binding = next(
            item for item in final_binding_history
            if item.binding_id == recovered_binding_id
        )
        self.assertEqual(5, recovered_binding.d03_source_record_version)
        self.assertIn(":v5", recovered_binding.policy_verification_ref)
        self.assertIn(":source-version:5", recovered_binding.transfer_authorization_ref)
        self.assertEqual(
            {
                first_analysis_id,
                prior_analysis.analysis_id,
                revised_analysis.analysis_id,
                recovered_analysis.analysis_id,
            },
            {item.analysis_id for item in final_analysis_history},
        )
        recovered_report = tia.generate_report_as(
            context, request_id=request.request_id,
            business_id="BUS-001", generated_at="2026-12-11T12:02:00+00:00",
        )
        recovered_report_section = next(
            section for section in recovered_report.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(recovered_binding_id, recovered_report_section.body)
        self.assertIn("source SRC-POSTGRES-TEST record v5", recovered_report_section.body)
        self.assertNotIn(revised_binding_id, recovered_report_section.body)
        with self.repository.transaction():
            persisted_recovered_report = composition.repositories["reports"].get_for_business(
                recovered_report.report_id, business_id=scope.business_id,
            )
            final_prior_report = composition.repositories["reports"].get_for_business(
                prior_report.report_id, business_id=scope.business_id,
            )
            final_revised_report = composition.repositories["reports"].get_for_business(
                revised_report.report_id, business_id=scope.business_id,
            )
        self.assertEqual(recovered_report, persisted_recovered_report)
        self.assertEqual(prior_report_snapshot, final_prior_report)
        self.assertEqual(revised_report, final_revised_report)
        assert_connection_idle("after recovered receipt and immutable report history")

        # A D03 evidence-version change during byte read-back must fail closed.
        def advance_evidence_during_byte_read():
            evidence_before_race = d03_repository.get(
                "evidence", "D03-EVD-TIA-FREIGHT-001",
            )
            d03_repository.save(
                "evidence",
                replace(evidence_before_race, version=evidence_before_race.version + 1),
                expected_version=evidence_before_race.version,
            )

        d03_document_storage.on_read = advance_evidence_during_byte_read
        with self.assertRaisesRegex(
            TIAEvidenceD03ReceiptBindingReadError,
            "D03 evidence metadata changed during receipt verification",
        ):
            tia.analyze_offers_and_assess_as(
                context,
                scenarios=(second_scenario,),
                analyzed_at=NOW,
                operational_inputs=second_inputs,
                assessed_at=NOW,
                input_provenance=recovered_analysis.input_provenance,
            )
        current_evidence_after_race = d03_repository.get(
            "evidence", "D03-EVD-TIA-FREIGHT-001",
        )
        self.assertEqual(3, current_evidence_after_race.version)
        self.assertIsNone(d03_document_storage.on_read)
        with self.repository.transaction():
            bindings_after_evidence_race = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            analyses_after_evidence_race = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
            reports_after_evidence_race = composition.repositories["reports"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {binding_id, revised_binding_id, recovered_binding_id},
            {item.binding_id for item in bindings_after_evidence_race},
        )
        self.assertEqual(
            {
                first_analysis_id, prior_analysis.analysis_id,
                revised_analysis.analysis_id, recovered_analysis.analysis_id,
            },
            {item.analysis_id for item in analyses_after_evidence_race},
        )
        self.assertEqual(3, len(reports_after_evidence_race))
        assert_connection_idle("after D03 evidence-version TOCTOU rejection")

        evidence_recovered_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=recovered_analysis.input_provenance,
        )
        evidence_recovered_analysis = evidence_recovered_combined.analysis
        evidence_recovered_binding_id = next(
            item for item in evidence_recovered_analysis.input_provenance
            if item.input_key == "freight"
        ).d03_receipt_binding_refs[0]
        self.assertNotIn(
            evidence_recovered_binding_id,
            {binding_id, revised_binding_id, recovered_binding_id},
        )
        with self.repository.transaction():
            evidence_binding_history = composition.repositories["d03_receipt_bindings"].list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
        evidence_recovered_binding = next(
            item for item in evidence_binding_history
            if item.binding_id == evidence_recovered_binding_id
        )
        self.assertEqual(3, evidence_recovered_binding.d03_evidence_version)
        self.assertEqual(5, evidence_recovered_binding.d03_source_record_version)
        self.assertEqual(2, evidence_recovered_binding.d03_project_version)

        evidence_recovered_report = tia.generate_report_as(
            context, request_id=request.request_id,
            business_id="BUS-001", generated_at="2026-12-11T12:03:00+00:00",
        )
        evidence_recovered_section = next(
            section for section in evidence_recovered_report.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(evidence_recovered_binding_id, evidence_recovered_section.body)
        self.assertIn("D03-EVD-TIA-FREIGHT-001 v3", evidence_recovered_section.body)

        # Conflicting duplicate identity cannot overwrite the immutable binding.
        binding_repository = composition.repositories["d03_receipt_bindings"]
        with self.repository.transaction():
            with self.assertRaises(TIAEvidenceD03ReceiptBindingAlreadyExists):
                binding_repository.add(
                    replace(evidence_recovered_binding, d03_source_record_version=99)
                )
            binding_history_after_duplicate = binding_repository.list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {binding_id, revised_binding_id, recovered_binding_id, evidence_recovered_binding_id},
            {item.binding_id for item in binding_history_after_duplicate},
        )

        # Report generation fails closed for missing and cross-Business binding
        # snapshots; neither failure may append a new immutable report.
        original_list_for_business = binding_repository.list_for_business
        with self.repository.transaction():
            report_count_before_binding_faults = len(
                composition.repositories["reports"].list_for_request(
                    request.request_id, business_id=scope.business_id,
                )
            )
        binding_repository.list_for_business = lambda **kwargs: ()
        with self.assertRaisesRegex(ValueError, "missing persisted D03 receipt binding"):
            tia.generate_report_as(
                context, request_id=request.request_id,
                business_id="BUS-001", generated_at="2026-12-11T12:04:00+00:00",
            )
        binding_repository.list_for_business = lambda *, business_id, limit=500: tuple(
            replace(item, scope=Scope("GRP-001", "COMP-001", "BUS-OTHER"))
            for item in original_list_for_business(business_id=business_id, limit=limit)
        )
        with self.assertRaisesRegex(ValueError, "exact report Business scope"):
            tia.generate_report_as(
                context, request_id=request.request_id,
                business_id="BUS-001", generated_at="2026-12-11T12:05:00+00:00",
            )
        binding_repository.list_for_business = original_list_for_business
        with self.repository.transaction():
            report_count_after_binding_faults = len(
                composition.repositories["reports"].list_for_request(
                    request.request_id, business_id=scope.business_id,
                )
            )
        self.assertEqual(report_count_before_binding_faults, report_count_after_binding_faults)
        assert_connection_idle("after missing/cross-Business report binding rejection")

        # Active project version drift is also detected after byte read-back.
        def advance_project_during_byte_read():
            project_before_race = d03_repository.get(
                "project", "D03-PROJECT-PG-001",
            )
            d03_repository.save(
                "project",
                replace(project_before_race, version=project_before_race.version + 1),
                expected_version=project_before_race.version,
            )

        d03_document_storage.on_read = advance_project_during_byte_read
        with self.assertRaisesRegex(
            TIAEvidenceD03ReceiptBindingReadError,
            "D03 active project changed during receipt verification",
        ):
            tia.analyze_offers_and_assess_as(
                context,
                scenarios=(second_scenario,),
                analyzed_at=NOW,
                operational_inputs=second_inputs,
                assessed_at=NOW,
                input_provenance=evidence_recovered_analysis.input_provenance,
            )
        self.assertEqual(3, d03_repository.get("project", "D03-PROJECT-PG-001").version)
        with self.repository.transaction():
            bindings_after_project_race = binding_repository.list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            analyses_after_project_race = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
            reports_after_project_race = composition.repositories["reports"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {binding_id, revised_binding_id, recovered_binding_id, evidence_recovered_binding_id},
            {item.binding_id for item in bindings_after_project_race},
        )
        self.assertEqual(
            {
                first_analysis_id, prior_analysis.analysis_id,
                revised_analysis.analysis_id, recovered_analysis.analysis_id,
                evidence_recovered_analysis.analysis_id,
            },
            {item.analysis_id for item in analyses_after_project_race},
        )
        self.assertEqual(report_count_before_binding_faults, len(reports_after_project_race))
        assert_connection_idle("after D03 active-project TOCTOU rejection")

        # The old immutable TIA project link still points to D03 project v2.
        # Renew the request version explicitly, then bind that exact version
        # to the current active D03 project v3.
        current_request = tia.get_trade_request_as(
            context, request_id=request.request_id, business_id=scope.business_id,
        )
        held_request = tia.transition_trade_request_as(
            context,
            request_id=request.request_id,
            business_id=scope.business_id,
            target=TradeRequestStatus.ON_HOLD,
            expected_version=current_request.version,
            occurred_at="2026-12-11T12:06:00+00:00",
        )
        # The new request version has no matching link yet. Reject before
        # consulting D03, persisting a binding, or appending analysis/report.
        d03_audit_count_before_stale_link = len(d03_audit_events)
        with self.assertRaisesRegex(
            TIAEvidenceD03ReceiptBindingReadError,
            "stale D03 project link",
        ):
            tia.analyze_offers_and_assess_as(
                context,
                scenarios=(second_scenario,),
                analyzed_at=NOW,
                operational_inputs=second_inputs,
                assessed_at=NOW,
                input_provenance=evidence_recovered_analysis.input_provenance,
            )
        self.assertEqual(d03_audit_count_before_stale_link, len(d03_audit_events))
        with self.repository.transaction():
            bindings_after_stale_link = binding_repository.list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            analyses_after_stale_link = composition.repositories["commercial_analyses"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
            reports_after_stale_link = composition.repositories["reports"].list_for_request(
                request.request_id, business_id=scope.business_id,
            )
        self.assertEqual(
            {binding_id, revised_binding_id, recovered_binding_id, evidence_recovered_binding_id},
            {item.binding_id for item in bindings_after_stale_link},
        )
        self.assertEqual(
            {
                first_analysis_id, prior_analysis.analysis_id,
                revised_analysis.analysis_id, recovered_analysis.analysis_id,
                evidence_recovered_analysis.analysis_id,
            },
            {item.analysis_id for item in analyses_after_stale_link},
        )
        self.assertEqual(report_count_before_binding_faults, len(reports_after_stale_link))
        assert_connection_idle("after stale request-version/project-link rejection")

        prior_reports_before_link_renewal = (
            report, revised_report, recovered_report, evidence_recovered_report,
        )
        with self.connection.transaction():
            prior_report_snapshots_before_link_renewal = tuple(
                composition.repositories["reports"].get_for_business(
                    item.report_id, business_id=scope.business_id,
                )
                for item in prior_reports_before_link_renewal
            )
        renewed_request = tia.transition_trade_request_as(
            context,
            request_id=request.request_id,
            business_id=scope.business_id,
            target=TradeRequestStatus.IN_DISCOVERY,
            expected_version=held_request.version,
            occurred_at="2026-12-11T12:07:00+00:00",
        )
        self.assertEqual(current_request.version + 2, renewed_request.version)
        renewed_project_link = ResearchProjectLink(
            link_id="TIA-D03-LINK-PG-002",
            request_id=request.request_id,
            request_version=renewed_request.version,
            project_id="D03-PROJECT-PG-001",
            project_version=3,
            scope=scope,
            created_by=EMPLOYEE,
            created_at="2026-12-11T12:07:00+00:00",
        )
        with self.repository.transaction():
            project_links.create(renewed_project_link)
        assert_connection_idle("after exact renewed TIA-to-D03 project link")

        link_renewed_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=evidence_recovered_analysis.input_provenance,
        )
        link_renewed_analysis = link_renewed_combined.analysis
        link_renewed_binding_id = next(
            item for item in link_renewed_analysis.input_provenance
            if item.input_key == "freight"
        ).d03_receipt_binding_refs[0]
        with self.repository.transaction():
            link_renewed_binding_history = binding_repository.list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            project_link_history = project_links.list_for_request(
                request_id=request.request_id, scope=scope,
            )
        link_renewed_binding = next(
            item for item in link_renewed_binding_history
            if item.binding_id == link_renewed_binding_id
        )
        self.assertEqual(renewed_request.version, link_renewed_binding.tia_request_version)
        self.assertEqual("TIA-D03-LINK-PG-002", link_renewed_binding.tia_project_link_id)
        self.assertEqual(3, link_renewed_binding.d03_project_version)
        self.assertEqual(3, link_renewed_binding.d03_evidence_version)
        self.assertEqual(5, link_renewed_binding.d03_source_record_version)
        self.assertEqual(renewed_request.version, project_link_history[0].request_version)
        self.assertEqual(3, project_link_history[0].project_version)
        self.assertEqual(
            {2, 3},
            {item.project_version for item in project_link_history},
        )

        link_renewed_report = tia.generate_report_as(
            context, request_id=request.request_id,
            business_id="BUS-001", generated_at="2026-12-11T12:08:00+00:00",
        )
        link_renewed_section = next(
            section for section in link_renewed_report.sections
            if section.heading == "7C. Persisted Landed Cost & Profitability Outputs"
        )
        self.assertIn(link_renewed_binding_id, link_renewed_section.body)
        self.assertIn(f"request {request.request_id} v{renewed_request.version}", link_renewed_section.body)
        self.assertIn("project link TIA-D03-LINK-PG-002", link_renewed_section.body)
        self.assertIn("D03 project D03-PROJECT-PG-001 v3", link_renewed_section.body)
        with self.connection.transaction():
            prior_reports_after_link_renewal = tuple(
                composition.repositories["reports"].get_for_business(
                    item.report_id, business_id=scope.business_id,
                )
                for item in prior_reports_before_link_renewal
            )
        self.assertEqual(
            prior_report_snapshots_before_link_renewal,
            prior_reports_after_link_renewal,
        )
        assert_connection_idle("after immutable pre-renewal report history read-back")

        # An exact same-receipt retry reuses the existing immutable binding
        # snapshot rather than appending a duplicate binding identity.
        binding_count_before_exact_retry = len(link_renewed_binding_history)
        exact_retry_combined = tia.analyze_offers_and_assess_as(
            context,
            scenarios=(second_scenario,),
            analyzed_at=NOW,
            operational_inputs=second_inputs,
            assessed_at=NOW,
            input_provenance=link_renewed_analysis.input_provenance,
        )
        exact_retry_binding_id = next(
            item for item in exact_retry_combined.analysis.input_provenance
            if item.input_key == "freight"
        ).d03_receipt_binding_refs[0]
        with self.repository.transaction():
            binding_history_after_exact_retry = binding_repository.list_for_tia_evidence(
                freight_evidence.evidence_id, business_id=scope.business_id,
            )
            persisted_link_renewed_report = composition.repositories["reports"].get_for_business(
                link_renewed_report.report_id, business_id=scope.business_id,
            )
        self.assertEqual(link_renewed_binding_id, exact_retry_binding_id)
        self.assertEqual(binding_count_before_exact_retry, len(binding_history_after_exact_retry))
        self.assertEqual(link_renewed_binding_history, binding_history_after_exact_retry)
        self.assertEqual(link_renewed_report, persisted_link_renewed_report)
        assert_connection_idle("after exact same-receipt retry")

        self.assertTrue({
            "research.read",
            "research.source.model_processing_transfer.authorized",
            "research.evidence.object.read_back_verified",
        }.issubset({event["action"] for event in d03_audit_events}))
        actions = {
            event.action for event in self.repository.list_audit_events()
        }
        self.assertTrue({
            "tia.request.create",
            "tia.request.transition",
            "tia.discovery.run",
            "tia.counterparty.create",
            "tia.website.inspect",
            "tia.verification.record",
            "tia.rfq.create",
            "tia.rfq.submit_for_approval",
            "tia.offer.receive",
            "tia.analysis.run",
            "tia.operational_analysis.run",
            "tia.risk.review",
            "tia.report.generate",
        }.issubset(actions))
        self.connection.commit()


if __name__ == "__main__":
    unittest.main()
