"""Acceptance tests for explicit, non-authorizing venture task package bindings."""
import unittest
from dataclasses import replace
import hashlib

from group_foundation.models import Scope
from group_operating_systems.catalog import CatalogStatus, DepartmentCapabilityCatalog
from group_operating_systems.catalog.approval_application import CatalogPackageSnapshot
from group_operating_systems.catalog.seeds.operations import build_operations_catalog
from group_operating_systems.strategy.venture_evaluation import (
    IndependentReviewGate,
    VentureEvaluationPlan,
    VentureWorkPackage,
)
from group_operating_systems.strategy.venture_task_draft_preview import (
    build_venture_task_draft_preview,
)
from group_operating_systems.strategy.venture_task_catalog_readiness import (
    assess_venture_task_catalog_readiness,
)
from group_operating_systems.strategy.venture_task_package_binding import (
    VentureTaskBindingError,
    VentureTaskBindingReviewOutcome,
    propose_venture_task_package_binding,
    review_venture_task_package_binding,
)


SCOPE = Scope("GRP-001", company_id="CO-001", business_id="BUS-001")
TASK_REF = "OPS-TASK-001@1.0.0"


class MutablePackageResolver:
    def __init__(self):
        self.payload = "approved catalog graph v1"
        self.department_id = "D01"
        self.catalog = None
        self.package_ref = TASK_REF
        self.scope = SCOPE

    def resolve(self, package_ref, scope):
        return CatalogPackageSnapshot(
            package_ref=self.package_ref,
            department_id=self.department_id,
            scope=self.scope,
            canonical_payload=self.payload,
            fingerprint=hashlib.sha256(self.payload.encode()).hexdigest(),
        )


class VentureTaskPackageBindingTests(unittest.TestCase):
    def setUp(self):
        draft = build_operations_catalog()
        self.catalog = DepartmentCapabilityCatalog(
            services=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.services.values()),
            tasks=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tasks.values()),
            prompts=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.prompts.values()),
            tools=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.tools.values()),
            evaluations=tuple(replace(item, status=CatalogStatus.APPROVED) for item in draft.evaluations.values()),
        )
        self.task = self.catalog.get_task("OPS-TASK-001", "1.0.0")
        self.plan = VentureEvaluationPlan(
            plan_id="VEP-BINDING",
            venture_brief_id="VBI-BINDING",
            scope=SCOPE,
            venture_kind="operations workflow",
            selected_departments=("D01",),
            selection_reasons=(("D01", "Required operating workstream"),),
            work_packages=(
                VentureWorkPackage(
                    package_id="D01-BASE",
                    department_id="D01",
                    purpose="Prepare the base operating intake workflow.",
                    deliverable_contracts=("intake_result", "triage_report"),
                    evidence_requirements=("request provenance", "scope evidence"),
                ),
                VentureWorkPackage(
                    package_id="D01-DEPENDENT",
                    department_id="D01",
                    purpose="Review the dependent operating controls.",
                    deliverable_contracts=("control_assessment",),
                    evidence_requirements=("control test evidence",),
                    depends_on=("D01-BASE",),
                ),
            ),
            independent_review=IndependentReviewGate(),
        )
        self.preview = build_venture_task_draft_preview(self.plan)
        self.readiness = assess_venture_task_catalog_readiness(
            self.preview, {"D01": self.catalog},
        )
        self.resolver = MutablePackageResolver()
        self.resolver.catalog = self.catalog

    def mappings_for(self, work_package_id):
        package = next(item for item in self.plan.work_packages if item.package_id == work_package_id)
        deliverables = tuple(
            (source, self.task.output_contract_ref)
            for source in package.deliverable_contracts
        )
        criteria = self.task.acceptance_criteria
        evidence = tuple(
            (source, (criteria[index % len(criteria)],))
            for index, source in enumerate(package.evidence_requirements)
        )
        return deliverables, evidence

    def propose(self, work_package_id="D01-BASE", **overrides):
        deliverables, evidence = self.mappings_for(work_package_id)
        args = {
            "binding_id": "BIND-" + work_package_id,
            "plan": self.plan,
            "preview": self.preview,
            "readiness": self.readiness,
            "department_catalog": self.catalog,
            "package_resolver": self.resolver,
            "source_work_package_id": work_package_id,
            "task_package_ref": TASK_REF,
            "mapping_rationale": "The approved Operations intake contract can produce the listed deliverables; see the explicit acceptance mapping.",
            "deliverable_mappings": deliverables,
            "evidence_mappings": evidence,
            "dependency_binding_refs": (),
            "existing_bindings": {},
            "proposed_by_principal_id": "PREPARER",
            "proposed_at": "2026-11-29T10:00:00Z",
        }
        args.update(overrides)
        return propose_venture_task_package_binding(**args)

    def test_proposal_binds_exact_approved_package_and_all_source_requirements(self):
        proposal = self.propose()
        self.assertEqual(TASK_REF, proposal.task_package_ref)
        self.assertEqual(SCOPE, proposal.scope)
        self.assertEqual("D01-BASE", proposal.source_work_package_id)
        self.assertEqual(self.resolver.resolve(TASK_REF, SCOPE).fingerprint, proposal.package_fingerprint)
        self.assertEqual(2, len(proposal.deliverable_mappings))
        self.assertEqual(2, len(proposal.evidence_mappings))
        self.assertFalse(proposal.task_creation_authorized)
        self.assertFalse(proposal.assignment_authorized)
        self.assertFalse(proposal.dispatch_authorized)

    def test_dependency_must_reference_a_binding_for_the_exact_plan_work_package(self):
        base = self.propose()
        dependent = self.propose(
            "D01-DEPENDENT",
            binding_id="BIND-D01-DEPENDENT",
            dependency_binding_refs=(("D01-BASE", base.binding_id),),
            existing_bindings={base.binding_id: base},
        )
        self.assertEqual(
            (("D01-BASE", "BIND-D01-BASE"),),
            dependent.dependency_binding_refs,
        )
        base_review = review_venture_task_package_binding(
            base,
            review_id="BIND-REV-BASE",
            reviewer_principal_id="INDEPENDENT-REVIEWER",
            approved=True,
            rationale="The base binding passed functional assessment.",
            reviewed_at="2026-11-29T10:05:00Z",
            department_catalog=self.catalog,
            package_resolver=self.resolver,
        )
        with self.assertRaises(VentureTaskBindingError):
            review_venture_task_package_binding(
                dependent,
                review_id="BIND-REV-DEPENDENT-MISSING",
                reviewer_principal_id="INDEPENDENT-REVIEWER",
                approved=True,
                rationale="The dependent binding is accepted.",
                reviewed_at="2026-11-29T10:06:00Z",
                department_catalog=self.catalog,
                package_resolver=self.resolver,
            )
        dependent_review = review_venture_task_package_binding(
            dependent,
            review_id="BIND-REV-DEPENDENT",
            reviewer_principal_id="INDEPENDENT-REVIEWER",
            approved=True,
            rationale="The dependent binding follows its approved prerequisite.",
            reviewed_at="2026-11-29T10:07:00Z",
            department_catalog=self.catalog,
            package_resolver=self.resolver,
            dependency_proposals={base.binding_id: base},
            dependency_reviews={base.binding_id: base_review},
        )
        self.assertEqual(VentureTaskBindingReviewOutcome.APPROVED, dependent_review.outcome)
        with self.assertRaises(VentureTaskBindingError):
            self.propose(
                "D01-DEPENDENT",
                binding_id="BIND-INVALID-DEPENDENCY",
                dependency_binding_refs=(("D01-BASE", "MISSING-BINDING"),),
                existing_bindings={},
            )

    def test_every_deliverable_must_map_to_exact_output_contract(self):
        deliverables, evidence = self.mappings_for("D01-BASE")
        bad = tuple((source, "OTHER.CONTRACT@1.0.0") for source, _ in deliverables)
        with self.assertRaises(VentureTaskBindingError):
            self.propose(deliverable_mappings=bad)

    def test_every_evidence_requirement_must_map_to_registered_acceptance_criteria(self):
        _, evidence = self.mappings_for("D01-BASE")
        bad = ((evidence[0][0], ("not-a-registered-criterion",)), (evidence[1][0], evidence[1][1]))
        with self.assertRaises(VentureTaskBindingError):
            self.propose(evidence_mappings=bad)

    def test_unapproved_or_wrong_department_candidate_is_rejected(self):
        draft = build_operations_catalog()
        draft_readiness = assess_venture_task_catalog_readiness(
            self.preview, {"D01": draft},
        )
        with self.assertRaises(VentureTaskBindingError):
            self.propose(readiness=draft_readiness)
        self.resolver.department_id = "D02"
        with self.assertRaises(VentureTaskBindingError):
            self.propose()

    def test_plan_preview_and_readiness_must_share_exact_identity_and_scope(self):
        altered = replace(self.readiness, scope=Scope("GRP-OTHER"))
        with self.assertRaises(VentureTaskBindingError):
            self.propose(readiness=altered)

    def test_preview_cannot_change_source_deliverables_or_dependencies(self):
        altered_item = replace(
            self.preview.proposals[0],
            deliverable_contracts=("tampered",),
        )
        altered_preview = replace(
            self.preview,
            proposals=(altered_item, self.preview.proposals[1]),
        )
        with self.assertRaises(VentureTaskBindingError):
            self.propose(preview=altered_preview)

    def test_proposal_fingerprint_detects_content_tampering(self):
        proposal = self.propose()
        with self.assertRaises(VentureTaskBindingError):
            replace(proposal, mapping_rationale="Altered after proposal")

    def test_functional_assessment_binds_to_proposal_and_never_authorizes_execution(self):
        proposal = self.propose()
        review = review_venture_task_package_binding(
            proposal,
            review_id="BIND-REV-001",
            reviewer_principal_id="INDEPENDENT-REVIEWER",
            approved=True,
            rationale="The mapping covers all outputs and evidence requirements.",
            reviewed_at="2026-11-29T10:05:00Z",
            department_catalog=self.catalog,
            package_resolver=self.resolver,
        )
        self.assertEqual(proposal.binding_id, review.binding_id)
        self.assertEqual(proposal.proposal_fingerprint, review.proposal_fingerprint)
        self.assertEqual(VentureTaskBindingReviewOutcome.APPROVED, review.outcome)
        self.assertFalse(review.task_creation_authorized)
        self.assertFalse(review.assignment_authorized)
        self.assertFalse(review.dispatch_authorized)
        with self.assertRaises(VentureTaskBindingError):
            replace(review, task_creation_authorized=True)

    def test_proposer_can_assess_own_mapping(self):
        proposal = self.propose()
        assessed = review_venture_task_package_binding(
            proposal,
            review_id="BIND-ASSESS-SELF",
            reviewer_principal_id="PREPARER",
            approved=True,
            rationale="Owner-delegated functional assessment",
            reviewed_at="2026-11-29T10:05:00Z",
            department_catalog=self.catalog,
            package_resolver=self.resolver,
        )
        self.assertEqual(VentureTaskBindingReviewOutcome.APPROVED, assessed.outcome)

    def test_review_rejects_package_changed_after_proposal(self):
        proposal = self.propose()
        self.resolver.payload = "approved catalog graph v2"
        with self.assertRaises(VentureTaskBindingError):
            review_venture_task_package_binding(
                proposal,
                review_id="BIND-REV-STALE",
                reviewer_principal_id="INDEPENDENT-REVIEWER",
                approved=True,
                rationale="Review after package mutation",
                reviewed_at="2026-11-29T10:05:00Z",
                department_catalog=self.catalog,
                package_resolver=self.resolver,
            )


if __name__ == "__main__":
    unittest.main()
