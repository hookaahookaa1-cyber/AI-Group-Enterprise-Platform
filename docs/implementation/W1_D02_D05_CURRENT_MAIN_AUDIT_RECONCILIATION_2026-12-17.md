# W1 D02/D05 — Current-Main Audit-Port, Event-Class & GAP-06/GAP-07 Reconciliation

**Document ID:** D02-W1-CURRENT-MAIN-AUDIT-RECONCILIATION-001  
**Review date:** 2026-12-17  
**Status:** BOUNDED SOURCE/TEST RECONCILIATION AND CROSS-DEPARTMENT REVIEW PACKET — DRAFT; NOT AN ACCEPTED TECHNICAL CONTRACT  
**Technical custodian:** D02 Technology & AI Systems  
**Policy steward:** D05 Legal & Governance  
**Operational consultation:** D01 Operations & Organizational Management  
**Records consultation:** D04 Learning, Development & Knowledge Management  
**Source baseline:** `main` at `e7bc4f689645dbc1dc03736d953719b51a145c5d`  
**Issue:** #521  
**Related decisions:** DEC-W1-001; DEC-AUTH-001; DEC-GROUP-003; D05-W1-SOURCE-PORT-001; D05-W1-EC01-001; D05-W1-EC07-001; D05-W1-EC09-001  
**Related evidence:** `W1_AUDIT_PORT_AND_NONFOUNDATION_PRODUCER_INVENTORY_SUPPLEMENT.md`; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; `W1_D02_CROSS_CLASS_AUDIT_TECHNICAL_RECONCILIATION_DRAFT.md`; `W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md`

> This record refreshes the bounded 11-interface census and its D05 mapping against current main. It does not establish a complete repository-wide AST census, configured production composition, durable audit coverage, a universal sink, a new policy class, an accepted schema/API, or W1 acceptance. It authorizes no runtime, permission, provider, credential, retention, replay, restore, deployment or production change.

## 1. Executive disposition

1. The bounded denominator remains **11 injected audit-port Protocols: 10 Group Operating Systems ports plus one Foundation WorkloadExchangeAuditSink**.
2. The source files for all 11 interfaces are present on current main. Their current blob SHAs are listed below. The focused tests use fakes/in-memory audit sinks; no concrete non-test configured durable sink or production composition root for these 11 ports was identified in the bounded source/search scope.
3. The old #949 D02 census PR was closed unmerged because its base was stale. Its useful findings were rechecked against current main and are restated here. This record does not merge or accept that draft.
4. **Important test refresh:** current-main `tests/test_task_output_application_service.py` is blob `19a07429ec781496253a946f3871fc8b159cf68c` and now contains three explicit audit-failure rollback/replay tests. Earlier statements that the inspected Task Output module had no audit-append failure tests are superseded. This test evidence still uses a fake sink and does not prove production durability, an external acknowledgement, or lost-response recovery.
5. D05's 12 policy classes are already dispositioned. The separate conservative source-port hold D05-W1-SOURCE-PORT-001 remains controlling: it prevents silent inclusion of newly found ports into those classes.
6. GAP-06 and GAP-07 remain **OPEN / REVIEW REQUIRED**. The questions in §§5–6 are the bounded packet for Architecture/Security, D01, D04 and D05 review. No new class, bridge, reconciler or common envelope is proposed as approved.

## 2. Current-main source/test inventory

**Revalidation update (2026-12-17):** all 11 source modules and 9 focused test modules referenced by the 7 December inventory still exist. A blob comparison found 18/20 unchanged and two changed: the WorkloadExchange source and its focused test. The current WorkloadExchange row below replaces the earlier 7 December narrative; see also `W1_EC01_WORKLOAD_EXCHANGE_CURRENT_MAIN_SOURCE_DELTA_2026-12-17.md`. The remaining 18 blob identities are unchanged. This does not establish production composition, durable sink configuration, or exhaustive repository coverage.

The following source and test blob SHAs were fetched from current `main` at `cf765cd3479bf30eaafc577067758344761cb1f1`. The test list is the focused module inspected for the named port, not a claim that it is the only related test in the repository.

| # | Port and source module (current source blob SHA) | Focused test module (current test blob SHA) | Observed boundary and test evidence |
|---:|---|---|---|
| 1 | `WorkloadExchangeAuditSink` — `src/group_foundation/cloud_run_workload_identity.py` — `92ed9de35325c77d465102eb2a10577815f050ec` | `tests/test_cloud_run_workload_identity.py` — `416b6878577e18ea3fe50755d38eb03b5e9782e2` | Current source records `denied` only for pre-issuer validation/replay/registration failures; if that denial append fails, the primary error is preserved with a bounded note. The issuer call is outside that denial block. Issuer exceptions, malformed results and post-issue `issued`-audit failures are not relabeled as denied; preserve **UNKNOWN** because issuance may have committed. Focused tests cover these cases with fake issuer/audit. Test-only idempotent issuer/status choreography exists in the same test module but is not wired into the production exchange Protocol. No production request ID, claims fingerprint, status lookup, authoritative NOT_FOUND, or safe re-delivery contract is established. |
| 2 | `TaskCreationAuditSink` — `src/group_operating_systems/tasks/application.py` — `2d652033d4912df49e74ef11fde19a5a1aaccc5f` | `tests/test_task_creation_application_service.py` — `11e5701bc1de11b3e9d6299a70d76d5ba7296d2f` | Captures principal/employee, task, exact scope, correlation and task type/version. Task, contract and audit call participate in the supplied transaction context. Test covers fake-sink audit failure rolling back task and contract, plus shared-connection validation. No durable configured sink or typed/lost-ack evidence. |
| 3 | `TaskTransitionAuditSink` — `src/group_operating_systems/tasks/lifecycle_application.py` — `9dc9acd6febd6756287374d23ed0a5564cf0b6d2` | `tests/test_task_lifecycle_application_service.py` — `67d7818c6f827467886d4be3ea076c4dc469154e` | Captures principal/employee, task, exact scope, correlation, from/to status, version, reason and approval reference. Task/contract and exposed assignee-verifier connections are checked for shared local transaction use. Test covers fake-sink audit failure rolling back the lifecycle transition. This is local transaction evidence, not a durable production sink. |
| 4 | `HandoffAuditSink` — `src/group_operating_systems/tasks/handoffs.py` — `b1860c57960071768e44302a75c53e3751382bb0` | `tests/test_task_handoff_workflow.py` — `221b87188c5b9388df7b2c18bd81c30a4e170121` | Captures principal/employee, handoff, exact scope, correlation, status transition, version and reason. Handoff/task/contract repositories share the supplied local transaction. Tests cover audit-failure rollback on creation and acceptance, with a single safe retry assertion. Fake sink only; no durable configured stream/ack. |
| 5 | `TaskOutputAuditSink` — `src/group_operating_systems/tasks/outputs.py` — `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7` | `tests/test_task_output_application_service.py` — `19a07429ec781496253a946f3871fc8b159cf68c` | Emits exact actions `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted` and `output.review.rejected`. Output writes and audit calls use the supplied transaction context. Current tests explicitly cover submission audit failure rolling back persistence, replay audit failure preserving the existing output, and review audit failure rolling back the decision. The injected test sink is not a configured durable production sink and these tests do not establish a typed external acknowledgement or lost-response recovery. |
| 6 | `OperationsReadAuditSink` — `src/group_operating_systems/operations/query_service.py` — `649ada575315dbc04788b035af626cb7d03544d3` | `tests/test_operations_query_service.py` — `d3e9bd2c9f91d9591be3e8ed055a40ea7f594253` | Captures principal/employee, operation, resource, exact scope, correlation and result count. Read audit is called after query result assembly. Tests cover exact-scope authorized/audited read and permission denial before data read/audit; no audit-sink append-failure test was found in this focused module. Response-versus-audit-failure behavior and durable sink remain unresolved. |
| 7 | `EvaluationRunAuditSink` — `src/group_operating_systems/evaluation/runner.py` — `25151f43578f9f6078c297d8c17547d5caec88f0` | `tests/test_department_evaluation_runner.py` — `d4eb00cd9bcc42eb03f4c0eeca2e40dfba821081` | Emits `evaluation.started`, `evaluation.completed` and `evaluation.replay`. Started is appended before case execution; the run repository record is created before completed append. The service exposes no shared transaction-context contract for this sequence. Focused tests cover normal lifecycle/replay, not start/completion append failure or lost acknowledgement. A persisted run with missing completion evidence remains a reconciliation question. |
| 8 | `TalentProfileAuditSink` — `src/group_operating_systems/hr/service.py` — `826d8015e238a22014f975dfd3c834bb3babfc3b` | `tests/test_human_talent_registry.py` — `7c972529df1d7bbc6e8214a193c76c4f440ea908` | Emits `profile_created`, `profile_updated`, `profile_read` and `profile_version_read`; metadata includes actor principal/employee, target employee, Group, profile version and purpose. Calls use a supplied transaction context. Focused tests use a fake profile audit sink; no sink-failure rollback/lost-ack test or configured durable sink was identified. |
| 9 | `AgentCapabilityProfileAuditSink` — `src/group_operating_systems/workforce/agent_service.py` — `9855622383a8646723cc5b56a3fe67db87760f4c` | `tests/test_agent_capability_registry.py` — `48fc25bc60bd526b6a0245dac1103bc8ddb69046` | Emits `agent_capability_profile_created`, `agent_capability_profile_updated` and `agent_capability_profile_read`; metadata includes actor principal/employee, target employee, Group, version and purpose. Calls use a supplied transaction context. Tests use a fake profile audit sink; no sink-failure rollback/lost-ack test or configured durable sink was identified. |
| 10 | `TalentMatchAuditSink` — `src/group_operating_systems/hr/matching.py` — `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4` | `tests/test_human_talent_registry.py` — `7c972529df1d7bbc6e8214a193c76c4f440ea908` | Emits eligible/ineligible and capacity-reservation-failure decisions with task/employee/scope, reason codes, matched competencies/gaps and effort/capacity. The matcher has no transaction-context parameter; coupling to task/capacity state depends on caller composition. Tests use a fake MatchAudit; no sink-failure test was found. A failed audit after reservation requires an explicit transaction/UNKNOWN rule. |
| 11 | `AgentCapabilityMatchAuditSink` — `src/group_operating_systems/workforce/agent_matching.py` — `e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d` | `tests/test_agent_capability_registry.py` — `48fc25bc60bd526b6a0245dac1103bc8ddb69046` | Emits eligible/ineligible and concurrency-reservation-failure decisions with task/agent employee/scope, reason codes, missing capabilities/tool versions, competency gaps and concurrency values. Transaction coupling depends on caller composition. Tests use a fake MatchAudit; no sink-failure test was found. A failed audit after slot reservation requires an explicit transaction/UNKNOWN rule. |

### 2.1 What the source inventory does and does not establish

- The task creation, task transition, handoff, task output, Operations read, HR profile and agent profile services expose explicit transaction-context/shared-connection expectations. That proves local transaction participation only when the injected repositories and sink actually share the participating transaction.
- The two matching verifiers rely on caller-level transaction coupling; their own interfaces do not expose a transaction-context parameter.
- Workload credential exchange and evaluation-run lifecycle have materially different side-effect/append ordering from the task/HR transactional services.
- No source file above declares a concrete production sink implementation. Bounded constructor/composition searches across the API factory, Core Platform Runtime, TIA Agent Runtime, D01 SLA reference runtime, Operations adapter builder and focused tests did not identify a non-test production composition root for these 11 ports. This is a bounded negative finding, not proof that dynamic, external or unsearched deployment wiring does not exist.
- Test fakes and a shared in-memory SQLite connection do not establish independent storage, administrative separation, production retention, durable acknowledgement or complete history.

## 3. D05 event-class reconciliation — preserve the exact current boundaries

D05 has recorded dispositions for EC-01 through EC-12. The additional source-port hold D05-W1-SOURCE-PORT-001 is a separate conservative classification decision; it is not an event class and does not amend the existing per-class decisions.

| Source family | Current D05 mapping | Reconciliation result |
|---|---|---|
| WorkloadExchangeAuditSink | Candidate EC-01 under D05-W1-SOURCE-PORT-001. EC-01 itself is approved with conditions for identity/authentication/session, including workforce/workload identity. | Do not treat the class-level EC-01 approval as proof that this exact WorkloadExchange source/action/actor/acknowledgement mapping has been dispositioned. D05 must confirm exact inclusion/exclusion and source-of-record. |
| TaskCreationAuditSink | Candidate EC-07, not included in the exact action list of D05-W1-EC07-001. | Requires a separate bounded D05 extension/disposition before classification. |
| TaskTransitionAuditSink | Candidate EC-07, not included in the exact action list of D05-W1-EC07-001. | Requires exact transition/action vocabulary, exclusions and D05 disposition; no generic `task.*` inclusion. |
| HandoffAuditSink | Candidate EC-07, not included in the exact action list of D05-W1-EC07-001. | Requires exact handoff action vocabulary and D05 disposition; no blanket workflow/handoff wildcard. |
| TaskOutputAuditSink | Exact five actions listed in §2 are expressly covered by D05-W1-EC07-001, APPROVE-WITH-CONDITIONS. | No class extension is required for those five exact actions. The concrete sink, transaction/acknowledgement and operational UNKNOWN conditions remain open. No other `output.*` action is included. |
| OperationsReadAuditSink | Candidate EC-07 only; not expressly included in D05-W1-EC07-001. | Requires a bounded decision on exact read actions, whether response delivery depends on audit append, and purpose/minimization. |
| EvaluationRunAuditSink | Candidate EC-07 only; not expressly included in D05-W1-EC07-001. | Requires exact evaluation lifecycle actions, record ownership and a D05 disposition. |
| TalentProfileAuditSink | UNCLASSIFIED under D05-W1-SOURCE-PORT-001. | D05 decision required on human talent-record purpose, included/excluded actions, sensitivity/minimization and access boundary; D04 consultation required. |
| AgentCapabilityProfileAuditSink | UNCLASSIFIED under D05-W1-SOURCE-PORT-001. | D05 decision required on AI workforce capability-profile purpose, included/excluded actions and minimization; do not equate it automatically with human HR profile records. |
| TalentMatchAuditSink | UNCLASSIFIED under D05-W1-SOURCE-PORT-001. | D05 decision required on matching-decision evidence, purpose, competency/capacity fields and access boundary. |
| AgentCapabilityMatchAuditSink | UNCLASSIFIED under D05-W1-SOURCE-PORT-001. | D05 decision required on agent matching evidence, capability/tool-version/concurrency fields and access boundary. Do not infer the human matching classification. |

### 3.1 Separate interfaces that are not in the 11-port denominator

- TIA `ToolAuditSink` — EC-08.
- TIA `ReconciliationAuditSink` — EC-09; the EC-09 decision explicitly does not include the service-level Protocol calls as Foundation event actions without a verified concrete producer/adapter.
- Group Tool `GroupToolAuditSink` — EC-10, with its separate witnessed Group Tool event model.
- Foundation `SecretAuditPort` / `SecretAccessAuditEvent` — EC-12, separate from Foundation `AuditEvent` and Group Tool witnessed events.

Foundation `AuditEvent`, the Group Tool witnessed stream, SecretAccessAuditEvent and TIA source outboxes remain distinct evidence sources. Do not merge them, double-count them, or transfer one source's append-before-ack/witness guarantees to another.

## 4. Current D02/Architecture evidence boundary

The current-main D02 cross-class reconciliation draft and the existing Architecture/Security, D01 and D04 review records remain review material, not an accepted technical contract. In particular:

- A declared Protocol is not a concrete configured sink.
- A shared SQLite transaction is not proof of independent durability or administrative failure-domain separation.
- A test fake is not production adapter evidence.
- A successful business mutation followed by an unconfirmed audit append is not a confirmed denial or confirmed non-execution; preserve UNKNOWN.
- No common source ID, event ID, sequence, schema version, stream/epoch, cursor/high-water token or completeness assertion may be invented across unrelated source models.
- DEC-GROUP-003 controls the assurance model for this private Owner-operated project: external independent assurance or a third-party reviewer is not an internal delivery prerequisite. Owner-led internal verification remains required; do not claim independent certification. This does not waive technical controls or the Owner's reserved approval.

## 5. GAP-06 — Foundation event-class bridge: review questions

GAP-06 is not solved by the 11-port census. It concerns the explicit relationship, if any, between governed Foundation AuditEvent classes and the separate Group Tool append-witness protocol. The existing source inventory and Group Tool recovery-source models are not interchangeable.

Architecture/Security and D05 must resolve:

1. **Policy scope:** Which exact Foundation producer/action families are witness-required, Foundation-only, or excluded? Who owns the versioned classification and change control? Which source/action pairs remain unclassified?
2. **Canonical correlation envelope:** Which stable source-store/outbox ID, source event ID, Foundation event ID, immutable digest and canonicalization version, exact Group/Company/Business scope, event-class/schema/policy version, stream/epoch mapping, and witness intent/receipt references are required? Which identifiers remain source-local?
3. **Acknowledgement order:** What exact event must be durably acknowledged at each source boundary? For any future witness-required class, is source terminal acknowledgement withheld until the exact Foundation append and verified committed witness receipt are read back? Define `COMMITTED`, `REJECTED` and `UNKNOWN` separately; do not imply cross-store atomicity.
4. **Trust/failure boundaries:** Which principal authorizes the append and witness operation at exact scope? What independent failure domains and receipt-authenticity checks are required? Which outages or ambiguous responses leave work pending/quarantined?
5. **Quarantine/replay authority:** Which existing D01 incident/evidence/workflow controls own quarantine, status resolution and any replay approval? Require separation between preparer, executor, reviewer and reserved approver as applicable. No self-approved or blind replay.

**D01 questions:** Define operator-visible states, acknowledgement timeout handling, quarantine/incident escalation, ownership of status resolution, retry limits and the evidence needed before a retry. Do not treat a notification or local outbox status as the source of truth.

**D04 questions:** Define source provenance, payload minimization, purpose/access constraints, retention/expiry evidence and how a retention-limited source affects completeness. No retention period or legal-hold value is set here.

**D05 questions:** Provide exact class/source/action inclusion and exclusion decisions before D02 freezes any bridge mapping. D05-W1-SOURCE-PORT-001 remains in force until those decisions are recorded.

## 6. GAP-07 — complete-history enumeration: review questions

The current Foundation `list_audit_events` interface does not expose a bounded cursor, snapshot token, stable cross-store ordering boundary, source high-water mark or completeness assertion. The Group Tool witness manifest and TIA relay-health snapshots are separate views; neither proves complete Foundation history.

Architecture/Security and D02 must resolve:

1. **Source inventory:** Which exact stores/streams must be enumerated for each accepted event class? For each adapter, identify source/store identity, exact scope, event class/schema version, declared sequence/time range and authorization boundary.
2. **Snapshot/high-water:** Can each source issue a stable snapshot token and high-water mark that pin one immutable enumeration window? What happens when a source cannot provide one?
3. **Cursor/pagination:** What stable ordering key and cursor are used? Can pagination resume without gaps or duplicates against the same snapshot after restart? How is the terminal page and total completeness proved?
4. **Identity/integrity:** Which immutable source/event IDs and canonical digests are returned? How are duplicates, conflicting IDs, digest mismatch, sequence gaps, stale snapshots and retention-expired ranges represented?
5. **Result semantics:** Preserve `CONFIRMED_MATCH`, `CONFIRMED_GAP`, `CONFLICT` and `UNKNOWN/NOT_PROVABLE`. A missing row is `CONFIRMED_GAP` only when both relevant source enumerations are complete for the same declared scope/range. Partial pages, inconsistent/stale watermarks, access denial, retention expiry or unavailable sources force UNKNOWN.
6. **Read-only boundary:** The first reconciler remains read-only. It must not acknowledge source records, mutate or repair events, synthesize evidence, delete data, advance checkpoints, release append blocks or trigger replay.

**D01 questions:** Define how incomplete/unknown enumerations are surfaced and quarantined operationally, who owns follow-up and what escalation occurs when a source remains unavailable.

**D04 questions:** Define what historical range can lawfully/operationally be queried, how expiry or deletion is represented, and what provenance accompanies each page. Do not infer completeness beyond retained records.

**D05 questions:** Confirm which event classes and source families are in scope before D02 defines enumeration requirements. No wildcard source inventory or retention assumption is approved.

## 7. Review handoff and next dependency-safe sequence

1. **D02:** preserve this source/test map and prepare the source-specific technical contract only after the policy/source mapping questions are answered. Do not create a universal sink or common stream.
2. **D05:** record bounded source/action dispositions for the candidate/unclassified rows in §3; preserve all existing EC-01–EC-12 boundaries and conditions.
3. **Architecture/Security:** review GAP-06 bridge scope, trust boundary, identifiers, receipt verification, acknowledgement order and GAP-07 complete-enumeration semantics.
4. **D01:** define UNKNOWN, quarantine, status resolution, incident escalation and retry/replay operating controls for each distinct source boundary.
5. **D04:** review record purpose, provenance, minimization, access and lifecycle constraints.
6. **Owner path:** escalate only questions reserved by the existing authority framework (e.g. material architecture/security exception, provider/cost commitment, production trust-root/key custody, retention/legal-hold or deployment/launch decision). No such decision is requested or granted by this document.
7. **Owner-led internal verification:** once the bounded technical and departmental conditions are reconciled, prepare exact source/test evidence for Owner-led acceptance under DEC-GROUP-003. No independent certification is claimed.

**Current status:** GAP-06 OPEN / REVIEW REQUIRED; GAP-07 OPEN / REVIEW REQUIRED; W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 not accepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.

## 8. Non-authorization

This record does not approve:
- a new event class or expansion of EC-01–EC-12;
- a universal audit sink, Foundation-to-Group-Tool bridge, reconciler, shared schema/API or migration;
- permissions, identity equivalence, credential issuance, replay/restore authority or key custody;
- retention, legal hold, deletion, export or data-residency values;
- provider, paid service, external trust anchor, deployment, production activation, commercial outreach or launch;
- W1, W2–W7 or production acceptance.

**Disposition:** current-main bounded source/test and D05 boundary reconciliation prepared. The next work is cross-department review of the exact GAP-06/GAP-07 questions, not runtime implementation.


## 9. Current-main revalidation boundary (17 December 2026)

This refresh updates only the 11-port source/test inventory and the WorkloadExchange row. The EC-01…EC-12 class boundaries and D05-W1-SOURCE-PORT-002 dispositions remain unchanged. The detailed EC-01…EC-10 mapping narratives and the cross-department crosswalk in historical PR #1067 were not imported by this document; they require separate current-source and policy review. Current W1 updates #1672–#1676 supersede/refine portions of the old W1 identity, authorization, denial, receipt and source-provenance analysis. GAP-06/GAP-07 remain OPEN / REVIEW REQUIRED, and Issue #521 remains OPEN / BLOCKING W2.
