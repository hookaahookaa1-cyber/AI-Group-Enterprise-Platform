# W0 Source Register — Current-Main Addendum (16 December 2026)

**Current main before W0 traceability batch:** `0f67adafc59de51366c268598ee55d2353cc191f`  
**Parent:** `W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md`  
**Status:** Supplemental reconciliation; does not close W0.

The existing W0 source register currently ends its AD-specific source/test increments at §6.150 (AD-015, 10 December 2026). This addendum links the subsequent current-main baseline review without rewriting historical entries.

## 1. Catalogue and traceability

- Owner-Directed Enterprise Capability Reconciliation: 73 AD rows, AD-001–AD-073.
- Department-to-Architecture Traceability: 73 unique AD IDs across nine department and supplemental cross-functional mappings.
- Corrected TRACEABILITY_MATRIX: 73 rows / 73 unique TR-BASE IDs. Six byte-identical duplicate copies (TR-BASE-051..056) were removed after comparison; five new internal trace keys (TR-BASE-069..073) were derived from Owner-approved AD-037/042/043/044 specifications and the Owner-approved AD-059 risk-indicator scope.
- Direct AD mapping: 66/73. Seven remaining direct gaps (AD-061, AD-062, AD-063, AD-068, AD-070, AD-071, AD-072) have explicit evidence/owner/conditional dispositions in W0 baseline §5.1; detailed requirements are not inferred. AD-049 and AD-059 are mapped by TR-BASE-071 and TR-BASE-073 for bounded scope, but neither has proven operating implementation.
- Detailed row-level inventory: `AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

These are structural coverage counts, not implementation completion.

## 2. Source lineage and current authority

Owner clarification (16 December 2026): the five original project documents were the seed set at project inception. The maintained repository records have since elaborated, decomposed and superseded them for current execution. The seed files are historical lineage, not current delivery prerequisites; they do not need to be restored to Project Files and their absence is not a W0 blocker.

Current successor authorities are mapped in §2 of `AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`: the requirements traceability matrix and TIA WP1–WP5 reconciliations; governance/Owner decision registers and nine department DOS/service contracts; AD-001–AD-073 capability and department traceability; and the current Master Execution Plan, Engine Completion Program, Phase Tracker, Dependency Map and gate-specific reconciliations.

The source-reconciliation/conflict log remains historical lineage and records explicit overrides. W0 must test completeness and consistency across the successor records; any requirement not represented in a successor remains a traceability gap, not a request to reattach the seed files.

## 3. Current W1 transaction and standalone-audit corrections

PR #1625 merged as `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. It corrected a PostgreSQL implicit transaction leak caused by trusted session/identity reads in `FoundationApplication._trusted_employee_id()`, owning/closing that read transaction when standalone and joining a caller-owned UoW without taking commit/rollback ownership.

PR #1629 merged as `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. It removed the facade-owned transaction and staged-receipt opt-in from standalone `check_scope_access_as()`, restoring the D02 requirement for a durable COMMITTED audit receipt. Exact-head checks on #1629 head `b0b7b22318d7232630cfe7f748b73cc273a466dc`: PostgreSQL 519 (`49881699151`); Final Enterprise Batch 1,055 passed, 0 failures/errors/skips (`49881699559`; selected TIA API/schema/contract modules included; the final one-shot D01–D09 acceptance sub-suite excludes TIA); Activity Ledger (`49881699185`); DB2-L AST (`49881699339`); W1 D05 AST (`49881699182`); Workload Auth (`49881699278`); EC-06 (`49881699198`). Post-merge W1 D05 census `49882275792` and Activity Ledger `49882275641` passed. PR #1623 was closed unmerged as superseded.

This corrects the standalone authorization path only. It does not close W1/#521, prove a production protected-operation authorization UoW, prove production-reachable Foundation composition, close all 38 injected authorizer bindings or 11 D05 UNKNOWN/NOT_PROVABLE rows, establish durable denial visibility, or prove independent audit recovery. W1 remains OPEN/BLOCKING W2.

## 4. W0 continuation checklist

- [x] Treat the five original project documents as historical seed lineage; current repository successor records govern execution (Owner clarification, 16 Dec 2026).
- [x] Audit TR-BASE-051..056: all six duplicate pairs were byte-identical; one canonical row retained per key.
- [x] Add TR-BASE-069..072 from four Owner-approved canonical specifications (AD-037/042/043/044) and TR-BASE-073 from the Owner-approved AD-059 scope.
- [x] Explicitly disposition the seven remaining direct-AD gaps without inventing requirement wording; keep them open for source-backed elaboration.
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

The PR #1627 exact-head Final Enterprise Batch `49879655575` passed 1,055/1,055 overall Final Enterprise Batch tests; selected TIA API/schema/contract modules are included, while the final one-shot D01–D09 acceptance sub-suite excludes TIA. Project Activity Ledger `49879655661` passed. This does not claim all changed files or all AD-specific modules were individually exercised.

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
- Final Enterprise Batch: 1,055 passed, 0 failures/errors/skips — `49881699559` (D01–D09/shared; TIA tests excluded)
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


## 5. Repository checkpoint after documentation synchronization

Latest repository main: `ffd75714caa809c690f76771c40aba3763b37d18`. Latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1634 (`ffd7571`) is documentation-only.

W0 remains ACTIVE / NOT CLOSED. The source-specification crosswalk, duplicate TR-BASE dispositions, 13 unmapped AD dispositions, and per-AD source/test/CI/operational refresh remain outstanding. W1 remains OPEN/BLOCKING W2; DB2-L #1358 remains OPEN; TIA production #455 remains OPEN/GATED.


---
## 6. PR #1634 current-main authority checkpoint — 16 December 2026

PR #1634 merged as `ffd75714caa809c690f76771c40aba3763b37d18`. Exact-head Enterprise Batch and Project Activity Ledger checks passed. No post-merge `push` workflow runs were returned for the merge SHA. The README, source-reconciliation log and W0 baseline now consistently classify the five original project documents as inception seed lineage superseded by maintained successor records; restoration is not required.

W0 remains ACTIVE / NOT CLOSED and is limited to successor-record traceability/evidence gaps: duplicate TR-BASE keys, 13 AD IDs without direct base-matrix mapping, stale per-AD source/test/CI evidence, owner/system-of-record mapping and operational acceptance dispositions. W1 remains OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED.


---
## 7. W0 traceability integrity checkpoint — 16 December 2026

Base main before this batch: `0f67adafc59de51366c268598ee55d2353cc191f`. Corrected matrix: 73 rows / 73 unique keys; direct AD mapping 66/73. The six exact duplicate copies were removed after text comparison; five source-grounded mappings were added; seven remaining architecture-only gaps are explicitly dispositioned in the W0 baseline register §5.1. AD-049 and AD-059 are mapped for bounded scope but remain unevidenced operationally. W0 remains ACTIVE / NOT CLOSED pending source-backed elaboration and the full code/test/CI/integration/operations evidence crosswalk.


---
## 8. Post-PR #1636 current-main checkpoint — 16 December 2026

Current repository `main`: `0c997ec2d0dedf072cafd9abe89c3150f69bdccb`. PR #1636 exact-head Enterprise Batch and Project Activity Ledger checks passed; no post-merge `push` runs were returned. The matrix now has 73 rows / 73 unique keys, no duplicates, 66/73 direct AD mappings and seven explicit source-backed requirement-elaboration gaps: AD-061, AD-062, AD-063, AD-068, AD-070, AD-071 and AD-072. TR-BASE-073 maps only the Owner-approved AD-059 risk-indicator/evidence/escalation scope; no production screening or investigation is implied. W0 remains ACTIVE / NOT CLOSED.


---
## 9. AD-061–072 source/test evidence refresh — 16 December 2026

Current main before this batch: `922571cee68457f29c30a75c0e8de55cb8ca2c95`. W0 source register §6.151 records bounded source/test evidence for the seven remaining direct AD gaps. Partial D05 legal, D08 marketing-rights, D03 research-provenance, D07 business-case and TIA RFQ/offer workflows are not full AD-061/062/063/068/072 implementations. Bounded inspection found no dedicated AD-070 franchise or AD-071 institutional-relations service/test lifecycle. No new TR-BASE row was invented. W0 remains ACTIVE / NOT CLOSED.


---
## 10. W0 Owner decision gap register — 16 December 2026

Current main before this batch: `fa63f6def654f442325e26879084fde331215b19`. The seven unresolved direct AD scopes are consolidated in [W0 Owner Decision Gap Register](W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md). This is a decision brief, not an approved architecture decision; no requirements or N/A dispositions are inferred. W0 remains ACTIVE / NOT CLOSED.


---
## 11. Post-PR #1639 governance checkpoint — 16 December 2026

Current main before this batch: `8d8b962e9186efac065f252f43c7f619c7731d3f`. The Owner Decision Gap Register records a bounded check of DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD; no explicit AD-061/062/063/068/070/071/072 decision reference was found. Broader decisions may still apply and require Owner confirmation. No requirements or architecture decisions are inferred. W0 remains ACTIVE / NOT CLOSED.


---
## 12. Post-PR #1640 exact-main checkpoint — 16 December 2026

Current repository `main`: `276e1954825ce88e833a9257157b9e76d36b58df`. Exact-head Enterprise Batch and Project Activity Ledger checks for PR #1640 passed; post-merge Activity Ledger `49894846710` passed; no post-merge Enterprise Batch run was returned. The seven direct AD gaps remain open for explicit Owner disposition. W0 ACTIVE / NOT CLOSED; no new architecture or requirement scope is inferred.
