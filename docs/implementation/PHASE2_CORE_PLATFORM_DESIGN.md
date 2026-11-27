# Phase 2 — Core Platform Services Design Baseline

**Status:** Provider-neutral reference implementation complete — awaiting Owner gate acceptance.  
**Owner authorization:** Phase 2 start approved on 2026-11-27.  
**Cost boundary:** Zero-Cost; no provider selection, subscription, billing, production deployment, or paid fallback is authorized.

## Delivery slices
1. Configuration and secret references: typed environment settings, explicit defaults, fail-closed parsing, and secret references only. Runtime secret material is supplied by the host environment and is never stored in the registry.
2. Event contract registry: exact-version payload contracts with required/optional fields, strict JSON types, bounded payload size and fail-closed unknown-version handling.
3. Event contract and durable outbox: versioned envelopes with event ID, correlation ID, business ID, type, schema version, UTC timestamp, and JSON payload.
4. Delivery controls: business-scoped idempotency, atomic claims, state-checked acknowledgements, bounded exponential retry, lease recovery and dead-letter transition.
5. Scheduling: one-shot delayed dispatch plus fixed-interval recurring schedules with explicit SKIP, COALESCE and bounded CATCH_UP misfire policies. Cron expressions and autonomous background execution are not implemented.
6. Backup and restore: local SQLite reference backup/restore with integrity and checksum verification; no encryption or remote retention.
7. Observability primitives: in-process health/readiness aggregation and low-cardinality metrics registry; no exporter or alert delivery.
8. Remaining production/integration slices: HTTP transport adapter after identity-provider selection, persistent telemetry/exporters and alert routing, production document/object storage, encrypted remote backups, measured recovery objectives, cron/distributed scheduling, and autonomous hosting.

## Current implementation boundaries
- SQLite outbox is a development/reference adapter, not a production database decision.
- No background worker, distributed broker, multi-process production guarantee, or scheduler is implemented by this slice.
- Reference outbox claims use lease tokens and expiry; expired claims recover through bounded retry/dead-letter handling. This is not a substitute for a production distributed queue.
- Payloads must be JSON-compatible. Credentials and secret values must not be placed in event payloads.
- Idempotency uniqueness is scoped to the pair (business_id, idempotency_key); callers must select keys that identify the intended operation.
- A caller can include business writes and outbox publication in one SQLite transaction using the outbox transaction context and publish(commit=False).
- Retry stores a short error code, not raw exception text or sensitive payloads.

## Acceptance evidence planned
- Invalid/missing typed configuration fails closed; secret references redact representations.
- Duplicate publication is rejected within a business but the same key is allowed in another business.
- Claims, acknowledgements and retry transitions are state-checked; expired claims recover and exhausted events enter dead-letter state.
- Business writes and outbox publication commit or roll back together on the same SQLite connection.
- File-backed SQLite restart persistence and transaction rollback/commit behavior are covered by integration tests.

## Open implementation work
- Schema compatibility policy, compatibility checks and coordinated consumer rollout/version deprecation.
- Cron expressions, autonomous scheduler/worker lifecycle, distributed scheduling and multi-process coordination.
- Persistent telemetry, exporters, external monitoring and alert routing; current health and metrics are process-local.
- Production-grade encrypted/remote backup, retention policy and measured restore/recovery evidence.
- Production database, queue/broker, storage, hosting and secret manager require explicit Owner decision.


## SQLite Backup Reference Adapter
- Local SQLite snapshots use the SQLite backup API, integrity checks, SHA-256 verification, restrictive local file permissions, and atomic no-overwrite publication.
- Restore verifies the expected checksum and SQLite integrity before publishing a new destination file.
- This adapter is not encrypted, not remote, does not define retention, and is not a production disaster-recovery service. RTO/RPO remain undefined pending BIA and measured recovery tests.


## Health and Metrics Reference Primitives
- Health snapshots distinguish critical readiness dependencies from optional degraded services.
- Health records accept bounded reason codes only; arbitrary diagnostic payloads are not retained.
- In-process metrics support counters, gauges and simple observation aggregates with an allowlist of low-cardinality label keys.
- These are process-local primitives, not persistent monitoring, telemetry export, alert routing, or an availability guarantee.


## Event Contract Registry
- Event types are validated against explicitly registered schema versions; unknown event types and versions fail closed.
- Contracts define required and optional payload fields, strict JSON value types, and a bounded serialized payload size.
- Registration is monotonic per event type; schema compatibility governance and consumer rollout coordination remain open work.


## Transactional Consumer Inbox
- The SQLite inbox deduplicates each event per consumer using a unique (consumer_name, event_id) key.
- The inbox marker and handler database writes commit or roll back together on the same SQLite connection.
- Duplicate deliveries are skipped for the same consumer; distinct consumers process the same event independently.
- Handler contract is local database writes only. External side effects are not transactionally guaranteed and must use an outbox pattern.
- This is a SQLite reference adapter, not a distributed exactly-once delivery guarantee.


## Contract-Aware Publisher
- The publisher validates an event against the exact registered contract before delegating to the durable outbox.
- Invalid events are rejected before persistence; valid events preserve existing business-scoped idempotency and transaction participation.
- This is an in-process facade over the SQLite reference outbox, not a production broker or schema registry service.


## Deterministic Event Worker
- A bounded `run_once` worker claims one batch, dispatches by event type, and acknowledges or retries with safe error codes.
- The consumer inbox prevents duplicate local handler effects if processing commits but acknowledgement is lost and the event is redelivered after lease expiry.
- Missing handlers are retried with a bounded error code; retry exhaustion moves the event to dead-letter state.
- This is a manually invoked worker primitive. No daemon, background thread, process supervisor, horizontal scaling or production broker is implemented.


## Worker Metrics Integration
- EventWorker optionally records bounded low-cardinality counters for claims, acknowledgements, retries, dead letters, duplicate skips and stale claims.
- Metrics remain process-local and optional; no exporter, alerting, persistence or monitoring provider is enabled.


## Phase 2 Integrated Event Delivery Slice — Current Boundary

- Versioned event contracts validate payloads before persistence through the contract-aware publisher.
- SQLite outbox provides business-scoped idempotency, delayed dispatch, lease recovery, bounded retry and dead-letter states.
- SQLite consumer inbox and deterministic one-batch worker provide local transactional idempotency and duplicate suppression across acknowledgement loss.
- Worker outcomes can optionally feed the process-local metrics registry.
- No autonomous background worker, production queue/broker, distributed exactly-once guarantee, production database, external monitoring, or deployment is implemented.


## SQLite Outbox Health Probe
- Probes the local outbox using a connectivity check and aggregate counts by lifecycle state; event payloads and identifiers are never read into the health response.
- Configurable pending-backlog thresholds classify the outbox as healthy, degraded or unhealthy.
- Optional low-cardinality gauges and probe latency observations feed the in-process metrics registry.
- A closed/unavailable database fails closed with a bounded reason code. This is not external monitoring, persistent telemetry or alert delivery.


## Health Check Freshness
- Health snapshots can apply an explicit maximum age to the latest service checks.
- Checks older than the configured freshness window are represented as UNKNOWN with a bounded stale-check reason code; stale critical dependencies therefore block readiness.
- Freshness is opt-in at the snapshot boundary so callers must choose an appropriate interval for their own probe cadence.


## Fixed-Interval Recurring Scheduler
- Recurring schedules use timezone-aware UTC timestamps, positive fixed intervals and registered event contracts.
- Misfire policies are explicit: SKIP drops overdue occurrences; COALESCE emits one event for the latest due occurrence; CATCH_UP emits a bounded number and leaves remaining occurrences due for the next tick.
- Schedule advancement and outbox publication share one SQLite transaction; occurrence idempotency keys are stable per schedule and scheduled timestamp.
- Schedules can be disabled. This is a manually invoked SQLite reference scheduler, not cron, a daemon, or a distributed scheduler.


## Provider-Neutral Runtime Composition Root
- PlatformRuntime wires one caller-owned SQLite connection into the event outbox, consumer inbox, contract-aware publisher, deterministic worker, recurring scheduler, health probe, metrics registry and local backup utility.
- Runtime options validate retry, lease and health threshold settings; metrics can be disabled without disabling health checks.
- The runtime does not own/close the connection, start background threads, expose an HTTP listener, load credentials, select providers or deploy itself.
- This composition root is an integration boundary for the local reference implementation, not a production service host.


## Phase 2 Integrated Verification Update
- PRs #54–#58 add aggregate outbox health probes, health freshness, recurring fixed-interval scheduling, runtime composition and handler/contract consistency checks.
- Each PR's CI and its post-merge main CI completed successfully on 2026-11-27. See the Phase Tracker for exact run IDs and merge SHAs.
- Phase 2 remains In Progress. Production database/broker/storage/identity/secret-manager/monitoring choices, autonomous hosting, deployment, encryption/retention policy and measured RTO/RPO remain open and require separate Owner decisions where applicable.


## Integrated Runtime Backup/Restore Acceptance
- A file-backed PlatformRuntime scenario publishes and processes an event, creates a SQLite backup, verifies its SHA-256 and integrity, restores to a new destination, reopens the restored database and verifies the acknowledged outbox state, consumer inbox marker, handler effect and readiness.
- This is local reference recovery evidence only; it does not establish production RTO/RPO, remote backup, encryption or disaster-recovery readiness.


## Dead-Letter Read Model
- The outbox exposes a bounded, read-only dead-letter summary containing event ID, business scope, attempts, bounded error code and timestamps.
- The summary query does not select or return serialized event payloads.
- Replay/requeue is deliberately not exposed until operational authorization, audit evidence and replay semantics are separately governed. Callers must apply business-scope authorization before exposing this metadata.


## Recurring Scheduler Health Probe
- Reports enabled schedule count, overdue schedule count and oldest overdue age without exposing schedule IDs or payloads.
- Configurable warning and critical thresholds classify scheduler backlog as healthy, degraded or unhealthy.
- Optional process-local low-cardinality gauges and probe latency observations are recorded.
- Database failure is represented by a bounded reason code. This is not a persistent monitor, alert router or autonomous scheduler supervisor.


## Runtime Scheduler Health Integration
- PlatformRuntime now composes the recurring scheduler health probe using the shared health registry and optional metrics registry.
- Runtime options expose validated warning and critical overdue-schedule thresholds.
- Callers can request a scheduler health snapshot without directly wiring the probe.
- This remains an explicit, caller-invoked local probe; no background polling, scheduler daemon, external monitoring or alerting is started.


## Unified Runtime Readiness Snapshot
- PlatformRuntime can invoke both local outbox and recurring-scheduler probes and return one freshness-aware HealthSnapshot.
- Readiness is true only when every registered critical dependency is healthy; stale checks can be converted to UNKNOWN using an explicit maximum age.
- The snapshot contains bounded service health metadata only. It does not represent end-user/API availability, external dependencies not registered with the runtime, or production service-level objectives.


## Health and Metrics Input Hardening
- Boolean values are rejected where numeric metrics, thresholds or age durations are required; readiness criticality must be an actual boolean.
- Probe service identifiers are bounded to the metric label length to prevent health checks from failing during metric publication.
- Malformed persisted scheduler timestamps produce a bounded unhealthy reason code rather than leaking parse details or raising an unhandled exception.


## Authorized Platform Command Facade
- A framework-neutral service facade exposes event publication and recurring-schedule creation only after RequestAuthenticationGuard binds a verified trusted context.
- Actor identity is derived from the trusted principal; caller-supplied actor IDs are not accepted.
- Each command requires an active Foundation permission scoped to the exact target business before the runtime is invoked.
- Permission catalogue entries, assignments, role mappings and grants are not auto-created by this facade. HTTP transport, credential verification provider and permission provisioning remain separate integrations.


## Authorized Dead-Letter Inspection
- The authorized command facade exposes read-only dead-letter metadata only after a trusted request is bound and the caller has the active platform.dead_letter.read permission for the exact business.
- The query is filtered by that business ID and returns metadata only; serialized event payloads are not exposed.
- Replay/requeue, cross-business/global dead-letter listing and state mutation remain unavailable through this facade.


## Phase 2 Provider-Neutral Reference Gate — Acceptance Checklist

The following local/reference capabilities are implemented and integrated:
- Typed environment configuration and redacted secret references; no secret values are stored in the registry.
- Exact-version event contracts, durable SQLite outbox, transactional consumer inbox, idempotent worker, bounded retries, lease recovery and dead-letter transition.
- One-shot delayed dispatch and fixed-interval recurring schedules with explicit SKIP, COALESCE and bounded CATCH_UP misfire policies.
- Local SQLite backup/restore with SHA-256 and integrity verification, plus a file-backed runtime recovery scenario that verifies persisted delivery, inbox and handler effects after restore/reopen.
- Low-cardinality in-process metrics, outbox/scheduler health probes, freshness-aware unified readiness and bounded failure reason codes.
- Authenticated, business-scoped command facade for event publication, schedule creation and metadata-only dead-letter inspection. No caller-supplied actor identity is trusted.
- Latest integrated main CI: 256 tests passed, 0 failures, 0 errors (2026-11-27).

**Explicit exclusions:** no production database, broker, storage, identity provider, secret manager, monitoring provider, HTTP host, background daemon, external alerting, encryption/remote backup policy, production deployment, RTO/RPO commitment or paid service is selected or enabled. The SQLite adapters are reference/development implementations only. Replay/requeue is not exposed.

**Gate decision requested:** Owner acceptance of this provider-neutral reference baseline only. Any production provider selection, paid service, incorporation, deployment, regulated activity or binding commitment requires a separate explicit decision.
