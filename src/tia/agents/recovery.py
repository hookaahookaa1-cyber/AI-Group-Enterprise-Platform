"""Provider-neutral policy contracts for governed TIA task recovery.

These contracts decide whether recovery may be considered. They do not
authenticate workers, grant permissions, select providers, or dispatch work.
Foundation authorization remains mandatory for every execution attempt.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from group_foundation.models import Scope


class AgentFailureClass(StrEnum):
    WORKER_UNAVAILABLE = "worker_unavailable"
    MODEL_UNAVAILABLE = "model_unavailable"
    PROVIDER_UNAVAILABLE = "provider_unavailable"
    TRANSIENT_TRANSPORT = "transient_transport"
    RATE_LIMITED = "rate_limited"
    EXECUTION_TIMEOUT = "execution_timeout"
    LEASE_EXPIRED = "lease_expired"
    FOUNDATION_AUTHENTICATION = "foundation_authentication"
    FOUNDATION_PERMISSION = "foundation_permission"
    SCOPE_MISMATCH = "scope_mismatch"
    POLICY_DENIED = "policy_denied"
    INVALID_RESULT_CONTRACT = "invalid_result_contract"
    SECURITY_VIOLATION = "security_violation"
    QUALITY_REJECTED = "quality_rejected"
    EXTERNAL_EFFECT_UNKNOWN = "external_effect_unknown"


class RecoveryAction(StrEnum):
    RETRY_SAME_WORKER = "retry_same_worker"
    FAILOVER = "failover"
    RECONCILE_EFFECT = "reconcile_effect"
    REQUIRE_REVIEW = "require_review"
    TERMINAL_DENIAL = "terminal_denial"


class AgentEffectClass(StrEnum):
    READ_ONLY = "read_only"
    IDEMPOTENT_WRITE = "idempotent_write"
    EXTERNAL_NON_IDEMPOTENT = "external_non_idempotent"


@dataclass(frozen=True, slots=True)
class AgentExecutionPolicy:
    """Immutable, task-bound recovery limits and eligible worker identities."""

    policy_version: str
    primary_worker_id: str
    allowed_alternate_worker_ids: tuple[str, ...]
    allowed_role_ids: tuple[str, ...]
    max_same_worker_retries: int = 1
    max_failovers: int = 1
    retry_backoff_seconds: tuple[int, ...] = (5,)
    effect_class: AgentEffectClass = AgentEffectClass.READ_ONLY

    def __post_init__(self) -> None:
        for name, value in (
            ("policy_version", self.policy_version),
            ("primary_worker_id", self.primary_worker_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty text")
        alternates = tuple(self.allowed_alternate_worker_ids)
        roles = tuple(self.allowed_role_ids)
        delays = tuple(self.retry_backoff_seconds)
        if any(not isinstance(item, str) or not item.strip() for item in alternates + roles):
            raise ValueError("worker and role identifiers must be non-empty text")
        if len(set(alternates)) != len(alternates) or self.primary_worker_id in alternates:
            raise ValueError("worker identities must be unique and alternates cannot include primary")
        if not roles or len(set(roles)) != len(roles):
            raise ValueError("at least one unique approved role is required")
        for name, value in (
            ("max_same_worker_retries", self.max_same_worker_retries),
            ("max_failovers", self.max_failovers),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 10:
                raise ValueError(f"{name} must be an integer between 0 and 10")
        if any(isinstance(delay, bool) or not isinstance(delay, int) or delay < 0 for delay in delays):
            raise ValueError("retry backoff values must be non-negative integers")
        if len(delays) > self.max_same_worker_retries + self.max_failovers:
            raise ValueError("backoff schedule cannot exceed the total recovery-attempt budget")
        object.__setattr__(self, "allowed_alternate_worker_ids", alternates)
        object.__setattr__(self, "allowed_role_ids", roles)
        object.__setattr__(self, "retry_backoff_seconds", delays)
        object.__setattr__(self, "effect_class", AgentEffectClass(self.effect_class))

    @property
    def max_total_recoveries(self) -> int:
        return self.max_same_worker_retries + self.max_failovers


@dataclass(frozen=True, slots=True)
class AgentWorkerCandidate:
    """Evidence snapshot supplied by a trusted workforce candidate resolver."""

    worker_id: str
    role_id: str
    scope: Scope
    principal_kind: str
    verified_capabilities: frozenset[str]
    identity_active: bool
    capability_evidence_current: bool
    concurrency_available: bool

    def __post_init__(self) -> None:
        if not isinstance(self.worker_id, str) or not self.worker_id.strip():
            raise ValueError("worker_id is required")
        if not isinstance(self.role_id, str) or not self.role_id.strip():
            raise ValueError("role_id is required")
        if not isinstance(self.scope, Scope):
            raise ValueError("candidate requires an exact Scope")
        if not isinstance(self.principal_kind, str) or not self.principal_kind.strip():
            raise ValueError("principal_kind is required")
        capabilities = frozenset(self.verified_capabilities)
        if any(not isinstance(item, str) or not item.strip() for item in capabilities):
            raise ValueError("verified capabilities must be non-empty strings")
        for name, value in (
            ("identity_active", self.identity_active),
            ("capability_evidence_current", self.capability_evidence_current),
            ("concurrency_available", self.concurrency_available),
        ):
            if not isinstance(value, bool):
                raise ValueError(f"{name} must be boolean")
        object.__setattr__(self, "verified_capabilities", capabilities)


@dataclass(frozen=True, slots=True)
class AgentCandidateDecision:
    eligible: bool
    reason_code: str


def evaluate_worker_candidate(
    policy: AgentExecutionPolicy,
    candidate: AgentWorkerCandidate,
    *,
    required_scope: Scope,
    required_capabilities: frozenset[str],
) -> AgentCandidateDecision:
    """Apply task-policy eligibility only; this is not Foundation authorization."""
    if candidate.worker_id != policy.primary_worker_id and candidate.worker_id not in policy.allowed_alternate_worker_ids:
        return AgentCandidateDecision(False, "WORKER_NOT_IN_APPROVED_CANDIDATE_POLICY")
    if candidate.role_id not in policy.allowed_role_ids:
        return AgentCandidateDecision(False, "ROLE_OUTSIDE_APPROVED_ALLOWLIST")
    if candidate.scope != required_scope:
        return AgentCandidateDecision(False, "TASK_SCOPE_MISMATCH")
    if candidate.principal_kind != "virtual_agent":
        return AgentCandidateDecision(False, "PRINCIPAL_KIND_NOT_ALLOWED")
    if not candidate.identity_active:
        return AgentCandidateDecision(False, "WORKER_IDENTITY_INACTIVE")
    if not candidate.capability_evidence_current:
        return AgentCandidateDecision(False, "CAPABILITY_EVIDENCE_NOT_CURRENT")
    if not required_capabilities.issubset(candidate.verified_capabilities):
        return AgentCandidateDecision(False, "REQUIRED_CAPABILITY_MISSING")
    if not candidate.concurrency_available:
        return AgentCandidateDecision(False, "WORKER_CAPACITY_UNAVAILABLE")
    return AgentCandidateDecision(True, "ELIGIBLE_PENDING_FOUNDATION_AUTHORIZATION")


def recovery_action_for_failure(failure: AgentFailureClass) -> RecoveryAction:
    """Map failure semantics to a safe next step; callers still enforce budgets."""
    failure = AgentFailureClass(failure)
    if failure in {
        AgentFailureClass.WORKER_UNAVAILABLE,
        AgentFailureClass.MODEL_UNAVAILABLE,
        AgentFailureClass.PROVIDER_UNAVAILABLE,
        AgentFailureClass.LEASE_EXPIRED,
    }:
        return RecoveryAction.FAILOVER
    if failure in {
        AgentFailureClass.TRANSIENT_TRANSPORT,
        AgentFailureClass.RATE_LIMITED,
        AgentFailureClass.EXECUTION_TIMEOUT,
    }:
        return RecoveryAction.RETRY_SAME_WORKER
    if failure in {
        AgentFailureClass.FOUNDATION_AUTHENTICATION,
        AgentFailureClass.FOUNDATION_PERMISSION,
        AgentFailureClass.SCOPE_MISMATCH,
        AgentFailureClass.POLICY_DENIED,
        AgentFailureClass.SECURITY_VIOLATION,
    }:
        return RecoveryAction.TERMINAL_DENIAL
    if failure == AgentFailureClass.INVALID_RESULT_CONTRACT:
        return RecoveryAction.REQUIRE_REVIEW
    if failure == AgentFailureClass.QUALITY_REJECTED:
        return RecoveryAction.REQUIRE_REVIEW
    if failure == AgentFailureClass.EXTERNAL_EFFECT_UNKNOWN:
        return RecoveryAction.RECONCILE_EFFECT
    raise ValueError(f"unsupported failure class: {failure}")
