"""Declarative TIA agent-role and skill catalogue.

These are policy-neutral capability profiles, not instantiated agents, grants,
model prompts, or live tool connections. Runtime authorization remains owned
by Group Foundation and the TIA trusted application boundary.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True, slots=True)
class SkillSpec:
    skill_id: str
    title: str
    description: str
    evaluation_signals: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.skill_id.startswith("tia.skill."):
            raise ValueError("skill_id must use the tia.skill namespace")
        if not self.title.strip() or not self.description.strip():
            raise ValueError("skill title and description are required")
        if not self.evaluation_signals or any(not item.strip() for item in self.evaluation_signals):
            raise ValueError("at least one non-empty evaluation signal is required")


@dataclass(frozen=True, slots=True)
class AgentRoleSpec:
    role_id: str
    title: str
    mission: str
    skill_ids: tuple[str, ...]
    capabilities: tuple[str, ...]
    prohibited_actions: tuple[str, ...]
    human_approval_gates: tuple[str, ...]
    input_contracts: tuple[str, ...]
    output_contracts: tuple[str, ...]

    def __post_init__(self) -> None:
        if not self.role_id.startswith("tia.agent."):
            raise ValueError("role_id must use the tia.agent namespace")
        for name, values in (
            ("skill_ids", self.skill_ids),
            ("capabilities", self.capabilities),
            ("prohibited_actions", self.prohibited_actions),
            ("input_contracts", self.input_contracts),
            ("output_contracts", self.output_contracts),
        ):
            if not values or any(not value.strip() for value in values):
                raise ValueError(f"{name} must contain non-empty values")
        if set(self.capabilities) & set(self.prohibited_actions):
            raise ValueError("a role cannot both allow and prohibit the same action")


class RoleCatalog:
    """Immutable validated catalogue; it does not grant or execute capabilities."""

    def __init__(self, skills: tuple[SkillSpec, ...], roles: tuple[AgentRoleSpec, ...]):
        skill_map = {item.skill_id: item for item in skills}
        role_map = {item.role_id: item for item in roles}
        if len(skill_map) != len(skills):
            raise ValueError("duplicate skill_id")
        if len(role_map) != len(roles):
            raise ValueError("duplicate role_id")
        for role in roles:
            missing = set(role.skill_ids) - set(skill_map)
            if missing:
                raise ValueError(f"role {role.role_id} references unknown skills: {sorted(missing)}")
        self._skills: Mapping[str, SkillSpec] = MappingProxyType(skill_map)
        self._roles: Mapping[str, AgentRoleSpec] = MappingProxyType(role_map)

    def get_role(self, role_id: str) -> AgentRoleSpec:
        return self._roles[role_id]

    def get_skill(self, skill_id: str) -> SkillSpec:
        return self._skills[skill_id]

    def list_roles(self) -> tuple[AgentRoleSpec, ...]:
        return tuple(self._roles[key] for key in sorted(self._roles))

    def list_skills(self) -> tuple[SkillSpec, ...]:
        return tuple(self._skills[key] for key in sorted(self._skills))


SKILLS = (
    SkillSpec("tia.skill.workflow_orchestration", "Workflow orchestration", "Decompose work, manage dependencies, retries and controlled handoffs.", ("dependency ordering", "idempotent task handling", "safe pause and escalation")),
    SkillSpec("tia.skill.trade_requirements", "Trade requirement analysis", "Extract and normalize product, quantity, quality, destination and delivery requirements.", ("critical-field completeness", "unit normalization accuracy", "ambiguity detection")),
    SkillSpec("tia.skill.b2b_discovery", "B2B discovery research", "Find and classify potential buyers, suppliers and counterparties from permitted sources.", ("relevant unique candidates", "source provenance completeness", "duplicate and false-positive rate")),
    SkillSpec("tia.skill.website_intelligence", "Website intelligence", "Inspect public company pages and extract traceable statements and contact details.", ("extraction accuracy", "source traceability", "safe retrieval compliance")),
    SkillSpec("tia.skill.evidence_verification", "Evidence verification", "Evaluate claim-level evidence, corroboration, freshness and contradictions.", ("claim-to-evidence traceability", "reviewer agreement", "uncertainty calibration")),
    SkillSpec("tia.skill.commercial_correspondence", "Commercial correspondence", "Draft RFQs and business communications and structure incoming replies.", ("draft factual accuracy", "reply extraction accuracy", "duplicate-send prevention")),
    SkillSpec("tia.skill.commercial_analysis", "Commercial offer analysis", "Normalize quotations and calculate transparent cost, margin and sensitivity scenarios.", ("calculation reproducibility", "source coverage", "forecast-versus-actual variance")),
    SkillSpec("tia.skill.audit_provenance", "Audit and provenance", "Preserve source, actor, scope, timestamp, correlation and decision evidence.", ("complete provenance", "scope consistency", "audit event completeness")),
    SkillSpec("tia.skill.risk_escalation", "Risk and escalation", "Identify unresolved risk, legal sensitivity and mandatory human-review conditions.", ("correct escalation", "unsupported conclusion rate", "risk rationale quality")),
)

ROLES = (
    AgentRoleSpec(
        "tia.agent.orchestrator", "TIA Operations Coordinator",
        "Coordinate the request lifecycle and route validated work through approved capability boundaries.",
        ("tia.skill.workflow_orchestration", "tia.skill.audit_provenance", "tia.skill.risk_escalation"),
        ("task.route", "task.status.read", "task.retry.within_policy", "workflow.pause"),
        ("scope.change", "approval.grant", "provider.spend.authorize", "commercial.commitment"),
        ("owner-reserved decisions", "exhausted retries or unresolved policy conflicts"),
        ("TradeRequest", "WorkflowState", "TaskResult"),
        ("TaskPlan", "WorkflowStatus", "EscalationRecord"),
    ),
    AgentRoleSpec(
        "tia.agent.request_manager", "Trade Requirement Analyst",
        "Turn a trade inquiry into a complete, versioned and unambiguous specification.",
        ("tia.skill.trade_requirements", "tia.skill.audit_provenance"),
        ("request.read", "request.normalize", "request.completeness.assess", "request.clarification.draft"),
        ("critical_requirement.invent", "approved_term.change", "commercial.commitment"),
        ("missing or conflicting critical requirements",),
        ("TradeInquiry", "ExistingTradeRequest"),
        ("NormalizedTradeRequest", "CompletenessReport", "ClarificationQuestions"),
    ),
    AgentRoleSpec(
        "tia.agent.discovery", "Buyer, Supplier & Opportunity Researcher",
        "Find relevant candidate counterparties and demand signals using permitted sources.",
        ("tia.skill.b2b_discovery", "tia.skill.audit_provenance", "tia.skill.risk_escalation"),
        ("approved_source.search", "candidate.create", "candidate.match", "duplicate.flag", "secret.read"),
        ("restricted_source.access", "identity.verify.from.search_snippet", "outreach.send", "commercial.commitment"),
        ("source access or terms unclear", "ambiguous entity resolution"),
        ("DiscoveryProfile", "ApprovedSourcePolicy", "CounterpartyIndex"),
        ("SourcedCandidateSet", "MatchRationale", "ResearchLimitations"),
    ),
    AgentRoleSpec(
        "tia.agent.website_intelligence", "Company Website Researcher",
        "Extract traceable observations from publicly accessible company web content.",
        ("tia.skill.website_intelligence", "tia.skill.audit_provenance"),
        ("public_page.inspect", "company_claim.extract", "published_contact.extract", "evidence.record", "secret.read"),
        ("authentication.bypass", "captcha.bypass", "unsafe_file.execute", "identity.confirm.from_self_claim"),
        ("unsafe URL or redirect", "conflicting or inaccessible source material"),
        ("CounterpartyRecord", "ApprovedRetrievalPolicy"),
        ("WebsiteObservationSet", "EvidenceReferences", "RetrievalLimitations"),
    ),
    AgentRoleSpec(
        "tia.agent.verification", "Counterparty & Evidence Reviewer",
        "Assess individual claims against relevant, sufficiently authoritative and current evidence.",
        ("tia.skill.evidence_verification", "tia.skill.audit_provenance", "tia.skill.risk_escalation"),
        ("evidence.read", "criterion.assess", "contradiction.flag", "verification.record", "secret.read"),
        ("legal.determination", "sanctions.clearance.finalize", "evidence.fabricate", "unsupported.pass"),
        ("legal or regulatory determination", "insufficient evidence for material claim"),
        ("CounterpartyRecord", "VerificationCriteria", "EvidenceSet"),
        ("CriterionAssessmentSet", "RiskFlags", "UnresolvedChecks"),
    ),
    AgentRoleSpec(
        "tia.agent.outreach", "Commercial Correspondence & RFQ Coordinator",
        "Prepare accurate commercial drafts, request human approval and organize genuine replies.",
        ("tia.skill.commercial_correspondence", "tia.skill.trade_requirements", "tia.skill.audit_provenance"),
        ("rfq.draft", "message.draft", "approval.request.submit", "reply.extract", "message.send.after_approval", "secret.read"),
        ("message.send.without_approval", "offer.accept", "price.commit", "contract.sign", "payment.execute"),
        ("every external commercial dispatch", "negotiation or binding term change"),
        ("ApprovedTradeRequest", "SelectedCounterparty", "PublishedContactChannel"),
        ("RFQDraft", "ApprovalRequest", "StructuredOfferIntake", "FollowUpDraft"),
    ),
    AgentRoleSpec(
        "tia.agent.commercial_analyst", "Offer, Cost & Opportunity Analyst",
        "Compare genuine offers and produce reproducible, evidence-backed commercial scenarios.",
        ("tia.skill.commercial_analysis", "tia.skill.evidence_verification", "tia.skill.risk_escalation"),
        ("offer.normalize", "cost.scenario.calculate", "margin.sensitivity.analyze", "commercial.report.draft", "secret.read"),
        ("price.invent", "freight.invent", "revenue.recognize.without_transaction", "offer.accept", "commercial.commitment"),
        ("missing material cost input", "uncertain regulatory or tax treatment", "Owner commercial decision"),
        ("TradeRequest", "SupplierOfferSet", "SourcedCostInputs", "VerificationSummary"),
        ("OfferComparison", "CostBuildUp", "MarginScenarios", "OpportunityReport"),
    ),
)

TIA_ROLE_CATALOG = RoleCatalog(SKILLS, ROLES), "secret.read", "secret.read", "secret.read", "secret.read", "secret.read"
