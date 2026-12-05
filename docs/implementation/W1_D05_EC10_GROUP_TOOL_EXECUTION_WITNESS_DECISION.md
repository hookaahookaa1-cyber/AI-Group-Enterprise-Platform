# D05-W1-EC10-001 — Group Tool Execution & Witness Proof

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — bounded policy-class boundary only

## 1. Decision

Approve W1-EC-10 **Group Tool Execution & Witness Proof** as a standalone policy evidence class covering:

### Group Tool execution event
The immutable `PreparedGroupToolAuditEvent` and its local append-only hash-chain record, for these exact outcomes:
- `started`
- `completed`
- `idempotent_replay`
- `failed`
- `outcome_unknown`

### Per-event append-witness lifecycle
The same event's independent witness intent and receipt lifecycle:
- witness intent state `PREPARED`
- witness receipt/intent state `COMMITTED`
- local outbox states `PENDING_WITNESS`, `WITNESSED`, `LOCAL_COMMITTED`, `COMPLETED`

### Related chain-integrity evidence
- Group Tool local hash-chain verification results.
- Separate signed/monotonic `AuditChainAnchor` checkpoint records, where a conforming independent anchor exists.
- Witness-history manifests, ordered pages, committed entries and final receipts as a distinct history-proof evidence family, subject to the limitations in Section 4.

This is a bounded Group Tool evidence class. It does not make Foundation `AuditEvent`, TIA `tia.tool.invoke`, provider usage or recovery-package records part of the Group Tool stream.

## 2. Source and evidence distinctions

1. `PreparedGroupToolAuditEvent` is a metadata-only event envelope containing event/principal/employee/task/correlation/scope/tool/idempotency identity, payload digest, outcome, approval reference, sequence and hash-chain fields. It does not contain the raw tool payload.
2. The Group Tool stream is `group-tool-audit/global-v1`. Event records retain their Group/Company/Business scope; the stream itself is global, not one separate stream per Business.
3. `GroupToolBroker` requires `record_witnessed_attempt`; it rejects legacy audit sinks that expose only `record_attempt`. It records the five bounded outcomes above. The legacy `SQLiteGroupToolAuditSink.record_attempt` convenience path does not perform independent witness I/O and must not be treated as witnessed.
4. The Foundation adapter re-resolves the active session and verifies the event principal/employee against the Foundation context. The append-witness authorizer requires the explicitly configured Foundation audit permission at the exact event scope before staging, preparing, finalizing or recovering.
5. The witness receives only the canonical minimized envelope (scope, stream, sequence, intent/event identity, hash fields and idempotency-key digest), not the full local event or raw payload. Local audit event and witness envelope/receipt remain separate evidence objects.
6. The append lifecycle is fail-closed: local outbox stage `PENDING_WITNESS`; independent witness intent `PREPARED`; local append and outbox transition `LOCAL_COMMITTED`; witness finalization with exact `COMMITTED` receipt; then local outbox `COMPLETED`. `WITNESSED` is the local state after the PREPARED intent has been validated.
7. `AuditChainAnchor` is a separate chain checkpoint proof, not a per-event witness receipt. Preserve the anchor reference/sequence/hash separately from the event and witness intent/receipt.
8. Group Tool witness-history manifests/pages/entries/receipts, where available, are separate completeness evidence. They are not the same as the current point-read `AuditAppendWitnessStore` protocol or the per-event `AuditAppendWitnessReceipt`.
9. Recovery package records, signed recovery-write receipts, restore comparison and reconciliation outcomes remain EC-11. EC-10 does not prove that a complete recovery source exists.

## 3. Control objective

Preserve ordered, attributable and payload-minimized Group Tool execution evidence; prove that each event is bound to the exact active Foundation principal/employee, task, scope, tool contract, idempotency identity and payload digest; and retain independent witness intent/commit evidence and chain integrity/anchor proofs without merging distinct evidence streams. Unknown outcomes, stale sequence, witness outage, conflicting intent or failed receipt verification must remain explicit and block unsafe replay or append.

## 4. Source-grounded conditions and blockers

1. **No production witness adapter:** `AuditAppendWitnessStore` is a Protocol; `InMemoryAuditAppendWitnessStore` is explicitly a test double without durability/anti-rollback guarantees. The SQLite witness implementation in tests is test-only. The production factory accepts a witness-store dependency but selects no provider or production implementation.
2. **Current witness history is not complete-history proof:** the current `AuditAppendWitnessStore` exposes point reads (`read_head`, `read_intent`) and unresolved-intent listing (`list_prepared`); it does not expose authenticated enumeration/manifest of the full committed history or cryptographic receipt verification. The typed `AuditAppendWitnessReceipt` and structural field comparisons do not establish authenticated receipt authenticity, retention or anti-rollback.
3. **History-Proof module is not integrated:** `audit_witness_history.py` provides reference models and completeness validation, but its module states it is not connected to the append-witness coordinator or a provider. D02/Architecture-Security must reconcile the history-proof contract with the runtime witness adapter before claiming complete independently verifiable history.
4. **No production independent anchor adapter:** `AuditAnchorStore` is a Protocol and the anchor tests use an in-memory test store. The production anchor contract requires a separate administrative/storage boundary, append-only checkpoint history, authenticated receipts, monotonicity, idempotency, read-after-write and anti-rollback evidence. No provider, trust root or production adapter is selected.
5. **Fail-closed lifecycle tests:** extend/maintain tests for lost PREPARED response, lost COMMITTED response, local append commit/lost response, crash at every outbox state, stale head, concurrent writers, conflicting intent, corrupted local chain, missing witness history, witness outage, local backup rollback and exact recovery. Never create a new intent ID to retry an ambiguous event.
6. **Broker outcome and idempotency:** verify that the invocation ledger and audit event agree for started, completed, replay, failed and unknown outcomes. A write with uncertain provider/tool effect must not be blindly replayed. Verify the audit append is completed before the Broker reports a witnessed success.
7. **Actor/scope authorization:** validate Foundation session refresh, principal/employee binding, configured audit permission, exact Group/Company/Business scope and least-privilege recovery authorization. The factory does not grant permissions; missing permission must fail closed.
8. **Legacy path exclusion:** verify runtime composition cannot call legacy unwitnessed `record_attempt` as a substitute for `record_witnessed_attempt`. No automatic fail-open fallback to the local SQLite chain.
9. **Chain anchor and history-proof separation:** verify the chain anchor's independent failure domain, signed receipt/trust root, monotonic history and restore detection. A valid local hash chain alone does not prove independent durability; a current anchor alone does not prove full history completeness.
10. **Cross-department review:** D02 technical adapter/receipt/history/anchor conformance; D01 operational handling for pending intents and quarantined streams; D04 records/export/retention advice; Architecture/Security failure-domain, key and administrator-boundary review; AD-040 independent assurance by independently appointed reviewer.

## 5. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_operating_systems/tools/audit.py`: `PreparedGroupToolAuditEvent`, five outcomes, canonical minimized envelope, SQLite append-only hash chain, durable local outbox states, stale-head checks and legacy unwitnessed helper.
- `src/group_operating_systems/tools/broker.py`: mandatory witnessed sink protocol and GroupToolBroker outcomes/unknown handling.
- `src/group_operating_systems/tools/audit_witness.py`: append-witness protocols, in-memory test store and fail-closed coordinator.
- `src/group_operating_systems/tools/foundation_context.py`: Foundation session revalidation, exact-scope authorizer, witnessed sink adapter and production composition factory.
- `src/group_operating_systems/tools/audit_anchor.py`: separate chain-anchor proof contract and coordinator.
- `src/group_operating_systems/tools/audit_witness_history.py`: reference history manifest/page/entry/receipt models and completeness validation, not runtime integrated.
- `docs/architecture/PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md` and `docs/architecture/INDEPENDENT_AUDIT_ANCHOR_ADAPTER_CONTRACT.md`: explicit production adapter requirements and current limitations.
- Tests: `test_group_tool_audit_chain.py`, `test_group_tool_audit_witness.py`, `test_group_tool_audit_witness_adversarial.py`, `test_foundation_group_tool_audit_adapter.py`, `test_group_tool_audit_anchor.py`, plus reader/history/recovery proof tests.

This is a bounded source and test review, not a complete repository census, provider assessment, technical acceptance or independent assurance. In-memory witness/anchor tests and a test-only SQLite adapter do not prove a production independent trust boundary.

## 6. Not approved

No witness/anchor provider, cryptographic trust root, signing key custody, production credentials, retention period, legal hold/deletion, production adapter, permission grant, schema/API migration, recovery-source selection, restore execution, replay authorization, deployment, production activation or phase acceptance is approved. EC-11, W1/#521 and Phase 6 remain open. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.
