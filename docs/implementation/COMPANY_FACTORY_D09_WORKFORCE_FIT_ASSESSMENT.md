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

A caller must provide a `WorkforceFitFreshnessVerifier` that re-reads the latest persisted Company Factory source chain and profile version and raises if either is stale or superseded. This is deliberately mandatory; the assessment function does not trust a caller's unverified claim that snapshots are current.

The reference repository stores immutable assessment JSON with the exact Owner decision, preflight, Blueprint version, Operating Plan, Provisioning, Role Package Set, Workflow Spec Set, Environment Plan, Readiness Assessment Set/version, scope, candidate profile version, taxonomy version and evidence references. Duplicate assessment IDs are rejected. The caller owns the shared transaction boundary.

## Current limits / next increments

The current Company Workforce Provisioning Preparation role contract includes competency thresholds, exact qualification references, exact experience-domain minimum months, exact AI-agent capability IDs, exact AI-agent tool-version requirements, proposed permissions/tools, estimated human effort and required concurrent agent slots. Human candidates are checked against current VERIFIED qualification and experience evidence. Qualification refs and experience domain IDs are exact; no aliasing or inference is performed. Required qualifications/experience are human-profile requirements and cannot be satisfied by AI-agent evaluation evidence. For AI-agent candidates, exact required capability IDs and exact `tool_id@version` requirements are checked against current VERIFIED capability/tool evaluation evidence, including suite/run and evidence references. Missing, expired, revoked, or wrong-version evidence fails closed. Human candidates are not evaluated against agent-only capability/tool requirements. These requirements prove fit only and do not grant tool permissions or activate tools. Remaining limits:
- Proposed tool references remain proposals and are not treated as approved agent tool requirements.
- Human active conflicts are conservatively surfaced as a blocker.
- Agent workload must be supplied by a trusted current-workload adapter; unknown workload blocks a positive result.
- The caller must implement Foundation identity, role-assignment, separation-of-duties and freshness adapters. This module defines the fail-closed contract, not a production identity-directory integration.

The SQLite store is a reference adapter, not production-grade tamper-proof audit storage. This increment does not establish Company Factory staffing readiness or TIA production readiness.
