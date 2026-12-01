"""Live Company Factory source-chain and workforce-profile freshness gate."""
from __future__ import annotations

from group_operating_systems.hr.models import HumanTalentProfile
from group_operating_systems.workforce.agent_models import AgentCapabilityProfile
from group_operating_systems.workforce.fit_assessment import WorkforceFitAssessmentError
from group_operating_systems.strategy.company_factory_owner_decision import (
    COMPANY_FACTORY_OWNER_DECISION_ACTION,
    COMPANY_FACTORY_NEXT_STAGE,
)


class CompanyFactoryWorkforceFitFreshnessVerifier:
    """Re-read the approved Company Factory chain and current candidate profile.

    The caller owns the surrounding shared-connection transaction. Every
    dependency must use the same Foundation SQLite connection so source,
    decision, identity, profile and assessment reads can be composed atomically.
    """

    def __init__(
        self, *, foundation_application, source_chain,
        decision_repository, preparation_repository,
        human_profile_repository, agent_profile_repository,
    ) -> None:
        connection = getattr(foundation_application.repository, "connection", None)
        repositories = (
            source_chain, decision_repository, preparation_repository,
            human_profile_repository, agent_profile_repository,
        )
        if connection is None or any(
            getattr(item, "connection", None) is not connection
            for item in repositories
        ):
            raise ValueError("All D09 freshness repositories must share the Foundation SQLite connection")
        self.foundation = foundation_application
        self.source_chain = source_chain
        self.decisions = decision_repository
        self.preparations = preparation_repository
        self.human_profiles = human_profile_repository
        self.agent_profiles = agent_profile_repository
        self.connection = connection

    @staticmethod
    def _value(value):
        return getattr(value, "value", value)

    @staticmethod
    def _same(left, right, message: str) -> None:
        if left != right:
            raise WorkforceFitAssessmentError(message)

    def assert_current(self, *, preparation, profile) -> None:
        """Raise unless the exact approved source chain and profile are still latest."""
        try:
            persisted_preparation = self.preparations.get(preparation.preparation_id)
            self._same(
                persisted_preparation, preparation,
                "Company Workforce Provisioning Preparation was superseded or changed",
            )

            preflight, readiness = self.source_chain.verify(preparation.preflight_id)
            decision = self.decisions.get(preparation.owner_decision_id)
            self._same(
                self.decisions.get_for_request(decision.approval_request_id),
                decision,
                "Owner decision is not bound to its exact immutable approval request",
            )

            decision_bindings = (
                ("preflight_id", preparation.preflight_id),
                ("blueprint_id", preparation.blueprint_id),
                ("blueprint_version", preparation.blueprint_version),
                ("operating_plan_id", preparation.operating_plan_id),
                ("provisioning_id", preparation.provisioning_id),
                ("role_package_set_id", preparation.role_package_set_id),
                ("workflow_spec_set_id", preparation.workflow_spec_set_id),
                ("environment_plan_id", preparation.environment_plan_id),
                ("readiness_assessment_set_id", preparation.readiness_assessment_set_id),
                ("readiness_assessment_version", preparation.readiness_assessment_version),
                ("group_id", preparation.group_id),
                ("company_id", preparation.company_id),
                ("business_id", preparation.business_id),
            )
            for field, expected in decision_bindings:
                self._same(
                    getattr(decision, field), expected,
                    f"Owner decision binding mismatch: {field}",
                )
            self._same(
                decision.authorized_next_stage, COMPANY_FACTORY_NEXT_STAGE,
                "Owner decision does not authorize the workforce-preparation stage",
            )

            for field, expected in (
                ("preflight_id", preparation.preflight_id),
                ("blueprint_id", preparation.blueprint_id),
                ("blueprint_version", preparation.blueprint_version),
                ("operating_plan_id", preparation.operating_plan_id),
                ("provisioning_id", preparation.provisioning_id),
                ("role_package_set_id", preparation.role_package_set_id),
                ("workflow_spec_set_id", preparation.workflow_spec_set_id),
                ("environment_plan_id", preparation.environment_plan_id),
                ("readiness_assessment_set_id", preparation.readiness_assessment_set_id),
            ):
                self._same(getattr(preflight, field), expected, f"Latest preflight binding mismatch: {field}")
            self._same(
                readiness.assessment_set_id, preparation.readiness_assessment_set_id,
                "Latest readiness assessment set differs from the workforce preparation",
            )
            self._same(
                readiness.assessment_version, preparation.readiness_assessment_version,
                "Latest readiness assessment version differs from the workforce preparation",
            )

            request = self.foundation.repository.approval_requests.get(decision.approval_request_id)
            if request is None:
                raise WorkforceFitAssessmentError("The exact Foundation Owner approval request is missing")
            if (
                request.action != COMPANY_FACTORY_OWNER_DECISION_ACTION
                or self._value(request.status) != "approved"
                or request.scope_key != f"business:{preparation.business_id}"
                or request.requester_id != decision.requester_id
                or request.preparer_id != decision.preparer_id
                or not request.reviewer_id
                or not request.approver_id
            ):
                raise WorkforceFitAssessmentError("The exact Foundation Owner approval is not currently valid")
            if len({
                request.requester_id, request.preparer_id,
                request.reviewer_id, request.approver_id,
            }) != 4:
                raise WorkforceFitAssessmentError("Owner approval participants violate separation of duties")
            approval = self.foundation.repository.approvals.get(f"approval:{request.request_id}")
            if (
                approval is None or not approval.approved
                or approval.approver_id != request.approver_id
                or approval.reviewer_id != request.reviewer_id
            ):
                raise WorkforceFitAssessmentError("The exact final Owner approval evidence is missing or mismatched")
            authority = self.foundation.access._active_authority_rule(
                COMPANY_FACTORY_OWNER_DECISION_ACTION, request.scope_key,
            )
            if not authority.independent_review_required:
                raise WorkforceFitAssessmentError("The active Owner authority rule no longer requires independent review")
            business = self.foundation.repository.businesses.get(preparation.business_id)
            if (
                business is None or business.group_id != preparation.group_id
                or business.company_id != preparation.company_id
            ):
                raise WorkforceFitAssessmentError("Foundation business hierarchy no longer matches the exact Company scope")

            if isinstance(profile, HumanTalentProfile):
                latest_profile = self.human_profiles.get(profile.employee_id)
                self._same(latest_profile, profile, "Human talent profile was superseded or changed")
                if profile.scope.group_id != preparation.group_id:
                    raise WorkforceFitAssessmentError("Human talent profile Group scope differs from the preparation")
            elif isinstance(profile, AgentCapabilityProfile):
                latest_profile = self.agent_profiles.get(profile.employee_id)
                self._same(latest_profile, profile, "AI-agent capability profile was superseded or changed")
                if (
                    profile.scope.group_id != preparation.group_id
                    or latest_profile.principal_ref != profile.principal_ref
                ):
                    raise WorkforceFitAssessmentError("AI-agent profile principal or Group scope differs from the preparation")
            else:
                raise WorkforceFitAssessmentError("Unsupported workforce profile type")
        except WorkforceFitAssessmentError:
            raise
        except Exception as exc:
            raise WorkforceFitAssessmentError(
                "The exact Company Factory source chain, Owner approval, or candidate profile could not be revalidated"
            ) from exc
