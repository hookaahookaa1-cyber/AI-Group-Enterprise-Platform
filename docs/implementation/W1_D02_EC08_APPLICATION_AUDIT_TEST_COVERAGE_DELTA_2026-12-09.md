# D02 W1 — EC-08 TIA Application Audit Test-Coverage Delta

**Document ID:** D02-W1-EC08-APPLICATION-TEST-COVERAGE-006  
**Date:** 2026-12-09  
**Inspected main:** 00e34309f02beb34bdb3759567374f9634a2e975  
**Sources:** `tests/test_tia_application.py`, `tests/test_tia_end_to_end.py`, `tests/test_tia_phase5_end_to_end.py`, and the previously characterized `TIAApplication._audit` producer  
**Related:** PR #1153 application provenance; PR #1154 producer mapping; PR #1155 RFQ authorization/source delta; PR #1156 RFQ test coverage; PR #1157 ToolBroker test coverage  
**Status:** TEST-SOURCE CHARACTERIZATION — DRAFT / NOT ACCEPTED

## 1. Purpose and boundary

This note records what the inspected TIA application tests assert about Foundation audit events and what remains unproven for D02 EC-08. The inspected tests use an `InMemoryRegistryRepository` for Foundation audit events while TIA commercial repositories use SQLite on a shared in-memory connection. This gives useful application-flow evidence, but it is not a durable Foundation audit persistence or append-acknowledgement test.

## 2. Authorization-focused application tests

In `tests/test_tia_application.py`:

- `test_actor_is_derived_from_trusted_context_and_audited` creates a trade request with a caller-supplied forged `created_by`, asserts the persisted creator is `EMP-001`, reads the request, and asserts that `tia.request.create` and `tia.request.read` occur in the in-memory Foundation audit action list.
- `test_forged_context_is_rejected_before_tia_write` asserts a forged `TrustedRequestContext` raises `AccessDeniedError` and the trade-request repository remains empty. It does not snapshot or assert the audit-event set/count after denial.
- `test_cross_business_read_is_denied_by_foundation_scope` asserts a cross-business read raises `RecordNotFoundError`. It does not assert whether a denial audit event was or was not appended.

These assertions establish trusted-context actor derivation for the tested create path and action membership for create/read. They do not assert exact event counts, complete event fields, or append failure behavior.

## 3. Commercial end-to-end application test

In `tests/test_tia_end_to_end.py`, `test_request_to_sourced_candidate_to_evidence_backed_verification` exercises request creation, discovery, counterparty creation, website inspection, evidence-backed verification and unsafe-URL/unsupported-adapter denial paths.

At the end it converts the in-memory Foundation audit events to an action set and asserts membership of:
- `tia.request.create`
- `tia.discovery.run`
- `tia.counterparty.create`
- `tia.website.inspect`
- `tia.verification.record`

The test does not assert exact counts or ordering for those events, bind each event to the corresponding request/counterparty/evidence record, or inspect event ID, actor, scope key, outcome, timestamp, reason or correlation ID. It does not assert audit behavior for the unsafe URL and unsupported adapter denial paths.

## 4. Phase 5 end-to-end application test

In `tests/test_tia_phase5_end_to_end.py`, `test_rfqdraft_approval_offer_analysis_and_risk_review_flow` exercises request/counterparty/evidence/RFQ creation, RFQ submission for approval, offer intake, commercial analysis and risk review.

It asserts business outputs including RFQ `READY_FOR_APPROVAL`, Foundation approval request `submitted`, employee-derived analyst/reviewer IDs and commercial-analysis results. It then asserts action-set membership for:
- `tia.request.create`
- `tia.counterparty.create`
- `tia.evidence.add`
- `tia.rfq.create`
- `tia.rfq.submit_for_approval`
- `tia.offer.receive`
- `tia.analysis.run`
- `tia.risk.review`

This is membership evidence only. It does not assert exact event count/order, per-event resource identity, event field values, append receipt, durable read-back or the absence of duplicate audit events on RFQ re-submission. RFQ approval request status is a separate EC-03 record and does not establish external RFQ delivery.

## 5. Cross-test evidence limitations

Across the inspected tests:

1. Foundation audit events are collected in an in-memory repository; the tests do not close/reopen a durable Foundation audit store.
2. Assertions generally check action membership, not exact event count, uniqueness, order or complete per-event immutable content.
3. No test injects Foundation `append_audit` rejection, append-then-error, transaction rollback, lost acknowledgement or incomplete/stale exact-event read-back.
4. The authorization test proves the tested request creator is the authenticated employee, but the action-membership assertions do not independently bind every audit event's actor to the authenticated employee.
5. The tests do not assert exact `scope_key`, `resource_type`, `resource_id`, `occurred_at`, `outcome`, `reason` or `correlation_id` values on each EC-08 event.
6. The tests do not establish an event-to-business-operation correlation chain or a complete producer action history.
7. Denial-path assertions prove selected business writes are prevented, but do not characterize whether audit append is attempted, succeeds, fails, or preserves the denial outcome.
8. The Phase 5 test verifies Foundation approval-request submission and RFQ readiness; it does not prove an outbound dispatch occurred.

## 6. D02 test requirements (proposed)

After D02/D04 contracts and applicable D05, Architecture/Security and Owner approvals authorize implementation, add focused tests that:

- assert exact event deltas, event order and immutable fields for each covered application operation;
- bind authenticated actor, action, resource identity and business scope to the same operation using trusted source evidence;
- cover authorization denials and distinguish denial outcome from audit append status;
- inject append rejection, append-then-error, rollback and lost acknowledgement at the actual Foundation repository boundary;
- verify durable event read-back after repository reopen and prove exact-event completeness semantics;
- assert already-ready RFQ re-submission behavior and event delta explicitly;
- keep EC-03 approval-request status, EC-08 audit append status and any external RFQ dispatch as distinct state/evidence classes.

These are proposed future tests, not evidence that the tests exist or that a runtime design is approved.

## 7. Status and non-authorization

This note is test-source characterization only. It does not accept D02 or D04, amend D05, prove production runtime composition, or authorize runtime/test-code/API/schema/migration/permission/provider/credential/key/retention/export/deployment/dispatch/external-outreach changes.

**Status: DRAFT / NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
