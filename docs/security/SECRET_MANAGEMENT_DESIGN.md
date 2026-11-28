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

## TIA Foundation-bound retrieval reference — 2026-11-28

- `src/tia/agents/secret_gateway.py` adds `TIAFoundationSecretGateway`. Adapters request a composition-registered logical alias; they cannot provide an arbitrary secret ID or vault path.
- Alias registration is keyed by both alias and exact `business:<business_id>` scope. A reference registered for another Business is not selected.
- Retrieval requires the task's `secret.read` capability, the role profile's `secret.read` capability, and a fresh call to the Foundation-backed per-tool authorizer before the secret service is invoked.
- The existing `SecretAccessService` remains a second explicit deny-by-default policy and audit gate. Its role-keyed grant is not a replacement for Foundation identity/assignment/permission checks.
- The gateway returns `SecretMaterial` only to a trusted adapter boundary. It must never be passed to a model, planner, task result, event, or log. Python bytes cannot be reliably zeroized.
- Reference tests cover fresh authorization, unknown aliases, cross-Business reference denial, missing task capability, Foundation denial, second-policy denial and redacted audit/material representations.
- The five external-provider TIA role profiles (discovery, website intelligence, verification, outreach and commercial analysis) declare `secret.read` as an available capability. This is only a role ceiling: it does not create a Foundation PermissionDefinition, role mapping, individual scoped grant or Owner approval.
- Production composition remains blocked until the Owner-governed Foundation permission catalogue/mappings and scoped grants are configured, a production secret provider is selected, and runtime composition exposes only this gateway to approved adapters. The in-memory store/policy/audit remain development references; no credentials or provider were activated.


## TIA Tool Broker secret-aware adapter integration — 2026-11-28

- PR #204 merged to `main` as commit `5d2aa4fdc4700d05cfb6bfa280a975113240e640`. PR CI run [46089267447](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46089267447) passed with **661 tests**.
- `ToolSpec` can declare a composition-bound `secret_alias`; secret-aware tools must declare `secret.read`. The alias is not read from task payloads.
- The Tool Broker requires both a dedicated `invoke_with_secret` adapter method and an injected Foundation-gated secret gateway whenever a registered tool declares a secret alias.
- At invocation, the broker performs its existing per-call Foundation capability check, then asks the gateway for JIT material using the trusted registered alias. The gateway independently performs its Foundation check and explicit SecretAccessService policy/audit gate before returning the material to the trusted adapter.
- The broker rejects direct return-channel disclosure when the raw secret bytes appear in the adapter result. This is a narrow guardrail, not a sandbox: adapter code remains trusted and must not log, persist, expose to models, or transmit secret material to unapproved destinations.
- The optional gateway is wired through `build_tia_agent_runtime`. No tool is configured with a production secret alias and no live provider credentials are present.
- Python immutable bytes cannot be reliably zeroized. No production secret provider, live Foundation secret grant, production credential injection or deployment is active. Post-merge main CI was not yet available when this documentation update was prepared; PR CI is the verified evidence.
