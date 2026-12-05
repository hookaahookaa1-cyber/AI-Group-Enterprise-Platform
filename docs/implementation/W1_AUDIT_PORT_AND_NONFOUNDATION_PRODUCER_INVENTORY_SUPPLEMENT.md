# W1 — Additional Audit Ports, Non-Foundation Producers & Classification Gaps

**Document type:** Bounded current-main source inventory supplement  
**Date:** 2026-12-05  
**Status:** DESCRIPTIVE / NOT A D05 POLICY DISPOSITION / NOT A COMPLETE REPOSITORY CENSUS  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational consultation:** D01 Operations & Organizational Management  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Source baseline:** current main at d30e4bf01b80825019f53655c90a77b2cd6e1955  
**Search/review method:** bounded GitHub code search for AuditEvent constructors, audit sink/port protocols, and source-file inspection

> A Protocol or injected audit sink is an audit-capable interface, not proof that a concrete sink is configured, durable, complete or independently administered. This supplement does not assign a new policy class, approve a schema, authorize runtime changes or establish production audit coverage.

## 1. Why this supplement exists

The existing W1 Foundation Audit Event Producer Inventory maps Foundation AuditEvent producers, TIA relays, Group Tool events and SecretAccessAuditEvent. Additional current-main code search identifies audit-like interfaces outside those three source models. Some are explicit injected Protocols; others are source adapters. They must be included in the D02 producer/call-site census so the platform does not mistake a declared port for an implemented authoritative audit stream.

The bounded search identified these source families and interfaces. This list is not a full AST/static-analysis census; dynamic imports, alternate compositions and unsearched event mechanisms may remain.

## 2. Concrete source adapters already identified

| Interface / adapter | Source path | Observed behavior | Coverage boundary |
|---|---|---|---|
| Foundation AuditEvent producers | src/group_foundation/* and src/tia/application.py | Multiple application/governance/access/evidence producers append Foundation AuditEvent through RegistryRepository | Foundation list_audit_events remains filtered; no complete snapshot/high-water/cursor/terminal proof |
| TIA ToolBroker ToolAuditSink | src/tia/agents/tool_broker.py; src/tia/agents/audit_sink.py | FoundationRegistryToolAuditSink implements record_attempt and appends payload-minimized Foundation AuditEvent with action tia.tool.invoke | Concrete adapter exists; durability is that of injected repository; current TIA role-ID vs employee-ID mapping remains an Architecture/Security blocker |
| GroupToolBroker GroupToolAuditSink | src/group_operating_systems/tools/broker.py; src/group_operating_systems/tools/foundation_context.py; src/group_operating_systems/tools/audit.py; audit_witness.py | FoundationWitnessedGroupToolAuditSink requires the append-witness coordinator and writes PreparedGroupToolAuditEvent through the separate Group Tool sink/witness lifecycle | This is the Group Tool stream; it is not a Foundation AuditEvent-to-witness bridge |
| SecretAccessAuditEvent / SecretAuditPort | src/group_foundation/secrets.py | SecretAccessService emits metadata-only secret lifecycle events through a separate port; in-memory sink is reference/test only | Current model lacks stable event/operation/stream/sequence/schema identity and durable history |
| TIA source outboxes | src/tia/agents/reconciliation_outbox.py; model_usage_audit.py | Provider reconciliation, provider usage and model usage outboxes append Foundation AuditEvent and acknowledge source records after exact confirmation | Source-owned outboxes remain separate; no Group Tool witness bridge or independent Foundation witness coverage is established |

## 3. Additional injected audit ports — concrete configured sinks not established by this review

| Port / service | Source path | Observed metadata/actions | Transaction / source observation | D05 policy mapping status |
|---|---|---|---|---|
| WorkloadExchangeAuditSink | src/group_foundation/cloud_run_workload_identity.py | Outcome issued/denied, internal_subject, reason_code | Injected Protocol; no concrete configured sink identified in bounded search; not the same model as Foundation AuditEvent | Candidate EC-01 identity/workload credential issuance; D05 disposition required before inclusion |
| TaskCreationAuditSink | src/group_operating_systems/tasks/application.py | Trusted principal/employee, task ID, exact scope, correlation, task type/version | Called within shared transaction with task and execution-contract repositories; concrete sink/stream not identified | Candidate EC-07 task lifecycle; D05 extension decision required |
| TaskTransitionAuditSink | src/group_operating_systems/tasks/lifecycle_application.py | Principal/employee, task, scope, correlation, from/to status, version, reason, approval reference | Called within transaction with task/contract repositories and capacity transitions; concrete sink/stream not identified | Candidate EC-07 task lifecycle; D05 extension decision required |
| TaskOutputAuditSink | src/group_operating_systems/tasks/outputs.py | output.submit, output.submit.replay, output.review_queue.read, output.review.accepted/rejected; digest and evidence count | Protocol-only in service; exact concrete durable sink not established; existing Architecture/Security blocker | EC-07 decision already names this gap; no production completeness claim |
| HandoffAuditSink | src/group_operating_systems/tasks/handoffs.py | Handoff identity, exact scope, correlation, from/to status, version and reason | Injected Protocol; handoff state and audit are called inside a shared transaction; concrete sink/stream not identified | Candidate EC-07 workflow handoff; D05 extension decision required |
| OperationsReadAuditSink | src/group_operating_systems/operations/query_service.py | Principal/employee, operation, resource, exact scope, correlation, result count | Injected Protocol; read audit is called after query result is assembled; concrete sink/stream not identified | Candidate EC-07 operational read evidence; D05 extension decision required |
| EvaluationRunAuditSink | src/group_operating_systems/evaluation/runner.py | evaluation.started, evaluation.completed, evaluation.replay; suite ref, status, case counts | Injected Protocol; audit calls surround run execution and repository persistence; no concrete configured sink identified | Candidate EC-07 operational/evaluation workflow; D05 extension decision required |
| TalentProfileAuditSink | src/group_operating_systems/hr/service.py | profile_created, profile_updated, profile_read, profile_version_read; actor principal/employee, target employee, Group, version, purpose | Injected Protocol; called inside shared transaction with profile repository; concrete sink/stream not identified | Workforce/talent record family; no current D05 class assignment approved |
| AgentCapabilityProfileAuditSink | src/group_operating_systems/workforce/agent_service.py | agent_capability_profile_created/updated/read; actor principal/employee, target employee, Group, version, purpose | Injected Protocol; called inside shared transaction with capability-profile repository; concrete sink/stream not identified | AI workforce capability profile family; no current D05 class assignment approved |
| TalentMatchAuditSink | src/group_operating_systems/hr/matching.py | Eligible/ineligible match, task/employee/scope, reason codes, competencies/gaps, effort/capacity | Injected Protocol; some audit calls occur around capacity reservation; no transaction port or concrete sink identified in bounded review | Workforce matching/assignment decision evidence; class mapping and failure behavior require D05/D01/D04 review |
| AgentCapabilityMatchAuditSink | src/group_operating_systems/workforce/agent_matching.py | Eligible/ineligible agent match, task/employee/scope, reason codes, missing capabilities/tool versions, concurrency data | Injected Protocol; called around concurrency reservation; no concrete sink identified | AI workforce matching evidence; class mapping and failure behavior require D05/D01/D04 review |
| ReconciliationAuditSink | src/tia/agents/reconciliation.py | actor/reviewer role IDs, exact scope, case, action/outcome, correlation, evidence digest | Protocol claims Foundation audit anchor; bounded Architecture/Security review found fake/test sink and no production actor resolver/configuration | Candidate EC-09; existing Architecture/Security blocker remains |
| TIA ToolAuditSink | src/tia/agents/tool_broker.py | Tool invocation attempt lifecycle, idempotency, payload digest, approval ref, outcome | Protocol has a concrete FoundationRegistryToolAuditSink adapter; actual production composition and identity binding remain separate proof requirements | EC-08 existing bounded mapping |
| GroupToolAuditSink | src/group_operating_systems/tools/broker.py | Witnessed invocation with trusted context, principal/employee/task/correlation/scope/tool/idempotency/digest/outcome | Protocol requires record_witnessed_attempt; concrete FoundationWitnessedGroupToolAuditSink uses Group Tool witness model | EC-10 existing bounded mapping; not a Foundation bridge |

## 4. Technical observations and risk

1. **Port is not sink:** the service constructor accepting an audit Protocol proves dependency injection, not that production composition supplies a concrete sink or that the sink persists to an authoritative source.
2. **Transaction is not durability:** a shared SQLite transaction may provide local atomicity for the participating repositories. It does not prove independent storage, external side-effect atomicity, production retention or a separate administrative failure domain.
3. **Metadata sensitivity varies:** workforce profiles and matching ports can include employee/principal references, competency gaps, qualification references, purpose, capacity and task-assignment details. D04 field-level minimization and D05 policy classification are required before those records are copied into any common envelope.
4. **Audit after side effect:** talent matching ports are invoked around capacity reservation; operations read audit occurs after query result assembly; evaluation audit spans run start/completion. D02 must map exact ordering, transaction ownership and failure behavior before claiming complete evidence.
5. **Distinct actor models:** workload subject, trusted principal, employee, role ID, agent employee ID and Group Tool principal are distinct identifiers. Never infer equivalence from matching strings or display labels.
6. **No class inference from method names:** protocol names and action strings are implementation details. D05 must make the policy-class decision from control objectives and source evidence.

## 5. D05 conservative classification decision for this supplement

Until a separate D05 extension decision is recorded:

- Keep existing approved EC-01–EC-12 policy-class boundaries unchanged.
- Do not silently fold the newly identified workforce/talent profile or matching ports into EC-06 or EC-07.
- Treat WorkloadExchangeAuditSink as a candidate EC-01 source; treat task creation/transition/handoff/evaluation/operations read ports as candidate EC-07 sources; treat ReconciliationAuditSink as candidate EC-09; preserve TIA ToolBroker as EC-08 and Group Tool as EC-10.
- Keep TalentProfile, AgentCapabilityProfile, TalentMatch and AgentCapabilityMatch as **UNCLASSIFIED / D05 DECISION REQUIRED** pending a policy review of employee/talent records, purpose limitation and access controls.
- Do not treat an audit port without a concrete source mapping as evidence that the event was durably recorded.
- D05 extension decisions must specify included producer/action values, exclusions, actor/scope provenance, records sensitivity/minimization conditions, source-of-record, failure/acknowledgement expectations and downstream D01/D02/D04/Architecture-Security/AD-040 review.

This conservative coverage hold is recorded as D05-W1-SOURCE-PORT-001 in the Decision Register. It is not a new event class or permission decision.

## 6. D02 next actions

1. Enumerate all audit Protocols and concrete adapters in current main, including alternate composition paths and tests.
2. For each port, identify its concrete adapter/runtime composition or explicitly record NO CONCRETE SINK IDENTIFIED.
3. Map exact actions/outcomes, actor identity, resource, Group/Company/Business scope, correlation, transaction boundaries and append-failure behavior.
4. Trace all producer calls to tests for denial, exception, lost acknowledgement, transaction rollback, replay and minimization.
5. Keep source-specific IDs and evidence stores distinct; do not invent a universal stream or assume Foundation bridge coverage.
6. Return candidate class additions to D05 for a versioned decision before schema or runtime implementation.

## 7. D01 / D04 / Architecture-Security handoff

- **D01:** define operational UNKNOWN/quarantine behavior where a service can perform a business mutation or capacity reservation but its injected audit sink fails or is unavailable.
- **D04:** assess purpose limitation, field minimization and record ownership for workforce/talent profiles and matching outcomes; do not assign retention or sensitivity values.
- **Architecture/Security:** verify actual runtime compositions, common-mode failure domains, trusted actor/scope binding and whether a port is wired to an authoritative store.
- **AD-040:** independently challenge the complete source census and evidence after the cross-department contract is reconciled; remains NOT ASSIGNED / NOT STARTED.

## 8. Non-authorization

This supplement does not:
- add or approve a new D05 event class;
- grant HR, workforce, task, operations or audit-history permissions;
- authorize any new audit sink, schema, adapter, bridge, database, provider or credential;
- set sensitivity, retention, legal hold, deletion, export or data-residency policy;
- authorize runtime implementation, replay, restore, deployment, production activation or launch.

**Disposition:** source coverage remains BOUNDED / INCOMPLETE. The identified Protocol-only surfaces and unclassified workforce/talent records are open W1 coverage items. W1/#521 remains OPEN; W2 remains BLOCKED pending W1 acceptance.
