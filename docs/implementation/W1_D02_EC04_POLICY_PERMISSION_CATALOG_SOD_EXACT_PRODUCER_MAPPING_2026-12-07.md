# W1 D02 — EC-04 Policy, Permission Catalogue & SoD Exact Producer Mapping

**Date:** 2026-12-07  
**Status:** BOUNDED SOURCE MAPPING / REVIEW FINDINGS — NOT RUNTIME ACCEPTANCE  
**Source baseline:** PR #1067 head `2cad0e189195b55349fb34198f8eac097d5e9418`  
**Policy authority:** D05-W1-EC04-001  
**Related boundaries:** EC-02 access/permission grants and authority rules; EC-03 ApprovalRequest/ApprovalRecord/DecisionRecord; EC-05 evidence registration/integrity; D04 metadata minimization; GAP-06/GAP-07

## 1. Controlling D05 class boundary

EC-04 is limited to three families:
1. General `PolicyRecord`: `policy.create`, `policy.transition` (DRAFT, ACTIVE, INACTIVE, RETIRED).
2. Permission catalogue `PermissionDefinition`: `permission_catalog.create`, `permission_catalog.transition`; Owner-only activation/retirement. This family is explicitly deferred from EC-02.
3. Foundation workforce SoD policy version: `foundation.sod_policy.create_draft`, `foundation.sod_policy.approve`, preserving policy ID/version, Group scope and exact approval reference.

Do not include EC-02 permission grants, role-permission mappings, authority rules or authorization evaluations. Do not include EC-03 ApprovalRequest/ApprovalRecord or DecisionRecord. The EC-03 Owner approval is a separate source object referenced by SoD policy approval. Do not infer any other configuration/registry/catalogue event into EC-04.

## 2. General PolicyRecord lifecycle — `governance.py`

### 2.1 Exact observed producers

| Producer | Foundation action | Outcome | Actor / scope / resource | State and persistence |
|---|---|---|---|---|
| `DecisionPolicyService.create_policy` | `policy.create` | `created` | `owner_id` argument / validated `group:<id>`, `company:<id>` or `business:<id>` / `policy_id` | Creates PolicyRecord in DRAFT; inserts record and appends AuditEvent inside repository transaction |
| `DecisionPolicyService.transition_policy` | `policy.transition` | target status `active`, `inactive` or `retired` | `actor_id` argument / stored PolicyRecord scope / `policy_id` | Updates status and appends event inside repository transaction |

The PolicyRecord stores `policy_id`, integer `version`, title, status, scope_key, owner_id, statement, rationale, effective/expires/review timestamps, supersedes_policy_id and created/updated timestamps. The audit event stores resource identity, opaque scope string, actor, target status, reason and generated event ID; it does not include the policy statement or full policy payload.

### 2.2 Valid state transitions

- DRAFT → ACTIVE
- DRAFT → RETIRED
- ACTIVE → INACTIVE
- ACTIVE → RETIRED
- INACTIVE → ACTIVE
- INACTIVE → RETIRED
- RETIRED is terminal.

Every transition requires configured Owner principal equality (`actor_id == owner_id`). Deactivation and retirement require a non-empty rationale. Activation does not require a rationale. No separate event is emitted for invalid target/status, missing policy, non-Owner actor or missing retirement rationale; validation raises before mutation/audit.

### 2.3 Supersession/version semantics

Creation begins at version 1. A replacement policy must use a new policy ID and point `supersedes_policy_id` to an existing RETIRED policy in the exact same scope; replacement version becomes previous version + 1. A non-retired predecessor, missing predecessor or scope mismatch is rejected. Existing policy is not overwritten by the replacement.

The inspected service does not expose an explicit “latest policy” selector or immutable append-only policy-version repository. The status of each PolicyRecord is mutable; supersession is a linked new record. D05's latest-state/supersession requirement therefore needs an exact consumer/read-path inventory before claiming a single authoritative latest policy across all callers.

### 2.4 Trusted and compatibility entry paths

- `FoundationApplication.create_policy_as_owner` validates a live TrustedRequestContext and requires the enrolled Owner principal; it passes that configured Owner ID to `create_policy`.
- `FoundationApplication.transition_policy_as_owner` validates trusted context and Owner principal; it passes the configured Owner ID to `transition_policy`.
- Compatibility methods `FoundationApplication.create_policy` / `transition_policy` and direct `DecisionPolicyService` methods accept caller-supplied text IDs. The service compares transition actor string to configured Owner ID but does not authenticate the caller. `create_policy` accepts `owner_id` as caller input and does not itself prove that it is the enrolled Owner.
- Production exposure and all callers of compatibility/direct methods have not been fully inventoried. Do not claim every call is authenticated Owner-attributed until composition and entry-point restrictions are proven.

## 3. PermissionDefinition catalogue lifecycle — `permission_governance.py`

### 3.1 Exact observed producers

| Producer | Foundation action | Outcome | Actor / scope / resource | State and persistence |
|---|---|---|---|---|
| `PermissionGovernanceMixin.create_permission_definition` | `permission_catalog.create` | `draft` | `actor_id` / literal `governance:permission_catalog` / permission ID | Creates DRAFT definition; repository insert + audit append in repository transaction |
| `PermissionGovernanceMixin.transition_permission_definition` | `permission_catalog.transition` | target status `active` or `retired` | `actor_id` / literal `governance:permission_catalog` / permission ID | Updates status and approved_by; repository update + audit append in transaction |

PermissionDefinition fields observed: permission_id, description, owner_reserved, status (DRAFT/ACTIVE/RETIRED), approved_by. It has **no version field**, no supersedes reference, and no explicit scope field. The event scope is the catalogue namespace `governance:permission_catalog`, not a Group/Company/Business authorization scope. Do not parse it as one.

### 3.2 Valid state transitions and consequences

- DRAFT → ACTIVE
- DRAFT → RETIRED
- ACTIVE → RETIRED
- RETIRED is terminal.
- No ACTIVE → DRAFT, RETIRED → ACTIVE, or INACTIVE state exists for PermissionDefinition.
- All creation and lifecycle changes require exact configured Owner ID equality. Retirement requires a non-empty reason.
- Creating a catalogue entry does not grant access. Role-permission mapping and individual grant operations are EC-02 and separately require an ACTIVE catalogue entry.
- Retiring a permission causes authorization to deny it even if older grants/mappings remain persisted; those mappings/grants are not silently rewritten by the catalogue transition.

No event is emitted for failed Owner check, missing entry, invalid transition or missing retirement reason; these raise before mutation/audit.

### 3.3 Trusted and compatibility entry paths

- `FoundationApplication.create_permission_definition_as_owner` and `transition_permission_definition_as_owner` validate TrustedRequestContext and enrolled Owner principal, then call the mixin with the configured Owner ID.
- Direct `AccessController` / `PermissionGovernanceMixin` methods accept raw `actor_id` strings. These methods compare the string to configured Owner ID; they do not authenticate the caller.
- All direct/compatibility call sites and production composition roots are not yet proven closed to untrusted callers.

### 3.4 Version and identity gap

The D05 class objective asks for attributable versioned policy/control configuration, but PermissionDefinition source has no version, immutable revision, supersedes link or lifecycle history object. AuditEvent action/outcome gives a transition observation, not a catalogue version number. D02 cannot manufacture version semantics or infer a version from timestamps/event IDs. D05/Owner must decide whether existing stable permission ID plus event history is sufficient, or whether a separately authorized versioned source model is required. Until then, permission-definition version equivalence is NOT_PROVABLE.

## 4. Foundation SoD policy version lifecycle — `sod_policy_registry.py`

### 4.1 Exact observed producers

| Producer | Foundation action | Outcome | Actor / scope / resource | State and persistence |
|---|---|---|---|---|
| `SQLiteSeparationOfDutiesPolicyRepository.create_draft` | `foundation.sod_policy.create_draft` | `draft` | registered employee ID / `group:<group_id>` / `<policy_id>@<version>` | Inserts immutable payload/version row and appends Foundation AuditEvent in one Foundation repository transaction, requiring identical SQLite connection |
| `SQLiteSeparationOfDutiesPolicyRepository.approve` | `foundation.sod_policy.approve` | `approved` | configured Owner principal ID / `group:<group_id>` / `<policy_id>@<version>` | Changes DRAFT row to APPROVED and appends Foundation AuditEvent in one Foundation repository transaction, requiring identical SQLite connection |

The SoD policy payload is immutable and contains policy ID/version, Group ID, exact incompatible role pairs, approval request ID and approval evidence reference. The SQLite registry stores serialized payload, status and timestamps in append-only policy-version rows with a sequence. Duplicate `(policy_id, version)` is rejected. The registry requires the Foundation repository and SoD registry to share the same SQLite connection for create/approve.

### 4.2 Exact approval binding

Approval requires:
- the exact current Foundation ApprovalRequest for `foundation.sod.policy.approve` at `group:<group_id>`;
- approved request status and Owner approver;
- an independent reviewer distinct from requester/preparer/Owner and Owner-linked employees;
- a matching successful ApprovalRecord;
- active Owner-reserved permission definition and active OWNER_ONLY authority rule requiring independent review;
- the exact policy evidence reference present on the request;
- exactly one registered evidence record bound to that approval request, uploaded by requester, integrity-verified, and with SHA-256 equal to the canonical policy payload digest;
- live evidence integrity verification returning true.

The Foundation ApprovalRequest/ApprovalRecord remain EC-03. Evidence record/integrity result remain EC-05. The EC-04 SoD approval event references the approval request ID in its source `reason` field but remains a separate policy configuration event. Do not merge or double-count these records.

### 4.3 Latest-version semantics

`get_latest` selects the last inserted version for exact `policy_id` and Group using the registry sequence. `get_latest_approved` returns the latest row only if its status is APPROVED. A newer DRAFT or RETIRED version blocks fallback to an older APPROVED version. This is an explicit fail-closed latest-version rule.

The status enum includes DRAFT, APPROVED and RETIRED, but the inspected repository exposes `create_draft` and `approve` only; no retire/withdraw producer or `foundation.sod_policy.retire` AuditEvent was found. Do not invent a retirement action or infer that RETIRED can be reached through an approved call path. D05 must clarify whether retirement is intentionally unreachable in this increment or identify an exact producer.

### 4.4 Actor attribution and caller composition

- `create_draft` requires actor_id to be a registered Foundation employee, but accepts the ID as a raw argument and does not itself prove it came from a TrustedRequestContext.
- `approve` takes owner_id as a raw configured argument and verifies the exact approval snapshot against that ID. It does not itself receive a TrustedRequestContext; caller/composition must prove owner_id is the trusted enrolled Owner.
- Inspected test and Company Factory D09 integration call sites use the shared Foundation SQLite connection. They prove bounded integration patterns, not exhaustive production caller closure or live production identity binding.

## 5. Transaction, append-failure and evidence limits

- General PolicyRecord and PermissionDefinition mutation + AuditEvent append are enclosed in repository transaction contexts.
- SoD version insert/status update + Foundation AuditEvent append are enclosed in the Foundation repository transaction and share its SQLite connection.
- The in-memory repository transaction is a no-op. SQLite source/test transaction behavior does not prove production adapter durability or independent witness receipt.
- Focused tests inspected cover policy Owner-only lifecycle, valid/invalid transitions, policy supersession/version increment, SQLite reopen persistence, SoD exact Owner approval, stale/unapproved request rejection, duplicate version rejection, same-connection requirement, and newer-DRAFT blocking older-APPROVED fallback.
- The inspected focused test files do not establish comprehensive append-rejection, lost-acknowledgement, process-crash, or reopen-after-ambiguous-commit behavior for every EC-04 producer. The generic governance transaction rollback test is not a substitute for per-producer injected AuditEvent append failure and commit-ack ambiguity.
- No tests were executed in this work.

## 6. Cross-class boundaries and metadata minimization

- EC-02: permission/role-permission grants, authority rules, and authorization outcomes. PermissionDefinition lifecycle alone is EC-04.
- EC-03: Owner ApprovalRequest and ApprovalRecord referenced by SoD policy. The SoD policy configuration event is EC-04. DecisionRecord is EC-03.
- EC-05: SoD policy approval evidence registration and live content-integrity verification; keep content bytes, full payload and integrity operation separate from the EC-04 metadata event.
- EC-04 event scope strings are heterogeneous: Group/Company/Business for PolicyRecord, synthetic governance catalogue scope for PermissionDefinition, Group scope for SoD policy. Treat all as opaque source values; no universal parser or scope resolver.
- Preserve D04 decision: raw `reason` and its digest are excluded from the Foundation witness envelope, mapping fingerprint, manifest, cursor, receipt, recovery record and cross-source proof by default. Foundation's original AuditEvent remains authoritative for its source fields. Do not copy policy statements, full permission descriptions, incompatible-role payloads, evidence bytes, or commercial/employee details into the witness envelope without an exact approved allowlist.
- Witness eligibility is not an access-control rule. Routine authorized Group-wide reads, research, policy comparison, collaboration and analysis remain low-friction and do not require a witness lookup or per-record approval.

## 7. Required next evidence and decisions

1. Enumerate all callers/composition roots for PolicyRecord and PermissionDefinition direct/compatibility APIs; prove production mutations are reachable only through trusted Owner entry points.
2. Decide and document PermissionDefinition version semantics; current source has stable ID/status but no version or supersession field.
3. Enumerate PolicyRecord read/consumer paths and define exact latest/supersession semantics without timestamp inference or fallback to an older version after a newer terminal state.
4. Clarify whether SoD RETIRED is intentionally unreachable or identify an approved exact retirement producer/action; do not infer it.
5. Fault-test append rejection and lost acknowledgement for each policy/catalogue/SoD mutation, including repository reopen and UNKNOWN outcomes.
6. Prove SoD create/approve actor binding at production composition; raw employee/Owner ID parameters alone are not authenticated context.
7. Verify exact current approval/evidence snapshots under concurrent update and ensure approval evidence is not copied into audit metadata.
8. Reconcile all source fields with D04 allowlist and keep raw reason/reason digest excluded from witness envelope.
9. Preserve EC-02/EC-03/EC-05 boundaries and ordinary group-wide commercial collaboration.

## 8. Disposition and non-authorization

This is D02 source mapping under D05-W1-EC04-001, not a new policy decision. It does not approve new event classes/actions, version fields, schema/API, caller restrictions, resolver, Foundation-to-witness bridge, mandatory witness coverage, provider/database, permissions, credentials/keys, retention/legal hold/deletion/export, replay/restore, deployment or production operation. It does not approve any individual policy or permission definition, SoD policy content, exception or authority delegation. GAP-06/GAP-07 and W1/#521 remain open.
