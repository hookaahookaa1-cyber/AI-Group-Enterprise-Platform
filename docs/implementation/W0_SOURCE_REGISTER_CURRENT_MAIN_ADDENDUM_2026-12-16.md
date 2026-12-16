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

---
## Delegated W0 domain decision baselines — 16 December 2026

The following design/policy records have been preserved from the stale 9 December PR branches into canonical main-bound files:

- `W0_D05_D06_READ_COMPLETENESS_DECISION_2026-12-09.md`: explicit COMPLETE / INCOMPLETE / UNKNOWN semantics; keyset pagination/stable ordering; aggregate reads require one consistent snapshot; audit confirmation is part of read completion. D02 accepted with conditions for implementation planning. No page size, cursor schema, API or implementation is selected.
- `TIA_SOURCE_FRESHNESS_AND_OFFER_VALIDITY_DECISION_2026-12-09.md`: preserves distinct timestamps and conservative expired/unspecified/unknown/conflicting/recheck states; no universal TTL or numeric freshness threshold. D02 accepted with conditions for contract/test planning; D03/D05/D06 and Owner-specific open decisions remain.
- `W0_THIRD_PARTY_INVENTORY_DESIGN_REVIEW_2026-12-09.md`: read-only evidence-backed external stock observations only; no ownership, availability, allocation, reservation, sale or dispatch inference.

These are internal design/decision records only. They do not authorize runtime, schema, API, permissions, providers, credentials, external data transfer or production operation. W0 and W1 remain open.

---
## AD-001–AD-015 evidence blob freshness check — 16 December 2026

A current-main recursive Git tree comparison against the 12 per-AD evidence records for AD-001..AD-015 found 91 source/test path references: 81 references still match their recorded blob SHA, 10 references point to changed blobs, and none of the referenced paths are missing. After deduplicating shared path references, the changed set is 9 unique files:

- `src/group_foundation/repository.py`
- `src/group_foundation/sqlite_repository.py`
- `src/group_foundation/scoped_access.py`
- `src/group_foundation/workforce_identity.py`
- `tests/test_trusted_identity.py`
- `src/ai_group_platform/unit_of_work.py`
- `tests/test_platform_backup.py`
- `tests/test_platform_unit_of_work.py`
- `tests/test_approval_workflow.py`

The difference between 10 changed references and 9 unique files is that `tests/test_platform_backup.py` appears in both AD-006 and AD-013.

The PR #1627 exact-head Final Enterprise Batch `49879655575` passed 1,055/1,055 D01–D09/shared enterprise tests; the final one-shot D01–D09 acceptance sub-suite excludes TIA; the overall Final Enterprise Batch includes selected TIA API/schema/contract tests. Project Activity Ledger `49879655661` passed. This does not claim all changed files or all AD-specific modules were individually exercised.

---
## Current repository pointer after PR #1627

Main now points to `b5b718fa776c8091578d7d5e7154f9f3f40d1353`. PR #1627 was documentation-only; the application source tree compared in the AD-001..AD-015 evidence freshness audit remains the same as the `3f7b13344ad4e51128137176c5ce5f26b5a744f8` source baseline.

---
## W1 D02 standalone authorization clarification — 16 December 2026

PR #1625 closed the trusted identity read transaction leak only. The current standalone `check_scope_access_as()` facade still opens its own transaction and opts into STAGED, which is not allowed by D02-W1-EC02-004 because no protected write is included. PR #1629 is the pending correction to require idle connection + default `allow_staged=False` / COMMITTED receipt. Do not claim the standalone authorization boundary is corrected until #1629 passes and merges.

---
## Final W1 D02 standalone authorization status — 16 December 2026

**Current main:** `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`.

PR #1625 fixed the PostgreSQL implicit transaction leak in `_trusted_employee_id()`. PR #1629 then restored the D02 boundary in `check_scope_access_as()`: standalone authorization rejects caller-owned transactions, does not open a facade-owned transaction, and calls `require_scope()` with default `allow_staged=False`, requiring a durable COMMITTED audit receipt. The PostgreSQL regression test makes the staged append method unavailable during standalone authorization and confirms exactly one persisted allowed event.

Exact-head PR #1629 checks on `b0b7b22318d7232630cfe7f748b73cc273a466dc`:
- PostgreSQL Conformance: 519 passed — `49881699151`
- Final Enterprise Batch: 1,055 passed, 0 failures/errors/skips — `49881699559` (1,055 total tests; selected TIA API/schema/contract modules included; the final one-shot D01–D09 sub-suite excludes TIA)
- Project Activity Ledger — `49881699185`
- DB2-L AST Census — `49881699339`
- W1 D05 AST Census — `49881699182`
- W1 Workload Authentication Audit — `49881699278`
- W1 EC-06 Owner Registry — `49881699198`

Post-merge:
- W1 D05 AST Census `49882275792`: SUCCESS
- Project Activity Ledger `49882275641`: SUCCESS

PR #1623 is closed unmerged; #1625 and #1629 are merged. **W1 remains OPEN / BLOCKING W2.** This corrects standalone authorization only; no production protected-operation UoW, production-reachable composition, all 38 injected bindings, 11 D05 UNKNOWN/NOT_PROVABLE rows, durable denial visibility or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

W1 D05 AST/source census v5 records 43 `require_scope` source calls across 37 files, including 38 injected authorizer Protocol calls. The constructor scan found 194 direct-name candidates across 38 classes, but only three source constructor candidates, all inside an uncalled `build_foundation_group_tool_broker` factory; all 38 classes have test/reference constructors, and `FoundationApplication` itself has test/reference construction only. Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. Post-merge W1 D05 census `49882275792` passed.

No production source callsite opts into STAGED. The adapters and tests exist, but there is no proven production protected operation that places both the business write and Foundation audit event in the same caller-owned Workforce UoW. Next W1 work must prove the Group API/worker composition root, bind the injected authorizers and active permission IDs, choose one concrete protected operation, and test committed/staged/denial/lost-ack/rollback/restart/recovery behavior. Do not create a generic callback API or widen STAGED by repository type alone.

---
## TIA candidate-promotion authorization ordering — PR #1631 merged

Current main code commit: `a38e4c97a163139524a197c31ff9355147f3e514`.

PR #1631 moved the `tia.counterparty.create` standalone Foundation authorization check in `TIAApplication.decide_discovery_candidate_as()` before the candidate-promotion write transaction. The candidate status transition, counterparty creation and TIA audit write remain inside the same write UoW. The API test Foundation double now rejects authorization when its SQLite connection is already in a transaction; test fixtures commit manually seeded candidates before a new request.

Exact-head PR #1631 evidence:
- TIA Operational Acceptance: 49 passed — `49884929968`
- Final Enterprise Batch: 1,055 passed — `49884929985`
- PostgreSQL Conformance: 519 passed — `49884930437`
- TIA DB2-L AST: `49884930507`
- W1 D05 AST: `49884930075`
- Project Activity Ledger: `49884930244`
- Post-merge W1 D05 AST: `49885281893`
- Post-merge Activity Ledger: `49885281905`

**Test-scope clarification:** the 1,055-test Final Enterprise Batch includes selected TIA API/schema/contract modules as well as shared Group tests. Its final one-shot D01–D09 acceptance sub-suite explicitly excludes TIA; do not describe the entire batch as excluding all TIA tests. The dedicated TIA Operational Acceptance workflow separately passed 49 tests. This still does not include live provider/market research or supplier contact.

This is an internal authorization-ordering correction, not TIA production activation. W1/#521, DB2-L/#1358 and TIA production/#455 remain open/gated.
