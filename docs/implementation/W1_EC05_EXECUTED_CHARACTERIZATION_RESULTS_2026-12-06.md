# W1 EC-05 — Executed Characterization Results

**Date:** 2026-12-06  
**Reconciled documentation baseline:** `main` at `354aca58f1359c6abf035a3c97945109657fbdfe`  
**Status:** Executed reference-test characterization; not D02 contract acceptance, not AD-040 assurance, not W1 exit, and not production-readiness evidence.

## 1. Purpose

Record exact-head CI evidence for the focused EC-05 tests added in PRs #967 and #968. These tests characterize bounded SQLite/reference-store behavior. They do not establish external production object-store behavior, independent durability, cross-store atomicity, production recovery, retention, backup/restore, or complete audit-history enumeration.

## 2. PR #967 — receipt cleanup, orphan bound, SQLite integrity rollback

- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/967
- Tested head: `d6c0c197a67690e6a8516cdb847d9801545f7755`
- Merge commit: `707dd528e6b84854badb54dc027d35356b004bee`
- Enterprise Batch Acceptance Tests: run [47676437047](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47676437047) — SUCCESS
- Project Activity Ledger: run 47676437240 — SUCCESS

Tests added in `tests/test_evidence_registry.py`:

1. `test_receipt_mismatch_cleanup_failure_is_characterized` — records that a content-store receipt mismatch followed by cleanup failure surfaces the cleanup exception, leaves no metadata/audit registration, and leaves one content object for investigation. Characterization only; it does not approve exception precedence.
2. `test_integrity_status_and_audit_roll_back_together_on_sqlite_append_failure` — injects failure appending `evidence.integrity_check`; asserts SQLite status and audit rollback and verifies persisted status after repository reopen.
3. `test_orphan_discovery_default_limit_is_bounded_without_cursor` — confirms the reference implementation returns 100 objects at the default limit and 101 when explicitly asked for 200; this is not complete/cursor-based inventory.

The workflow ran against the exact PR head above. Passing SQLite/reference fixtures does not prove external provider behavior or independent failure-domain durability.

## 3. PR #968 — registration audit-append failure compensation

- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/968
- Tested head: `88e67a45450cd719a902b1baeb2f6e373a0e7846`
- Merge commit: `30bb6cb1728870c6eec85f4d61fced3c3067ab34`
- Enterprise Batch Acceptance Tests: run [47676598719](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/47676598719) — SUCCESS
- Project Activity Ledger: run 47676598650 — SUCCESS

Test added in `tests/test_evidence_registry.py`:

- `test_register_audit_append_failure_rolls_back_metadata_and_compensates_content` — injects failure on `evidence.register` audit append, asserts metadata/audit rollback, content compensation, and persisted absence after reopening SQLite.

The content store is an in-memory reference fixture; the repository is SQLite. This test does not prove production object-store cleanup, independent durability, or a durable PREPARED/UNKNOWN protocol.

## 4. Consolidated interpretation

The executed tests provide bounded evidence for the following reference behaviors:

- receipt-mismatch cleanup failure and scoped orphan visibility;
- bounded orphan discovery behavior;
- SQLite rollback of integrity metadata and its corresponding audit append;
- SQLite rollback and content compensation when registration audit append fails.

They do **not** close the EC-05 authorization, operation-identity, acknowledgement, history-completeness, or production durability blockers.

## 5. Remaining blockers — unchanged

1. Exact Group/Company/Business authorization for registration, metadata read and integrity verification remains undefined/unenforced at the inspected facade boundary. Uploader/Owner behavior is not an accepted substitute for exact-scope authorization.
2. D02 EC-05 source/call-site reconciliation and the proposed permission model remain DRAFT / NOT ACCEPTED. No permission names or grants are approved by these tests.
3. Registration still spans content-store and metadata/audit commit boundaries. Compensation is best-effort; production intent, typed acknowledgement, same-identity status resolution and UNKNOWN handling are not proven.
4. Audit-history API still lacks snapshot/high-water/count/cursor/terminal completeness proof.
5. D01 operational UNKNOWN/orphan handling, D04 records/provenance advice, Architecture/Security closure and AD-040 independent assurance remain required.
6. Shared Foundation production gates under issue #521 remain open. No production provider, retention, backup/restore, independent recovery store, or deployment decision is made here.

## 6. Relationship to the facade source reconciliation

The registration/storage tests above are not the facade-level exact-scope authorization tests listed in `W1_EC05_READ_VERIFY_HISTORY_SOURCE_RECONCILIATION_2026-12-06.md`. Metadata read, integrity-verification authorization, audit-history access and access-audit append failure remain unexecuted/contract-gated. The updated source reconciliation records this distinction explicitly.

## 7. Explicit non-claims

- No D02 technical contract acceptance.
- No AD-040 independent assurance acceptance.
- No W1 exit or W2 start authorization.
- No production readiness, launch or TIA production integration acceptance.
- No new permission, schema, API, provider, credential, retention, deployment or runtime behavior authorization.
