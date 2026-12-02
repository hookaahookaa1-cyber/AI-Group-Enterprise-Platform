# W1 1A — Persistence and Transaction Acceptance Evidence Matrix

**Date:** 2026-12-02  
**Scope:** W1 work package 1A under Issue #521.  
**Status:** Partial reference evidence assembled; acceptance gate remains OPEN.  
**Repository:** hookaahookaa1-cyber/AI-Group-Enterprise-Platform

## 1. Acceptance boundary

Master Execution Plan §1A requires provider-neutral repository and Unit-of-Work behavior covering atomic writes, optimistic concurrency, idempotency, migrations, connection lifecycle and recovery; per-store reconciliation of schema initialization and operation transactions; conformance tests for SQLite and future approved adapters; and migration versioning, backup/restore, retention, export and disaster recovery. Its acceptance requires atomicity/rollback, concurrency/CAS, migration compatibility, backup/restore and restart evidence. Cross-store atomicity may only be claimed when a real shared transaction or explicit protocol proves it.

This matrix distinguishes **implemented/reference evidence** from **accepted production capability**. SQLite remains reference/development/test-only.

## 2. Requirement-to-evidence matrix

| Requirement | Current source/implementation evidence | Test / CI evidence recorded | Status and remaining gap |
|---|---|---|---|
| Provider-neutral repository and Unit-of-Work contract | PR #585; shared Unit-of-Work contract and SQLite reference adapter | PR #681: cancellation-like BaseException rollback; PR #683: deferred-FK commit failure rollback; PR #685: inbox dedupe marker + handler effect atomicity and exact retry | **Partial.** These prove bounded reference cases, not conformance across every independently owned repository or any production adapter. |
| Optimistic concurrency / independent connection behavior | PRs #613 and #614: event-outbox idempotency and independent-connection CAS increments | Exact details are recorded in the implementation dependency map; the current matrix does not claim complete repository-wide CAS coverage | **Partial.** Need conformance across all stores that expose CAS/version heads and against future approved adapters. |
| Schema migration contract and checksums | PR #611: checksummed schema migration contract/runner | Migration inventory/adoption through PR #654; 24-table Foundation registry scope | **Partial.** Need compatibility/upgrade/rollback evidence for every independently owned schema, including production adapter semantics and operational migration procedure. |
| Foundation registry schema adoption | PR #654: 24-table Foundation registry migration inventory/adoption | Referenced by the implementation dependency map; no claim here that every other TIA/Platform store has migrated to the same runner | **Partial.** Inventory/adoption is bounded to the Foundation registry; independently owned inline-schema stores retain their own contracts. |
| Cross-store ownership and transaction boundaries | PR #659 ownership register; PRs #661, #668 and #669 initializer/composition guards; cross-store persistence register | Six-store sentinel coverage in tests/test_tia_sqlite_initializer_transaction_guards.py; separate constructor/composition tests | **Partial.** Guards prevent known constructor-side transaction consumption; they do not prove cross-database atomicity or a universal Unit-of-Work. |
| Commit failure, rollback and cancellation | PRs #681, #683, #685 and #694; later bounded store-specific hardening in PRs #725–#735 | PR #681 Final Enterprise Batch 46816344365 (935 passed); #683 46816838810 (936 passed); #685 46817185786 (936 passed); #694 46824142120 succeeded. PR-specific exact-head runs for #725–#735 are recorded in the Master Execution Plan / dependency map. | **Partial.** Stronger reference-path failure-window coverage, but not a crash-consistent production database, remote recovery or full per-store conformance proof. |
| Constructor transaction ownership | PRs #725–#735: event outbox, worker heartbeat, incident registry, consumer inbox, recurring schedule, model configuration, candidate catalog, evaluation report, research-source registry and SLA review-case constructor scopes | PR #731: Enterprise 46908868509 + Activity Ledger 46909220861; #732: 46914519372 + 46914519390; #733: 46915599476 + 46915599874; #734: 46916633618 + 46916633692; #735: Enterprise 46917914138, Group OS persistence 46917913544, Activity Ledger 46917913398 | **Bounded items complete in reference tests.** The final source/callsite audit identified no additional in-scope constructor-commit or executescript gap; TelegramOwnerCommandGateway is a separate mobile-adapter follow-up. |
| Connection lifecycle and retry/unknown outcomes | Shared Unit-of-Work and store-specific transaction ownership; operation-specific retry/acknowledgement rules documented in the register | PRs #681–#735 include bounded rollback, replay, acknowledgement and ownership cases; see per-PR exact-head evidence | **Partial.** Need end-to-end restart/recovery and unknown-outcome evidence across each authoritative store and production connection pool/lifecycle. |
| Backup, restore, retention, export and disaster recovery | `src/ai_group_platform/backup.py` provides local SQLite backup/verify/restore with SHA-256, SQLite integrity checks, restrictive local permissions and atomic no-overwrite publication; `docs/implementation/PHASE2_CORE_PLATFORM_DESIGN.md` documents the reference adapter. | `tests/test_platform_runtime.py::test_file_backed_runtime_survives_backup_restore_and_reopen` verifies backup, checksum/integrity verification, restore/reopen, acknowledged outbox state, inbox marker and handler effect; `docs/implementation/PHASE6_OPERATIONAL_ACCEPTANCE_GAP_MATRIX.md` records this as Reference verified. | **Partial — local SQLite reference recovery exists.** Production encrypted/remote backups, retention, export, restore-point objectives, measured RTO/RPO and disaster recovery remain open. |
| Production persistence and cross-database atomicity | Provider-neutral contracts and SQLite reference implementations only | No selected production database or accepted production adapter | **OPEN.** Requires separate architecture/Owner decision, adapter conformance and proven transaction or explicit distributed protocol. |

## 3. Exact-head evidence notes

- PR #681: exact tested head b74a599b96ea52a3a8841cf3bc0ff5852b03efc1; Final Enterprise Batch 46816344365 passed 935 tests; Activity Ledger 46816344254 succeeded.
- PR #683: exact tested head e5fe6dc3a94d59d4bc4289b28e6d08ad961bb0aa; Final Enterprise Batch 46816838810 passed 936 tests; Activity Ledger 46816838634 succeeded.
- PR #685: exact tested head 0f35c385bdcdcf43c657d5dd727bc35d89f5c1c7; Final Enterprise Batch 46817185786 passed 936 tests; Activity Ledger 46817185782 succeeded.
- PR #694: exact tested head f527cfa4f9e2e087830c98c278edeabb298c227f; Final Enterprise Batch 46824142120 and Activity Ledger 46824142153 succeeded.
- PRs #731–#735: exact-head Enterprise/Group OS/Activity Ledger runs are listed in the canonical Master Execution Plan and cross-store persistence register; the relevant run IDs are repeated in the constructor ownership row above.

## 4. Explicit exclusions and unresolved boundaries

1. **No universal transaction policy:** caller-owned transaction participants remain distinct from constructors that own schema initialization or operation commits. `SQLiteTIAToolInvocationLedger`, `SQLiteProviderUsageGuard`, `SQLiteWorkloadCredentialReplayStore`, SLA inbox Unit-of-Work participants and Foundation repository composition retain their documented boundaries.
2. **No cross-store atomicity inference:** sharing a SQLite connection in selected reference compositions does not prove atomicity across independent databases or future production stores.
3. **No production durability inference:** passing SQLite tests do not establish production database durability, remote backup, independent retention, disaster recovery or operational readiness.
4. **Separate mobile follow-up:** `TelegramOwnerCommandGateway` creates `telegram_owner_inbox` and commits its shared connection without an active-transaction guard. It was not found in a production composition callsite during this bounded audit. Review before mobile integration; it is not folded into W1 by this matrix.
5. **W1 remains open:** independent witness/history completeness, cryptographic receipt verification, anti-rollback, restore, operator runbooks and the applicable #521/#455 gates remain separate.

## 5. Decision

**1A status: PARTIAL — reference contracts and selected store adoption.**

The matrix is assembled as an evidence inventory, not an acceptance approval. It does not satisfy the W1 1A production acceptance gate, close Issue #521, close Issue #455, accept W1, or authorize production deployment/provider selection. Owner acceptance requires closure of the open requirements with source-backed evidence and the applicable independent review.

## 6. Canonical references

- `docs/implementation/MASTER_EXECUTION_PLAN.md` — Stage 1 / W1 / 1A acceptance criteria and increment evidence.
- `docs/implementation/IMPLEMENTATION_DEPENDENCY_MAP.md` — §5.2 W1 reference-vs-production status and exact increment evidence.
- `docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md` — schema owner, transaction owner, store-specific boundaries and constructor guard inventory.
- GitHub Issue #521 — Group-wide persistence, audit, identity and recovery objective/exit criteria.
