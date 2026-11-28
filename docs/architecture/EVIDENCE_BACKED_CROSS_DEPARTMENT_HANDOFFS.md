# Evidence-Backed Cross-Department Handoffs

**Status:** Reference workflow; not production composed  
**Implementation:** `src/group_operating_systems/tasks/handoffs.py`

## Operating model

A handoff links a completed source-department task to an existing, unassigned Draft task owned by a different receiving department. The receiving department does not inherit work silently: its designated service owner must explicitly accept or reject the handoff.

The handoff record captures:
- Exact Group/Company/Business scope.
- Source and target task IDs.
- Source and target department IDs and receiving service ID, derived from approved task packages.
- Sender principal/employee and receiving service owner.
- Registered evidence references and acceptance criteria.
- SLA due time, idempotency key and correlation ID.
- Proposed/accepted/rejected/cancelled/escalated state, version and append-only transition history.

## Rules

1. Source task must be Completed.
2. Target task must be an unassigned Draft task.
3. Both tasks must share the exact scope and resolve to approved packages in different departments.
4. Evidence references must be non-empty and independently verified as integrity-checked and bound to the source task.
5. Receiving service owner is derived from the approved target task package; it is not caller-selected.
6. Only the receiving service owner may accept or reject. Rejection requires a reason.
7. Only the original sender may cancel a proposed/escalated handoff.
8. Escalation is permitted only after the SLA deadline and requires a configured Foundation permission.
9. Handoff identity, scope, departments, service, ownership, evidence and SLA are immutable; transitions are versioned and append-only.
10. Acceptance does not assign or start the target task. The normal governed task assignment/lifecycle service must do that separately.

## Security boundaries

- Trusted request context is revalidated before action.
- Foundation scoped authorization is checked for proposal, response, cancellation and escalation.
- Task scope metadata is read before authorization; full task and contract data is loaded only after authorization.
- The approved package binder validates source and target task definitions.
- An injected evidence verifier must check existence, integrity and source-task binding.
- Audit is required in the same transaction as each handoff change.
- The handoff service performs no external messaging or automatic task execution.

## Current limitations

- The SQLite repository, evidence verifier, identity verifier, Foundation permission mappings and audit sink are reference/injected components.
- Recipient acceptance is initially restricted to the exact receiving service owner; delegated acceptance requires a separately governed authority resolver.
- SLA escalation is triggered by an authorized caller/scheduler; no live scheduler is wired.
- No automatic target-task assignment, workload scheduling or agent execution is performed.
- No production integration or deployment is enabled.
