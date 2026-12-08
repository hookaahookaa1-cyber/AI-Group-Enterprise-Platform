# D02 W1 — EC-08 TIA Application RFQ and Authorization Source Delta

**Document ID:** D02-W1-EC08-APP-SOURCE-DELTA-003  
**Date:** 2026-12-09  
**Inspected main:** d98f1e5f78bf747b4ffa1196807452661478ca13  
**Source:** `src/tia/application.py`  
**Related:** D02-W1-EC08-PRODUCER-MAP-002 (PR #1154); D04 TIA application provenance proposal; D02 cross-class reconciliation  
**Status:** SOURCE CHARACTERIZATION ADDENDUM — DRAFT / NOT ACCEPTED

## 1. Purpose and boundary

This addendum records narrow current-main details in the TIA commercial application path that sharpen the EC-08 producer map. It does not claim a repository-wide census, accept D02, change D05, or authorize runtime/API/schema/production work.

## 2. Permission identifiers are not audit action identifiers

The application passes permission strings to `_authorize` / `_authorize_business`, while `_audit` receives a separate action string. These values must be inventoried independently.

Observed RFQ submission path:
- Authorization permission: `tia.rfq.submit`.
- TIA Foundation AuditEvent action, on the non-early-return path: `tia.rfq.submit_for_approval`.
- Foundation approval-request action: `tia.rfq.dispatch`.

These are three distinct identifiers serving different purposes. In particular:
1. `tia.rfq.submit` is the permission checked by the TIA application.
2. `tia.rfq.submit_for_approval` is the EC-08 application audit action.
3. `tia.rfq.dispatch` is the action stored on the EC-03 Foundation approval request.

The EC-03 approval action is not an EC-08 delivery event and is not evidence of an outbound message, supplier receipt, or dispatch completion. D02 source inventories must not conflate permission catalogues with emitted audit actions.

## 3. RFQ submission sequencing and idempotent early return

The current `submit_rfq_for_approval_as` sequence is:

1. Require configured RFQ repository.
2. Authorize using `tia.rfq.submit`.
3. Read the RFQ for the supplied Business.
4. If status is already `ready_for_approval` and an approval request ID is present, return the RFQ immediately.
5. Otherwise derive `APR-RFQ-{rfq_id}`, then create/submit or validate/reuse the Foundation approval request using `tia.rfq.dispatch`.
6. Transition the RFQ to `ready_for_approval`.
7. In a Foundation repository transaction, save the RFQ with expected version and append `tia.rfq.submit_for_approval`.

Consequences:
- The already-ready early-return path emits no `tia.rfq.submit_for_approval` event in this method.
- Foundation approval-request creation/submission or reuse checks occur before the transaction that saves the RFQ and appends the EC-08 event.
- The approval request and the RFQ transition/audit append therefore do not have one demonstrated atomic transaction boundary in this method.
- A failure after approval-request submission but before the RFQ save/audit transaction can leave approval state advanced while the RFQ transition is not committed.
- A failure during the final transaction can leave the approval request already submitted while the RFQ save and EC-08 append roll back or become ambiguous according to the repository transaction outcome.
- The current event action describes submission-for-approval, not external RFQ delivery.

D02 must model these states separately and fault-test partial progress. It must not infer a single atomic approval-plus-RFQ transaction from the final local transaction block.

## 4. Read-after-access and authorization boundary reminders

The application read methods obtain the requested record/list before calling `_audit`. Examples include trade-request read, counterparty read, RFQ read, and offer listing. If the subsequent audit append fails, the read has already occurred; caller-visible read failure does not prove that no data was accessed.

The `_authorize_business` helper first resolves the Business from the Foundation repository. If it is absent, it calls `check_business_access_as`; otherwise it constructs the exact Group/Company/Business `Scope` from the resolved registry record and delegates to `_authorize`. The returned audit actor is `context.principal.employee_id`.

This is source behavior, not proof of complete denial-event coverage, transaction coupling, or production composition. Local pre-service rejection branches and Foundation authorization denials must remain mapped to their authoritative source or explicitly UNKNOWN; do not fabricate an EC-08 application event where `_audit` was not reached.

## 5. D02 follow-up requirements

1. Maintain separate inventories for permission identifiers, emitted Foundation audit actions, and Foundation approval-request actions.
2. Add a test for the RFQ already-ready early return and record its audit behavior explicitly.
3. Inject failure after approval-request submission but before RFQ save/audit; inspect both records after restart.
4. Inject RFQ save/audit append rejection, append-then-error, outer commit rollback and lost commit acknowledgement.
5. Assert that no EC-08 event or status implies external dispatch or supplier receipt.
6. For every read path, test successful data access followed by audit append failure; distinguish data-access outcome from audit delivery.
7. Prove exact Business scope and authenticated employee actor through the concrete Foundation context and configured repository; retain the distinction from ToolBroker worker/role actor values.

## 6. Status and non-authorization

This is a bounded source characterization only. It does not close D02-X-06, accept the EC-08 producer map, amend D05, or approve a new event/action/permission. It authorizes no runtime, API, schema, migration, permission, provider, credential, key, retention/export, deployment, replay, external outreach, RFQ dispatch or production operation.

**Status: DRAFT / NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
