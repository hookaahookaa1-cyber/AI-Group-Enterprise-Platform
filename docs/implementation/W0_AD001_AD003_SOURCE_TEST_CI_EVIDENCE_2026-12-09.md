# W0 AD-001–AD-003 — Source, Test and CI Evidence Reconciliation

**Review date:** 2026-12-09  
**Reviewed main baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Evidence type:** bounded source/test/CI reconciliation; not architecture acceptance or W0 exit  
**Related:** `W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md` §6.23; `OWNER_DIRECTED_ENTERPRISE_CAPABILITY_RECONCILIATION_AND_REWORK_PREVENTION.md` §12; Architecture Master Register AD-001–AD-003.

## 1. Scope and authoritative titles

This slice validates only the source/test evidence already associated with:
- **AD-001 / AD-002:** enterprise structure, operating scope and Foundation records.
- **AD-003:** unified data and scope model.

The detailed architecture titles and requirements remain governed by the Architecture Master Register. Department traceability and repository folder names are not substituted for those requirements.

## 2. Source evidence revalidated on main

| Source | Current blob SHA | Bounded finding |
|---|---|---|
| `src/group_foundation/models.py` | `53c320b574ec7c2ade11b9e1096d334c604982fd` | Typed Group, Company, Business, LegalEntity, Department, Employee, JobRole, PrincipalIdentity, Assignment, ReportingRelationship and hierarchical Group/Company/Business `Scope`. |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | Provider-neutral `RegistryRepository` contract and in-memory reference implementation; in-memory persistence is not a production system of record. |
| `src/group_foundation/sqlite_repository.py` | `5b95badc2d12d7492f082d2ff3977b5e0cc8c5ad` | SQLite reference adapter with schema preparation, relational constraints and hydrated read model; module explicitly says it is not a production database decision. |
| `src/group_foundation/scoped_access.py` | `1e7d4f7e26d07f1a93a80c2fcdec26aa67b4d748` | Group/Company/Business scope validation, assignment/role/grant/identity checks and scoped denial behavior. |
| `src/group_foundation/organization_schema_migrations.py` | `a76c148c5d7552cf529b334a01734cee781fed51` | Versioned organizational hierarchy schema preparation and legacy-baseline validation. |

The source proves a reusable local Foundation model and reference persistence boundary. It does not prove a single physical cross-department database, deployed production persistence, multi-node consistency, independent administrative/failure domains or completed operational recovery.

## 3. Named regression-test inventory

The following test modules were fetched from the reviewed main baseline. Counts are test methods defined in each module, not a claim that every method is exclusive to one architecture ID.

| Test module | Test methods | Relevant evidence |
|---|---:|---|
| `tests/test_foundation.py` | 9 | Foundation records, scope isolation, grant and Owner-approval boundaries. |
| `tests/test_sqlite_persistence.py` | 3 | Persistence/reopen, multi-write rollback and cross-Group parent-link rejection. |
| `tests/test_organization_persistence.py` | 4 | Organization/workforce persistence, baseline-seed rollback, cross-Group assignment rejection and reporting/scope validation. |
| `tests/test_scoped_access_control.py` | 11 | Group/Company/Business access isolation, exact-scope approvals, SQLite grant persistence and denial-failure behavior. |
| `tests/test_foundation_organization_schema_migrations.py` | 8 | Fresh install, legacy adoption, fail-closed schema mismatch/orphan checks and hierarchy constraints. |
| `tests/test_reporting_relationship_schema_migrations.py` | 9 | Relationship uniqueness, self-reporting and orphan constraints, legacy adoption and record/audit rollback. |

**Named methods rechecked:**
- `test_records_grants_approvals_and_audit_survive_reopen`
- `test_failed_multi_write_transaction_rolls_back_everything`
- `test_database_rejects_cross_group_business_parent_link`
- `test_assignment_rejects_company_from_another_group_at_database_layer`
- `test_group_grant_can_cover_child_business_but_not_another_group`
- `test_company_scope_isolated_from_other_company`
- `test_cross_group_business_parent_link_remains_rejected`
- `test_reporting_relationship_record_and_audit_rollback_together`

## 4. Exact-head CI evidence

The following exact PR-head run exercised these source/test paths without changing the listed AD-001–AD-003 source or test files:

- PR #1264 exact head: `a711c272a4396e28ca969bd2c3554c559dd1e54c`.
- [Final Enterprise Batch run #3030](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48420959055): **1,021 tests passed; 0 failures, 0 errors, 0 skipped**.
- The workflow's grouped Foundation persistence/regression step ran **303 tests** and explicitly included all six test modules listed above.
- [Group Foundation Audit Contract Tests run #27](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48420959054): **57 tests passed**. This is W1 contract coverage, not AD-001–AD-003 acceptance evidence.
- [Project Activity Ledger run #8812](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48420959070): SUCCESS.

**Evidence qualification:** the CI run is tied to the exact PR #1264 head, not to the main branch head. The six AD test modules and five source files above were not changed by that PR, and their current-main blob SHAs are recorded in §2. This is useful execution evidence but is not a substitute for a future main-head or AD-specific acceptance run if the governing gate requires one.

## 5. Per-AD disposition

| Architecture | Evidence-backed status | What remains unproven |
|---|---|---|
| AD-001 / AD-002 | **Implemented, Not Fully Verified** at the Foundation entity/organizational-record reference layer. | Complete requirement-by-requirement crosswalk; production composition; production database decision; multi-scope operational use; independent backup/restore and recovery evidence. |
| AD-003 | **Partially Implemented** at the typed scope, relational hierarchy and scoped-authorization layer. | Canonical cross-domain identity/lineage mapping; domain-by-domain read/write integration; complete pagination/snapshot/completeness semantics; W1 authorization, audit and persistence acceptance. |

## 6. Explicit non-claims and next proof

- This slice does not close AD-001, AD-002 or AD-003 as fully accepted architectures.
- It does not establish a single shared physical database or production system of record.
- It does not prove production identity provider, deployment, multi-node consistency, independent failure domains, recovery objectives or operational restore drills.
- It does not close W0, W1, the Group Intelligence gate or any production gate.
- No schema, permission, provider, credential, deployment or production behavior was changed.

**Next:** continue the per-AD validation sequence using the authoritative AD requirements, then map exact tests, exact-head CI and operational evidence for each remaining AD. Keep “implemented”, “partially implemented”, “designed only”, “not evidenced” and “not applicable” distinct; do not infer absence from a bounded search.
