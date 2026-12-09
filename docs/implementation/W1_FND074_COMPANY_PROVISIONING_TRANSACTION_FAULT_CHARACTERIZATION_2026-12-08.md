# FND-074 — Company Provisioning Event: Current-Main Transaction and Fault Gap

**Date:** 2026-12-09  
**Baseline:** `main` at `1639aec2200a6b5f2f34d80355df28ead032d117` (post-PR #1227); nested SQLite transaction implementation from PR #1171  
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
- A same-approval retry that returns the prior row does not perform an independent exact Foundation audit-event read-back. The success-path test confirms the existing event remains and no duplicate is appended, but the service retry path relies on the committed provisioning row/shared transaction rather than a separate event confirmation step.

**Nested transaction behavior was corrected by PR #1171** under approved decision D02-W1-FND055-001:

- `SQLiteRegistryRepository.transaction()` starts `BEGIN IMMEDIATE` only when it owns the outermost transaction.
- Every nested scope now creates a unique SQLite SAVEPOINT. Success releases only that savepoint and remains subject to the outer transaction's eventual commit/rollback.
- Nested failure rolls back to and releases only that savepoint, then reloads the in-memory read model from the current connection transaction view.
- The FND-074-specific test `test_nested_provisioning_audit_failure_rolls_back_only_nested_savepoint` injects append-then-error, catches the failure inside an outer repository transaction, and proves the outer employee write remains while the nested Company, Business, provisioning row and provisioning event disappear.
- This closes the previously described local SQLite nested catch-and-commit hazard for the inspected Company Factory path. It does not establish production database or distributed transaction behavior, and it does not close lost outer-COMMIT acknowledgement.

The repository `append_audit` still returns no typed acknowledgement and does not resolve a commit whose response is lost. A pre-COMMIT append exception/append-then-error rolled back by the local transaction is not equivalent to a successful COMMIT with a lost response.

## 4. Focused test inventory — current-main count

Current `tests/test_strategy_company_provisioning.py` contains **12 test methods**:

1. `test_platform_company_and_business_are_created_atomically_as_planned`
2. `test_existing_company_blueprint_creates_business_without_new_company`
3. `test_owner_authenticated_api_provisions_exact_approved_blueprint`
4. `test_wrong_blueprint_evidence_reference_fails_closed`
5. `test_wrong_scope_approval_fails_closed`
6. `test_superseded_blueprint_version_cannot_be_provisioned`
7. `test_non_owner_cannot_execute_approved_company_provisioning`
8. `test_atomic_rollback_removes_company_if_business_creation_fails`
9. `test_audit_append_rejection_rolls_back_company_business_and_provisioning`
10. `test_audit_append_then_error_rolls_back_all_provisioning_writes`
11. `test_nested_provisioning_audit_failure_rolls_back_only_nested_savepoint`
12. `test_committed_retry_survives_fresh_file_backed_composition`

The success-path test asserts the exact provisioning event tuple: deterministic event ID derived from the persisted provisioning ID, Owner-linked employee actor, exact action/resource/resource ID, approved Group scope, `registered_planned` outcome, reason, timestamp and correlation ID. It also proves same-approval retry returns the same record and leaves exactly one event.

The direct append-rejection and append-then-error tests prove owned-transaction rollback of Company, Business, provisioning record and event. The nested-savepoint test additionally proves append-then-error rollback when the provisioning service is called inside an outer repository transaction and its exception is caught: unrelated outer work remains and can commit while all nested provisioning writes/events are absent.

The fresh-composition test backs up a committed fixture to a file-backed SQLite database, creates new Foundation/service/repository objects on a fresh connection, re-authenticates the Owner and retries the same blueprint/version with the same approval. It asserts the same provisioning record and event remain, with no duplicate Company, Business or provisioning event. A second independently approved request for the same blueprint version is rejected without changing the committed record/event or registry counts. This is fresh application/repository composition over a file-backed snapshot, not an OS process-kill experiment or proof of production restart behavior.

## 5. Required D02 evidence

1. Inject Foundation audit append rejection after registry and provisioning writes; prove same-connection rollback and in-memory read-model consistency when this service owns the transaction. **Covered by the focused SQLite test.**
2. Separately test append-then-error and lost-COMMIT-ack; preserve UNKNOWN until exact same-event/read-back evidence resolves the outcome. Append-then-error before commit is covered as rollback evidence; successful COMMIT with lost response remains open.
3. Caller-owned/nested transaction use is now supported for the inspected SQLite reference adapter under D02-W1-FND055-001. The FND-074-specific outer-catch regression proves nested savepoint isolation and preservation of unrelated outer work. Production adapter semantics remain unproven.
4. Decide what stable identity is available before mutation. Either approve a versioned caller intent/idempotency key and its storage/mapping, or explicitly bound the current guarantee to retries after a committed provisioning row exists. This note does not authorize a new field or schema.
5. Fresh file-backed composition and committed same-approval retry are covered; a different valid approval is rejected without changing the committed record/event or duplicating registry rows. An actual process-kill/restart and uncertain/missing-row recovery remain open.
6. Exact event tuple is asserted in the success-path test. D04 reason-field minimization/length policy, stable retry identity and independent exact-event confirmation remain separate gates.
7. Preserve separate EC-03 approval, EC-06 Company/Business registry events and EC-07 provisioning event. Do not infer legal formation, workforce provisioning, permission grants, system activation or launch.

## 6. Current disposition and non-authorization

**FND-074: PARTIAL SOURCE / LOCAL SQLITE TRANSACTION CHARACTERIZATION; D02 APPEND ACK / LOST-COMMIT-ACK / RECOVERY OPEN.** Current source establishes exact shared-connection composition, the transaction-owned registry+provisioning+audit sequence, deterministic event identity derived from the committed provisioning ID, and same-approval committed-row retry. Focused tests now cover exact event fields, direct append rejection, append-then-error rollback, nested savepoint rollback with a caught outer exception, same-approval no-duplicate retry, and fresh file-backed application/repository composition with mismatched-approval rejection.

The nested SQLite transaction hazard previously identified for FND-074 is closed for the inspected reference adapter by PR #1171 and its specific regression test. Remaining gaps include successful COMMIT with lost response, typed append acknowledgement, independent exact-event read-back, pre-mutation intent identity for retries when no provisioning row committed, actual process restart, independent recovery-source durability, production adapter conformance and production composition. These are separate from the now-tested nested SAVEPOINT behavior.

This note records source/test evidence only. No application source or tests were changed or executed by this documentation update. No schema, API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
