# W1 A7 — Foundation Audit-History Read and Completeness Current-Main Reconciliation

**Status:** OWNER-ONLY FILTERED READ EXISTS; COMPLETE-HISTORY / CROSS-STREAM PROOF OPEN  
**Original inspected main:** 52b841a81da89e9da6b1c3965d6460d6f5516618  
**Revalidated current main:** 7f78c3578f0bd054fbc7f84fe25f6b8418167dc3 (2026-12-09)  
**Related:** D05-W1-EC05-001; W1_D05_EC05_EVIDENCE_RECORDS_AUDIT_HISTORY_DECISION.md; W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md; AD-040

## 1. Authorized read facade

FoundationApplication.audit_history_as_owner:
1. Calls _trusted_employee_id(context).
2. Checks context.principal.principal_id equals the enrolled Owner principal.
3. Appends an AuditEvent with action audit_history.read, actor_id=employee_id, resource_type=audit_history, resource_id equal to the requested resource filter or "*", scope_key=governance:audit and outcome allowed/denied.
4. Denies non-Owner callers after recording the denial.
5. Returns the filtered audit_history repository query only to the enrolled Owner.

The lower-level FoundationApplication.audit_history method accepts optional correlation_id, resource_type and resource_id filters but has no request context or authorization. It is an internal trusted query helper, not an authorization facade and not a public API.

## 2. Repository read contract

RegistryRepository.list_audit_events accepts only correlation_id, resource_type and resource_id. It does not accept event_id or scope filters and has no bounded limit, cursor, snapshot token, high-water mark, declared total count or completeness assertion.

InMemoryRegistryRepository sorts by occurred_at. SQLiteRegistryRepository uses ORDER BY occurred_at, rowid. These provide deterministic ordering within the current adapter result, but not a stable cross-page snapshot or a complete-history proof boundary.

The SQLite audit_events table stores the Foundation AuditEvent fields and event_id primary key. It does not carry source stream/epoch, monotonic sequence, event-class/schema ID, witness intent/receipt or independent checkpoint linkage.

## 3. Existing test coverage

tests/test_audit_history.py covers:
- correlation reconstruction across Group/Company/Business resources;
- composable resource filters with an operation filter;
- persistence after SQLite database reopen;
- empty result for an unknown correlation ID.

Owner-only/denied access is exercised separately in trusted-identity and session-administration tests. This does not prove pagination, snapshot pinning, complete enumeration, cross-stream history, export integrity or retention compliance.

## 4. Point read-back is not complete history

SQLiteModelUsageAuditOutboxRelay uses list_audit_events(resource_type, resource_id) to find one expected event_id and compare immutable event content. This is point-event read-back for that relay, not a general complete-history API or witness receipt.

Foundation history contains only Foundation AuditEvent records actually appended to that repository. It does not automatically include SecretAccessAuditEvent, PreparedGroupToolAuditEvent, unrelayed TIA source outboxes, provider-native receipts or every source event from every subsystem.

The Foundation-to-Group-Tool witness path and complete-history manifest/checkpoint linkage are separate gaps.

## 5. D05 policy boundary

D05-W1-EC05-001 includes audit_history.read as a bounded policy-class action and is APPROVE-WITH-CONDITIONS only. It does not approve an export/download permission, schema, new API, witness provider, retention rule or production implementation. Do not infer export authority from Owner-only read.

## 6. Disposition and remaining evidence

Retain the existing Owner-only facade and the internal raw query helper separation. Do not add pagination, export, snapshot or cross-stream history API until D02/D05/D04 define stable cursor/snapshot/high-water/completeness, exact-scope filtering, actor/access logging, immutable source correlation, retention and independent evidence requirements.

A7 remains PARTIALLY EVIDENCED / OPEN. Required evidence:
1. Complete event-source inventory and cross-stream inclusion/exclusion semantics.
2. Stable snapshot/cursor and high-water boundary with declared count and terminal completeness proof.
3. Append/read acknowledgement and same-event identity.
4. Exact-scope authorization for every caller.
5. Tamper-evident manifest/checkpoint/recovery linkage.
6. Retention/deletion controls and D01/D02/D04/Architecture-Security/AD-040 review.

No code or tests were changed in this source reconciliation. The latest exact-head Final Enterprise Batch on PR #1094 passed 1,007 tests (run 48070347892); this is prior CI baseline evidence only.

No new read/export API, permission, provider, retention rule, schema, external action, deployment or production activation is authorized. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.

## 7. Current-main revalidation — 2026-12-09

Revalidated the A7 findings against current main `7f78c3578f0bd054fbc7f84fe25f6b8418167dc3`.

### 7.1 Current source hashes and unchanged query boundary

| Source | Current-main blob SHA | Confirmed behavior |
|---|---|---|
| `src/group_foundation/application.py` | `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a` | `audit_history_as_owner` remains the trusted Owner-only facade; direct `audit_history` remains a lower-level filter helper. |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | `list_audit_events` still accepts only correlation_id, resource_type and resource_id. |
| `src/group_foundation/sqlite_repository.py` | `2f162280d7d5aad8142144e84b4416258752330c` | SQLite query still orders by `occurred_at, rowid`; no cursor, pinned snapshot, high-water, count or terminal completeness result. |
| `tests/test_trusted_identity.py` | `fca3d7502fdec1f690d6fe4a7cb049b223c6bb7c` | Owner and non-Owner facade tests remain; a dedicated test characterizes denial replacement when the history audit append fails. |
| `tests/test_audit_history.py` | `2177ea7674a0ac4ddb48ad3db21cffdb85e72cf4` | Filter composition and SQLite reopen persistence remain reference tests; no pagination/completeness proof. |
| `tests/test_session_administration_atomicity.py` | Current-main source inspected | Confirms a successful Owner history-read event commits before the facade returns and survives repository reopen. |

### 7.2 Denial append failure is a distinct A10 exception

The current `audit_history_as_owner` path calls `_append_audit_in_transaction` directly before it raises the non-Owner denial. That helper wraps the repository append in a transaction and propagates append exceptions. It does **not** call the newer `_append_denial_audit` helper used by `AccessController.require` and `ScopedAccessMixin.require_scope`.

The current test `test_audit_history_append_failure_replaces_non_owner_denial` explicitly proves that an append exception replaces the intended `AccessDeniedError` on this path. The A10 denial-preservation fix for the scoped/legacy authorization paths must therefore not be generalized to audit-history access. This is a separate, known denial producer and should be handled only under the accepted D01/D02 failure-precedence contract; this documentation update does not change behavior.

### 7.3 Reachability and interpretation

A bounded current-main code search found the lower-level `audit_history` helper used by `audit_history_as_owner` and by internal tests; no external API route or service composition invoking it directly was identified in that search. This is bounded search evidence, not a formal proof that no dynamic or out-of-repository caller exists. Keep the call-site census open and do not describe the helper as an externally exposed bypass.

The Owner facade still appends `audit_history.read` before executing the filtered query. Therefore:
- an allowed event is evidence of an access decision/attempt, not proof that query results were returned or complete;
- a query failure after the append does not erase the access event and must not be interpreted as successful history delivery;
- the access event still records neither declared purpose nor the full filter set, and `governance:audit` remains an opaque fixed scope key rather than exact Group/Company/Business binding;
- no export/download producer or permission is inferred.

### 7.4 Current disposition

A7 remains **OWNER-ONLY FILTERED READ EXISTS / COMPLETE-HISTORY AND CROSS-STREAM PROOF OPEN**. The current-main review adds a concrete denial-preservation gap for `audit_history.read` append failure. It does not approve a new permission, API, purpose code, export, pagination contract, retention rule, schema, witness/recovery bridge or runtime fix. Tests were inspected, not executed by this documentation increment.

