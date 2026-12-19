# TIA WP-2 / WP-3 Pure Domain Implementation Decision

**Decision ID:** DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — NON-PERSISTENT DOMAIN SLICE  
**Work:** Issue #1053; WP-2 Counterparty Capability; WP-3 Capability-Led Intake  
**Authority basis:** DEC-AUTH-004; TIA-DEC-2026-12-10-01; DEC-TIA-DATA-002; DEC-TIA-WP3-INTAKE-001; DEC-TIA-WP2-CAPABILITY-001; DEC-TIA-WP2-EVIDENCE-001; DEC-TIA-WP3-WORKFLOW-001; DEC-TIA-D07-LINKAGE-001; W1/#521.

## 1. Decision and authority

Under the Owner's subsequent clarification of DEC-AUTH-004, the assistant performs the interim departmental decision-surrogate function across unstaffed roles, reviews the resulting cross-functional design as the interim executive, and proceeds with routine implementation within the Owner's reserved boundaries.

This decision supersedes only the earlier preliminary-design-only restriction to the extent necessary to implement pure, immutable, non-persistent domain types and deterministic validation/transition functions for WP-2 and WP-3. It does not claim a separate departmental actor, independent assurance, legal sign-off or production approval.

## 2. Authorized implementation slice

Implement:
- immutable CounterpartyCapabilityAssertion and supporting typed value objects;
- the six previously selected capability families and source-precision geography;
- raw source values, evidence references, explicit assessment states and assertion version/supersession metadata;
- immutable TIAIntakeSignal, explicit hypothesis records and the eight-state conceptual lifecycle;
- a pure transition function that returns a new signal and a transition-intent record with actor, reason, evidence references and time;
- focused unit tests for validation, prohibited inference, state transitions and failure cases.

The capability assertion attaches to the existing CounterpartyProfile identity by counterparty_id and exact Group/Business scope. It reuses existing Scope and references existing EvidenceItem IDs; it creates no identity or evidence master.

## 3. Explicit exclusions

This slice does not implement or authorize:
- database tables/DDL, migrations, repositories, codecs, persistence, durable history or runtime write paths;
- HTTP/API routes, permissions, Foundation identity integration, Agent tools, workers, provider registration or matching/ranking;
- D07 association records, D07 writes, lifecycle synchronization or automatic opportunity creation/promotion;
- classification/access enforcement, retention, legal hold, deletion or external data transfer;
- outreach, RFQ, procurement, paid usage, external commitments or production activation.

The transition-intent object is not an audit event, durable receipt or proof of a committed state change. It must not be presented as persisted history. Durable audit, idempotency, concurrency, recovery and exact-scope application authorization remain W1/D02 requirements.

## 4. Domain invariants

1. A counterparty role is not a capability assertion.
2. A capability assertion is a sourced claim, not verified capability, availability, stock, ownership, custody, legal authority, licence, eligibility or willingness to transact.
3. Dimensions preserve original source values and units; no unit conversion, capacity aggregation or geography expansion is performed.
4. Missing, unsupported, ambiguous or conflicting values remain absent/UNKNOWN/CONFLICTING; they are not zero, false, unlimited or unavailable.
5. TIAIntakeSignal is a research lead, not a TradeRequest, Offer or D07 OpportunityRecord.
6. Buyer, customer problem, demand, quantity, price and solution may appear only as explicitly typed hypotheses; no synthetic buyer or demand fields are added.
7. TIA intake state is independent of claim assessment, counterparty verification, source freshness and D07 opportunity stage.
8. READY_FOR_D07_REVIEW is a hand-off state only. No D07 record or link is created by this code.
9. Rejected/closed signals have no ordinary reopening transition; a new attributable signal is required.
10. Exact Group/Business scope is mandatory. Cross-record scope and evidence existence checks require a future authorized application/persistence boundary and are not claimed by these pure models.

## 5. Integration and acceptance boundary

The implementation is deliberately limited to pure domain behavior so it can be developed and unit-tested without opening the W1 persistence/identity/audit gate. Existing request-led discovery, TradeRequest, DiscoveryCandidate, Offer, CounterpartyProfile, EvidenceItem, ClaimAssessment, VerificationCheck and D07 OpportunityRecord semantics remain unchanged.

The package is not accepted by model tests alone. Future integration acceptance must add exact-scope service authorization, evidence-reference integrity, persistence/version concurrency, idempotency, durable audit append/ack/read-back, failure recovery, cross-Business isolation, D07 hand-off and operational pilot evidence.

W1/#521 remains OPEN/BLOCKING for persistence and activation. DB2-L/#1358, W7 and production/#455 remain separate gates. No production or paid-service decision is made here.


## 6. In-memory reference validation follow-through — 2026-12-19

The pure slice now also includes:
- `validate_capability_assertion_references`: checks a supplied CounterpartyProfile matches the assertion's counterparty ID and exact Scope, and checks each supplied EvidenceItem matches exact Scope, counterparty subject and claim key.
- `validate_intake_signal_references`: checks supplied counterparty, capability-assertion and evidence references exist in the supplied in-memory set and remain within the signal's exact Scope; capability assertions must point to a counterparty explicitly referenced by the signal.

These functions perform no I/O, do not query a repository, do not authorize the supplied records and do not prove persisted reference integrity. They are deterministic cross-record validators only.

The expanded TIA Operational Acceptance run **50401410265** completed **SUCCESS** at code head `90af637a35f2529086b57b2ebabc6bbdfd08946e`: **99 passed, 1 warning**. The warning is a Starlette/httpx TestClient deprecation notice. Final Enterprise Batch Acceptance was skipped by workflow conditions. No WP-2/WP-3 package or CAP integrated acceptance is claimed.


## 7. Integrated WP-2 → WP-3 scenario evidence — 2026-12-19

Added `tests/test_tia_wp2_wp3_domain_integration.py` and wired it into TIA Operational Acceptance. The test creates a scoped existing CounterpartyProfile and EvidenceItem, validates a WP-2 capability assertion against them, then creates and validates a WP-3 TIAIntakeSignal referencing the same scoped party/evidence/assertion. It advances the signal through triage, research and evidence review, then parks it because buyer/problem evidence is not sufficient for D07 entry. It asserts no synthetic buyer or D07 opportunity identity is created and proves a cross-Business join is rejected.

At head `bbec8d743bc653ae6b5464bed0ec42a71afe883d`, TIA Operational Acceptance run **50401699352** completed **SUCCESS — 101 passed, 1 warning**. The warning is a Starlette/httpx TestClient deprecation notice. TIA DB2-L AST Census **50401699368: SUCCESS**; W1 D05 AST Audit Producer Census **50401699354: SUCCESS**; Project Activity Ledger **50401699378: SUCCESS**; Final Enterprise Batch Acceptance **50401699353: SKIPPED** by workflow conditions.

This is integrated pure-domain test evidence, not persistent/runtime package acceptance or CAP-001–CAP-024 acceptance.


## 8. Merged exact-head implementation evidence — 2026-12-19

The WP-2/WP-3 pure-domain package is merged in PR #1696 as `8feccc7d0489df8dac52e3c13485a0c72b828c62`.

The exact merged code head `7ef9337eb4a6d94c11bc99ba2f423135c779677c` passed TIA Operational Acceptance run `50433966570`: **157 passed, 1 warning**. W1 D05 AST `50433966613`, TIA DB2-L AST `50433966730`, Final Enterprise Batch/D01-D09 `50433966610`, and Project Activity Ledger `50433966581` all completed SUCCESS.

Self-review follow-through: direct-counterparty intake requires an explicit counterparty and evidence attached to that party; hypothesis evidence must be in the signal's source-evidence set; referenced capability assertions must bring their exact counterparty/claim evidence into the signal source-evidence set; transition-intent construction cannot bypass the allowed lifecycle graph or evidence/handoff requirements.

No persistence, D07 write, API, permission, provider, external transfer or production behavior is implemented. Package acceptance and all W1/DB2-L/production gates remain open.
