# Company Factory D09 Workforce Fit Assessment

## Purpose and boundary

The D09 fit-assessment contract consumes one immutable Company Workforce Provisioning Preparation, one exact role from that preparation, a governed D09 competency taxonomy, a source-specific profile, and a Foundation verification result. It returns an explainable immutable assessment candidate and an append-only SQLite reference snapshot.

This stage is assessment only. It does not discover candidates, assign people or agents, reserve human hours or agent task slots, create identities, grant permissions, enable tools, dispatch tasks, hire, spend, contract, deploy, create a legal entity, or launch. A positive result is named `CAPABILITY_FIT_ONLY`; it is not assignment approval or operating authorization.

## Evidence separation and taxonomy

- Human candidates must use `HumanTalentProfile` and human assessor evidence from the HR registry.
- AI-agent candidates must use `AgentCapabilityProfile` and technical evaluation-suite/run evidence.
- The service rejects profile-kind mismatches and checks the AI-agent profile's principal binding against Foundation verification.
- Role competency IDs resolve only through an APPROVED D09 taxonomy. Source-qualified aliases must be explicitly approved. No fuzzy matching, inferred synonyms, or cross-profile evidence conversion is performed.
- Missing or unapproved mappings return `UNRESOLVED_COMPETENCY`; Level 0 NOT_ASSESSED is not evidence and cannot satisfy a role threshold.
- Foundation verification is a required input. Missing active Company-scoped role assignment, or an assignment whose exact role title differs from the prepared role, is returned as `ASSIGNMENT_INELIGIBLE`, not silently treated as eligible.

## Freshness and persistence

A caller must provide a `WorkforceFitFreshnessVerifier` that re-reads the latest persisted Company Factory source chain and profile version and raises if either is stale or superseded. This is deliberately mandatory; the assessment function does not trust a caller's unverified claim that snapshots are current. A `WorkforceFitWorkloadReader` is also required for a positive fit: the SQLite reference adapter reads active human reserved hours and AI-agent task-slot reservations from their existing repositories, requires a shared transaction connection, and verifies that the supplied profile version is still current. Human remaining capacity subtracts active reservations; agent concurrency uses the live reserved-slot count. The adapter is read-only and creates or releases no reservations.

The reference repository stores immutable assessment JSON with the exact Owner decision, preflight, Blueprint version, Operating Plan, Provisioning, Role Package Set, Workflow Spec Set, Environment Plan, Readiness Assessment Set/version, scope, candidate profile version, taxonomy version and evidence references. Duplicate assessment IDs are rejected. The caller owns the shared transaction boundary.

## Current limits / next increments

The current Company Workforce Provisioning Preparation role contract includes competency thresholds, exact qualification references, exact experience-domain minimum months, exact AI-agent capability IDs, exact AI-agent tool-version requirements, proposed permissions/tools, estimated human effort and required concurrent agent slots. Human candidates are checked against current VERIFIED qualification and experience evidence. Qualification refs and experience domain IDs are exact; no aliasing or inference is performed. Required qualifications/experience are human-profile requirements and cannot be satisfied by AI-agent evaluation evidence. For AI-agent candidates, exact required capability IDs and exact `tool_id@version` requirements are checked against current VERIFIED capability/tool evaluation evidence, including suite/run and evidence references. Missing, expired, revoked, or wrong-version evidence fails closed. Human candidates are not evaluated against agent-only capability/tool requirements. These requirements prove fit only and do not grant tool permissions or activate tools. Remaining limits:
- Proposed tool references remain proposals and are not treated as approved agent tool requirements.
- Human active conflicts are conservatively surfaced as a blocker.
- The SQLite workload adapter is a reference implementation over the current SQLite repositories, not a production distributed workload service. Agent reservations are counted conservatively at Group scope because the current reservation schema stores Group scope only.
- The reference implementation now composes Foundation identity/assignment verification, Foundation-owned SoD evaluation, live read-only evidence integrity verification, and source/profile freshness adapters through the transactional D09 service. These remain SQLite/reference adapters rather than production identity-directory or distributed evidence services.

The SQLite store is a reference adapter, not production-grade tamper-proof audit storage. This increment does not establish Company Factory staffing readiness or TIA production readiness.


## Foundation candidate verification adapter

The reference adapter in `group_operating_systems.workforce.foundation_candidate_verification` resolves the candidate's single active Foundation principal identity, registered employee, uniquely mapped Foundation role title, and active assignment. It reuses `FoundationActiveWorkforceAssignmentVerifier` and then tightens its broader scope-coverage behavior: D09 fit requires an assignment whose Group, Company and Business scope exactly equals the prepared Company scope.

The adapter requires a persisted employee-scoped `evidence://` identity/assignment evidence record whose Foundation status is `INTEGRITY_VERIFIED`. It also requires a `SeparationOfDutiesVerifier`. Foundation now provides `FoundationSeparationOfDutiesEvaluator`, which evaluates exact active role assignments against an explicit Group-scoped incompatible-role policy. The policy must carry Owner/approver identity, timezone-aware approval timestamp, and a Group-scoped `INTEGRITY_VERIFIED` approval evidence record. The employee must also have exactly one employee-scoped `INTEGRITY_VERIFIED` SoD assessment evidence record using the dedicated `application/vnd.ai-group.sod-assessment+json` media type. Both references are carried into the immutable D09 assessment evidence list. Missing verifier/evidence fails closed; a negative SoD result is retained as a conflict and is not overridden. The adapter is read-only and does not create identities, assignments, evidence, permissions, or reservations.

The evaluator is deterministic and read-only. It detects only exact role-ID pairs explicitly listed in the latest persisted Owner-approved policy version; it does not infer synonyms or role conflicts. Active Group-wide assignments overlap narrower Company/Business scope; conflicting active assignments return `separation_of_duties_clear=false` and are not waived. Cancelled/blocked assignments and assignments in non-overlapping Company/Business scopes do not conflict. Missing or ambiguous policy/employee evidence fails closed. Live read-only integrity verification re-reads stored bytes and compares registered size/SHA-256 without mutating evidence metadata or audit history; this proves byte integrity, not the truth of the evidence assertions. A user-facing policy authoring workflow and explicit retirement/withdrawal approval lifecycle remain open.


## Reuse of the existing matching engines

D09 fit now delegates human competency, qualification, experience and capacity evaluation to `TalentMatchingEngine`, and AI-agent capability, exact tool-version, competency and concurrency checks to `AgentCapabilityMatchingEngine`. These remain separate calls over their original profile types and evidence registries. Before evaluation, the D09 adapter resolves only explicitly approved source-qualified taxonomy IDs to canonical competency IDs; unresolved values remain unmatched. The D09 layer adds its stricter Company Factory assignment, exact workload-demand and conflict gates around the engine decisions. The engines are used in evaluation-only mode: no assignee verifier, capacity reservation, task-slot reservation, dispatch, or audit mutation path is invoked.


## Live source and profile freshness

`CompanyFactoryWorkforceFitFreshnessVerifier` composes the existing `CompanyFactorySourceChainReader` with the persisted workforce-preparation, Owner-decision, Foundation approval, and human/agent profile repositories. It revalidates the exact latest preflight source chain and readiness version, exact immutable preparation and Owner-decision bindings, the final Foundation Owner approval and independent-review authority rule, Foundation Group/Company/Business hierarchy, and the current profile version. All participating repositories must share the Foundation SQLite connection; the caller owns the transaction so the read checks and immutable assessment write can be composed atomically. Stale or unavailable inputs fail closed.

This verifier confirms persisted identity/version equality. It does not replace the separate Foundation candidate identity/assignment adapter, the injected SoD evaluator, or an approved persisted taxonomy registry.


## Transactional assessment service composition

`CompanyFactoryWorkforceFitAssessmentService` is the composition entry point for one explicitly selected employee/agent and one exact prepared role. It authorizes the D09 planner, reads the immutable preparation and source-specific profile, obtains the Foundation candidate verification, invokes the D09 assessment with the live freshness and workload readers, persists the immutable assessment snapshot, and appends a minimal Foundation audit event. All participating repositories must share the Foundation SQLite connection, and the complete operation runs inside the Foundation transaction boundary. Failed verification/evaluation or failed snapshot persistence produces no audit success event.

The service does not discover candidates or create assignments, reservations, identities, permissions, tool enablement, dispatches, deployments, hires, spend, contracts, legal entities or launches. The existing D09 planner authorization is reused; it requires the active Group-scoped D09 HR assignment and Owner-approved workforce-preparation permission mapping.


## Separate SoD evidence persistence

Foundation candidate verification now returns two independently verified evidence references: one for the identity/assignment verification context and one from the injected separation-of-duties verifier. Both are preserved in `WorkforceFitAssessment.evidence_refs`, which is part of the append-only assessment JSON snapshot and survives repository round-trip. Integrity status is checked against Foundation's evidence registry for each reference and the same employee scope. This proves stored-byte integrity only; it does not replace semantic review or a canonical SoD evaluator.


## Persisted authoritative D09 taxonomy

`SQLiteCompetencyTaxonomyRepository` stores immutable taxonomy snapshots keyed by exact taxonomy ID/version. The latest persisted version governs: if the newest record is DRAFT, IN_REVIEW or RETIRED, `get_latest_approved` fails closed and does not fall back to an older APPROVED version. The transactional D09 assessment service now accepts a taxonomy ID, loads the latest APPROVED taxonomy from this shared-connection repository, and records its exact ID/version in the immutable assessment snapshot. Callers can no longer inject an arbitrary in-memory taxonomy object through the composition service.

This provides an authoritative persisted reference implementation, not an Owner workflow for authoring/approving taxonomy content or a production-grade tamper-proof registry. Approval evidence must still be registered and semantically reviewed under D09 governance.


## Canonical Foundation separation-of-duties evaluation

The implementation lives in `group_foundation.workforce_separation_of_duties`, keeping the SoD decision contract and evaluator in Foundation rather than introducing a reverse dependency from Foundation to Operating Systems. `SeparationOfDutiesPolicy` defines exact incompatible role-ID pairs, a Group scope, version, approver, timestamp and approval evidence reference. The evaluator validates the policy evidence against Foundation's integrity-verified Group evidence registry, then reads the candidate's current active assignments and checks scope overlap. No role-title or competency-name inference is performed.

An employee-specific SoD assessment evidence record is separately required and resolved by the dedicated media type. The resulting evidence reference is carried into the immutable D09 fit snapshot by the existing adapter. The evaluator itself does not create evidence, mutate assignments, reserve capacity, grant permissions or write audit records. A conflict is returned as a negative SoD result for D09 to report; no override is provided.

Limitations: policy authoring/revision and retirement/withdrawal approval workflows are not yet user-facing. The SQLite registry and evidence store are reference implementations, not production-grade tamper-evident storage. Live byte-integrity checks do not semantically validate the truth of evidence content; independent human review remains required.


## Exact Foundation Owner approval binding for SoD policies

A policy no longer carries caller-asserted `approved_by` or `approved_at` fields. It binds to an exact Foundation approval-request ID and a registered approval evidence ref. The policy's canonical SHA-256 digest covers the policy ID, version, Group ID and normalized exact incompatible role-ID pairs. The registered evidence record must be attached to the exact approval request, uploaded by its requester, scoped to that approval request, integrity-verified, and have a digest equal to the policy payload digest.

The evaluator resolves the current Foundation approval snapshot and requires: exact `foundation.sod.policy.approve` action; exact `group:<group_id>` scope; APPROVED request; Owner principal as final approver; independent reviewer distinct from requester, preparer and Owner; no Owner-linked employee as requester/preparer/reviewer; matching approved ApprovalRecord; active Owner-reserved permission definition; and active OWNER_ONLY authority rule requiring independent review. It also requires an injected live Foundation evidence-integrity verifier to re-read the policy approval evidence and employee SoD evidence. Missing or mismatched approval facts fail closed.

This reuses the existing Foundation approval state machine; no parallel approval workflow is introduced. The versioned policy registry now persists immutable policy payloads and requires explicit DRAFT-to-APPROVED activation through the existing Foundation Owner approval verifier. A newer DRAFT or RETIRED version blocks fallback to an older APPROVED version. Policy authoring remains a controlled API/service operation; a user-facing authoring workflow and retirement approval lifecycle are not yet implemented.


## Versioned Foundation SoD policy registry

`SQLiteSeparationOfDutiesPolicyRepository` stores immutable policy payloads by exact policy ID/version and Group. A new version begins as DRAFT. It can transition to APPROVED only when the repository shares the exact Foundation SQLite connection and `FoundationSeparationOfDutiesPolicyVerifier` confirms the matching live Owner approval workflow, evidence binding and live evidence integrity. Approval and audit event are written inside the Foundation transaction boundary. Duplicate versions are rejected.

The latest persisted version is authoritative. If the latest version is DRAFT or RETIRED, `get_latest_approved` fails closed and never falls back to an older APPROVED policy. The evaluator now resolves the latest approved policy by exact policy ID and Group on every assessment and re-verifies the current Foundation Owner approval and evidence integrity. This prevents a long-lived evaluator instance from silently continuing to use an old policy after a newer draft or a changed/revoked approval.

The registry is a reference SQLite persistence adapter. A production database, tamper-evident audit storage, explicit retirement/withdrawal approval lifecycle, and a user-facing policy authoring process remain open.


The D09 immutable fit snapshot now includes the exact `foundation-sod-policy://<policy_id>@<version>` reference alongside the employee SoD evidence ref. The evaluator re-reads the latest APPROVED policy and its current Foundation approval on each assessment, so the snapshot identifies the exact policy version that produced the conflict result.


## Read-only evidence integrity and production composition guard

`EvidenceRegistryService.check_integrity` re-reads the bytes from the configured scoped evidence store and compares byte length and SHA-256 without changing the EvidenceRecord status or appending an audit event. `FoundationApplication.evidence_integrity_verifier` exposes this read-only verifier when a content store is configured. This is distinct from the existing `verify_integrity` workflow operation, which persists a verification status and audit event.

The D09 Foundation candidate adapter can use this read-only verifier for its employee identity/assignment evidence. The SoD evaluator uses the same verifier for the employee SoD evidence and policy approval evidence. The transactional Company Factory D09 service now rejects a concrete Foundation candidate adapter unless the candidate adapter, SoD evaluator and FoundationApplication share the exact same read-only verifier instance. If no Foundation evidence content store is configured, production candidate-verification composition fails closed.

Acceptance coverage now includes read-only integrity success/tampering with no metadata or audit mutation, verifier identity mismatch, and the D09 service composition guard. These checks are included in the D01-D09 acceptance runner.


## Live SQLite Foundation SoD integration scenario

A new integration test composes the real `SQLiteRegistryRepository`, `FoundationApplication`, scoped evidence registry/content store, Owner-reserved permission and authority rule, existing Foundation approval workflow, versioned SoD policy repository, live read-only evidence verifier, canonical SoD evaluator and D09 candidate-verification adapter. It creates an exact Group-scoped policy approval request, submits it through independent review and Owner final approval, registers and verifies the exact policy payload digest, persists/approves the policy version, and then evaluates a candidate with an active incompatible role assignment.

The integration assertions cover the complete Company Factory preparation/readiness/Owner-decision/profile chain for both a human candidate and a separate AI-agent candidate. They verify exact Foundation identity and Company/Business assignment, live SoD policy/evidence, source and profile freshness, taxonomy version, current workload, immutable assessment persistence and no assessment-time activation side effects.


## Full AI-agent Company Factory to D09 integration

The full SQLite end-to-end acceptance scenario now covers both candidate kinds against the exact persisted Company Factory workforce preparation. The AI-agent scenario creates a separate Foundation virtual-agent principal and exact Company/Business role assignment, registers distinct employee-scoped Foundation identity/assignment and SoD evidence, and persists an AgentCapabilityProfile with technical evaluation suite/run references. The transactional D09 service reads that profile from the separate AI-agent repository, verifies its principal binding against Foundation, checks the exact prepared role and current workload, resolves the same approved taxonomy and versioned SoD policy, and persists a CAPABILITY_FIT_ONLY snapshot with the agent's own evidence refs.

The scenario also checks that assessment does not create additional employees, assignments, identities, role permission grants or task reservations. Human and AI-agent profile/evidence repositories remain distinct; the new test does not copy human assessor evidence into an agent profile or vice versa.
