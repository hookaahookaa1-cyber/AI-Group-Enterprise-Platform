# TIA RFQ Match-Lineage Persistence Contract — Design Proposal

**Date:** 2026-12-25  
**Status:** DESIGN PROPOSAL ONLY — NOT APPROVED FOR SCHEMA, WRITE-PATH OR PRODUCTION IMPLEMENTATION  
**Work:** Issue #1053 / WP-5 / RFQ traceability  
**Related decisions:** DEC-TIA-OFR-003, DEC-TIA-NEG-001  
**Current code baseline:** 95943ca0c301c06688ce6c7364e049b32369528c

## 1. Purpose and current gap

The pure `RFQDraftPreparationPacket` composes an exact-scope `TradeMatchPacket`, `CounterpartyProfile`, human-authored `RFQDraft` and referenced evidence records. It intentionally reports `persistable=False`.

Existing `RFQDraft` and `tia_rfq_drafts` persistence store request/counterparty/scope, draft content, lifecycle status and optimistic record version. They do not persist the match assessment, product/service identity, capability assertion references, evidence set, rationale, gaps or warnings. Persisting the draft alone would discard the basis on which the candidate entered RFQ preparation.

This proposal defines the contract needed to preserve that lineage. It does not authorize implementation.

## 2. Canonical ownership and identity

- TIA owns RFQ identity, draft content, request/counterparty association, lifecycle and commercial workflow.
- Group-owned capability/product/service sources remain canonical. TIA stores exact references and immutable assessment snapshots needed to explain the RFQ decision; it does not create duplicate masters.
- A match is a non-binding potential-fit assessment, not supplier qualification, due diligence, eligibility, award or permission to transact.
- Exact Group + Company (when present) + Business scope, request ID, RFQ ID, counterparty ID and product/service identity are mandatory.
- No name-only joins. No later "current" match may silently replace the exact assessment used during preparation or approval.

## 3. Proposed immutable lineage record

Introduce conceptual `RFQPreparationLineage` (name provisional) with:

| Field group | Required content |
|---|---|
| Identity | lineage_id, rfq_id, rfq_version, exact Scope |
| Trade identity | request_id, counterparty_id, product_service_id, match signal_id |
| Match snapshot | match side/state/basis, matched product text, capability assertion IDs, rationale, gaps, warnings |
| Evidence snapshot | ordered evidence IDs plus source reference/name, claim key, subject identity, collected/published timestamps, polarity and observation snapshot needed to reproduce the reviewed basis |
| Preparation | packet creation actor/time, preparation contract version, explicit human review required |
| Integrity | canonical serialization version, content digest, created_at; digest is not proof of source authenticity |

The exact source records remain authoritative for their own semantics. The lineage snapshot is the historical record of what the RFQ preparation process considered at that time. Apply existing classification and retention rules; this proposal invents no retention period.

## 4. Version and amendment semantics

1. Every RFQ draft version eligible for approval resolves to exactly one immutable preparation lineage record.
2. Initial RFQ creation and lineage creation are one atomic unit of work.
3. Any RFQ content change affecting product/specification, quantity, delivery terms, destination, required documents, questions or candidate/counterparty creates a new RFQ version and lineage. Unchanged lineage may be re-attested only through a recorded review event; never silently copied as newly assessed.
4. A new match creates a new lineage record; it never overwrites the assessment referenced by an earlier RFQ version or approval.
5. Prior RFQ versions and lineage records are append-only. Current RFQ row is a compatibility/read projection, not historical source of truth.
6. Approval binds to exact `rfq_id + rfq_version + lineage_id + content_digest`. Any change makes that approval stale; approval cannot silently authorize newer content.
7. Rejected/cancelled versions remain in history. Reopening requires a new version and explicit lifecycle transition.

## 5. Persistence shape to evaluate (not a migration)

Preferred conceptual shape:
- Existing `tia_rfq_drafts` remains current projection with optimistic versioning.
- New append-only `tia_rfq_preparation_lineage` child table, unique on `(business_id, rfq_id, rfq_version)`, with immutable payload and exact-scope columns.
- Optional future `tia_rfq_events` only if the existing Foundation audit event contract cannot provide durable, queryable lifecycle history. Do not create a duplicate audit system.
- Evaluate foreign-key/composite-scope enforcement against current schema conventions; constraints must not weaken Group/Business isolation.
- Choose canonical versioned JSON snapshots versus normalized immutable child records only after schema/query/recovery review.

No schema name/version, migration SQL, retention policy or production table is approved here.

## 6. Atomicity, authorization and audit

A future write service must use one caller-owned transaction and exact same connection identity for:
1. authenticated actor and exact-scope authorization;
2. validation of request, counterparty, product/service and evidence references;
3. RFQ create/update with optimistic version compare-and-swap;
4. append-only lineage snapshot insert;
5. append-only audit event with RFQ version, lineage ID, digest, actor, action, scope and outcome.

Any failure rolls back the whole unit. Repositories must not commit/rollback or open a second connection internally. Success requires durable read-back, not merely in-memory construction.

Audit taxonomy and producer ownership must align with Group D05/W1; no parallel TIA audit authority. Authorization reuses Group identity/permission infrastructure; this proposal grants no permission.

## 7. Concurrency and recovery

- Optimistic RFQ version CAS; lineage key uniqueness prevents two lineages for one RFQ version.
- A concurrent update loser receives a conflict and leaves no orphan lineage or audit event.
- Retry is idempotent only for same idempotency key, RFQ identity/version and identical canonical payload/digest. Same key with different payload is a conflict.
- Recovery/replay preserves append-only history and never regenerates a different lineage for an existing RFQ version.
- Read-back verifies RFQ projection, lineage, digest, scope, approval binding and audit linkage.
- Backfill must not fabricate historical match assessments. Existing records without verifiable history are explicitly marked `LEGACY_NO_MATCH_LINEAGE` or equivalent.

## 8. Required acceptance evidence before implementation

- Exact Group/Company/Business cross-tenant isolation.
- Request/counterparty/product-service mismatch and missing/cross-scope evidence tests.
- Immutable RFQ version + lineage append and approval binding tests.
- Same-transaction rollback tests for RFQ, lineage and audit failures.
- Optimistic concurrency race and duplicate/idempotency conflict tests.
- Read-after-write and restart/recovery reconstruction tests.
- Historical backfill test proving no fabricated lineage.
- D05/W1 audit producer census and authorization integration tests.
- DB2-L persistence conformance, migration verification and rollback/recovery evidence.
- Full TIA operational and enterprise batch CI on exact candidate head.

## 9. Explicit non-goals and gates

No migrations, tables, repositories, persistent writes, runtime activation, API, UI, new permissions, approval dispatch, audit producer changes, supplier messaging, RFQ dispatch, mailbox ingestion, live research, legal qualification, award, contract, purchase/sale commitment, payment, booking or shipment are authorized.

Implementation remains blocked until W1/#521, DB2-L/#1358 and TIA Production/#455 are accepted and the Owner explicitly authorizes the corresponding scope. W0 remains ACTIVE / NOT CLOSED. This proposal closes no production gate.

## 10. Later decision

After gates are accepted, review this proposal against then-current Group audit, identity, migration and database contracts. Only then decide whether to implement lineage table, event history, approval binding and same-UoW writer as one bounded increment.
