# TIA Schema Migration Adoption Inventory

**Date:** 2026-12-02  
**Scope:** Bounded source inspection of selected TIA commercial repositories and shared TIA agent persistence.  
**Purpose:** Turn the W1 1A migration-adoption gap into concrete component-level work without implying repository-wide completeness.

## 1. Governing migration contract

`docs/architecture/SCHEMA_MIGRATION_AND_RECOVERY_CONTRACT.md` defines the provider-neutral migration contract and the current `SQLiteSchemaMigrationRunner` reference implementation. Each component needs a complete immutable version sequence, checksums, verification queries, safe legacy adoption, rollback and caller-transaction behavior. The contract explicitly says not every Foundation, workforce, TIA or departmental repository has adopted the runner. SQLite is reference/development/test-only; no production database is selected.

## 2. Bounded source inventory

| Component / repository | Current schema behavior observed in source | Existing focused test evidence | Migration adoption status |
|---|---|---|---|
| `SQLiteCounterpartyRepository` — `src/tia/companies/sqlite_repository.py` | Constructor uses inline `CREATE TABLE IF NOT EXISTS tia_counterparties`; table includes natural-key uniqueness on `(business_id, normalized_name, country)`. No `SchemaMigrationRunner` use observed. | `tests/test_tia_counterparties.py` plus application/reporting/end-to-end consumers. No dedicated migration compatibility module identified in this search. | **Not adopted.** Good first bounded baseline candidate: one table, existing unique-key semantics must be preserved. |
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

- The table is a bounded source inspection of the named components, not an exhaustive inventory of every TIA or Group repository in the 781-file repository snapshot.
- “Not adopted” means the inspected constructor/source does not use `SQLiteSchemaMigrationRunner`; it does not mean that the repository has no functional, CRUD, transaction or domain tests.
- Focused tests listed above mostly prove domain behavior. They are not automatically migration-compatibility tests for fresh install, legacy adoption, checksum drift, interrupted upgrade, restart and backup/restore.
- The platform migration runner supports immutable SQL plans, conditional statements, read-only verification/preconditions and declared Python preflight callbacks. A migration must preserve existing schema and business semantics, including unique keys, indexes, JSON/decimal identity, and exact caller-owned transaction behavior.
- Do not introduce a global migration orchestrator, new database, service, provider or deployment decision as part of component adoption.

## 4. Recommended next bounded increment

Start with `SQLiteCounterpartyRepository` as the first simple TIA baseline adoption. It has one existing table and a clearly declared natural-key uniqueness constraint. Before changing code:

1. Capture the exact current and supported legacy table shape, primary key, nullability, unique constraint/index and any triggers/indexes.
2. Trace every constructor/composition callsite and determine whether it is created before or inside caller-owned Unit-of-Work transactions.
3. Add tests for fresh install, repeated construction, exact legacy adoption without row rewrites, malformed/mismatched schema rejection, checksum drift, active caller-transaction behavior and restart/reopen.
4. Preserve `(business_id, normalized_name, country)` uniqueness and all existing CRUD/authorization behavior.
5. Add the complete version-1 baseline to `SchemaMigrationRunnerPort` / SQLite reference runner; do not change production database selection or claim cross-store atomicity.

After this first baseline, separately plan `SQLiteDiscoveryRepository` as a higher-risk increment because its country normalization uses Python NFKC + casefold + whitespace folding and its migration must detect natural-key collisions before creating the new unique index. The `SQLiteModelUsageGuard` and `SQLiteAgentTaskStore` require separate historical plans because they have multiple tables, additive columns and stronger transaction/fencing semantics.

## 5. Next action

Inspect `SQLiteCounterpartyRepository` callsites and current/legacy schema consumers, then implement only its bounded version-1 adoption with exact migration tests. Keep W1 1A partial until the broader repository inventory, adapter conformance and production recovery gates are accepted.
