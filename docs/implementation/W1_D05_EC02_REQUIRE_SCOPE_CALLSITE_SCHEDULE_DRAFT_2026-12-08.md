# D05 EC-02 Foundation require_scope Caller Schedule — Draft v0.1

**Status:** BOUNDED CALLER INVENTORY — NOT EXHAUSTIVE / NOT APPROVED
**Review date:** 2026-12-08
**Main baseline inspected:** `7c63a15be997c587d9a3daa3145796c0dc53ade0`
**Composition-binding audit:** `docs/architecture/W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`
**Purpose:** enumerate the callers of the shared Foundation `ScopedAccessMixin.require_scope` authorization producer, because each allowed/denied/not-found outcome can create a Foundation AuditEvent with `action = permission` and scope-derived resource fields.

## 1. Rules

- Every row is a candidate EC-02 authorization-evaluation caller only where the concrete injected authorizer is proven to bind to Foundation `AccessController` / `ScopedAccessMixin`.
- Direct Foundation calls are distinguished from injected authorizer Protocols; Protocol call sites require composition-root binding proof before they are counted as Foundation events.
- The permission expression is the action field written by the shared denial/allow producer. Dynamic permission maps must be expanded to exact permission IDs.
- The scope expression is passed to Foundation `Scope`; the producer derives resource type, resource ID and scope_key from it. No string parsing is approved.
- `require_scope` emits a denial event for target-not-found and authorization-denied branches; on success it emits an allowed event. The exact outcome branch matrix is shared by the helper and must be mapped to every caller.
- This is not a complete D05 schedule, not row-level D05 approval, and not witness eligibility.

## 2. Source caller references — batch 1

| Source file | Line | Callee | Actor expression | Permission/action expression | Scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/group_operating_systems/tools/foundation_context.py` | 50 | `self.foundation.access` | `actor_id` | `permission` | `scope` | Direct Foundation access call | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/foundation_context.py` | 92 | `self.foundation.access` | `employee_id` | `self.permission_ref` | `Scope(event.group_id, company_id=event.company_id, business_id=event.business_id)` | Direct Foundation access call | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/foundation_context.py` | 102 | `self.foundation.access` | `employee_id` | `self.permission_ref` | `Scope(str(envelope["group_id"]), company_id=envelope.get("company_id"), business_id=envelope.get("business_id"))` | Direct Foundation access call | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tasks/application.py` | 127 | `self.authorizer` | `principal.employee_id` | `self.create_permission_ref` | `envelope.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/hr/service.py` | 90 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `target_scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/broker.py` | 357 | `self.authorizer` | `trusted.principal.employee_id` | `manifest.required_permission_ref` | `task.scope` | Source builder wires `FoundationGroupToolAuthorizer`, but `build_foundation_group_tool_broker` has no non-test caller found; not a production binding | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/audit_anchor.py` | 98 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `Scope(self.group_id)` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/audit.py` | 503 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_ref` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/legal/service.py` | 57 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/operations/query_service.py` | 119 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[permission_key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
### Batch 1 reconciliation

- Source files inspected: 8.
- Actual call expressions extracted: 10.
- Protocol declarations are excluded from the call count.
- A source-level call is not a proven Foundation audit producer until the concrete authorizer binding is traced through composition.

## 3. Source caller references — batch 2

| Source file | Line | Callee | Actor expression | Permission/action expression | Scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/group_operating_systems/strategy/venture_intake.py` | 247 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/sla_dead_letter_governance.py` | 92 | `self.authorizer` | `trusted.principal.employee_id` | `self.PERMISSIONS[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/company_blueprint.py` | 303 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/venture_evaluation.py` | 435 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/venture_classification.py` | 315 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/venture_evaluation_report.py` | 432 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/venture_approved_draft_task_creation.py` | 163 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_ref` | `proposal.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/venture_approved_draft_task_creation.py` | 323 | `self.task_creation.authorizer` | `trusted.principal.employee_id` | `self.task_creation.create_permission_ref` | `proposal.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/ai_group_platform/incident_workflow.py` | 64 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |

### Batch 2 reconciliation

- Source files inspected: 8.
- Actual call expressions extracted: 9.
- Permission references are often dictionary-backed; exact values must be expanded from the owning service's permission map and the active permission catalogue.
- `incident_workflow.py` uses an injected authorizer; composition binding to Foundation must be proven rather than assumed.

## 4. Source caller references — batch 3

| Source file | Line | Callee | Actor expression | Permission/action expression | Scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/group_operating_systems/tasks/sla_clock.py` | 126 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs["pause"]` | `record.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/sla_clock.py` | 157 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs["resume"]` | `record.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_foundation/application.py` | 654 | `self.access` | `employee_id` | `permission` | `scope` | Direct Foundation access call | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/finance/ledger_service.py` | 34 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/finance/tax_service.py` | 35 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/ai_group_platform/internal_notifications.py` | 190 | `self.authorizer` | `trusted.principal.employee_id` | `self.PERMISSIONS["read"]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/ai_group_platform/internal_notifications.py` | 217 | `self.authorizer` | `trusted.principal.employee_id` | `self.PERMISSIONS[permission]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/finance/budget_service.py` | 36 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/knowledge/service.py` | 41 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |

### Batch 3 reconciliation

- Source files inspected: 8.
- Actual call expressions extracted: 9.
- The Foundation ApplicationService call is a direct access-controller delegation; service-layer callers remain subject to exact scope and permission-reference expansion.
- The `scoped_access.py` method definition is excluded from caller counts; it is the shared producer implementation.

## 5. Source caller references — batch 4

| Source file | Line | Callee | Actor expression | Permission/action expression | Scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/group_operating_systems/tasks/sla_service.py` | 39 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/handoffs.py` | 590 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `source_scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/handoffs.py` | 708 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/workforce/agent_service.py` | 87 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/outputs.py` | 410 | `self.authorizer` | `trusted.principal.employee_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/research/service.py` | 46 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/strategy/service.py` | 43 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/sla_review_reporting.py` | 103 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_ref` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/marketing/service.py` | 54 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |

### Batch 4 reconciliation

- Source files inspected: 8.
- Actual call expressions extracted: 9.
- Service-level `permission_refs` maps require exact key-to-permission expansion; the permission expression alone is not a finite action catalogue.
- `outputs.py` authorizer binding remains a separate TaskOutputAuditSink concern and must not be conflated with the TaskOutputAuditSink evidence port.

## 6. Source caller references — batch 5

| Source file | Line | Callee | Actor expression | Permission/action expression | Scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/group_operating_systems/technology/service.py` | 45 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/finance/invoice_service.py` | 40 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/hr/lifecycle_service.py` | 54 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/sla_review_workflow.py` | 175 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[action]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/tasks/lifecycle_application.py` | 176 | `self.authorizer` | `principal.employee_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |
| `src/group_operating_systems/knowledge/learning_service.py` | 44 | `self.authorizer` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; permission-map key/value expansion and concrete authorizer binding required |

### Batch 5 reconciliation

- Source files inspected: 6.
- Actual call expressions extracted: 6.
- The source search's 38 source-file matches are now represented by 5 bounded batches; the total call count is calculated in the final summary below.
- The scan remains dependent on the GitHub code-search result set and does not prove that every dynamically constructed authorizer call or indirect adapter binding was found.

## 7. Bounded caller census summary

- GitHub code search returned 80 total `require_scope(` matches; 38 matches were in 38 source files. One source file contains only the shared method definition. After excluding Protocol/method definitions, the bounded source inspection extracted **43 actual call expressions across 37 source files**.
- Of the 43 call expressions, **4 are direct Foundation access-controller delegations** (`self.foundation.access` / `self.access`), **1 GroupToolBroker call uses a source builder that wires `FoundationGroupToolAuthorizer`, but the builder has no non-test caller found in the bounded search; it is not an established production binding. 38 use injected authorizer Protocols with no proven in-repository production Foundation binding.**
- The shared `ScopedAccessMixin.require_scope` implementation emits the action as the evaluated permission ID, derives resource type/resource ID/scope key from the exact `Scope`, records an `allowed` event on success, and records `denied` for target-not-found or authorization-denied branches. This is one shared producer with multiple caller sites, not 43 separate event constructors.
- Sections 2–6 cover `require_scope` callers; section 8 adds a bounded pass of 10 `AccessController.require` source calls across two files. This does not establish exhaustive caller coverage for either entry point.
- The `audit_anchor.py` and `audit.py` adapter authorizers remain unproven because the broker builder receives adapters as an external argument and does not construct/bind those adapter authorizers. The permission expressions are mostly map-backed (`permission_refs`, `PERMISSIONS`, `permission_ref`), constant-backed in `AuthorizedPlatformCommandService`, or caller-supplied. Their exact reachable permission IDs must be expanded from the owning service maps and composition roots.

**Remaining work:** locate the authoritative production composition root; prove the 38 injected authorizer bindings and the test-only GroupToolBroker builder path (or explicitly exclude non-Foundation implementations), expand the exact permission IDs and their source call paths, expand the bounded 10-call `AccessController.require` pass into an exhaustive caller inventory, and map each callsite's transaction/append/acknowledgement behavior. Until then this is BOUNDED / DRAFT / NOT APPROVED; no witness eligibility or runtime authorization is implied.
## 8. AccessController.require caller references — bounded source pass

The separate business-scoped `AccessController.require(actor_id, permission, business_id)` path has **10 actual source call expressions across 2 source files**:

| Source file | Line | Callee | Actor expression | Permission/action expression | Business scope expression | Binding status | D05 status / note |
|---|---:|---|---|---|---|---|---|
| `src/ai_group_platform/authorized_service.py` | 32 | `self.access` | `actor_id` | `self.EVENT_PUBLISH_PERMISSION` | `envelope.business_id` | Injected access_controller; `AuthorizedPlatformCommandService` construction found only in tests; no source production binding found | Candidate EC-02 only; exact permission values / binding still required |
| `src/ai_group_platform/authorized_service.py` | 40 | `self.access` | `actor_id` | `self.SCHEDULE_MANAGE_PERMISSION` | `schedule.business_id` | Injected access_controller; concrete Foundation binding unproven | Candidate EC-02 only; exact permission values / binding still required |
| `src/ai_group_platform/authorized_service.py` | 63 | `self.access` | `actor_id` | `self.SCHEDULE_MANAGE_PERMISSION` | `business_id` | Injected access_controller; concrete Foundation binding unproven | Candidate EC-02 only; exact permission values / binding still required |
| `src/ai_group_platform/authorized_service.py` | 78 | `self.access` | `actor_id` | `self.SCHEDULE_AUDIT_READ_PERMISSION` | `business_id` | Injected access_controller; concrete Foundation binding unproven | Candidate EC-02 only; exact permission values / binding still required |
| `src/ai_group_platform/authorized_service.py` | 91 | `self.access` | `actor_id` | `self.SCHEDULE_AUDIT_READ_PERMISSION` | `business_id` | Injected access_controller; concrete Foundation binding unproven | Candidate EC-02 only; exact permission values / binding still required |
| `src/ai_group_platform/authorized_service.py` | 104 | `self.access` | `actor_id` | `self.DEAD_LETTER_READ_PERMISSION` | `business_id` | Injected access_controller; concrete Foundation binding unproven | Candidate EC-02 only; exact permission values / binding still required |
| `src/group_foundation/application.py` | 647 | `self.access` | `employee_id` | `permission` | `business_id` | Direct FoundationApplication-owned AccessController | Candidate EC-02 only; exact permission values / binding still required |
| `src/group_foundation/application.py` | 681 | `self.access` | `employee_id` | `permission` | `business_id` | Direct FoundationApplication-owned AccessController | Candidate EC-02 only; exact permission values / binding still required |
| `src/group_foundation/application.py` | 1341 | `self.access` | `actor_id` | `permission` | `business_id` | Direct FoundationApplication-owned AccessController | Candidate EC-02 only; exact permission values / binding still required |
| `src/group_foundation/application.py` | 1364 | `self.access` | `employee_id` | `incident:manage` | `business_id` | Direct FoundationApplication-owned AccessController | Candidate EC-02 only; exact permission values / binding still required |

### AccessController.require reconciliation

- Four calls in `FoundationApplication` directly use the `AccessController` created and owned by that FoundationApplication.
- Six calls in `AuthorizedPlatformCommandService` use an injected `access_controller`; targeted search found only test instantiations of the class and no source production construction.
- `AuthorizedPlatformCommandService` defines four exact permission constants: `platform.event.publish`, `platform.schedule.manage`, `platform.schedule.audit.read`, and `platform.dead_letter.read` (with schedule permissions reused across multiple calls).
- The FoundationApplication methods also accept a dynamic `permission` argument; the caller-supplied permission value set is not yet enumerated. One incident lifecycle call uses the literal `incident:manage`.
- The `AccessController.require` producer records business-scoped resource identity (`resource_type=business`, `resource_id=business_id`, `scope_key=business:{business_id}`); exact transaction and append/ack semantics remain governed by the producer implementation and require D02 mapping.

**Scope:** this section covers source call expressions only; it does not count tests or prove every runtime composition. These 10 callers complement, and do not add to, the 77 direct AuditEvent constructor occurrences.

## 9. Permission-catalogue action semantics — 2026-12-08

For a call that is proven to reach Foundation `ScopedAccessMixin.require_scope` or `AccessController.require`, the `action` value written to `AuditEvent` is the exact permission ID passed by the caller. The Foundation implementation looks that ID up in `repository.permission_catalog` and requires an active `PermissionDefinition` before authorizing. The event action is therefore a runtime permission-catalog ID, not the caller's local map key (`ledger_read`, `pause`, etc.) and not a generated display label.

This creates a two-part source schedule: (1) caller map key / constant / manifest reference; (2) exact permission ID value resolved at runtime. The permission catalogue is governed separately under EC-04. A static source scan can identify constants and map keys, but it cannot assert the current active runtime catalogue contents. No runtime database was inspected in this review.

For the injected authorizer Protocol calls whose Foundation binding is unproven, this Foundation catalogue-validation behavior must not be assumed. The exact authorizer implementation and permission resolution must be established before treating the event action as an EC-02 Foundation permission ID.

**D05 rule:** retain the exact permission ID value in the source event; do not replace it with the local key or a normalized alias. Require active catalogue membership on the Foundation-bound path. Enumerate runtime catalogue contents only from the authoritative repository snapshot when one is available.

## 10. Current-main supersession — AccessController caller pass — 14 December 2026

The Section 8 ten-call inventory is a historical 8 December snapshot. PR #1514 merged at 75066d9af251ff1f390fd04d73e9379b2d6e0181 and removed the six `self.access.require` expressions from `src/ai_group_platform/authorized_service.py`. That service now requires a concrete FoundationApplication and makes six calls to `FoundationApplication.check_business_access_as(context, permission=..., business_id=...)`. The helper validates the exact TrustedRequestContext through `_trusted_employee_id` before invoking its Foundation-owned AccessController.

Current bounded source count: three direct `AccessController.require` expressions remain in FoundationApplication; six additional source callers now reach the trusted Business facade through AuthorizedPlatformCommandService. The class has only test constructions in the bounded repository search, so production composition/external ingress remains unproven. The 38 injected `require_scope` bindings and all 11 D05 EC-02 rows remain open/UNKNOWN. Do not infer W1 acceptance from this source-only binding improvement.
