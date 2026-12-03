# TIA Schema Migration Adoption Inventory

**Date:** 2026-12-03  
**Current main revalidation:** `3b8e6e004b1d511397c71993dd5ef79d705aec8b`  
**Scope:** Bounded source inspection of selected TIA commercial repositories and shared TIA agent persistence.  
**Purpose:** Turn the W1 1A migration-adoption gap into concrete component-level work without implying repository-wide completeness.

## 1. Governing migration contract

`docs/architecture/SCHEMA_MIGRATION_AND_RECOVERY_CONTRACT.md` defines the provider-neutral migration contract and the current `SQLiteSchemaMigrationRunner` reference implementation. Each component needs a complete immutable version sequence, checksums, verification queries, safe legacy adoption, rollback and caller-transaction behavior. The contract explicitly says not every Foundation, workforce, TIA or departmental repository has adopted the runner. SQLite is reference/development/test-only; no production database is selected.

## 2. Bounded source inventory

| Component / repository | Current schema behavior observed in source | Existing focused test evidence | Migration adoption status |
|---|---|---|---|
| `SQLiteCounterpartyRepository` — `src/tia/companies/sqlite_repository.py` | Uses checksummed `tia.counterparties` migration v1 through the shared SQLite schema migration runner. Matching legacy schema is adopted without row rewrite; caller-owned transactions use read-only verification and do not trigger first-time migration. Verification covers exact columns/defaults/hidden fields, primary/unique index inventory and collation, absence of unexpected indexes/triggers/FKs, JSON payload shape and indexed-field agreement. | `tests/test_tia_counterparty_repository_migrations.py` plus `tests/test_tia_counterparties.py`; dedicated workflow step runs both. Covers fresh/repeated construction, legacy adoption/preservation, mismatch, checksum drift, caller transaction, invalid JSON/payload, unexpected index/trigger and post-adoption drift. | **Adopted — PR #801 merged** (`0e728569359279a1685e715b32d3441da48a9d3a`). SQLite reference only; not a production database migration. |
| `SQLiteVerificationRepository` — `src/tia/verification/sqlite_repository.py` | Inline baseline creation of `tia_verification_checks`; no versioned runner observed. | `tests/test_tia_verification.py` and application/reporting acceptance consumers. | **Not adopted.** |
| `SQLiteTIAEvidenceRepository` — `src/tia/evidence/sqlite_repository.py` | Inline creation of `tia_source_evidence` and `tia_claim_assessments`; no versioned runner observed. | `tests/test_tia_evidence.py` and verification/risk/reporting consumers. | **Not adopted.** Two-table component boundary needs owner review. |
| `SQLiteTIAReportRepository` — `src/tia/reporting/sqlite_repository.py` | Inline baseline creation of `tia_reports`; no versioned runner observed. | `tests/test_tia_reporting.py` and report-acceptance consumers. | **Not adopted.** |
| `SQLiteCommercialAnalysisRepository` — `src/tia/analysis/repository.py` | Inline baseline creation of `tia_commercial_analyses`; no versioned runner observed. | `tests/test_tia_commercial_analysis_records.py`, reporting and end-to-end consumers. | **Not adopted.** |
| `SQLiteOfferRepository` — `src/tia/offers/sqlite_repository.py` | Inline baseline creation of `tia_supplier_offers`, including unique `(business_id, request_id, counterparty_id, source_reference)`; no versioned runner observed. | `tests/test_tia_offer_intake.py` and risk/reporting consumers. | **Not adopted.** Natural-key/index shape must be preserved exactly. |
| `SQLiteRFQRepository` — `src/tia/outreach/sqlite_repository.py` | Inline baseline creation of `tia_rfq_drafts`; no versioned runner observed. | `tests/test_tia_rfq_drafting.py` and report/acceptance consumers. | **Not adopted.** |
| `SQLiteRiskReviewRepository` — `src/tia/analysis/risk_repository.py` | Inline baseline creation of `tia_offer_risk_reviews`; no versioned runner observed. | `tests/test_tia_risk_review.py` and analysis/reporting consumers. | **Not adopted.** |
| `SQLiteDiscoveryRepository` — `src/tia/discovery/sqlite_repository.py` | Inline table creation plus additive `normalized_country` column, Python backfill using NFKC/casefold/whitespace normalization, and a unique index on `(business_id, request_id, normalized_name, normalized_country)`. Existing collisions fail closed. | `tests/test_tia_discovery.py` explicitly covers legacy-column adoption, preservation of original country text and normalization-collision rejection. | **Not adopted; higher-complexity migration.** Requires preserving the Python normalization contract and collision preflight; do not replace with SQLite `LOWER/TRIM` or alias guessing. |
| `SQLiteModelUsageGuard` — `src/tia/agents/model_usage_governance.py` | Constructor rejects active transactions, creates four related tables, applies several additive column migrations, creates indexes and commits its idle-connection initialization. | `tests/test_tia_model_usage_governance.py` covers quota behavior, reopen persistence and concurrency; no dedicated migration compatibility suite was identified. | **Not adopted.** High-risk multi-table reservation/audit boundary; defer until full historical schema and commit ownership plan is documented. |
| `SQLiteAgentTaskStore` — `src/tia/agents/task_store.py` | Existing guarded constructor includes additive `fencing_generation` column evolution; it is part of the W1 transaction-ownership review. | `tests/test_tia_agent_task_store.py` and TIA agent runtime suites. | **Not adopted as a versioned migration plan in this inspection.** Keep task lease/fencing semantics and current transaction guard intact. |

## 3. What the inventory does and does not prove

- The table is a bounded source inspection of the named components, not an exhaustive inventory of every TIA or Group repository in the current repository snapshot. The Counterparty adoption is one bounded component result, not repository-wide migration completeness.
- “Not adopted” means the inspected constructor/source does not use `SQLiteSchemaMigrationRunner`; it does not mean that the repository has no functional, CRUD, transaction or domain tests.
- Focused tests listed above mostly prove domain behavior. They are not automatically migration-compatibility tests for fresh install, legacy adoption, checksum drift, interrupted upgrade, restart and backup/restore.
- The platform migration runner supports immutable SQL plans, conditional statements, read-only verification/preconditions and declared Python preflight callbacks. A migration must preserve existing schema and business semantics, including unique keys, indexes, JSON/decimal identity, and exact caller-owned transaction behavior.
- Do not introduce a global migration orchestrator, new database, service, provider or deployment decision as part of component adoption.

## 4. Recommended next bounded increment

Counterparty is now the first bounded TIA baseline adoption. PR #801 adds the checksummed v1 migration and exact compatibility tests. The next component is not automatically selected; each repository requires its own schema/history/callsite/transaction review before any change. In particular, do not begin Discovery migration before Group W7 acceptance.

1. For each future component, capture the exact current and supported legacy table shape, primary key, nullability, unique constraints/indexes, triggers and foreign keys.
2. Trace every constructor/composition callsite and determine whether it is created before or inside caller-owned Unit-of-Work transactions.
3. Add fresh-install, repeated-construction, legacy-preservation, malformed/mismatched schema, checksum drift, caller-transaction, restart/reopen and failure-recovery tests.
4. Preserve existing natural-key, JSON/decimal identity, authorization and business semantics; do not substitute approximate normalization.
5. Use the existing `SchemaMigrationRunnerPort` / SQLite reference runner; do not change production database selection or claim cross-store atomicity.

**Deferred / not authorized as next increments:** `SQLiteDiscoveryRepository` remains a higher-risk migration because country normalization uses Python NFKC + casefold + whitespace folding and the migration must detect natural-key collisions before creating the unique index. PR #744 remains deferred until Group W7 acceptance; do not migrate Discovery before that gate. `SQLiteModelUsageGuard` and `SQLiteAgentTaskStore` require separate historical plans because they have multiple tables, additive columns and stronger transaction/fencing semantics.

## 5. Next action

Keep W1 1A **Partial**. No further TIA schema migration is selected by this inventory. Reassess Discovery only after Group W7 acceptance and a separate source/callsite/legacy-data review; treat ModelUsageGuard, AgentTaskStore and all other repositories as distinct future decisions. This document does not select a production database or establish production recovery.


## 6. Counterparty migration adoption evidence — PR #801 (2026-12-03)

- PR #801 merged as `0e728569359279a1685e715b32d3441da48a9d3a`; exact tested head `59c703e5b4656905b1494dc8901086800d4be0f2`.
- The focused `tests.test_tia_counterparty_repository_migrations` and `tests.test_tia_counterparties` workflow step passed on the exact head.
- Final Enterprise Batch run [47055894752](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055894752) passed on the exact head. Branch-push and pull-request Activity Ledger runs [47055888989](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055888989) and [47055894717](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47055894717) succeeded; post-merge main push run [47056084725](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47056084725) succeeded.
- PR #742 was closed as superseded; its earlier failed test expectation remains in history. The refreshed implementation expects the migration runner's read-only `SchemaMigrationNotApplied` result for an unapplied schema inside a caller transaction.
- Adoption verifies exact schema inventory and record structure and preserves matching legacy rows. It remains SQLite reference/development/test evidence only; no production database or deployment is selected.
