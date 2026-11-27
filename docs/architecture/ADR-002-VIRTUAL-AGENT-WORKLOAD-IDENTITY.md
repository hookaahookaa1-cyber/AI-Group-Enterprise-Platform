# ADR-002 — Virtual Agent Workload Identity

**Status:** Approved by Owner — implementation in progress  
**Date:** 2026-11-27  
**Scope:** Authentication of TIA/AI Group virtual agents and internal workers to Foundation services.

## Context

The TIA agent runtime now has:
- Seven logical role profiles and nine reusable skills.
- Validated task/result envelopes and a per-call Tool Broker.
- A provider-neutral model adapter contract and versioned prompts.
- A durable SQLite task store, bounded async worker, retry/dead-letter handling and lease renewal.

The worker still receives an injected `AgentCapabilityAuthorizer`. Foundation's protected authorization methods require an application-issued `TrustedRequestContext` tied to a verified identity binding and active session. The current Google OIDC path is designed for human sign-in; it does not yet establish machine/workload identity for virtual agents.

A virtual agent must not borrow the Owner's human session, use an arbitrary employee ID supplied in a task, or rely on a long-lived shared API key.

## Proposed decision

Adopt a **provider-neutral workload identity boundary** for internal agents and workers:

1. Every enabled virtual-agent role has a distinct, Owner-provisioned Foundation workforce identity of type `virtual_agent`, linked to its Employee and active role assignment.
2. A runtime-specific Workload Identity Adapter obtains/verifies a short-lived cryptographic workload credential. The credential must be audience-bound, time-limited, and attributable to one workload identity.
3. A Foundation resolver maps the verified external workload subject to the pre-registered `PrincipalIdentity` and employee. It must fail closed for unknown, inactive, suspended, revoked or mismatched bindings.
4. Authorization is checked against the task's exact Group/Company/Business scope and the Owner-approved permission catalogue, role-permission mapping and individual grants. Role labels or model prompts never grant authority.
5. The worker revalidates identity and capability authority before each task; the Tool Broker rechecks capability, scope, idempotency, approval and audit requirements for each tool call.
6. Credentials and private keys never enter task payloads, prompts, logs, GitHub or the task database. Long-lived shared secrets are not the default.
7. Local development may use an explicitly test-only identity adapter. It must not be accepted in a production environment.

## Runtime adapter options

| Option | Strengths | Trade-offs | Current position |
|---|---|---|---|
| Hosting-provider native workload identity | Managed short-lived credentials; least operational overhead when supported by the selected host | Couples the adapter to the hosting provider; exact configuration depends on the final host | Preferred production adapter once hosting is selected |
| SPIFFE/SPIRE | Portable workload identity, short-lived X.509/JWT SVIDs and workload API; useful for multi-platform or mTLS-heavy environments | Additional control plane, trust-domain, deployment and operational complexity | Keep as a future option if portability/security requirements justify it |
| OAuth 2.0 client credentials | Standard machine-to-machine model with short-lived access tokens | Requires a token issuer/client lifecycle; client authentication and secret/key rotation still need secure management | Acceptable where a trusted authorization server already exists |
| Static API keys/shared service secrets | Simple to bootstrap | Long-lived bearer secrets, weaker attribution and rotation/revocation burden | Rejected as the default production design |

## Initial implementation delivered in the reference code

- Added a provider-neutral workload credential verification boundary with issuer/audience checks, a maximum 15-minute default lifetime and one-time credential-ID replay protection.
- Added in-memory and SQLite reference replay stores; the in-memory adapter is for tests/development only.
- Added Foundation authentication for an Active `virtual_agent` identity, requiring a virtual workforce record and an active assignment matching the exact TIA role and task scope.
- Added `FoundationAgentCapabilityAuthorizer`, which obtains credentials just in time and asks Foundation to authorize every requested capability against the active permission catalogue, role mapping, individual scoped grant and Owner-reserved approval rules.
- The Tool Broker now requires a per-call Foundation authorizer. It obtains a fresh single-use workload credential and rechecks current identity, role, scope and permission immediately before every tool adapter invocation; temporary authorization sessions are revoked after the check.
- Added a runtime composition factory that wires the task worker and Tool Broker to the same Foundation authorizer, preventing accidental omission of the per-call gate in the supported composition path.
- No production workload verifier, credential issuer, deployed agent, provider or external commercial tool is connected by this code.

## Consequences

- The Foundation authorization model remains the source of business authority; the workload credential proves which virtual agent is calling, not what it may do.
- Google OIDC remains the human Owner/partner sign-in path and is not reused as the virtual-agent identity mechanism.
- Hosting-provider adapter selection is deferred until hosting is selected; no Cloud Run, SPIFFE/SPIRE, OAuth server or paid identity service is activated by this proposal.
- Agent identities and grants must be provisioned through the Owner-controlled governance workflow after Owner enrollment is operational.
- The current SQLite worker remains a local reference until production persistence, broker, identity adapter and operational controls are accepted.

## Required acceptance tests

- Valid workload credential resolves only to its exact registered virtual-agent principal.
- Wrong issuer, audience, subject, signature, expiry, not-before, replay or inactive binding is rejected.
- Human principal, Owner principal or another agent role cannot be substituted for the assigned virtual-agent identity.
- Missing/retired permission, inactive role mapping, revoked individual grant or mismatched Business scope denies execution.
- Identity suspension/revocation blocks subsequent task and tool calls.
- No credential material appears in persisted task/result records, logs or audit payloads.
- Cross-Business and cross-company isolation is verified under concurrent task execution.

## Owner decision

**Approved by the Owner on 2026-11-27.** Approval covers the provider-neutral identity boundary and its security principles only. It does **not** select a hosting provider, activate a paid service, create live credentials, provision production agents, authorize external outreach or approve production deployment. Those remain separate decisions and gates.

## References

- Google Cloud Run service-to-service authentication and per-service identity: https://docs.cloud.google.com/run/docs/authenticating/service-to-service
- Google Cloud Run service identity: https://docs.cloud.google.com/run/docs/securing/service-identity
- SPIFFE SVIDs and workload API: https://spiffe.io/docs/latest/deploying/svids/
- OAuth 2.0 Client Credentials Grant (RFC 6749 §4.4): https://www.rfc-editor.org/rfc/rfc6749.html
