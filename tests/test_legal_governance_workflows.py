"""Prepared final-batch acceptance tests for D05 legal/governance workflows."""
import sqlite3
import unittest
from dataclasses import replace
from group_foundation.models import Scope
from group_operating_systems.jurisdiction import ActivityJurisdictionContext, JurisdictionContextError
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.legal import (
    ContractRecord, ContractStatus, LegalEntityRecord, LegalEntityStatus,
    ComplianceObligation, ObligationStatus, SQLiteLegalRepository,
    LegalGovernanceApplicationService, LegalServiceError,
)


def _legal_actor(employee, principal):
    return TrustedRequestContext(
        principal=TrustedPrincipal(principal_id=principal,employee_id=employee,
            issuer="https://synthetic.invalid",subject=principal),
        authenticated_at="2026-11-28T10:00:00+00:00",
        authentication_method="synthetic_test_fixture",expires_at=1795860000,
        session_id="session:"+employee)


class _Context:
    def verify(self,context): return context


class _Authorizer:
    def require_scope(self,employee,permission,scope):
        if not employee or not permission or not isinstance(scope,Scope): raise PermissionError("denied")


class _EntityVerifier:
    def verify_registry_record(self,registration,*,jurisdiction_code,source_ref):
        return registration=="REG-001" and source_ref.startswith("https://registry.")


class _OfficialSource:
    def verify_official_source(self,source,*,jurisdiction_code):
        return source.startswith("https://official.")


class _Counterparty:
    def is_verified_counterparty(self,ref,*,scope,jurisdiction_code):
        return ref=="COUNTERPARTY-001" and isinstance(scope,Scope)


class _Qualified:
    def is_qualified_reviewer(self,employee,*,jurisdiction_code,review_type):
        return employee=="EMP-COUNSEL"


class _Approval:
    def verify_approved_request(self,ref,*,task_id,scope):
        return ref=="APR-OWNER-"+task_id


class _Signatory:
    def is_human_authorized_signatory(self,employee,*,legal_entity_ref,contract_type):
        return employee=="HUMAN-SIGNATORY"


class _Evidence:
    def verify_evidence(self,ref,*,scope,record_id): return ref.startswith("fixture://verified/")
    def verify_signed_contract(self,ref,*,scope,contract_id):
        if not self.verify_evidence(ref,scope=scope,record_id=contract_id): return None
        return {"signatory_employee_ref":"HUMAN-SIGNATORY","signed_at":"2026-11-27T12:00:00Z"}


class _Audit:
    def __init__(self): self.events=[]
    def record_legal_event(self,**event): self.events.append(event)
    def record_legal_read(self,**event): self.events.append(event)


class LegalGovernanceAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.scope=Scope("GRP-001",company_id="CO-001",business_id="BUS-001")
        self.repo=SQLiteLegalRepository(self.db)
        self.audit=_Audit()
        self.service=LegalGovernanceApplicationService(
            context_verifier=_Context(),authorizer=_Authorizer(),
            entity_verifier=_EntityVerifier(),official_source_verifier=_OfficialSource(),counterparty_verifier=_Counterparty(),
            qualified_reviewer=_Qualified(),approval_verifier=_Approval(),
            signatory_verifier=_Signatory(),evidence_verifier=_Evidence(),
            repository=self.repo,audit_sink=self.audit,transaction_context=lambda:self.db,
            permission_refs={
                "entity.create":"p.entity.create","entity.verify":"p.entity.verify","entity.activate":"p.entity.activate",
                "contract.create":"p.contract.create","contract.submit":"p.contract.submit",
                "contract.review":"p.contract.review","contract.approve":"p.contract.approve",
                "contract.record_execution":"p.contract.execute",
                "obligation.create":"p.obligation.create","obligation.review":"p.obligation.review",
                "obligation.activate":"p.obligation.activate","obligation.complete":"p.obligation.complete",
                "legal.read":"p.legal.read"},
            clock=lambda:"2026-11-28T15:00:00Z")

    def tearDown(self): self.db.close()

    def _persist_active_obligation(self, record):
        self.repo.create("obligation", record)
        reviewed = replace(
            record, status=ObligationStatus.REVIEWED,
            reviewed_by="EMP-COUNSEL", reviewed_at="2026-11-28T11:00:00Z",
            version=2,
        )
        self.repo.save("obligation", reviewed, expected_version=1)
        active = replace(
            reviewed, status=ObligationStatus.ACTIVE,
            owner_approval_ref=f"APR-OWNER-{record.obligation_id}", version=3,
        )
        self.repo.save("obligation", active, expected_version=2)

    def create_active_entity(self):
        draft=LegalEntityRecord("LE-001",self.scope,"Synthetic Legal Entity","EG",
            "limited_company","REG-001","TAX-REG-001","https://registry.example.invalid/entity/1",
            "EMP-LEGAL","2026-11-28T09:00:00Z")
        self.service.create_entity_draft(_legal_actor("EMP-LEGAL","p-legal"),draft,correlation_id="c1")
        with self.assertRaises(LegalServiceError):
            self.service.verify_entity(_legal_actor("EMP-LEGAL","p-legal"),"LE-001",correlation_id="c2")
        verified=self.service.verify_entity(_legal_actor("EMP-COUNSEL","p-counsel"),"LE-001",correlation_id="c3")
        self.assertEqual(verified.status,LegalEntityStatus.VERIFIED)
        return self.service.activate_entity(_legal_actor("EMP-OWNER","p-owner"),"LE-001",
            approval_ref="APR-OWNER-LE-001",correlation_id="c4")

    def test_entity_registry_requires_independent_verification_and_owner_activation(self):
        active=self.create_active_entity()
        self.assertEqual(active.status,LegalEntityStatus.ACTIVE)
        self.assertEqual(active.owner_approval_ref,"APR-OWNER-LE-001")

    def test_contract_review_approval_and_execution_are_separate_from_signing(self):
        self.create_active_entity()
        contract=ContractRecord("CTR-001",self.scope,"LE-001","COUNTERPARTY-001",
            "supplier_agreement","EG","Synthetic supplier agreement","fixture://contract/source",
            ("page:1:parties","page:4:payment_terms"),"EMP-LEGAL","2026-11-28T10:00:00Z")
        self.service.create_contract_draft(_legal_actor("EMP-LEGAL","p-legal"),contract,correlation_id="c5")
        pending=self.service.submit_contract(_legal_actor("EMP-LEGAL","p-legal"),"CTR-001",
            expected_version=1,correlation_id="c6")
        with self.assertRaises(LegalServiceError):
            self.service.review_contract(_legal_actor("EMP-LEGAL","p-legal"),"CTR-001",correlation_id="c7")
        reviewed=self.service.review_contract(_legal_actor("EMP-COUNSEL","p-counsel"),"CTR-001",correlation_id="c8")
        self.assertEqual(reviewed.status,ContractStatus.REVIEWED)
        approved=self.service.approve_contract(_legal_actor("EMP-OWNER","p-owner"),"CTR-001",
            approval_ref="APR-OWNER-CTR-001",correlation_id="c9")
        self.assertEqual(approved.status,ContractStatus.APPROVED)
        executed=self.service.record_contract_execution(_legal_actor("EMP-LEGAL","p-legal"),"CTR-001",
            execution_evidence_ref="fixture://verified/signed-contract/001",correlation_id="c10")
        self.assertEqual(executed.status,ContractStatus.EXECUTED)
        self.assertEqual(executed.signatory_employee_ref,"HUMAN-SIGNATORY")
        self.assertEqual(executed.signed_at,"2026-11-27T12:00:00Z")

    def test_compliance_obligation_requires_official_source_review_and_owner_approval(self):
        self.create_active_entity()
        obligation=ComplianceObligation("OBL-001",self.scope,"LE-001","EG",
            "annual_registry_return","Annual registry filing","Official registry",
            "https://official.example.invalid/rule","2026-01-01","2026-01-01",
            "2026-12-31T23:59:00Z","EMP-LEGAL","EMP-LEGAL","2026-11-28T10:00:00Z")
        self.service.create_obligation_draft(_legal_actor("EMP-LEGAL","p-legal"),obligation,correlation_id="c11")
        reviewed=self.service.review_obligation(_legal_actor("EMP-COUNSEL","p-counsel"),"OBL-001",correlation_id="c12")
        self.assertEqual(reviewed.status,ObligationStatus.REVIEWED)
        active=self.service.activate_obligation(_legal_actor("EMP-OWNER","p-owner"),"OBL-001",
            approval_ref="APR-OWNER-OBL-001",correlation_id="c13")
        self.assertEqual(active.status,ObligationStatus.ACTIVE)
        due=self.service.due_obligations(_legal_actor("EMP-LEGAL","p-legal"),self.scope,
            through_date="2027-01-01",correlation_id="c14")
        self.assertEqual(tuple(x.obligation_id for x in due),("OBL-001",))
        completed=self.service.complete_obligation(_legal_actor("EMP-LEGAL","p-legal"),"OBL-001",
            completion_evidence_ref="fixture://verified/filing-receipt/001",correlation_id="c15")
        self.assertEqual(completed.status,ObligationStatus.COMPLETED)

    def test_legal_records_are_isolated_by_exact_business_scope(self):
        self.create_active_entity()
        other=Scope("GRP-001",company_id="CO-001",business_id="BUS-002")
        self.assertEqual(self.repo.list_for_scope("entity",other),())

    def test_pending_cross_border_contract_cannot_be_approved_and_context_roundtrips(self):
        self.create_active_entity()
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "SA"),
            connection_type="cross-border contracting",
            evidence_refs=("contract:CTR-XB",),
        )
        contract = ContractRecord(
            "CTR-XB", self.scope, "LE-001", "COUNTERPARTY-001",
            "supplier_agreement", "EG", "Cross-border supplier agreement",
            "fixture://contract/xb", ("page:1:parties",), "EMP-LEGAL",
            "2026-11-28T10:00:00Z", jurisdiction_context=pending,
        )
        self.service.create_contract_draft(_legal_actor("EMP-LEGAL", "p-legal"), contract, correlation_id="xb1")
        self.service.submit_contract(_legal_actor("EMP-LEGAL", "p-legal"), "CTR-XB",
            expected_version=1, correlation_id="xb2")
        reviewed = self.service.review_contract(_legal_actor("EMP-COUNSEL", "p-counsel"),
            "CTR-XB", correlation_id="xb3")
        self.assertEqual(reviewed.jurisdiction_context, pending)
        restored = self.repo.get("contract", "CTR-XB")
        self.assertEqual(restored.jurisdiction_context, pending)
        with self.assertRaisesRegex(LegalServiceError, "Cross-border jurisdiction review"):
            self.service.approve_contract(_legal_actor("EMP-OWNER", "p-owner"), "CTR-XB",
                approval_ref="APR-OWNER-CTR-XB", correlation_id="xb4")

    def test_pending_cross_border_obligation_cannot_be_activated(self):
        self.create_active_entity()
        pending = ActivityJurisdictionContext.cross_border_pending(
            country_codes=("EG", "AE"),
            connection_type="cross-border regulatory activity",
            evidence_refs=("official-source:OBL-XB",),
        )
        obligation = ComplianceObligation(
            "OBL-XB", self.scope, "LE-001", "EG", "cross_border_reporting",
            "Cross-border reporting review", "Official registry",
            "https://official.example.invalid/cross-border", "2026-01-01",
            "2026-01-01", "2026-12-31T23:59:00Z", "EMP-LEGAL", "EMP-LEGAL",
            "2026-11-28T10:00:00Z", jurisdiction_context=pending,
        )
        self.service.create_obligation_draft(_legal_actor("EMP-LEGAL", "p-legal"),
            obligation, correlation_id="xb5")
        self.service.review_obligation(_legal_actor("EMP-COUNSEL", "p-counsel"),
            "OBL-XB", correlation_id="xb6")
        restored = self.repo.get("obligation", "OBL-XB")
        self.assertEqual(restored.jurisdiction_context, pending)
        with self.assertRaisesRegex(LegalServiceError, "Cross-border jurisdiction review"):
            self.service.activate_obligation(_legal_actor("EMP-OWNER", "p-owner"), "OBL-XB",
                approval_ref="APR-OWNER-OBL-XB", correlation_id="xb7")

    def test_legal_activity_country_must_be_explicit_in_context(self):
        with self.assertRaises(JurisdictionContextError):
            ContractRecord(
                "CTR-INVALID", self.scope, "LE-001", "COUNTERPARTY-001",
                "supplier_agreement", "SA", "Invalid implicit foreign contract",
                "fixture://contract/invalid", ("page:1",), "EMP-LEGAL",
                "2026-11-28T10:00:00Z",
            )


    def test_due_obligations_denial_occurs_before_read_audit(self):
        class _Deny:
            def require_scope(self,employee,permission,scope):
                raise PermissionError("legal read denied")
        self.service.authorizer=_Deny()
        with self.assertRaisesRegex(PermissionError,"legal read denied"):
            self.service.due_obligations(_legal_actor("EMP-LEGAL","p-legal"),self.scope,
                through_date="2027-01-01",correlation_id="legal-read-denied")
        self.assertEqual(self.audit.events,[])


    def test_due_obligations_read_audit_failure_is_propagated(self):
        class _FailingAudit:
            def record_legal_read(self,**event):
                raise RuntimeError("legal read audit unavailable")
        self.service.audit_sink=_FailingAudit()
        with self.assertRaisesRegex(RuntimeError,"legal read audit unavailable"):
            self.service.due_obligations(_legal_actor("EMP-LEGAL","p-legal"),self.scope,
                through_date="2027-01-01",correlation_id="legal-read-audit-failure")

    def test_due_obligations_filters_before_bound_and_fails_closed_on_overflow(self):
        for index in range(501):
            record = ComplianceObligation(
                f"OBL-{index:04d}", self.scope, "LE-001", "EG",
                "annual_registry_return", "Annual registry filing", "Official registry",
                "https://official.example.invalid/rule", "2026-01-01", "2026-01-01",
                "2026-12-31T23:59:00Z", "EMP-LEGAL", "EMP-LEGAL",
                "2026-11-28T10:00:00Z",
            )
            self._persist_active_obligation(record)
        with self.assertRaisesRegex(LegalServiceError, "no partial result"):
            self.service.due_obligations(
                _legal_actor("EMP-LEGAL", "p-legal"), self.scope,
                through_date="2027-01-01", correlation_id="legal-overflow",
            )
        self.assertEqual(self.audit.events[-1]["result_count"], 501)

    def test_due_obligations_does_not_hide_due_rows_behind_non_due_rows(self):
        for index in range(500):
            record = ComplianceObligation(
                f"OBL-FUTURE-{index:04d}", self.scope, "LE-001", "EG",
                "annual_registry_return", "Future filing", "Official registry",
                "https://official.example.invalid/rule", "2026-01-01", "2026-01-01",
                "2030-12-31T23:59:00Z", "EMP-LEGAL", "EMP-LEGAL",
                "2026-11-28T10:00:00Z", status=ObligationStatus.ACTIVE,
                reviewed_by="EMP-COUNSEL", reviewed_at="2026-11-28T11:00:00Z",
                owner_approval_ref=f"APR-OWNER-FUTURE-{index:04d}",
            )
            self.repo.create("obligation", record)
        due_record = ComplianceObligation(
            "OBL-DUE-LAST", self.scope, "LE-001", "EG",
            "annual_registry_return", "Due filing", "Official registry",
            "https://official.example.invalid/rule", "2026-01-01", "2026-01-01",
            "2026-12-31T23:59:00Z", "EMP-LEGAL", "EMP-LEGAL",
            "2026-11-28T10:00:00Z",
        )
        self._persist_active_obligation(due_record)
        result = self.service.due_obligations(
            _legal_actor("EMP-LEGAL", "p-legal"), self.scope,
            through_date="2027-01-01", correlation_id="legal-filter-before-limit",
        )
        self.assertEqual(tuple(item.obligation_id for item in result), ("OBL-DUE-LAST",))


if __name__=="__main__":
    unittest.main()
