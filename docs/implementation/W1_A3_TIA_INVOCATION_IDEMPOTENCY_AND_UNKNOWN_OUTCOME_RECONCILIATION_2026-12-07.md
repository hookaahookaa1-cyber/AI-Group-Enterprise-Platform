# W1 A3 — TIA invocation identity, idempotency and UNKNOWN outcome reconciliation

**Date:** 2026-12-07  
**Status:** SOURCE RECONCILIATION / PARTIALLY EVIDENCED / OPEN  
**Scope:** Current PR branch source review of ToolBroker, ToolInvocationLedger, audit sink, governed provider adapters, the local discovery candidate destination and existing tests.  
**Authority boundary:** Documentation and source inspection only. This record does not authorize runtime/API/schema/provider/credential/key/permission/retention/replay/restore/deployment/production changes.

## 1. Executive disposition

TIA already has one intended effect record: `ToolInvocationLedger`. Its key is `(task_id, tool_ref, idempotency_key)`; it binds exact Scope and payload digest, and `tool_ref` includes tool ID plus input/output contract versions. It prevents blind replay of existing incomplete/write invocations; completed cached replay is limited to READ_ONLY. This is a meaningful local control, but it is not a universal provider idempotency guarantee or a durable provider-operation receipt.

A critical acknowledgement ambiguity remains in the current ToolBroker start boundary: after the local ledger claim is committed, a failed or lost acknowledgement from `audit_sink.record_attempt(outcome="started")` triggers `release_unstarted`, which deletes the `started` claim. If the Foundation append committed but its acknowledgement was lost, the caller sees failure while the audit event may exist and the ledger claim is removed; a retry with the same identity can claim and invoke again. The code cannot distinguish definite pre-commit failure from committed-but-unacknowledged append failure. Therefore, release is not safe on an unclassified append exception.

A second gap is post-effect completion: the ledger result is committed before the terminal `completed` audit append. If that append fails or its acknowledgement is lost, the caller receives a reconciliation error while the local ledger remains `completed`. A subsequent READ_ONLY call may replay the cached result after writing another replay audit event; write/external effects are not replayed. This protects against duplicate writes but does not resolve whether the original terminal audit record committed.

**A3 remains PARTIALLY EVIDENCED / OPEN.** The local ledger model and selected tests establish some no-blind-replay behavior. They do not establish safe start-audit lost-ack handling, a provider-side idempotency/status contract for a live external operation, durable production storage, or complete crash/restart and fault-injection coverage.

## 2. Invocation identity and local ledger

### 2.1 Identity currently bound

Observed in `src/tia/agents/invocation_ledger.py` and `src/tia/agents/tool_broker.py`:

- Primary key: task ID + full tool contract reference + idempotency key.
- Full tool reference: tool ID + input contract + output contract.
- Stored binding: Group/Company/Business Scope and canonical JSON payload SHA-256 digest.
- Policy-bound claim additionally checks current worker, attempt and fencing generation using the task-store lease validator on the same SQLite connection.
- Actor metadata is `worker_id or role_id`; this remains a separate identity-provenance question under A2, not proof of Foundation principal/employee identity.
- Correlation ID and approval reference are carried to the audit sink but are not part of the ledger primary key.
- The ledger stores status and, on completion, serialized ToolCallResult. It does not currently store a distinct provider operation ID, provider receipt, durable outbox identity, audit event ID, or a provider status-resolution cursor.

### 2.2 State transitions observed

- New claim inserts `started`.
- Existing key with different scope or payload digest raises `ToolIdempotencyConflict`.
- Existing `started`, `outcome_unknown`, or non-replayable completed write raises `ToolReconciliationRequired`.
- Completed READ_ONLY result may be returned from cache and audited as `idempotent_replay`.
- `complete` transitions only `started` to `completed` and stores the result.
- `mark_unknown` transitions `started` to `outcome_unknown`.
- `mark_not_executed` transitions `started` to `not_executed_before_provider`.
- `release_unstarted` deletes a `started` row. This is the unsafe transition when start-audit append may have committed but its acknowledgement was lost.

The SQLite implementation is explicitly a reference/development adapter. The source does not establish a production distributed ledger, durability/failure domain, retention, backup/restore or restart guarantees.

## 3. Audit and provider boundaries

### 3.1 Start audit

The sequence in ToolBroker is: claim ledger; append `started` audit; on any exception release the claim; then enter the adapter. The audit sink creates a Foundation AuditEvent with a generated event ID and metadata in `reason`, but its interface returns no durable receipt/event identity to ToolBroker. It does not distinguish definite rejection from unknown commit/acknowledgement outcome.

Consequences:
- A definite append failure before commit and a lost acknowledgement after commit are collapsed into the same exception path.
- The current release makes the same invocation identity reusable in either case.
- A duplicate `started` audit event and a second adapter execution are therefore not ruled out by the current code when the first append committed but acknowledgement was lost.
- This is a source-level risk finding, not a claim that a production duplicate has occurred.

### 3.2 Adapter entry and completion

After start audit, ToolBroker rechecks the lease and enters the adapter. Once adapter execution begins, generic exceptions mark the invocation `outcome_unknown`; the claim is not released. Some typed pre-provider exceptions can mark `not_executed_before_provider`. Provider reconciliation-case creation is an optional trusted adapter hook and can itself fail; in that case the invocation remains non-replayable and operator review is required.

On success, ToolBroker commits `completed` and the result to the ledger, then appends terminal `completed` audit. Failure of this final append does not roll back the ledger completion and returns a reconciliation error to the caller. The audit sink does not expose a receipt or same-identity resolution method in the inspected interface.

### 3.3 Concrete adapter inventory

The current effect/fencing matrix identifies:
- Discovery provider adapters as READ_ONLY provider calls with governed usage reservations, provider-supplied idempotency key and typed usage receipt/reconciliation path. The concrete provider's durable deduplication contract is not established by merely passing the key.
- Website inspection as a fetch performed before parser usage reservation; neither fetcher nor parser interface accepts a task fencing token. Fetch and parse/usage boundaries are not one atomic operation.
- A concrete local discovery-candidate INTERNAL_WRITE adapter using one shared SQLite connection for task store, invocation ledger, request and candidate repositories. Its destination transaction validates current worker/attempt/fence and the existing invocation claim, then commits the candidate. A crash after candidate commit but before broker ledger completion leaves an ambiguous started invocation that must not be blindly replayed. This is a development/reference same-database guarantee, not production proof.
- No concrete TIA external-send adapter was found in the current effect/fencing matrix. Owner approval binds task/action/scope/payload digest but is not destination deduplication, a provider receipt, or proof of delivery.
- No concrete TIA internal-write destination beyond the local discovery candidate adapter was identified in the inspected matrix.

Do not infer RFQ/email/marketplace dispatch capability, provider idempotency, delivery status lookup or remote fencing from a ToolSpec, approval record, generic adapter protocol, or a locally stored idempotency key.

## 4. Existing test evidence inspected (not executed)

The inspected `tests/test_tia_tool_broker.py` includes:
- READ_ONLY completed result replay without a second adapter call.
- Same invocation key with a different payload rejected.
- Completed INTERNAL_WRITE is not blindly replayed.
- Duplicate ledger claim and scope mismatch fail closed.
- Two concurrent claims produce one claimant and one reconciliation-required result.
- Adapter timeout is recorded as `outcome_unknown`.
- Final audit failure after tool execution requires reconciliation.
- A `started` audit failure before adapter call releases the claim; retry then succeeds.

The last test encodes the current release behavior but does not inject the critical committed-append/lost-ack case. No inspected test proves whether Foundation append committed before an acknowledgement failure, nor that a retry cannot duplicate the effect in that case.

The inspected discovery adapter tests and implementation provide a local destination-fence design. The source comment explicitly acknowledges the crash window after candidate commit and before broker completion. The current matrix calls for duplicate concurrent submission, same-key/different-payload, stale generation, generation race, timeout after destination commit and restart/reconciliation conformance.

No application tests were run as part of this review increment. Test names/source were inspected only.

## 5. Required A3 evidence and bounded decisions

Before A3 can close, collect and review:

1. **Start-audit acknowledgement semantics:** exact Foundation append transaction/commit and acknowledgement behavior; distinguish definitely-not-committed from UNKNOWN/committed-but-unacknowledged. A generic exception is insufficient.
2. **No unsafe claim release:** demonstrate that ambiguous start-audit acknowledgement preserves the same invocation identity as non-replayable/UNKNOWN until same-identity reconciliation; do not delete or reissue the claim based solely on missing acknowledgement.
3. **Stable operation identity:** establish the lifecycle and uniqueness boundary for task/tool contract/idempotency key across restart, task retries, worker attempts and scope. Explicitly decide whether an attempt change reuses or changes the business operation identity; no implicit key regeneration.
4. **Terminal audit resolution:** establish how a caller/operator resolves whether the exact terminal event committed, without creating a second operation or falsely marking it absent. Preserve ledger result and audit state as separate facts until reconciled.
5. **Provider capability evidence:** for each effectful provider, document actual destination idempotency, payload binding, atomic commit, provider operation/receipt identity, status lookup/reconciliation and fencing support. Mark unsupported capabilities explicitly; do not generalize from provider key pass-through.
6. **Crash/restart/concurrency tests:** start append definitely rejected; start append committed then acknowledgement lost; crash after start append; crash after provider commit before local complete; provider response lost after commit; final audit append rejected/lost acknowledgement; concurrent same-key callers; same-key/different-payload; stale attempt/fence; completed read replay; completed write non-replay; provider status lookup and same-identity resolution.
7. **Production persistence/failure domains:** identify approved production ledger/audit stores, transaction boundaries, backup/restore and common-mode dependencies through Owner-reserved architecture decisions. SQLite reference tests are not production durability evidence.
8. **Caller-vs-persisted-state matrix:** for every boundary, distinguish caller result, ledger state, audit state, provider state and whether adapter/provider was entered. Preserve UNKNOWN where evidence cannot prove either no effect or committed effect.

No second effect journal is proposed or authorized. Continue using the existing ToolInvocationLedger as the single TIA effect record, while keeping Foundation audit and provider-native receipts/status as distinct evidence sources.

## 6. Commercial and governance guardrails

- This is a bounded internal source reconciliation, not an instruction to add repeated approvals or obstruct normal commercial work.
- Do not add audit-witness eligibility as a prerequisite for ordinary authorized Group-wide commercial reads, research, comparison, verification or coordination.
- Keep approval for consequential external actions and commercial commitments; approval is not provider idempotency or delivery proof.
- No live provider, external outreach, dispatch, spend, credentials, production scheduler or production deployment is enabled by this review.
- Owner-reserved decisions remain required for material production topology, provider, trust-root/key custody, retention, legal, deployment and production activation choices.
- DEC-GROUP-003 means external independent reviewer appointment is not an internal delivery prerequisite; Owner-led internal verification remains required. No independent certification is claimed.

## 7. Current gate status

- A3: **PARTIALLY EVIDENCED / OPEN**.
- A1–A10: remain OPEN; this source reconciliation does not close A3 or any adjacent condition.
- D02 v0.2: DRAFT / NOT ACCEPTED.
- GAP-06 / GAP-07: OPEN.
- W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- Three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.

Documentation-only. No tests were run. No runtime/API/schema/provider/credential/key/permission/retention/bridge/replay/restore/deployment/production change was made or authorized.
