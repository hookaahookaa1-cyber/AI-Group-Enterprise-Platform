# TIA–D07 Capability Signal Linkage Decision

**Decision ID:** DEC-TIA-D07-LINKAGE-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL LINKAGE CONTRACT ONLY  
**Work:** Issue #1053; WP-3 Capability-Led Intake; D07 Strategy & Business Development  
**Related:** DEC-TIA-WP3-INTAKE-001; DEC-TIA-WP3-WORKFLOW-001; DEC-TIA-DATA-002; DEC-AUTH-004; W1/#521.

## 1. Authority and scope

The assistant records this decision from the D07 Strategy & Business Development perspective under DEC-AUTH-004 and the TIA commercial Data Owner perspective under DEC-TIA-DATA-002. This is one interim assistant decision-surrogate action, not a separate D07 Agent/human approval or independent assurance.

The decision settles the conceptual linkage pattern for future design. It does not create a D07 record, link, schema, API, permission, event, projection, synchronization worker or production behavior.

## 2. Canonical record boundary

- TIAIntakeSignal is the TIA system of record for a sourced capability-led research signal.
- D07 OpportunityRecord is the canonical Group opportunity identity and lifecycle.
- TIA must not create a duplicate Group opportunity master.
- D07 VentureIntakeBrief remains a separate founder-idea intake with hypothesis semantics; it is not a substitute for TIA capability intake.
- A capability-only signal with no verified buyer/problem context remains in TIAIntakeSignal and is not represented as a D07 OpportunityRecord.

A D07 OpportunityRecord may be created only through the existing D07 process when its required market, geography, customer problem, target buyer segment, proposed solution and verified source/evidence requirements can be truthfully satisfied. No placeholder, hypothesis or capability claim may be presented as a verified buyer-demand fact.

## 3. Link cardinality decision

**Select Option C — many-to-many association, mediated by an explicit link record.**

Rationale:
- One capability signal may later contribute to more than one distinct buyer/opportunity context.
- One D07 opportunity may be supported by several independently sourced capability signals from different counterparties or service providers.
- A forced one-to-one or one-to-many model would either duplicate source signals or lose legitimate multi-party provenance.

The link is an association between existing canonical records, not a new opportunity master. Each association is independently scoped, typed, attributable and evidence-backed. It does not merge the linked records or transfer ownership of either lifecycle.

This is a conceptual cardinality decision only. No association table, field list, database relation, API or permission is approved.

## 4. Link semantics and lifecycle

For the initial design, use a narrow non-authorizing relationship meaning:

**CONTRIBUTES_EVIDENCE_TO** — the TIA signal contains source/evidence that may inform the linked D07 opportunity. It does not mean the counterparty is selected, qualified, contracted, available, committed or approved.

A future association must:
- identify exact TIAIntakeSignal and D07 OpportunityRecord IDs;
- preserve source and target Group/Company/Business scopes independently;
- state the relationship type and reason;
- cite the evidence supporting the association;
- preserve created/reviewed time and acting principal;
- be versioned and idempotent;
- support explicit correction, unlink, split and merge history without destructive overwrite.

No mutable copy of D07 stage, Owner approval, forecast or business case is stored as authoritative TIA data. No D07 state is synchronized back into the TIA intake lifecycle.

## 5. Promotion and hand-off rule

There is no automatic promotion.

A TIAIntakeSignal may be proposed for association only after:
1. the D07 OpportunityRecord already exists or is created through D07's own authorized application service;
2. D07 entry fields and verified source/evidence requirements are satisfied independently of the capability signal;
3. the signal's evidence is relevant to that specific opportunity and does not substitute for buyer-demand or stage evidence;
4. source/target scope and purpose are explicitly authorized under W1;
5. the association is created by a future approved, attributable and idempotent command.

Until these conditions are met, the signal remains TIA-only. READY_FOR_D07_REVIEW is a hand-off state, not an opportunity or link.

## 6. D07 and TIA lifecycle independence

- TIAIntakeSignal state changes do not create or advance D07 OpportunityStage.
- D07 stage/approval changes do not rewrite TIA signal, source wording or assessment.
- Rejected or closed D07 opportunities do not erase TIA source evidence.
- Rejected/closed TIA signals do not delete or close a D07 opportunity.
- Duplicate detection may suggest a candidate link, but no automatic merge, split, deduplication or cardinality change occurs.
- Cross-Company/Business linkage is not authorized merely because a link is conceptually allowed; exact-scope purpose-bound access remains a W1 prerequisite.

## 7. Acceptance obligations

Future integrated acceptance must prove:
1. one TIA signal can support multiple distinct D07 opportunities through separate explicit associations;
2. one D07 opportunity can reference multiple TIA signals without copying their evidence into a duplicate source master;
3. association creation fails if either canonical record is missing, scope/purpose is unauthorized or required evidence is absent;
4. a capability signal alone cannot satisfy buyer-demand or D07 stage evidence;
5. retries are idempotent and conflicting edits detect version conflicts;
6. unlink/correction/split/merge preserves attribution and history;
7. neither lifecycle synchronizes or mutates the other;
8. no association dispatches outreach, RFQ, procurement, negotiation, contract or payment.

These are requirements, not passed tests.

## 8. Decision and non-authorizations

**DEC-TIA-D07-LINKAGE-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL LINKAGE CONTRACT ONLY.**

This decision selects a many-to-many, explicit, non-authorizing TIA signal ↔ D07 opportunity association for future design. It does not authorize runtime implementation, cross-scope access, automatic promotion, synchronization, external actions or production release. W1/#521 remains OPEN/BLOCKING; DB2-L/#1358, W7 and production/#455 remain separate gates.
