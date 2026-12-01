"""Transactional D09 workforce-fit assessment orchestration.

This service composes existing Company Factory, Foundation, HR and agent
repositories without creating assignments or reservations.
"""
from __future__ import annotations

from datetime import datetime
from typing import Protocol

from group_foundation.repository import AuditEvent
from group_foundation.models import Scope
from group_operating_systems.strategy.company_factory_workforce_preparation import (
    FoundationD09WorkforcePlanningAuthorizer,
    SQLiteCompanyWorkforcePreparationRepository,
)
from group_operating_systems.workforce.agent_repository import SQLiteAgentCapabilityRepository
from group_operating_systems.hr.repository import SQLiteHumanTalentProfileRepository
from group_operating_systems.workforce.competency_taxonomy_repository import (
    SQLiteCompetencyTaxonomyRepository,
)
from group_operating_systems.workforce.foundation_candidate_verification import (
    FoundationCandidateVerificationAdapter,
)
from group_operating_systems.workforce.fit_assessment import (
    CandidateKind, SQLiteWorkforceFitAssessmentRepository,
    WorkforceFitAssessment, WorkforceFitAssessmentError,
    WorkforceFitWorkloadReader, assess_workforce_candidate,
)


class FoundationCandidateVerifier(Protocol):
    repository: object

    def verify(
        self, *, employee_id: str, role_title: str, scope: Scope,
        evidence_ref: str,
    ):
        ...


class WorkforceFitFreshnessVerifier(Protocol):
    connection: object

    def assert_current(self, *, preparation, profile) -> None:
        ...


class CompanyFactoryWorkforceFitAssessmentService:
    """Assess one explicitly selected candidate against one prepared Company role."""

    def __init__(
        self, *,
        foundation_application,
        preparation_repository: SQLiteCompanyWorkforcePreparationRepository,
        human_profile_repository: SQLiteHumanTalentProfileRepository,
        agent_profile_repository: SQLiteAgentCapabilityRepository,
        taxonomy_repository: SQLiteCompetencyTaxonomyRepository,
        candidate_verifier: FoundationCandidateVerifier,
        freshness_verifier: WorkforceFitFreshnessVerifier,
        workload_reader: WorkforceFitWorkloadReader,
        assessment_repository: SQLiteWorkforceFitAssessmentRepository,
        authorizer: FoundationD09WorkforcePlanningAuthorizer,
    ) -> None:
        connection = getattr(foundation_application.repository, "connection", None)
        repositories = (
            preparation_repository, human_profile_repository,
            agent_profile_repository, taxonomy_repository, freshness_verifier,
            workload_reader, assessment_repository,
        )
        if connection is None or any(
            getattr(item, "connection", None) is not connection
            for item in repositories
        ):
            raise ValueError("D09 assessment dependencies must share the Foundation SQLite connection")
        if candidate_verifier.repository is not foundation_application.repository:
            raise ValueError("Foundation candidate verifier must use the exact Foundation repository")
        if authorizer.repository is not foundation_application.repository:
            raise ValueError("D09 assessment authorizer must use the exact Foundation repository")
        if isinstance(candidate_verifier, FoundationCandidateVerificationAdapter):
            live_integrity_verifier = getattr(
                foundation_application, "evidence_integrity_verifier", None,
            )
            if not callable(live_integrity_verifier):
                raise ValueError(
                    "Production Foundation candidate verification requires a configured read-only evidence store"
                )
            if candidate_verifier.evidence_integrity_verifier is not live_integrity_verifier:
                raise ValueError(
                    "Candidate verification must use the FoundationApplication read-only evidence verifier"
                )
            if getattr(
                candidate_verifier.separation_of_duties_verifier,
                "evidence_integrity_verifier", None,
            ) is not live_integrity_verifier:
                raise ValueError(
                    "SoD evaluation must use the same FoundationApplication read-only evidence verifier"
                )
        self.foundation = foundation_application
        self.preparations = preparation_repository
        self.human_profiles = human_profile_repository
        self.agent_profiles = agent_profile_repository
        self.taxonomies = taxonomy_repository
        self.candidate_verifier = candidate_verifier
        self.freshness_verifier = freshness_verifier
        self.workload_reader = workload_reader
        self.assessments = assessment_repository
        self.authorizer = authorizer
        self.connection = connection

    def assess(
        self, *,
        assessment_id: str,
        preparation_id: str,
        role_title: str,
        employee_id: str,
        candidate_kind: CandidateKind,
        taxonomy_id: str,
        foundation_evidence_ref: str,
        actor_id: str,
        created_at: str,
        now: datetime | None = None,
    ) -> WorkforceFitAssessment:
        kind = CandidateKind(candidate_kind)
        if not all(isinstance(value, str) and value.strip() for value in (
            assessment_id, preparation_id, role_title, employee_id,
            taxonomy_id, foundation_evidence_ref, actor_id, created_at,
        )):
            raise WorkforceFitAssessmentError("D09 assessment identifiers, evidence and actor are required")

        # One shared Foundation transaction covers all re-reads, verification,
        # evaluation, immutable snapshot creation and audit witness.
        with self.foundation.repository.transaction():
            preparation = self.preparations.get(preparation_id)
            try:
                taxonomy = self.taxonomies.get_latest_approved(taxonomy_id)
            except Exception as exc:
                raise WorkforceFitAssessmentError(
                    "An authoritative latest APPROVED D09 competency taxonomy is required"
                ) from exc
            self.authorizer.require_authorized_planner(
                actor_id,
                group_id=preparation.group_id,
                owner_employee_ids=frozenset(self.foundation.access._owner_employee_ids()),
            )
            roles = [
                item for item in preparation.roles
                if item.role_title.casefold() == role_title.casefold()
            ]
            if len(roles) != 1:
                raise WorkforceFitAssessmentError(
                    "Role title must resolve to exactly one role in the exact workforce preparation"
                )
            role = roles[0]
            scope = Scope(
                preparation.group_id,
                company_id=preparation.company_id,
                business_id=preparation.business_id,
            )

            profile_repository = (
                self.human_profiles if kind == CandidateKind.HUMAN
                else self.agent_profiles
            )
            profile = profile_repository.get(employee_id)
            if profile.employee_id != employee_id:
                raise WorkforceFitAssessmentError("Profile repository returned a different employee identity")

            foundation = self.candidate_verifier.verify(
                employee_id=employee_id,
                role_title=role.role_title,
                scope=scope,
                evidence_ref=foundation_evidence_ref,
            )
            result = assess_workforce_candidate(
                assessment_id=assessment_id,
                preparation=preparation,
                role=role,
                taxonomy=taxonomy,
                foundation=foundation,
                profile=profile,
                candidate_kind=kind,
                freshness_verifier=self.freshness_verifier,
                workload_reader=self.workload_reader,
                created_at=created_at,
                now=now,
            )
            self.assessments.create(result)
            self.foundation.repository.append_audit(AuditEvent(
                event_id=f"audit:company-factory-workforce-fit:{assessment_id}",
                actor_id=actor_id,
                action="company_factory.workforce_fit.assess",
                resource_type="company_workforce_fit_assessment",
                resource_id=assessment_id,
                scope_key=f"business:{preparation.business_id}",
                outcome=result.status.value,
                reason=";".join(result.reason_codes),
                occurred_at=created_at,
            ))
            return result
