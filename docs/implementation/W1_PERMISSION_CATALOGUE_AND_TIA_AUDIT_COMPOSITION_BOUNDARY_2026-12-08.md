# W1 — Permission Catalogue and TIA Tool-Audit Composition Boundary

**Date:** 2026-12-08  
**Evidence baseline:** `main` commit `db011450ceafec41378cc6c7fd3e71a4874aa05f` (2026-12-09; post-PR #1231)  
**Disposition:** Source characterization only — W1 remains OPEN / BLOCKING W2. No runtime, permission, deployment, provider, credential, or production setting changed.

## 1. Purpose and scope

This note records a bounded source inspection of (a) the Foundation permission catalogue lifecycle and its test fixtures, and (b) the concrete TIA ToolBroker audit adapter and runtime composition factory. It distinguishes implemented source contracts from deployed catalogue contents, live grants, production composition, and durable audit evidence.

The inspection is not a database or deployment inspection. It does not establish what is active in any live environment.

## 2. Permission catalogue: implemented lifecycle versus populated runtime state

### 2.1 Implemented source contract

At the inspected baseline:

- `PermissionGovernanceMixin.create_permission_definition` creates a `PermissionDefinition` with `PermissionStatus.DRAFT`, writes it through the repository, and appends a `permission_catalog.create` audit event in the repository transaction.
- `transition_permission_definition` permits DRAFT → ACTIVE/RETIRED and ACTIVE → RETIRED; RETIRED is terminal. Activation/retirement is Owner-gated; retirement requires a reason. The transition and its audit append share the repository transaction.
- `AccessController.require` looks up the exact requested permission in `repository.permission_catalog` and denies when the entry is missing or not ACTIVE.
- Role mappings and individual grants also require an ACTIVE catalogue entry. Role mappings require Owner approval and a covering assignment; individual grants require an active assignment, an approved role mapping, and Owner approval.
- The SQLite reference repository has a `permission_catalog` table and loads/persists permission definitions. Its schema migration prepares/validates storage; it is not a policy seeding operation.

Relevant source files and inspected blob identities at the baseline:
- `src/group_foundation/permission_governance.py` — `ec5eef2c2a6aa7d3c06f610cb04c1a9d818fb79d`
- `src/group_foundation/access_control.py` — `33c03729b86a7256a9b84586ca99ec4678a035a3`
- `src/group_foundation/repository.py` — `af4ec7413a4a4f634fe77f022322256adea49528`
- `src/group_foundation/sqlite_repository.py` — `cbc8e89a2e6e4f952d696a837673d1d040dd9297`
- `src/group_foundation/application.py` — `a7ad3ff99c1b89224b6db3aa3fe7e403c2275a4a`

### 2.2 Test fixture is not a production permission inventory

`tests/permission_fixtures.py` defines nine test fixture identifiers:
- `business:read`
- `finance.commit`
- `legal.execute`
- `contract.bind`
- `subscription.activate`
- `strategy.restructure`
- `production.launch`
- `company.registry.create`
- `company.factory.post_preflight_decide`

Its `seed_permission_catalogue(app)` helper creates and activates these entries and creates authority rules for the Owner-reserved entries. The helper resides under `tests/` and is imported by test modules. It is evidence of a test fixture only. It does not establish a production seed, live catalogue contents, active role mappings, individual grants, workforce assignments, or deployed Owner approvals.

The source search also found permission definitions created directly inside additional test scenarios. Those scenario-specific entries likewise do not establish production state.

### 2.3 Runtime population remains unknown

The inspected source supports a governed Owner-mediated catalogue lifecycle, not a fixed complete production permission list. The bounded search did not identify an authoritative production bootstrap that populates the catalogue, nor a live database or runtime state from which active definitions/mappings/grants could be enumerated.

**Disposition:** Catalogue mechanism IMPLEMENTED in source; exact production catalogue contents, active mappings, grants, assignments, authority rules and live Owner approvals UNKNOWN / NOT PROVEN.

## 3. TIA ToolBroker audit sink: concrete adapter versus production composition

### 3.1 Concrete adapter contract

`src/tia/agents/audit_sink.py::FoundationRegistryToolAuditSink` accepts an injected `RegistryRepository` and checks that `append_audit` is callable. `record_attempt` validates required metadata and a typed Foundation `Scope`, derives a Business/Company/Group scope key, and appends a Foundation `AuditEvent` with fixed action `tia.tool.invoke`, resource type `tia_tool_invocation`, task ID as resource ID, outcome, correlation ID and a reason string containing task/tool/idempotency/payload-digest/approval/attempt references.

The adapter does not select or construct its repository. Its module documentation explicitly states that durability and retention are properties of the injected repository and that the in-memory and SQLite repositories included here are reference adapters, not production audit anchors. The append call has no typed COMMITTED/REJECTED/UNKNOWN acknowledgement in this adapter contract.

Inspected blob identity: `src/tia/agents/audit_sink.py` — `e9c66bb7acf0f890dd1426b55e566ae38d01b50e`.

### 3.2 Runtime factory is dependency injection, not a production launcher

`src/tia/agents/runtime.py::build_tia_agent_runtime` requires caller-supplied Foundation application, workload credential provider, executor, tool registry/adapters, invocation ledgers, and audit sink. It constructs a task worker and ToolBroker using the injected audit sink. It does not instantiate `FoundationRegistryToolAuditSink`, choose a Foundation repository, choose a production database, start a worker process, or activate tools. The module docstring says lifecycle remains caller-owned and that the factory does not start a worker process or activate tools.

The inspected runtime factory blob identity is `c72a6d1964cc388df44939d4d53a5ed2df501dbe`.

### 3.3 Composition test proves wiring only

`tests/test_tia_runtime_composition.py` constructs `FoundationApplication()` without a repository argument and injects `FoundationRegistryToolAuditSink(foundation.repository)` into the runtime factory. The Foundation application default is the in-memory repository. The test asserts that the worker and broker share the authorizer and that the broker receives the supplied ledger; it is a unit-level composition test, not a deployment test or durable audit test.

The bounded repository code search found this concrete sink construction in the runtime-composition tests, not a production application/launcher binding. Search coverage is not a proof about external deployment wiring.

**Disposition:** Concrete sink and injectable runtime factory IMPLEMENTED; production repository selection, runtime entrypoint/lifecycle, durable audit anchor, retention, read-back, independent failure domain and typed append acknowledgement UNKNOWN / NOT PROVEN.

## 4. What this evidence does and does not establish

| Question | Evidence disposition |
|---|---|
| Is there a permission catalogue data model and governed lifecycle? | YES — source implemented |
| Does the test fixture define nine permissions? | YES — test-only |
| Are those nine entries the deployed production catalogue? | NO EVIDENCE |
| Are active production mappings/grants/assignments known? | UNKNOWN |
| Does a concrete TIA Foundation audit adapter exist? | YES — source implemented |
| Does the TIA runtime factory inject the supplied sink? | YES — source implemented |
| Does the factory itself bind a production sink/repository or launch workers? | NO — it delegates composition/lifecycle to its caller |
| Is the composition test evidence of production durability? | NO |
| Is a production audit anchor/retention/read-back/acknowledgement proven? | NO |

## 5. Closure evidence still required

1. An Owner-authorized, versioned permission inventory with exact permission IDs, Owner-reserved classification, intended scope, role mappings, individual grants and active workforce assignments.
2. A controlled, read-only evidence export or attested runtime read-back of the actual permission catalogue and related grants/assignments/authority rules. Do not infer these from test fixtures or source constants.
3. The actual TIA application composition entrypoint and deployment manifest/configuration, identifying the selected Foundation repository, database, audit sink, credential provider, worker lifecycle and tool-adapter allowlist.
4. Evidence that the selected audit repository is durable and independently recoverable, with exact commit/read-back semantics, retention and failure-domain boundaries.
5. Typed append acknowledgement and retry/reconciliation evidence distinguishing committed, rejected and ambiguous outcomes, including append-then-error and lost-ack cases.
6. Preserve separate worker, role, employee/principal and task-scope provenance findings already recorded for FND-061; this note does not close those gates.

## 6. Governance disposition

This note changes documentation only. It does not activate permissions, create grants, change assignments, select a production repository, configure credentials, enable tools/providers, start workers, or authorize deployment.

W0 remains ACTIVE / NOT CLOSED. W1 remains OPEN / BLOCKING W2. W2–W7 remain unaccepted. No phase acceptance is claimed.


## 7. Permission-ID and audit-action bounds — current-main follow-up (2026-12-09)

The inspected source/schema does not establish a finite permission-ID grammar or maximum length:

- PermissionDefinition carries permission_id as str without field validation.
- PermissionGovernanceMixin.create_permission_definition checks only non-empty stripped permission_id and description.
- permission_catalog DDL uses permission_id TEXT PRIMARY KEY with no length/grammar CHECK.
- AccessController.require and ScopedAccessMixin.require_scope accept dynamic permission strings and use them as AuditEvent.action. FND-003 occurs before permission-catalog lookup, so even an unregistered permission string can be copied into the denial event action.
- AuditEvent fields are plain str values without model-level bounds. FND-005–011 event IDs interpolate actor_id, permission, business_id and sometimes audit count.

D04 must decide a bounded permission-ID grammar and maximum UTF-8 byte length; D02 must enforce validation before event creation and avoid embedding raw caller-controlled values in event IDs. Do not truncate values or silently choose a limit. The test fixture catalogue and TIA source constants are not production catalogue evidence.
