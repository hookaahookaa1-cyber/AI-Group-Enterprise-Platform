# TIA Commercial Domain — Owner Decision Delta and Current Execution Boundaries

**Date:** 2026-12-17  
**Related work:** Issue #1053; Owner decision issue #1575; PRs #1579 and #1580  
**Baseline:** `main` at `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`  
**Status:** DOCUMENTATION-ONLY CURRENT-STATE ADDENDUM — NOT A PHASE OR PRODUCTION ACCEPTANCE

## 1. Purpose

This addendum reconciles the TIA commercial-domain design packet and WP-1–WP-5 source reconciliations with the Owner decision and implementation evidence recorded for product-requirement updates on 15 December 2026.

It exists to prevent a stale status from being read as though the product-requirement update decision itself were still pending. It does not replace the underlying WP-1–WP-5 reconciliations, alter their open decisions, or authorize a runtime write path.

## 2. Confirmed decision and delivery delta

### 2.1 Owner decision #1575 — APPROVED AS PROPOSED

The Owner recorded approval of the exact product-requirement update contract:

- Permission definition: `tia.request.requirements.update`.
- Scope: exact authoritative Group/Company/Business tuple for the target TradeRequest.
- Actor: authenticated Foundation employee principal.
- Resource: exact `trade_request` ID.
- Mutation: validated product-requirement fields only; no lifecycle or status transition.
- Concurrency: mandatory `expected_version`; stale versions fail without mutation.
- Versioning: immutable next request version; retain prior versions.
- Existing populated values require a reason or evidence reference.
- Audit action: `tia.request.requirements.update`, classified narrowly as EC-08 / FOUNDATION_ONLY by the recorded D05 disposition.
- Audit metadata is minimized; product payloads, buyer/supplier data, secrets and evidence bytes are not audit payload.
- No outreach, RFQ, supplier contact, quote request, external communication or commercial commitment.

The decision explicitly states that the identically named permission is a permission definition, **not an automatic grant**. It also preserves the activation gate: durable write/audit activation remains disabled until the Foundation append and transaction boundary are accepted under #521, or a separately Owner-approved safe transaction/outbox contract exists.

Sources of record:
- Issue #1575 Owner decision comment (15 December 2026).
- PR #1579 merged domain-only validation helper.
- PR #1580 merged D05 disposition `D05-W1-FND062-003`.

### 2.2 Implemented and merged domain-only validation

PR #1579 merged the pure domain validation increment. It requires a reason or evidence reference when changing populated product-requirement values, including progressive attributes, and validates supplied provenance bounds.

This is a domain helper only. It did not add a write API, active permission catalogue entry, role mapping, grant, audit producer activation, persistence operation, migration or runtime composition.

### 2.3 D05 policy classification

PR #1580 recorded the exact EC-08 disposition for `tia.request.requirements.update` as FOUNDATION_ONLY, for the exact `trade_request` resource, authenticated Foundation employee and authoritative Business scope.

That classification is not an active permission definition or grant, and it does not approve unrelated actions or fields.

## 3. Reconciled status of WP-1–WP-5

| Work package | Current source/design position | Remaining decision or gate |
|---|---|---|
| WP-1 Product/Service reference | Existing `ProductRequirements` remains request-local; offer quality specifications remain immutable offer snapshots. The approved #1575 decision covers a constrained update contract for request product requirements, not a reusable Product/Service master. | Taxonomy authority/version, stable identifiers, aliases, UOM authority, specification revision semantics, field-level classification/retention and W1 write activation remain open. |
| WP-2 Counterparty capability | Existing `CounterpartyProfile` and `CounterpartyRole` remain identity/role records; role is not capability, capacity, availability, certification or eligibility. | Capability vocabulary, category-specific attributes, claim-level evidence, freshness/recheck and verification authority remain open. |
| WP-3 Capability-led intake | Demand-led discovery remains bound to a real `TradeRequest`. Capability-only signals must not be fabricated as buyer requests or candidates. D07 remains the canonical Group opportunity identity/lifecycle. | Signal aggregate/SoR, origin and deduplication semantics, D07 representation/link cardinality, promotion and projection contract remain open. |
| WP-4 Commercial structure | Transaction type, relationship type, TIA role, contractual rights and remuneration remain separate dimensions. | Controlled vocabularies, D05 rights references/legal review, D06 remuneration and Finance handoff, multi-party allocation and conflict review remain open. |
| WP-5 Traceability/governance | The field-level ownership, SoR, evidence, classification, authorization, audit and test matrix is documented as a design requirement. | TIA-wide classification remains UNASSESSED; retention/legal hold, audiences, permitted purpose, transfer/provider rules and integrated acceptance catalogue remain open. |

## 4. Permission, audit and activation distinctions

The following statements must remain separate:

1. Owner approval of a proposed operation contract does not create a runtime permission grant.
2. A D05 audit-action classification does not create a permission catalogue entry or role mapping.
3. A pure immutable snapshot helper does not create a durable mutation path.
4. A successful CI run does not establish a deployed runtime, production identity, audit failure-domain independence or operational recovery.
5. The read-only product-requirements endpoint remains distinct from a write endpoint.
6. The product-requirements write path must not reuse `tia.request.transition`.
7. No automatic grant, cross-Business access, provider transfer, external outreach or commercial commitment is implied.

Before write activation, the exact permission must be present in the authoritative catalogue/grant workflow without automatic grant; the operation must use trusted Foundation context and exact authoritative scope; and the new immutable request version plus audit receipt must use a proven accepted transaction/UoW or approved outbox/reconciliation contract. UNKNOWN outcomes remain fail-closed.

## 5. Dependency classification

- **Independent design/validation work:** continue WP-1–WP-5 source reconciliation, acceptance-test design, non-persistent domain validation and read-only UX that does not imply a new permission or external side effect.
- **Foundation-dependent work:** write API activation, permission/grant enforcement, durable audit, cross-Business access, protected evidence operations, production identity and transaction/recovery integration remain blocked by W1/#521 and the relevant D05/D02 decisions.
- **Production-gated work:** live database/provider selection, credentials, external data transfer, outreach, RFQ, paid services, deployment and production cutover remain separately gated.

W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2–W7 are not accepted. DB2-L/#1358 remains OPEN. TIA Production/#455 remains BLOCKED/GATED.

## 6. Non-claims

This addendum does not:
- create a Product/Service master or counterparty capability model;
- approve taxonomy, classification, retention, legal or tax treatment;
- create permission catalogue entries, role mappings or grants;
- add a write API, repository, database migration, audit producer or runtime factory;
- approve cross-company reads, export, provider transfer or external communications;
- close W0/W1/W2–W7, DB2-L or production acceptance.

## 7. Recommended continuation

Keep the approved product-requirement validation helper and read-only UI as the current bounded product-specification capability. Continue independent WP-1–WP-5 design/test preparation, but do not activate the write path until the W1 Foundation append/UoW and authorization prerequisites are accepted. Resolve the remaining taxonomy, capability, D07 linkage, legal-rights, remuneration and field-level governance decisions through their accountable owners before introducing persistent commercial-domain models.


## 8. Current-main implementation delta — 2026-12-19

Since the 17 December baseline, the following bounded work has merged:
- WP-2/WP-3 PR #1696, `8feccc7d0489df8dac52e3c13485a0c72b828c62`: six capability families, source-preserving capability dimensions/geography, separate TIAIntakeSignal and pure lifecycle/reference validators. Exact-head TIA Operational Acceptance: 157 passed, 1 warning; D05 AST, DB2-L AST and Final Enterprise Batch/D01-D09 succeeded.
- WP-4 PR #1698, `fb7e0d6c9b5ed6ca9c2ab2e57b9feae4abc01b5a`: commercial context, sourced directional relationships, non-authorizing TIARole, opaque D05 references, non-binding remuneration scenarios, conflict disclosures and raw participant allocations. Exact-head TIA Operational Acceptance: 173 passed, 1 warning; D05 AST and DB2-L AST succeeded; Final Enterprise Batch skipped.
- WP-5 provenance PR #1707, `60d0bc4d2a1fa49316e91c18a8b8bda68c876df3`: pure provenance objects, in-memory validators and coverage gates. Exact-head TIA Operational Acceptance: 116 passed, 1 warning; D05 AST, DB2-L AST and Final Enterprise Batch/D01-D09 succeeded.
- WP-5 source packet consolidation PR #1743, `7539fa3ec781729a81c4c6ebf25033a6f62c53c9`, and canonical status reconciliation PR #1744, `7ddfd51802c3a7316632a85291f1e64ddf154a6a`.

PR #1715 also merged the bounded WP-1 progressive requirement authority correction (`dc712e8ba3ba6873688b44df8746c39b83079b92`): origin/destination remain TradeRequest configuration, not ProductRequirements shadow attributes; typed product fields update canonically. Its TIA Operational Acceptance passed 83 tests with 1 warning and PostgreSQL conformance passed 548 tests.

**Current disposition:** these merges are bounded pure-domain, documentation and test results. They do not accept WP-1–WP-5 packages, CAP-001–CAP-024, D07 association, W1/#521, DB2-L/#1358, W7 or production/#455. They do not activate persistence, service/API authorization, durable audit, external transfer, providers, legal/Finance rights or production behavior. Owner decision #1575 remains limited to its exact product-requirement update contract.
