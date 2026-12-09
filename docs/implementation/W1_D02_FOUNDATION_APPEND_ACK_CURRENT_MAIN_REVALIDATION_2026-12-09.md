# W1 D02 — Foundation Append/Acknowledgement Current-Main Revalidation

**Date:** 2026-12-09  
**Inspected baseline:** `main` at `0903c8dc629a19a3c96404e2db99056622322e5f`  
**Scope:** Bounded source/test revalidation of the existing D02 append/commit acknowledgement proposal.  
**Status:** RECONCILIATION INPUT — NOT A DECISION, NOT AN ACCEPTED CONTRACT.

## 1. Purpose and authority boundary

This note refreshes the existing `W1_D02_TIA_FOUNDATION_AUDIT_APPEND_ACK_AND_READBACK_CONTRACT_PROPOSAL_2026-12-08.md` and `W1_FOUNDATION_AUDIT_EVENT_IDENTITY_ACK_CONTRACT_REVIEW_2026-12-09.md` against current main after the Foundation reference-adapter increments and Dashboard documentation merge.

It does not replace either proposal, select an acknowledgement API, resolve D02/D04/D05 policy, or authorize runtime/test/schema/API/permission/provider/credential/key/retention/export/deployment/production changes.

## 2. Current-main source revalidation

The following exact source blobs were fetched from `main`:

| Source | Blob SHA | Revalidated observation |
|---|---|---|
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | `RegistryRepository.append_audit(event) -> None`; filtered `list_audit_events` exposes correlation/resource filters only. `AuditEvent.event_id` is caller-supplied. |
| `src/group_foundation/sqlite_repository.py` | `5b95badc2d12d7492f082d2ff3977b5e0cc8c5ad` | SQLite inserts the supplied event ID, maps integrity conflicts, then updates the in-memory read model. `append_audit` does not itself begin/commit a transaction and returns no receipt. |
| `src/tia/agents/audit_sink.py` | `e9c66bb7acf0f890dd1426b55e566ae38d01b50e` | Each ToolBroker audit call constructs a fresh `tia-audit:{uuid4()}` event ID; optional `attempt_id` is reason metadata, not event identity. The sink returns no typed append result and performs no exact-event confirmation. |
| `src/tia/agents/tool_broker.py` | `0d20a6b58cc9facc01e9a8be3e4fd8a1f602d6d9` | ToolBroker retains the invocation claim when start-audit append raises, preventing same-key replay and adapter entry; terminal audit failure after execution remains a reconciliation boundary. |

### 2.1 Transaction and duplicate semantics

- A path-created SQLite repository uses autocommit for a standalone INSERT. When a repository transaction is already active, the append participates in that transaction; the outer transaction owner controls final commit/rollback.
- A caller-supplied SQLite connection retains its configured transaction behavior. Repository construction rejects an already-active supplied transaction.
- The audit table uses `event_id` as its primary key. A duplicate identity is rejected as a duplicate-record error; the current contract does not compare the full immutable event and return an idempotent same-content confirmation.
- `list_audit_events` has no exact `event_id` parameter, pinned snapshot, high-water mark, bounded cursor, expected count or terminal completeness proof. Its `occurred_at, rowid` ordering is local result ordering, not a cross-page completeness guarantee.
- Consequently, an append exception or lost outer-transaction acknowledgement cannot be classified generically as REJECTED or COMMITTED from the current Protocol.

## 3. Current test evidence and its limits

| Test source | Current evidence | What it does not prove |
|---|---|---|
| `tests/test_tia_foundation_audit_sink.py` — blob `4574d106f0e504577cb5a330770e45b5e504290a` | Four tests cover in-memory event mapping, optional attempt metadata, normal SQLite close/reopen persistence, and rejection of a non-Foundation Scope. | No append rejection, same-ID equality/conflict, append-then-error, lost-COMMIT acknowledgement, process restart after ambiguity, or exact-event read-back. |
| `tests/test_tia_foundation_authorizer.py` — blob `4bed8c0f19095d7022c1ccce031361d540abb35e` | A policy-bound integration regression uses a real ToolBroker, Foundation authorizer, concrete Foundation sink and SQLite repository; it verifies persisted `started` and `completed` events and worker/attempt provenance. | It does not establish stable Foundation event IDs across retry/restart, typed append acknowledgement, exact-event read-back, or role-only persisted actor acceptance. |
| `tests/test_strategy_company_provisioning.py` — blob `9f8daaa4ee4caeacc846773b4ad8a600064e38ff` | The Company Factory path now has SAVEPOINT cleanup quarantine, append failure rollback, and successful-COMMIT/lost-ack retry after Blueprint supersession. | These are Company Factory-specific reference-adapter guarantees, not a generic Foundation append receipt or exact-event read API. |

The source/test review is static inspection only. No tests were run by this documentation increment.

## 4. Reconciliation of the recent merged increments

- **PR #1242 / D02-W1-FND055-002:** implements nested SAVEPOINT cleanup quarantine in the SQLite reference adapter. It closes the characterized cleanup-failure edge for that adapter. It does not add generic typed append acknowledgement, stable event identity, exact-event lookup, independent durability or production conformance.
- **PR #1244 / D02-W1-FND074-002:** closes Company Factory retry-after-Blueprint-supersession and the in-transaction latest-version revalidation race, using the existing `(blueprint_id, blueprint_version)` intent key. This does not establish a generic Foundation append/commit receipt or make Company Factory's business-intent key a universal audit-event identity.
- **PR #1245:** records the bounded FND-074 closeout and next dependency.
- **PR #1239 / #1247:** add and document Dashboard Playwright browser E2E. They do not change Foundation append, transaction or audit-read behavior.

These increments improve bounded reference behavior but do not change the generic append-contract findings in §§2–3.

## 5. Open decisions — preserve owner boundaries

| Decision area | Required disposition | Current status |
|---|---|---|
| D02 — event identity | Distinguish logical invocation, attempt, semantic audit transition, Foundation event ID and correlation; decide stable allocation and retry/restart reuse. | OPEN / OPTIONS ONLY |
| D02 — immutable equality | Define all immutable fields and same-ID/same-content versus same-ID/different-content behavior. | OPEN |
| D02 — append result | Define COMMITTED / REJECTED / UNKNOWN evidence at the actual transaction owner; no COMMITTED before outer commit. | OPEN |
| D02 — exact read-back | Define authoritative exact-ID lookup, consistency, not-found semantics and conflict result. | OPEN |
| D02 — transaction ownership | Select repository-owned append, unit-of-work receipt, or explicitly source-specific ownership; do not silently infer one. | OPEN |
| D04 — source minimization | Decide the necessity, grammar, byte bounds, provenance, retention and access purpose for current reason/identity metadata. Existing exclusion of raw reason from witness metadata is not approval of source-record retention. | OPEN / PROPOSAL |
| D05 — actor/effect/action | Preserve policy-bound worker, role, principal and employee identities; retain exact producer/action eligibility boundaries. Role-only actor is not accepted for attributable-actor closure. | CONDITIONAL / FOLLOW-THROUGH OPEN |
| D01 — UNKNOWN operations | Define trusted incident/notification creation, ownership, escalation, quarantine and same-identity resolution. A local append exception is not an acknowledged incident. | ACCEPT-WITH-CONDITIONS FOR OPERATIONAL OBJECTIVES; IMPLEMENTATION OPEN |
| Architecture/Security | Review transaction, collision, replay, exact-scope, consistency and common-mode failure domains against the revised source-specific contract. | REVIEWED-WITH-BLOCKERS / FURTHER REVIEW REQUIRED |
| AD-040 | Independent challenge after the contract and evidence are reconciled. | NOT ASSIGNED / NOT STARTED |

The D01, D04, D05 and Architecture/Security rows are not interchangeable approvals. An internal self-review does not satisfy AD-040.

## 6. Safe next sequence

1. D02 records explicit alternatives and a decision request for the five linked technical questions: identity allocation, immutable equality, acknowledgement evidence, exact-event lookup and transaction ownership.
2. D04 resolves the source-record field/minimization conditions before identity inputs or reason fields are frozen.
3. D05 confirms the exact actor/action/effect policy inputs; no candidate action becomes witness-eligible by inference.
4. D01 completes the trusted UNKNOWN/incident handoff and operational ownership contract without selecting a provider or permission.
5. Architecture/Security reviews the revised, source-specific contract and concrete failure-domain assumptions.
6. AD-040 remains a separate independent assurance gate. Only after the required dispositions may a separately scoped implementation proposal be prepared.

No generic append API/schema/runtime implementation should proceed on the basis of this reconciliation note.

## 7. Status

The current-main review confirms that the existing D02 proposal remains technically relevant, but it is still **DRAFT / NOT ACCEPTED**. FND-055 and FND-074 have bounded SQLite reference-adapter remediations; neither closes the shared append/acknowledgement contract. FND-061 remains PARTIAL / OPEN. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED. Production readiness and the three mandatory production gates remain NOT PROVEN. TIA production integration remains after accepted W7.

**No runtime, test, schema, API, permission, provider, credential, key, retention, export, replay, restore, deployment or production behavior was changed.**
