# Canonical Department Task Execution Envelope

**Status:** Reference domain contract; not yet connected to task persistence or runtime execution  
**Implementation:** `src/group_operating_systems/tasks/contracts.py`

## Purpose

The Group task system already has a compact `TaskRecord` for lifecycle tracking. The new `TaskExecutionEnvelope` supplies the richer, shared execution contract required by the Enterprise Department Task, Agent Prompt & Tool Package Standard without silently changing the existing persistence model or lifecycle behavior.

It provides a common shape for all departments and operating businesses:
- Task type and exact definition version.
- Foundation Group/Company/Business scope.
- Requester and one accountable owner.
- Objective and declared priority.
- Exact input, workflow and output contract references.
- Structured input/output data.
- Required competencies/capabilities and Foundation permission references.
- Exact versioned tool allowlist.
- Acceptance criteria, evidence and task dependencies.
- Idempotency and correlation identifiers.
- Assignee, reviewer, approval-policy reference and lifecycle metadata.

## Validation performed by the model

- Required identifiers and descriptive fields are non-empty.
- Task type, contract, workflow and tool references use exact `id@version` form.
- Required capabilities, permission references and acceptance criteria are present and unique.
- Input/output values are restricted to JSON-compatible data and copied into recursively immutable mappings/tuples.
- Pending-approval state requires an approval-policy reference.
- Attempt metadata is a positive integer.

## Security and trust boundaries

This envelope is descriptive metadata, not authority:
- Scope must be supplied by a trusted application boundary after authenticating the requester; callers must not accept arbitrary client scope.
- Requester, assignee, accountable owner and reviewer references must be resolved against Foundation identities and active role assignments.
- Foundation remains authoritative for identity, scope, permission definitions, role mappings, scoped grants and approvals.
- Tool Broker must authorize each invocation using fresh Foundation context.
- Approval-policy references do not constitute approval decisions.
- Task inputs and evidence references remain untrusted until validated by the relevant services.

## Compatibility and next steps

The existing `TaskRecord`, lifecycle policy and SQLite repository are unchanged. The new envelope is not yet persisted, migrated, exposed through an API, or connected to task creation, assignment, scheduling, agent runtime, evaluation or cross-department handoffs.

The next implementation increments should:
1. Define an explicit, reviewed mapping between `TaskExecutionEnvelope` and the persisted task aggregate.
2. Add schema-versioned serialization and migration tests.
3. Add an application service that derives actor/scope from trusted identity context and checks Foundation permissions before repository access.
4. Bind the envelope to approved Department Capability Catalog task definitions and exact tool manifests.
5. Add governed handoff acceptance/rejection and measurable service-level ownership.
6. Add end-to-end evaluation fixtures across departments.

No production integration, deployment, external side effect or TIA feature activation is enabled by this reference model.
