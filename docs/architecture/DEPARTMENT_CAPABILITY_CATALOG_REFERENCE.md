# Department Capability Catalog — Reference Implementation

**Status:** Reference domain implementation; not integrated into production runtime  
**Code:** `src/group_operating_systems/catalog/`  
**Tests:** `tests/test_department_capability_catalog.py`

## Purpose

Provide immutable, versioned metadata records and composition-time cross-validation for:
- Department service definitions.
- Department task definitions.
- Agent prompt package definitions.
- Tool manifests.
- Evaluation suite definitions and cases.

The catalog verifies that a task references a service in the same department/scope, that its prompt and evaluation package match the task definition, that prompt tool/permission references do not exceed the task's declared ceilings, that each tool reference identifies an exact manifest version, and that tool capability/permission/approval requirements are declared by the task.

An approved task additionally requires its service, prompt package, tool manifests and evaluation suite to be approved.

## Security boundary

This package is declarative metadata only. It does not:
- Authenticate an actor or agent.
- Derive Group/Company/Business scope from a request.
- Grant Foundation permissions or create role mappings.
- Approve a tool invocation or Owner-reserved action.
- Invoke an adapter, model, prompt or external provider.
- Persist catalog entries or activate a task.
- Replace TIA's ToolRegistry/ToolBroker or Foundation authorization.

Foundation remains the authority for identity, role assignments, permission definitions, scoped grants and approvals. Tool Broker must continue to authorize every invocation.

## Versioning and exact references

Tool references in task and prompt definitions use `tool_id@version` to avoid ambiguity when multiple versions exist. A task cannot use a tool merely because the tool ID exists; the exact version must be registered and the task must declare the tool's capability and permission reference.

Prompt package version, task definition version and evaluation suite version are explicit references. No implicit "latest" resolution is performed by this catalog.

## Status lifecycle

`draft → in_review → approved → retired`

The reference catalog enforces dependency approval when a task is marked approved. It does not itself authorize the reviewer or record an approval decision. Status changes must be performed by a future governed application service that verifies the responsible authority and preserves an audit trail.

## Current limitations

- In-memory composition only; no persistence or API.
- No schema registry or JSON Schema validator integration.
- No role catalogue cross-validation yet; `allowed_role_ids` is declarative and must be checked against Foundation/agent role registries by the application boundary.
- No data-classification policy engine; classification labels are metadata.
- No runtime invocation, authorization or approval.
- No department catalogues have been populated with approved live entries.
- No prompt/model/provider selection or evaluation execution is implemented.

## Acceptance coverage

The unit tests cover valid composition, duplicate IDs, missing service references, exact tool versioning, task/prompt tool allowlist, permission and capability ceilings, approval-gated tools, policy matching, immutable catalog composition and approved dependency state.

CI results must be checked against the latest commit SHA before marking this reference implementation Tested.
