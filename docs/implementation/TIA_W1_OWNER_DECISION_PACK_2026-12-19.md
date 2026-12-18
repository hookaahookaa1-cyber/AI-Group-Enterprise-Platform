# TIA / Foundation W1 Owner Decision Pack

**Decision ID:** OWNER-DEC-TIA-W1-001  
**Date:** 2026-12-19  
**Status:** APPROVED — PROVIDER-NEUTRAL NON-PRODUCTION IMPLEMENTATION AUTHORIZED (2026-12-19)  
**Related:** Parent #510; W1/#521; TIA DB2-L/#1358; production gate #455; PR #1710; DEC-AUTH-004; TIA-DEC-2026-12-10-01.

## 1. Why this decision is being requested

WP-2 through WP-5 now have bounded conceptual decisions and pure-domain code/tests. The next safe step toward runtime integration is the shared Foundation W1 gate: provider-neutral persistence/transaction semantics, durable audit/outbox and workload identity. TIA DB2-L depends on these controls before its SQLite-bound Agent Runtime and cross-store consumers can be safely migrated.

This is a cross-department platform architecture decision, not a routine TIA field/model choice. It is therefore escalated to the Owner under the reserved architecture/production boundary.

## 2. Current verified state

- W1/#521 remains OPEN/BLOCKING.
- TIA DB2-L/#1358 remains OPEN.
- Production gate #455 remains OPEN.
- Foundation PostgreSQL workforce composition and integration tests exist for selected auth/session/replay paths, but a trusted non-test factory/configuration binding the tested Foundation path into the complete TIA Agent Runtime and API/worker launchers is not accepted.
- `build_tia_agent_runtime` remains SQLite-bound; worker execution requires an injected managed factory.
- `FoundationRegistryToolAuditSink` still uses legacy append semantics, creates a new event ID per call and returns no typed receipt or exact lookup; W1/D02 audit acceptance remains blocked.
- Routed LLM role execution is still tied to the SQLite usage guard; structural similarity of a PostgreSQL implementation is not conformance.
- Paid provider targets remain disabled pending #455.
- No production provider, KMS/HSM, cloud database, external audit anchor or monitoring vendor has been selected.

## 3. Recommended direction — Option A

Approve W1 as the cross-group, provider-neutral Foundation baseline before TIA runtime migration:

### A1. Persistence and transaction contract
- Platform-owned repository/unit-of-work contract.
- Atomic write and rollback semantics, optimistic concurrency, idempotency and explicit commit outcome.
- Versioned migrations and adapter conformance.
- SQLite remains a reference/test adapter, not a production selection.
- Cross-store work uses an explicit outbox/reconciliation protocol where a single atomic transaction is impossible; no assumed distributed atomicity.

### A2. Durable audit and outbox
- Append-only audit event with stable event ID, integrity verification and typed append receipt.
- Exact event lookup/read-back and idempotent append semantics.
- Transactional outbox append-before-ack, retry-safe relay, idempotent receipt, dead-letter and replay/recovery.
- Explicit UNKNOWN outcome when commit acknowledgement is lost; no blind replay.
- Keep secrets and confidential provider payloads out of audit records.

### A3. Workload identity
- Platform-owned issuer/verifier contracts binding stable principal, role, exact Group/Company/Business scope, capability, audience, expiry, token ID and replay protection.
- Key rotation, retirement, revocation, session invalidation and fail-closed outage behavior.
- Production key custody interfaces remain provider-neutral.
- Credential issuance remains separate from permission grants; no automatic permission widening.

### A4. TIA DB2-L sequencing
- Complete the exact SQLite consumer inventory and classify each as reference-only, migrated, intentionally SQLite-bound or blocked by Foundation coupling.
- Migrate TIA-owned runtime stores only after W1 contracts and conformance pass.
- Bind the trusted Foundation runtime factory into TIA Agent Runtime/API/worker launchers.
- Replace legacy audit sink only with typed receipt + exact lookup semantics.
- Preserve lease fencing, invocation idempotency, provider usage approval and exact-scope isolation.

## 4. Alternatives considered

| Option | Assessment |
|---|---|
| A — Provider-neutral W1 baseline first, then DB2-L | **Recommended.** Establishes one shared trust/transaction/audit contract for all departments and avoids duplicating partial TIA-only controls. |
| B — Continue TIA-specific PostgreSQL migration before W1 | Not recommended. It risks inconsistent cross-store audit/commit semantics, duplicated workload identity and unsafe unknown outcomes. |
| C — Select production database/KMS/audit vendor now | Not recommended. The current work can establish provider-neutral contracts first; vendor and paid-service choices remain separate Owner decisions. |

## 5. Owner decision requested

**Approve Option A as the technical direction for the W1 Foundation baseline and the W1 → DB2-L → TIA runtime integration sequence?**

Approval would authorize the assistant, acting under DEC-AUTH-004, to make routine technical choices and implement provider-neutral non-production contracts, conformance tests and documentation within the existing project architecture.

It would **not** authorize:
- production provider/vendor selection;
- KMS/HSM or external audit-anchor selection;
- paid subscriptions or usage;
- production database/schema deployment or runtime cutover;
- live credentials, permission widening or external data transfer;
- production activation of TIA or any Agent;
- changes to legal entity, ownership, commercial commitments or project mission.

Each of those remains a separate Owner gate.

## 6. What happens if approved

1. Complete W1 contract details and conformance tests without choosing a provider.
2. Close the W1 acceptance gaps for transaction outcome, audit receipt/read-back, outbox recovery and workload identity.
3. Complete DB2-L's direct-SQLite inventory and cross-store transaction plan.
4. Implement TIA runtime adapters and trusted factory integration only after W1 acceptance.
5. Run integrated WP-1 through WP-5 acceptance; production remains separately gated.

If not approved, no W1 architecture implementation or DB2-L runtime migration proceeds; work remains at the current pure-domain/documentation boundary.

## 7. Decision status

**APPROVED — OPTION A (2026-12-19).** The Owner explicitly replied “نعم” in the TIA project conversation. The approval was recorded on W1/#521, DB2-L/#1358 and this PR on 2026-12-19. It authorizes provider-neutral non-production W1 contracts, implementation and conformance tests, followed by DB2-L inventory/integration and then TIA runtime integration after W1 conformance.

All exclusions in §5 remain in force. This decision does not itself establish W1, DB2-L, W7 or production acceptance. Each gate remains open until its evidence and acceptance criteria are independently satisfied.
