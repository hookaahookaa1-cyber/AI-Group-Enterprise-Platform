# W1 1A — Backup and Restore Production-Acceptance Review

**Status:** Assistant source-backed review draft; documentation only  
**Review date:** 2026-12-03
**Revalidation snapshot:** `main` at `12224c7a1db7f45a4519b02f25bd7632a1f3ace8` (2026-12-03)  
**Scope:** `SQLiteBackupManager`, its current runtime backup/restore regression, and the provider-neutral schema migration recovery contract.  
**Not an approval:** This review is not an Architecture/Security/Operations decision, a production DR certification, or Owner acceptance.

## 1. Executive finding

The current implementation provides useful local SQLite reference behavior: it creates a database backup through SQLite's backup API, checks SQLite integrity, computes a SHA-256 digest, publishes a local file without overwriting an existing destination, verifies a supplied digest, and restores to a new destination before checking the restored database.

The current runtime regression demonstrates that one file-backed PlatformRuntime can be backed up, verified, restored, reopened and queried while retaining selected acknowledged outbox, processed inbox, handler-record and worker-heartbeat state.

This is **not** evidence of production backup durability or disaster recovery. The source explicitly states that encryption and remote retention are not provided. The code and test do not establish independent custody, immutable/offline retention, multi-store consistency, measured recovery objectives, or a production restore drill.

## 2. Source-backed implementation observations

### 2.1 Backup creation

`src/ai_group_platform/backup.py`:

- Rejects backup when the source connection has an active transaction.
- Creates a temporary file in the destination directory and uses `source.backup(target)`.
- Runs `PRAGMA integrity_check` on the target and rejects any result other than `ok`.
- Closes the target, applies mode `0600`, calls `fsync` on the temporary file, computes SHA-256 and size, then publishes with a no-overwrite hard link.
- Rejects an existing destination and fails closed if atomic no-overwrite publication via `os.link` is unavailable.
- The class docstring explicitly says encryption and remote retention are not provided.

### 2.2 Verification and restore

- `verify_backup` rejects missing files and symlinks, computes SHA-256, optionally compares an expected digest, opens the database read-only, and runs SQLite integrity check.
- `restore_backup` first verifies the source against the required expected SHA-256, then opens the source read-only, copies it through SQLite's backup API into a new temporary destination, checks target integrity, closes handles, applies mode `0600`, fsyncs the temporary file, computes a new manifest and publishes without overwriting.
- The restore path creates a new destination; it does not overwrite an existing target.

### 2.3 Existing test evidence

`tests/test_platform_runtime.py::test_file_backed_runtime_survives_backup_restore_and_reopen` exercises one end-to-end local scenario:

1. Create a file-backed SQLite database and a PlatformRuntime.
2. Publish and process one event; confirm one acknowledgement.
3. Create a local backup and close the original database.
4. Verify the backup against the returned SHA-256.
5. Restore to a new local path and check integrity result `ok`.
6. Reopen a PlatformRuntime and assert the event remains acknowledged, the inbox marker exists, the handler record count is one, health is ready, and the worker heartbeat count is retained.

This is valuable reference evidence for selected state continuity. It is one test scenario, not a complete crash/recovery or production DR acceptance suite.

### 2.4 Migration/recovery contract boundary

`docs/architecture/SCHEMA_MIGRATION_AND_RECOVERY_CONTRACT.md` explicitly leaves backup retention, encryption, restore-point objectives, production disaster recovery, production multi-process semantics and cross-database migration orchestration outside the current SQLite migration runner.

The Cross-Store Persistence Register §25 also classifies backup/restore evidence as partial and specifically leaves encrypted remote backup, independent retention, immutable/offline copy, measured RTO/RPO, restore drill and production DR acceptance open.

## 3. Gaps not established by current evidence

The following are review questions or missing evidence, not assertions that the current local implementation is defective:

1. **Backup snapshot scope:** define the authoritative consistency boundary when runtime state spans multiple SQLite files, external evidence content objects, identity/credential state, witness state or other independently committed stores. A consistent snapshot of one SQLite connection does not prove a consistent Group-wide recovery point.
2. **Manifest trust and custody:** define where the expected digest/manifest is stored independently from the backup, who can alter it, how it is authenticated, and how manifest loss or compromise is handled. A checksum detects mismatch against a trusted expected value; it does not itself authenticate the backup's origin.
3. **Encryption and key lifecycle:** define encryption at rest/in transit, key custody, rotation, revocation, recovery access and separation of duties. Current code explicitly does not encrypt.
4. **Independent retention:** define remote and/or immutable/offline copies, retention schedules, deletion protection, legal hold, geographic/failure-domain separation, and proof that backup administrators cannot silently alter both data and verification material.
5. **Crash durability:** review the required filesystem/platform semantics for temporary-file fsync and final directory-entry durability after publication. Current code fsyncs the temporary file; this review does not establish a portable power-loss durability guarantee for the published directory entry.
6. **Source stability during restore:** define whether backup artifacts are immutable while verification and restore are running, and whether the exact bytes copied are cryptographically bound to the digest that was verified. The current flow verifies then reopens the path for copying; no adversarial concurrent replacement test is present in the reviewed test.
7. **Failure/cancellation cleanup:** add deterministic tests for failures at each stage (SQLite backup, integrity check, chmod, fsync, digest, publication, restore copy and close), including cancellation-like exceptions, and verify temporary-file/connection cleanup and preservation of the primary exception.
8. **Restore validation:** specify application-level post-restore invariants for every included store, migration version/history, audit sequence/high-water marks, outbox/inbox relationships, credentials/replay state, evidence metadata/content references and worker leases. SQLite integrity `ok` alone does not establish these invariants.
9. **Recovery objectives and exercises:** Owner-approved RPO/RTO, retention and restore-point selection are absent. A measured restore drill must record elapsed time, recovered scope, missing/duplicate effects, integrity/proof checks and independent reviewer sign-off.
10. **Operational runbook:** define backup scheduling, monitoring/failure alerts, stale-backup detection, restore authorization, clean-room recovery, credential/key restoration order, incident escalation, evidence preservation and post-restore reconciliation.

## 4. Minimum future conformance scenarios

Before production acceptance, Architecture/Security/Operations should define and approve tests for:

- Backup while writes are active, proving the documented snapshot boundary and consistency expectations.
- Corrupt/truncated/tampered backup and incorrect or unavailable expected manifest.
- Existing destination, symlink and unsafe path handling.
- Injected failure and cancellation at each backup/restore stage, including cleanup behavior.
- Backup artifact replacement between verification and restore, or an explicit immutable-artifact mechanism preventing it.
- Restore of every authoritative store and content object within a declared recovery set.
- Recovery of outbox/inbox, task leases/fencing, credential replay/revocation and audit/witness high-water state without loss, duplicate execution or rollback.
- Restore from independent retained copies when the primary account, region, identity plane or operator credentials are unavailable.
- Measured RPO/RTO and an independently witnessed restore drill.
- Reconciliation after restore where independently committed stores have different recovery points.

## 5. Decisions required before implementation or provider selection

- What is the authoritative recovery set and consistency model across stores?
- Which recovery-point and recovery-time objectives, retention periods and legal-hold rules does the Owner require?
- What failure domains must be independent (provider, account/organization, region, identity plane, key custody and privileged administrators)?
- What encryption and manifest-authentication/key-custody contract is required?
- Who may create, inspect, restore, approve and independently verify a backup?
- What is the approved clean-room restore and post-restore reconciliation procedure?

Do not choose a cloud storage provider, backup vendor, KMS/HSM or numeric threshold in this review.

## 6. Disposition

- Local SQLite backup/verify/restore behavior: **demonstrated for the named reference path and test scenario**.
- Production encrypted/remote/independent backup: **not established**.
- Cross-store consistent recovery: **not established**.
- Measured RPO/RTO, retention and production restore drill: **not established**.
- W1 1A and Issue #521: **remain open**.
- SQLite remains reference/development/test-only.
- No production activation, provider selection, schema change, runtime API change or credential/key change is proposed.

This review should be reconciled with W1 PRs #753 and #756 and the canonical Cross-Store Persistence Register before any further runtime change.

## 7. Revalidation and review disposition — 2026-12-03

Re-read the current-main backup implementation, tests and recovery contract before refreshing this review:

- `src/ai_group_platform/backup.py` still provides a local SQLite reference adapter: SQLite backup API, integrity check, SHA-256 manifest, temporary file, mode `0600`, file fsync and no-overwrite hard-link publication. It explicitly provides neither encryption nor remote retention.
- `tests/test_platform_backup.py` covers local round-trip, checksum mismatch, no-overwrite behavior, active source transaction rejection and corrupt-file rejection. `tests/test_platform_runtime.py::test_file_backed_runtime_survives_backup_restore_and_reopen` covers one file-backed runtime round-trip with selected outbox/inbox/handler/heartbeat continuity.
- `restore_backup` verifies the source path and then reopens that path for copying. The review's verify-then-reopen race remains a design/test question unless immutable artifact custody or an equivalent exact-byte binding is established.
- The current recovery/migration contract continues to exclude production backup retention, encryption, RPO/RTO, multi-store orchestration and disaster-recovery certification.

**Disposition remains unchanged:** local SQLite backup/verify/restore behavior is demonstrated for the named reference scenarios only. Production encrypted/remote/independent backup, trusted manifest custody, multi-store consistency, portable directory-entry durability, clean-room restore, measured RPO/RTO and an independently reviewed production restore drill are not established. The TOCTOU and filesystem durability items are acceptance questions, not claims that the current local helper is defective. This review is not independent assurance, formal Architecture/Security/Operations approval, or Owner acceptance. W1 1A and Issue #521 remain open; no provider, retention policy, encryption/key custody, runtime or deployment change is proposed.

## 8. Exact-byte restore snapshot implementation evidence — 2026-12-08

PR #1075 adds a bounded correction for the verify-then-reopen race identified in §3.6:

- Restore opens the source once and stages its bytes into a private temporary snapshot.
- The staged snapshot's SHA-256 is compared with the required expected digest, and SQLite integrity is checked against that same staged snapshot.
- The restore copy reads only the staged snapshot; replacing the original path after staging does not change the bytes restored.
- The regression test replaces the original path after `_create_verified_snapshot` has completed, asserts that the replacement is present at the original path, and asserts that the restored destination contains the original verified value.
- Exact code head `f709ccf8e91f60120f5b13cca8ad0b8dc633b0c2`; explicit focused CI coverage was added in workflow head `e0eb300e99ef94ca6b6a419b22f801c77d8c1e9a`.
- The explicit `tests.test_platform_backup` step passed **7 tests**. Final Enterprise Batch run `47995526913` also passed **1,007 tests, 0 failures, 0 errors, 0 skipped**; Append Event runs `47995526852` and `47995518943` succeeded.

This closes the specific local reference-path verify/reopen race for the tested implementation. It does not close the remaining §3 gaps: source artifact custody against privileged tampering, trusted manifest custody, encryption/key lifecycle, independent retention/failure domains, multi-store recovery, directory-entry power-loss durability, measured RPO/RTO, restore authorization, clean-room recovery or independent production restore drills. W1 1A and Issue #521 remain OPEN; SQLite remains reference/development/test-only.
