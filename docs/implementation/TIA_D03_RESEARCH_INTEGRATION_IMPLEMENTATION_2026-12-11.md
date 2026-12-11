# TIA–D03 Research Integration — TIA-side implementation slice

**Date:** 2026-12-11  
**Authority:** Owner-approved TIA integration direction and delegated TIA Technical & Programming Lead remit  
**Implementation status:** TIA-side contract and local-link reference implementation added; D03 runtime integration NOT connected.

## Delivered

- `src/tia/research_integration/contracts.py`: explicit read outcomes (`COMPLETE`, `INCOMPLETE`, `DENIED`, `NOT_FOUND`, `UNKNOWN`), D03 evidence status vocabulary, source-coverage query, approved-source metadata envelope, and completeness-sensitive page contract.
- `src/tia/research_integration/ports.py`: provider-neutral `D03ResearchReadPort` requiring trusted context, exact scope, purpose and bounded pagination. Its documentation prohibits repository/SQL access as an integration boundary.
- `src/tia/research_integration/link_repository.py`: TIA-owned SQLite reference table for exactly one immutable TIA request version ↔ one immutable D03 project version in the same Group/Company/Business scope. Unique constraints prevent silent rebinding and project-version reuse; exact retries are idempotent.
- `tests/test_tia_d03_research_integration_contracts.py`: deterministic tests for complete-page proof, empty-but-incomplete results, denied-data leakage, approved-source status, coverage query validation, idempotency, immutable binding, version supersession and scope isolation.

## Design dispositions applied

1. D03 remains the sole system of record for research sources, projects, evidence, findings and reports.
2. TIA stores only the D03 project reference/version and TIA commercial linkage; it does not copy D03 source/evidence objects.
3. The first slice is one-to-one per immutable version pair and exact Group/Company/Business scope. A superseding request version requires a new explicit link.
4. A page is not `COMPLETE` without a pinned snapshot, deterministic ordering, terminal-page proof and no continuation cursor. Empty results do not imply completeness.
5. Only D03 `APPROVED` source metadata is consumable. Coverage remains D03-governed; absent/ambiguous coverage is not inferred.
6. Research geography remains separate from legal activity jurisdiction; the Egypt-default context is unchanged.

## Deliberately not implemented

Current D03 `ResearchIntelligenceApplicationService` has no governed read/list methods for source, project, evidence or finding records (only `read_report`). Therefore no live D03 adapter is composed in this slice. The new port is an interface contract, not a claim that D03 currently implements it. No D03 repository access, D03 schema/service/auth/audit change, permission expansion, Group-scope access, provider activation, external transfer, outreach, Telegram or production deployment is included.

The actual D03 read surface must be implemented by the D03 application boundary before TIA can connect a live adapter. This is an implementation dependency, not a reason to defer the TIA-owned contract, link storage and tests.

## Validation

The PR's CI must run the new focused test file and the existing TIA/enterprise acceptance workflows. No local test execution is claimed by this document. CI results will be recorded against the exact PR head after GitHub reports them.

## Phase boundary

W0 remains ACTIVE / NOT CLOSED. W1 / #521 remains OPEN / BLOCKING W2. This package does not close either gate or authorize production integration.
