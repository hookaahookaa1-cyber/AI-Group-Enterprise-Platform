# W0 D05/D06 — Read completeness and pagination decision

**Date:** 2026-12-09  
**Decision authority:** D05 Legal & Governance / D06 Finance & Administration (delegated internal operating decision)  
**Baseline:** `main` at `0903c8dc629a19a3c96404e2db99056622322e5f`  
**Related:** W0 §§6.132–6.136; PR #1051; PRs #1032, #1034, #1052, #1055; W1 Issue #521; DEC-GROUP-004  
**Disposition:** **DOMAIN CONTRACT DECIDED FOR ARCHITECTURE/D02 REVIEW AND IMPLEMENTATION PLANNING**  
**Runtime status:** NOT AUTHORIZED BY THIS DOCUMENT. No API, schema, permission, retention, export or production behavior is approved.

## 1. Purpose and scope

This decision closes the D05/D06 domain-policy question left open by W0 §6.132: when a read is complete, when pagination is required, what a partial result means, and what evidence is needed before a collection or aggregate may be represented as complete.

It covers the named D05/D06 read paths inspected in W0 §§6.132–6.135. It does not create new read facades for legal entities, contracts, settlements, accounts or journals; those remain dependent on an approved workflow/API requirement.

The decision preserves the existing exact Group/Company/Business authorization boundary. It does not widen cross-company access, create a Group Intelligence principal, authorize exports, or change data classification, retention, legal hold or external transfer.

## 2. Domain decisions

### D05/D06-1 — Result completeness is explicit

Every future read facade that can return a bounded or multi-page result MUST distinguish these semantic states:

| State | Meaning | Caller behavior |
|---|---|---|
| `COMPLETE` | The requested predicate and exact scope were fully evaluated within one authoritative, consistent read boundary; no matching rows remain outside the returned result/pages. | May be presented as complete for the stated scope, predicate and snapshot only. |
| `INCOMPLETE` | The source deliberately returned a bounded subset, a page with more results, or a known truncation/limit condition. | Must disclose incompleteness; cannot be used as a complete register, report input or absence proof. |
| `UNKNOWN` | The source cannot prove completeness or the consistency boundary (including unavailable/stale/partial source, interrupted enumeration or unprovable snapshot). | Must not be represented as current or complete; requires retry/reconciliation or explicit operator handling. |

A successful method return, a non-empty list, a count, or the absence of an exception does not by itself prove `COMPLETE`. An empty result is complete only when the exact scope, predicate and authoritative read boundary are proven.

### D05/D06-2 — Collection pagination semantics

For a collection that can exceed one bounded response:

1. Use keyset/continuation pagination, not offset pagination, as the default contract.
2. Use deterministic ordering with a unique immutable tie-breaker. The cursor must resume strictly after the last returned ordering key; rows must not be duplicated or skipped at page boundaries.
3. The continuation must be bound to the same exact scope, normalized filter/predicate, sort definition and source stream. A cursor from one scope or predicate must not be reusable for another.
4. All pages in one logical enumeration must refer to one consistent snapshot. A source-native snapshot token is preferred. A high-water mark is sufficient only where the source proves the relevant records are append-only/immutable for the enumeration; a high-water mark alone does not protect against updates or deletions.
5. If the adapter cannot maintain or prove a consistent snapshot, it must return `UNKNOWN` for whole-collection completeness; it may expose individual pages only as `INCOMPLETE` observations.
6. A page with more results is `INCOMPLETE`; only the terminal page under the same snapshot can complete the enumeration. Do not infer a total count by reading a different snapshot.
7. Page-size values, cursor encoding/signing, token expiry and storage format are implementation decisions for D02/Architecture after this domain contract. This decision intentionally selects no numeric page size or token lifetime.

### D05/D06-3 — Aggregate reads are not paginated collections

A financial aggregate such as trial balance is not to be converted into a paginated list merely because its underlying journal set is large.

An aggregate may be `COMPLETE` only when all qualifying source records for the exact scope, period, currency and status predicate were evaluated under one consistent authoritative read snapshot, all invariants were checked, and the aggregate result was produced from that same snapshot. If the source cannot establish this, the aggregate is `UNKNOWN`; partial aggregation must never be presented as a final balance.

The aggregate evidence must identify its predicate and snapshot boundary sufficiently for audit/reproduction. The concrete response shape is reserved for D02/Architecture.

### D05/D06-4 — Audit is part of read completion

A protected read must authorize before querying and must not return records as a successful completed read when its required audit operation fails. The existing synchronous exception-propagation tests remain useful but do not prove durable acknowledgement, exact-event read-back, independent witness durability or complete audit history.

A read is not eligible for W0 audit-completeness acceptance until the applicable W1 source/stream acknowledgement and recovery contract is accepted and the read's audit event can be reconciled to the exact read operation. Read completeness and audit-history completeness remain separate claims.

## 3. Disposition by current read surface

| Read surface | Current source-backed behavior | D05/D06 decision and interim treatment |
|---|---|---|
| D05 due obligations | Exact-scope/status/date filtered 501-row probe; service fails closed above the established 500-record bound. | Preserve fail-closed behavior. Do not return a partial obligations list. Pagination may replace the bound only after the collection contract and W1 audit semantics are implemented and tested. |
| D06 invoices | Exact-scope ordered query with 501-row probe; service fails closed above 500. | Preserve fail-closed behavior. Do not return a partial invoice register. Pagination may replace the bound only after conformance evidence. |
| D06 budget report | Reads up to 500 finance-control records and raises when 500 are returned. | Preserve fail-closed behavior. A report must not silently summarize a truncated finance-control set. A future paginated report must bind every page to one snapshot and define the complete inclusion predicate. |
| D06 finance-control collection | Repository supports a caller limit up to 500 and deterministic `record_type, record_id` ordering, but no cursor/snapshot contract. | Treat a single bounded result as `INCOMPLETE` if the source indicates more rows; do not call it a complete collection. Add keyset/snapshot semantics only through an approved facade. |
| D06 tax-evidence rules | Exact-scope, jurisdiction, legal-entity and tax-period filters; deterministic `rule_id` order; currently no limit or pagination argument. | The current list must not be used as a scalable export or cross-company completeness proof. A future facade must introduce a bounded probe or cursor plus snapshot semantics; no arbitrary new numeric cap is selected here. Existing denial-before-audit and audit-failure tests remain required. |
| D06 ledger trial balance | Aggregates scoped accounts and journals for period/currency; no pagination or explicit snapshot/completeness marker. | Treat as an aggregate contract under D05/D06-3. Require one consistent snapshot and proof all matching posted journals were evaluated; do not paginate the final balance lines as a substitute. |
| D05 generic legal records / D06 settlements, accounts and journals | Repository list/get methods exist, but the inspected service surface does not establish all-purpose authorized read facades. | No new public facade is approved by this decision. First establish a real approved workflow and purpose, exact-scope authorization, audit and acceptance cases. |

## 4. Required implementation and test evidence

Before any affected read path is marked complete, its implementation proposal and tests must cover the applicable cases:

1. More than one page of matching rows, including a matching record after the first page.
2. Exact Group/Company/Business scope isolation on every page.
3. Deterministic keyset ordering with no duplicate or skipped records at page boundaries.
4. Filter/scope/sort mismatch on a continuation token is rejected.
5. Concurrent insert/update/delete during enumeration either remains isolated to the pinned snapshot or yields `UNKNOWN`; it must not silently produce a complete mixed-time result.
6. Terminal-page completeness and empty-result completeness are proven against the same snapshot.
7. Read authorization denial occurs before query/audit; audit failure prevents successful result return.
8. Budget/tax/ledger aggregates are tested against source fixtures large enough to expose truncation or incomplete enumeration.
9. Ledger aggregate tests cover posted/unposted journals, exact period/currency/scope and a concurrent-write/snapshot boundary.
10. Restart, stale cursor and unavailable-source behavior never turn an incomplete read into a complete result.

Existing focused modules identified by W0 include:
- `tests/test_legal_governance_workflows.py`
- `tests/test_finance_invoice_lifecycle.py`
- `tests/test_finance_budget_service.py`
- `tests/test_finance_double_entry_ledger.py`
- `tests/test_finance_tax_evidence.py`

The existing tests establish only their documented cases. They do not satisfy the pagination/snapshot matrix above. Exact-head CI must be checked for each implementation PR; no test pass is claimed by this decision record.

## 5. Dependencies and non-authorization

- **D02 / Architecture:** define adapter-neutral cursor/snapshot/receipt representation, source consistency capabilities, transaction boundaries and exact audit acknowledgement. No API/schema is selected here.
- **D01:** define operational handling for interrupted enumeration, expired/invalid cursor, source outage and recovery; no new alerting or incident runtime is approved.
- **D05:** owns legal read purpose, record sensitivity and applicable policy constraints; no new legal entity/contract read purpose is inferred.
- **D06:** owns finance read predicate, aggregation and completeness meaning; no finance policy or accounting treatment is changed.
- **DEC-GROUP-004 / W1:** cross-company Group Intelligence remains blocked until a dedicated principal, purpose-bound source authorization, evidence access and complete enumeration are accepted. This decision grants no cross-company access.
- **Owner / legal review:** retention, legal hold, jurisdiction, export and external transfer decisions remain reserved where applicable.

This decision is a domain contract, not an implementation authorization or W0 exit acceptance. It introduces no new phase, department, system of record, permission, schema, API, provider, credential, retention value, deployment or production behavior.

**Phase status unchanged:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
