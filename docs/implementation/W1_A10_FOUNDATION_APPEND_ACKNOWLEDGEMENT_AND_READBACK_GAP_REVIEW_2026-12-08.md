# W1 A10 — Foundation append acknowledgement and same-event read-back gap review

**Date:** 2026-12-08  
**Scope:** Bounded source/contract review of Foundation `RegistryRepository.append_audit`, its in-memory and SQLite reference implementations, the existing filtered read method, and the TIA-specific append-or-confirm relays/tests.  
**Status:** SOURCE REVIEW COMPLETED FOR THIS BOUNDED QUESTION; GENERIC FOUNDATION LOST-ACK CONTRACT NOT ESTABLISHED; OPEN.  
**Authority:** Documentation/source reconciliation only. This record does not approve an API, schema, adapter, runtime fix, test execution or production action.

## 1. Executive determination

The current Foundation contract does not define a three-way append outcome. `RegistryRepository.append_audit(event)` returns `None`; it has no typed COMMITTED / REJECTED / UNKNOWN receipt, no explicit append-transaction ownership result, and no dedicated same-event resolution operation.

The `AuditEvent` value supplied to append does contain a caller-provided `event_id`. Both inspected adapters enforce duplicate identity locally (in-memory by scanning the list; SQLite through the `audit_events.event_id` primary key). This is useful identity material, but the generic Protocol does not require callers to derive/reuse a stable identity across retries, and it does not provide an event-ID lookup method or define read-after-unknown semantics.

The existing TIA reconciliation and model-usage relays implement narrower, producer-specific append-or-confirm flows. They derive deterministic destination event IDs, use `list_audit_events` filtered by resource fields and scan the returned events for the exact event ID, then compare immutable event fields before acknowledging their own source outboxes. Focused test cases model commit-then-response-loss and unavailable/ambiguous read-back. These are TIA relay behaviors and test definitions, not a general Foundation append contract or proof of production adapter consistency. Tests were inspected, not executed.

**A10 consequence:** definite append rejection can be characterized with a test double that raises before persistence. A simulated commit-then-lost-response can be tested at a specific adapter/relay boundary only when that adapter's transaction and read-back behavior are explicitly in scope. It is not currently a portable Foundation `RegistryRepository` conformance test. Until a Foundation-specific contract defines stable identity, append acknowledgement, transaction ownership and same-event resolution, the generic lost-ack case remains REQUIRED / NOT EXECUTABLE AS GENERIC FOUNDATION CONFORMANCE.

## 2. Exact source observations

### 2.1 Protocol and event identity

Source: `src/group_foundation/repository.py`.

- `AuditEvent` carries `event_id`, actor/action/resource/scope/outcome/reason, timestamp and correlation ID.
- `RegistryRepository.append_audit(self, event: AuditEvent) -> None` declares no result.
- `RegistryRepository.list_audit_events` accepts only optional `correlation_id`, `resource_type` and `resource_id`.
- There is no event-ID filter, scope filter, bounded limit, cursor, snapshot token, high-water mark, completeness assertion or dedicated exact-event lookup in this Protocol.
- The event model's `event_id` is caller-supplied data. The Protocol does not itself specify stable derivation, retry reuse, duplicate-resolution semantics or the exact immutable fields that a caller must compare.

### 2.2 In-memory reference adapter

Source: `src/group_foundation/repository.py`, `InMemoryRegistryRepository.append_audit` and `list_audit_events`.

- Append scans the in-memory audit list for an equal `event_id`; a duplicate raises `DuplicateRecordError`; otherwise the event is appended and the method returns `None`.
- The in-memory `transaction()` context manager is explicitly immediate and provides no rollback or durability boundary.
- Listing can narrow by correlation/resource type/resource ID and sorts by `occurred_at`; it does not offer event-ID lookup or snapshot/completeness semantics.
- This adapter is documented in source as unit-test/early-domain-validation only, not durable production system-of-record storage.

### 2.3 SQLite reference adapter and transaction boundary

Source: `src/group_foundation/sqlite_repository.py`.

- A repository-owned connection is created with `isolation_level=None`; SQLite therefore uses autocommit for standalone statements. When a caller has opened a transaction, `append_audit` participates in that existing connection transaction.
- `append_audit` executes an INSERT into `audit_events`, maps integrity/duplicate failures, then updates the in-memory read model through `super().append_audit(event)`. The append method itself does not open or commit a transaction and returns `None`.
- The SQLite `event_id` column is the table primary key. A duplicate-key exception identifies the duplicate ID, but the repository contract does not convert that into an exact-content confirmation.
- `list_audit_events` applies only correlation/resource-type/resource-ID filters and orders by `occurred_at, rowid`. It returns a tuple, not a pinned snapshot or authenticated complete enumeration.
- The repository transaction context manager begins/commits only when it owns the transaction; nested calls join the caller's transaction. On an exception while its owned transaction remains active, it rolls back and refreshes its in-memory read model.
- Consequently, whether an INSERT is committed when the caller receives control depends on the surrounding transaction boundary. The generic append method does not report whether it committed, joined an outer transaction, or left commit responsibility to its caller.

No production database/provider decision follows from these SQLite reference semantics.

## 3. Existing TIA append-or-confirm is a narrower exception

The bounded review also inspected:

- `src/tia/agents/reconciliation_outbox.py`
- `src/tia/agents/model_usage_audit.py`
- `tests/test_tia_reconciliation_outbox.py`
- `tests/test_tia_model_usage_audit.py`

Observed implementation pattern:

1. The producer-specific source outbox supplies/fixes the logical identity and immutable metadata.
2. The relay constructs a deterministic Foundation `event_id`.
3. It calls Foundation `append_audit`.
4. On an ordinary append exception, it uses `list_audit_events` with resource-type/resource-ID filters and scans for the exact event ID.
5. It compares the event's immutable fields; an exact match can confirm delivery for that relay. Missing/unavailable/ambiguous read-back leaves the source outbox pending; a conflicting same-ID event is not acknowledged.
6. The source outbox acknowledgement occurs only after append or exact-match confirmation, under that producer's own acknowledgement contract.

The existing test files contain focused scenarios including:
- reconciliation append commits then response is lost, followed by exact confirmation before acknowledgement;
- reconciliation read-back unavailable after ambiguous append, leaving the outbox pending until retry;
- model-usage SQLite commit then lost response, followed by exact confirmation;
- model-usage verification/read failure remaining pending;
- conflicting or ambiguous same-ID read-back not being acknowledged.

These tests demonstrate that selected TIA relay code is written to model the failure window using its concrete deterministic event identity and filtered-list scan. They do **not** establish that every Foundation producer uses stable IDs, that all adapters provide equivalent read-after-write guarantees, that the DB engine itself can distinguish an uncertain COMMIT result, or that Foundation has a general typed append receipt. They were inspected only; no tests were run in this review.

## 4. Outcome matrix — what can and cannot be claimed

| Situation | Current generic Foundation contract | Bounded evidence / limitation |
|---|---|---|
| Definite rejection before persistence | Can surface an exception, but no typed REJECTED result | A test double raising before storing characterizes this path only |
| Append returns normally | Method returns `None` | Does not tell caller whether it committed independently or joined a caller transaction |
| Commit may have occurred but response is lost | No generic UNKNOWN result or resolution operation | Specific TIA relays model this with deterministic IDs and filtered read-back; not a universal repository guarantee |
| Same ID already exists | Duplicate error in both inspected adapters | Duplicate alone does not prove exact same content; caller-specific comparison is required |
| Read-back finds exact event | Filtered list can return candidates; caller scans and compares | No exact event lookup, snapshot token, stable read-after-unknown guarantee or completeness proof in the Protocol |
| Read-back finds no event | Filtered list returns no matching row in that read | Absence is not proof of non-commit without a defined consistency/snapshot guarantee and complete relevant query |
| Read-back unavailable/incomplete | Exception or incomplete caller observation | Must remain UNKNOWN; no blind retry, new identity or source acknowledgement |

## 5. D02 relationship and precise gap

The existing D02 GAP-06/GAP-07 source-specific contract proposal already states that timeout, lost response, unavailable read-back, incomplete history or unresolved commit are UNKNOWN; retries must retain the same source identity and exact fingerprint; and no blind retry or source acknowledgement may follow an unknown result.

That is a policy-level requirement, not an implementation of Foundation append semantics. The proposal's future-state model distinguishes `SOURCE_COMMITTED`, `SOURCE_NOT_COMMITTED` and `SOURCE_UNKNOWN`, but the inspected Foundation Protocol does not currently expose evidence sufficient to set those states reliably for every producer/adapter.

The D02 proposal also requires exact same-identity resolution and authenticated evidence. The current Foundation filtered-list method is not a complete-history or authenticated lookup contract. Existing TIA relay code's scan is useful bounded behavior, but cannot be silently generalized to unrelated producers or future adapters.

## 6. Minimum contract decisions required before generic lost-ack conformance

A future Foundation-specific contract must resolve, without presuming a new API shape:

1. **Identity:** which producer supplies the stable event ID; when it is created; how the same identity is retained across retries; and how ID reuse with different immutable content is classified.
2. **Append outcome:** the evidence that distinguishes definite pre-commit rejection, committed append with acknowledgement, and commit/acknowledgement UNKNOWN.
3. **Transaction ownership:** whether append owns a transaction, joins a caller-owned transaction, or has an explicitly reported deferred commit boundary.
4. **Same-event resolution:** how a caller queries the exact event identity, how all immutable fields are compared, and what consistency/snapshot guarantee makes a positive or negative result meaningful.
5. **Adapter conformance:** how each adapter models response loss after commit, read-back outage, duplicate identity, conflicting content, caller-owned transaction rollback, and restart/reopen.
6. **Caller semantics:** how the original denial/result is preserved while the audit append outcome is separately represented; how UNKNOWN blocks blind replay/false acknowledgement without blocking routine authorized reads or commercial collaboration.

Do not infer that an exception means NOT_COMMITTED. Do not infer that an empty filtered read means NOT_COMMITTED. Do not treat a duplicate-key error alone as exact-match confirmation. Do not retrofit the TIA relay's producer-specific semantics as a universal Foundation contract.

## 7. Non-authorization and status

- No runtime, API, schema, migration, table, event identity, permission, provider, credential, key, retention, notification, export, replay, restore, deployment or production behavior changed.
- No new queue, second effect journal, parallel incident path or low-level inbox substitute is proposed.
- No tests were run. Test definitions were inspected only.
- SQLite remains a reference adapter, not a production persistence decision.
- This review does not close A10, GAP-06, GAP-07 or W1/#521 and does not authorize implementation.
- W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; the three mandatory production gates remain NOT PROVEN; TIA production integration remains after accepted W7; PR #1067 remains Draft.

**Disposition:** FOUNDATION GENERIC APPEND ACKNOWLEDGEMENT / SAME-EVENT RESOLUTION CONTRACT GAP CONFIRMED. TIA-SPECIFIC RELAY RECOVERY PATTERNS PARTIALLY EVIDENCED IN SOURCE AND TEST DEFINITIONS ONLY. A10 LOST-ACK GENERIC CONFORMANCE REMAINS OPEN / NOT EXECUTABLE UNTIL CONTRACT AND ADAPTER SEMANTICS ARE ACCEPTED.
