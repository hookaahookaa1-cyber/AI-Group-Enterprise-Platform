# TIA Durable Agent Task Store — Implementation Notes

**Status:** SQLite reference persistence and lease lifecycle with deterministic tests; not connected to a production queue or model provider.

## Implemented

- Persists validated `AgentTaskEnvelope` records, including exact Group/Company/Business scope, correlation, input/output contracts, requested capabilities, idempotency key and deadline.
- Enforces uniqueness by Business + idempotency key. Repeating the identical task is a no-op; reusing the key for a different task is rejected.
- Claims bounded batches under a SQLite write transaction and assigns a unique, time-bounded lease token.
- Recovers expired leases without allowing the previous worker to complete the task.
- Persists only results that pass the existing task/result identity, role, scope, correlation and output-contract validation.
- Applies bounded retries, task deadlines and dead-letter state; stores bounded error codes rather than raw exception text.
- Persists validated result payload, evidence references, warnings and model usage metadata.

## Deliberate boundaries

- This is a local SQLite reference adapter; it does not select production persistence or a queue broker.
- It does not create Foundation identities, issue permissions, or authorize a task. The existing Foundation-backed authorizer remains a required execution dependency.
- It does not invoke a model, call tools, send outreach or activate providers.
- Lease recovery is at-least-once task delivery. Tool-level idempotency and reconciliation remain mandatory for side effects.
- No production SLO, concurrency, backup or recovery claim is made.

**Acceptance boundary:** Unit tests verify local task-store invariants only. Queue-worker composition, Foundation authorization wiring and production operational acceptance remain Phase 6 work.
