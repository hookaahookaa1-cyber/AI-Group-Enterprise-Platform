# W0 Source Register — Current-Main Addendum (16 December 2026)

**Current main:** `3f7b13344ad4e51128137176c5ce5f26b5a744f8`  
**Parent:** `W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md`  
**Status:** Supplemental reconciliation; does not close W0.

The existing W0 source register currently ends its AD-specific source/test increments at §6.150 (AD-015, 10 December 2026). This addendum links the subsequent current-main baseline review without rewriting historical entries.

## 1. Catalogue and traceability

- Owner-Directed Enterprise Capability Reconciliation: 73 AD rows, AD-001–AD-073.
- Department-to-Architecture Traceability: 73 unique AD IDs across nine department and supplemental cross-functional mappings.
- Base TRACEABILITY_MATRIX: 74 rows, 68 unique TR-BASE IDs; TR-BASE-051..056 each repeated; 60 AD IDs directly referenced, 13 without direct mapping.
- Detailed row-level inventory: `AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

These are structural coverage counts, not implementation completion.

## 2. Source availability

The repository README declares five primary sources in the ChatGPT Project TIA: Master Project Specification, Appendix A, Organizational & Leadership Manual, Implementation Master Blueprint and Architecture Master Register. They were not available as readable Project Files in the 16 December review session. The register's historical source review is preserved, but a fresh primary-source audit requires those files to be restored.

## 3. Current W1 transaction correction

PR #1625 merged as `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. It corrected a PostgreSQL implicit transaction leak caused by trusted session/identity reads in `FoundationApplication._trusted_employee_id()`. The method now owns the read transaction when standalone and joins a caller-owned UoW without taking commit/rollback ownership.

Exact-head PostgreSQL Conformance, Final Enterprise Batch, Project Activity Ledger, DB2-L AST, W1 D05 AST, W1 workload-auth audit and W1 EC-06 Owner Registry checks passed. Post-merge Project Activity Ledger run `49877850760` and W1 D05 census run `49877850889` passed. PR #1623 was closed unmerged as superseded.

This correction does not close W1/#521, does not prove the protected-operation authorization UoW, does not prove production-reachable Foundation composition, and does not establish independent audit recovery. W1 remains OPEN/BLOCKING W2.

## 4. W0 continuation checklist

- [ ] Restore the five primary Project source files to Project Files.
- [ ] Reconcile the six repeated TR-BASE IDs against primary requirements.
- [ ] Give the 13 AD IDs without direct base-matrix references an explicit requirement mapping or justified disposition.
- [ ] Refresh AD-specific code/test/CI evidence for AD-016..073 and revalidate earlier rows after current-main changes.
- [ ] Record exact test names, exact commit SHA, workflow run IDs, post-merge checks, integration callers and production reachability separately.
- [ ] Map each item to accountable department and canonical system of record.
- [ ] Record operational acceptance or explicit NOT PRESENT / NOT APPLICABLE / DEFERRED.
- [ ] Recalculate programme progress only after package weights and evidence maturity are defined.

**Gate status:** W0 ACTIVE / NOT CLOSED; W1 OPEN/BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN/GATED.
