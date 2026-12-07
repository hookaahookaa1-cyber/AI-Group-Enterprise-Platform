# W1 D02 EC-10 Group Tool Execution & Witness Exact Source Mapping — 2026-12-07

**Basis:** D05-W1-EC10-001; current-main source and focused test inspection on 2026-12-07.  
**Disposition:** Bounded source mapping only. D02 technical acceptance and production witness assurance remain OPEN / NOT PROVEN.

## 1. Exact D05 boundary

This mapping is limited to the EC-10 evidence family:
- `PreparedGroupToolAuditEvent` outcomes: `started`, `completed`, `idempotent_replay`, `failed`, `outcome_unknown`.
- Per-event witness intent/receipt: `PREPARED` and `COMMITTED`.
- Local outbox lifecycle: `PENDING_WITNESS`, `WITNESSED`, `LOCAL_COMMITTED`, `COMPLETED`.
- Separate local hash-chain verification, `AuditChainAnchor`, and witness-history manifest/page/entry/receipt evidence.

This is not Foundation `AuditEvent`, TIA `tia.tool.invoke` (EC-08), EC-11 recovery-package evidence, or EC-12 `SecretAccessAuditEvent`. These streams and proof objects must not be merged.

## 2. Source and actor/scope mapping

| Producer / boundary | Exact source behavior | Actor / scope / identity | Persistence and evidence limits |
|---|---|---|---|
| `GroupToolBroker.invoke` | Validates task state, trusted context, current assigned employee, approved task package, exact tool/version, capability, permission, scope, contract, approval and idempotency before adapter invocation. | Uses refreshed `TrustedRequestContext`; principal and employee IDs are passed separately. Task scope is structured Group/Company/Business `Scope`; task and correlation IDs are explicit. | Invocation ledger and audit sink are injected ports. SQLite invocation ledger is a local/reference adapter, not production durability proof. |
| Broker cached replay | When the ledger returns a cached completed result, emits `idempotent_replay` through mandatory witnessed sink before returning the cached result. | Same trusted principal/employee, task, scope, tool ref, idempotency key and payload digest. | Replay is not a new adapter execution; its audit append still depends on witness sink availability. |
| Broker start | Claims invocation, then records `started` through `record_witnessed_attempt` before calling adapter. | Exact tool reference and idempotency identity; payload represented by SHA-256 digest, not raw payload in audit envelope. | **Ambiguous-start blocker:** any exception from the started audit call triggers `release_unstarted`. If witness/local append committed but its acknowledgement was lost, releasing the claim can permit the same key to be claimed and adapter invoked again. No reliable status confirmation is performed before release. |
| Broker terminal outcomes | Adapter result is validated and persisted in invocation ledger; broker records `completed`. Adapter failures are classified into failed/unknown paths; uncertain write effect is marked unknown and must not be blindly replayed. | Retains the same attempt identity and scope. | Invocation result may be committed before terminal audit append; terminal append failure leaves a real tool effect/result with incomplete or ambiguous EC-10 terminal evidence. Local ledger and audit stream are separate commit boundaries. |
| `SQLiteGroupToolAuditSink` | Prepares immutable metadata-only event; enforces five outcomes, canonical hash, stream ID `group-tool-audit/global-v1`, sequence/head checks, append-only event and outbox states. Witness envelope contains minimized linkage fields and idempotency-key digest, not raw payload. | Event retains principal, employee, task, correlation, Group/Company/Business scope, tool ref, idempotency identity, payload digest and optional approval ref. | SQLite is a local/reference adapter. Constructor schema setup/backfill commits its supplied connection. This does not prove production storage, independent administration or failure-domain separation. Legacy `record_attempt` helper does not perform independent witness I/O and is not conforming evidence. |
| `AuditAppendWitnessCoordinator` / `AuditAppendWitnessStore` | Coordinates prepare intent, local append and witness finalization; reconciles pending local outbox using same event/intent identity and fails closed on mismatches. | Authorization is delegated to Foundation-backed context/authorizer; exact event scope is checked for witness lifecycle operations. | Store is a five-operation Protocol; in-memory store is test double. Test-only SQLite witness adapter demonstrates reference restart/idempotency behavior only. No production provider is selected. |
| Foundation context adapter | Revalidates active session/principal and checks configured audit permission at exact Group/Company/Business scope before stage/prepare/finalize/recovery. | Foundation session principal and employee binding; no widening or inferred scope parsing. | Runtime factory accepts injected repository/provider and dependencies; no universal production composition, permission grant, or durable provider is established by this source mapping. |
| `AuditAnchorStore` / anchor coordinator | Maintains separate monotonic chain checkpoint evidence; anchor is not a per-event witness receipt. | Anchor references stream/sequence/hash and separate checkpoint identity. | Protocol and in-memory tests only; no independently administered production anchor adapter, trust root, authenticated receipt or anti-rollback proof. |
| `audit_witness_history.py` | Defines manifest/page/entry/receipt models and reference completeness validation. | History proof is distinct from point-read witness intent/receipt. | Module states it is not integrated with the append-witness coordinator or provider; no authenticated complete committed-history enumeration is established. |

## 3. Failure, replay and trust findings

1. **Started-event lost acknowledgement:** broker currently releases an unstarted invocation claim on any exception from the `started` witness call. A commit-then-lost-response can therefore be confused with a pre-commit failure. The same idempotency key may be invoked again. This is a material no-blind-replay blocker.
2. **Terminal audit ambiguity:** the invocation result/effect can exist before terminal audit append is confirmed. A failed or lost terminal acknowledgement must remain unresolved/reconcilable; it cannot be described as a fully witnessed completion.
3. **Separate commit boundaries:** invocation ledger, local audit/outbox, independent witness and anchor are not one transaction. Correctness depends on stable event identity, append-or-confirm, reconciliation and provider-specific durability; no cross-store atomicity is inferred.
4. **Witness authenticity and completeness:** point reads and unresolved-intent listing do not prove complete committed history. A typed receipt and field equality are not cryptographic receipt authentication or anti-rollback proof.
5. **History proof not wired:** manifest/page validation is reference-only until connected to a concrete authenticated provider and coordinator.
6. **Anchor independence:** a local hash chain proves internal linkage only; an anchor proves a checkpoint only. Neither alone proves complete independent history.
7. **Legacy unwitnessed path:** broker rejects a sink exposing only `record_attempt`, but composition must continue to exclude legacy convenience paths as a substitute for `record_witnessed_attempt`.
8. **Production identity and exact scope:** current design requires session refresh, principal/employee binding and exact-scope authorization. This mapping does not establish a selected production session provider, permission configuration, durable audit provider or full deployment composition.

## 4. Existing tests inspected (not executed)

Decision-referenced focused suites include:
- `tests/test_group_tool_audit_chain.py`
- `tests/test_group_tool_audit_witness.py`
- `tests/test_group_tool_audit_witness_adversarial.py`
- `tests/test_foundation_group_tool_audit_adapter.py`
- `tests/test_group_tool_audit_anchor.py`
- reader/history/recovery proof tests.

The inspected witness tests include reference coverage for minimized witness envelopes, crash/restart across outbox states, missing witness intent after local commit, event-ID rebinding, lost prepare/finalize responses using a test SQLite adapter, and concurrent sequence/head conflicts. These are useful protocol/reference tests, not proof of a production independent witness or anchor. No tests were run for this mapping.

## 5. Required closure evidence

- Concrete production witness adapter and independent administrative/storage failure domain.
- Authenticated, complete committed-history enumeration bound to immutable snapshot/manifest/page/root/terminal proof.
- Cryptographic receipt verification and anti-rollback behavior, with trust bootstrap/key custody decided by authorized owners.
- Concrete independently administered anchor adapter with monotonic authenticated receipts and restore/rollback detection.
- Broker start-append ambiguity correction: after uncertain acknowledgement, reconcile the same event/idempotency identity; never release and re-invoke until non-commit is positively established.
- Terminal outcome reconciliation across adapter effect, invocation ledger, local event/outbox and witness receipt.
- Fault tests for commit-then-lost-response at every boundary, process crash/restart, concurrent writers, stale head, conflicting intent, corrupted local chain, missing history, witness/anchor outage and backup rollback.
- Exact production session/employee/scope/permission composition and exclusion of legacy unwitnessed runtime paths.
- D01 pending/quarantine operations, D04 payload/retention/export treatment and Architecture/Security trust-boundary/failure-domain review.

## 6. Commercial-throughput and non-authorization guardrails

EC-10 witness eligibility is not an access-control rule. It must not add per-record approvals or block authorized Group-wide commercial knowledge sharing, ordinary internal reads, research, comparison, verification, analysis or coordination. Apply exact-scope checks to the actual tool invocation and protected action; do not insert audit-witness barriers into routine internal collaboration.

No witness/anchor provider, trust root, signing key custody, production credential, permission grant, retention value, legal hold/deletion, schema/API migration, recovery source, restore/replay authorization, deployment, production activation, tool execution or commercial commitment is approved here. No runtime behavior changed. AD-040 external independent assurance is not an internal delivery prerequisite under DEC-GROUP-003; Owner-led internal verification and applicable technical/Owner gates remain.

**Disposition:** EC-10 source mapping recorded; D02 technical contract remains REVIEW REQUIRED / BLOCKED for production acceptance. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
