# TIA RFQ Match-Lineage Contract — Current-Main Compatibility Crosswalk

**Date:** 2026-12-26  
**Baseline:** `main` after PR #2163, merge `b09a0087dba4d26e9309a8920bfbfb64f713c99b`  
**Related:** #1053, #521, #1358, #455; PR #2162 design proposal  
**Status:** SOURCE-GROUNDED DESIGN REVIEW — NO IMPLEMENTATION OR SCHEMA AUTHORIZATION

## 1. Executive determination

The RFQ lineage proposal is directionally compatible with the Group/TIA architecture, but it is **not yet implementation-ready**. The current main branch contains more reusable infrastructure than the earlier 21 December typed-audit gap review described: a PostgreSQL implementation of the provider-neutral `FoundationAuditAppendPort` exists, including source-namespaced identity, complete immutable envelope storage, exact primary read-back, transaction-bound `STAGED` receipts and final resolution. The generic PostgreSQL Unit-of-Work factory and the TIA PostgreSQL composition also enforce exact shared-connection identity.

However, three concrete seams remain unresolved for RFQ lineage:

1. **Transaction-reference mismatch:** `PostgresRepositoryUnitOfWorkFactory` creates `postgres-uow:<uuid>`, while `PostgreSQLFoundationAuditStore.current_transaction_ref()` creates `pg-uow:<connection-id>:<xid>`. The audit adapter validates the latter. The generic UoW reference therefore cannot be passed directly to the audit adapter without a defined bridge/common transaction identity contract.
2. **RFQ audit producer not migrated to typed envelope:** `TIAApplication.submit_rfq_for_approval_as` still writes the legacy Foundation AuditEvent through `_audit`. The existence of the typed port does not prove this RFQ producer uses it, has an accepted source-event identity/transition map, or has D05/D04 producer-field acceptance.
3. **Approval is not bound to immutable RFQ content:** the current Foundation ApprovalRequest is keyed as `APR-RFQ-{rfq_id}` and identifies action `tia.rfq.dispatch` plus Business scope/requester/preparer. The inspected handoff does not bind approval to `rfq_version + lineage_id + content_digest`. The RFQ repository stores a versioned current projection, not append-only RFQ revision history. A submitted ApprovalRequest is not proof of approval or external dispatch.

Accordingly, retain PR #2162 as a valid design direction, but add the compatibility conditions below before any implementation proposal. No new audit table, duplicate approval system, production write path or permission is justified by this review.

## 2. Confirmed reusable primitives

### 2.1 RFQ and application boundary

- `RFQDraft` is an immutable value object with a positive optimistic `version`, lifecycle status and optional `approval_request_id`.
- `PostgreSQLRFQRepository` persists the current RFQ projection in `tia_rfq_drafts`; the inspected repository contract enforces expected-version concurrency and immutable scope/request/counterparty/creator fields. It does not expose append-only RFQ version history.
- `build_rfq_draft_preparation_packet` composes the exact-scope `TradeMatchPacket`, matching `CounterpartyProfile`, human-authored new RFQ draft and referenced evidence records. It remains deliberately non-persistable.
- `TIAApplication.submit_rfq_for_approval_as` performs trusted Business authorization using `tia.rfq.submit`, loads the RFQ for the exact Business, creates/submits or validates the Foundation ApprovalRequest, transitions the RFQ and writes the TIA audit action.
- `build_postgres_tia_composition` requires Foundation and every TIA repository to retain the exact same caller-managed PostgreSQL connection. Its documentation explicitly says D03 persistence/transaction ownership is outside this composition and is not made atomic with TIA/Foundation writes.

### 2.2 Group audit and transaction primitives

- `src/group_foundation/audit_contract.py` defines `FoundationAuditEnvelopeV1`, source-namespaced identity `(source_system, source_event_id)`, canonical immutable content, typed append receipts and exact lookup outcomes.
- `src/group_foundation/postgres_audit_store.py` now implements the typed `append`, `read_exact` and `resolve_staged` behavior on the existing Foundation `audit_events` system-of-record table. It preserves the complete envelope in immutable content and uses the authoritative primary for exact read-back. It is not a second audit system.
- The PostgreSQL audit participant joins a caller-owned transaction only with a matching transaction reference and returns `STAGED`; final resolution occurs after the outer transaction ends. Unknown commit/read outcomes remain `UNKNOWN`.
- `PostgresRepositoryUnitOfWorkFactory` enforces exact repository connection identity and exposes `ACTIVE / COMMITTED / ROLLED_BACK / UNKNOWN` owner outcomes.
- These are reusable technical primitives, not proof that the RFQ path has been composed with them or that W1/DB2-L/production gates are accepted.

## 3. Compatibility gaps and required treatment

| Concern | Current-main evidence | Finding | Required treatment before implementation |
|---|---|---|---|
| RFQ lineage persistence | RFQ repository persists current projection; no immutable match/evidence lineage | Confirmed gap | Add immutable per-RFQ-version lineage only after schema/migration gate and Owner scope approval |
| RFQ revision history | Optimistic `version` and CAS; no append-only revision store exposed | Current row is not historical source of truth | Preserve each approved version and its lineage; define migration/read compatibility and legacy marker without fabricated history |
| Approval content binding | Approval ID `APR-RFQ-{rfq_id}`; action `tia.rfq.dispatch`; Business scope and actor checks | Does not prove exact version/lineage/digest binding | Extend the existing EC-03 approval resource/evidence contract or add an approved immutable binding artifact; do not create a parallel approval workflow |
| Typed audit usage | RFQ handoff calls legacy `_audit` path | Typed Foundation port exists but RFQ producer is not shown using it | Define RFQ-specific stable source-event identity, immutable event projection, D05 policy/action mapping, D04 minimization and retry/recovery semantics before migration |
| Transaction identity | UoW factory ref is UUID-based; PostgreSQL audit store ref is connection/XID-based | Direct reference mismatch | Define one canonical transaction-reference owner/bridge; test it against exact connection and outer transaction. Do not pass one ref as the other by assumption |
| Same-transaction composition | TIA PostgreSQL composition shares exact connection; existing RFQ handoff wraps Foundation repository transaction and nested workflow operations | Shared connection is a prerequisite, not sufficient evidence for typed staged-audit lifecycle | Prove RFQ CAS + lineage insert + approval binding + typed audit append are staged in one outer transaction; resolve receipt only after outer commit/rollback |
| Scope and actor | `_authorize_business` uses trusted context and Business permission; existing RFQ/request/counterparty checks use repository records | Reusable starting point, not blanket authorization for lineage/evidence refs | Revalidate canonical request, counterparty, product/service and every evidence/capability reference from source repositories in exact scope; preserve actor identity types |
| External dispatch | No outbound RFQ send route/adapter or delivery receipt | Not implemented | Keep approval handoff separate from supplier communication; no sent/delivered state or dispatch claim |

### 3.1 Transaction-reference bridge is a real integration requirement

The generic UoW factory currently generates a transaction reference in its own namespace. The PostgreSQL audit store independently derives a reference from the active connection and PostgreSQL transaction ID, then rejects a supplied reference that does not match. A future RFQ writer must not assume these references are interchangeable.

The design must select one of the following, with source-backed tests:
- make the UoW owner expose the exact adapter-recognized transaction reference for the active PostgreSQL transaction; or
- define a typed transaction-binding interface that lets the audit participant validate the outer owner without comparing unrelated opaque strings.

The selected approach must still prove exact connection identity, one outer commit/rollback owner, correct nested savepoint behavior, staged receipt resolution, and `UNKNOWN` after ambiguous commit acknowledgement. This is a contract gap, not authorization to change either implementation now.

### 3.2 Approval binding must not be inferred from the RFQ ID

The current deterministic ApprovalRequest ID identifies an RFQ family but not a specific immutable RFQ version or lineage. Reusing the same request ID across edits can therefore not, by itself, prove what content the Owner reviewed. The future approval decision must bind the exact RFQ version, lineage identity and canonical content digest, and any edit must make the prior approval stale. The approval request's `submitted` status remains a handoff state only.

## 4. Required decision and evidence sequence

1. **Foundation/Architecture:** accept the common transaction-reference/outer-owner contract for PostgreSQL UoW plus typed audit participant.
2. **D05 + D04:** define the RFQ-specific audit producer action/event mapping, stable identity preimage and immutable field projection/minimization. Do not borrow ToolBroker's `tia.tool.invoke` source identity or its actor/effect mapping.
3. **D01:** define RFQ audit `UNKNOWN`, quarantine, reconciliation, restart and operator-resolution semantics. No blind append under a new identity.
4. **EC-03 / Foundation approval:** decide how exact RFQ version + lineage + digest are represented and verified by the existing approval workflow. Preserve Owner-only authority for `tia.rfq.dispatch`.
5. **DB2-L:** classify the RFQ lineage/history migration and prove migration-from-empty/repeat/rollback, immutable constraints, CAS races, recovery and exact-scope isolation.
6. **TIA design:** only after the above, define one writer composition and a single batched acceptance matrix for creation, edits, approval, stale approval, audit failure, lost commit acknowledgement, recovery and legacy records.

## 5. Acceptance matrix to carry forward

- Exact Group/Company/Business isolation and repository-backed ancestry for request, counterparty, product/service and evidence references.
- Same RFQ version cannot have two distinct lineages; same idempotency identity + same immutable payload is a no-op, changed content is conflict.
- RFQ update race loser leaves no orphan lineage, approval binding or audit record.
- Typed audit append is `STAGED` inside the outer transaction; only the owner resolves final disposition after transaction completion.
- Inject failures before write, after insert, during commit, after commit acknowledgement loss, during exact read-back and during restart/recovery.
- Approval accepts only the exact RFQ version + lineage + digest; any content change makes it stale.
- Historical RFQs without verifiable match lineage remain explicitly legacy; no inferred/backfilled assessment.
- No supplier message, RFQ dispatch, contract, purchase/sale, payment or shipment is emitted by this lifecycle.

## 6. Explicit non-authorization and gate status

This crosswalk is documentation/source review only. It authorizes no schema, migration, repository, persistent write, API, permission, audit producer, approval behavior, external communication, deployment, provider, credential, production activation or gate closure.

W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. DB2-L/#1358 and TIA Production/#455 remain OPEN / GATED. PostgreSQL TIA Agent Runtime remains NON_ACTIVATABLE. Implementation requires acceptance of the relevant gates and a separate explicit Owner authorization.

## 7. Source inventory

- `src/tia/application.py` — RFQ create/read/approval handoff, exact Business authorization, legacy audit action.
- `src/tia/outreach/models.py`, `lifecycle.py`, `repository.py`, `postgres_repository.py` — RFQ version/status and current projection persistence.
- `src/tia/postgres_runtime.py` — exact shared PostgreSQL connection composition.
- `src/group_foundation/audit_contract.py`, `audit_adapters.py`, `postgres_audit_store.py` — typed audit contract, reference adapters and PostgreSQL implementation.
- `src/ai_group_platform/unit_of_work.py` — provider-neutral UoW port and PostgreSQL transaction owner.
- `docs/implementation/TIA_WP5_RFQ_APPROVAL_AND_REPORT_TRACEABILITY_2026-12-18.md` — current RFQ approval handoff and non-dispatch semantics.
- `docs/implementation/TIA_RFQ_MATCH_LINEAGE_PERSISTENCE_CONTRACT_PROPOSAL_2026-12-25.md` — source proposal being reconciled.
- `docs/implementation/EC08_CROSS_DOMAIN_ACCEPTANCE_PACKAGE_2026-12-21.md` — D02/D04/D05/D01 status; ToolBroker scope is separate and not reusable as RFQ producer authorization.
