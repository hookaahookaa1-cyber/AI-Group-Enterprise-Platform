# D05-W1-FND062-004 — TIA commercial analysis read action

**Decision date:** 2026-12-21  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001/002 and DEC-W1-001 delegated decision-surrogate authority  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only

## 1. Decision

Classify only the exact Foundation audit action `tia.analysis.read` under W1-EC-08 (TIA Commercial Process & Tool Activity), with disposition `FOUNDATION_ONLY`, for a successful read of one persisted `commercial_analysis` record under the exact authorized Business scope.

The bounded producer contract is:
- Authorization permission identifier: `tia.analysis.read` (separate from the audit action; permission catalogue definition, role mapping and subject grant remain Owner-governed controls).
- Audit action: `tia.analysis.read`.
- Resource type: `commercial_analysis`.
- Resource ID: the server-loaded immutable analysis ID.
- Actor: authenticated Foundation employee identity from `TrustedRequestContext`.
- Scope: exact Business scope resolved and authorized by Foundation; audit `scope_key=business:{business_id}`.
- Outcome: `completed` only after the scoped repository lookup succeeds and the audit append completes within the same Foundation transaction / exact shared connection where that connection is exposed.

This is an exact action disposition only. It does not create or activate the permission catalogue definition, role mapping, employee grant, API deployment, or production authorization.

## 2. Read and denial semantics

1. A successful authorized read emits one EC-08 `tia.analysis.read` action against `commercial_analysis`.
2. A missing, unknown, cross-Business, or unauthorized analysis must not return the record or provenance. The API returns a non-payload denial/not-found response; it must not disclose whether another Business owns the ID.
3. A pre-operation Foundation authorization denial remains an EC-02 authorization outcome; do not fabricate an EC-08 successful-read event.
4. A repository not-found result emits no successful-read event.
5. Audit append failure must prevent the read response from being returned when the read and audit share a verified transaction. If the physical transaction boundary cannot be proven, the path remains non-production and the read-history gap must be treated as UNKNOWN, not complete.
6. The event contains only actor, exact action, resource type/ID, Business scope and outcome. Do not copy analysis values, commercial offers, provenance payloads, evidence content, supplier details or secrets into the audit event.

## 3. Explicit non-decisions and conditions

- No permission definition activation, role mapping, subject grant, or live access grant is created by this decision.
- No read/list-all endpoint, export/download, bulk retrieval, cross-Business query, or report distribution is approved.
- No retention period, legal hold, deletion, external audit sink, witness, or durability guarantee is established.
- D02 must validate read/append transaction ownership, append rejection/lost acknowledgement and exact scope/resource mapping.
- D01 must define handling of an unconfirmed read audit append and incomplete read history.
- D04 must review analysis/provenance access classification and records lifecycle before broader use.
- Architecture/Security must challenge cross-Business isolation, identifier enumeration, response minimization and same-connection transaction enforcement.
- Existing W1, DB2-L, TIA production, and Owner release gates remain unchanged.

## 4. Evidence reviewed

- `src/tia/application.py`: `TIAApplication._authorize_business`, `_audit`, and `analyze_offers_as`.
- `src/tia/analysis/repository_port.py`: business-scoped `CommercialAnalysisNotFound` contract.
- `src/tia/analysis/repository.py` and `src/tia/analysis/postgres_repository.py`: `get_for_business(analysis_id, business_id=...)` filters by Business ID.
- `src/ai_group_api/tia_analysis.py`: existing authenticated analysis creation route and response projection.
- `docs/implementation/W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md`: existing EC-08 class boundary and read-event conditions.

No external data retrieval, provider activation, paid use, supplier correspondence, financial commitment, schema migration, production deployment or release is authorized.
