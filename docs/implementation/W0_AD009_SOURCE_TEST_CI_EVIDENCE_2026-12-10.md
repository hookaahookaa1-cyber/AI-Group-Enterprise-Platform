# W0 AD-009 — Unified Workflow & Business Process Architecture: source/test evidence

**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Inspection date:** 10 December 2026  
**Disposition:** PARTIALLY IMPLEMENTED — governed task lifecycle and bounded process coordination exist; universal enterprise workflow/process orchestration remains unproven.

## 1. Source evidence

| Source | Inspected behavior | Established | Not established |
|---|---|---|---|
| `src/group_operating_systems/tasks/models.py` (blob `d3b7990dc1dc7221a27903a28a5061a78314ef9a`) | Immutable `TaskRecord` and `TaskTransitionRecord`; typed Group/Company/Business Scope; assignee, approval reference, status, optimistic version, timestamps and transition history. | Typed task and transition records distinct from workforce Job/Role Assignment. | Universal business process model or cross-system orchestration. |
| `src/group_operating_systems/tasks/application.py` (blob `2d652033d4912df49e74ef11fde19a5a1aaccc5f`) | `TaskCreationApplicationService` validates trusted context, exact-scope authorizer, package binding and same-connection task/contract repositories; persists task and contract through injected transaction context and audit sink. Module states creation does not execute or assign the task. | Governed draft-task creation with explicit contracts and injected audit/transaction ports. | Task execution, assignment, active worker dispatch, production composition or a universal process engine. |
| `src/group_operating_systems/tasks/lifecycle_application.py` (blob `9dc9acd6febd6756287374d23ed0a5564cf0b6d2`) | `TaskLifecycleApplicationService` verifies trusted context; authorizes exact scope; checks task/contract scope; binds approved department package; applies optimistic version; verifies eligible assignee/capacity, pending/final approval and submitted/accepted output evidence; records transition through injected audit sink in the shared transaction context. | A substantive, governed task lifecycle with approval, evidence, capacity and concurrency controls. | Concrete production binding for every injected port, cross-database atomicity, universal workflow timers/escalations, or complete enterprise-wide process orchestration. |
| `src/group_operating_systems/strategy/venture_evaluation.py` (blob `3cdec0b6d5580e6fa23a9d25d9e715566749bf05`) | Defines venture profiles, selected departments, work packages, deliverable/evidence contracts, dependencies and independent-review gate. Its module explicitly says this is a planning contract and does not create D01 tasks, assign employees, start research, approve a venture, spend or make external commitments. | Bounded department/work-package planning before dispatch. | Automatic task generation/dispatch or completion of the planned work. |

## 2. Test evidence

| Test module | Current-main blob SHA | Coverage evidenced by source inspection |
|---|---|---|
| `tests/test_task_creation_application_service.py` | `11e5701bc1de11b3e9d6299a70d76d5ba7296d2f` | Trusted context, authorization, package binding, task/contract creation and failure boundaries. |
| `tests/test_task_lifecycle_application_service.py` | `67d7818c6f827467886d4be3ea076c4dc469154e` | Lifecycle transitions, authorization, assignee eligibility, approvals, output evidence, concurrency and audit failure scenarios. |
| `tests/test_task_output_application_service.py` | `19a07429ec781496253a946f3871fc8b159cf68c` | Typed output submission/review, contract and evidence checks, scoped authorization and idempotency. |
| `tests/test_task_review_workflow.py` | `d516688b9fe6f4572869a916528f4dcb33545edf` | Review workflow, output review and lifecycle advancement coordination. |
| `tests/test_task_handoff_workflow.py` | `221b87188c5b9388df7b2c18bd81c30a4e170121` | Cross-department task handoff with trusted context, scope, package and evidence checks. |
| `tests/test_task_sla_workflows.py` | `2a919baa19416fe14e560c17e0bc7315328e533d` | SLA profile, task start/breach/completion and evidence-backed reporting. |
| `tests/test_d01_integrated_task_cycle.py` | `287ec4ca9c0b3eb5fb738bc9b8392e443b0107e8` | Synthetic integrated human/AI task cycle, output acceptance, review, handoff and replay behavior. |
| `tests/test_strategy_venture_evaluation.py` | `d9ac9816ce77d19428cf6dff89a7ad16f0830818` | Venture evaluation plan and department/work-package planning contracts. |

The canonical runner `tests/run_enterprise_department_acceptance.py` (blob `d59141a66988e59e3dbebf393be08abc900afb6e`) explicitly includes the D01 task creation, lifecycle, output, review, handoff, SLA and integrated-cycle modules, plus D07 venture-evaluation modules. It explicitly excludes TIA tests.

## 3. Exact-head CI evidence

PR #1266 exact head `1e5071d63bed82b245b9b31be2214e2257afd0c3` ran Final Enterprise Batch #3038 (run ID `48425025180`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The job log confirms the one-shot D01–D09 enterprise acceptance suite ran. The runner module list above shows the relevant AD-009 task/process modules are included. Project Activity Ledger run #8858 (run ID `48425025181`) also succeeded.

This is exact-head repository regression evidence, not per-requirement AD-009 acceptance, production operation, or proof that all planned work packages are dispatched and completed. The tested PR was documentation-only against the stated Main source baseline.

## 4. Gaps and acceptance boundary

1. **Universal process orchestration:** bounded task lifecycle and handoff workflows do not prove a generic enterprise process engine with arbitrary BPMN/state-machine execution, complete dependency scheduling, timers, escalation and resumable long-running process instances.
2. **Dispatch and execution:** venture evaluation creates a plan only. It does not dispatch work or create D01 tasks. Task creation likewise creates a draft; it does not execute or assign the task.
3. **Human/AI coordination:** the synthetic D01 cycle proves selected reference behavior, not a fully accepted Owner/VP shared human request queue with atomic claim, conflict-safe ownership, AI resumption and complete cross-department orchestration.
4. **Audit/transaction composition:** task audit sinks and transaction contexts are injected Protocols. Tests with fakes/reference SQLite do not prove all production composition roots, durable Foundation append acknowledgement, independent witness custody or atomicity across separate stores.
5. **Operational readiness:** no production scheduling/worker fleet, external dispatch, paging/escalation ownership, measured service levels or operational recovery drill is established by these source/test records.
6. **End-to-end business outcomes:** synthetic scenarios do not establish real commercial, finance, legal or customer outcomes.

## 5. Dependency-safe next actions

- W0: map AD-009 requirements to each task lifecycle, workflow, SLA, handoff, scheduler and human-approval capability; mark missing or not-applicable items explicitly.
- W1: preserve Foundation trusted identity, exact-scope authorization, audit append/ack and producer mapping gates for every concrete composition.
- W3/W5: prove complete cross-department scenarios, negative Company-isolation cases, handoff acceptance and human/AI claim/resume conflict behavior.
- W6: prove deployed scheduling, monitoring, incident handling, backup/restore and operating runbooks before operational acceptance.
- W7: obtain Owner acceptance from the completed evidence set.

**Safety boundary:** Source/test inspection and documentation only. No workflow runtime, scheduler, task dispatch, API, schema, permission, credential, provider, external communication, spending, deployment or production behavior changed. No AD-009, W0 or W1 closure is claimed; W2 remains gated.
