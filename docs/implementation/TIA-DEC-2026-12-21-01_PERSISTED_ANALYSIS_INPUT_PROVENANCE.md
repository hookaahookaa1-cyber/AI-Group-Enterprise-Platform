# TIA-DEC-2026-12-21-01 — Persisted Commercial Analysis Input Provenance

**Status:** APPROVED — Owner authorization recorded in the TIA project conversation on 2026-12-21.  
**Decision owner:** TIA Owner.  
**Execution authority:** TIA Technical & Programming Lead under the existing delegated execution mandate.

## 1. Decision

Authorize integration of the existing `AnalysisInputProvenance` contract into the existing immutable `CommercialAnalysisRecord` persistence and the authenticated TIA commercial-analysis API.

The purpose is to preserve the origin and epistemic state of explicit landed-cost and FX inputs alongside the exact analysis snapshot that used them.

## 2. Approved scope

1. Embed zero-or-more immutable `AnalysisInputProvenance` records in the existing `CommercialAnalysisRecord`; do not create a parallel provenance repository or evidence store.
2. Persist and restore the records through the existing commercial-analysis codec and repository storage path. Preserve backward compatibility: historical JSON records without the new field load with an empty provenance tuple.
3. Expose provenance fields in the existing authenticated commercial-analysis API response. If an input path is added, it must bind caller-supplied records to the server-generated analysis ID, exact Business scope, offer snapshot and trusted actor/time; reject mismatches.
4. Reuse existing typed provenance models and validators. Source-stated values must remain distinct from analyst assumptions, UNKNOWN and NOT_APPLICABLE. Never convert UNKNOWN into zero or infer missing values.
5. Preserve exact source/evidence references as references only. Their presence does not itself establish evidence validity, source permission, claim verification or supplier qualification.
6. Add focused unit, codec round-trip, backward-compatibility, repository and API contract tests. Run existing TIA Operational Acceptance, PostgreSQL Persistence Conformance, W1 D05 AST Census, DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance checks.

## 3. Explicit exclusions

This decision does not authorize:
- a new evidence/provenance database, table, schema migration or independent retention system;
- automated web retrieval, live source access, source selection, crawling or provider activation;
- external data transfer, provider accounts, credentials, paid usage or paid services;
- raw webpage/document storage or evidence capture;
- claim verification, independent source review, legal/compliance determinations or supplier qualification;
- outbound correspondence, contracts, financial commitments, production deployment/release or production gate acceptance.

Existing source permissions, evidence access, data classification, retention/deletion and D03 grant requirements remain in force. This decision grants no source rights or retrieval authority.

## 4. Data and compatibility rules

- `CommercialAnalysisRecord` remains the system of record for the immutable analysis snapshot; provenance is an embedded companion collection.
- Every provenance record must match the exact analysis ID, exact Group/Business scope and one offer snapshot.
- Provenance IDs and (offer ID, input key) pairs must be unique within one analysis.
- Existing persisted records lacking provenance remain readable without synthetic or inferred provenance.
- API output must disclose an empty collection when no provenance was recorded; it must not fabricate lineage.
- Provenance status is descriptive lineage, not a recalculation of the commercial result and not an approval signal.

## 5. Acceptance and gates

Implementation is complete only when the changes are merged after required repository checks pass and post-merge W1/DB2-L/Project Activity Ledger checks are verified. A successful merge is not production acceptance. Existing Architecture, Security, W1, DB2-L and production gates remain unchanged.

## 6. Authorization boundary

This is a bounded data-contract/persistence/API authorization only. Any expansion into source retrieval, new data stores, access policy, retention, external services, production activation or release requires separate authorization.
