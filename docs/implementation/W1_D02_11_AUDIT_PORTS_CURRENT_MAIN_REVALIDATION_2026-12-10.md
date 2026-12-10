# W1 D02 — Current-Main Revalidation of the 11 Injected Audit Ports (2026-12-10)

**Evidence baseline:** `main` at `c1f600b7395b7627f51aa24aff2141ef8be03b29`  
**Authority boundary:** D05-W1-SOURCE-PORT-002; DEC-W1-GAP06-001; DEC-W1-SEC06-001; DEC-W1-GAP07-001  
**Status:** BOUNDED SOURCE REVALIDATION — no D05 class expansion, no D02 acceptance, no runtime authorization  
**Purpose:** re-open the exact 11 Protocol ports from the 2026-12-05 supplement against current-main source, identify call sites, actor/scope, transaction ordering and composition evidence, and record source-specific blockers.

## 1. Executive result

The 11-port list remains a separate inventory from the 77 direct Foundation `AuditEvent(...)` constructor rows. Re-reading the 11 current-main source files confirms that the ports are still injected interfaces, not automatically Foundation AuditEvent producers. A bounded constructor-name search returned only test compositions for the reviewed service constructors; this does not prove the absence of alternate factories, dependency injection, reflection, external launch configuration or hosted wiring.

The current review confirms three distinct dispositions:

1. **One port is included only within an existing exact D05 boundary:** `TaskOutputAuditSink`, and only the five EC-07 actions already approved.
2. **Six ports remain excluded/deferred as specified by D05-W1-SOURCE-PORT-002:** Workload Exchange is deferred as a candidate EC-01 source; Task Creation, Task Transition, Handoff, Operations Read and Evaluation Run are not included in EC-07.
3. **Four workforce/talent ports remain UNCLASSIFIED:** Talent Profile, Agent Capability Profile, Talent Match and Agent Capability Match. They are not silently assigned to EC-06/07.

No source in this review is approved for a Foundation-to-Group-Tool witness bridge. No new event class, permission, common envelope, durable sink or production composition is inferred.

## 2. Source files re-read on current main

| Port | Current-main source blob SHA | Observed call sites |
|---|---|---|
| WorkloadExchangeAuditSink | `0a5120bf9f726c5257b26eb48a3d0546d1c41aab` | `cloud_run_workload_identity.py:94,98` |
| TaskCreationAuditSink | `2d652033d4912df49e74ef11fde19a5a1aaccc5f` | `tasks/application.py:140` |
| TaskTransitionAuditSink | `9dc9acd6febd6756287374d23ed0a5564cf0b6d2` | `tasks/lifecycle_application.py:275` |
| TaskOutputAuditSink | `d2ce3a7be6ea0c9bbd4fd0f6a40927333c324dc7` | `tasks/outputs.py:459,488,523,595` |
| HandoffAuditSink | `b1860c57960071768e44302a75c53e3751382bb0` | `tasks/handoffs.py:636,747` |
| OperationsReadAuditSink | `649ada575315dbc04788b035af626cb7d03544d3` | `operations/query_service.py:131` |
| EvaluationRunAuditSink | `25151f43578f9f6078c297d8c17547d5caec88f0` | `evaluation/runner.py:369,380,458` |
| TalentProfileAuditSink | `826d8015e238a22014f975dfd3c834bb3babfc3` | `hr/service.py:117,148,173,199` |
| AgentCapabilityProfileAuditSink | `9855622383a8646723cc5b56a3fe67db87760f4c` | `workforce/agent_service.py:108,137,162` |
| TalentMatchAuditSink | `d25d1ab68b7f24687e6a97e4f40eefa3eff056f4` | `hr/matching.py:281,301,313` |
| AgentCapabilityMatchAuditSink | `e6b437e1056f9a3888fe41c74c9a9d0814cf7f9d` | `workforce/agent_matching.py:217,237,250` |

Line numbers are from the fetched current-main files at the stated baseline. The source SHA is the primary locator if lines move.

## 3. Port-by-port current behavior

### 3.1 WorkloadExchangeAuditSink — DEFERRED, candidate EC-01 only

**Source:** `src/group_foundation/cloud_run_workload_identity.py`

- Interface fields: `outcome`, optional `internal_subject`, `reason_code`; no event ID, correlation ID, exact Group/Company/Business scope, stream/version or typed acknowledgement in the port.
- Exact outcomes currently passed: `issued` and `denied`.
- Sequence: verify bootstrap identity; consume replay identifier; resolve active registration; issue internal credential; append `issued`; return credential.
- The broad `except Exception` also encloses the successful `issued` append. If that append raises after the credential was issued, execution attempts a second audit call with `denied` / `bootstrap_verification_or_exchange_failed`, then re-raises. This can misstate the credential issuance outcome. A failure of the denial append can also replace the original failure.
- The audit port is not part of a declared transaction with replay-store consumption or credential issuance. No concrete sink was established in the bounded constructor search.
- Exact service constructor search for `CloudRunWorkloadCredentialExchange(` returned test paths only: `tests/test_cloud_run_workload_identity.py` and `tests/test_cloud_run_workload_credential_contract.py`.

**Required:** separate exchange outcome from audit-delivery outcome; define post-issue acknowledgement ambiguity; preserve no-secret metadata; identify exact actor/scope and concrete sink/composition. D05 inclusion remains deferred; EC-01 approval alone does not include this port.

### 3.2 TaskCreationAuditSink — NOT INCLUDED in EC-07

**Source:** `src/group_operating_systems/tasks/application.py`

- Receives principal ID, employee ID, task ID, typed scope, correlation ID, task type and task-type version.
- Called after task creation and execution-contract attachment inside a caller-supplied shared transaction.
- The service verifies task and contract repositories share one connection. It does not prove that the injected audit sink writes to that same connection or to an authoritative durable stream.
- Exact constructor search for `TaskCreationApplicationService(` returned `tests/test_task_creation_application_service.py`, `tests/test_d01_integrated_task_cycle.py` and `tests/test_venture_approved_draft_task_creation.py`; no production composition was returned by this bounded search.

**Required:** no EC-07 action is inferred. Any future extension needs a new D05 decision and a concrete sink/transaction binding.

### 3.3 TaskTransitionAuditSink — NOT INCLUDED in EC-07

**Source:** `src/group_operating_systems/tasks/lifecycle_application.py`

- Receives principal/employee IDs, task ID, exact Scope, correlation ID, from/to status, task version, reason and optional approval request ID.
- Task transition, task/contract reads, capacity reserve/release and audit call occur inside the service's transaction context. The constructor checks task/contract connection equality and, when exposed, assignee-verifier connection equality.
- The audit sink itself is injected and is not connection-verified by the service. Transactional atomicity with the sink is therefore not established from this interface.
- Exact constructor search for `TaskLifecycleApplicationService(` returned test paths only: human-talent registry, agent-capability registry, integrated task cycle and focused lifecycle tests.

**Required:** no transition action or status family is included in EC-07 by implication. Preserve capacity and audit ordering as separate proof obligations.

### 3.4 TaskOutputAuditSink — INCLUDED only for the five existing EC-07 actions

**Source:** `src/group_operating_systems/tasks/outputs.py`

Exact actions already in the approved EC-07 boundary:
- `output.submit`
- `output.submit.replay`
- `output.review_queue.read`
- `output.review.accepted`
- `output.review.rejected`

- The service requires task, contract and output repositories to share one connection and uses a supplied transaction context.
- Audit calls occur within that transaction for output replay, new submission, review-queue read and accepted/rejected review.
- The service does not verify that the injected audit sink is backed by the same connection or a concrete durable source.
- The review path enforces submitter/reviewer separation and version checks; the replay action is distinct from a new submission.
- Exact constructor search for `TaskOutputApplicationService(` returned focused tests and the integrated task-cycle test, not a production composition.

**Required:** keep exactly these five actions. The port is D05-included but its production source/sink/acknowledgement remains UNKNOWN / NOT_PROVABLE. No sixth action is implied.

### 3.5 HandoffAuditSink — NOT INCLUDED in EC-07

**Source:** `src/group_operating_systems/tasks/handoffs.py`

- Receives principal/employee IDs, handoff ID, typed Scope, correlation ID, from/to status, version and reason.
- Handoff creation persists the handoff and calls the sink inside the shared transaction context; transition calls update the handoff and audit within that context.
- The service verifies task, contract and handoff repositories share one connection; it does not verify the injected audit sink connection.
- Exact constructor search for `TaskHandoffApplicationService(` returned focused workflow and integrated-cycle tests only.

**Required:** no handoff action, receiver acceptance or escalation class is added to EC-07. D05 extension decision required before any inclusion.

### 3.6 OperationsReadAuditSink — NOT INCLUDED in EC-07

**Source:** `src/group_operating_systems/operations/query_service.py`

- Receives principal/employee IDs, operation, resource reference, typed Scope, correlation ID and result count.
- The service has exact configured permission keys for task, handoff, service-catalog and operations-report reads.
- Read audit is called after the query has assembled the result, inside a transaction context shared by task/contract/handoff repositories. The sink's backing store/connection is not verified.
- An audit failure occurs after the read work; the interface has no typed receipt or UNKNOWN result.
- Exact constructor search for `OperationsQueryApplicationService(` returned the focused test only.

**Required:** no operational read/list action is included by implication. D05 must decide any future read-audit policy boundary explicitly.

### 3.7 EvaluationRunAuditSink — NOT INCLUDED in EC-07

**Source:** `src/group_operating_systems/evaluation/runner.py`

- Port accepts free-form keyword event data; observed actions are `evaluation.replay`, `evaluation.started`, `evaluation.completed`.
- Replay audit occurs before returning the existing run. Start audit occurs before case execution. Completion audit occurs after run-record creation.
- The run repository and audit sink are independent injected dependencies; the runner does not declare a shared transaction or typed acknowledgement between them.
- Audit fields observed include run ID, suite reference, status and case counts. This port does not carry an exact Group/Company/Business Scope in the inspected call.
- Exact constructor search for `DepartmentEvaluationRunner(` returned evaluation tests only.

**Required:** no evaluation action or release-quality assertion is added to EC-07. D05 extension and D02 actor/scope/source/ack mapping are required.

### 3.8 TalentProfileAuditSink — UNCLASSIFIED

**Source:** `src/group_operating_systems/hr/service.py`

- Observed actions: `profile_created`, `profile_updated`, `profile_read`, `profile_version_read`.
- Fields include actor principal/employee, target employee, Group ID, profile version and purpose.
- Profile repository mutation/read and audit call are inside a shared transaction context; sink connection is not verified by the service.
- Exact `HumanTalentProfileService(` constructor search returned the test file `tests/test_human_talent_registry.py` only.

**Required:** D05 classification decision and D04 purpose/minimization review. Do not equate this human talent record with agent capability profiles.

### 3.9 AgentCapabilityProfileAuditSink — UNCLASSIFIED

**Source:** `src/group_operating_systems/workforce/agent_service.py`

- Observed actions: `agent_capability_profile_created`, `agent_capability_profile_updated`, `agent_capability_profile_read`.
- Fields include actor principal/employee, target workforce employee, Group ID, profile version and purpose; the source separately verifies employee/principal binding.
- Repository operation and audit call occur inside the transaction context; sink connection is not verified.
- Exact `AgentCapabilityProfileService(` constructor search returned `tests/test_agent_capability_registry.py` only.

**Required:** explicit D05 classification, keeping AI agent capability data distinct from human talent records, plus D04 purpose/minimization review.

### 3.10 TalentMatchAuditSink — UNCLASSIFIED

**Source:** `src/group_operating_systems/hr/matching.py`

- Observed result families: eligible/ineligible match, reason codes, competencies/gaps and remaining capacity.
- The verifier resolves principal to employee, checks active in-scope assignment, obtains Group-scoped matching access, reads the profile and calculates a match.
- The sink is called for ineligible results, failed capacity reservation and successful reservation. The successful audit call follows the capacity reservation; there is no explicit transaction context wrapping the reserve-plus-audit sequence in the inspected verifier.
- Exact `HumanTalentAssigneeVerifier(` constructor search returned `tests/test_human_talent_registry.py` only.

**Required:** D05 classification and D04 review of employee, competency, gap and capacity metadata; D01/D02 must define failure semantics around the capacity side effect. No EC-07 inclusion is inferred.

### 3.11 AgentCapabilityMatchAuditSink — UNCLASSIFIED

**Source:** `src/group_operating_systems/workforce/agent_matching.py`

- Observed result families: eligible/ineligible agent match, reason codes, missing tool versions and concurrency/capacity information.
- The verifier resolves principal to employee, checks active in-scope assignment and profile/principal binding, then calculates eligibility.
- The sink is called for ineligible results, failed concurrency reservation and successful reservation; successful audit follows the reservation. No explicit transaction context joins the reservation and audit call in the inspected verifier.
- Exact `AgentCapabilityAssigneeVerifier(` constructor search returned `tests/test_agent_capability_registry.py` only.

**Required:** D05 classification distinct from human TalentMatch, D04 review of agent capability/tool-version/concurrency metadata, and D01/D02 failure semantics around reservation.

## 4. Constructor/composition search result

The bounded exact service-constructor searches returned the following source/test split:

| Service | Returned constructor call sites |
|---|---|
| CloudRunWorkloadCredentialExchange | Two test files only |
| TaskCreationApplicationService | Three test files only |
| TaskLifecycleApplicationService | Four test files only |
| TaskOutputApplicationService | Focused test and integrated-cycle test; one prior census document reference |
| TaskHandoffApplicationService | Two test files only |
| OperationsQueryApplicationService | Focused test only; one prior census document reference |
| DepartmentEvaluationRunner | Evaluation test files only |
| HumanTalentProfileService | Human talent registry test only |
| AgentCapabilityProfileService | Agent capability registry test only |
| HumanTalentAssigneeVerifier | Human talent registry test only |
| AgentCapabilityAssigneeVerifier | Agent capability registry test only |

**Interpretation:** no production constructor call was returned by this bounded exact-name search for the reviewed services. This is NOT proof of global absence. Aliases, factories, reflection, dependency containers, external deployment configuration and hosted runtime wiring may not appear in these results. Record the status as **NO NON-TEST COMPOSITION IDENTIFIED BY THIS SEARCH / PRODUCTION WIRING UNKNOWN**, not globally “NOT CONFIGURED.”

## 5. Cross-port identity, scope, transaction and acknowledgement conclusions

1. **Actor IDs are not interchangeable.** Principal ID, employee ID, workload subject, role ID, agent employee ID and assignee reference retain their source meanings. No string equality or display name proves identity equivalence.
2. **Scope shapes differ.** Some ports carry typed Group/Company/Business Scope; Workload Exchange carries no scope in its audit port; HR profile ports carry Group ID only; EvaluationRunAuditSink has no scope field in the observed call.
3. **A shared service transaction is not sink proof.** Several services require participating repositories to share a connection, but none of those checks proves that an injected audit sink participates in that same transaction.
4. **Audit timing differs.** Workload Exchange logs after credential issuance; Operations logs after result assembly; Evaluation logs before execution and after persistence; talent matching logs around capacity reservation.
5. **No generic acknowledgement exists at these ports.** The inspected Protocol signatures return `None`; they do not expose source-stable event identity or typed COMMITTED / REJECTED / UNKNOWN acknowledgement.
6. **No cross-stream equivalence.** These ports are not Foundation AuditEvent, Group Tool witness or SecretAccessAuditEvent merely because they are called audit sinks.
7. **D05 class disposition is independent from implementation.** Task Output's five-action inclusion does not prove a configured sink; exclusion/deferment/unclassified status does not authorize silently emitting a substitute event class.

## 6. Required next closure actions

| Owner | Required action |
|---|---|
| D05 | Keep the exact D05-W1-SOURCE-PORT-002 dispositions. Decide any future port extension only through a new exact source/action decision; classify the four workforce/talent ports explicitly before inclusion. |
| D02 | Trace actual entry points/composition roots and concrete sinks; define source-specific identity, actor/scope, transaction ownership, append acknowledgement and read-back semantics. |
| D01 | Define UNKNOWN and incident handling where audit failure follows credential issuance, reads, evaluation execution or capacity reservation. No blind retry/replay. |
| D04 | Review human/agent workforce metadata, purpose limitation, minimization and source-of-record; no sensitivity tier, retention, export or deletion value is invented here. |
| Architecture/Security | Review trust and identity binding, sink connection/failure domains, post-side-effect audit failure and external runtime composition. |
| Owner / phase governance | Production wiring, credentials, provider activation, external communications, deployment and phase acceptance remain separately gated. |

## 7. Status and non-authorization

- D05-W1-SOURCE-PORT-002: unchanged; exact bounded policy disposition remains in force.
- TaskOutputAuditSink: included only for the five exact EC-07 actions; production sink/ack remains UNKNOWN.
- WorkloadExchangeAuditSink: deferred candidate EC-01; not included.
- TaskCreation, TaskTransition, Handoff, OperationsRead and EvaluationRun: not included in EC-07.
- TalentProfile, AgentCapabilityProfile, TalentMatch and AgentCapabilityMatch: UNCLASSIFIED / D05 DECISION REQUIRED.
- Concrete production composition for the reviewed 11 ports: NOT IDENTIFIED by bounded constructor search; global absence NOT PROVEN.
- GAP-06/GAP-07 and W1/#521: OPEN; W0 ACTIVE / NOT CLOSED; W1 remains BLOCKING W2.

Documentation/source revalidation only. No application tests were run. No runtime, schema, API, permission, provider, credential, key, retention, export, deployment, production behavior, external action or phase acceptance is changed or authorized.
