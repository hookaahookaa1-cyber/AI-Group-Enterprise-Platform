# Phase 2 — Core Platform Services Design Baseline

**Status:** In implementation — provider-neutral reference components only.  
**Owner authorization:** Phase 2 start approved on 2026-11-27.  
**Cost boundary:** Zero-Cost; no provider selection, subscription, billing, production deployment, or paid fallback is authorized.

## Delivery slices
1. Configuration and secret references: typed environment settings, explicit defaults, fail-closed parsing, and secret references only. Runtime secret material is supplied by the host environment and is never stored in the registry.
2. Event contract and durable outbox: versioned envelopes with event ID, correlation ID, business ID, type, schema version, UTC timestamp, and JSON payload.
3. Delivery controls: business-scoped idempotency, atomic claims, state-checked acknowledgements, bounded exponential retry, and dead-letter transition.
4. Later slices: service/API layer, database adapter decision, scheduler, health/metrics/alerts, document storage, backup/restore, and recovery tests.

## Current implementation boundaries
- SQLite outbox is a development/reference adapter, not a production database decision.
- No background worker, distributed lease, multi-process delivery guarantee, broker, or scheduler is implemented by this slice.
- Claimed events remain IN_FLIGHT until acknowledged or explicitly retried; crash lease expiry/recovery is required before production use.
- Payloads must be JSON-compatible. Credentials and secret values must not be placed in event payloads.
- Idempotency uniqueness is scoped to the pair (business_id, idempotency_key); callers must select keys that identify the intended operation.
- Retry stores a short error code, not raw exception text or sensitive payloads.

## Acceptance evidence planned
- Invalid/missing typed configuration fails closed; secret references redact representations.
- Duplicate publication is rejected within a business but the same key is allowed in another business.
- Claims, acknowledgements and retry transitions are state-checked; exhausted events enter dead-letter state.
- File-backed SQLite restart persistence will be tested in a later integration batch.

## Open implementation work
- Claim lease/visibility timeout and recovery after worker crash.
- Transaction boundary between business repositories and outbox.
- Safe schema evolution and consumer contract validation.
- Scheduler misfire policy and idempotent task execution.
- Health/readiness probes and metrics without exposing payloads/secrets.
- Backup/restore and verified recovery evidence.
- Production database, queue/broker, storage, hosting and secret manager require explicit Owner decision.
