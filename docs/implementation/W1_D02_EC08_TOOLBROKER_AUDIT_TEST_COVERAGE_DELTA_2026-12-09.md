# D02 W1 — EC-08 ToolBroker Audit Test-Coverage Delta

**Document ID:** D02-W1-EC08-TOOLBROKER-TEST-COVERAGE-005  
**Date:** 2026-12-09  
**Inspected main:** bf45719742796b4180770bcbf0ba04007fce9e00  
**Sources:** `src/tia/agents/tool_broker.py`, `src/tia/agents/audit_sink.py`, `tests/test_tia_tool_broker.py`, `tests/test_tia_foundation_audit_sink.py`  
**Related:** PR #1148 D05 role-only actor disposition; PR #1149 D02 append acknowledgement/read-back proposal; PR #1152 ToolBroker provenance; PR #1154 producer mapping; PR #1156 RFQ test coverage  
**Status:** TEST-SOURCE CHARACTERIZATION — DRAFT / NOT ACCEPTED

## 1. Purpose

This note separates ToolBroker behavioral tests, Foundation sink persistence tests, and end-to-end producer-to-persisted-event evidence. It records only inspected source/test assertions. Passing unit tests in separate layers do not prove identity continuity, append durability, or exact event history across the integrated path.

## 2. Existing ToolBroker test evidence

In `tests/test_tia_tool_broker.py`:

- `test_policy_bound_tool_audit_uses_worker_and_attempt_identity` invokes the broker with a policy-bound worker and asserts that the injected fake audit sink receives `actor_id=EMP-PRIMARY` and `attempt_id=attempt-123`. It does not use `FoundationRegistryToolAuditSink` or inspect a persisted Foundation AuditEvent.
- `test_unbound_tool_audit_preserves_role_id_as_role_reference` covers role-only actor selection in the fake audit sink. It does not prove the policy or governance acceptability of role-only attribution.
- `test_internal_write_records_start_and_completion` asserts fake-sink outcomes `started` then `completed`.
- `test_adapter_timeout_is_recorded_as_unknown_side_effect_outcome` asserts `started` then `outcome_unknown`.
- `test_final_audit_failure_after_tool_execution_requires_reconciliation` makes the fake sink append `completed` then raise; the broker raises a reconciliation-required error and the adapter has run once.
- `test_read_only_call_is_audited_and_completed_result_replays_without_second_call` asserts fake-sink outcomes `started`, `completed`, `idempotent_replay`; the adapter runs once.
- `test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay` simulates append-then-error for `started`. The test asserts the adapter is not called, the invocation claim remains `started`, and a same-key re-call is blocked.
- `test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract` simulates failure before fake append; it asserts no event was added, no adapter call occurred, the claim remains `started`, and retry is blocked pending reconciliation.
- Other tests cover capability denial, approval denial, stale lease, destination fencing, output contract mismatch, idempotency conflict and diagnostic logging boundaries. These do not by themselves establish Foundation append receipt or exact persisted-event completeness.

## 3. Existing Foundation sink test evidence

In `tests/test_tia_foundation_audit_sink.py`:

- `test_appends_payload_free_event_to_foundation_repository` checks one in-memory event's actor, action, Business scope key, outcome and payload-free reason.
- `test_records_policy_bound_attempt_identity_without_payload` checks that the optional attempt ID is present in the reason.
- `test_sqlite_foundation_repository_persists_audit_event_across_reopen` proves one normal event remains readable after closing and reopening the SQLite repository.
- `test_requires_a_foundation_scope_and_metadata` checks rejection of a missing/non-Scope value.

These tests call the sink directly with fixed values. They do not execute ToolBroker through the concrete sink in one integrated test, nor inject Foundation append rejection, append-then-error, outer transaction rollback or lost acknowledgement.

## 4. Source behavior relevant to the test boundary

The inspected `ToolBroker.invoke` path:

1. Builds audit metadata from `context.worker_id or context.role.role_id`, task/correlation/scope, tool, idempotency key, optional approval reference, payload digest and optional attempt ID.
2. Claims the invocation before writing the `started` audit event. If start audit raises, the claim is retained because the sink has no typed REJECTED-versus-UNKNOWN result; the adapter is not entered.
3. On a cached read result, appends `idempotent_replay` and returns the cached result.
4. After adapter entry, marks ambiguous failures `outcome_unknown`; after successful result validation, commits the invocation ledger before appending `completed`.
5. If the terminal audit append fails after successful execution, raises a reconciliation-required error; it does not undo the completed invocation or authorize another adapter call.
6. Passes `context.role.role_id` as adapter `actor_id`, even when the audit actor is the policy-bound worker ID. These are distinct identity representations.

The inspected `FoundationRegistryToolAuditSink.record_attempt` creates a fresh `tia-audit:{uuid4()}` event ID on each call, calls `append_audit` directly, and returns no typed acknowledgement. Its normal persistence test does not establish stable event identity across retries or exact-event read-back.

## 5. Integrated evidence still missing

The inspected tests do not establish:

1. One policy-bound ToolBroker invocation's worker/attempt identity survives through the concrete Foundation sink into the exact persisted event, with the correct task, tool, scope, correlation and payload digest.
2. Role-only and policy-bound actor forms remain distinguishable in persisted evidence without treating a role ID as a human principal.
3. Exact start/terminal event count and immutable content for one invocation across success, timeout, pre-provider denial, replay and restart.
4. The Foundation sink's behavior under append rejection, append-then-error, outer transaction rollback, lost acknowledgement or incomplete/stale read-back.
5. Whether an event appended before an outer transaction commits is later committed or rolled back, and how the caller learns that result.
6. Stable Foundation event identity or same-ID/same-content idempotency across a retried sink call; the current sink generates a new UUID per call.
7. Complete history evidence rather than a filtered event list that happens to return one matching record.

## 6. D02 test requirements (proposed)

After D02/D04 contracts and the applicable D05, Architecture/Security and Owner approvals authorize implementation, add focused tests that:

- run a real ToolBroker invocation against `FoundationRegistryToolAuditSink` and inspect the persisted Foundation events after repository reopen;
- assert actor, attempt, task/resource, tool, exact scope key, correlation, outcome and minimized reason for policy-bound and role-only cases separately;
- assert exact start/terminal event deltas and immutable event identity/content across success, replay, timeout and restart;
- inject append rejection, append-then-error, transaction rollback, lost acknowledgement and incomplete read-back at the concrete repository boundary;
- prove the invocation claim remains non-replayable when start or terminal audit acknowledgement is ambiguous;
- prove no fresh event ID or blind provider re-execution is created to resolve an ambiguous append;
- distinguish adapter actor identity from audit actor identity and preserve the unresolved D05 role-only disposition.

These are future test requirements, not evidence that the tests exist or that a specific runtime design is approved.

## 7. Status and non-authorization

This is test-source characterization only. It does not accept D02, D04 or D05, close FND-061, prove production runtime composition, or authorize runtime/test-code/API/schema/migration/permission/provider/credential/key/retention/export/deployment/replay/external-outreach changes.

**Status: DRAFT / NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.


## 8. Current-main integrated policy-bound persisted-event regression — 2026-12-09

The previous §5 item 1 is closed for the **policy-bound in-process reference path** by `tests/test_tia_foundation_authorizer.py::test_policy_bound_worker_claim_persists_authenticated_worker_as_foundation_tool_actor`.

The test uses a real `SQLiteAgentTaskStore`, `SQLiteTIAToolInvocationLedger`, `FoundationAgentCapabilityAuthorizer`, `ToolBroker` and `FoundationRegistryToolAuditSink`. It asserts:

- the worker claim and attempt are policy-bound, the Foundation-authenticated employee equals the claimed worker, and the task completes;
- the concrete Foundation repository contains exactly `started` and `completed` events for the exact task, correlation, Business scope and `tia.tool.invoke` action;
- both persisted events use the employee/worker ID as `actor_id` and include the exact attempt ID in the minimized reason;
- the adapter receives the distinct TIA role ID, not the worker ID;
- temporary Foundation sessions are revoked.

This closes only the in-process reference policy-bound worker/actor-continuity slice. It does not establish a concrete credential issuer/provider, production sink durability, typed append acknowledgement, exact-event read-back, role-only persisted-event semantics, effect-class persistence, task-scope provenance or production runtime composition. The test provider is a stub fixture; it is not an external credential issuer.

Role-only coverage remains limited to separate authorization/ToolBroker actor-selection tests. No integrated role-only execution through the concrete Foundation sink and persisted-event inspection was found in the bounded test census. The role-only actor remains a role label and is not accepted for attributable EC-08 closure under D05-W1-FND061-001.
