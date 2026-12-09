# FND-074 — Company Provisioning Event: Current-Main Transaction and Fault Gap

**Date:** 2026-12-09  
**Baseline:** `main` at `8e35b1b523b963166c5a011e0c1d7610d1615228` (post-PR #1244 FND-074 supersession retry; PR #1242 FND-055 cleanup quarantine merged)  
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

`provision()` first derives the employee via `foundation._require_owner_context(context)` and reads the exact Blueprint. It then looks up the prior provisioning record by `(blueprint_id, blueprint_version)` before checking latest-version or DRAFT eligibility.

- If a prior record exists with the same `approval_request_id`, the service returns that committed record unchanged. This is a read-only replay; it does not create another Company, Business, provisioning record or audit event and does not re-run approval verification as a new action.
- If a prior record exists with a different `approval_request_id`, the service raises `CompanyProvisioningConflict`.
- Only when no prior record exists does the service require the Blueprint to be the latest version, remain DRAFT, contain the required proposed names and pass exact-scope Owner approval verification.

This ordering allows a retry after a successful COMMIT/lost acknowledgement to resolve the original intent even if a newer Blueprint version has since become latest. It does not allow a never-provisioned superseded Blueprint version to create new registry state.

### 2.3 Transaction-owned sequence

Inside `foundation.repository.transaction()`, the service rechecks the prior provisioning row first. If no prior exists, it re-reads and compares the exact Blueprint snapshot, rechecks latest-version/DRAFT eligibility and the Owner approval, then:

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

## 3. Stable provisioning identity and transaction ownership limits

The current source already has a stable business-intent identity: **(blueprint_id, blueprint_version)**.

- The caller identifies the immutable Company Blueprint; the service loads its exact blueprint ID/version and requires it to be the latest eligible DRAFT version.
- The provisioning table declares `UNIQUE(blueprint_id, blueprint_version)`. `get_for_blueprint(blueprint_id, version)` reads the existing row, and the service checks it both before entering and again inside the shared Foundation transaction.
- For the same blueprint ID/version and same approval_request_id, the service returns the existing committed provisioning record and does not create another Company, Business, provisioning row or audit event. A different approval_request_id for the same blueprint version conflicts.
- Therefore blueprint ID/version is the stable idempotency key for this bounded provisioning flow; the random provisioning_id is an output identifier generated only when the unique intent has no committed row. The approval_request_id is the exact authorization binding, not the idempotency key. No additional caller-supplied idempotency token is shown to be necessary for this source path.
- This guarantee is bounded by the service's initial latest-version and DRAFT checks: if a newer blueprint version supersedes the original, a retry against the older version may be rejected before the prior provisioning row is looked up. The existing committed record remains durable; no duplicate provisioning is implied.
- The new test `test_successful_commit_with_lost_ack_retries_after_blueprint_supersession` injects an exception after the underlying SQLite COMMIT has succeeded, closes the faulting connection, opens a fresh file-backed connection/composition, retries the same blueprint/version and approval, and proves the same provisioning record and exact event remain with no duplicate. This is reference SQLite lost-commit-ack recovery, not production commit-ack semantics or an OS process-kill experiment.

The provisioning_id is generated inside the transaction and the event ID is deterministically derived from it. The repository append_audit returns no typed acknowledgement. A pre-COMMIT append exception/append-then-error rolled back by the local transaction is not equivalent to a successful COMMIT with a lost response.

**Nested transaction behavior was corrected by PR #1171** under approved decision D02-W1-FND055-001:

- SQLiteRegistryRepository.transaction starts BEGIN IMMEDIATE only when it owns the outermost transaction.
- Every nested scope now creates a unique SQLite SAVEPOINT. Success releases only that savepoint and remains subject to the outer transaction's eventual commit/rollback.
- Nested failure rolls back to and releases only that savepoint, then reloads the in-memory read model from the current connection transaction view.
- The FND-074-specific test test_nested_provisioning_audit_failure_rolls_back_only_nested_savepoint injects append-then-error, catches the failure inside an outer repository transaction, and proves the outer employee write remains while the nested Company, Business, provisioning row and provisioning event disappear.
- This closes the previously described local SQLite nested catch-and-commit hazard for the inspected Company Factory path. It does not establish production database or distributed transaction behavior; the separate successful-COMMIT/lost-ack regression covers only this local SQLite reference adapter.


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
2. Separately test append-then-error and lost-COMMIT-ack. Append-then-error before commit is covered as rollback evidence. Successful COMMIT with lost response is now fault-injected in the SQLite reference adapter; production commit-ack semantics and independent exact-event read-back remain open.
3. Caller-owned/nested transaction use is now supported for the inspected SQLite reference adapter under D02-W1-FND055-001. The FND-074-specific outer-catch regression proves nested savepoint isolation and preservation of unrelated outer work. Production adapter semantics remain unproven.
4. Stable business-intent identity is already (blueprint_id, blueprint_version), backed by UNIQUE and get_for_blueprint checks before and inside the transaction. The test `test_successful_commit_with_lost_ack_retries_by_blueprint_version` now proves that after COMMIT succeeds but its acknowledgement is lost, a fresh connection retry resolves the same provisioning row and one exact event. No new key/schema is proposed.
5. Fresh file-backed composition, committed same-approval retry, and successful-COMMIT/lost-ack retry are covered in the SQLite reference adapter; a different valid approval is rejected without changing the committed record/event or duplicating registry rows. Actual OS process-kill/restart, independent exact-event read-back and production database/adapter behavior remain open. Retry after blueprint supersession is now characterized by D02-W1-FND074-002 and the new lost-COMMIT-ack regression; typed acknowledgement, independent exact-event read-back, process restart, independent durability and production conformance remain open.
6. Exact event tuple is asserted in the success-path test. D04 reason-field minimization/length policy and independent exact-event confirmation remain separate gates; stable blueprint/version intent identity is source-established.
7. Preserve separate EC-03 approval, EC-06 Company/Business registry events and EC-07 provisioning event. Do not infer legal formation, workforce provisioning, permission grants, system activation or launch.

## 6. Current disposition and non-authorization

**FND-074: PARTIAL SOURCE / LOCAL SQLITE TRANSACTION CHARACTERIZATION; D02 TYPED APPEND ACK / EXACT READ-BACK / PRODUCTION RECOVERY OPEN.** Current source establishes exact shared-connection composition, the transaction-owned registry+provisioning+audit sequence, deterministic event identity derived from the committed provisioning ID, and same-approval committed-row retry. Focused tests now cover exact event fields, direct append rejection, append-then-error rollback, nested savepoint rollback with a caught outer exception, same-approval no-duplicate retry, fresh file-backed application/repository composition with mismatched-approval rejection, and successful-COMMIT/lost-ack retry through a fresh connection.

The nested SQLite transaction hazard previously identified for FND-074 is closed for the inspected reference adapter by PR #1171 and its specific regression test. The SQLite reference path includes a fault-injected successful-COMMIT/lost-ack test and fresh-connection retry through the stable blueprint/version key. D02-W1-FND074-002 now resolves the supersession edge: an already committed same-approval intent is returned before latest-version/DRAFT gates; a mismatched approval conflicts; a never-provisioned superseded version remains ineligible. Remaining gaps include typed append acknowledgement, independent exact-event read-back, actual OS process restart, independent recovery-source durability, production adapter conformance and production composition. The stable intent identity (blueprint_id, blueprint_version) is already enforced by a UNIQUE constraint and checked before/inside the transaction; it is not an open gap. These are separate from the now-tested nested SAVEPOINT behavior.

This note records source/test evidence. D02-W1-FND074-002 changes the Company Factory reference service's retry/eligibility ordering and adds a successful-COMMIT/lost-ack-after-supersession regression; no schema or generic API changes are made. D02-W1-FND074-002 merged by PR #1244 as `8e35b1b523b963166c5a011e0c1d7610d1615228`. Final PR head `e2a40706acf28d5019d39ca01c298f4c7dbde739` passed Final Enterprise Batch #48385576015 (1,017 passed, 0 failures/errors/skips); Activity Ledger #48385576098 succeeded. No local test run is claimed. No API, permission, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.


## 7. Stable intent identity correction — 2026-12-09

The earlier wording that no stable pre-mutation intent identity existed is superseded by this source re-read. The service uses (blueprint_id, blueprint_version) as its stable business-intent key, backed by a UNIQUE constraint in group_company_provisionings and get_for_blueprint lookups before and inside the transaction. approval_request_id binds the exact Owner approval and a different request conflicts for the same blueprint version. The remaining D02 gap is not key absence; the superseded-blueprint retry edge is resolved by D02-W1-FND074-002. Generic typed append/commit acknowledgement and independent exact-event confirmation/read-back remain open. No schema change is required by this stable-key correction. The separate D02-W1-FND074-002 decision authorizes the bounded retry-ordering runtime change described in §10.


## 8. D05 row-level disposition — 2026-12-09

D05-W1-FND074-001 classifies the exact Company Factory provisioning event as WITNESS_REQUIRED for future implementation. The event is bound to the authenticated Owner employee, the exact approval scope, the CompanyProvisioningRecord resource and the registered_planned outcome. This policy classification does not close D02 transaction acknowledgement, lost-COMMIT-ack recovery, exact-event read-back, process restart, independent durability, D04 reason minimization or production conformance. No live witness mapping is authorized.


## 9. Successful-COMMIT/lost-ack reference regression — 2026-12-09

The original lost-ack regression is extended as `test_successful_commit_with_lost_ack_retries_after_blueprint_supersession` in `tests/test_strategy_company_provisioning.py`:

- A test-only sqlite3.Connection subclass executes the real COMMIT, then raises an OperationalError to simulate loss of the commit acknowledgement after durable commit.
- The test proves the connection is no longer in a transaction, closes the faulting repository/connection, opens a fresh file-backed connection and reconstructs Foundation, blueprint, provisioning repository and service.
- Retrying the same blueprint_id/version and approval_request_id returns the same provisioning record; the fresh repository contains exactly one company_factory.provision event with the original event ID, actor, Group scope, outcome and original correlation ID, and no duplicate Company/Business rows.

This original lost-ack test established successful-COMMIT/lost-ack retry characterization for the SQLite reference adapter. It did not add a typed commit/append receipt, exact-event lookup API, process-kill/restart proof, independent audit durability or production database conformance. The later D02-W1-FND074-002 extension in §10 adds the bounded retry-ordering runtime change; no schema or generic API is added.


## 10. Retry after Blueprint supersession — D02-W1-FND074-002 (2026-12-09)

A new regression extends the successful-COMMIT/lost-ack scenario. The original version's COMMIT is executed and its acknowledgement is lost; after the faulting connection is closed, a fresh file-backed composition creates a newer Blueprint version for the same brief/scope before retrying the original intent. With D02-W1-FND074-002, retrying the original `(blueprint_id, blueprint_version)` with the same approval returns the exact prior provisioning record, preserves the original audit event/correlation ID, and creates no duplicate Company, Business, provisioning record or audit event. A different approval ID conflicts. The existing never-provisioned superseded-version rejection test remains unchanged.

The service now rechecks the exact Blueprint snapshot and latest/DRAFT eligibility inside the same transaction before any new provisioning writes. `test_new_blueprint_version_between_validation_and_transaction_blocks_old_version` injects a newer version after pre-transaction validation but before transaction entry and proves no Company/Business/provisioning/audit write occurs. This closes only the retry-after-supersession and validation-race edges in the SQLite reference adapter. It does not add a typed CREATED/REPLAYED result, generic append/commit receipt, independent event read-back, OS process-kill/restart proof, independent witness durability or production conformance. PR/CI validation is pending; no local test run is claimed.
