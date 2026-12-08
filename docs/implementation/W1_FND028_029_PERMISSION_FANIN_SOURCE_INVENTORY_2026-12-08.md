# FND-028–029 — Current-Main Permission Fan-In Inventory

**Date:** 2026-12-08  
**Baseline:** current `main` after PR #1141  
**Status:** BOUNDED SOURCE VALUE INVENTORY — RUNTIME CATALOGUE / PRODUCTION COMPOSITION UNKNOWN  
**Related:** FND-028–029; `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`; `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`; `W1_FND028_029_SCOPEDACCESS_SOURCE_CALLER_CHARACTERIZATION_2026-12-08.md`.

## 1. Purpose and limits

This note advances the permission-fan-in part of FND-028–029 by separating:
1. permission IDs fixed/defaulted in source;
2. caller-supplied values and constructor-injected permission maps;
3. local map keys that select a permission value but are not themselves the Foundation audit action; and
4. runtime permission-catalogue state, which is not available from this source inspection.

The D05 draft's bounded schedule remains **43 `require_scope` call expressions across 37 source files**. This note does not turn that bounded search into an exhaustive AST/dataflow inventory. It does not change EC-02, D05 row dispositions, production bindings or witness eligibility.

## 2. Source-known literal/default permission IDs

The following exact values are visible in current source definitions and are therefore source-known candidates. Their presence in source does not prove active membership in a deployed Foundation permission catalogue or production call reachability.

| Source | Exact permission ID | Call/use context | Binding note |
|---|---|---|---|
| `src/ai_group_platform/incident_workflow.py` | `operations.incident.read` | `get`, `list_active` | Injected authorizer; service construction/production Foundation binding not proven |
| same | `operations.incident.acknowledge` | transition to ACKNOWLEDGED | Same |
| same | `operations.incident.mitigate` | transition to MITIGATING | Same |
| same | `operations.incident.resolve` | transition to RESOLVED | Same |
| same | `operations.incident.close` | transition to CLOSED | Same |
| `src/ai_group_platform/internal_notifications.py` | `operations.notification.read` | inbox list/read | Injected authorizer; production binding not proven |
| same | `operations.notification.acknowledge` | acknowledgement transition | Same |
| same | `operations.notification.resolve` | resolution transition | Same |
| `src/group_operating_systems/tasks/sla_dead_letter_governance.py` | `operations.outbox.dead_letter.read` | dead-letter list/read | Injected authorizer; production binding not proven |
| same | `operations.outbox.dead_letter.replay` | replay request | Same |
| `src/group_operating_systems/tasks/sla_clock.py` | `sla.task.pause` | pause exact SLA task | Permission map is constructor-validated to this exact value |
| same | `sla.task.resume` | resume exact SLA task | Same |
| `src/group_operating_systems/tasks/sla_review_workflow.py` | `operations.sla.review.claim` | claim review case | Constructor-validated exact map |
| same | `operations.sla.review.decide` | decide review case | Same |
| `src/group_operating_systems/tasks/sla_review_reporting.py` | `operations.sla.review.report` | report authorization | Default constructor value; caller may supply an override |
| `src/group_operating_systems/tools/audit.py` | `group.tool.audit.read` | audit read authorization | Default constructor value; actual adapter composition remains separately gated |
| `src/group_operating_systems/tools/audit_anchor.py` | `group.tool.audit.anchor` | anchor authorization | Constructor default |
| same | `group.tool.audit.integrity.read` | integrity verification authorization | Constructor default |
| `src/group_operating_systems/tools/foundation_context.py` | no literal ID | append-witness authorization | `audit_permission_ref` is caller-injected into builder/authorizer |

The values above are not a finite active catalogue. They are exact source strings and must be checked against an authoritative runtime repository snapshot before any claim that Foundation will accept them.

## 3. Constructor-injected maps and permission references

For these call families, source establishes accepted local keys or required map shape, but not the permission ID values. The event action is the evaluated value passed to `require_scope`, not the local key shown below.

| Source family | Required local keys / injected refs | Source value status |
|---|---|---|
| `group_operating_systems/tools/foundation_context.py` | `audit_permission_ref` | Caller-injected string; no literal permission ID |
| `group_operating_systems/tasks/application.py` | `create_permission_ref` | Caller-injected string |
| `group_operating_systems/hr/service.py` | `read_permission_ref`, `write_permission_ref` | Caller-injected strings |
| `group_operating_systems/legal/service.py` | `entity.create`, `entity.verify`, `entity.activate`, `contract.create`, `contract.submit`, `contract.review`, `contract.approve`, `contract.record_execution`, `obligation.create`, `obligation.review`, `obligation.activate`, `obligation.complete`, `legal.read` | Exact map keys enforced; values injected |
| `group_operating_systems/operations/query_service.py` | `task.read`, `handoff.read`, `service.catalog.read`, `operations.report.read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/venture_intake.py` | `create`, `read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/company_blueprint.py` | `create`, `read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/venture_evaluation.py` | `create`, `read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/venture_classification.py` | `classify`, `read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/venture_evaluation_report.py` | `create`, `read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/venture_approved_draft_task_creation.py` | `draft_creation_permission_ref`; nested `task_creation.create_permission_ref` | Both caller-injected strings |
| `group_operating_systems/finance/ledger_service.py` | `account.create`, `account.read`, `journal.create`, `journal.post`, `ledger.read` | Exact map keys enforced; values injected |
| `group_operating_systems/finance/tax_service.py` | `tax.evidence.create`, `tax.evidence.review`, `tax.evidence.activate`, `tax.evidence.read` | Exact map keys enforced; values injected |
| `group_operating_systems/finance/budget_service.py` | `budget.create`, `budget.submit`, `budget.approve`, `budget.read` | Exact map keys enforced; values injected |
| `group_operating_systems/knowledge/service.py` | `knowledge.create`, `knowledge.review`, `knowledge.publish`, `knowledge.supersede`, `knowledge.archive`, `knowledge.read` | Exact map keys enforced; values injected |
| `group_operating_systems/tasks/sla_service.py` | `sla.profile.create`, `sla.task.start`, `sla.task.breach`, `sla.task.complete`, `sla.report.read` | Exact map keys enforced; values injected |
| `group_operating_systems/tasks/handoffs.py` | `HandoffStatus` values, including mandatory PROPOSED, ACCEPTED and REJECTED | Caller-injected mapping; values validated as non-empty strings |
| `group_operating_systems/workforce/agent_service.py` | `read_permission_ref`, `write_permission_ref` | Caller-injected strings |
| `group_operating_systems/tasks/outputs.py` | `submit_permission_ref`, `review_permission_ref` | Caller-injected strings |
| `group_operating_systems/research/service.py` | `source.create`, `source.review`, `source.approve`, `project.create`, `project.activate`, `evidence.capture`, `evidence.verify`, `finding.create`, `finding.review`, `report.create`, `report.review`, `report.approve`, `research.read` | Exact map keys enforced; values injected |
| `group_operating_systems/strategy/service.py` | `objective.create`, `objective.approve`, `objective.read`, `opportunity.create`, `opportunity.advance`, `opportunity.read`, `market_sizing.create`, `market_sizing.review`, `business_case.create`, `business_case.review`, `business_case.approve`, `revenue.record`, `portfolio.read` | Exact map keys enforced; values injected |
| `group_operating_systems/marketing/service.py` | `brand.create`, `brand.approve`, `product_brief.create`, `product_brief.review`, `asset.create`, `asset.render_record`, `asset.review`, `asset.approve`, `campaign.create`, `campaign.review`, `campaign.approve`, `listing.create`, `listing.submit`, `listing.review`, `listing.approve`, `listing.record_publication`, `lead.create`, `lead.read`, `performance.record`, `marketing.read` | Exact map keys enforced; values injected |
| `group_operating_systems/technology/service.py` | Service, change, release, incident, backup, security and SLO keys | Exact required key set enforced; values injected |
| `group_operating_systems/finance/invoice_service.py` | `invoice.create`, `invoice.tax.calculate`, `invoice.review`, `invoice.approve`, `invoice.posting.record`, `settlement.record`, `settlement.verify`, `invoice.read` | Exact map keys enforced; values injected |
| `group_operating_systems/hr/lifecycle_service.py` | Onboarding, offboarding, training, performance and `hr.lifecycle.read` keys | Exact required key set enforced; values injected |
| `group_operating_systems/knowledge/learning_service.py` | Module, assessment, path, assignment and `learning.read` keys | Exact required key set enforced; values injected |
| `group_operating_systems/tasks/lifecycle_application.py` | `AssignmentStatus` → transition permission mapping | Caller-injected map; each supported value must be non-empty |

For `FoundationApplication.check_scope_access_as`, the `permission` argument is dynamic and the method itself does not define a finite permission set. The raw compatibility method `check_business_access` also accepts a caller-supplied permission and actor ID. These require caller fan-in beyond the local Foundation method definitions.

## 4. Values that must not be conflated

- A local key such as `invoice.create` is a constructor-map key. It is not necessarily the event action. The actual value stored in the map is passed to Foundation and becomes `AuditEvent.action`.
- A non-empty string validation is not proof of an approved permission ID.
- An exact key-set validation is not proof that the values are active in the Foundation catalogue.
- A test fixture or test-injected map is not proof of production wiring or current runtime catalogue membership.
- A direct call to `self.foundation.access.require_scope` proves a concrete Foundation delegation in that class; it does not prove that the class or its builder is constructed by a production application.
- A trusted employee ID passed to an injected authorizer Protocol does not prove that the injected object is Foundation's `ScopedAccessMixin`.

## 5. Composition and catalogue disposition

The existing bounded composition audit reports:
- 43 source call expressions across 37 files;
- 4 direct Foundation access-controller delegations;
- 1 builder-defined Group Tool authorizer path whose builder has no non-test caller found in the bounded search;
- 38 injected authorizer Protocol calls without proven in-repository production Foundation binding.

The runtime permission catalogue and active status remain **UNKNOWN**. No deployed database or production runtime snapshot was inspected. This source inventory therefore does not resolve FND-028–029 to a finite production action set.

## 6. Closure requirements

1. Trace each injected permission map to its actual composition root and capture the exact values passed at runtime.
2. Prove which authorizer instances are Foundation `AccessController`/ `ScopedAccessMixin` implementations and which are non-Foundation or test-only.
3. Compare exact evaluated permission IDs against an authoritative permission-catalogue snapshot, including ACTIVE status and Owner-reserved flag.
4. Trace dynamic `permission` arguments through every reachable caller of `FoundationApplication.check_scope_access_as` and `check_business_access`.
5. Preserve map keys separately from permission ID values in the D05 schedule.
6. Keep FND-028–029 **UNKNOWN / NOT_PROVABLE** until the caller, permission value, active catalogue, actor/scope and composition evidence are joined.

## 7. Current disposition and non-authorization

**Permission fan-in: PARTIAL SOURCE INVENTORY; PRODUCTION PERMISSION SET UNKNOWN.** This note identifies the exact source literals/defaults and constructor map shapes found in the bounded caller schedule. It does not establish that all listed IDs are active, reachable or used by production. FND-028–029 remain D05 UNKNOWN / NOT_PROVABLE and D02 OPEN.

Documentation/source review only. No application source or tests were changed or executed. No permission catalogue, grant, assignment, schema, API, provider, credential, key, retention, export, deployment, production setting or external integration was changed or authorized. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
