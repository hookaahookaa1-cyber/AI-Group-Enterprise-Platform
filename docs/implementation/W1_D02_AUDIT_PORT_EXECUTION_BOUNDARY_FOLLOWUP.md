# W1 D02 — Audit Port Execution-Boundary Follow-up

**Date:** 2026-12-05  
**Status:** DESCRIPTIVE SOURCE FOLLOW-UP — NOT AN ACCEPTED D02 CONTRACT  
**Baseline inspected:** `main` at `ea151031fcfeafae0fc6481f77382392acffe69f`  
**Related working papers:** `W1_D02_PER_PORT_TECHNICAL_CONTRACT_MATRIX_DRAFT.md`; `W1_D02_AUDIT_PORT_COMPOSITION_AND_TEST_SINK_TRACE.md`; `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`

> This note records additional source-level execution-boundary observations. It does not authorize runtime changes, sink selection, schema/API changes, permission changes, replay, retry, restore, deployment, or production operation. Search findings remain bounded to the inspected source paths and indexed GitHub search results.

## 1. Operations read audit — query result and audit are in an injected unit of work

Source: `src/group_operating_systems/operations/query_service.py`.

- `OperationsQueryApplicationService` requires injected trusted-context verification, exact-scope authorization, task/contract/handoff repositories, an `OperationsReadAuditSink`, and a caller-supplied `transaction_context`.
- Constructor checks that task, execution-contract, and handoff repositories share the same underlying connection.
- Read methods assemble/read the result and call `_audit(...)` inside the supplied transaction context. For example, `read_task` reads task and contract then appends the read event before leaving the context; list methods similarly query and audit within the context.
- The service does **not** inspect or prove which connection/storage the injected audit sink uses. Therefore shared transaction atomicity between query repositories and the actual audit sink is **not established** by this constructor contract alone.
- The audit Protocol describes a payload-free event and same-unit-of-work intent, but a Protocol declaration is not a configured durable sink or typed append acknowledgement.

**Required evidence before acceptance:** concrete composition site; sink implementation and storage identity; proof that its write participates in the caller's transaction or a separately accepted durable acknowledgement protocol; append-failure and lost-ack characterization; exact source snapshot/read completeness requirements.

## 2. Evaluation run audit — explicit split around execution and persistence

Source: `src/group_operating_systems/evaluation/runner.py`.

Observed sequence in `DepartmentEvaluationRunner.run_suite`:

1. For an existing idempotency key, it emits `evaluation.replay` and returns the stored run.
2. For a new run, it emits `evaluation.started` before executing cases.
3. It executes deterministic injected case fixtures and constructs the completed run record.
4. It persists the run through `repository.create(record)`.
5. It then emits `evaluation.completed`.

The runner constructor injects repository and audit sink separately and exposes no transaction-context/unit-of-work parameter. The local `SQLiteEvaluationRunRepository` is described as local/reference persistence. No concrete production audit sink composition was identified in the bounded search.

**Failure implications (source-derived, not tested here):**
- If the initial `started` append raises, case execution has not yet begun.
- If `completed` append raises after repository creation, the run record may already exist while the caller receives an exception and the completion audit is absent or ambiguous.
- A subsequent same-key call follows the replay branch; this does not itself prove that the earlier completion audit was committed or reconciled.

**Required evidence before acceptance:** concrete sink and repository composition; durable run identity and audit identity; append acknowledgement/read-back contract; failure probes for started, completed, replay, and lost acknowledgements; reconciliation semantics that do not infer completion solely from a repository row.

## 3. Human and AI matching — reservation precedes the positive decision audit

Sources:
- `src/group_operating_systems/hr/matching.py`
- `src/group_operating_systems/workforce/agent_matching.py`

Both assignee verifiers inject an audit Protocol and expose the profile repository's connection, but neither verifier accepts a transaction-context parameter.

### Human talent matching
- For an ineligible decision, the verifier calls `record_talent_match(... eligible=False ...)` before raising `AssigneeIneligible`.
- For an eligible decision, it calls `profile_repository.reserve_capacity(...)` first, then emits `eligible=True`.
- If reservation fails, it emits a negative decision with `capacity_reservation_failed` and raises.

### Agent capability matching
- For an ineligible decision, it emits `eligible=False` before raising `AgentAssigneeIneligible`.
- For an eligible decision, it calls `reserve_task_slot(...)` first, then emits `eligible=True`.
- If reservation fails, it emits a negative decision with `agent_concurrency_reservation_failed` and raises.

The matching verifiers do not themselves demonstrate that reservation and audit append share one transaction. A sink exception after a successful reservation can therefore leave the reservation outcome uncertain from the caller's perspective; this source inspection does not prove whether an outer caller transaction always encloses both operations. Likewise, an audit exception while recording a negative decision may supersede the intended eligibility exception.

**Required evidence before acceptance:** enumerate all caller compositions; prove transaction ownership and rollback behavior for both successful and failed reservations; characterize audit append rejection and lost acknowledgement; preserve the distinction between a denied eligibility decision and an audit failure; minimize HR/agent capability data under D04/D05 review.

## 4. Composition census update

The indexed search for `OperationsReadAuditSink`, `EvaluationRunAuditSink`, `TalentMatchAuditSink`, and `AgentCapabilityMatchAuditSink` returned their source Protocol definitions and the inventory supplement, but no additional production composition result. The search for `OperationsToolServices` and `build_operations_tool_adapters` returned the adapter module and its focused test module. That adapter builder receives already-constructed services; it does not establish construction of these audit sinks.

This is a bounded indexed-search result, not proof that no dynamic, unindexed, external, or deployment-time composition exists.

## 5. Disposition and next evidence

| Area | Current disposition | Blocking evidence |
|---|---|---|
| Operations reads | Injected audit port; transaction intent visible | Concrete sink identity and atomicity/acknowledgement proof |
| Evaluation runs | Separate start, persistence, completion boundaries | Durable sink composition and reconciliation of partial/ambiguous lifecycle |
| Human matching | Capacity reservation precedes positive audit | Caller transaction boundary and rollback/lost-ack proof |
| Agent matching | Task-slot reservation precedes positive audit | Caller transaction boundary and rollback/lost-ack proof |
| All four | No production completeness claim | Accepted D02 contract, D05 classification where applicable, Architecture/Security review and AD-040 independent assurance |

No fault-injection tests were added or run in this documentation follow-up because the accepted per-port COMMITTED / REJECTED / UNKNOWN semantics and transaction policy are still open. Adding probes before those semantics are accepted risks encoding an unapproved contract.

**Governance:** W1 remains OPEN / BLOCKING W2. D02 contract remains draft. AD-040 remains NOT ASSIGNED / NOT STARTED. No production activation.
