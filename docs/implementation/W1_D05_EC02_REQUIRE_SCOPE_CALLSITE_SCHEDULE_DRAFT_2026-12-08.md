# D05 EC-02 Foundation require_scope Caller Schedule — Draft v0.1

**Status:** BOUNDED CALLER INVENTORY — NOT EXHAUSTIVE / NOT APPROVED
**Review date:** 2026-12-08
**Main baseline inspected:** `7c63a15be997c587d9a3daa3145796c0dc53ade0`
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
| `src/group_operating_systems/tools/foundation_context.py` | 49 | `def` | `self` | `actor_id: str` | `permission: str` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/foundation_context.py` | 50 | `self.foundation.access.` | `actor_id` | `permission` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/foundation_context.py` | 92 | `self.foundation.access.` | `employee_id` | `self.permission_ref` | `Scope(event.group_id, company_id=event.company_id, business_id=event.business_id)` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/foundation_context.py` | 102 | `self.foundation.access.` | `employee_id` | `self.permission_ref` | `Scope(                 str(envelope["group_id"]),                 company_id=envelope.get("company_id"),                 business_id=envelope.get("business_id"),             )` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tasks/application.py` | 33 | `def` | `self` | `actor_id: str` | `permission: str` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tasks/application.py` | 127 | `self.authorizer.` | `principal.employee_id` | `self.create_permission_ref` | `envelope.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/hr/service.py` | 90 | `self.authorizer.` | `trusted.principal.employee_id` | `permission` | `target_scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/broker.py` | 83 | `def` | `self` | `actor_id: str` | `permission: str` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/broker.py` | 357 | `self.authorizer.` | `trusted.principal.employee_id` | `manifest.required_permission_ref` | `task.scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/audit_anchor.py` | 98 | `self.authorizer.` | `trusted.principal.employee_id` | `permission` | `Scope(self.group_id)` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/tools/audit.py` | 503 | `self.authorizer.` | `trusted.principal.employee_id` | `self.permission_ref` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/legal/service.py` | 57 | `self.authorizer.` | `trusted.principal.employee_id` | `self.permission_refs[key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |
| `src/group_operating_systems/operations/query_service.py` | 119 | `self.authorizer.` | `trusted.principal.employee_id` | `self.permission_refs[permission_key]` | `scope` | Injected authorizer Protocol; concrete Foundation binding unproven | Candidate EC-02 only; expand exact permission ID values and prove caller-to-Foundation binding; map allow/deny/not-found outcomes |

### Batch 1 reconciliation

- Source files inspected: 8.
- Actual call expressions extracted: 13.
- Protocol declarations are excluded from the call count.
- A source-level call is not a proven Foundation audit producer until the concrete authorizer binding is traced through composition.
