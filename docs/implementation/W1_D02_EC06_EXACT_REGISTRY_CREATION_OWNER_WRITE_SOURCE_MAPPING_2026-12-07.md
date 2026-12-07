# W1 D02 EC-06 — Exact Registry Creation & Owner-Authorized Structural Write Mapping

**Date:** 2026-12-07  
**Status:** CURRENT-SOURCE MAPPING / CONDITIONAL DESIGN REVIEW — NOT TECHNICAL ACCEPTANCE  
**Source baseline:** PR #1067 head `af909ef620eb6813b74cc8923538dfc14ed836af`  
**Policy authority:** D05-W1-EC06-001 — APPROVE-WITH-CONDITIONS, revised policy-class boundary only  
**Related:** EC-01 identity classification; EC-02 permissions/authority; EC-03 approval records; EC-07 Company Factory workflow; D01-W1-EC05-EC11 operational review; D04-W1-EC05-EC11 records review; ARCHSEC-W1-EC05-EC11-001; AD-040.

> This document maps observed producers and source behavior. It does not approve an individual registry write, identity appointment, assignment, legal formation, ownership transfer, permission, schema, API, witness bridge, provider, retention rule, runtime change or production action.

## 1. D05 policy boundary and exact action families

D05-W1-EC06-001 approves a bounded policy-class boundary named **Registry Record Creation & Owner-Authorized Structural Writes** for these resource types only:
- `group`
- `company`
- `business`
- `legal_entity`
- `department`
- `employee`
- `role`
- `reporting_relationship`

Action templates:
- `registry.create.{resource_type}`
- `registry.owner_write.{resource_type}`

The eight values above are the approved EC-06 class boundary, not a claim that other source actions do not exist.

### Explicit classification exclusions / deferrals

| Source family | Disposition |
|---|---|
| `principal_identity` create | EC-01; preserve original source event, do not double-count in EC-06 |
| `external_identity.bind/state` | EC-01 |
| `assignment` create / Owner write | Deferred by D05 pending review of effective-access impact and EC-02/EC-01 reconciliation |
| Permission grants, role-permission mappings, authority rules, authorization outcomes | EC-02 |
| ApprovalRequest / ApprovalRecord / DecisionRecord | EC-03 |
| PolicyRecord, permission catalogue, SoD lifecycle | EC-04 |
| Company Factory Owner-decision preparation | EC-03 |
| Company Factory provisioning / workforce-fit / workforce-preparation | EC-07 |
| Legal incorporation, ownership transfer, merge, update, correction, deletion, deactivation, generic read/list | Not included; no action inferred |

The observed source currently emits ten resource-type values for both dynamic templates in the inspected Foundation modules. The two extra values are `assignment` and `principal_identity`; they are not EC-06. Do not silently classify all values merely because they pass through the same helper.

## 2. Producer and actor provenance

### 2.1 RegistryService creation producer

`src/group_foundation/registry_service.py` routes the following ten `register_*` methods through `_record_registry_creation`:

| Method | Action value | Actor | Resource ID | Observed scope key | Class disposition |
|---|---|---|---|---|---|
| `register_group` | `registry.create.group` | `SYSTEM` | group_id | `group:{group_id}` | EC-06 |
| `register_company` | `registry.create.company` | `SYSTEM` | company_id | `group:{group_id}` | EC-06 |
| `register_business` | `registry.create.business` | `SYSTEM` | business_id | `business:{business_id}` | EC-06 |
| `register_legal_entity` | `registry.create.legal_entity` | `SYSTEM` | legal_entity_id | `company:{company_id}` | EC-06 |
| `register_department` | `registry.create.department` | `SYSTEM` | department_id | `organization:central` | EC-06 |
| `register_employee` | `registry.create.employee` | `SYSTEM` | employee_id | `employee:{employee_id}` | EC-06 |
| `register_role` | `registry.create.role` | `SYSTEM` | role_id | `department:{department_id}` or `organization:central` | EC-06 |
| `register_assignment` | `registry.create.assignment` | `SYSTEM` | assignment_id | Business, Company or Group scope chosen from Assignment.scope | Deferred |
| `register_identity` | `registry.create.principal_identity` | `SYSTEM` | identity_id | `employee:{employee_id}` | EC-01 |
| `register_reporting_relationship` | `registry.create.reporting_relationship` | `SYSTEM` | relationship_id | `group:{group_id}` | EC-06 |

The helper emits deterministic event ID `registry:create:{resource_type}:{resource_id}`, action, resource type/ID, scope, outcome `created`, and the current correlation context. It does not receive or record the initiating human/agent principal. The SYSTEM actor is source fact and must not be rewritten as the Owner.

### 2.2 Owner-attributed application wrappers

The inspected `FoundationApplication` Owner wrapper family calls `_require_owner_context`, `_create_registry_record_as_owner` and `_audit_owner_registry_write`. The trusted context must be issued by this application, session-live, identity-bound and resolve to the enrolled Owner principal. The event actor is the enrolled Owner employee ID, not the principal ID.

| Wrapper | Owner event action | Resource ID | Observed scope key | EC-06 disposition |
|---|---|---|---|---|
| `create_group_as_owner` | `registry.owner_write.group` | group_id | `group:{group_id}` | EC-06 |
| `create_company_as_owner` | `registry.owner_write.company` | company_id | `group:{group_id}` | EC-06 |
| `create_business_as_owner` | `registry.owner_write.business` | business_id | `business:{business_id}` | EC-06 |
| `create_legal_entity_as_owner` | `registry.owner_write.legal_entity` | legal_entity_id | `company:{company_id}` | EC-06 |
| `create_department_as_owner` | `registry.owner_write.department` | department_id | `organization:central` | EC-06 |
| `create_employee_as_owner` | `registry.owner_write.employee` | employee_id | `employee:{employee_id}` | EC-06 |
| `create_role_as_owner` | `registry.owner_write.role` | role_id | department or central organization | EC-06 |
| `create_reporting_relationship_as_owner` | `registry.owner_write.reporting_relationship` | relationship_id | `group:{group_id}` | EC-06 |
| `create_assignment_as_owner` | `registry.owner_write.assignment` | assignment_id | selected Assignment scope | Deferred |
| `create_identity_as_owner` | `registry.owner_write.principal_identity` | identity_id | `employee:{employee_id}` | EC-01 |

The event ID is generated as `registry:owner-write:{resource_type}:{resource_id}:{uuid4}`; outcome is `created`. The Owner wrapper and RegistryService therefore produce two distinct Foundation AuditEvents for one Owner-mediated record creation:
1. `registry.create.*`, actor `SYSTEM`;
2. `registry.owner_write.*`, actor enrolled Owner employee ID.

Preserve both records and their correlation; do not merge, replace SYSTEM, or count the pair as two registry records. For direct/internal creation without the Owner wrapper, only the SYSTEM creation event is observed and the initiating actor is not proven by that event.

### 2.3 Compound Company + Business path

`create_company_and_business_as_owner` uses one outer repository transaction, calls the Owner wrapper for Company and then Business, and produces two SYSTEM creation events plus two separate Owner-write events. The cross-class Company Factory provisioning flow can invoke this path. Keep:
- EC-03 Owner decision / approval evidence;
- EC-07 Company Factory provisioning record/event;
- EC-06 Company and Business registry creation/Owner-write events

as separate but correlatable source records. Registry creation does not imply permissions, workforce provisioning, system activation, spending, launch, or legal incorporation.

## 3. Scope and parent binding observations

The scope strings below are the source's actual scope labels, not a canonical typed Group/Company/Business scope model.

| Resource | Parent/reference checks observed | Scope caveat |
|---|---|---|
| Group | non-empty ID/name | Self scope `group:{id}` |
| Company | referenced Group must exist | Event scope is parent Group, not Company |
| Business | Company must exist and its Group must match supplied Group | Event scope is Business itself |
| LegalEntity | Company must exist; registered name, jurisdiction and registration evidence reference required | Event scope is Company; evidence reference is a string reference, not proof of incorporation |
| Department | non-empty ID/name | Central organization; no Group/Company/Business ancestry |
| Employee | non-empty employee ID/name | Employee self-reference; employee personal profile must not be copied into audit |
| Role | non-empty role ID/title; optional Department must exist | Department or central organization |
| ReportingRelationship | manager and report employees exist; they cannot be same employee; Group exists | Group scope; no source proof here of both employees' Group membership |
| Assignment (deferred) | Employee, Role, Group and optional Company/Business ancestry checked; SQLite triggers also enforce parent consistency | Effective-access impact requires separate D05 decision |
| PrincipalIdentity (EC-01) | Employee exists; no second identity for employee; identity ID/type/status required | Employee scope |

Important implications:
- Opaque `scope_key` values must not be parsed or treated as interchangeable with Group/Company/Business authorization scopes.
- `employee:{id}`, `department:{id}`, `organization:central` and `business:{id}` are different scope classes; no universal resolver is established here.
- A Business record remains separate from Company and LegalEntity. A LegalEntity record plus evidence reference does not establish legal registration, beneficial ownership or legal status.
- Scope binding and actor provenance need source-specific validation; do not infer missing ancestry from names or mutable current registry state.

## 4. Transaction and failure boundaries

### 4.1 RegistryService

Each inspected `register_*` method performs validation/parent lookup, then wraps repository insertion plus SYSTEM audit append in `repository.transaction()`. The in-memory repository is explicitly a non-durable test adapter. SQLite is explicitly a development/reference adapter, not a production database decision.

### 4.2 Owner wrappers

The Owner helper validates the enrolled Owner context and performs the record creation callback plus Owner event under a repository transaction. The callback invokes RegistryService, which opens its own transaction scope; on SQLite this nests under the shared connection transaction mechanism. The intended atomic unit is:
- resource record;
- SYSTEM `registry.create.*` event;
- Owner `registry.owner_write.*` event.

The compound Company + Business path has an outer transaction encompassing both pairs.

### 4.3 Existing fault evidence

Inspected tests:
- `tests/test_registry_owner_write_atomicity.py`: SQLite test injects failure on `registry.owner_write.group` and verifies Group row, SYSTEM event and Owner event are all absent afterward.
- `tests/test_assignment_integrity_schema_migrations.py`: assignment insert validation and an audit-append failure test are present; assignment remains deferred from EC-06.
- `tests/test_foundation.py`: baseline registration, validation, Business/Company mismatch and legal-entity evidence-reference checks; these are not a complete EC-06 audit-failure matrix.
- `tests/test_registry_application.py`: registry/business scope and access behavior; not a complete Owner-write matrix.
- `tests/test_request_boundary.py`: trusted Owner context and Owner wrapper audit behavior are exercised for selected paths.

These files were inspected, not executed during this task.

### 4.4 Unproven failure cases

The single Owner atomicity test proves only Group Owner-event append rejection on the inspected SQLite reference adapter. It does not prove:
- SYSTEM append rejection for each resource type;
- Owner append rejection for each of the eight approved types;
- Company + Business partial failure at each of four audit appends;
- database commit acknowledgement loss, process interruption or reopen resolution;
- equivalent atomicity for all supported adapters;
- production durability, replication or independent witness;
- idempotent same-operation retry semantics.

A caller exception after uncertain commit must not be interpreted automatically as rollback. Preserve UNKNOWN until authoritative same-identity source read/reconciliation establishes the result. Never retry with a new logical record ID or blindly replay the Owner wrapper.

## 5. Producer census boundary and cross-module reachability

The current exact enumeration is bounded to:
- all ten `RegistryService.register_*` calls routed through `_record_registry_creation`;
- all ten current `FoundationApplication` Owner wrapper resource types routed through `_audit_owner_registry_write`;
- the inspected Company Factory caller of the compound Company + Business Owner path.

This is not a repository-wide producer census. A wider search found at least the Company Factory provisioning composition as a cross-module caller. Other direct service construction, scripts, tests, migration/import paths, internal provisioning and future adapters must be inventoried before asserting exhaustive reachability. The D05 decision itself explicitly records that its original source review was bounded, not a repository-wide completeness claim.

## 6. D01 / D04 / Architecture-Security reconciliation

- **D01:** preserve SYSTEM creation and separate Owner-attributed event; do not merge them. UNKNOWN and incident handling must not authorize blind retry/replay.
- **D04:** preserve source record identity and actor provenance; minimize audit data. Group, Company, Business and LegalEntity remain separate platform records. LegalEntity does not prove incorporation or legal status. No retention, legal hold, deletion or archival choice is made here.
- **Architecture/Security:** ARCHSEC-W1-EC06-001 identifies that SYSTEM + Owner source distinction is valid but direct/internal initiator provenance and all resource-family scopes are not proven; assignment may affect effective access. This mapping resolves the concrete current-module scope table but does not close the architecture review or establish a universal scope resolver.
- **AD-040:** independent assurance remains separate and outstanding; this internal source mapping is not certification.

## 7. Required closure evidence

1. Complete repository-wide reachable-callsite inventory for both dynamic templates, including production composition roots, direct/internal and Company Factory paths.
2. For each included resource, exact scope/parent invariants, identity provenance, actor mapping and resource identity binding; prove no cross-scope confusion or rebinding.
3. Append rejection, transaction rollback, lost acknowledgement, ambiguous commit and reopen/same-identity resolution for SYSTEM and Owner events across all eight resource types.
4. Compound Company + Business tests at every write/append boundary, including both source events per record.
5. Confirm Owner context trust/session validation at actual production entry points; distinguish principal ID from employee ID.
6. Explicit D05 disposition for assignment before classifying its source events; preserve principal_identity under EC-01.
7. D01 operational UNKNOWN/quarantine and no-blind-retry handling; D04 minimization and records advice; Architecture/Security scope and trust review; AD-040 independent assurance.
8. Keep legal formation, ownership transfer, beneficial ownership, permission grant, employee appointment, role delegation and launch outside EC-06 absent their own source and authority decisions.

## 8. Collaboration and business-throughput guardrail

EC-06 is an audit classification for structural registry creation and bounded Owner-attributed writes. It is not a new general internal access-control layer. It must not introduce per-record approvals or witness lookups for ordinary authorized group-wide commercial research, read, comparison, verification, analysis, coordination or knowledge reuse. Owner authorization remains specifically required for these structural-write wrappers; routine collaboration stays low-friction under the already approved group-wide sharing decisions.

## 9. Non-authorization and status

No individual registry creation, assignment, identity appointment, role/permission grant, legal incorporation, ownership transfer, schema/API/event-envelope change, scope resolver, witness bridge, provider/topology, credentials/key custody, retention/legal hold/deletion, replay/restore, deployment or production operation is approved. No application tests were run. SQLite/in-memory remain reference adapters, not production selections.

EC-06 D02 mapping is a bounded current-source draft pending full cross-department closure. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
