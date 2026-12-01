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
- The caller must implement Foundation identity, role-assignment, separation-of-duties and freshness adapters. This module defines the fail-closed contract, not a production identity-directory integration.

The SQLite store is a reference adapter, not production-grade tamper-proof audit storage. This increment does not establish Company Factory staffing readiness or TIA production readiness.


## Foundation candidate verification adapter

The reference adapter in `group_operating_systems.workforce.foundation_candidate_verification` resolves the candidate's single active Foundation principal identity, registered employee, uniquely mapped Foundation role title, and active assignment. It reuses `FoundationActiveWorkforceAssignmentVerifier` and then tightens its broader scope-coverage behavior: D09 fit requires an assignment whose Group, Company and Business scope exactly equals the prepared Company scope.

The adapter requires a persisted employee-scoped `evidence://` identity/assignment evidence record whose Foundation status is `INTEGRITY_VERIFIED`. It also requires an injected `SeparationOfDutiesVerifier` that returns its own persisted employee-scoped evidence reference, independently checked for integrity. There is no canonical Foundation separation-of-duties evidence evaluator yet. Both references are carried into the immutable D09 assessment evidence list. Missing verifier/evidence fails closed; a negative SoD result is retained as a conflict and is not overridden. The adapter is read-only and does not create identities, assignments, evidence, permissions, or reservations.

This is a reference integration boundary, not a production identity or SoD service. Evidence integrity proves stored-byte integrity, not the truth of the evidence's assertions; the evidence bundle's semantic review and the independent SoD verifier remain governance responsibilities.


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
