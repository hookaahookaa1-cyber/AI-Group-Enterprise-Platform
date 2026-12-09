# W1 D05 — Helper Caller Fan-In Register (Bounded Current-Main Review)

**Review date:** 2026-12-08  
**Source baseline:** `999c30d0bfa0a6ac1da3353613e65db3190c9b78` (main after PR #1106)  
**Status:** BOUNDED HELPER-CALLER ENUMERATION — NO NEW D05 CLASS OR WITNESS ELIGIBILITY  
**Purpose:** Extend the direct 77-row Foundation AuditEvent constructor register with exact callers of three shared Foundation-producing helpers. This register does not replace the direct-constructor schedule or claim a repository-wide AST/dataflow census.

## 1. Scope and method

Directly inspected the current-main implementations of:

- `src/group_foundation/governance.py`
- `src/group_foundation/registry_service.py`
- `src/tia/application.py`

The review enumerates the call sites feeding their shared helper methods and records the source-level action/resource/scope/actor expressions. It distinguishes helper call sites from the single underlying `AuditEvent` constructor in each helper. No other source families are inferred from these three files.

## 2. Governance helper — four call sites, two D05 classes

`GovernanceService._audit(action, resource_type, resource_id, scope_key, actor_id, outcome, reason)` appends one Foundation `AuditEvent` with a generated event ID `audit:{uuid4().hex}`. Its four current callers are:

| Caller | Action | Resource type / ID | Scope | Actor | Outcome |
|---|---|---|---|---|---|
| `create_decision` | `decision.create` | `decision` / `decision_id` | validated caller `scope_key` | `requester_id` | `created` |
| `transition_decision` | `decision.transition` | `decision` / `decision_id` | persisted `record.scope_key` | `actor_id` | `target.value` |
| `create_policy` | `policy.create` | `policy` / `policy_id` | validated caller `scope_key` | `owner_id` | `created` |
| `transition_policy` | `policy.transition` | `policy` / `policy_id` | persisted `record.scope_key` | `actor_id` | `target.value` |

**Exact source revalidation (current main after PR #1119):**

- Decision outcomes are constrained by `DecisionStatus`: `draft`, `submitted`, `under_review`, `approved`, `rejected`, `deferred`, `superseded`, `withdrawn`. The valid transition graph is: DRAFT→SUBMITTED/WITHDRAWN; SUBMITTED→UNDER_REVIEW/WITHDRAWN; UNDER_REVIEW→APPROVED/REJECTED/DEFERRED/WITHDRAWN; APPROVED→SUPERSEDED; DEFERRED→SUBMITTED/WITHDRAWN; REJECTED/SUPERSEDED/WITHDRAWN terminal.
- Policy outcomes are constrained by `PolicyStatus`: `draft`, `active`, `inactive`, `retired`. Valid transitions: DRAFT→ACTIVE/RETIRED; ACTIVE→INACTIVE/RETIRED; INACTIVE→ACTIVE/RETIRED; RETIRED terminal.
- Trusted Foundation wrappers change actor lineage by caller: `create_decision_as` records the trusted employee ID as requester/preparer; non-Owner `transition_decision_as` records the trusted employee ID, while Owner final approve/reject records the Owner principal ID. `create_policy_as_owner` and `transition_policy_as_owner` record the Owner principal ID after trusted-context and Owner checks. The lower-level `DecisionPolicyService` methods accept raw actor strings and are not themselves the trusted identity boundary.
- Scope is validated against the existing Group/Company/Business registries at creation and persisted on transitions. This is a concrete structured-scope validation path, not proof that the audit event contains separately typed scope fields.
- All four successful mutations and helper appends execute inside `repository.transaction()`. The helper event ID is freshly generated as `audit:{uuid4().hex}`; it is not deterministic from the decision/policy identity. The helper passes no explicit correlation ID, so correlation depends on the AuditEvent default/current correlation context. Transition rationale is copied into `AuditEvent.reason`; D04 must decide whether this free-text field is permitted or must be minimized.
- Invalid transitions, failed authorization/SoD checks and failed preconditions are rejected before the mutation transaction and do not call this helper; no separate denial event is emitted by these four call paths.

**Test boundary:** `tests/test_decision_policy_governance.py` covers lifecycle/SoD, scope rejection, persistence/reopen and a broader transaction rollback scenario. Its rollback test forces a later duplicate SQL insert after a successful service call inside an outer transaction; it does not inject a direct `append_audit` rejection, append-then-error, lost commit acknowledgement or retry identity conflict. The governance-record migration tests are schema/reopen tests, not producer append-fault tests.

**D05 boundary:** decision actions remain EC-03; policy actions remain EC-04. The shared helper is not a fifth action family and does not justify collapsing these classes. This remains bounded to the four inspected callers; no additional action values or producer paths are inferred. The repository transaction is local atomicity evidence, not independent witness durability or a typed append acknowledgement.

## 3. Registry creation helper — ten callers, eight EC-06-eligible resource values

`RegistryService._record_registry_creation(resource_type, resource_id, scope_key)` emits:

- `actor_id="SYSTEM"`
- `action=f"registry.create.{resource_type}"`
- `resource_type=resource_type`
- `resource_id=resource_id`
- `scope_key=scope_key`
- `outcome="created"`
- `event_id=f"registry:create:{resource_type}:{resource_id}"`

The ten inspected callers are:

| Caller | Dynamic resource type | Resource ID | Scope expression | D05 disposition boundary |
|---|---|---|---|---|
| `register_group` | `group` | `record.group_id` | `group:{record.group_id}` | EC-06 approved resource |
| `register_company` | `company` | `record.company_id` | `group:{record.group_id}` | EC-06 approved resource |
| `register_business` | `business` | `record.business_id` | `business:{record.business_id}` | EC-06 approved resource |
| `register_legal_entity` | `legal_entity` | `record.legal_entity_id` | `company:{record.company_id}` | EC-06 approved resource |
| `register_department` | `department` | `record.department_id` | `organization:central` | EC-06 approved resource |
| `register_employee` | `employee` | `record.employee_id` | `employee:{record.employee_id}` | EC-06 approved resource |
| `register_role` | `role` | `record.role_id` | `department:{record.department_id}` or `organization:central` | EC-06 approved resource |
| `register_assignment` | `assignment` | `record.assignment_id` | business, else company, else group from `record.scope` | **Deferred / not included** in the current EC-06 decision |
| `register_identity` | `principal_identity` | `record.identity_id` | `employee:{record.employee_id}` | **EC-01**, not EC-06 |
| `register_reporting_relationship` | `reporting_relationship` | `record.relationship_id` | `group:{record.group_id}` | EC-06 approved resource |

The helper therefore has ten observed finite caller values, while the current EC-06 decision includes only Group, Company, Business, LegalEntity, Department, Employee, Role and ReportingRelationship. Do not widen EC-06 to include Assignment or PrincipalIdentity because the helper template accepts a string. Preserve the SYSTEM actor and the exact scope expressions; employee/identity scope strings are not automatically organizational scope. Each caller validates different parent/relationship conditions, so a common helper call does not erase per-resource validation or transaction distinctions.

## 4. TIA application helper — seventeen exact audit actions

`TIAApplication._audit(actor_id, action, resource_type, resource_id, business_id)` appends a Foundation `AuditEvent` using a generated `tia-audit:{uuid4().hex}` event ID. The helper receives the actor returned by the service's authorization path and a Business ID used to construct the Business scope. The exact current call-site values are:

| Action | Resource type | Call-site resource ID |
|---|---|---|
| `tia.request.create` | `trade_request` | stored request ID |
| `tia.request.read` | `trade_request` | requested request ID |
| `tia.counterparty.create` | `counterparty` | stored counterparty ID |
| `tia.counterparty.read` | `counterparty` | requested counterparty ID |
| `tia.evidence.add` | `evidence` | stored evidence ID |
| `tia.discovery.run` | `trade_request` | discovered request ID |
| `tia.evidence.add.website_inspection` | `evidence` | inspection evidence ID |
| `tia.website.inspect` | `counterparty` | inspected counterparty ID |
| `tia.verification.record` | `verification_check` | verification check ID |
| `tia.rfq.create` | `rfq_draft` | stored RFQ ID |
| `tia.rfq.read` | `rfq_draft` | requested RFQ ID |
| `tia.rfq.submit_for_approval` | `rfq_draft` | submitted RFQ ID |
| `tia.offer.receive` | `supplier_offer` | received offer ID |
| `tia.offer.read` | `trade_request` | requested trade-request ID |
| `tia.analysis.run` | `commercial_analysis` | analysis ID |
| `tia.risk.review` | `offer_risk_review` | risk-review ID |
| `tia.report.generate` | `tia_report` | report ID |

**Count correction:** the table contains 17 distinct helper call sites/actions in the inspected file. The separate `tia.rfq.dispatch` string is used as an approval-request action identifier in the RFQ submission path; it is not a call to the Foundation audit helper and is not evidence of an outbound dispatch. It must remain distinguished from `tia.rfq.submit_for_approval`.

The source uses the actor returned by `_authorize` / `_authorize_business`; the reviewed application boundary resolves that to the trusted context's employee ID. This is distinct from the TIA ToolBroker's role-ID actor and its separate `tia.tool.invoke` sink. Do not conflate the two streams. Business scope is passed as the Business ID to the helper; exact source validation and post-read audit ordering remain D02 concerns. The existing EC-08 decision supplies the class boundary; this register does not add actions or change D05 eligibility.

## 5. Coverage interpretation and open items

This helper register improves caller fan-in visibility but does not establish:

- exhaustive coverage of every Foundation `AuditEvent` producer, helper, wrapper, alternate API or runtime composition;
- all possible callers of the three helpers outside the inspected source files;
- complete dynamic action/resource catalogues beyond the exact callers shown;
- production actor or scope trust merely from helper parameters;
- transaction ownership, typed COMMITTED/REJECTED/UNKNOWN acknowledgement, stable event identity for every producer, or exact same-event read-back;
- snapshot-pinned complete Foundation history, independent witness custody, recovery, retention or deployed telemetry coverage.

The direct 77-row constructor register remains a separate bounded schedule. These helper callers are additional source-level call sites, not 17 or 10 additional direct constructor rows. The source-outbox relays, TIA Tool sink, SecretAccessAuditEvent, and Group Tool witnessed stream also remain distinct evidence paths.

## 6. Governance and validation

Documentation/source review only. No runtime, test, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior changed. No application tests were run.

No new D05 class, action inclusion, witness bridge, common event envelope, API, sink, provider or production authorization is created. A9, D05, GAP-06, GAP-07, A10 and W1 remain open; W1/#521 remains blocking W2. W0 remains active/not closed; W2–W7 remain unaccepted; TIA production integration remains gated until the accepted W7 and applicable Owner approvals.


## 7. Current-main revalidation — 2026-12-10

The original bounded helper inventory is refreshed by `W1_FOUNDATION_HELPER_FANIN_CURRENT_MAIN_REVALIDATION_2026-12-10.md` against main `102098cbea49d5de221d1b7fc96add448fb41506`. Governance remains four callers and Registry remains ten callers. TIAApplication has **25** current `self._audit` callsites (not 17 as listed in §4 of this older register); the current exact action/resource/caller/line map and source/test boundaries are recorded in the addendum. No D05 class, witness eligibility or D02 closure is added. The helper fan-in remains bounded and non-exhaustive.
