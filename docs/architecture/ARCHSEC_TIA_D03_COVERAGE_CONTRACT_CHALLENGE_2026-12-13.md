# Internal Architecture/Security challenge — TIA / D03 source-coverage contract

**Date:** 2026-12-13  
**Status:** REVIEWED-WITH-CONDITIONS — contract boundary only  
**Authority:** Delegated internal Architecture/Security technical review; not independent certification  
**Related:** TIA_D03_RESEARCH_COVERAGE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md

## 1. Challenge determination

The versioned child-assertion model is preferable to adding unstructured coverage fields to TIA or creating a parallel source catalogue. The contract correctly keeps D03 as the source/evidence system of record and TIA as a read-only consumer. It may proceed to Batch-C implementation planning only with the controls below. This is not schema approval or production acceptance.

## 2. Required safeguards

1. **Version pinning:** every assertion must bind the exact source ID and source version. Do not auto-carry assertions across source versions, locator changes, policy changes or re-review.
2. **Evidence provenance:** assertion approval must cite exact D03 evidence IDs and versions. A claim without supporting evidence is not machine-matchable.
3. **Scope equality:** assertion scope must equal parent source scope; all reads use the existing D03 trusted-context, permission, purpose, exact-scope and audit boundary.
4. **Taxonomy restraint:** canonical country, product, industry or evidence-category IDs may be used only from an already approved reference taxonomy. Do not create a taxonomy as part of this change. Unresolved aliases remain UNKNOWN.
5. **Freshness:** no universal freshness period is inferred. A missing approved freshness profile means UNKNOWN, not fresh.
6. **Completeness:** only a complete pinned snapshot can support MATCH or NO_MATCH. Partial pages and empty incomplete reads remain UNKNOWN.
7. **No negative inference:** absence of a coverage assertion is not NO_MATCH. NO_MATCH requires an explicit reviewed exclusion and complete authoritative enumeration.
8. **Project allowlist:** coverage MATCH does not override the active D03 project's source allowlist.
9. **Legal boundary:** coverage describes subject-matter reach only. It cannot establish licences, certification validity, supplier qualification, sanctions status, customs/tax treatment, or legal activity jurisdiction.
10. **Data minimization:** no source body, prompts, credentials, provider payload, unrestricted exception text or commercial confidential data is added to the assertion.
11. **Audit lifecycle:** create/review/approve/reject transitions must be versioned and audited through D03's existing application-service transaction boundary. The reviewer must be distinct from the creator. Owner approval remains governed by the existing D03 policy; this challenge does not invent a new approval tier.
12. **Read-only TIA:** TIA must not create/update assertions or read D03 tables/repositories directly. No persistent TIA plan/run/link write is enabled by this batch.

## 3. Acceptance conditions for Batch C

Before a D03 schema/runtime PR is opened:
- provide the concrete record and migration shape, including immutability and lifecycle transition rules;
- identify the existing D03 migration runner and transaction/audit sink composition used;
- specify the authorized read query, per-dimension result and page completeness semantics;
- provide test matrix for source-version drift, scope mismatch, reviewer separation, missing evidence, unresolved taxonomy, stale/inaccessible source, conflicting assertions, incomplete pages and explicit exclusion;
- demonstrate that existing D03 source/project/evidence lifecycles and approval gates are unchanged;
- run D03-focused and enterprise tests at exact head.

No new permission, role, taxonomy master, external provider, source activation or production deployment is permitted.
