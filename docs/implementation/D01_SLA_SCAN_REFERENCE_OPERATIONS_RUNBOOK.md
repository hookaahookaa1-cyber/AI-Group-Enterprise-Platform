# D01 SLA Scan — Reference Operations Runbook

**Status:** Reference-only operating procedure; not approved for production activation.  
**Applies to:** The SQLite `SLAScanReferenceRuntime` composition in `src/group_operating_systems/tasks/sla_runtime.py`.  
**Last reviewed:** 2026-11-29.

## 1. Purpose and operating boundary

This runbook describes how to inspect and exercise the D01 recurring SLA scan reference path in a controlled development or acceptance environment. The path is:

`disabled recurring schedule → bounded scheduler tick → outbox event → bounded worker batch → transactional inbox → internal SLA review case`.

The reference runtime is explicitly driven by its caller. Construction starts no timer, thread, process, or background worker. It uses a caller-supplied shared SQLite connection and an exact Foundation Business scope. It does not connect to a production Foundation identity provider, production database, broker, scheduler service, notification provider, or incident paging system.

**Do not interpret this runbook as authorization to enable production schedules, deploy workers, provision credentials, send notifications, or resume TIA.** Those actions remain subject to the Phase 6 gates and explicit Owner approval.

## 2. Preconditions for reference execution

Before running the reference path, confirm:

- The code revision and acceptance workflow being exercised are recorded.
- The test/development database is isolated and disposable; it contains no production data or credentials.
- A single SQLite connection is supplied to the runtime so schedule, outbox, inbox, SLA, and review-case writes share the intended transaction boundary.
- The supplied Foundation scope contains Group, Company (where applicable), and exactly one Business ID.
- The schedule is built for the registered SLA scan event contract, the same Business ID, and a service ID represented in the payload.
- The interval is at least 60 seconds and all schedule timestamps are timezone-aware.
- The schedule is registered disabled. No scan should be emitted before a separate, deliberate test enable action.

If any precondition is not met, stop the test and correct the fixture or configuration. Do not weaken scope or contract validation to make a test pass.

## 3. Reference execution sequence

1. Build the runtime with the shared SQLite connection and exact Business scope.
2. Create the schedule through the SLA scan schedule factory, using a stable schedule ID, service ID, correlation ID, and timezone-aware first-run timestamp.
3. Register the schedule through `SLAScanReferenceRuntime.register_schedule()`. The registration boundary revalidates event type, Business scope, payload scope, service ID, and the 60-second minimum interval; it persists the schedule disabled.
4. Confirm the persisted enabled flag is false and that a scheduler tick publishes zero events.
5. In a synthetic test only, enable the schedule through the authorized schedule-control command. The command must receive a verified request context, an active `platform.schedule.manage` permission for the exact Business, a non-empty reason code and a unique idempotency key. The action ledger records the trusted employee, Business, target state, reason, timestamp and request digest atomically with the state change. Use a different idempotency key for the later disable action.
6. Invoke one bounded `run_cycle()`. Review scheduler and worker results separately:
   - schedules examined;
   - events published or skipped;
   - occurrences still due;
   - events claimed, acknowledged, retried, or dead-lettered.
7. Inspect schedule status through the read-only authorized command using `platform.schedule.audit.read`. Confirm schedule ID, Business ID, event type, interval, next-run timestamp, enabled state and misfire policy. The status query omits payload data.
8. Inspect the bounded control history using the same distinct audit-read permission. Confirm the trusted actor, target state, reason and timestamp. Do not treat the SQLite reference ledger as production-grade immutable audit.
9. Inspect the review-case repository for the expected exact-Business case. Confirm the source event, SLA record, service, and scope match.
10. Repeat the same cycle at a later scheduled instant and verify that the unique review-case behavior prevents duplicate open cases.
11. Preserve the workflow run, test output, commit SHA, and any injected-failure details as acceptance evidence.

The scheduler tick and worker batch are bounded operations. A successful `run_cycle()` call is not evidence of a continuously running scheduler or supervised worker.

## 4. Expected behavior and invariants

- Every scan event must pass the registered versioned event contract.
- Event Business ID and payload Group/Company/Business IDs must match the runtime's exact scope.
- The service identifier must be non-empty.
- Schedule registration must reject an interval below 60 seconds before persistence.
- Schedule registration is disabled by default; registration alone must not publish a scan.
- Enable/disable requires trusted identity, exact Business authorization, reason code and idempotency key. The schedule update and SQLite action-ledger write are atomic; failed audit persistence rolls back the state update.
- Exact idempotent replay returns the prior result; reusing a key for a different state/reason/actor/Business request is rejected.
- The scheduler advances a due schedule and publishes its event through the configured transaction boundary.
- The worker uses the transactional inbox and unit-of-work composition. A failed review-case write must not leave a successful inbox marker.
- Retry after a transient persistence failure must produce one review case and one inbox marker, not duplicates.
- A scan creates an internal review case only. It does not declare an SLA breach, mutate the underlying SLA record, pause an SLA clock, assign a reviewer, open an incident, or send a notification.
- A confirmed breach requires the separate evidence-backed review and incident workflows; a scan event alone is not breach evidence.

## 5. Failure handling

| Symptom | Safe response in reference testing | Do not do |
|---|---|---|
| Contract or scope validation fails | Keep the schedule disabled; inspect the event payload and exact scope fixture; correct the source fixture and rerun | Do not broaden the expected scope or strip scope fields |
| Schedule registration rejects interval/service | Correct the schedule input and recreate it in the disposable database | Do not bypass `register_schedule()` or lower the minimum interval |
| Worker retries after persistence failure | Preserve the failing fixture, remove only the injected test fault, then retry and verify one case plus one inbox marker | Do not manually insert an inbox marker or duplicate review case |
| Event is dead-lettered or outcome is unknown | Preserve event ID, correlation ID, attempts, and failure details; require a separately authorized reconciliation procedure | Do not blindly replay an unknown write outcome |
| Duplicate scan is delivered | Verify the existing review-case uniqueness and inbox idempotency behavior | Do not delete history to make the test green |
| Wrong Business or Company scope is observed | Stop processing and preserve the evidence for an isolation defect | Do not move the record into another scope |

For production incidents, the response owner, paging path, retention, retry policy, replay authorization, and recovery time objectives must be defined in the selected production environment before activation. This reference implementation does not supply those operational services.

## 6. Shutdown and containment

For a reference test, stop invoking `run_cycle()`, discard the disposable test database when evidence has been retained, and ensure no test process remains. Do not assume that stopping a test caller disables or revokes a production schedule in any external scheduler.

A future production shutdown procedure must separately define:
- authenticated and audited schedule disablement;
- worker drain and in-flight event handling;
- outbox/queue retention and redrive rules;
- credential/session revocation where relevant;
- verification that no external notifications remain queued;
- restart and reconciliation criteria.

## 7. Monitoring and evidence required before production

The following are mandatory open items, not capabilities established by the current reference tests:

- a selected and Owner-approved production database and broker/queue;
- a selected scheduler/runtime and an independently supervised worker process;
- Foundation-backed identity and exact Business-scoped permission checks for schedule activation, disablement, inspection, and replay;
- Owner-approved Foundation catalogue/role/grant setup for both `platform.schedule.manage` and the distinct read-only `platform.schedule.audit.read` permission;
- durable audit, metrics, logs, traces, and alert delivery;
- bounded retries, lease expiry, dead-letter ownership, and operator-approved reconciliation;
- multi-process concurrency, restart, backup/restore, and provider outage tests on the selected infrastructure;
- documented service owner, escalation rota, incident runbook, retention, and RTO/RPO;
- deployment, secret storage, access review, and rollback acceptance.

At minimum, production telemetry should distinguish schedule tick failures, events published, queue age, claimed/acknowledged/retried/dead-lettered events, review-case creation failures, duplicate suppression, and worker heartbeat/availability. Metrics must be low-cardinality and must not expose commercial or personal payload data.

## 8. Current acceptance evidence

The repository records the following reference increments:

- PR #331: scheduler/worker reference composition and full-path acceptance.
- PR #333: transactional rollback and recovery when review-case persistence fails.
- PR #335: disabled-by-default schedule registration.
- PR #337: bounded scheduler/worker cycle runner.
- PR #339: runtime-boundary enforcement of the minimum interval and non-empty service ID.
- PR #340: documentation of the registration hardening.
- PR #343: trusted, exact-Business schedule enable/disable authorization.
- PR #345: reason-bound, idempotent and atomic schedule-control action ledger.
- PR #347: bounded, read-only schedule-control history with exact-Business isolation and a distinct audit-read permission.
- PR #349: read-only schedule status inspection with exact-Business isolation and no payload exposure.
- Combined D01–D09 workflow #46198447291: 339 tests passed, zero failures, zero errors, zero skipped.

These tests use synthetic identities/providers and SQLite reference components. The reference action ledger is not a production-grade immutable audit service. They do not prove production integration, continuous supervision, notification delivery, or launch readiness.

## 9. Go/no-go rule

**Current decision: NO-GO for production activation.** The reference path is useful for deterministic development and acceptance, but the operational prerequisites in Section 7 remain open. D01 and Phase 6 are not complete, and TIA remains paused until the enterprise readiness gates are passed and the Owner gives any required explicit approvals.

- PR #351: integration acceptance through the actual Foundation AccessController/registry, including active permission, role mapping, assignment, Business grant and identity checks, Company isolation and suspended-identity denial.
- Combined D01–D09 workflow #46198634522: 342 tests passed, zero failures, zero errors, zero skipped.

The Foundation integration test uses a synthetic in-memory Foundation registry; it is not live OIDC-to-Foundation authentication or production grant provisioning. Production identity, durable audit and infrastructure remain open.


## Worker heartbeat inspection (reference only)

- Attach a `WorkerHeartbeatTracker` to the worker and inspect it through `WorkerHeartbeatHealthProbe` using an explicitly configured `max_age_seconds` and timezone-aware `now`.
- Before the first completed `run_once`, the probe reports `WORKER_NOT_RUN` and readiness is degraded. A completion within the configured freshness window reports healthy; an older completion reports `WORKER_HEARTBEAT_STALE` and unhealthy.
- A successful poll with zero deliveries still records a heartbeat. A failure before the run completes does not refresh it. Review aggregate claimed/retried/dead-letter counts separately; heartbeat freshness does not mean all messages succeeded.
- The tracker is process-local and resets on restart. It cannot report a dead process from outside that process, start/restart a worker, deliver alerts, or prove continuous supervision. Use an independently supervised runtime and durable monitoring before production activation.

## 10. Additional acceptance evidence

- PR #353: [process-local worker heartbeat health probe](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/353).
- Combined D01–D09 workflow #46199007796: **349 tests passed, zero failures, zero errors, zero skipped**.
- This acceptance proves only the in-process reference signal. Production worker supervision, durable heartbeat, alerting and restart/recovery remain open.


## Outbox queue-age inspection (reference only)

- Inspect the aggregate `event_outbox.oldest_pending_age_seconds` gauge together with pending, in-flight and dead-letter counts. The age is calculated from the oldest PENDING record's persisted creation timestamp and an explicit timezone-aware probe clock.
- Claimed/in-flight events and terminal events are excluded from pending age. A malformed or timezone-naive stored timestamp marks the probe unhealthy rather than inventing an age.
- The metric contains no event IDs, Business IDs or payload data. The reference probe does not choose operational warning/critical age thresholds, send alerts, or monitor an external broker.
- PR #355: [oldest pending outbox age telemetry](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/355); combined D01–D09 workflow #46199190568: 374 passed, 0 failures, 0 errors, 0 skipped.


## Durable worker heartbeat inspection (reference only)

- The runtime stores successful worker-cycle completion metadata in `platform_worker_heartbeats`, keyed by the configured stable consumer/worker ID. The table is in the caller-supplied SQLite database and is included in that database's backup/restore scope.
- Use `runtime.check_worker_health(now=..., max_age_seconds=...)` with a timezone-aware clock and an explicitly chosen positive finite freshness threshold. A missing record reports `WORKER_NOT_RUN`; a recent completion is healthy; an old completion reports `WORKER_HEARTBEAT_STALE`.
- A completed cycle increments the cumulative completed-run count and records bounded claimed/acknowledged/retried/dead-letter counts. These counts describe the latest completed cycle, not cumulative totals. A successful empty poll still refreshes the heartbeat.
- A crash before completion does not refresh the timestamp. This is a durable completion signal, not an external process liveness endpoint, distributed lease, supervisor, restart manager or alert channel. Production operations must supply independent monitoring and process supervision.
- PR #357: [durable worker heartbeat](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/357); combined D01–D09 workflow #46199508911: 388 passed, 0 failures, 0 errors, 0 skipped.


## Combined readiness interpretation — worker included

- `PlatformRuntime.check_all_health(now=..., max_age_seconds=...)` now evaluates outbox, recurring scheduler and the durable worker heartbeat together.
- A fresh database with no completed worker cycle reports degraded readiness with `WORKER_NOT_RUN`. Run one bounded worker cycle and recheck using a timezone-aware clock; readiness can become healthy only when all three probes are healthy.
- Heartbeat-store database failure or malformed stored data is reported as unhealthy using bounded reason codes; the probe does not leak exception text or task payloads.
- This combined check is still an in-process/reference health calculation. It cannot detect a dead process externally. Use independent supervision and monitoring before production activation.
- PR #359: [unified worker readiness](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/359); combined D01–D09 workflow #46199688143: 388 passed, 0 failures, 0 errors, 0 skipped.
