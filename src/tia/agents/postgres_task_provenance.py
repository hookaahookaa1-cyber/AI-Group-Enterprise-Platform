"""PostgreSQL storage for immutable TIA task-to-D03 provenance plans.

TIA owns only the task/field-to-source-reference mapping. D03 remains the
canonical owner of source/evidence records and bytes. The plan row stores
references and payload digest, never a second copy of evidence content.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
from typing import Any

from group_foundation.models import Scope

from .contracts import AgentTaskEnvelope
from .model_routing import DataClassification
from .task_payload_classification import canonical_payload_digest, payload_leaf_paths
from .task_payload_provenance import TaskPayloadProvenanceError
from .task_payload_provenance_attestor import (
    TaskPayloadEvidencePlan,
    TaskPayloadFieldPlan,
    TaskPayloadProvenancePlan,
    TaskTrustedContextProvider,
    build_d03_task_payload_classification_resolver,
)
from .postgres_task_store import PostgreSQLAgentTaskStore
from .task_payload_intake_planner import (
    VerifiedIntakePayloadMappingSet,
    build_intake_task_payload_provenance_plan,
)


class TaskPayloadProvenancePlanStoreError(RuntimeError):
    """The immutable PostgreSQL task provenance plan could not be stored/read."""


class TaskPayloadProvenancePlanConflict(TaskPayloadProvenancePlanStoreError):
    """One task ID or plan ref was reused for different provenance content."""


class PostgreSQLTaskPayloadProvenancePlanStore:
    """Caller-managed PostgreSQL plan store and trusted plan-provider adapter."""

    def __init__(self, connection: Any, *, clock=None) -> None:
        if not callable(getattr(connection, "cursor", None)) or not callable(
            getattr(connection, "transaction", None)
        ):
            raise TypeError("a caller-managed psycopg connection is required")
        if clock is not None and not callable(clock):
            raise TypeError("clock must be callable when supplied")
        self._connection = connection
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    @property
    def connection(self):
        return self._connection

    @staticmethod
    def _validate_task_plan(task: AgentTaskEnvelope, plan: TaskPayloadProvenancePlan) -> None:
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        if not isinstance(plan, TaskPayloadProvenancePlan):
            raise TypeError("plan must be a TaskPayloadProvenancePlan")
        expected = (
            task.task_id, task.request_id, task.role_id, task.input_contract,
            task.scope, canonical_payload_digest(task.input_payload),
        )
        actual = (
            plan.task_id, plan.request_id, plan.role_id, plan.input_contract,
            plan.scope, plan.payload_sha256,
        )
        if actual != expected:
            raise TaskPayloadProvenanceError(
                "PostgreSQL provenance plan must match the exact task identity, scope and payload"
            )
        required = set(payload_leaf_paths(task.input_payload))
        paths = tuple(item.payload_path for item in plan.field_plans)
        if len(set(paths)) != len(paths) or set(paths) != required:
            raise TaskPayloadProvenanceError(
                "PostgreSQL provenance plan must cover every task payload leaf exactly once"
            )

    @staticmethod
    def _encode(plan: TaskPayloadProvenancePlan) -> dict[str, object]:
        return {
            "plan_ref": plan.plan_ref,
            "planner_id": plan.planner_id,
            "task_id": plan.task_id,
            "request_id": plan.request_id,
            "role_id": plan.role_id,
            "input_contract": plan.input_contract,
            "scope": {
                "group_id": plan.scope.group_id,
                "company_id": plan.scope.company_id,
                "business_id": plan.scope.business_id,
            },
            "payload_sha256": plan.payload_sha256,
            "mapping_set_id": plan.mapping_set_id,
            "mapping_set_version": plan.mapping_set_version,
            "mapping_set_digest": plan.mapping_set_digest,
            "parent_signal_version": plan.parent_signal_version,
            "parent_request_version": plan.parent_request_version,
            "classification_policy_id": plan.classification_policy_id,
            "classification_policy_version": plan.classification_policy_version,
            "source_policy_receipts_digest": plan.source_policy_receipts_digest,
            "issued_at": plan.issued_at.isoformat(),
            "expires_at": plan.expires_at.isoformat(),
            "field_plans": [
                {
                    "payload_path": field.payload_path,
                    "source_id": field.source_id,
                    "source_version": field.source_version,
                    "project_id": field.project_id,
                    "classification": field.classification.value,
                    "evidence": [
                        {
                            "evidence_id": evidence.evidence_id,
                            "evidence_version": evidence.evidence_version,
                            "document_ref": evidence.document_ref,
                            "content_hash": evidence.content_hash,
                        }
                        for evidence in field.evidence
                    ],
                }
                for field in plan.field_plans
            ],
        }

    @staticmethod
    def _decode(raw: object) -> TaskPayloadProvenancePlan:
        try:
            data = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(data, dict):
                raise TypeError("stored provenance plan must be a JSON object")
            scope_data = data["scope"]
            scope = Scope(
                group_id=scope_data["group_id"],
                company_id=scope_data["company_id"],
                business_id=scope_data["business_id"],
            )
            fields = tuple(
                TaskPayloadFieldPlan(
                    payload_path=item["payload_path"],
                    source_id=item["source_id"],
                    source_version=item["source_version"],
                    project_id=item["project_id"],
                    classification=DataClassification(item["classification"]),
                    evidence=tuple(
                        TaskPayloadEvidencePlan(
                            evidence_id=evidence["evidence_id"],
                            evidence_version=evidence["evidence_version"],
                            document_ref=evidence["document_ref"],
                            content_hash=evidence["content_hash"],
                        )
                        for evidence in item["evidence"]
                    ),
                )
                for item in data["field_plans"]
            )
            return TaskPayloadProvenancePlan(
                plan_ref=data["plan_ref"],
                planner_id=data["planner_id"],
                task_id=data["task_id"],
                request_id=data["request_id"],
                role_id=data["role_id"],
                input_contract=data["input_contract"],
                scope=scope,
                payload_sha256=data["payload_sha256"],
                issued_at=datetime.fromisoformat(data["issued_at"]),
                expires_at=datetime.fromisoformat(data["expires_at"]),
                field_plans=fields,
                mapping_set_id=data["mapping_set_id"],
                mapping_set_version=data["mapping_set_version"],
                mapping_set_digest=data["mapping_set_digest"],
                parent_signal_version=data["parent_signal_version"],
                parent_request_version=data["parent_request_version"],
                classification_policy_id=data["classification_policy_id"],
                classification_policy_version=data["classification_policy_version"],
                source_policy_receipts_digest=data["source_policy_receipts_digest"],
            )
        except (KeyError, TypeError, ValueError) as exc:
            raise TaskPayloadProvenancePlanStoreError(
                "stored task provenance plan is malformed or unsupported"
            ) from exc

    def save_for_task(self, task: AgentTaskEnvelope, plan: TaskPayloadProvenancePlan) -> bool:
        """Persist an immutable plan for an already-inserted task in caller transaction."""
        self._validate_task_plan(task, plan)
        instant = self._clock()
        if not isinstance(instant, datetime) or instant.tzinfo is None or instant.utcoffset() is None:
            raise TaskPayloadProvenancePlanStoreError("plan store clock must be timezone-aware")
        encoded = self._encode(plan)
        raw = json.dumps(encoded, sort_keys=True, separators=(",", ":"), allow_nan=False)
        with self._connection.transaction():
            with self._connection.cursor() as cur:
                cur.execute(
                    """INSERT INTO tia_agent_task_provenance_plans
                       (task_id,plan_ref,planner_id,request_id,role_id,input_contract,
                        group_id,company_id,business_id,payload_sha256,plan_json,
                        issued_at,expires_at,created_at)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s)
                       ON CONFLICT DO NOTHING RETURNING task_id""",
                    (
                        task.task_id, plan.plan_ref, plan.planner_id, plan.request_id,
                        plan.role_id, plan.input_contract, plan.scope.group_id,
                        plan.scope.company_id, plan.scope.business_id,
                        plan.payload_sha256, raw, plan.issued_at, plan.expires_at, instant,
                    ),
                )
                if cur.fetchone() is not None:
                    return True
                cur.execute(
                    "SELECT plan_json FROM tia_agent_task_provenance_plans WHERE task_id=%s",
                    (task.task_id,),
                )
                row = cur.fetchone()
                if row is None:
                    raise TaskPayloadProvenancePlanConflict(
                        "task provenance plan ref is already assigned to another task"
                    )
                existing = json.loads(row[0]) if isinstance(row[0], str) else row[0]
                if existing != encoded:
                    raise TaskPayloadProvenancePlanConflict(
                        "task already has a different immutable provenance plan"
                    )
                return False

    def load_for_task(self, task: AgentTaskEnvelope) -> TaskPayloadProvenancePlan:
        """Load and rebind the immutable plan to the exact task presented by the worker."""
        if not isinstance(task, AgentTaskEnvelope):
            raise TypeError("task must be an AgentTaskEnvelope")
        try:
            with self._connection.transaction():
                with self._connection.cursor() as cur:
                    cur.execute(
                        """SELECT plan_ref,request_id,role_id,input_contract,group_id,
                                  company_id,business_id,payload_sha256,plan_json
                           FROM tia_agent_task_provenance_plans WHERE task_id=%s""",
                        (task.task_id,),
                    )
                    row = cur.fetchone()
        except Exception as exc:
            raise TaskPayloadProvenancePlanStoreError(
                "PostgreSQL task provenance plan lookup failed"
            ) from exc
        if row is None:
            raise TaskPayloadProvenanceError("trusted Intake provenance plan is missing for this task")
        plan = self._decode(row[8])
        self._validate_task_plan(task, plan)
        indexed = (
            plan.plan_ref, plan.request_id, plan.role_id, plan.input_contract,
            plan.scope.group_id, plan.scope.company_id, plan.scope.business_id,
            plan.payload_sha256,
        )
        if indexed != tuple(row[:8]):
            raise TaskPayloadProvenancePlanStoreError(
                "stored provenance plan index does not match its immutable JSON record"
            )
        return plan

    def plan_task_payload(self, task: AgentTaskEnvelope) -> TaskPayloadProvenancePlan:
        """Implement the trusted Intake plan-provider port."""
        return self.load_for_task(task)


@dataclass(frozen=True, slots=True)
class PostgreSQLD03TaskProvenanceComposition:
    """Exact-connection plan store plus classification resolver for one task store."""

    task_store: PostgreSQLAgentTaskStore
    plan_store: PostgreSQLTaskPayloadProvenancePlanStore
    classification_resolver: object

    def enqueue_trusted_intake_task(
        self,
        *,
        task: AgentTaskEnvelope,
        signal,
        provenance_packet,
        mapping_set: VerifiedIntakePayloadMappingSet,
        approved_sources: tuple,
        issued_at: datetime | None = None,
        maximum_plan_lifetime: timedelta = timedelta(minutes=5),
        max_attempts: int | None = None,
    ) -> bool:
        """Build and atomically enqueue a task from authenticated Intake/D03 records.

        The caller must fetch signal, field mappings, D03 provenance links and
        approved source metadata through their authenticated application
        services. This method validates that handoff and persists the task plus
        immutable plan through the exact shared PostgreSQL connection.
        """
        now = issued_at or datetime.now(timezone.utc)
        plan = build_intake_task_payload_provenance_plan(
            task=task,
            signal=signal,
            provenance_packet=provenance_packet,
            mapping_set=mapping_set,
            approved_sources=approved_sources,
            issued_at=now,
            maximum_lifetime=maximum_plan_lifetime,
        )
        return self.task_store.enqueue_with_provenance(
            task,
            plan,
            provenance_store=self.plan_store,
            now=now,
            max_attempts=max_attempts,
        )

    def __post_init__(self) -> None:
        if not isinstance(self.task_store, PostgreSQLAgentTaskStore):
            raise TypeError("PostgreSQLAgentTaskStore is required")
        if not isinstance(self.plan_store, PostgreSQLTaskPayloadProvenancePlanStore):
            raise TypeError("PostgreSQLTaskPayloadProvenancePlanStore is required")
        if self.plan_store.connection is not self.task_store.connection:
            raise ValueError("task and provenance plan stores must share the exact PostgreSQL connection")
        if not callable(getattr(self.classification_resolver, "resolve", None)):
            raise TypeError("TaskClassificationResolver is required")


def build_postgres_d03_task_provenance_composition(
    *,
    task_store: PostgreSQLAgentTaskStore,
    context_provider: TaskTrustedContextProvider,
    research_application_service: object,
    attestor_id: str,
    clock=None,
    maximum_manifest_lifetime=timedelta(minutes=5),
) -> PostgreSQLD03TaskProvenanceComposition:
    """Bind plan persistence and D03 classification to the exact PostgreSQL task store.

    The returned plan_store is passed to enqueue_with_provenance; the returned
    classification_resolver is injected into RoutedLLMRoleExecutor. The host
    still supplies trusted Intake and Foundation context providers.
    """
    if not isinstance(task_store, PostgreSQLAgentTaskStore):
        raise TypeError("PostgreSQLAgentTaskStore is required")
    plan_store = PostgreSQLTaskPayloadProvenancePlanStore(
        task_store.connection, clock=clock,
    )
    resolver = build_d03_task_payload_classification_resolver(
        plan_provider=plan_store,
        context_provider=context_provider,
        research_application_service=research_application_service,
        attestor_id=attestor_id,
        clock=clock,
        maximum_manifest_lifetime=maximum_manifest_lifetime,
    )
    return PostgreSQLD03TaskProvenanceComposition(
        task_store=task_store,
        plan_store=plan_store,
        classification_resolver=resolver,
    )
