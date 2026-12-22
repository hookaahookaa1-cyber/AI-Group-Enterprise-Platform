# D02 EC-08 — TIA Independent Witness Bridge Owner Decision

**Date:** 2026-12-22  
**Status:** OPTION B ACCEPTED BY OWNER / TIA CONTRACT IMPLEMENTED AND MERGED / PRODUCTION WITNESS ADAPTER NOT SELECTED  
**Related:** D05-W1-FND061-001; D02 EC-08 typed envelope projection; D04 Option A provenance; EC-08 cross-domain acceptance package; Group Tool EC-10 witness contracts.

## 1. Current implemented boundary

PR #1959 implements the exact D05 FND061 policy reference in the TIA typed Foundation envelope:

- Policy-bound READ_ONLY → `FOUNDATION_ONLY`.
- Policy-bound INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT → `WITNESS_REQUIRED`.
- Role-only actor → `UNKNOWN_NOT_PROVABLE`, not accepted for EC-08 attributable-actor closure.

The TIA relay now refuses to mark a WITNESS_REQUIRED source event delivered on Foundation append/read-back alone. The same source event remains PENDING and ToolBroker blocks adapter entry. No independent witness adapter is selected or configured.

This is the correct fail-closed interim state. It is not an authorization to use Group Tool witness as if it were TIA evidence.

## 2. Architecture question

TIA EC-08 and Group Tool EC-10 have distinct source event models, identities, scopes, producer actions, transaction owners and acceptance conditions. The TIA witness path must preserve that distinction while obtaining an independently durable per-event witness receipt.

### Option A — Reuse Group Tool witness port and record types

Use the existing `AuditAppendWitnessStore`, `AuditAppendWitnessIntent` and `AuditAppendWitnessReceipt` types, with a TIA-specific coordinator and TIA-specific canonical mapping. Do not reuse `PreparedGroupToolAuditEvent`, its local SQLite chain or its Group Tool stream.

- **Advantages:** reuses the existing five-operation prepare/finalize/recovery lifecycle; less protocol duplication.
- **Risks:** the public types and module are currently Group Tool-owned; source ownership and future schema/version evolution may become coupled. Existing point-read receipts do not prove authenticated complete-history enumeration or cryptographic receipt authenticity.

### Option B — Dedicated TIA witness port and TIA witness envelope

Define TIA-owned typed records and a TIA-specific port/coordinator. Share only lifecycle concepts (stable intent, stream head CAS, PREPARED, exact Foundation append/read-back, COMMITTED receipt and same-identity recovery). Keep Group Tool EC-10 models and stream completely separate.

- **Advantages:** preserves source ownership and exact TIA semantics; avoids implying that a Group Tool event or receipt is a TIA event; allows TIA-specific actor/effect/scope and D04 provenance binding.
- **Costs:** additional protocol and test surface; a future provider adapter must implement the new contract.

### Option C — Keep the current gate and defer the bridge

Continue supporting READ_ONLY through Foundation-only delivery. Keep policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT blocked in the typed path until a later Owner decision. No witness API or mapping is added.

- **Advantages:** no new witness architecture before the independent failure-domain/provider decision.
- **Costs:** the typed EC-08 path cannot execute policy-bound state-changing tools.

## 3. Technical recommendation

**Recommend Option B** for the TIA contract boundary.

Reason: EC-08 and EC-10 are already explicitly separate event classes. A dedicated TIA port prevents accidental reuse of Group Tool event identities, stream/sequence semantics, actor fields or local hash-chain assumptions. The TIA port can still adopt the same well-tested lifecycle pattern without importing Group Tool event types.

The TIA witness envelope should bind only the exact immutable Foundation event identity and canonical content, D05 policy reference, actor kind/reference, exact opaque source `scope_ref`, task resource, source outcome and accepted D04 provenance references. It must not parse or infer Group/Company/Business ancestry from `scope_ref`, add payloads/secrets/exception text, or mint a replacement event ID.

Proposed lifecycle:

1. Persist TIA source intent and stable identity atomically with invocation claim/transition.
2. Prepare the same TIA witness intent using a stable identity and compare-and-set stream head.
3. Append/confirm the exact Foundation event using authoritative exact read-back.
4. Finalize the same witness intent and verify the exact COMMITTED receipt.
5. Only then mark the TIA source outbox DELIVERED and allow ToolBroker adapter entry.

Unknown prepare/finalize outcomes must resolve by reading the same intent/receipt identity. Conflicts quarantine. No blind append, replacement identity, adapter entry or source ACK is allowed while either required proof is unresolved.

## 4. Separate Owner-reserved production boundary

This decision does **not** select or activate a production witness provider, independent database/cloud, administrative domain, credentials, signing keys, trust root, retention policy, backup/restore service or production deployment. Those remain separate Owner-reserved decisions.

The existing witness-history proof proposal and production witness contract identify further requirements: authenticated receipt verification, complete committed-history enumeration, independently trusted monotonic checkpoint, anti-rollback, independent recovery source, restore/failover and operational evidence. A point-read COMMITTED receipt alone is not full production acceptance.

## 5. Owner decision — ACCEPTED

**Owner accepted Option B on 22 December 2026.**

- **A** — not selected.
- **B** — **ACCEPTED:** create a dedicated TIA witness port, TIA-owned intent/receipt records, TIA canonical hash framing and TIA coordinator. Keep EC-10 Group Tool event identities, models, stream and stores separate.
- **C** — not selected.

This is approval of the TIA technical contract direction and implementation within the delegated project scope. It is not selection or activation of a production witness provider, trust root, key custody, independent database/account/region, retention, backup/restore or production deployment.

## 6. Implementation evidence — PR #1962

PR #1962 adds:

- `src/tia/agents/audit_witness.py`: TIA-specific `TIAAuditWitnessIntent`, `TIAAuditWitnessReceipt`, `TIAAuditWitnessStore`, domain-separated v1 hash framing, reference store and `TIAAuditWitnessCoordinator`.
- Coordinator lifecycle: PREPARED witness intent → exact Foundation append/read-back → COMMITTED witness receipt.
- Same-identity recovery for lost prepare, Foundation append and finalize acknowledgements.
- Optional caller-supplied witness-store composition in the PostgreSQL ToolBroker builder.
- Relay source acknowledgement only after the exact TIA COMMITTED witness receipt; missing provider/unresolved state stays PENDING; typed witness conflicts quarantine.
- Reference conformance tests and PostgreSQL relay integration coverage.

Normative details are in `TIA_EC08_INDEPENDENT_WITNESS_CONTRACT_V1_2026-12-22.md`.

**Production boundary remains unchanged:** `InMemoryTIAAuditWitnessStore` is test-only. No durable independent provider, cryptographic receipt authenticity, authenticated complete-history proof, trusted checkpoint/anti-rollback or restore/failover evidence is implemented. No provider is configured by default, so WITNESS_REQUIRED remains blocked unless a caller supplies a conforming adapter. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 7. Exact policy enforcement follow-up — PR #1964

- PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.
- The TIA coordinator independently enforces the exact two D05 WITNESS_REQUIRED references, fixed TIA source/action, the eight D02 outcomes and worker actor kind. A role actor or malformed reference is rejected.
- Added tests for EXTERNAL_SIDE_EFFECT, malformed policy, role actor and optional ToolBroker witness composition. TIA Agent Runtime passed 305 tests; enterprise acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.
- This tightens the contract boundary only. It does not change the production-provider or independent-history proof gates.
