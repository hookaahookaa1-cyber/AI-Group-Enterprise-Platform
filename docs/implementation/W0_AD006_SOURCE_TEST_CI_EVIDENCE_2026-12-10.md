# W0 AD-006 — Unified System Infrastructure & Deployment Architecture
## Bounded source, test and exact-head CI evidence

**Date:** 10 December 2026  
**Source baseline:** `main` at `102098cbea49d5de221d1b7fc96add448fb41506`  
**Evidence branch:** `docs/w0-ad001-ad003-evidence-reconciliation-20261209`  
**Disposition basis:** Architecture catalogue description identifies AD-006 as partial reference/design: runtime, environment and deployment-related code/workflows exist; hosting/provider decisions and production deployment/segregation evidence remain open.

## 1. Source-backed reference components

| Source | Current-main blob SHA | Bounded responsibility |
|---|---|---|
| `src/ai_group_platform/runtime.py` | `8b327e0d629356e9e0ef052bd71d6a2479c0d03a` | Provider-neutral composition root wiring local SQLite event, worker, scheduler, health, usage, backup and incident-related components. Caller owns connection lifecycle; no threads, listeners, credentials or external providers are started/loaded. |
| `src/ai_group_platform/events.py` | `8e97daa82f8b77ff200586ca84570a22493bbe27` | SQLite reference outbox with idempotency, lease recovery and bounded retry behavior. |
| `src/ai_group_platform/worker.py` | `26020f71e167cf5c8373d5df1e6f72a0589ca36b` | Provider-neutral event worker and handler execution boundary. |
| `src/ai_group_platform/scheduler.py` | `da6b548281cc0d8175e01d73e2787fa562ee3353` | SQLite recurring scheduler reference implementation. |
| `src/ai_group_platform/probes.py` | `932d371b3eda2ad7c267d76bd6f49d4c3d64c35c` | Outbox health probe primitives. |
| `src/ai_group_platform/scheduler_probe.py` | `8ce02592e25188d9cfb233b3a3e464fe6b6b7a30` | Scheduler overdue/health probe primitives. |
| `src/ai_group_platform/worker_probe.py` | `0bd45d513a85e09a143946add480971dbf576be4` | Worker heartbeat health probe. |
| `src/ai_group_platform/health.py` | `c4612f7139744b5059d07a995a579789705292a2` | In-process health and metric registries. |
| `src/ai_group_platform/incidents.py` | `921bec7b94b28685a8214bb1c7b9d99edb81f959` | Business-scoped incident register and health-to-incident bridge. |
| `src/ai_group_platform/backup.py` | `0a5fe517371e98baaa47b99e52bacb5da7b20d1f` | Fail-closed SQLite reference backup/restore utilities. |
| `src/ai_group_platform/inbox.py` | `906763782d152d5843aa034449346a3cf5be89e9` | SQLite consumer inbox/idempotent consumption boundary. |
| `src/ai_group_platform/unit_of_work.py` | `f06569b4c369e270961eb37efe902e6cf246c431` | Shared SQLite unit-of-work boundary used by runtime consumer composition. |

## 2. Test mapping and exact-head CI evidence

Test source blobs below were fetched from the stated main baseline. Method counts are source inventory counts, not separate pass counts.

| Test module | Current-main blob SHA | Test methods | PR #1265 head run #3033 |
|---|---|---:|---|
| `tests/test_platform_runtime.py` | `08c0f20d7a1e74fd98624cf287899fea1588a41e` | 13 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_events.py` | `1179205dc6db73ea75131715114026f2b1051d38` | 18 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_worker.py` | `6d6e76e32596184ddba88362dd4fcbbe46f5db99` | 11 | Explicitly invoked in the grouped platform/incident regression step. |
| `tests/test_platform_probes.py` | `1a385f5dc15e4096808413d56b47c7d5fd185b4a` | 8 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_scheduler_probe.py` | `df183612f16152e88630ba858ba9ec7a33ec5a9b` | 7 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_health.py` | `fbc991058d61a8d6b4432a11fec63abafa57606f` | 10 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_incidents.py` | `796b1ee1f78e9eab320daf139005cdd062823956` | 10 | Explicitly invoked in the grouped platform/incident regression step. |
| `tests/test_platform_backup.py` | `daf07978121483825a68d040ac7b80934c939ac2` | 7 | Explicitly invoked in its own passing CI step. |
| `tests/test_platform_inbox.py` | `6d7a3f212312f51a8ce5336927f106c1d86ce55a` | 13 | Explicitly invoked in the grouped platform/incident regression step. |
| `tests/test_platform_schedule_store_port.py` | `806bc60313235d409078b121c8cb96071a82ef24` | 3 | Explicitly invoked in the grouped platform/incident regression step. |
| `tests/test_platform_outbox_crash_recovery.py` | `559072175e967058907d81170b38e1f7abe65db6` | 10 | Explicitly invoked in the grouped platform/incident regression step. |
| `tests/test_platform_unit_of_work.py` | `9b7719afc80c566607c2cd04934623234ff561a8` | 9 | Included in the one-shot enterprise acceptance runner. |
| `tests/test_platform_schema_migrations.py` | `6b2c0d5111fcad0908e770242f8e82e67ead6e18` | 28 | Included in the one-shot enterprise acceptance runner. |

### Exact-head run facts

- PR #1265 exact head: `bf82ec39bd4ae6fffcc94090d9737b9f32a75935`.
- Final Enterprise Batch run **#3033** (run ID `48422461846`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The run's job log shows the separate `tests.test_platform_backup` step and the grouped platform/incident invocation; the one-shot D01–D09 runner also completed successfully.
- Project Activity Ledger run #8830 and subsequent run #8833: SUCCESS.
- The one-shot enterprise runner explicitly excludes TIA tests while the Owner pause remains active. The result is reference/regression evidence on this PR head, not production deployment evidence.
- `tests/test_platform_event_ports.py` was inventoried separately but is **not** claimed as executed by run #3033; it is excluded from this pass mapping.

## 3. Architecture boundary and unresolved evidence

The repository's D02 capability description characterizes these as local SQLite/reference components. Current evidence does **not** establish:
- selected or activated production hosting/provider, cloud resources, production database, broker, object storage or secrets/KMS service;
- deployed process supervision, independent worker runtime, multi-process concurrency under production conditions, durable external heartbeat, alert delivery, controlled drain/restart or on-call operations;
- remote encrypted backup, independently held recovery credentials, restore drills, cross-region recovery, or accepted RTO/RPO;
- production network/security segregation, release/change approvals and deployment evidence;
- operational ownership/runbooks and measured service-level performance.

The repository README/ADR-003 records Cloud Run as the initial runtime target for containerized services/workers and Cloudflare as an optional edge layer, while explicitly preserving provider-neutral domain/application contracts. That target decision is not evidence that cloud resources, billing, credentials or production deployment have been activated.

## 4. Disposition

**AD-006: PARTIALLY IMPLEMENTED — local/reference infrastructure and deployment design only.** Runtime composition, event delivery, worker, scheduler, health/incident and SQLite backup/restore reference components have mapped source and bounded CI evidence. Hosting/provider activation, production deployment, operational segregation, external durability, recovery drills and service operations remain OPEN.

No runtime, schema, provider, credentials, permissions, cloud resource, billing, deployment, retention or production behavior changed. No hosting/provider or production deployment decision is made by this addendum.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted.
