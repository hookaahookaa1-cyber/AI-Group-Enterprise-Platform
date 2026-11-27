# TIA Agent Task Contracts — Implementation Notes

**Status:** Framework-independent reference contracts with unit tests; no agent executor or production queue consumer is enabled.

## Implemented

- AgentTaskEnvelope defines a queued work item with task/role IDs, exact Group/Company/Business scope, correlation ID, request ID, input/output contract names, JSON-compatible input payload, idempotency key, timezone-aware creation/deadline timestamps, bounded attempt count and constraints.
- AgentTaskResult defines a structured outcome, role and scope identity, correlation ID, output contract/payload, evidence references, warnings and start/finish timestamps.
- Contract validation checks that role and input/output contract names are declared in the TIA role catalogue.
- Result handoff validation rejects mismatched task IDs, roles, Business scope, correlation IDs and output contracts.
- Invalid or naive timestamps, expired/non-increasing deadlines, non-JSON payloads and attempt counts outside 1–10 are rejected.

## Deliberate boundaries

- These are data contracts only. They do not create or dispatch Group tasks, call a model, run tools, grant permissions or persist results.
- A future executor must authorize the trusted actor and exact Business scope through Foundation before accepting or dispatching a task.
- The idempotency key is a contract field; durable duplicate prevention must be enforced by the selected queue/task persistence boundary.
- Evidence IDs are references, not proof of correctness. Every evidence record must be resolved through the authorized evidence service.
- Long-running work remains worker/queue execution, never an HTTP request-bound operation.

## Next steps

1. Add a Foundation-authorized task submission/application service that persists task envelopes with idempotency and audit.
2. Connect the role catalog to a capability registry and Owner-approved, Business-scoped grants.
3. Add worker execution leases, bounded retries, result validation and dead-letter/escalation handling.
4. Add evaluation harnesses and structured output validators before connecting any model provider.

**Acceptance boundary:** Passing these tests validates task/result contract integrity only. It does not prove an autonomous agent is running or connected to external systems.