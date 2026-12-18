# TIA WP-2 / WP-3 Owner Decision Pack
**Date:** 2026-12-18  
**Status:** For Owner review — no decisions recorded by this document  
**Related work:** WP-2 Counterparty Capability Network; WP-3 Opportunity / Signal Intake; PR #1696

## Purpose

This pack isolates the small number of business-boundary decisions that require Owner direction. It is not a technical implementation request and does not authorize runtime changes.

The repository review indicates that current TIA discovery is request-led: discovery candidates are tied to a TradeRequest in discovery. Existing Offer records represent quote snapshots. D07's OpportunityRecord is the established Group opportunity lifecycle, with evidence and stage controls. None of these is currently a semantically safe home for a capability-led signal whose buyer, demand, or problem may be unknown.

## Decisions requested

### O-1 — Conceptual record boundary for capability-led signals

**Question:** Should a capability-led commercial signal be represented as a separate, bounded TIA intake record, rather than being forced into a demand-led TradeRequest / DiscoveryCandidate or a D07 OpportunityRecord?

- **Option A — Separate bounded TIA intake record (recommended).** Preserve a capability/source signal even when no buyer demand or customer problem is yet established. It remains a research/intake signal, not an opportunity.
- **Option B — Extend an existing record.** Only acceptable if a subsequent semantic review proves that an existing record genuinely represents this signal without weakening its current lifecycle or evidence requirements. No such host is established by the current source review.
- **Option C — Defer capability-led intake.** Continue only request-led discovery until a later approved design.

**Recommendation:** Approve Option A as a conceptual boundary only. This does not select a database schema, fields, API, permissions, migration, persistence implementation, or activation date.

**Owner response:** APPROVE A / APPROVE B (identify record and rationale) / DEFER / REJECT  
**Status:** OPEN

### O-2 — Permitted business meaning and prohibited inference

**Question:** What may the system conclude from an intake signal?

**Recommendation:** Treat it as a research lead requiring evidence and assessment. It may describe a reported capability, service, facility, geography, product/service scope, source, observation time, and review state where supported. It must not be treated by itself as proof of buyer demand, a qualified opportunity, stock, ownership, custody, legal authority, licence, eligibility, live capacity, availability, or willingness to transact.

A company role, directory entry, website statement, or marketing claim is a sourced assertion—not proof of current operational capability.

**Owner response:** APPROVE recommendation / AMEND (specify) / DEFER / REJECT  
**Status:** OPEN

### O-3 — Boundary with the Group opportunity lifecycle

**Question:** Should D07 remain the canonical Group opportunity identity and lifecycle, with TIA intake signals linked or referred only after the D07 entry criteria are met?

**Recommendation:** CONFIRM D07 as the canonical Group opportunity lifecycle. A TIA intake signal must not automatically create, promote, merge into, or advance an OpportunityRecord. Any future linkage/conversion requires explicit D07 and EMP-001 lifecycle decisions, verified discovery evidence, exact scope, and the existing stage controls.

**Owner response:** CONFIRM / AMEND (specify) / DEFER  
**Status:** OPEN

### O-4 — Specialist decisions remain reserved

This is a boundary confirmation, not a request for the Owner to replace specialist approvals.

| Area | Accountable decision / control | Status |
|---|---|---|
| Data ownership and TIA intake lifecycle | EMP-001 under the approved Group data-governance contract | Pending |
| Source quality, provenance, evidence coverage and freshness methodology | D03 | Pending |
| Classification, privacy, purpose, legal interpretation and retention | D05 | Pending |
| Financial interpretation, remuneration and Finance records | D06 | Pending |
| Canonical Group opportunity identity and lifecycle | D07 | Pending confirmation / detailed linkage decision |
| Technical schema, storage, access, audit, recovery and implementation | D02, subject to W1 | Blocked by W1 |

**Recommendation:** Retain these specialist gates. An Owner conceptual decision does not set classification labels, legal basis, retention periods, source rights, freshness thresholds, technical controls, or implementation permissions.

**Owner response:** CONFIRM RESERVED GATES / REQUEST REVIEW (specify)  
**Status:** OPEN

## Non-negotiable exclusions

Until the relevant specialist approvals and W1 foundation gate are satisfied, this pack authorizes none of the following:

- Runtime model/schema or database migration; API, matcher, ranking, permission, workflow, or production changes.
- New provider, paid service, credentials, external data transfer, or expanded source access.
- Automated classification, retention/deletion, opportunity creation/promotion, or capability/availability inference.
- Outreach, supplier contact, RFQ, procurement, negotiation, external commitment, or paid usage.
- Bypassing branch protection, reviews, D03 provenance/jurisdiction evidence, D05 policy, or D02/W1 controls.

Unknown, conflicting, stale, unsupported, or unquantified information remains **UNKNOWN**; absence of evidence must not be converted into a negative or positive assertion.

## Decision recording and implementation sequence

1. Owner records O-1 through O-4 (approve, amend, defer, or reject) in the decision record.
2. EMP-001 and the relevant specialists resolve ownership, purpose, evidence, classification, retention, and lifecycle contracts.
3. D07 confirms any intake-to-opportunity linkage rules.
4. D02 maps the accepted contract to technical controls only after W1 is satisfied.
5. Implementation and integrated acceptance are planned as a coherent work package; no item in this pack is considered passed merely by approval of the conceptual boundary.

## Current gate status

- W1 / #521: OPEN and blocking.
- TIA DB2-L / #1358: OPEN.
- WP-2 / WP-3 acceptance evidence: not passed.
- PR #1696: Draft, open, unmerged.
- This document: decision request only; no runtime or production authorization.
