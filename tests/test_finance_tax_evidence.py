"""Batch acceptance cases for jurisdiction-scoped tax evidence; no tax advice."""
import sqlite3
import unittest
from dataclasses import replace
from group_foundation.models import Scope
from group_operating_systems.finance.tax import TaxRuleEvidence, TaxRuleStatus
from group_operating_systems.finance.tax_repository import SQLiteTaxEvidenceRepository, TaxEvidenceConflict
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError


class TaxEvidenceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.repo=SQLiteTaxEvidenceRepository(self.db)
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.record=TaxRuleEvidence(
            "TAX-EVD-001",self.scope,"EG","LEGAL-ENTITY-UNCONFIRMED",
            "TAX-REG-UNCONFIRMED","commercial_trading","VAT","2026",
            "Official provision ref",(("standard_rate","source-extracted-not-populated"),),
            "https://official.example.invalid/tax","Official tax authority",
            "2026-01-01","2026-11-28T10:00:00Z","2026-01-01",None,
            "EMP-003","2026-11-28T10:00:00Z")

    def tearDown(self): self.db.close()

    def test_tax_rule_requires_exact_jurisdiction_entity_and_period(self):
        self.repo.create(self.record)
        self.assertEqual(self.repo.get(self.record.rule_id),self.record)
        self.assertEqual(self.repo.list_for_scope(self.scope,jurisdiction_code="EG",
            legal_entity_ref="LEGAL-ENTITY-UNCONFIRMED",tax_period="2026"),(self.record,))

    def test_activation_requires_independent_review(self):
        with self.assertRaisesRegex(ValueError,"reviewer and timestamp"):
            replace(self.record,status=TaxRuleStatus.ACTIVE)

    def test_active_rule_requires_dated_official_source(self):
        reviewed=replace(self.record,status=TaxRuleStatus.REVIEWED,
            reviewed_by="EMP-ACCOUNTANT",reviewed_at="2026-11-29T10:00:00Z",version=2)
        with self.assertRaisesRegex(ValueError,"dated official source"):
            replace(reviewed,status=TaxRuleStatus.ACTIVE,source_published_at=None,
                approval_ref="APR-OWNER",version=3)

    def test_tax_provenance_and_entity_scope_cannot_be_mutated(self):
        self.repo.create(self.record)
        altered=replace(self.record,legal_entity_ref="DIFFERENT-ENTITY",version=2)
        with self.assertRaises(TaxEvidenceConflict):
            self.repo.save(altered,expected_version=1)

from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.finance.tax_service import TaxEvidenceApplicationService, TaxEvidenceServiceError


def trusted(employee, principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal, employee_id=employee,
            issuer="https://synthetic.invalid", subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795860000, session_id="session:"+employee)


class _Verifier:
    def verify(self, context): return context


class _Authorizer:
    def require_scope(self, employee, permission, scope):
        if not employee or not permission or not isinstance(scope, Scope):
            raise PermissionError("denied")


class _EntityVerifier:
    def verify_registered_entity(self, entity, registration, *, scope, jurisdiction_code):
        return entity == "LEGAL-ENTITY-UNCONFIRMED" and registration == "TAX-REG-UNCONFIRMED"


class _SourceVerifier:
    def verify_official_source(self, source, *, jurisdiction_code):
        return source.startswith("https://official.")


class _QualifiedReviewer:
    def is_qualified_reviewer(self, employee, *, jurisdiction_code, tax_type):
        return employee == "EMP-ACCOUNTANT"


class _ApprovalVerifier:
    def verify_approved_request(self, approval_ref, *, task_id, scope):
        return approval_ref == "APR-OWNER-001" and task_id == "TAX-EVD-001"


class _Audit:
    def __init__(self): self.events=[]
    def record_tax_evidence_event(self, **event): self.events.append(event)
    def record_tax_evidence_read(self, **event): self.events.append(event)


class TaxEvidenceServiceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.repo=SQLiteTaxEvidenceRepository(self.db)
        self.audit=_Audit()
        self.service=TaxEvidenceApplicationService(
            context_verifier=_Verifier(),authorizer=_Authorizer(),
            entity_verifier=_EntityVerifier(),source_verifier=_SourceVerifier(),
            qualified_reviewer=_QualifiedReviewer(),approval_verifier=_ApprovalVerifier(),
            repository=self.repo,audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={"tax.evidence.create":"p.create","tax.evidence.review":"p.review",
                "tax.evidence.activate":"p.activate","tax.evidence.read":"p.read"},
            clock=lambda:"2026-11-29T10:00:00Z")
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")

    def tearDown(self): self.db.close()

    def draft(self):
        return TaxRuleEvidence("TAX-EVD-001",self.scope,"EG","LEGAL-ENTITY-UNCONFIRMED",
            "TAX-REG-UNCONFIRMED","commercial_trading","VAT","2026","Provision 1",
            (("rate","source-extracted-value"),),"https://official.example.invalid/rule",
            "Official tax authority","2026-01-01","2026-11-28T10:00:00Z",
            "2026-01-01",None,"EMP-PREPARER","2026-11-28T10:00:00Z")

    def test_tax_evidence_requires_independent_qualified_review_and_owner_activation(self):
        draft=self.service.create_draft(trusted("EMP-PREPARER","p-preparer"),self.draft(),correlation_id="c1")
        with self.assertRaises(TaxEvidenceServiceError):
            self.service.review(trusted("EMP-PREPARER","p-preparer"),draft.rule_id,correlation_id="c2")
        reviewed=self.service.review(trusted("EMP-ACCOUNTANT","p-accountant"),draft.rule_id,correlation_id="c3")
        self.assertEqual(reviewed.status,TaxRuleStatus.REVIEWED)
        active=self.service.activate(trusted("EMP-OWNER","p-owner"),draft.rule_id,
            approval_ref="APR-OWNER-001",correlation_id="c4")
        self.assertEqual(active.status,TaxRuleStatus.ACTIVE)
        self.assertEqual(active.approval_ref,"APR-OWNER-001")
        self.assertEqual(len(self.audit.events),3)

    def test_tax_activation_without_owner_approval_is_denied(self):
        draft=self.service.create_draft(trusted("EMP-PREPARER","p-preparer"),self.draft(),correlation_id="c1")
        self.service.review(trusted("EMP-ACCOUNTANT","p-accountant"),draft.rule_id,correlation_id="c2")
        with self.assertRaises(TaxEvidenceServiceError):
            self.service.activate(trusted("EMP-OWNER","p-owner"),draft.rule_id,
                approval_ref="wrong-approval",correlation_id="c3")

    def test_tax_evidence_preserves_pending_cross_border_context_and_blocks_activation(self):
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="cross-border taxable activity",
            evidence_refs=("activity:ACT-XB", "official-source:SRC-XB"),
        )
        from dataclasses import replace
        record = replace(self.draft(), jurisdiction_context=pending)
        created = self.service.create_draft(
            trusted("EMP-PREPARER", "p-preparer"), record, correlation_id="xb1"
        )
        restored = self.repo.get(created.rule_id)
        self.assertEqual(restored.jurisdiction_context, pending)
        self.service.review(
            trusted("EMP-ACCOUNTANT", "p-accountant"), created.rule_id, correlation_id="xb2"
        )
        with self.assertRaisesRegex(TaxEvidenceServiceError, "Cross-border jurisdiction review"):
            self.service.activate(
                trusted("EMP-OWNER", "p-owner"), created.rule_id,
                approval_ref="APR-OWNER-001", correlation_id="xb3"
            )

    def test_tax_rule_cannot_claim_foreign_jurisdiction_without_activity_context(self):
        from dataclasses import replace
        with self.assertRaises(JurisdictionContextError):
            replace(self.draft(), jurisdiction_code="SA")

    def test_tax_rule_read_denial_occurs_before_read_audit(self):
        self.service.create_draft(
            trusted("EMP-PREPARER", "p-preparer"), self.draft(), correlation_id="read-setup"
        )
        self.audit.events.clear()

        class _Deny:
            def require_scope(self, employee, permission, scope):
                raise PermissionError("tax evidence read denied")

        self.service.authorizer = _Deny()
        with self.assertRaisesRegex(PermissionError, "tax evidence read denied"):
            self.service.list_rules(
                trusted("EMP-READER", "p-reader"), self.scope,
                jurisdiction_code="EG", legal_entity_ref="LEGAL-ENTITY-UNCONFIRMED",
                tax_period="2026", correlation_id="tax-read-denied",
            )
        self.assertEqual(self.audit.events, [])

    def test_tax_rule_read_audit_failure_is_propagated(self):
        self.service.create_draft(
            trusted("EMP-PREPARER", "p-preparer"), self.draft(), correlation_id="read-setup"
        )

        class _FailingAudit:
            def record_tax_evidence_read(self, **event):
                raise RuntimeError("tax evidence read audit unavailable")

        self.service.audit_sink = _FailingAudit()
        with self.assertRaisesRegex(RuntimeError, "tax evidence read audit unavailable"):
            self.service.list_rules(
                trusted("EMP-READER", "p-reader"), self.scope,
                jurisdiction_code="EG", legal_entity_ref="LEGAL-ENTITY-UNCONFIRMED",
                tax_period="2026", correlation_id="tax-read-audit-failure",
            )


if __name__=="__main__":
    unittest.main()
