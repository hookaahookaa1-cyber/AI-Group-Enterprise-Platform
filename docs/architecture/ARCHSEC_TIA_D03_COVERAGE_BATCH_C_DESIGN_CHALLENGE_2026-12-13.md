# Internal Architecture/Security challenge — D03 Batch-C source-coverage implementation design

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — design only, not implementation authorization  
**Related:** `TIA_D03_SOURCE_COVERAGE_CONTRACT_PROPOSAL_2026-12-13.md`; `TIA_D03_COVERAGE_BATCH_C_IMPLEMENTATION_DESIGN_2026-12-13.md`

## Findings

1. **Persistence boundary:** Current D03 persistence is the generic SQLite JSON record table. No dedicated D03 PostgreSQL adapter or research migration runner was identified. The proposed record-type extension is a reference-only path; no production persistence claim is allowed.
2. **Source-version binding:** Assertion source ID/version and exact scope must be validated at repository and service boundaries. Any source version increment invalidates old assertions for matching; no implicit carry-forward.
3. **Evidence binding:** Every assertion must cite exact D03 evidence IDs in the same scope. A reference alone does not establish evidence verification or legal effect; the service must confirm current record state and provenance.
4. **Taxonomy:** No approved taxonomy/freshness profile was established in this inspection. Label similarity is not a matching algorithm. All such dimensions remain UNKNOWN until an approved identifier/version and freshness policy are available.
5. **Read completeness:** Reuse D03's pinned-snapshot read-page contract. Empty or truncated result sets cannot support NO_MATCH.
6. **Project allowlist:** Coverage must never override the active project's source allowlist.
7. **Permissions/audit:** Do not invent a new permission or reuse a write permission without a recorded decision. The existing exact permission-ref map is closed. D05 must classify any new audit action/resource/outcome tuple before lifecycle writes are implemented.
8. **Atomicity:** The existing injected transaction context/audit sink must be traced to its exact adapter/connection. A context manager or successful method return alone is not a typed durable append receipt.
9. **No TIA write-through:** TIA stays read-only. No link creation, persistent run state, provider execution or external transfer is part of Batch C.

## Disposition

The design is internally reviewed with conditions for planning only. It may be used to prepare a separate implementation proposal after the permission, audit and transaction questions are resolved. It does not authorize schema/runtime changes or production composition.
