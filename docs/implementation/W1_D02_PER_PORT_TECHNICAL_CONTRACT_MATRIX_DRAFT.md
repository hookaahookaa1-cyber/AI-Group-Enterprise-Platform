# W1 D02 — Per-Port Technical Contract Matrix (Draft)

**Document ID:** D02-W1-PER-PORT-MATRIX-001  
**Prepared:** 2026-12-05  
**Status:** DRAFT / SOURCE-MAPPING WORKING PAPER — NOT AN ACCEPTED TECHNICAL CONTRACT  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational owner:** D01 Operations & Organizational Management  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Independent assurance:** AD-040 NOT ASSIGNED / NOT STARTED  
**Baseline main SHA:** `9127ee46738a14cd90fa198c34ffa89ec8bc7ba7`  
**Related:** `W1_D02_AUDIT_PORT_COMPOSITION_AND_TEST_SINK_TRACE.md`, `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`, `W1_D02_VERSIONED_AUDIT_EVENT_ENVELOPE_AND_SOURCE_CORRELATION_DRAFT.md`, `W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_DRAFT.md`

> This matrix decomposes the 11 identified injected audit-port interfaces into per-port technical questions. It does not select a sink, establish a universal stream, approve a schema/API/migration, change D05 policy, authorize implementation, or prove production coverage. The 11 interfaces are 10 Group Operating Systems ports plus one separate Foundation workload-exchange port; this count is not the count of central departments.

## 1. Contract interpretation

The D02 envelope proposal is a sidecar/correlation contract. It preserves native source records and independent source authorities. Correlation does not merge records or transfer acknowledgement, completeness, witness or durability claims between sources.

For every port, the eventual accepted contract must identify:
- native source-of-record and immutable source identity;
- exact action vocabulary and policy-class reference;
- trusted actor/principal/employee/worker provenance and exact scope;
- resource and correlation/idempotency references;
- transaction owner and exact participating repositories/connections;
- append request, typed acknowledgement and read-back/status-resolution contract;
- pre-effect, post-effect, append-rejected and lost-ack behavior;
- minimization allowlist and prohibited payloads;
- complete call-site/test evidence and independent review.

The proposed acknowledgement vocabulary remains per boundary:
- **COMMITTED** — the authoritative source confirms the exact immutable record and identity;
- **REJECTED** — the authoritative source proves the record was not committed;
- **UNKNOWN** — commit may have occurred, but trusted acknowledgement/read-back is absent, incomplete or contradictory.

UNKNOWN is not success, failure, absence, or permission to retry. No blind retry, replay, restore, or new identity is authorized by this matrix.

## 2. Per-port source and transaction matrix

| # | Port / source module | Source action and metadata observed | Policy mapping status | Transaction / side-effect boundary | Current sink / acknowledgement evidence |
|---:|---|---|---|---|---|
| 1 | `WorkloadExchangeAuditSink` — `src/group_foundation/cloud_run_workload_identity.py` | `issued/denied`; internal subject and reason code | Candidate EC-01 workload identity; not automatically a Foundation AuditEvent | Issuer may issue credential before `issued` append. If append fails after successful issue, the outcome cannot establish non-issuance. | Injected Protocol; no concrete configured sink identified in bounded search. Fake audit/issuer tests only. Preserve UNKNOWN for issuer-success/audit-failure. |
| 2 | `TaskCreationAuditSink` — `src/group_operating_systems/tasks/application.py` | Trusted principal/employee, task ID, exact scope, correlation, task type/version | Candidate EC-07 task lifecycle; D05 extension decision required. Not automatically within D05-W1-EC07-001's bounded action list. | Task and execution-contract repositories share a connection; injected transaction context includes audit call after writes. | Fake sink in focused test; audit exception rollback of task and contract is tested. Concrete durable sink/stream and typed/lost-ack behavior not established. |
| 3 | `TaskTransitionAuditSink` — `src/group_operating_systems/tasks/lifecycle_application.py` | Principal/employee, task/scope/correlation, from/to status, version, reason, approval reference | Candidate EC-07 task lifecycle; D05 extension decision required | Task/contract repositories and applicable capacity transition participate in supplied transaction; connection checks are explicit. | In-memory test sink; audit exception rollback tested. No configured durable sink or typed/lost-ack proof. |
| 4 | `HandoffAuditSink` — `src/group_operating_systems/tasks/handoffs.py` | Handoff identity, exact scope, correlation, from/to status, version and reason | Candidate EC-07 workflow handoff; D05 extension decision required | Task, contract and handoff repositories share connection; handoff mutation and audit call occur inside supplied transaction. | In-memory test sink; creation and acceptance audit-failure rollback tests exist. No configured durable sink or typed/lost-ack proof. |
| 5 | `TaskOutputAuditSink` — `src/group_operating_systems/tasks/outputs.py` | `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted/rejected`; digest and evidence count | Exact bounded output actions are EC-07 under D05-W1-EC07-001, APPROVE-WITH-CONDITIONS | Task, contract and output repositories share connection; output writes/audit calls occur inside supplied transaction. | Protocol-only in service; no concrete configured durable sink/stream established. Focused tests use in-memory sink; no append-failure rollback proof identified in focused module. Explicit D05/Architecture-Security blocker; production persistence UNKNOWN / NOT_PROVABLE. |
| 6 | `OperationsReadAuditSink` — `src/group_operating_systems/operations/query_service.py` | Principal/employee, operation, resource, exact scope, correlation, result count | Candidate EC-07 operational read evidence; D05 extension decision required | Read audit is called after query result assembly; service receives transaction context, but read result and audit append ordering needs explicit accepted semantics. | In-memory test audit; no concrete configured durable sink or append-failure behavior established. Focused tests cover authorization/read audit, not sink append failure. |
| 7 | `EvaluationRunAuditSink` — `src/group_operating_systems/evaluation/runner.py` | `evaluation.started/completed/replay`; suite reference, status, case counts | Candidate EC-07 evaluation workflow; D05 extension decision required | Started audit precedes execution; run repository record is written before completed audit. No single shared unit-of-work contract is exposed by runner. | In-memory test audit; no configured durable sink or append-failure/lost-ack test identified. Repository record and completion audit can diverge. |
| 8 | `TalentProfileAuditSink` — `src/group_operating_systems/hr/service.py` | Profile create/update/read/version-read; actor principal/employee, target employee, Group, version, purpose | UNCLASSIFIED / D05 DECISION REQUIRED | Profile repository and audit call use supplied transaction context. | Test `ProfileAudit`; no concrete configured durable sink or append-failure rollback proof identified in focused module. D04 minimization and access-purpose review required. |
| 9 | `AgentCapabilityProfileAuditSink` — `src/group_operating_systems/workforce/agent_service.py` | Agent capability profile create/update/read; actor principal/employee, target employee, Group, version, purpose | UNCLASSIFIED / D05 DECISION REQUIRED | Profile repository and audit call use supplied transaction context. | Test `ProfileAudit`; no concrete configured durable sink or append-failure rollback proof identified in focused module. Employee/agent identity and capability metadata need minimization review. |
| 10 | `TalentMatchAuditSink` — `src/group_operating_systems/hr/matching.py` | Eligible/ineligible match; task/employee/scope, reason codes, competencies/gaps, effort/capacity | UNCLASSIFIED / D05 DECISION REQUIRED | Audit calls occur around capacity reservation; matching verifier has no transaction-context parameter. Caller controls transaction coupling. | Test `MatchAudit`; no concrete configured durable sink or sink-failure test identified. Determine whether append failure rolls back reservation and preserves decision semantics. |
| 11 | `AgentCapabilityMatchAuditSink` — `src/group_operating_systems/workforce/agent_matching.py` | Eligible/ineligible agent match; task/employee/scope, missing capabilities/tool versions and concurrency data | UNCLASSIFIED / D05 DECISION REQUIRED | Audit calls occur around concurrency/slot reservation; verifier has no transaction-context parameter. Caller controls transaction coupling. | Test `MatchAudit`; no concrete configured durable sink or sink-failure test identified. Determine reservation rollback and decision semantics on append failure. |

## 3. Source-specific actor and scope constraints

1. Workload subject, trusted principal, employee, role ID, agent employee ID and SYSTEM actor are distinct identities. Preserve source-native values; do not infer equivalence from matching strings.
2. Scope must come from authenticated source context and trusted canonical Group → Company → Business ancestry. Do not trust caller-supplied scope or parse a `scope_key` string into authority.
3. Preserve native scope alongside any separately resolved canonical scope. Missing Company/Business IDs remain missing; do not infer them.
4. Talent and agent profile/matching records can expose employee references, purpose, competencies, qualification gaps, capacity and assignment context. D04 field-level minimization and D05 class decision must precede any common-envelope copy.
5. A correlation link does not grant permission to read, mutate, witness, replay or restore any source record.

## 4. Per-port failure and conformance work still required

| Port family | Minimum fault probes before technical acceptance |
|---|---|
| Workload exchange | Issuer rejects; issuer succeeds then `issued` append rejects; issuer succeeds then append acknowledgement is lost; denied append fails without changing known denial; same-identity status lookup where supported |
| Task creation | Audit rejection rolls back task and contract; lost commit acknowledgement resolves by same identity; conflicting identity/content quarantines |
| Task transition | Audit rejection rolls back state/capacity transition; append lost-ack; retry cannot duplicate transition or reservation |
| Handoff | Create/accept audit rejection rolls back handoff transition; lost-ack and same-identity resolution; no duplicate acceptance |
| Task output | Submit/replay/review append rejection; rollback of output/review state; same idempotency key with changed digest/evidence refs conflicts; reviewer separation |
| Operations read | Define whether read response is withheld when audit append fails; denial remains denial; append lost-ack and read-result exposure semantics |
| Evaluation run | Started append rejection; interruption during run; run record committed but completed append rejects/loses ack; replay identity and duplicate-run prevention |
| Talent profile | Create/update/read/version-read append failure within transaction; actor/purpose/scope denial; no sensitive fields in audit |
| Agent capability profile | Create/update/read append failure; identity/scope/purpose denial; capability metadata minimization |
| Talent matching | Eligible/ineligible append failure before/after capacity reservation; rollback or compensation boundary; deterministic same-task retry |
| Agent capability matching | Eligible/ineligible append failure before/after slot reservation; rollback or compensation boundary; duplicate slot prevention |

These are proposed test requirements. They are not claims that the tests have been implemented or passed. Existing fake-sink rollback tests for task creation, task transition and handoff remain useful characterization evidence, not production durability evidence.

## 5. D05 boundary and decision requests

- Preserve the existing D05 EC-01–EC-12 policy decisions.
- Treat WorkloadExchangeAuditSink as candidate EC-01 only pending explicit mapping to the existing EC-01 scope and source stream.
- Treat TaskCreation, TaskTransition, Handoff, OperationsRead and EvaluationRun as candidate EC-07 sources only; do not infer their inclusion from the current bounded EC-07 decision.
- TaskOutput's enumerated actions are within the current bounded EC-07 decision, but its sink and durable source remain unproven.
- Keep TalentProfile, AgentCapabilityProfile, TalentMatch and AgentCapabilityMatch UNCLASSIFIED until D05 records exact action families, purpose, sensitivity, exclusions and conditions.
- No action family may be added by wildcard. No producer action string alone determines a policy class.

## 6. D02 / D01 / D04 / Architecture-Security closure sequence

1. D02 completes full call-site and composition-path census for each port, including alternate runtime roots and all production/test bindings. Where no configured adapter is found, retain **NO CONCRETE SINK IDENTIFIED** rather than inventing one.
2. D05 decides the four unclassified workforce/agent families and any proposed EC-01/EC-07 extensions.
3. D02 specifies per-port source identity, transaction owner, append acknowledgement, same-identity status resolution and failure behavior; no universal transaction assumption.
4. D01 reviews UNKNOWN, quarantine, incident and operational handling. This does not grant retry/replay authority.
5. D04 reviews provenance, access purpose, minimization and records-lifecycle implications; no retention/deletion value is selected.
6. Architecture/Security reviews trust boundaries, identity/scope, independent failure domains, adapter configuration and fault behavior.
7. AD-040 independently assesses source completeness, tests and separation of duties. AD-040 remains NOT ASSIGNED / NOT STARTED.

Only after accepted contract and required independent assurance may a separately authorized implementation proposal be prepared.

## 7. Explicit non-authorization

This matrix does not approve a schema, API, database migration, adapter, bridge, provider, storage topology, permission, credential, retention/deletion rule, replay/restore capability, deployment, external communication, spending, production activation or W1/Phase 6 acceptance.

**Current disposition:** 11 interfaces inventoried at bounded source level; concrete configured sink evidence remains absent for these 11 in the inspected composition/search scope; three transactional fake-sink rollback families have useful existing tests; all other listed fault probes remain gaps; D02 contract remains DRAFT; W1/#521 OPEN and W2 BLOCKED.


## 8. Composition-path follow-up — current-main bounded search

A second targeted search examined constructor call sites and the D01 Operations adapter path:

- `OperationsToolServices` is a dependency container for catalog, task creation, task lifecycle, output, handoff, query, ID factory and clock. `build_operations_tool_adapters(catalog, services)` only creates approved D01 tool adapters around those already-built services; it does not construct the services or their audit sinks.
- `src/group_operating_systems/operations/tool_adapters.py` is therefore an adapter/dispatcher, not a production composition root. Its `queries` dependency is generic and the adapter delegates read calls to it.
- The only indexed `OperationsToolServices(...)` construction surfaced in `tests/test_operations_tool_adapters.py`; the only indexed `OperationsQueryApplicationService(...)` construction surfaced in `tests/test_operations_query_service.py`.
- The indexed constructor searches for `HumanTalentProfileService`, `AgentCapabilityProfileService`, `HumanTalentAssigneeVerifier`, `AgentCapabilityAssigneeVerifier` and `DepartmentEvaluationRunner` surfaced their focused tests, not a production runtime root.
- `tests/test_d01_integrated_task_cycle.py` constructs task creation, lifecycle, output and handoff services against one in-memory SQLite connection and one generic in-memory `Audit` object. This is a useful test-only integrated lifecycle composition; it is not production wiring, durable audit storage or proof that all ports share one event stream.
- `tests/test_human_talent_registry.py::test_human_talent_resolver_is_transactionally_integrated_with_task_assignment` constructs a real `HumanTalentAssigneeVerifier` with `MatchAudit` and integrates it with `TaskLifecycleApplicationService` using the same SQLite connection, but the task transition sink is a separate no-op fake. The test demonstrates repository transaction integration, not atomicity of the two audit sinks.
- `tests/test_agent_capability_registry.py::test_agent_capability_resolver_integrates_with_task_lifecycle_transaction` has the analogous AI-agent profile/matching integration and separate no-op task audit fake.

**Composition disposition:** bounded search still does not identify a non-test production composition root/configuration for these 11 ports. This is a source-index/search finding only; dynamic or unindexed wiring is not excluded. The Operations adapter and integrated task-cycle tests must not be mistaken for production runtime activation.


## 9. API and runtime entrypoint follow-up — exact source baseline 2026-12-05

The following additional source files were fetched from main commit `2d11f686a6e5f01dd696c6fc6776cb6854cf3c49`; the source blob SHAs are recorded for reproducibility:

| Path | Blob SHA | Bounded finding relevant to the 11-port census |
|---|---|---|
| `src/ai_group_api/app.py` | `54e5a90440295c21f1e215e3ee0ed1a171d5f8be` | `create_app()` exposes optional service injection for selected API surfaces. It does not accept or construct any of the 10 Group Operating Systems audit-port services/sinks. Module-level `app = create_app()` creates the default health-only app; it is not a departmental composition root. |
| `src/ai_group_api/dependencies.py` | `00ad51fa7252179791b1a46cc80bef96b0a2792b` | Resolves trusted Foundation session context from ASGI app state and enforces CSRF. It does not construct departmental services or audit sinks. |
| `src/ai_group_api/owner_model_intelligence.py` | `6f3eaee88a50510ccb8b3a682c8653c1d0b46ff8` | Composes Owner model-intelligence read/config services over an injected `PlatformRuntime` and Foundation application, then injects them into `create_app()`. This is a bounded positive composition path for model-intelligence services, not for the 11 Group Operating Systems ports. |
| `src/ai_group_platform/runtime.py` | `8b327e0d629356e9e0ef052bd71d6a2479c0d03a` | `PlatformRuntime` explicitly composes local/reference Core Platform components around one caller-owned SQLite connection. Its own event/outbox/worker/incident/model registries are distinct from the 11 injected departmental Protocol ports. It does not compose those ports. |
| `src/tia/agents/runtime.py` | `c72a6d1964cc388df44939d4d53a5ed2df501dbe` | `build_tia_agent_runtime()` composes the TIA worker and ToolBroker with an injected Foundation authorizer, credential provider, ledgers and audit sink. It is a separate TIA reference composition, not a Group Operating Systems departmental audit composition. |
| `src/ai_group_platform/model_research_runner.py` | `5ddbc86edebcab26082a32809688e084e4fa8f8f` | Declared CLI runner constructs `PlatformRuntime` for one bounded model-research cycle. Network execution requires both `--execute` and `AI_GROUP_MODEL_RESEARCH_ENABLED=true`; the runner is not a departmental audit-port composition root. |
| `pyproject.toml` | `f1d86de42fdb3d9c5a797f82afd1cb523d2dd86d` | The only declared console script is `ai-group-model-research`; no API server console script is declared in this file. This alone does not establish that no external process manager or deployment command exists. |

### Search limits and disposition

- Targeted indexed searches for `uvicorn ai_group_api`, `gunicorn ai_group_api`, `build_*services audit_sink`, `TaskCreationApplicationService(`, `DepartmentEvaluationRunner(`, and the workforce audit Protocol names surfaced the API factory, bounded reference runtimes, documentation, and test fixtures; they did not surface a production composition root for the 11 ports.
- Indexed code search is not a complete repository tree/AST/deployment inventory. Dynamic imports, generated wiring, external deployment configuration, unindexed paths and infrastructure outside this repository remain outside this review.
- The strongest supportable conclusion remains: **NO NON-TEST PRODUCTION COMPOSITION ROOT OR CONFIGURED DURABLE SINK FOR THE 11 PORTS WAS IDENTIFIED IN THE INSPECTED SOURCE/SEARCH SCOPE.** This is not a global absence claim and not proof of production non-existence.
- The Core Platform, Owner model-intelligence API, TIA runtime and Group Operating Systems adapter paths must remain separately classified. None can be used as a substitute or universal sink for the 11 departmental ports.
- No runtime, API, schema, migration, permission, credential, provider, retention, deletion, replay, restore, deployment, external communication, spending or production change is authorized by this source-mapping addition.


## 10. Positive-control runtime compositions and CI gate interpretation — exact source baseline 2026-12-05

This section records nearby reference compositions that were inspected to avoid confusing them with the 11 departmental audit-port implementations.

| Composition | Source / concrete boundary observed | What it establishes | What it does not establish |
|---|---|---|---|
| Group Tool Broker | src/group_operating_systems/tools/foundation_context.py, blob 20578eee0258ccf710c76e9a2d5d8a89b7d786af; build_foundation_group_tool_broker() constructs SQLiteGroupToolAuditSink, FoundationAuditAppendWitnessAuthorizer, AuditAppendWitnessCoordinator, and FoundationWitnessedGroupToolAuditSink. | A concrete Foundation-bound Group Tool audit composition exists. Each append revalidates the Foundation session, actor identity and exact scope; the broker requires the witnessed sink. | The factory accepts caller-supplied audit connection and witness store. The source does not select or prove an independently durable production witness store, production DB, deployed broker, or production failure domain. This Group Tool stream is separate from the 11 Protocol ports, TIA ToolBroker and Foundation AuditEvent. |
| TIA Agent Runtime | src/tia/agents/runtime.py, blob c72a6d1964cc388df44939d4d53a5ed2df501dbe; build_tia_agent_runtime() requires injected Foundation app, credential provider, executor, tool registry/adapters, invocation ledgers and audit sink. | A distinct TIA reference worker/ToolBroker composition exists, with Foundation capability authorization and optional secret gateway; lifecycle remains caller-owned. | The runtime does not select a model, start a worker process or activate tools. Its injected TIA audit sink is not a departmental sink or a universal replacement. Live provider/secret integration is not established by this factory. |
| Core Platform Runtime | src/ai_group_platform/runtime.py, blob 8b327e0d629356e9e0ef052bd71d6a2479c0d03a; PlatformRuntime composes SQLite outbox/inbox, worker, scheduler, health, incident, model and usage components on one caller-owned connection. | A local/reference Core Platform composition root exists; optional with_foundation() enforces the same SQLite connection for Foundation integration. | Constructor does not start threads, listeners, credentials or external providers. It does not construct the 11 departmental audit-port services or prove production storage, supervision, monitoring delivery or recovery domains. |
| D01 SLA Scan Runtime | src/group_operating_systems/tasks/sla_runtime.py, blob 19dd8c3cabbdf7ab55187dbdbfd432d74d96f7ea; build_sla_scan_reference_runtime() composes scheduler → outbox → bounded worker → transactional inbox/UoW → internal review-case repository over one supplied SQLite connection and exact Business scope. | A concrete D01 recurring SLA reference composition exists, with explicit schedule registration disabled by default and caller-driven run_cycle(). | It starts no threads or background jobs, sends no external delivery, and does not prove production supervisor, alert channel or on-call operation. It is not a configured sink for the 11 ports. |
| D01 Operations adapters | src/group_operating_systems/operations/tool_adapters.py, blob b38ff20ab83023fc20f5627fb7aee6e39cf7444a. | The adapter validates contracts and dispatches to already-injected application services. | It is not a factory for the services or their audit sinks; indexed service-container composition surfaced test fixtures only. |

### CI acceptance condition

The inspected .github/workflows/phase1-tests.yml at blob 50a7404f5f9fdcdc83cb55a0cde0bf2424af1a7d defines:

- Pull-request triggers include opened, synchronize, reopened and ready_for_review.
- The enterprise-batch-tests job condition is github.event_name == 'workflow_dispatch' || github.event.pull_request.draft != true.
- Therefore, a PR-triggered run for a Draft PR is intentionally SKIPPED. PR #941's Final Enterprise Batch run #2259 being skipped is consistent with this workflow condition; it is not a test pass or a test failure.
- Do not mark the PR ready or manually dispatch the workflow merely to force a green check. First complete source mapping, accepted cross-department contract and required governance reviews. The final Owner-directed enterprise acceptance remains a separate later gate after department work and open implementation PRs are resolved.

### Current disposition

The source census now distinguishes (a) the 11 departmental/Foundation Protocol ports under review, (b) concrete but separate Group Tool witnessed audit, (c) TIA ToolBroker audit, (d) Foundation AuditEvent, and (e) Core Platform/D01 SLA event-outbox and incident records. No cross-source durability, policy-class, identity, permission or acknowledgement transfer is inferred. No runtime, schema, API, permission, provider, credential, retention, deletion, replay, restore, deployment, external communication, spending or production change is authorized.


## 11. Explicit D05 policy-mapping request register — no implied class expansion

This register reconciles the 11-port inventory against the current D05 source-port hold and the exact bounded EC-07 decision. It is a request for policy-owner decisions, not a decision made by D02.

| Producer / action family | Current D05 evidence | Required D05 disposition | What must remain excluded until decided |
|---|---|---|---|
| WorkloadExchangeAuditSink — credential exchange `issued/denied` | Candidate EC-01 only; D05-W1-SOURCE-PORT-001 does not itself include this producer in a finalized source/action mapping | Confirm whether the precise workload-exchange source and action values are within existing EC-01 scope, or issue a bounded extension with actor, scope, source-of-record and failure/ack conditions | Do not classify it as Foundation AuditEvent merely because the credential issuer is Foundation-adjacent; do not infer a generic identity/workload wildcard |
| TaskCreationAuditSink — task creation | Candidate EC-07; not among the exact action values enumerated in D05-W1-EC07-001 | Decide whether task creation belongs in EC-07 and name exact action values/source and conditions | No blanket task lifecycle family |
| TaskTransitionAuditSink — task status transitions | Candidate EC-07; not among the exact action values enumerated in D05-W1-EC07-001 | Decide whether each relevant transition family belongs in EC-07 and specify exclusions/approval references | No generic `task.*` or all state changes |
| HandoffAuditSink — handoff create/accept/reject/cancel/escalate | Candidate EC-07; not among the exact action values enumerated in D05-W1-EC07-001 | Decide exact handoff actions and their policy/records boundary | No blanket workflow/handoff wildcard |
| TaskOutputAuditSink — submit/replay/review queue/accept/reject | Exact actions `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` are expressly within D05-W1-EC07-001, APPROVE-WITH-CONDITIONS | No class expansion required for these enumerated actions; D02/D01/Architecture-Security must still close the concrete durable sink, transaction, idempotency/replay and acknowledgement conditions | No other `output.*` actions |
| OperationsReadAuditSink — operational query/read evidence | Candidate EC-07 only; not expressly listed in D05-W1-EC07-001 | Decide exact read actions, whether result exposure is conditional on audit append, and records-purpose/minimization conditions | No blanket operational read or telemetry class |
| EvaluationRunAuditSink — evaluation started/completed/replay | Candidate EC-07 only; not expressly listed in D05-W1-EC07-001 | Decide exact evaluation lifecycle actions, record ownership and whether evaluation evidence is a distinct source family | No generic `evaluation.*` class |
| TalentProfileAuditSink — human profile create/update/read/version-read | UNCLASSIFIED under D05-W1-SOURCE-PORT-001 | D05 must determine policy class and exact action set, purpose, sensitivity, exclusions and conditions; D04 to review purpose/minimization | No HR/talent profile wildcard and no new permission implied |
| AgentCapabilityProfileAuditSink — agent capability profile create/update/read | UNCLASSIFIED under D05-W1-SOURCE-PORT-001 | D05 must determine policy class and exact action set, purpose, sensitivity, exclusions and conditions; D04 to review capability/identity minimization | No agent profile wildcard and no equivalence with human HR profile |
| TalentMatchAuditSink — human eligibility/matching outcome | UNCLASSIFIED under D05-W1-SOURCE-PORT-001 | D05 must determine policy class, exact outcome actions, purpose, access boundary and handling of capacity/competency evidence | No inference from task lifecycle EC-07 |
| AgentCapabilityMatchAuditSink — agent eligibility/matching outcome | UNCLASSIFIED under D05-W1-SOURCE-PORT-001 | D05 must determine policy class, exact outcome actions, purpose, access boundary and handling of capability/tool/concurrency evidence | No inference from human matching or task lifecycle EC-07 |

### Required D05 decision packet

For each proposed inclusion or extension, the policy steward must record:
1. exact producer, source module and action vocabulary (no wildcard);
2. included and excluded actions, including cross-class exclusions;
3. actor and scope provenance; identity distinctions must remain explicit;
4. record purpose, ownership, sensitivity/minimization conditions and D04 consultation;
5. source-of-record and whether the producer's event is authoritative, correlated, or only diagnostic;
6. append rejection, lost acknowledgement, side-effect ordering and UNKNOWN handling expectations;
7. required D01 operating response and Architecture/Security review evidence.

**D02 recommendation:** issue separate, bounded D05 dispositions for (a) the EC-01 workload exchange source, (b) each proposed EC-07 task/handoff/operations/evaluation extension, and (c) the four workforce/agent producer families. Do not bundle them into one blanket approval. The already-approved Task Output action list remains bounded and does not solve its sink/durability blocker.

**Source boundary:** D05-W1-EC07-001 is APPROVE-WITH-CONDITIONS for only its enumerated actions. D05-W1-SOURCE-PORT-001 is a conservative source-coverage hold, not a new class or permission decision. This table does not amend either decision.


## 12. Reconciliation with the Foundation producer inventory and GAP-06/GAP-07

Cross-read against current-main:
- `docs/implementation/W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md` (bounded Foundation producer/action inventory; descriptive only, not an approved class catalogue).
- `docs/implementation/W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md` (GAP-01..05 reference relay/witness tests recorded as covered; GAP-06 Foundation-to-Group-Tool witness bridge open; GAP-07 cross-store completeness inventory open).
- `docs/implementation/MASTER_EXECUTION_PLAN.md` (W1/#521 remains open and blocking W2).

### 12.1 Do not conflate the 11 injected Protocol ports with Foundation AuditEvent producers

The 11-port census concerns injected audit Protocols at departmental/Foundation-adjacent application boundaries. The Foundation producer inventory separately records producers that append the Foundation `AuditEvent` envelope. Similar action vocabulary, a Foundation authorization dependency, or a shared SQLite test fixture does not prove that an injected Protocol event is a Foundation AuditEvent or reaches the Foundation repository.

The existing Foundation envelope currently has event ID, actor, action, resource, one scope key, outcome, reason, occurrence time and correlation ID; the inspected model lacks explicit class/schema version, source-outbox identity, stream/epoch, sequence, witness intent or receipt. Its list interface lacks bounded cursor, snapshot, high-water and completeness assertion. Therefore it cannot be treated as a universal per-port source-of-record or complete-history proof.

### 12.2 Separate relay semantics are positive controls, not transferable guarantees

The Foundation producer inventory records that TIA reconciliation and usage relays append/confirm Foundation events and acknowledge source-outbox rows only after exact append/confirmation. The gap matrix further records reference tests for append-then-response-loss, exact read-back, conflict/duplicate ambiguity and retry behavior (GAP-01..05).

Those semantics are specific to the inspected TIA source-outbox relay paths. They do not transfer to the 11 injected Protocol ports, which have no identified common source-outbox/relay or concrete configured durable sink in the bounded composition search. Do not claim that the 11 ports inherit append-before-ack, exact read-back, idempotent delivery or lost-response recovery from TIA relay tests.

### 12.3 GAP-06 and GAP-07 relation

- **GAP-06 — Foundation-to-Group-Tool witness bridge:** separate from the 11-port composition question. It concerns a defined Foundation event class reaching the distinct Group Tool witness protocol and reconciling to its source outbox. No such end-to-end bridge was identified in the inspected paths.
- **GAP-07 — cross-store completeness:** a read-only reconciliation contract needs stable source IDs, immutable digests, exact scope, explicit per-source watermarks and deterministic complete pagination. Current Foundation list semantics and local relay health snapshots do not prove cross-store completeness.
- The 11-port census is an input to source/action classification and D05/D02 contract drafting; it is not itself a GAP-06 bridge or GAP-07 reconciler.

### 12.4 Contract closure implications

Before D02 can claim a port is covered by a Foundation or witnessed source, the evidence packet must identify the exact configured composition path, concrete sink type, stream/source identity, durable failure domain, append acknowledgement/read-back semantics, exact-scope authorization, and completeness/retention boundary. A matching interface name or passing in-memory fake test is insufficient.

**Disposition:** keep GAP-06 and GAP-07 OPEN; keep the 11-port concrete sink disposition as **NO NON-TEST PRODUCTION COMPOSITION ROOT OR CONFIGURED DURABLE SINK IDENTIFIED IN THE INSPECTED SOURCE/SEARCH SCOPE**. This remains a bounded finding, not a global absence claim. No bridge, reconciler, universal sink, schema or runtime change is authorized.


## 13. Census denominator — separately governed TIA and Group Tool audit ports

The 11-port count in this matrix is deliberately limited to **10 Group Operating Systems injected departmental/Foundation-adjacent audit Protocols plus one Foundation WorkloadExchangeAuditSink**. It is not a count of every audit-related interface in the repository.

The following are separate, already-bounded source streams and must not be added to the 11-port denominator or collapsed into its per-port sink analysis:

| Separate interface/source | Source path | Existing policy/source boundary | Why separate |
|---|---|---|---|
| `ToolAuditSink` | `src/tia/agents/tool_broker.py` | TIA ToolBroker / EC-08 | Per-call TIA tool invocation trail with task, correlation, scope, tool, idempotency and payload digest. It is not a Group OS task lifecycle sink and does not establish complete pre-start denial coverage by itself. |
| `ReconciliationAuditSink` | `src/tia/agents/reconciliation.py` | Provider reconciliation / EC-09 | Provider-usage reconciliation actions and outcomes; the Protocol's docstring refers to Foundation audit anchoring, but the concrete actor resolver, configured sink and durable composition must be assessed under the EC-09 source/outbox work, not inferred from the interface. |
| `GroupToolAuditSink` | `src/group_operating_systems/tools/broker.py` | Group Tool execution / EC-10 | Its contract explicitly requires the Foundation-authorized append-witness lifecycle. It is distinct from ordinary departmental audit Protocols and from Foundation AuditEvent itself. |
| `SecretAuditPort` | `src/group_foundation/secrets.py` | SecretAccessAuditEvent / EC-12 | Records operations reaching SecretAccessService. TIA-local and Foundation pre-Service denials remain separate authoritative sources; no fabricated Secret event. |

The dedicated streams above are still subject to their own source mapping, composition, acknowledgement, failure-domain and completeness requirements. Their presence does not establish a concrete production sink or durable coverage. Conversely, their separate status does not reduce the 11-port census.

**Disposition:** retain the 11-port denominator and source families as stated. Track the four dedicated interfaces through their existing EC-08/EC-09/EC-10/EC-12 work products. Do not create a universal sink, double-count events, or transfer guarantees between these streams.
