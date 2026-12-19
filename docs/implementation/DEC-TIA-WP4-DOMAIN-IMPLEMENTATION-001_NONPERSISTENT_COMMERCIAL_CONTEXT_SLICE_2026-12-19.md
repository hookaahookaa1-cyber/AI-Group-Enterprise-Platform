# TIA WP-4 Pure Domain Implementation Decision

**Decision ID:** DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — NON-PERSISTENT DOMAIN SLICE  
**Work:** Issue #1053; WP-4 Opportunity Commercial Structure  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-002; DEC-GROUP-004; TIA-DEC-2026-12-10-01; DEC-TIA-WP4-SEMANTICS-001; DEC-TIA-WP4-RIGHTS-001; DEC-TIA-WP4-REMUNERATION-001; DEC-TIA-WP4-CONFLICT-ALLOCATION-001; W1/#521.

## 1. Decision and authority

Under the Owner's clarification of DEC-AUTH-004, the assistant performs routine departmental design/implementation as the interim decision surrogate for unstaffed functions, reviews the cross-functional result in the interim executive role and proceeds within Owner-reserved boundaries.

This decision authorizes only pure immutable domain types, deterministic validation and focused unit tests for WP-4. It is not a separate D05/D06/D07 approval, independent assurance, legal/accounting opinion or production authorization.

## 2. Authorized pure domain slice

Implement:
- independent TransactionStructure and SupplyCommitmentPattern axes;
- scoped participant references and directional, sourced RelationshipType assertions;
- operational TIARole assertions that carry no legal authority;
- opaque references to D05 ContractRecord and clause evidence, with no copied legal lifecycle;
- non-binding RemunerationScenario inputs with no rate defaults or calculation engine;
- factual ConflictDisclosure records without a legal clearance status;
- participant-level raw allocation values and a comparability predicate that never aggregates;
- a TIACommercialContext aggregate that references an approved D07 association by opaque reference only and does not create an opportunity identity;
- tests for exact scope, participant-reference integrity, unknown values, prohibited inference, non-binding remuneration and non-comparable allocations.

## 3. Explicit exclusions

No database schema/DDL, migration, repository, codec, persistence, API, permission, trusted identity, audit event, worker, Agent tool, provider, external transfer, calculator, legal interpretation, contract creation, D05/D06 write, Finance posting, D07 association creation, D07 lifecycle mutation, notification dispatch, external communication, RFQ, offer dispatch, negotiation, signature, purchase, sale, spend, payment or production behavior is implemented or authorized.

A D05ContractReference is an opaque pointer to an existing D05 record, not a TIA right or legal determination. A RemunerationScenario is an assumption set, not an entitlement or amount due. A TIARoleAssertion is descriptive and does not grant authority. ConflictDisclosure is not a legal finding or clearance.

## 4. Domain invariants

1. D07 remains canonical for Group opportunity identity/lifecycle; TIACommercialContext is a TIA-side context, not a second opportunity master.
2. Transaction structure and supply/commitment pattern are independent axes.
3. RelationshipType is directional and context-specific; it does not imply legal authority, agency, ownership, exclusivity or joint liability.
4. TIARole describes an operational activity and party served; no binding or regulated authority is inferred.
5. D05 owns contract/right records; TIA stores only a future approved reference.
6. Remuneration scenarios are non-binding, incomplete when required inputs are unknown and never payable/earned/invoiced/collected by virtue of calculation.
7. D06 owns financial conventions and actual Finance records; TIA cannot create or mutate them.
8. Conflicts are explicitly disclosed/reviewed; dual representation is not assumed; unresolved material conflict blocks affected activity.
9. Participant allocations remain separate. Aggregation is permitted only after demonstrable comparability; this slice provides no aggregation calculator.
10. Exact Group/Business scope is mandatory across all supplied participants and nested assertions.
11. D07 link is an opaque reference only; no D07 ID/stage/approval is copied into TIACommercialContext.
12. These models do not enforce access or authorization and do not establish persisted referential integrity.

## 5. Acceptance boundary

The code is deliberately pure and non-persistent. It can be developed and unit-tested without opening W1. Future integrated acceptance still requires D05/D06/D07 approved interfaces, exact-scope service authorization, durable persistence, concurrency/idempotency, audit append/ack/read-back, failure recovery, legal/Finance handoff, D07 association integration and operational pilot evidence.

W1/#521 remains OPEN/BLOCKING for persistence, identity, authorization, audit and activation. DB2-L/#1358, W7 and production/#455 remain separate gates. No fee schedule, legal right, tax treatment or Owner-reserved commercial commitment is approved.


## 6. Implementation and test evidence — 2026-12-19

The pure WP-4 slice is implemented in:
- `src/tia/commercial_context/models.py`: independent transaction structure/commitment axes, sourced participants and directional relationship assertions, non-authorizing TIARole assertions, opaque D05 contract references, non-binding RemunerationScenario, factual ConflictDisclosure, participant-level source allocations and TIACommercialContext.
- `allocations_comparable` returns only a comparability result when scope, product/service, unit, period, grade, site/route, currency, price basis and delivery basis all match. It never aggregates values.
- `tests/test_tia_commercial_context.py`: positive/negative tests for scope, provenance, participant references, role non-authorization, D05 references, remuneration incompleteness, conflict disclosures and allocation comparability.

For code head `c05cf14f5830c6a033d7968448ac1cd64020a70d`, TIA Operational Acceptance run **50402698274: SUCCESS — 82 passed, 1 warning**. The warning is a Node.js URL parser deprecation emitted by tooling. TIA DB2-L and W1 D05 AST checks were not part of this push event; the previous WP-4 run at head `da49b6df57eadaf207fad44bed85dcd14d8d329b` reported both AST census checks SUCCESS. Project Activity Ledger run **50402698269** initially failed after a branch conflict retry followed by a transient GitHub HTTP 500; a failed-job retry was queued. Final Enterprise Batch Acceptance remains skipped by workflow conditions.

This is pure-domain test evidence, not WP-4 runtime/package acceptance, legal/accounting approval, CAP acceptance or production readiness.


## 7. Activity-ledger retry result — 2026-12-19

The Project Activity Ledger run `50402698269` was retried after the initial transient GitHub HTTP 500/branch-conflict failure and subsequently completed **SUCCESS**. This closes the activity-ledger recording issue for the tested code head; it does not change the WP-4 package, W1 or production acceptance boundaries.


## 8. Merged exact-head implementation evidence — 2026-12-19

The WP-4 pure commercial-context package is merged in PR #1698 as `fb7e0d6c9b5ed6ca9c2ab2e57b9feae4abc01b5a`.

The exact code head `eb669c474d1d372753621f2196fd506c23a8feae` passed TIA Operational Acceptance run `50434149652`: **173 passed, 1 warning**. W1 D05 AST `50434149630`, TIA DB2-L AST `50434149640`, and Project Activity Ledger `50434149740` completed SUCCESS. Final Enterprise Batch run `50434149654` was SKIPPED by workflow conditions.

This remains a pure, non-persistent context model. It does not create D05 rights, D06 financial actuals, D07 links, remuneration entitlements/calculations, legal/accounting approvals, external activity or production behavior. WP-4 package acceptance and W1/DB2-L/production gates remain open.
