"""HTTP tests for authenticated, non-dispatch venture evaluation plan routes."""
import sqlite3
import unittest

from fastapi.testclient import TestClient

from ai_group_api.app import create_app
from ai_group_api.google_auth import CSRF_COOKIE_NAME, SESSION_COOKIE_NAME
from group_foundation.models import Scope
from group_foundation.trusted_identity import TrustedPrincipal, TrustedRequestContext
from group_operating_systems.strategy.venture_intake import (
    SQLiteVentureIntakeRepository, VentureIntakeApplicationService,
)
from group_operating_systems.strategy.venture_evaluation import (
    SQLiteVentureEvaluationPlanRepository, VentureEvaluationApplicationService,
)
from group_operating_systems.strategy.venture_classification import (
    SQLiteVentureClassificationRepository, VentureClassificationApplicationService,
)


class FakeFoundation:
    def __init__(self):
        self.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="principal-owner", employee_id="EMP-OWNER",
                issuer="https://synthetic.invalid", subject="owner-subject",
            ),
            authenticated_at="2026-11-29T09:00:00+00:00",
            authentication_method="synthetic_test_fixture",
            expires_at=1795950000, session_id="s" * 32,
        )

    def resume_session(self, session_id):
        if session_id != "s" * 32:
            raise ValueError("invalid session")
        return self.context

    def verify_csrf_token(self, session_id, token):
        return session_id == "s" * 32 and token == "c" * 43


class ContextVerifier:
    def verify(self, context):
        return context


class Authorizer:
    def require_scope(self, employee, permission, scope):
        if employee != "EMP-OWNER" or not permission or not isinstance(scope, Scope):
            raise PermissionError("denied")


class Audit:
    def __init__(self):
        self.events = []
        self.reads = []

    def record_strategy_event(self, **event):
        self.events.append(event)

    def record_strategy_read(self, **event):
        self.reads.append(event)


class VentureEvaluationApiTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.foundation = FakeFoundation()
        self.intake_audit = Audit()
        self.evaluation_audit = Audit()
        self.intake = VentureIntakeApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            repository=SQLiteVentureIntakeRepository(self.db),
            audit_sink=self.intake_audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_intake.create",
                "read": "strategy.venture_intake.read",
                "update": "strategy.venture_intake.update",
            },
            clock=lambda: "2026-11-29T10:00:00Z",
        )
        self.evaluation = VentureEvaluationApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            repository=SQLiteVentureEvaluationPlanRepository(self.db),
            audit_sink=self.evaluation_audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_evaluation.create",
                "read": "strategy.venture_evaluation.read",
            },
        )
        self.classification_audit = Audit()
        self.classification = VentureClassificationApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            repository=SQLiteVentureClassificationRepository(self.db),
            intake_service=self.intake, audit_sink=self.classification_audit,
            transaction_context=lambda: self.db,
            permission_refs={
                "classify": "strategy.venture_classification.classify",
                "read": "strategy.venture_classification.read",
            },
            clock=lambda: "2026-11-29T10:30:00Z",
        )
        self.app = create_app(
            foundation_application=self.foundation,
            venture_intake_service=self.intake,
            venture_classification_service=self.classification,
            venture_evaluation_service=self.evaluation,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)
        self.headers = {"x-csrf-token": "c" * 43}

    def tearDown(self):
        self.client.close()
        self.db.close()

    def _ready_brief(self, *, classify=True, classification_payload=None):
        created = self.client.post(
            "/api/v1/strategy/venture-intakes",
            headers=self.headers,
            json={
                "scope": {"group_id": "GRP-001"},
                "title": "Digital B2B service",
                "initial_description": "A synthetic idea for API acceptance.",
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        brief_id = created.json()["brief_id"]
        ready = self.client.patch(
            f"/api/v1/strategy/venture-intakes/{brief_id}",
            headers=self.headers,
            json={
                "expected_version": 1,
                "status": "ready_for_discovery",
                "problem_hypothesis": "Problem",
                "target_customer_hypothesis": "Customer",
                "proposed_solution_hypothesis": "Solution",
                "geography_hypothesis": "Geography",
                "revenue_hypothesis": "Revenue",
            },
        )
        self.assertEqual(ready.status_code, 200, ready.text)
        if classify:
            classified = self.client.post(
                f"/api/v1/strategy/venture-intakes/{brief_id}/classification",
                headers=self.headers,
                json=classification_payload or {
                    "recurring_value_delivery": True,
                    "repeatable_revenue_model": True,
                    "assumptions": ["Revenue recurrence is a hypothesis, not a validated fact."],
                    "unknowns": ["Retention remains unvalidated."],
                },
            )
            self.assertEqual(classified.status_code, 201, classified.text)
            if classification_payload is None:
                self.assertEqual(classified.json()["recommendation"], "continuing_operating_business")
            self.assertFalse(classified.json()["provisioning_authorized"])
        return brief_id

    def test_evaluation_routes_require_both_services_and_foundation(self):
        paths = {route.path for route in create_app().routes}
        self.assertNotIn(
            "/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans", paths,
        )
        with self.assertRaises(ValueError):
            create_app(
                foundation_application=self.foundation,
                venture_evaluation_service=self.evaluation,
            )

    def test_ready_intake_builds_persisted_non_dispatch_plan(self):
        brief_id = self._ready_brief()
        response = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            headers=self.headers,
            json={"venture_kind": "Digital B2B service", "tags": ["software", "b2b_sales"]},
        )
        self.assertEqual(response.status_code, 201, response.text)
        plan = response.json()
        classification = self.client.get(
            f"/api/v1/strategy/venture-intakes/{brief_id}/classification",
        ).json()
        self.assertEqual(plan["venture_brief_id"], brief_id)
        self.assertEqual(plan["classification_id"], classification["classification_id"])
        self.assertIn("D07", plan["selected_departments"])
        self.assertIn("D02", plan["selected_departments"])
        self.assertIn("D08", plan["selected_departments"])
        self.assertFalse(plan["dispatch_authorized"])
        self.assertFalse(plan["independent_review"]["required"])

        fetched = self.client.get(
            f"/api/v1/strategy/venture-evaluation-plans/{plan['plan_id']}"
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["plan_id"], plan["plan_id"])

        listed = self.client.get(
            "/api/v1/strategy/venture-evaluation-plans",
            params={"group_id": "GRP-001"},
        )
        self.assertEqual(listed.status_code, 200, listed.text)
        self.assertEqual(listed.json()["count"], 1)

    def test_classification_routes_require_csrf_and_return_explainable_recommendation(self):
        brief_id = self._ready_brief()
        fetched = self.client.get(
            f"/api/v1/strategy/venture-intakes/{brief_id}/classification",
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["version"], 1)
        denied = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/classification",
            json={"finite_objective": True},
        )
        self.assertEqual(denied.status_code, 403)

    def test_bounded_project_is_not_routed_into_continuing_business_evaluation(self):
        brief_id = self._ready_brief(
            classification_payload={
                "finite_objective": True,
                "defined_deliverables": True,
                "closure_or_handoff_criteria": True,
            },
        )
        response = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            headers=self.headers,
            json={"venture_kind": "Finite internal migration", "tags": []},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"],
            "venture_classification_not_eligible_for_business_evaluation",
        )

    def test_evaluation_requires_classification_first(self):
        brief_id = self._ready_brief(classify=False)
        response = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            headers=self.headers,
            json={"venture_kind": "Digital B2B service", "tags": []},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "venture_intake_not_classified")

    def test_non_ready_intake_cannot_start_evaluation(self):
        created = self.client.post(
            "/api/v1/strategy/venture-intakes", headers=self.headers,
            json={"scope": {"group_id": "GRP-001"}, "title": "Idea", "initial_description": "Description"},
        )
        brief_id = created.json()["brief_id"]
        response = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            headers=self.headers, json={"venture_kind": "Generic", "tags": []},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["detail"], "venture_intake_not_ready_for_discovery")

    def test_plan_creation_requires_csrf_and_reads_require_session(self):
        brief_id = self._ready_brief()
        denied = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            json={"venture_kind": "Generic", "tags": []},
        )
        self.assertEqual(denied.status_code, 403)
        self.client.cookies.delete(SESSION_COOKIE_NAME)
        denied_read = self.client.get(
            "/api/v1/strategy/venture-evaluation-plans", params={"group_id": "GRP-001"},
        )
        self.assertEqual(denied_read.status_code, 401)


if __name__ == "__main__":
    unittest.main()


class ReviewVerifier:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.calls = []

    def verify_independent_review(self, **request):
        self.calls.append(request)
        return self.accepted


class ReportArtifactVerifier:
    def verify_report_artifacts(self, **request):
        return True


class VentureReportApiTests(VentureEvaluationApiTests):
    def setUp(self):
        super().setUp()
        from group_operating_systems.strategy.venture_evaluation_report import (
            SQLiteVentureEvaluationReportRepository,
            VentureEvaluationReportApplicationService,
        )
        self.review_verifier = ReviewVerifier()
        self.report_audit = Audit()
        self.report_service = VentureEvaluationReportApplicationService(
            context_verifier=ContextVerifier(), authorizer=Authorizer(),
            repository=SQLiteVentureEvaluationReportRepository(self.db),
            audit_sink=self.report_audit, transaction_context=lambda: self.db,
            permission_refs={
                "create": "strategy.venture_evaluation_report.create",
                "read": "strategy.venture_evaluation_report.read",
            },
            review_verifier=self.review_verifier,
            artifact_verifier=ReportArtifactVerifier(),
            owner_principal_id="principal-owner",
        )
        self.client.close()
        self.app = create_app(
            foundation_application=self.foundation,
            venture_intake_service=self.intake,
            venture_classification_service=self.classification,
            venture_evaluation_service=self.evaluation,
            venture_evaluation_report_service=self.report_service,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)

    def _plan_id(self):
        brief_id = self._ready_brief()
        response = self.client.post(
            f"/api/v1/strategy/venture-intakes/{brief_id}/evaluation-plans",
            headers=self.headers,
            json={"venture_kind": "General service", "tags": []},
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["plan_id"]

    def _report_payload(self):
        from group_operating_systems.strategy.venture_evaluation_report import REQUIRED_REPORT_SECTIONS
        plan = self.evaluation.get(
            self.foundation.context, self.plan_id, correlation_id="report-test-plan",
        )
        return {
            "recommendation": "more_information",
            "recommendation_rationale": "Material customer demand evidence remains incomplete.",
            "sections": [
                {
                    "section_key": key,
                    "narrative": "Assessment for " + key,
                    "claim_refs": ["CLM-FACT"],
                    "evidence_refs": ["EV-001"],
                    "assumptions": ["ASM-001"],
                    "unknowns": ["Willingness to pay"],
                    "confidence": "0.55",
                    "confidence_rationale": "Limited evidence and unresolved demand assumptions.",
                    "source_quality_notes": "Evidence requires corroboration.",
                    "source_freshness_notes": "Refresh sources before a decision.",
                }
                for key in REQUIRED_REPORT_SECTIONS
            ],
            "claims": [
                {
                    "claim_id": "CLM-FACT",
                    "statement": "A sourced market fact",
                    "classification": "sourced_fact",
                    "evidence_refs": ["EV-001"],
                }
            ],
            "department_output_refs": [
                {"department_id": department, "output_refs": ["OUT-" + department]}
                for department in plan.selected_departments
            ],
            "independent_review_ref": "REV-001",
            "independent_reviewer_employee_ref": "EMP-INDEPENDENT",
            "preparer_employee_refs": ["EMP-STRATEGY", "EMP-RESEARCH"],
        }

    def test_api_creates_report_with_evidence_verification_without_independent_reviewer(self):
        self.plan_id = self._plan_id()
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-plans/{self.plan_id}/reports",
            headers=self.headers,
            json=self._report_payload(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        report = response.json()
        self.assertEqual(report["plan_id"], self.plan_id)
        plan = self.evaluation.get(
            self.foundation.context, report["plan_id"], correlation_id="report-plan",
        )
        self.assertEqual(report["classification_id"], plan.classification_id)
        self.assertEqual(report["recommendation"], "more_information")
        self.assertTrue(report["owner_decision_required"])
        self.assertFalse(report["formation_authorized"])
        self.assertFalse(report["external_commitments_authorized"])
        self.assertEqual(len(report["sections"]), 12)
        self.assertEqual(self.review_verifier.calls, [])
        fetched = self.client.get(
            f"/api/v1/strategy/venture-evaluation-reports/{report['report_id']}"
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["report_id"], report["report_id"])

    def test_optional_independent_review_verifier_does_not_block_report_creation(self):
        self.plan_id = self._plan_id()
        self.review_verifier.accepted = False
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-plans/{self.plan_id}/reports",
            headers=self.headers,
            json=self._report_payload(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(len(self.report_service.repository.list_for_scope(
            self.evaluation.get(self.foundation.context, self.plan_id, correlation_id="p").scope
        )), 1)
        self.assertEqual(self.review_verifier.calls, [])

    def test_report_mutation_requires_csrf_and_routes_are_opt_in(self):
        self.plan_id = self._plan_id()
        payload = self._report_payload()
        denied = self.client.post(
            f"/api/v1/strategy/venture-evaluation-plans/{self.plan_id}/reports",
            json=payload,
        )
        self.assertEqual(denied.status_code, 403)
        paths = {route.path for route in create_app().routes}
        self.assertNotIn(
            "/api/v1/strategy/venture-evaluation-plans/{plan_id}/reports", paths,
        )


if __name__ == "__main__":
    unittest.main()


class OwnerDecisionApiTests(VentureReportApiTests):
    def setUp(self):
        super().setUp()
        from group_operating_systems.strategy.venture_owner_decision import (
            SQLiteVentureOwnerDecisionRepository,
            VentureOwnerDecisionApplicationService,
        )
        self.owner_decision_audit = Audit()
        self.owner_decision_service = VentureOwnerDecisionApplicationService(
            context_verifier=ContextVerifier(),
            report_repository=self.report_service.repository,
            repository=SQLiteVentureOwnerDecisionRepository(self.db),
            audit_sink=self.owner_decision_audit,
            transaction_context=lambda: self.db,
            owner_principal_id="principal-owner",
            clock=lambda: "2026-11-29T11:00:00Z",
        )
        self.client.close()
        self.app = create_app(
            foundation_application=self.foundation,
            venture_intake_service=self.intake,
            venture_classification_service=self.classification,
            venture_evaluation_service=self.evaluation,
            venture_evaluation_report_service=self.report_service,
            venture_owner_decision_service=self.owner_decision_service,
        )
        self.client = TestClient(self.app)
        self.client.cookies.set(SESSION_COOKIE_NAME, "s" * 32)
        self.client.cookies.set(CSRF_COOKIE_NAME, "c" * 43)

    def _create_report(self):
        self.plan_id = self._plan_id()
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-plans/{self.plan_id}/reports",
            headers=self.headers, json=self._report_payload(),
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()["report_id"]

    def test_owner_can_record_and_read_final_decision(self):
        report_id = self._create_report()
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision",
            headers=self.headers,
            json={
                "decision": "request_more_information",
                "rationale": "The market demand evidence is incomplete.",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        record = response.json()
        self.assertEqual(record["decision"], "request_more_information")
        self.assertEqual(
            record["classification_id"],
            self.report_service.repository.get(report_id).classification_id,
        )
        self.assertEqual(record["decided_by_principal_id"], "principal-owner")
        self.assertFalse(record["task_dispatch_authorized"])
        self.assertFalse(record["spend_authorized"])
        fetched = self.client.get(
            f"/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision"
        )
        self.assertEqual(fetched.status_code, 200, fetched.text)
        self.assertEqual(fetched.json()["decision_id"], record["decision_id"])

    def test_non_owner_cannot_record_final_decision(self):
        report_id = self._create_report()
        self.foundation.context = TrustedRequestContext(
            principal=TrustedPrincipal(
                principal_id="principal-strategy", employee_id="EMP-STRATEGY",
                issuer="https://synthetic.invalid", subject="strategy",
            ),
            authenticated_at="2026-11-29T09:00:00+00:00",
            authentication_method="synthetic_test_fixture",
            expires_at=1795950000, session_id="s" * 32,
        )
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision",
            headers=self.headers,
            json={
                "decision": "request_more_information",
                "rationale": "Not authorized.",
            },
        )
        self.assertEqual(response.status_code, 403)

    def test_owner_decision_endpoint_requires_csrf(self):
        report_id = self._create_report()
        response = self.client.post(
            f"/api/v1/strategy/venture-evaluation-reports/{report_id}/owner-decision",
            json={
                "decision": "request_more_information",
                "rationale": "The evidence remains incomplete.",
            },
        )
        self.assertEqual(response.status_code, 403)
