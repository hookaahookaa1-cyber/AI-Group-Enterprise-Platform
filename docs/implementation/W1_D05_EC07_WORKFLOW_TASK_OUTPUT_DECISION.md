# D05-W1-EC07-001 — Workflow, Task & Operational Output

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — bounded policy-class boundary only

## 1. Decision

Approve W1-EC-07 **Workflow, Task & Operational Output** as a standalone policy event class for the following source-backed action families only.

### Venture task-package binding
- `venture.task_binding.proposed`
- `venture.task_binding.reviewed`
- `venture.task_binding.read`
- `venture.task_binding.list`

### Task output submission and review
- `output.submit`
- `output.submit.replay`
- `output.review_queue.read`
- `output.review.accepted`
- `output.review.rejected`

### Company Factory operational workflow
- `company_factory.provision`
- `company_factory.workforce_fit.assess`
- `company_factory.workforce_preparation.create`

These are bounded action values, not approval for every workflow, task, output, Company Factory operation or future event family.

## 2. Explicit exclusions and cross-class boundaries

- Catalog approval case creation/read/event reads/submission/review/CEO/director decisions/withdrawal are assigned to EC-03 by supplemental decision D05-W1-EC03-002.
- `company_factory.owner_decision.create` is EC-03 decision/approval preparation evidence, not EC-07.
- Registry creation `registry.create.*` and Owner-attributed structural writes `registry.owner_write.*` remain EC-06. A `company_factory.provision` event may correlate with those registry events; preserve each source event separately.
- Permission grants, role-permission mappings, authority rules and authorization outcomes remain EC-02.
- Policy/catalogue configuration lifecycle remains EC-04.
- EC-07 task-package binding proposals/reviews are not task execution or tool invocation. Group Tool execution/witness events remain their separate source stream and EC-10.
- No blanket `company_factory.*`, `venture.*` or `output.*` family is approved beyond the exact actions enumerated above.

## 3. Control objective

Preserve attributable evidence of task-package binding proposal and independent review; evidence-backed task-output submission, idempotent replay, review-queue access and acceptance/rejection; and Company Factory provisioning, workforce-fit assessment and workforce-preparation workflow. Retain actor/principal, task/binding/output/preparation/provisioning identity, exact scope, version, outcome, correlation and bounded reason/digest metadata where supported. Never copy task output payloads, evidence bytes, prompts, tool payloads or unnecessary employee/commercial data into audit events.

## 4. Source-grounded conditions and blockers

1. **D02 producer mapping:** enumerate all reachable call sites and exact action values. Keep task-package binding proposal/review distinct from task execution, and Company Factory operational actions distinct from Owner approval and registry creation.
2. **Task binding transaction and authorization:** validate that proposal/review persistence and Foundation AuditEvent append share the required transaction connection; preserve exact scope, preparer/reviewer identities, dependency binding references and review outcome. Existing tests include explicit audit-failure rollback and repository-connection checks; D02 must confirm the adapter guarantees.
3. **Task output audit sink blocker:** `TaskOutputAuditSink` is an injected Protocol in `outputs.py`; the inspected service does not select a concrete durable sink. Tests use a test audit sink. D02 must identify and inspect the actual configured sink, its stream, transaction/failure semantics, acknowledgement and durability. Until then, output audit persistence is UNKNOWN / NOT_PROVABLE for production.
4. **Idempotency and replay:** `output.submit.replay` must preserve the same idempotency identity and reject reuse with changed digest/evidence references. A replay audit event must not be confused with a new output submission.
5. **Review independence and evidence:** preserve submitter/reviewer separation, exact scope, expected task/output versions, verified evidence references, accepted/rejected result and rejection reason. A review-queue read is access evidence, not a review decision.
6. **Company Factory operation boundaries:** `company_factory.provision` records a registered-planned provisioning result after exact Owner approval and links to separate EC-06 Company/Business registry events. `company_factory.workforce_fit.assess` is an assessment; `company_factory.workforce_preparation.create` creates a draft preparation record. These do not prove workforce assignment, permission grants, systems deployment or launch.
7. **Append failure and UNKNOWN:** inject audit sink/Foundation append rejection, lost acknowledgement, transaction rollback and process interruption across the included action families. Preserve UNKNOWN if an operational side effect or audit commit cannot be established; prohibit blind replay/retry.
8. **Cross-department review:** D02 technical stream/adapter and fault tests; D01 operational handling; D04 records/provenance advice; Architecture/Security trust-boundary review; AD-040 independent assurance by independently appointed reviewer.

## 5. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_operating_systems/strategy/venture_task_binding_application.py`: proposal, review, read and list Foundation audit producers; the service uses Foundation repository transactions.
- `src/group_operating_systems/tasks/outputs.py`: output submission, replay, review-queue read and accepted/rejected review actions; `TaskOutputAuditSink` is a Protocol dependency.
- `src/group_operating_systems/strategy/company_provisioning.py`: `company_factory.provision`, which follows exact approval verification and records REGISTERED_PLANNED.
- `src/group_operating_systems/workforce/company_factory_fit_service.py`: `company_factory.workforce_fit.assess`.
- `src/group_operating_systems/strategy/company_factory_workforce_preparation.py`: `company_factory.workforce_preparation.create`.
- `src/group_operating_systems/strategy/company_factory_owner_decision.py`: `company_factory.owner_decision.create`, excluded to EC-03.
- `src/group_operating_systems/catalog/approval_application.py`: catalog approval events, excluded to EC-03.
- Tests: `test_venture_task_binding_application.py`, `test_task_output_application_service.py`, `test_catalog_approval_application.py`, `test_strategy_company_factory_lifecycle.py`, `test_strategy_company_factory_workforce_preparation.py`.

This is a bounded source review, not a complete repository census, technical acceptance or independent assurance. In particular, the concrete task-output audit sink is not established by the inspected Protocol/test path.

## 6. Not approved

No task dispatch, tool execution, workforce assignment, identity creation, permission grant, systems deployment, external trigger, scheduled execution, spending, legal formation, external commitment, schema/API/event envelope, witness bridge, provider, retention, credentials/key custody, replay/restore authorization, deployment, production activation or phase acceptance is approved. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required. EC-08 through EC-11, W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.


## 9. FND-074 row-level disposition — 2026-12-09

D05-W1-FND074-001 classifies the exact Company Factory event `company_factory.provision` as WITNESS_REQUIRED for future implementation. The source event records an Owner-approved structural provisioning operation that creates Company/Business registry records plus a CompanyProvisioningRecord under the same transaction, with authenticated Owner employee actor, approval scope, resource type company_provisioning and outcome registered_planned. It is not legal formation, workforce assignment, permission grant, deployment or operational launch. D02 acknowledgement/lost-COMMIT-ack/read-back, D04 reason minimization, production conformance and AD-040 remain open. No live witness mapping or runtime change is authorized.


## 10. FND-074 successful-COMMIT/lost-ack reference evidence — 2026-12-09

The reference SQLite test `test_successful_commit_with_lost_ack_retries_by_blueprint_version` now proves the commit can succeed while its acknowledgement is lost, and that a fresh file-backed connection retry resolves the same provisioning record and one exact event through the unique blueprint/version key. This does not establish typed append acknowledgement, independent exact-event read-back, process restart, independent durability, production adapter conformance or AD-040.
