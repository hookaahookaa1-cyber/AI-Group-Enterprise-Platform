# D02 Technology & AI Systems — Reference Operating System Design

## Service register
- Record service owner, criticality, data classification, dependencies, runbook and RTO/RPO.
- Service activation requires explicit Owner approval.

## Change management
- Change request includes risk, impact, rollback plan, test evidence and security review.
- Independent review precedes Owner approval.
- Implementation and verification are separate evidence-recording steps; the service does not execute deployment or infrastructure changes.

## Release management
- Record artifact SHA-256 digest, source commit, version, environment, test evidence and security scan.
- Independent release review and Owner approval precede deployment evidence recording.
- Deployment is never invoked by this service; external evidence must prove that it occurred.
- Independent post-deployment verification is required before release is Verified.

## Incident response
- Record severity, impact, timeline, mitigation, recovery and postmortem evidence.
- Closure requires verified recovery and postmortem. No pager or external incident provider is connected.

## Backup and recovery
- Store backup object reference, content hash, encryption evidence, secret alias, retention deadline and restore-test reference.
- Never store key material. A backup is not considered restore-tested until separate restore evidence is verified.
- No backup/restore provider is connected or invoked.

## Security findings
- Findings require source evidence and remediation plan.
- Remediation and verification actors must be different.
- Unresolved risk acceptance requires explicit Owner evidence.

## SLO reporting
- Store evidence-backed availability, p95 latency and error rate snapshots with reporting period.
- Metrics are not fabricated and do not imply an operational monitoring feed exists.

## Deferred integrations
Cloud runtime, CI/CD, monitoring/APM, backup/object storage, key management, vulnerability scanning, incident paging, asset inventory and cost/quota telemetry remain unconnected. Production credentials, deployments, cloud resources and paid services remain separately approved.

## Prepared final-batch acceptance
Service activation; change review/Owner approval/implementation/verification; release digest/test/security/review/approval/deployment evidence; incident mitigation/recovery/postmortem; backup encryption/restore; independent security remediation; risk acceptance; SLO source evidence; and exact-scope reads. Tests are prepared but not run until the single final enterprise batch.


## Jurisdiction, hosting and data-location boundaries
Technology records describe technical services, assets, environments, providers, data classifications, backup locations and operational dependencies. These facts must not be treated as legal jurisdiction determinations by themselves.

- Record data residency/storage region, provider's legal domicile, service execution region, data-subject/employee location, and contractual governing law as separate attributes when the relevant integration is designed.
- A foreign cloud region, vendor domicile, CDN edge, backup location, telemetry destination or software dependency does not by itself replace the Group's Egypt default or prove a cross-border legal activity.
- If a technology change or service arrangement itself creates an evidenced activity involving Egypt and another country, capture an explicit activity-level jurisdiction context and route it through the shared legal review/Owner approval lifecycle.
- Do not infer tax, privacy, transfer, localization or regulatory obligations from infrastructure geography. Require current authoritative evidence, applicability review and qualified legal assessment.
- No production hosting region, provider, data residency setting or cross-border transfer is selected or activated by this design.


## Worker runtime heartbeat — reference capability and production boundary

- The D02 reference worker can emit a thread-safe process-local completion heartbeat for each successful bounded `run_once` invocation, including empty polls. A health probe classifies the worker as not-yet-run, fresh, or stale against an explicitly configured freshness interval.
- The signal is distinct from event outcome metrics: a completed poll can still include retries or dead-letter outcomes. Those counts remain separately observable.
- The tracker is volatile process memory and is not an external liveness endpoint. It cannot detect a dead worker from another process, persist through restart, supervise/restart/drain workers, or deliver alerts.
- Production acceptance still requires an independently supervised runtime, durable heartbeat/metrics/logs/traces, alert delivery, controlled restart/drain, multi-process concurrency and recovery tests, and approved operations ownership/runbooks.
- PR #353 acceptance: combined D01–D09 workflow #46199007796, 349 passed, 0 failures, 0 errors, 0 skipped. Reference tests only; no production runtime activated.


## Outbox pending-age observability — reference capability

- The SQLite outbox probe now reports the oldest pending event age using the persisted creation timestamp and an injectable timezone-aware clock. It excludes IN_FLIGHT and terminal records and fails closed on malformed or timezone-naive timestamps.
- The metric is aggregate-only and low-cardinality; it does not expose event identifiers, Business identifiers or commercial payloads. It is a diagnostic signal, not an approved business SLA or automatic escalation threshold.
- PR #355 acceptance: combined D01–D09 workflow #46199190568, 374 passed, 0 failures, 0 errors, 0 skipped.
- Production broker monitoring, durable telemetry, alert delivery, operational threshold approval and on-call ownership remain open.


## Durable worker completion heartbeat — reference capability

- `PlatformRuntime` persists per-worker completion metadata in the shared SQLite database using the stable consumer/worker ID. The store uses an atomic upsert and exposes metadata-only snapshots; the freshness probe remains readable after a database connection is closed and reopened.
- The heartbeat records successful bounded `run_once` completions, including empty polls. It retains cumulative completed-run count and latest-cycle claimed/acknowledged/retried/dead-letter counts. Runtime worker reconfiguration reuses the same store.
- PR #357 acceptance: combined D01–D09 workflow #46199508911, 388 passed, 0 failures, 0 errors, 0 skipped.
- This does not provide an external process liveness endpoint, distributed lease, automatic restart, alert delivery or supervisor. Production database HA, independent monitoring, process supervision and operational recovery remain open.


## Unified platform readiness — worker heartbeat included

- The combined runtime readiness snapshot now evaluates outbox backlog, scheduler backlog and durable worker completion freshness. A worker that has not completed any cycle is reported as `WORKER_NOT_RUN`, so startup remains degraded until one successful bounded cycle has been observed.
- Worker heartbeat read failures or invalid stored state fail closed. The result remains metadata-only and does not expose task content.
- PR #359 acceptance: combined D01–D09 workflow #46199688143, 388 passed, 0 failures, 0 errors, 0 skipped.
- The readiness result is not a process liveness guarantee. Independent runtime supervision, restart/drain, alert delivery and production monitoring remain required.
