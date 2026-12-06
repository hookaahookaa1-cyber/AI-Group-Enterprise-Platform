# W1 F-01–F-04 and F-06 — Targeted Verification & Test Design

**Date:** 2026-12-06  
**Baseline main SHA:** `c429730034ffac277111395dc1e6309005ac1fb4`  
**Status:** Design-only verification plan; NOT an accepted D02 contract, NOT runtime implementation authorization, and NOT W1/AD-040 acceptance.  
**Scope:** Source-grounded follow-up for the remaining Copilot findings F-01–F-04 and F-06.  
**Change boundary:** This document adds no runtime code, schema, API, permission, event mapping, provider, credential, deployment, or production behavior.

## 1. Purpose and evidence standard

This plan converts the source-review observations into bounded, deterministic verification cases. It distinguishes:

- **Current behavior observed in source** — a direct code-path observation.
- **Test evidence required** — an assertion to execute against a controlled fixture.
- **Contract-dependent behavior** — a decision that must not be encoded until the applicable D02 contract is accepted.
- **Operational proof** — durable/provider/independent-recovery evidence not established by unit tests or in-memory fakes.

A test passing against an in-memory fake is reference evidence only. It does not prove durable audit custody, production composition, cross-store atomicity, retention, restore, independent recovery, or production readiness.

## 2. F-01 — Evidence registration and exact-scope authorization (EC-05)

### Observed source boundary

The current evidence registration implementation validates uploader identity, resource existence, duplicate evidence ID and content metadata; it writes the content object first, then writes evidence metadata and a Foundation audit event inside the repository transaction. On metadata/audit failure it attempts compensating object deletion. The compensation path explicitly recognizes that object storage and metadata have separate commit boundaries.

The current source path inspected for this review is `src/group_foundation/evidence.py`. The exact-scope authorization concern relates to the higher-level `register_evidence_as` application path and must be verified at that call site against current main before any runtime patch is proposed. Do not infer that low-level uploader/resource validation is equivalent to permission authorization.

### Required targeted tests

| ID | Setup / injected condition | Required assertion | Evidence limit |
|---|---|---|---|
| EVID-AUTH-01 | Authenticated actor has no permission for the exact Group/Company/Business target | Registration is denied before content-store mutation | Proves only tested application path and fixture |
| EVID-AUTH-02 | Actor has permission in a sibling Company/Business but not the requested target | Cross-scope registration is denied; no object or metadata is created | Must use exact canonical Scope objects |
| EVID-COMP-01 | Content write succeeds; metadata/audit transaction fails | Compensation is attempted; original registration failure remains primary | Does not prove compensation itself is durable |
| EVID-COMP-02 | Content write succeeds; compensation delete also fails | Registration remains failed; cleanup failure is retained as secondary/cause; orphan is discoverable through read-only diagnostic | Orphan discovery is not proof of complete global inventory |
| EVID-COMP-03 | Content receipt size/digest differs from submitted bytes | Registration rejects and attempts scoped cleanup; no metadata row is committed | Verify cleanup failure separately |
| EVID-TXN-04 | Metadata/audit transaction commits, then process acknowledgement is lost | Same evidence identity can be resolved without duplicate registration or blind second object write | Requires a defined operation/idempotency contract before implementation |

### Contract-dependent closure

Do not change write ordering, invent a cross-store transaction, or claim atomicity. Exact-scope authorization must be demonstrated at the application boundary. Any durable intent/outbox, idempotency, lost-ack, or recovery semantics require accepted D02 decisions and the relevant D05 policy mapping.

## 3. F-02 — Scoped authorization denial and audit failure (EC-02)

### Observed source boundary

In `src/group_foundation/scoped_access.py`, `require_scope` calls `_audit_scope_denial` before raising the corresponding `AccessDeniedError` or `RecordNotFoundError`. If `repository.append_audit` raises, that sink exception can escape before the intended authorization exception. The allow path also appends an audit event, but this test plan focuses on denial behavior.

### Required targeted tests

| ID | Setup / injected condition | Required assertion | Evidence limit |
|---|---|---|---|
| AUTH-DENY-01 | Each denial branch; audit append succeeds | Expected denial type/message remains stable and a denial event is present | Branch coverage must enumerate all denial branches |
| AUTH-DENY-02 | Each denial branch; audit append raises | No allow is returned; test records the actual exception precedence without presupposing an unaccepted policy | Characterization only until D02/D05 contract is accepted |
| AUTH-DENY-03 | Scope does not exist; denial append raises | Distinguish intended not-found decision from evidence-write failure; neither is silently converted to allow | Contract must define externally observable error semantics |
| AUTH-DENY-04 | Audit store unavailable during denial | Operational exception/alert channel is independently observable if and when approved | Unit fake cannot prove alert delivery or independent failure domain |

### Contract-dependent closure

The intended long-term invariant is that audit failure never turns denial into allow. Whether the caller receives the original denial, a typed combined result, or a distinct operational error is contract-dependent. Do not freeze an exception-precedence choice in runtime tests before the governing D02/D05 decision is accepted.

## 4. F-03 — Secret authorization denial and audit failure (EC-12)

### Observed source boundary

In `src/group_foundation/secrets.py`, `SecretAccessService._authorize` records a `denied` SecretAccessAuditEvent before raising `AccessDeniedError`. A failure in `audit.record` can therefore replace the intended denial. The service also performs provider mutations before recording their current terminal event; those post-mutation ambiguity cases are tracked separately under F-04 below.

The EC-12 D02 revision 1.1 document is explicitly a review-reconciliation draft, not an accepted cross-department contract or runtime authorization. It defines proposed COMMITTED/REJECTED/UNKNOWN append semantics, denial preservation, durable intent and no-blind-retry requirements, but those remain gated until acceptance.

### Required targeted tests

| ID | Setup / injected condition | Required assertion | Evidence limit |
|---|---|---|---|
| SECRET-DENY-01 | Scope mismatch and policy denial; audit append succeeds | AccessDeniedError is raised and a metadata-only denied event is recorded | Test both denial predicates independently |
| SECRET-DENY-02 | Scope mismatch; audit append raises | No secret material is read or returned; actual exception precedence is characterized | Does not choose final caller-facing contract |
| SECRET-DENY-03 | Policy denies; audit append raises | No provider method is invoked; denial is never converted to allow | Requires spy provider |
| SECRET-DENY-04 | Audit failure is separately observable through a test operational port | Preserve denial fact and audit-write failure fact without secret values or raw provider exception text | Fake proves wiring only, not independent alert delivery |

### Contract-dependent closure

No runtime exception-handling change until D02 EC-12 acceptance. Preserve source-stream separation: a TIA gateway or Foundation denial before SecretAccessService must not be fabricated as a SecretAccessAuditEvent.

## 5. F-04 — Secret mutation outcome and append ambiguity (EC-12)

### Observed source boundary

Current `SecretAccessService.put_version`, `activate_version`, and `retire_version` call the provider store first and then call the audit port. The current `SecretAuditPort.record(event)` has no typed append acknowledgement, stable event identity, operation identity, or status-resolution method. A provider mutation may therefore have happened even when the caller receives an audit exception.

### Required targeted tests

| ID | Operation / injected condition | Required assertion | Evidence limit |
|---|---|---|---|
| SECRET-MUT-01 | put/stage succeeds; terminal audit append rejects | No false ordinary success or claim of rollback; operation state follows accepted contract | Cannot define behavior before contract acceptance |
| SECRET-MUT-02 | activate succeeds; append acknowledgement is lost | Same operation identity resolves exact prior result; no second activation is blindly issued | Requires provider idempotency/status contract |
| SECRET-MUT-03 | retire succeeds; terminal append outcome is UNKNOWN | Explicit UNKNOWN/reconciliation state; no blind repeated retirement | Requires typed append and operation-status interface |
| SECRET-MUT-04 | provider fails before effect | Normalized provider failure is recorded as specified by accepted outcome taxonomy | D05/D02 must define provider failure coverage |
| SECRET-MUT-05 | provider may have applied effect then raises/connection drops | Do not assume no effect; preserve operation identity and require status resolution | Provider-specific conformance required |
| SECRET-MUT-06 | intent append is REJECTED or UNKNOWN | Provider mutation is not invoked unless required intent is COMMITTED | Proposed D02 r1.1 invariant; not implementation authorization |
| SECRET-MUT-07 | concurrent retries use same operation identity | At most one logical mutation/event; exact same-identity result or conflict | Requires accepted idempotency semantics |

### Contract-dependent closure

Do not reorder provider mutation and audit append, add schema fields, or change the SecretAuditPort until the EC-12 D02 contract and required reviews are accepted. The D02 draft explicitly requires stable `event_id`/`operation_id`, typed append acknowledgement, durable intent before sensitive mutation, terminal outcome after mutation, and UNKNOWN resolution without blind retry. Production provider idempotency and status lookup remain separate evidence requirements.

## 6. F-06 — Tool execution identity, role binding and audit provenance (EC-08)

### Observed source boundary

The current ToolBroker source is `src/tia/agents/tool_broker.py`. Policy-bound execution validates the worker against the immutable task execution policy, requires an exact attempt and fencing generation, and checks the current lease. The task carries a role identity separately from the worker identity. The audit event construction must preserve those distinct identities; neither a role ID nor a worker ID should be silently substituted for the other.

Current main passes `context.role.role_id` as the ToolBroker audit `actor_id`; it does not use a worker-ID fallback. The Foundation sink persists that value unchanged. The open question is whether the role-to-employee/principal relationship and the separately authenticated worker identity are represented and bound according to the accepted EC-08 contract. This is an audit-provenance/identity-mapping question, not evidence of an authorization bypass.

### Required targeted tests

| ID | Setup / injected condition | Required assertion | Evidence limit |
|---|---|---|---|
| TOOL-ID-01 | Policy-bound task with approved primary worker and exact role | Broker context binds role, authenticated worker, task, attempt, fence and exact scope; verify exactly which of these are present in the Foundation event | Current Foundation event does not include a dedicated worker_id field |
| TOOL-ID-02 | Worker not in primary/alternate allowlist | Reject before ledger claim and adapter invocation | Existing tests cover related policy-bound rejection paths; confirm exact current-head CI |
| TOOL-ID-03 | Task role differs from registered/authorized role | Reject before adapter invocation; do not trust caller-supplied role text | Requires exact role-catalog/authorization fixture |
| TOOL-ID-04 | Worker identity is valid but task scope differs from authorized Company/Business | Deny before adapter invocation and retain exact target scope in evidence | Foundation authorizer fake is not production proof |
| TOOL-ID-05 | Same task/attempt invokes same idempotency key with changed payload or tool contract | Conflict; no second adapter effect | Verify digest binds full tool contract and payload |
| TOOL-ID-06 | Audit sink append fails before adapter effect | No unrecorded invocation if the accepted contract requires pre-effect durable intent | Current sink/ledger composition must be inspected; do not assume atomicity |
| TOOL-ID-07 | Adapter effect may have occurred; terminal audit acknowledgement is lost | UNKNOWN with stable invocation identity; status resolution, not blind replay | Requires accepted ToolAuditSink contract and destination idempotency |
| TOOL-ID-08 | Alternate worker takes over under approved policy | Execution context and destination receive exact alternate worker and attempt; audit representation follows the accepted identity contract | Current Foundation sink records role actor and attempt metadata, not a dedicated worker_id field |

### Contract-dependent closure

Do not normalize role ID, worker ID, employee ID, principal ID or SYSTEM identity into one field without an explicit trusted mapping. Do not change EC-08 action mapping or audit schema based on a source census alone. Verify the exact configured sink, actor resolver, append acknowledgement and transaction/fencing boundaries first.

## 7. Execution order and acceptance evidence

1. Refresh the source call-site map against the exact main SHA used for implementation.
2. Confirm D05 policy-class/action boundaries and the latest D02 status for each affected class.
3. Add characterization tests only where they do not freeze an unaccepted policy choice.
4. After the relevant D02 contract is accepted, implement contract-conformance tests for typed append results, stable identities, intent/terminal sequencing and UNKNOWN resolution.
5. Run focused tests, then the required enterprise CI workflows against the exact tested head SHA.
6. Record exact workflow run IDs, tested head SHA, result, and any skipped jobs. A test design or local source inspection is not a test pass.
7. Keep production durability, independent recovery, provider sandbox, retention/restore, credential custody and production activation as separate acceptance gates.

## 8. Explicit non-claims

This plan does not claim that:
- any proposed test has been executed;
- any test fake proves production or durable behavior;
- all repository call sites or external consumers have been enumerated;
- D02 EC-12 revision 1.1 is accepted;
- EC-02/EC-05/EC-08 contracts are newly accepted by this document;
- AD-040 has started or accepted any finding;
- W1 exit criteria are satisfied;
- W2 may start;
- production readiness or Day-One launch is authorized.

## 9. Required follow-up records

For each test that is later implemented, record the exact test name, source path, fault injection point, asserted invariant, fixture type, tested SHA, CI workflow/run ID, and evidence limitations. Keep test characterization separate from normative contract acceptance.


## 10. F-06 clarification — verified actor representation and existing coverage

A follow-up inspection of current main confirms the exact ToolBroker behavior:

- `ToolBroker.invoke` supplies `context.role.role_id` as `actor_id` to the audit event and to tool adapters. For policy-bound destination-fenced calls it separately supplies `context.worker_id`, `attempt_id` and `fencing_generation`.
- `FoundationRegistryToolAuditSink` writes the supplied `actor_id` unchanged into Foundation `AuditEvent.actor_id`. It does not resolve role ID to employee/principal ID. Its generated event ID is random (`tia-audit:{uuid4()}`), and the adapter has no typed append acknowledgement or stable operation/event identity contract.
- `FoundationAgentCapabilityAuthorizer` authenticates the workload credential for the exact role and task scope; for policy-bound tasks it obtains a worker-specific credential and checks the authenticated employee equals the claimed worker. This proves an authorization-time role/worker relationship for that path, but the ToolBroker audit event still records the role ID rather than the authenticated employee ID.
- `tests/test_tia_foundation_audit_sink.py` verifies payload minimization, scope projection, metadata validation and SQLite reopen persistence using reference repositories. It deliberately passes a role-like string as actor; it does not prove trusted role-to-employee resolution.
- `tests/test_tia_tool_broker.py` uses an in-memory FakeAudit for broker tests and does not assert the actor value recorded by the broker for each lifecycle outcome.
- `tests/test_tia_discovery_tool_adapter.py` exercises worker/attempt/fencing and passes `context.role.role_id` as adapter actor metadata. The earlier bounded search also found a historical negative adapter test for mismatched actor-role metadata; that is a role/task metadata consistency check, not Foundation principal resolution.
- D05 EC-08 explicitly records the role-ID vs employee-ID distinction and requires D02 to prove a trusted binding while preserving the original actor representation. It does not authorize silently relabeling a role as a human principal.

**Disposition:** F-06 is a confirmed actor-representation / audit-provenance contract gap, not a demonstrated authorization bypass. Existing tests cover payload minimization, role metadata consistency in a specific adapter, and worker lease/fencing behavior; they do not establish the identity mapping required by D05. Do not change `actor_id` to employee ID or add a resolver until the applicable D02/D05 decision is accepted. A future conformance test must assert (a) authenticated role, (b) authenticated employee/worker where applicable, (c) task and exact scope, and (d) the explicitly approved actor representation in the Foundation event, without conflating these identities.

This clarification supersedes any interpretation of F-06 as a worker-ID fallback bug. It does not close the D05 identity-binding requirement or establish production composition/durability.


## 11. F-01 clarification — current application call site and existing test boundary

A direct current-main source read confirms:

- `src/group_foundation/application.py` (blob `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a`), `FoundationApplication.register_evidence_as` at lines 565–578, derives `employee_id` with `_trusted_employee_id(context)`, checks that the evidence adapter is configured, and calls `self.evidence.register(... uploaded_by=employee_id)`. It does **not** call `self.access.require_scope` or another exact target Group/Company/Business permission check in this facade path.
- `src/group_foundation/evidence.py` (blob `7b8b6b88fe067c117c6fed68fc30ae36ab42a685`), `EvidenceRegistryService.register` checks that the uploader is a registered employee, that the target resource exists, and that the evidence ID is not duplicated. It derives the storage scope from the target resource, writes content with `put_scoped`, checks the returned size/digest, then commits metadata plus Foundation audit inside the repository transaction. On transaction failure it attempts scoped content deletion; failed compensation retains the registration error as primary and chains the cleanup error. This is compensating cleanup, not cross-store atomicity.
- Existing `tests/test_evidence_registry.py` cover service-level content storage, compensation and related reference behavior. Existing request-boundary/trusted-identity tests demonstrate selected authenticated facade behavior, but the bounded source/test inventory does not show negative exact-scope permission tests at `register_evidence_as` for an unauthorized actor or sibling Business.
- The source review does not establish that resource existence or storage-key scoping is equivalent to permission authorization. Do not infer permission from either.

**Disposition:** F-01 remains a confirmed exact-scope authorization gap at the current facade call site, with a separate content-store/metadata compensation boundary. The next safe executable increment is a narrowly scoped negative characterization test proving the present facade does not enforce an exact target permission, followed by a contract-gated conformance test only after D02/D05 and Architecture/Security define the required permission mapping. Do not patch runtime authorization until that mapping is accepted; no generic permission string or scope inference is to be invented here.


## 12. F-02 current-main confirmation — denial audit exception precedence

Current-main source `src/group_foundation/scoped_access.py` (blob `a277b0b190f5b9f408768add90ed3356217feb87`) confirms that `require_scope` calls `_audit_scope_denial` before raising each intended `RecordNotFoundError` or `AccessDeniedError`. `_audit_scope_denial` directly calls `repository.append_audit` and does not catch append failure. Therefore an append exception can escape in place of the intended denial/not-found exception. The normal allow path also appends an audit event after authorization checks.

The current `tests/test_scoped_access_control.py` (blob `f86bc8735c699d8e1bcfedc75e3f9fc3542ea4f3`) covers positive scope access, cross-scope denials, Owner-reserved permission behavior and SQLite persistence. It does not inject a failing `append_audit` into each denial branch. This is a source-confirmed exception-precedence gap with a focused missing-test boundary; no test result is claimed here. The externally observable error contract remains gated by the applicable accepted D02/D05 decision.


## 13. F-03/F-04 EC-12 verification against current focused tests

Current-main source/test inspection confirms the following precise boundaries:

- `src/group_foundation/secrets.py` (blob `f6ddc7da7a00e7741ec2ae412c16e04fbac07bbc`) calls `audit.record(denied)` before raising `AccessDeniedError` in `SecretAccessService._authorize`. The existing test `test_denial_audit_append_failure_replaces_access_denied` in `tests/test_secret_provider.py` (blob `2bef885c9a491b98b3e46ad5458c34c88b5cfb7e`) explicitly proves that an unavailable audit sink's `RuntimeError` replaces the denial. It also asserts that the provider read did not occur.
- The same source performs `store.put_version`, `store.activate_version`, and `store.retire_version` before calling `_record`. The focused test suite does not currently inject an audit append failure after each of these three successful provider mutations. Existing failure coverage includes allowed retrieval: provider read occurs, audit append fails, and secret material is not returned.
- `SecretAuditPort.record(event) -> None` and `SecretAccessAuditEvent` currently have no stable event/operation identity, typed append acknowledgement, stream sequence, or status-resolution API. Thus a post-mutation append exception does not prove whether the provider mutation committed; it also does not prove rollback.
- `src/tia/agents/secret_gateway.py` (blob `e4a1e8beff01c35d31aea6c02a8e7c6b6136ea87`) performs local alias/capability/exact-Business checks, then Foundation authorization, then SecretAccessService authorization/read. `tests/test_tia_foundation_secret_gateway.py` (blob `a3e722f8f256a806890a90dcef9f943648814d0b`) explicitly verifies Foundation denial prevents secret-store read and leaves the Secret audit list empty; unknown alias, cross-Business scope and missing capability are also rejected before that stream. This is a deliberate multi-boundary coverage fact, not evidence that SecretAccessAuditEvent is a complete record of every attempted retrieval.
- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_ASSESSMENT.md` (blob `b185f82145db08e9a7262249b655757df1ab3e0a`) independently records the provider-mutation/append ambiguity, denial exception precedence, provider outcome coverage gap, pre-service gateway denial boundary, and missing event identity/enumeration. It explicitly withholds implementation authorization and requires D05 disposition and D02 contract acceptance first.

**Disposition:** F-03 denial exception precedence is source-confirmed and already characterized by a focused test; it is not an untested hypothesis. F-04 post-mutation audit ambiguity is source-confirmed; targeted fault-injection tests for write, activation and retirement remain missing. The gateway confirms the Secret stream's pre-service coverage boundary. Do not alter service ordering, synthesize cross-stream events, or add retry/rollback behavior before accepted D05/D02 semantics define the authoritative event source, typed append result, idempotency and UNKNOWN resolution.


## 14. F-05 EC-07 and F-07 EC-09 — refreshed current-main evidence

### F-05 / EC-07 — TaskOutputApplicationService audit composition

Current-main source `src/group_operating_systems/tasks/outputs.py` (blob `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7`) confirms:

- `TaskOutputApplicationService` requires an injected non-null `TaskOutputAuditSink`; it does not construct or select a concrete sink.
- It enforces that task, execution-contract and output repositories share the same SQLite connection. It does not inspect or enforce that the injected audit sink shares that connection or participates in the caller's transaction.
- Submit, same-key replay, review-queue read and review-decision audit calls occur within the service's `transaction_context` call paths. That lexical placement is not proof that an arbitrary injected sink shares the transaction.
- Current-main `tests/test_task_output_application_service.py` (blob `19a07429ec781496253a946f3871fc8b159cf68c`) now contains the three test-only cases merged through PR #956: `test_audit_failure_rolls_back_task_output_persistence`, `test_replay_audit_failure_preserves_existing_output`, and `test_review_audit_failure_rolls_back_review_decision`. They characterize an injected failing test sink under the shared SQLite transaction fixture; they do not establish production sink composition, independent durability, or cross-store atomicity.
- The bounded search for `TaskOutputApplicationService(` on the default branch returned the integrated task-cycle test construction; no production composition root or concrete production `TaskOutputAuditSink` was identified in this focused search. This is a bounded search result, not proof of global absence.

**Disposition:** F-05 remains a confirmed audit-sink composition/durability evidence gap. The three rollback tests are now present on current main and should not be described as missing. Remaining evidence must identify a concrete production composition and prove the sink's transaction/durability behavior; no such proof is established by these tests.

### F-07 / EC-09 — TIAReconciliationService service-level audit composition

Current-main source `src/tia/agents/reconciliation.py` (blob `608bded9ccb50b0d9b3ea78f7d2d1f3483431232`) confirms:

- `TIAReconciliationService` still requires separately injected case repository, authorizer, evidence verifier, transaction port and `ReconciliationAuditSink`; the service does not construct the sink or prove shared durable composition.
- `inspect` authorizes, lists open cases, then records `inspect/completed`. A sink failure after listing can replace the successful read result; no focused test currently characterizes this exact post-list failure.
- `resolve` records `decision_authorized` before invoking the transaction port, so a pre-transaction audit failure prevents the transaction (covered by `test_audit_failure_before_decision_prevents_mutation`).
- If the transaction port raises, the service tries to record `transaction_failed_or_ambiguous`; if that audit call also raises, its exception can replace the intended `ReconciliationPartialFailure`. The same potential replacement exists when recording `partial_or_mismatched_state` after the transaction port returns an inconsistent state. Current focused tests cover partial failure with successful audit and final-audit failure after a committed transition; they do not cover the failure-audit append itself failing in those two branches.
- The final success audit is wrapped: if it fails after the coordinated transition, the service raises `ReconciliationPartialFailure` and explicitly tells callers to inspect before retrying. `tests/test_tia_reconciliation.py` (blob `a6515ccf087b4634a5eca11ef2df45dd45b41767`) contains `test_final_audit_failure_after_commit_is_reported_as_ambiguous`.
- `src/tia/agents/reconciliation_outbox.py` (blob `7220b6e62d7280fcc42f24f9e54b898191a4f30a`) and `tests/test_tia_reconciliation_outbox.py` (blob `55ed31e07651e939ffcea96afc352b57a297597d`) evidence a distinct terminal outbox/relay path with append-before-ack retry and unknown readback tests. That path does not implement all injected service-level `ReconciliationAuditSink` calls (`inspect`, `decision_authorized`, transaction failure and partial/mismatched outcomes).
- Current-main bounded searches and the prior 174-file census record did not identify a production constructor for `TIAReconciliationService` or a concrete production `ReconciliationAuditSink`. The runtime factory `build_tia_agent_runtime` composes Worker/ToolBroker and `ToolAuditSink`; it does not instantiate this service. The usage-overrun factory composes a distinct `TIAProviderUsageOverrunService`. These are bounded repository observations, not proof about external consumers or out-of-repository deployment code.

**Disposition:** F-07 remains a confirmed service-level audit composition gap; the terminal outbox is a distinct partial evidence path, not a substitute for the injected sink. The safe next test increment is limited to characterization of inspect-sink failure and failure-audit masking branches, provided tests do not freeze a caller-facing error policy that remains subject to accepted D02/D05 semantics. No runtime behavior change is authorized by this census.
