# D02 W1 — EC-08 RFQ Audit Test-Coverage Delta

**Document ID:** D02-W1-EC08-RFQ-TEST-COVERAGE-DELTA-004  
**Date:** 2026-12-09  
**Inspected main:** 7a38b0006732e4f06dd0027fda450851aebf863d  
**Sources:** `tests/test_tia_phase5_application.py`, `tests/test_tia_phase5_end_to_end.py`, `src/tia/application.py`  
**Related:** PR #1154 producer mapping; PR #1155 RFQ authorization and audit sequencing  
**Status:** TEST-SOURCE CHARACTERIZATION — DRAFT / NOT ACCEPTED

## 1. Purpose

This addendum distinguishes existing RFQ functional coverage from evidence needed to close D02 append durability, event completeness, and partial-progress questions. It records inspected test assertions only. It does not propose that a passing functional test proves durable audit delivery.

## 2. Existing test evidence

### 2.1 `test_rfq_submission_creates_and_links_foundation_approval_request`

In `tests/test_tia_phase5_application.py`, the test:
- creates a trade request, counterparty and RFQ;
- calls `submit_rfq_for_approval_as`;
- asserts the RFQ status is `READY_FOR_APPROVAL`;
- asserts approval reference `APR-RFQ-RFQ-P5-001`;
- asserts the in-memory Foundation approval request is `submitted` and has action `tia.rfq.dispatch`;
- calls the same method again and asserts the returned RFQ equals the first submitted RFQ.

The second call exercises the already-ready early-return path. The test does **not** snapshot or assert the number/content of Foundation AuditEvents before and after the second call. It therefore does not independently assert that the early return emits no duplicate `tia.rfq.submit_for_approval` event.

### 2.2 `test_rfq_submission_fails_closed_without_owner_authority_rule`

The same test module removes the approval authority rule, expects `AccessDeniedError`, and asserts the local RFQ remains `DRAFT`. It does not assert the audit-event set/count or establish an append failure boundary.

### 2.3 End-to-end action-set assertion

`tests/test_tia_phase5_end_to_end.py` asserts that the final Foundation audit action set includes `tia.rfq.submit_for_approval` among the expected actions. A set-membership assertion proves at least one event with that action exists in the scenario; it does not prove exact event count, uniqueness, event-to-RFQ correlation, append acknowledgement, or commit durability.

## 3. What the current tests do not establish

The inspected tests do not establish:
1. Exact no-new-event behavior on the already-ready early return.
2. Stable event identity or idempotent duplicate handling across retry/restart.
3. The persisted state after approval request submission succeeds but RFQ save/audit append fails.
4. Append rejection versus append-then-error versus lost acknowledgement.
5. Outer transaction commit/rollback ownership and exact event read-back.
6. That a caller-visible exception after read or adapter execution means no data access or external side effect occurred.
7. That the EC-08 audit event means external RFQ delivery; source action is submission-for-approval only.

## 4. D02 test requirements (proposed)

When the relevant D02/D04 contracts and owner/security approvals authorize implementation, add focused tests that:
- snapshot audit events around the repeated already-ready call and assert exact expected event delta;
- assert event immutable content and identity for one logical transition;
- inject approval-request success followed by local RFQ save failure and inspect both stores after restart;
- inject append rejection, append-then-error, transaction rollback, lost acknowledgement and incomplete read-back;
- prove that an ambiguous append does not create a fresh event ID or trigger blind re-submission;
- distinguish approval-request state, RFQ lifecycle state, audit append state and any external dispatch state;
- assert read/adapter side effects independently from audit append outcome.

These are requirements for future authorized tests, not evidence that those tests currently exist or that a specific implementation is approved.

## 5. Status and non-authorization

This is a test-source characterization only. It does not close D02, accept the EC-08 producer mapping, amend D05, or authorize runtime, test-code, API, schema, migration, permission, provider, credential, key, retention/export, deployment, replay, external outreach or RFQ dispatch changes.

**Status: DRAFT / NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
