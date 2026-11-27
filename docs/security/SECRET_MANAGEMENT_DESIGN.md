# Secret Management — Provider-Neutral Boundary

## Purpose

Provide a governed boundary for retrieving external credentials (API keys, OAuth client secrets, signing keys and similar material) without embedding secret values in tasks, events, logs, audit records or agent configuration.

## Implemented reference contract

- `SecretReference` contains only a secret identifier and an explicit resource scope. It is a locator, not secret material, and can be carried in task configuration where needed.
- `SecretStorePort` separates secret storage from application logic and supports staged versions, explicit activation, just-in-time retrieval, version listing and retirement.
- `SecretAccessService` is the application-facing boundary. Every read/write/activation/retirement requires an explicit policy decision for the authenticated principal, exact scope, secret reference and action.
- There is no default allow. The in-memory reference policy contains only explicitly granted actions.
- Reads fetch the active version on demand. The service has no secret cache; callers should retrieve at the adapter boundary and keep the value only for the shortest possible operation.
- Secret access audit events record principal, reference, scope, action, outcome, version identifier and time. They never contain secret bytes.
- `SecretMaterial` redacts its value from string and repr output. This is a guardrail, not a secure memory container.

## Version lifecycle

1. A new version is staged and has no effect on consumers.
2. An explicitly authorized activation makes it current and moves the previous active version to inactive.
3. A version cannot be retired while active. Rotate to a replacement first.
4. Retired versions cannot be reactivated.

## Security boundaries and limitations

- The included store, policy and audit sink are in-memory reference adapters for tests/development only. They are not durable and do not provide encryption at rest, KMS/HSM integration, rotation scheduling, replication, backup or production monitoring.
- Python byte strings cannot be reliably zeroized. Redacted repr does not prevent a caller from intentionally reading or logging the value.
- The low-level provider port is not itself an authorization boundary. Production composition must expose only the policy-checked service and derive `SecretAccessContext` from a verified Foundation principal and current workload/business scope; callers must not construct trusted contexts from untrusted task payloads.
- Secret values must never be serialized into task/event payloads, persisted in task state, copied into audit/logging/trace fields, or returned to an agent planner. Tasks carry only a `SecretReference`.
- No environment-variable fallback, local plaintext file store, external vault, cloud secrets manager, paid service, credential provider or production secret issuer was selected or activated.
- The reference boundary is not yet wired into the TIA Tool Broker or Cloud Run workload credential exchange. That integration requires a provider selection and a separate security-reviewed composition step.

## Production provider acceptance requirements

A production adapter must provide authenticated JIT retrieval, exact scope binding, versioned rotation, least-privilege IAM, auditable reads/writes/activation/retirement, encryption at rest and in transit, key rotation, failure-safe revocation, bounded caching (prefer none), and explicit no-secret logging guarantees. Provider selection remains open.
