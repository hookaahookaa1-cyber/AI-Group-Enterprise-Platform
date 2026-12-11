# D03 Authorized Research Read Surface

**Date:** 2026-12-11  
**Implementation:** D03 Application Service read surface, exact-scope and purpose-bound.  
**Owner direction:** Execute the Owner-approved TIA integration contracts with the delegated technical lead acting as the temporary D02/D03 programming decision surrogate.

## Operations added

- Read one D03 APPROVED ResearchSource by stable ID and exact Group/Company/Business scope.
- Read one ACTIVE ResearchProject by stable ID and exact scope. Existing project activation, jurisdiction determination and Owner approval gates are unchanged.
- Enumerate approved ResearchSource records and project ResearchEvidence records through D03's Application Service only.
- All reads require a verified TrustedRequestContext, the existing `research.read` permission reference, exact scope, non-empty purpose and correlation ID.
- Reads are audited through the D03 research event sink with record/collection type, status, version, purpose and correlation ID.

## Completeness and failure behavior

- Read pages expose COMPLETE, INCOMPLETE, DENIED and NOT_FOUND explicitly.
- Stable record-ID ordering, query fingerprints and snapshot hashes bind continuation cursors to the exact scope/query/page size.
- Continuation cursors are issued and verified only through an injected signing service. If no signer is configured, a multi-page result remains INCOMPLETE with no continuation cursor; unsigned/tampered cursors are rejected.
- Any source/evidence version or status change invalidates an outstanding cursor and returns INCOMPLETE rather than silently mixing snapshots.
- The repository's 500-record bound is fail-closed: reaching the bound returns INCOMPLETE, never a false completeness claim.
- A wrong-scope record or non-approved source/non-active project is returned as NOT_FOUND to avoid disclosing its existence.
- No direct TIA repository access is introduced.

## Coverage metadata limitation

ResearchSource currently has no governed country, region, industry or product coverage fields. The D03 read surface returns approved source records but does not claim a source matches a country/product selector. TIA must treat absent coverage as UNKNOWN / NEEDS REVIEW. No D03 schema or source-coverage vocabulary extension is included.

## Boundaries

No new permission, cross-Company/Business read, Group-scope access, D03 source/evidence lifecycle change, jurisdiction-policy change, live provider, third-party transfer, external outreach or production deployment. Egypt-default context remains unchanged. W0/W1 gates remain as recorded.
