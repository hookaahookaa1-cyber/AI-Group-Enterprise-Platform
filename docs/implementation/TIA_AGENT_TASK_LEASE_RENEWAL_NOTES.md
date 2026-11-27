# TIA Agent Task Lease Renewal — Implementation Notes

**Status:** Reference lease renewal and worker heartbeat with deterministic/local integration tests.

## Implemented

- The task store can extend a valid lease using its current token and never beyond the task deadline.
- Expired or replaced leases cannot be renewed.
- The async worker periodically renews the lease while model/agent execution is in progress.
- If renewal fails, the worker cancels the in-flight execution and refuses to persist a result or retry using a stale lease.
- Completion and retry timestamps are evaluated after execution, not using the stale batch-start timestamp.
- A lease-lost outcome is surfaced separately for monitoring and reconciliation.

## Boundaries

- This is still a single-process SQLite reference implementation; production multi-process database/broker lease behavior must be tested on selected infrastructure.
- Cancellation cannot guarantee rollback of an external side effect already accepted by a provider. Tool-level idempotency, approval binding and reconciliation remain mandatory.
- No model provider, external tool, outreach transport or production worker is activated.

**Acceptance boundary:** Tests verify local lease renewal and stale-token rejection only.
