# FND-074 — Company Provisioning Event: Current-Main Transaction and Fault Gap

**Date:** 2026-12-08  
**Baseline:** current `main` after PR #1140  
**Status:** PARTIAL SOURCE / LOCAL TRANSACTION CHARACTERIZATION — D02 APPEND / ACK / RETRY / RECOVERY GATES OPEN  
**Related:** D05-W1-EC07-001; FND-074 in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`; §2.6 of `W1_D02_UNRESOLVED_FOUNDATION_PRODUCER_ROW_CLOSURE_QUEUE_2026-12-08.md`; `W1_D05_EC07_WORKFLOW_TASK_OUTPUT_DECISION.md`.

## 1. Source boundary

This note updates the bounded source/test characterization of `CompanyProvisioningApplicationService.provision` in `src/group_operating_systems/strategy/company_provisioning.py`. It does not change the EC-07 action boundary, grant witness eligibility, or authorize a new idempotency field, schema, API, runtime behavior, or production composition.

The exact action remains `company_factory.provision`, an EC-07 action approved only within D05-W1-EC07-001's bounded Company Factory operational workflow boundary. It is distinct from the two EC-06 registry creation events emitted by the proposed-platform-Company path, and from the EC-03 Owner approval request/final decision. It does not imply legal formation, permission grants, workforce/system provisioning, deployment, spend, or launch.

## 2. Current source sequence

### 2.1 Composition invariant

The service constructor rejects composition unless:

- `foundation_application.repository.connection` is a `sqlite3.Connection`;
- the blueprint repository's `connection` is the exact same object; and
- the provisioning repository's `connection` is the exact same object.

This proves an object-identity requirement at this constructor boundary. It does not by itself prove that the connection is the deployed production database or that the service is production-composed.

### 2.2 Pre-transaction validation and retry lookup

`provision()` first derives the employee via `foundation._require_owner_context(context)`, reads the blueprint and latest version, requires DRAFT status and required proposed names, then reads the provisioning ledger by `(blueprint_id, blueprint_version)`.

- If a prior row exists with the same approval request ID, it returns the prior record before re-verifying the approval or appending another event.
- If a prior row exists with a different approval request ID, it raises `CompanyProvisioningConflict`.
- If no prior row exists, it derives the exact approval scope/evidence reference and verifies the exact Owner approval before opening the transaction.

### 2.3 Transaction-owned sequence

Inside `foundation.repository.transaction()`, the service rechecks the prior provisioning row and the Owner approval, then:

1. Creates the Company and Business registry rows for a proposed platform Company, or creates the Business under the existing Company.
2. Creates the `CompanyProvisioningRecord` with a new `PRV-{uuid}` provisioning ID and status `registered_planned`.
3. Appends the Foundation `AuditEvent` last.

The exact event tuple is:

- `event_id=f"audit:company-provisioning:{record.provisioning_id}"`
- `actor_id=employee_id` returned by the Owner-context check (employee identity, not the Owner principal ID used in the approval record)
- `action="company_factory.provision"`
- `resource_type="company_provisioning"`
- `resource_id=record.provisioning_id`
- `scope_key=scope_key` derived from the blueprint's approved Group or Company scope
- `outcome=record.status.value` (`registered_planned`)
- `reason=f"Blueprint {blueprint_id}@{version} provisioned under Owner approval {approval_request_id}"`
- `occurred_at=record.created_at`
- `correlation_id=correlation_id` supplied to the method

The proposed-platform-Company path separately invokes the Owner registry creation method, which appends Company and Business registry events in the same shared transaction. Those remain separate EC-06 events and do not replace the EC-07 provisioning event.

## 3. Retry identity and transaction ownership limits

The provisioning ID is generated inside the transaction, not supplied by the caller as a stable intent/idempotency key. Therefore:

- After a committed provisioning, a repeat for the same blueprint/version and approval request discovers the durable row and returns its same provisioning ID. The corresponding event ID is deterministically derived from that stored ID.
- A repeat with a different approval request conflicts.
- If the first attempt did not commit and no durable intent row remains, a later attempt can generate new Company/Business/provisioning IDs. The current API does not accept a caller-supplied idempotency key or persist the correlation ID in `CompanyProvisioningRecord`.
- A same-approval retry that returns the prior row does not perform an exact Foundation audit-event read-back. The source relies on the shared transaction to have committed the row and event together; it does not independently verify the event's presence or exact tuple on retry.

`SQLiteRegistryRepository.transaction()` owns `BEGIN IMMEDIATE/COMMIT` only when no transaction is already active. A nested invocation joins the caller-owned transaction without a savepoint or rollback-only marker. Thus local rollback is established when the service owns the transaction and an exception escapes, but a caller that wraps this method in an outer transaction and catches a nested exception may retain earlier writes and later commit them. No inspected FND-074 caller/test exercises that outer-catch pattern; it is a transaction-ownership hazard, not a claim that an existing caller does so.

The repository `append_audit` inserts the event and updates the in-memory model, but returns no typed acknowledgement and does not resolve a commit whose response is lost. A normal pre-COMMIT append exception inside an owned transaction is not equivalent to append-then-error after a committed write or a lost COMMIT acknowledgement.

## 4. Focused test inventory — corrected count

Current `tests/test_strategy_company_provisioning.py` contains **eight** test methods (not seven):

1. Proposed Company and Business are created atomically as planned.
2. Existing Company blueprint creates a Business without a new Company.
3. Owner-authenticated API provisions the exact approved blueprint.
4. Wrong blueprint evidence reference fails closed.
5. Wrong scope approval fails closed.
6. Superseded blueprint version cannot be provisioned.
7. Non-Owner cannot execute approved provisioning.
8. Atomic rollback removes Company if Business creation fails.

Current `tests/test_strategy_company_provisioning.py` contains **eleven** test methods after the 2026-12-09 additions. The successful proposed-Company test asserts the exact provisioning AuditEvent tuple and verifies that a same-approval retry adds no duplicate event. Separate fault tests inject direct audit append rejection and append-then-error and assert that the shared SQLite transaction leaves no Company, Business, provisioning row or provisioning event.

A fresh-composition test now backs up a successfully provisioned fixture to a file-backed SQLite database, constructs a new FoundationApplication and new blueprint/provisioning repositories on a fresh connection, re-authenticates the Owner, and retries the same blueprint/version with the same approval. It asserts that the same provisioning record and exact existing event remain, with no duplicate Company, Business or provisioning event. This is evidence for a fresh application/repository composition over a file-backed snapshot; it is not a real operating-system process-kill test, lost-COMMIT-ack test, independent recovery-source test or proof of production restart behavior.

The fresh-composition test also creates a second independently approved request for the same blueprint version and verifies that attempting the committed retry with this different approval raises `CompanyProvisioningConflict` while preserving the original provisioning record/event and registry counts. The existing Business-creation rollback test remains a separate pre-audit failure case.

## 5. Required D02 evidence

1. Inject Foundation audit append rejection after registry and provisioning writes; prove same-connection rollback and in-memory read-model consistency when this service owns the transaction. **Now covered in the focused test file for the owned-transaction SQLite fixture.**
2. Separately test append-then-error and lost-COMMIT-ack; preserve UNKNOWN until exact same-event/read-back evidence resolves the outcome. Append-then-error-before-commit is now covered as rollback evidence; lost-COMMIT-ack remains open.
3. Decide whether caller-owned/nested transaction use is supported. If yes, specify propagation/rollback-only semantics and test an outer caller that catches the nested service failure. Do not silently assume savepoint semantics.
4. Decide what stable identity is available before mutation. Either approve a versioned caller intent/idempotency key and its storage/mapping, or explicitly bound the current guarantee to retries after a committed provisioning row exists. This note does not authorize a new field or schema.
5. Test restart with a fresh service/repository for committed retry, duplicate request, mismatched approval and uncertain/missing provisioning row; assert exact same provisioning and event IDs for committed retry. **A fresh file-backed composition and committed same-approval retry are now covered; a different valid approval is now rejected on the fresh composition without changing the committed record/event or duplicating registry rows; uncertain/missing-row variants and an actual process restart remain open.**
6. Assert the exact event tuple, including Owner employee actor, action, resource, blueprint-derived scope, registered-planned outcome, reason minimization, timestamp and correlation ID.
7. Preserve separate EC-03 approval, EC-06 Company/Business registry events and EC-07 provisioning event. Do not infer legal formation, workforce provisioning, permission grants, system activation or launch.

## 6. Current disposition and non-authorization

**FND-074: PARTIAL SOURCE / LOCAL TRANSACTION CHARACTERIZATION; D02 APPEND / ACK / RETRY / RECOVERY OPEN.** Current source establishes exact shared-connection composition, a transaction-owned registry+provisioning+audit sequence and committed-row retry lookup. Focused tests now cover direct append rejection, append-then-error rollback, exact event fields, no duplicate event on same-approval retry, and a fresh file-backed application/repository composition retry. They do not establish lost-commit-ack resolution, independent recovery-source durability, actual process restart, exact read-back as a separate confirmation step, or caller-owned nested-transaction safety. The focused test inventory is corrected to eight methods, with no exact provisioning audit tuple assertion in that file.

Documentation/source review only. No application source or tests were changed or executed. No schema, API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
