# W0 AD-011 — Unified Monitoring, Observability & Operational Control: source/test evidence

**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Inspection date:** 10 December 2026  
**Disposition:** PARTIALLY IMPLEMENTED — in-process health/metrics, local probes, Business-scoped incident workflow and internal reference inbox exist; production telemetry and external operational response remain unproven.

## 1. Source evidence

| Source | Inspected behavior | Established | Not established |
|---|---|---|---|
| `src/ai_group_platform/health.py` (blob `c4612f7139744b5059d07a995a579789705292a2`) | In-process `HealthRegistry` and `MetricRegistry`; HEALTHY/DEGRADED/UNHEALTHY/UNKNOWN; criticality, freshness, latency and bounded reason codes. Registry retains latest service check per service. | Local readiness/degradation calculation and bounded metrics primitives. | Durable telemetry history, external metrics backend, alert delivery or production monitoring. |
| `src/ai_group_platform/probes.py` (blob `932d371b3eda2ad7c267d76bd6f49d4c3d64c35c`) | SQLite outbox health probe reports aggregate pending/in-flight/dead-letter counts, oldest pending age and latency without exposing payloads. | Payload-minimized local outbox health signal. | Remote broker/service health or external monitoring. |
| `src/ai_group_platform/scheduler_probe.py` (blob `8ce02592e25188d9cfb233b3a3e464fe6b6b7a30`) | SQLite scheduler probe reports enabled/overdue schedule counts, oldest overdue age and latency. | Local scheduler backlog probe. | External scheduler supervision or alerting. |
| `src/ai_group_platform/worker_probe.py` (blob `0bd45d513a85e09a143946add480971dbf576be4`) | Process-local heartbeat freshness probe; source docstring explicitly says external supervision remains required. | Detects never-run/stale worker heartbeat in the local process context. | Restarting or supervising a dead process, independent supervisor, paging or on-call response. |
| `src/ai_group_platform/incidents.py` (blob `921bec7b94b28685a8214bb1c7b9d99edb81f959`) | Local SQLite Business-keyed incident registry, active fingerprint deduplication, bounded reason codes, health-to-incident bridge and lifecycle events. | Business-scoped incident persistence and deduplication in a local reference store. | Trusted authorization in the low-level open primitive, external notification delivery, independent durable incident store or production operations. |
| `src/ai_group_platform/incident_workflow.py` (blob `759af8bc0da41b3bc2821beb1833e542cea15db9`) | Trusted-context and exact-Business-scoped get/list/acknowledge/mitigate/resolve/close operations with action-specific permission references. | Authorized incident reads and lifecycle transitions. | A trusted incident-open/create operation in this application service, or distinct executor/reviewer/Owner role separation for every transition. |
| `src/ai_group_platform/internal_notifications.py` (blob `0de0f95ef98f796dbd9d5a9f4208fcc7915f3cfe`) | SQLite reference inbox with NEW/ACKNOWLEDGED/RESOLVED, Business-scoped personal/role-queue recipients, Foundation role membership adapter, idempotent action ledger, expected-version and request-digest validation; writes can join caller transaction. | Local internal inbox and governed acknowledgement/resolution reference behavior. | External email/SMS/pager/webhook/chat delivery, delivery receipts, escalation timer, on-call rota or production notification provider. |
| `tests/run_enterprise_department_acceptance.py` (blob `d59141a66988e59e3dbebf393be08abc900afb6e`) | Canonical runner includes platform health, incident, outbox/scheduler/worker probe, runtime and internal notification/incident workflow test modules. | Exact test-runner inclusion is inspectable. | The runner module list alone is not a test result or operational proof. |

## 2. Test evidence

| Test module | Current-main blob SHA | Coverage evidenced |
|---|---|---|
| `tests/test_platform_health.py` | `fbc991058d61a8d6b4432a11fec63abafa57606f` | Critical readiness, non-critical degradation, UNKNOWN and stale checks, bounded input validation. |
| `tests/test_platform_incidents.py` | `796b1ee1f78e9eab320daf139005cdd062823956` | Business-scoped deduplication, transaction boundary and incident persistence failure cases. |
| `tests/test_platform_probes.py` | `1a385f5dc15e4096808413d56b47c7d5fd185b4a` | Outbox backlog thresholds, aggregate-only results, oldest pending age and payload exclusion. |
| `tests/test_platform_scheduler_probe.py` | `df183612f16152e88630ba858ba9ec7a33ec5a9b` | Scheduler overdue thresholds, disabled schedules and aggregate health. |
| `tests/test_platform_worker.py` | `6d6e76e32596184ddba88362dd4fcbbe46f5db99` | Worker heartbeat never-run/fresh/stale states and worker/outbox processing reference behavior. |
| `tests/test_platform_runtime.py` | `08c0f20d7a1e74fd98624cf287899fea1588a41e` | Local runtime wiring of publish/worker/inbox and composition transaction guard. |
| `tests/test_internal_notification_inbox_and_incident_workflow.py` | `bb9a319e61f829ec5fc403f6fd8dfa4cc062ce6a` | Atomic local incident-plus-inbox creation, acknowledgement/resolution/idempotency, role/personal inbox isolation, exact role membership, cross-scope isolation and rollback/replay behavior. |

## 3. Exact-head CI evidence

PR #1266 exact head `1e5071d63bed82b245b9b31be2214e2257afd0c3` ran Final Enterprise Batch #3038 (run ID `48425025180`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The one-shot D01–D09 enterprise acceptance suite ran; the canonical runner includes the AD-011 health/incident/probe/runtime/inbox modules listed above. Project Activity Ledger run #8858 (run ID `48425025181`) also succeeded.

This is exact-head repository regression evidence, not production monitoring, external alert delivery, on-call readiness or operational acceptance. The tested PR was documentation-only against the stated Main source baseline.

## 4. Gaps and acceptance boundary

1. **Telemetry durability:** health and metrics are in-process primitives; durable time-series history, retention, query, dashboards and production metrics backend are not established.
2. **External alerting:** the internal notification service does not send external email, SMS, pager, webhook or chat messages and has no external delivery receipt.
3. **Operational response:** no on-call rota, paging/escalation timer, process supervisor, incident command or completed operational drill is evidenced.
4. **Incident authorization:** low-level `SQLiteIncidentRegistry.open_or_get` is a Business-keyed persistence primitive accepting supplied identifiers; it does not itself verify trusted context or exact Group/Company ancestry. `IncidentApplicationService` has trusted read/list/transition but no trusted open/create method.
5. **Segregation of duties:** the inspected workflow does not assign or enforce distinct executor/reviewer/Owner roles for every incident action.
6. **Production resilience:** local SQLite probes and stores do not prove external service monitoring, independent failure domains, durable operations, backup/restore drill or production service-level compliance.

## 5. Dependency-safe next actions

- W0: map each AD-011 requirement to service health, event/outbox, scheduler, worker, incident, notification and operational ownership; record missing components explicitly.
- W1: preserve trusted identity, exact-Business authorization, append/ack and independent audit requirements for any future operational evidence.
- W3/W5: prove cross-company isolation, incident ownership, escalation and notification scenarios with explicit actor separation.
- W6: establish production monitoring, external delivery receipts, paging/on-call ownership, service supervision, incident exercises and recovery runbooks only after approved provider/operations decisions.
- W7: obtain Owner acceptance from verified operational evidence.

**Safety boundary:** Documentation/source inspection only. No telemetry backend, notification provider, paging, on-call, incident permission, API, schema, credential, provider, deployment or production behavior changed. No AD-011, W0 or W1 closure is claimed; W2 remains gated.
