"""Acceptance tests for the Owner-only final venture decision gate."""
import sqlite3
import unittest
from decimal import Decimal

from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_evaluation_report import (
    REQUIRED_REPORT_SECTIONS, VentureEvaluationClaim, VentureEvaluationReport,
    VentureRecommendation, VentureReportSection, ClaimClassification,
)
from group_operating_systems.strategy.venture_owner_decision import (
    OwnerVentureDecision, SQLiteVentureOwnerDecisionRepository,
    VentureOwnerDecisionApplicationService, VentureOwnerDecisionConflict,
    VentureOwnerDecisionError,
)


class ContextVerifier:
    def verify(self, context):
        return context


class ReportRepository:
    def __init__(self, report):
        self.report = report

    def get(self, report_id):
        if report_id != self.report.report_id:
            raise KeyError(report_id)
        return self.report


class Audit:
    def __init__(self):
        self.events = []
        self.reads = []

    def record_strategy_event(self, **event):
        self.events.append(event)

    def record_strategy_read(self, **event):
        self.reads.append(event)


def actor(principal_id="OWNER", employee_id="EMP-OWNER"):
    return TrustedRequestContext(
        principal=TrustedPrincipal(
            principal_id=principal_id, employee_id=employee_id,
            issuer="https://synthetic.invalid", subject=principal_id,
        ),
        authenticated_at="2026-11-29T09:00:00+00:00",
        authentication_method="synthetic_test_fixture",
        expires_at=1795950000, session_id="session-" + principal_id,
    )


def make_report(*, vetoes=(), recommendation=VentureRecommendation.PROCEED, pilot_criteria=()):
    scope = Scope("GRP-001", company_id="CO-001", business_id="BUS-HOLDING")
    claim = VentureEvaluationClaim(
        "CLM-001", "A sourced fact", ClaimClassification.SOURCED_FACT,
        evidence_refs=("EV-001",),
    )
    sections = tuple(
        VentureReportSection(
            section_key=key, narrative="Assessment " + key,
            claim_refs=("CLM-001",), evidence_refs=("EV-001",),
            assumptions=(), unknowns=("Unknown",),
            confidence=Decimal("0.7"),
            confidence_rationale="Partial evidence remains.",
            source_quality_notes="Corroboration required.",
            source_freshness_notes="Refresh before execution.",
        )
        for key in REQUIRED_REPORT_SECTIONS
    )
    return VentureEvaluationReport(
        report_id="VER-001", plan_id="VEP-001", venture_brief_id="VBI-001",
        scope=scope, recommendation=recommendation,
        recommendation_rationale="Synthetic report rationale.",
        sections=sections, claims=(claim,),
        department_output_refs=(("D01", ("OUT-D01",)), ("D03", ("OUT-D03",)),
                                ("D05", ("OUT-D05",)), ("D06", ("OUT-D06",)),
                                ("D07", ("OUT-D07",))),
        independent_review_ref="REV-001",
        independent_reviewer_employee_ref="EMP-REVIEWER",
        preparer_employee_refs=("EMP-PREPARER",),
        critical_vetoes=tuple(vetoes),
        pilot_success_criteria=tuple(pilot_criteria),
    )


class VentureOwnerDecisionTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.report = make_report()
        self.audit = Audit()
        self.repo = SQLiteVentureOwnerDecisionRepository(self.db)
        self.service = VentureOwnerDecisionApplicationService(
            context_verifier=ContextVerifier(),
            report_repository=ReportRepository(self.report),
            repository=self.repo, audit_sink=self.audit,
            transaction_context=lambda: self.db,
            owner_principal_id="OWNER",
            clock=lambda: "2026-11-29T10:00:00Z",
        )

    def tearDown(self):
        self.db.close()

    def record(self, **kwargs):
        args = {
            "decision": OwnerVentureDecision.APPROVE_PROCEED,
            "rationale": "Owner approves proceeding to the next separately gated stage.",
            "correlation_id": "owner-decision-test",
        }
        args.update(kwargs)
        return self.service.record(actor(), "VER-001", **args)

    def test_only_enrolled_owner_can_record_final_decision(self):
        with self.assertRaises(PermissionError):
            self.service.record(
                actor("principal-strategy", "EMP-STRATEGY"), "VER-001",
                decision="approve_proceed", rationale="Not the Owner.",
                correlation_id="denied",
            )
        self.assertEqual(self.repo.list_for_scope(self.report.scope), ())

    def test_owner_decision_is_immutable_and_never_authorizes_execution(self):
        record = self.record()
        self.assertEqual(record.decided_by_principal_id, "OWNER")
        self.assertEqual(record.decision, OwnerVentureDecision.APPROVE_PROCEED)
        self.assertFalse(record.task_dispatch_authorized)
        self.assertFalse(record.spend_authorized)
        self.assertFalse(record.company_formation_authorized)
        self.assertFalse(record.external_commitments_authorized)
        self.assertEqual(self.audit.events[0]["action"], "venture_owner_decision.recorded")
        loaded = self.service.get(actor(), "VER-001", correlation_id="read")
        self.assertEqual(loaded, record)

    def test_only_one_final_decision_can_be_recorded_per_report(self):
        self.record()
        with self.assertRaises(VentureOwnerDecisionConflict):
            self.record()

    def test_divergence_from_recommendation_requires_override_reason(self):
        with self.assertRaises(VentureOwnerDecisionError):
            self.record(decision=OwnerVentureDecision.REJECT)
        record = self.record(
            decision=OwnerVentureDecision.REJECT,
            override_reason="Owner rejects due to strategic portfolio priorities.",
        )
        self.assertEqual(record.override_reason, "Owner rejects due to strategic portfolio priorities.")

    def test_critical_veto_requires_explicit_risk_acceptance_for_approval(self):
        self.service.report_repository.report = make_report(vetoes=("Licensing barrier",))
        with self.assertRaises(VentureOwnerDecisionError):
            self.record()
        record = self.record(
            risk_acceptance=True,
            risk_acceptance_rationale="Owner accepts the specifically described licensing risk for further investigation only.",
        )
        self.assertTrue(record.risk_acceptance)

    def test_risk_acceptance_is_rejected_when_no_critical_veto_exists(self):
        with self.assertRaises(VentureOwnerDecisionError):
            self.record(
                risk_acceptance=True,
                risk_acceptance_rationale="No critical veto was recorded.",
            )

    def test_limited_pilot_requires_success_and_stop_criteria(self):
        self.service.report_repository.report = make_report(
            recommendation=VentureRecommendation.LIMITED_PILOT,
        )
        with self.assertRaises(VentureOwnerDecisionError):
            self.record(decision=OwnerVentureDecision.APPROVE_LIMITED_PILOT)
        self.service.report_repository.report = make_report(
            recommendation=VentureRecommendation.LIMITED_PILOT,
            pilot_criteria=("At least five paid pilot customers", "Stop if contribution stays negative"),
        )
        record = self.record(decision=OwnerVentureDecision.APPROVE_LIMITED_PILOT)
        self.assertEqual(record.decision, OwnerVentureDecision.APPROVE_LIMITED_PILOT)

    def test_sqlite_reopen_preserves_decision(self):
        record = self.record()
        self.db.commit()
        reopened = sqlite3.connect(":memory:")
        self.db.backup(reopened)
        repo = SQLiteVentureOwnerDecisionRepository(reopened)
        self.assertEqual(repo.get_for_report("VER-001"), record)
        reopened.close()


if __name__ == "__main__":
    unittest.main()
