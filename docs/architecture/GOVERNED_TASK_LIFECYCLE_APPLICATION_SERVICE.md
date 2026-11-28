# Governed Task Lifecycle Application Service

**Status:** Reference application service; not production composed  
**Implementation:** `src/group_operating_systems/tasks/lifecycle_application.py`

## Purpose

The existing `TaskLifecyclePolicy` defines pure state-transition rules. The application service adds the security and operating-system boundary required to use those rules safely:
- Revalidate a trusted request context.
- Read only the task's minimal scope metadata before authorization.
- Call Foundation scoped authorization for the requested transition.
- Load the task and its immutable execution contract only after authorization.
- Bind the contract to an approved department capability package.
- Require verified assignee eligibility before assignment.
- Require a verified submitted approval request before entering Pending Approval.
- Recheck the exact approval request before completing a task from Pending Approval.
- Persist the state transition and payload-free audit event in one caller-supplied transaction.
- Enforce expected-version concurrency.

## Assignment policy

The service does not assign based on title alone. An injected eligibility resolver must map the requested active principal to a workforce employee and verify the package's required competencies, active role/scope and capacity. If the resolver cannot prove eligibility, assignment must fail closed.

## Approval policy

The service does not trust a caller-supplied boolean or approval ID as proof. A dedicated verifier must confirm that:
- A request to enter Pending Approval is an existing submitted request bound to the exact task and scope.
- Completion from Pending Approval has a current final approval bound to the same task and scope.

Owner-reserved approvals remain governed by Group Foundation.

## Security boundaries

- Foundation is authoritative for identity, permissions, active assignments, scope and Owner approval.
- The service accepts only a verified TrustedRequestContext and revalidates it through an injected verifier.
- The task scope is obtained through a minimal metadata query, then authorized before full task/contract reads.
- Each transition permission is composition-configured; the request cannot choose a permission reference.
- Tool Broker remains authoritative for every tool invocation.
- The service performs no prompt execution, tool invocation, outbound communication or external side effect.

## Persistence and operational limitations

- TaskRecord and its execution contract are persisted through the local SQLite reference adapters.
- The task repository, contract repository and audit sink must share the same transaction boundary.
- The production identity/session verifier, Foundation permission seed/grants, HR competency/capacity resolver, approval adapter, durable database and audit sink are not yet selected or deployed.
- No production task assignment or lifecycle automation is claimed.
