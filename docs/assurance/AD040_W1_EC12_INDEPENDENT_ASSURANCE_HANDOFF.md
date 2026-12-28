> **Current governance override — DEC-AUTH-005 (28 December 2026):** this handoff remains historical/technical assurance material. No separate independent human reviewer or AD-040 reviewer disposition is a mandatory prerequisite for routine project execution or Owner decisions. The assistant performs internal challenge and automated verification; the Owner retains final authority. A legally or contractually mandated external assurance requirement must be identified narrowly and approved by the Owner.

# AD-040 Independent Assurance Handoff — W1 EC-12

**Handoff ID:** AD040-HANDOFF-W1-EC12-001  
**Prepared:** 2026-12-04  
**Status:** PREPARED FOR INDEPENDENT REVIEW — reviewer not assigned; no assurance conclusion recorded  
**Workstream:** W1-EC-12 Secret Access & Credential Material Lifecycle Audit  
**Governing allocation:** DEC-W1-001  
**Current D02 contract:** D02-W1-EC12-001 revision 1.1 review-reconciliation draft  
**Issue:** #521

> This is an evidence index and independent-review request, not an AD-040 assurance report, reviewer appointment, acceptance, certification or production approval.

## 1. Independence and authority gate

DEC-W1-001 assigns AD-040 independent assurance, with reviewer personnel and reporting separated from policy authors, technical implementers and operational operators.

The assistant prepared the D02 technical contract/revision, D01 and D04 bounded decisions, and the internal Architecture/Security review. It therefore **must not act as the AD-040 assurance reviewer** for this workstream. The assurance reviewer must be independently assigned and must disclose:
- reporting line and accountable assurance authority;
- any participation in D05 policy authorship/approval, D02 technical design/implementation, D01 operations or D04 records decisions;
- any access, financial, organizational or operational conflict that could impair independence;
- whether the reviewer has authority and competence to perform the requested control/evidence challenge.

If independent personnel/reporting separation cannot be demonstrated, record the assurance gate as **NOT_ASSIGNED / UNKNOWN**, not accepted. This handoff does not appoint a person, grant repository permissions or authorize a paid external reviewer.

## 2. Review objective and scope

Independently determine whether the EC-12 control objectives, source boundaries, event semantics, failure handling, records treatment, operational workflow and evidence requirements are:
1. traceable to the approved D05 policy decision and relevant enterprise architecture;
2. internally consistent across D02, D01, D04 and Architecture/Security reviews;
3. testable against the actual source code and failure boundaries;
4. sufficiently minimized and protected against secret-material disclosure;
5. explicit about UNKNOWN / NOT_PROVABLE and resistant to false success, false absence and blind retries;
6. supported by evidence appropriate to the claimed acceptance level.

The review is design/evidence assurance only. It does not authorize implementation or certify production readiness.

## 3. Canonical evidence set

### 3.1 Governance and policy
- DEC-W1-001 in `docs/governance/DECISION_REGISTER.md` — approved functional responsibility allocation and AD-040 independence requirement.
- DEC-AUTH-001 — bounded Owner delegation; does not transfer reserved Owner authority.
- `docs/implementation/W1_D05_EC12_SECRET_AUDIT_DECISION.md` — D05-W1-EC12-001 policy disposition.
- `docs/implementation/W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md` — EC-12 approval; other candidate classes remain pending.

### 3.2 Technical and bounded review records
- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_ASSESSMENT.md` — source-grounded current-state assessment.
- `docs/implementation/SECRET_ACCESS_AUDIT_IDENTITY_AND_ENUMERATION_CONTRACT_PROPOSAL.md` — original identity/enumeration proposal.
- `docs/implementation/SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` — D02-W1-EC12-001 revision 1.1, review-reconciliation draft, not accepted cross-department contract.
- `docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md` — D01-W1-EC12-001, ACCEPT-WITH-CONDITIONS for F-01/F-02 operational handling only.
- `docs/implementation/D04_W1_EC12_RECORDS_REVIEW.md` — D04-W1-EC12-001, ACCEPT-WITH-CONDITIONS for records/knowledge remit only.
- `docs/architecture/ARCHSEC_W1_EC12_TECHNICAL_REVIEW.md` — ARCHSEC-W1-EC12-001, REVIEWED-WITH-BLOCKERS; internal technical review, not independent assurance.

### 3.3 Source code and tests
Inspect current main versions of:
- `src/group_foundation/secrets.py` — SecretAccessAuditEvent, SecretAuditPort, SecretAccessService, SecretStore/Policy/Audit reference adapters.
- `src/tia/agents/secret_gateway.py` — local task/capability/role/alias/Business checks, Foundation authorization, second Secret policy gate and exception wrapping.
- `src/tia/agents/tool_broker.py` — invocation audit started/outcome_unknown, idempotency ledger, secret-aware adapter boundary and output secret-byte check.
- `src/tia/agents/audit_sink.py` — FoundationRegistryToolAuditSink and metadata fields.
- `src/tia/agents/foundation_authorizer.py` — fresh workload credential, Foundation authentication and per-call scope authorization.
- `src/group_foundation/application.py` and `src/group_foundation/scoped_access.py` — Foundation scope authorization and _audit_scope_denial source behavior.
- `tests/test_tia_foundation_secret_gateway.py` — current gateway authorization, pre-service rejection, second policy gate and redaction cases.
- `tests/test_tia_tool_broker.py` and `tests/test_tia_foundation_authorizer.py` — invocation and Foundation authorization behavior.
- Any additional secret service, access-control and Foundation audit tests independently identified by the reviewer.

### 3.4 Architecture and persistence context
- Architecture Master Register AD-003, AD-005, AD-033, AD-038 and AD-040.
- `docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md` — distinct Foundation and Group Tool audit stores; SQLite reference boundary.
- `docs/architecture/AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` — proposed witness history proof boundary; not a Secret-stream bridge.
- `docs/implementation/W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md` — witness/recovery gaps and current reference-test limits.
- `docs/implementation/W1_AUDIT_EVENT_CLASSIFICATION_AND_RESPONSIBILITY_CONTRACT.md` — DEC-W1-001 responsibility allocation and assurance role.

## 4. Verified change/CI traceability

The following documentation changes are merged and verified:
- PR #879 — D01 review; merge commit `71447347b988878c0a97c8c61a9fd3c3c6bcf994`.
- PR #880 — D04 review; merge commit `1127055737653f7e8e6579ab6137bb9ab99cb42d`.
- PR #881 — Architecture/Security technical review; merge commit `7e6f2114fac014f5613cecdcd465d1ddb0712004`.
- PR #882 — D02 contract revision 1.1 reconciliation draft; merge commit `7d17158801eba932f02b51afa3d1fbea13eb7ae2`.

Exact-head Final Enterprise Batch and append-event checks succeeded for those PR heads. The reviewer must independently inspect the exact run records and current main content rather than relying only on this handoff summary. These CI results are documentation/regression checks; they are not production fault exercises or assurance conclusions.

## 5. Required independent challenge — A1 to A10

| Finding | Independent challenge required | Minimum evidence expected |
|---|---|---|
| A1 — TIA-local denial source classification | Determine whether each pre-service gateway rejection is attributable to the correct TIA source; distinguish generic ToolBroker started/outcome_unknown from a known denial | Trace each rejection branch through ToolBroker and FoundationRegistryToolAuditSink; verify actor/scope/action/outcome; test local known rejection, Foundation denial and Secret policy denial separately; no fabricated Secret event |
| A2 — trusted actor and scope | Challenge role/worker/workload identity binding and exact Group/Company/Business scope | Trace credential authentication to actor_id and SecretAccessContext; verify task payload cannot set actor/scope; test stale assignment and cross-Business cases |
| A3 — durable intent/idempotency | Challenge durable intent-before-provider, operation identity and unknown-outcome resolution for write, activate and retire | Fault tests for intent append, provider effect, provider acknowledgement loss, terminal append and acknowledgement loss; same-identity status lookup; no blind mutation retry |
| A4 — Secret denial preservation | Verify SecretAccessService denial remains denial when denial-event append fails | Inject audit sink failure on policy denial; assert deny remains effective and protected action is not performed; verify separate operational exception state |
| A5 — provider failure semantics | Verify normalized provider_failure vs UNKNOWN per operation and no unsupported no-effect claim | Fault matrix across write/activate/read/list/retire; raw exception and secret-material leak checks |
| A6 — caller-facing wrapper | Verify safe error minimization does not erase internal typed operation/audit state | Inject policy, provider and audit append failures through TIASecretAccessDenied wrapper; verify no false denial/no false success and stable internal identity |
| A7 — historical read | Challenge exact-scope authorization, purpose attribution and access-history evidence | Review read-port policy and snapshot/page/cursor/terminal-proof design; test cross-scope cursor, duplicate/gap, interruption, missing terminal proof and audit-history access logging |
| A8 — failure-domain independence | Challenge common-mode provider, identity, administrator, backup, key and monitoring risks | Threat model covering Secret store, D01 exception path, Foundation audit, witness, recovery, checkpoint, identity, backup and privileged-admin planes; identify evidence vs assumption |
| A9 — minimization | Independently test that secrets and sensitive payloads do not leak across all boundaries | Field allowlist plus redaction tests for event, receipt, Foundation/TIA records, exception metadata, logs/traces, error wrappers, pages, manifests and exports |
| A10 — Foundation denial preservation | Verify Foundation require_scope denial remains denial when _audit_scope_denial append fails | Inject Foundation repository append failure during scope/permission/assignment/grant denial; assert authorization remains denied and separate operational exception is observable |

A reviewer must not treat an existing unit test as proof of a control that the test does not exercise. If a test is missing, not run, uses only an in-memory test double, or lacks the claimed failure boundary, record the corresponding evidence as NOT_PROVEN/UNKNOWN.

## 6. Cross-review conditions to validate

### D01 operational conditions
- F-01 ambiguity is quarantined; no blind mutation retry; same-identity read-only status resolution only after provider guarantees and fresh authorization.
- F-02 denial is preserved if evidence append fails; separate exception path is observable and failure-isolated.
- Existing incident/outbox/internal-notification systems remain their own systems of record; no parallel exception queue.
- Coordinator, executor, evidence custodian and Owner decision are truthfully attributed. No independent human reviewer is required by default.
- No invented severity, paging, response-time, retry, retention, RTO or RPO values.

### D04 records conditions
- Audit Trail provenance and distinct source streams are preserved.
- Metadata minimization and source-preserving legacy outcome mapping are required.
- Incomplete mapping/enumeration remains UNKNOWN / NOT_PROVABLE.
- Historical retrieval is governed and attributable.
- No sensitivity-tier label, named ownership, historical-read permission, retention, legal hold or deletion rule is inferred.

### Architecture/Security technical review conditions
- A1–A10 remain open until supported by exact evidence.
- The internal Architecture/Security review is not AD-040 assurance.
- Current in-memory Secret adapters and SQLite reference stores do not establish independent production durability.
- Foundation, Group Tool, Secret and TIA evidence remain separate unless an approved bridge is designed.

## 7. Explicit exclusions and reserved decisions

This assurance request does not authorize:
- runtime schema/API or provider implementation;
- a durable Secret audit provider, witness bridge or recovery-source adapter;
- permissions, historical-read grants, credentials or key custody;
- retention values, legal hold, deletion or archival policy;
- production alert provider, scheduler, external notifications or on-call commitments;
- replay, restore, checkpoint advancement, deployment, cutover or production activation;
- any paid service, procurement or external commitment.

Any reserved Owner/CEO decision remains reserved. AD-040 may identify where an Owner decision is needed but may not make it.

## 8. Required AD-040 report format

The independent report should include:
1. assurance ID, reviewer identity/role and independence declaration;
2. reporting line and conflict-of-interest assessment;
3. exact main commit, document revisions, source paths and CI run IDs inspected;
4. scope, objective, criteria and exclusions;
5. independent procedures performed and samples selected;
6. test/fault-exercise evidence, logs and reproducible results;
7. findings A1–A10, each with status: PASS, PASS-WITH-CONDITIONS, FAIL, DEFERRED or UNKNOWN/NOT_PROVABLE;
8. control design vs implementation vs test vs operational evidence distinction;
9. residual risks, assumptions, limitations and required Owner decisions;
10. accountable remediation owner and closure evidence for each finding;
11. final conclusion limited to the exact reviewed scope and evidence.

Silence, absence of a comment, successful CI, or the assistant's own review is not AD-040 acceptance.

## 9. Current handoff disposition

**AD-040 review status: NOT ASSIGNED / NOT STARTED.** No independent assurance conclusion is recorded. This handoff is ready to be presented to an independently appointed reviewer under DEC-W1-001.

W1/#521 and Phase 6 remain open. Production hard gates remain unmet. Do not authorize runtime implementation or production activation on the basis of this handoff.


## 10. W1-wide policy-classification supplement

The original handoff remains the detailed EC-12 A1–A10 technical challenge package. The W1 policy-classification scope has since expanded to EC-01 through EC-12, with conditional D05 dispositions recorded for all classes and an EC-03 supplemental catalog-approval decision. The complete decision index, PR/merge traceability, cross-stream boundaries, current blockers, source-coverage limitations and integrated AD-040 report requirements are maintained in [AD040 W1 All Event Classes Assurance Scope Supplement](AD040_W1_ALL_EVENT_CLASSES_ASSURANCE_SCOPE_SUPPLEMENT.md).

The reviewer must use both documents: this handoff for the detailed EC-12 A1–A10 challenge and the supplement for EC-01–EC-12 policy/source mapping. D05 policy-boundary dispositions do not imply D02 technical acceptance, D01 operational acceptance, D04 records acceptance, Architecture/Security closure or AD-040 assurance. Reviewer remains NOT_ASSIGNED / NOT_STARTED. No production approval is created by this update.


## 11. Current-main handoff refresh — 2026-12-05

The detailed A1–A10 EC-12 challenge remains mandatory. Since the original handoff was prepared, the following source-backed limitations were recorded:
- TIA secret gateway local rejection branches do not themselves append a TIA application-audit event; source coverage is UNKNOWN / NOT_PROVABLE until mapped branch-by-branch.
- Foundation scoped-access denial and SecretAccessService denial audit append failures may replace the intended denial classification.
- SecretAccessAuditEvent still lacks a stable source event/operation identity and typed durable append acknowledgement; mutation may precede terminal audit append.
- The generic trusted exact-Business incident/notification creation path remains unproven. The SLA-only handler is not reusable for SecretAccess exceptions, and local inbox persistence is not external delivery.
- Additional audit Protocols exist for workload credential exchange, task creation/transition/output, handoff, operations reads, evaluation, workforce/talent profiles/matching and TIA reconciliation. A Protocol is not proof of a concrete configured durable sink.
- D05-W1-SOURCE-PORT-001 keeps current EC-01–EC-12 boundaries unchanged and holds new workforce/talent profile/matching ports as unclassified pending D05 review.

Use the current all-classes supplement for exact file paths, PR/merge/CI traceability, D01/D02/D04/Architecture-Security reconciliations and the latest production gate state. The current supplement is an evidence index, not an assurance conclusion. Reviewer remains NOT_ASSIGNED / NOT_STARTED.


## 12. EC-05 source handoff cross-reference — 2026-12-05

The EC-05 exact-scope evidence source and call-site reconciliation is now documented in docs/implementation/W1_D02_EC05_SOURCE_CALLSITE_RECONCILIATION_DRAFT.md. It confirms the current register/read/verify facade gaps, content-first write plus compensation, denial-audit replacement risk and incomplete history enumeration. This EC-05 handoff is separate from EC-12 and does not resolve EC-12's source identity, denial preservation, mutation acknowledgement or incident-creation blockers. The AD-040 reviewer must inspect the EC-05 source map and its exact-main baseline independently.


## 13. Final EC-05/EC-12 handoff and PR status — 2026-12-05

The current EC-05 exact-scope source/call-site draft is docs/implementation/W1_D02_EC05_SOURCE_CALLSITE_RECONCILIATION_DRAFT.md (merged PR #934). The all-classes supplement now records PR #933/#934 CI and final activity-ledger synchronization caveats, superseded PR closures, and remaining open PR #902/#904/#910/#743/#744/#169. PR #902 and #904 remain intentionally red draft probes; they are not conformance acceptance. PR #910 remains a test-design draft. TIA Discovery migration PRs #743/#744 remain deferred behind W7. AD-040 remains NOT ASSIGNED / NOT STARTED.
