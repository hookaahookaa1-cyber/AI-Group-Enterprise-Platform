# W1 D05 EC-02 — injected require_scope construction trace (bounded addendum)

**Review date:** 2026-12-15  
**Base:** current `main` following PR #1582  
**Status:** BOUNDED CONSTRUCTION SEARCH — NOT EXHAUSTIVE / NOT AN ACCEPTANCE WITNESS  
**Purpose:** extend the 43-call / 37-file source schedule with exact-constructor-name searches for selected injected-authorizer callers and record what those searches do and do not establish.

## 1. Scope and method

The source schedule identifies 43 actual `require_scope` call expressions across 37 source files: four direct Foundation access-controller delegations, one GroupToolBroker call created by a source factory, and 38 calls through injected authorizer Protocols.

This addendum follows the injected callers by:
- inspecting the caller's service constructor and the authorizer/permission/scope expressions;
- searching the current default branch for the exact service-constructor expression;
- classifying returned callsites as tests, source factory, documentation, or no exact result;
- recording the limits of exact-name search.

A result confined to tests means only that the bounded exact-name search found test construction. It does not prove that no alias, factory, dependency container, reflection path, external package, deployment wiring, or unindexed construction exists. A no-result search is weaker still and remains UNKNOWN.

No runtime database, deployed process, external composition, active permission catalogue, or production dependency container was inspected. No production authorizer binding is inferred from Protocol compatibility, constructor parameter names, test doubles, or class-level permission maps.

## 2. Construction-search results

| Caller/service | Source permission input | Actor and scope at call | Exact constructor search result | Binding disposition |
|---|---|---|---|---|
| `TaskCreationApplicationService` (`tasks/application.py`) | Required scalar `create_permission_ref`; non-empty validation only | `principal.employee_id`; `envelope.scope` | `tests/test_task_creation_application_service.py`, `tests/test_d01_integrated_task_cycle.py`, `tests/test_venture_approved_draft_task_creation.py` | Test construction found; injected authorizer's concrete type not established in production |
| `HumanTalentProfileService` (`hr/service.py`) | Required scalar read/write refs; non-empty validation only | `trusted.principal.employee_id`; profile's typed `Scope` | `tests/test_human_talent_registry.py` | Test construction found; production binding unknown |
| `GroupToolBroker` / `build_foundation_group_tool_broker` | Broker call uses `manifest.required_permission_ref`; factory separately accepts `audit_permission_ref` | `trusted.principal.employee_id`; `task.scope` | Direct broker construction in tests; source factory is the only bounded source construction found | Factory explicitly constructs `FoundationGroupToolAuthorizer(foundation_application)`, but no non-test caller of the factory was found; not an established production binding |
| `FoundationAuditAppendWitnessAuthorizer` | Factory-supplied `audit_permission_ref`; constructor stores explicit scalar | Verified Foundation session employee; typed `Scope` built from event/envelope Group/Company/Business | Source factory plus tests | Its internal call is explicitly Foundation-bound inside the factory; factory reachability in production remains unproven |
| `SQLiteGroupToolAuditReader` (`tools/audit.py`) | Scalar `permission_ref`, default `group.tool.audit.read`, caller-overridable | Verified trusted employee; caller-supplied typed `Scope` | `tests/test_group_tool_audit_reader.py` | Test construction passes `self.foundation.access`; no production construction found by bounded exact search |
| `AuditChainAnchorCoordinator` (`tools/audit_anchor.py`) | `anchor_permission` default `group.tool.audit.anchor`; `verify_permission` default `group.tool.audit.integrity.read` | Verified trusted employee; `Scope(self.group_id)` | `tests/test_group_tool_audit_anchor.py` | Test construction found; authorizer is injected; production binding unknown |
| `LegalGovernanceApplicationService` | Required 13-key permission map; key-set validation, values supplied by caller | `trusted.principal.employee_id`; record's typed `Scope` | `tests/test_legal_governance_workflows.py` | Test construction found; map values and production authorizer binding unknown |
| `OperationsQueryApplicationService` | Required four-key map (`task.read`, `handoff.read`, `service.catalog.read`, `operations.report.read`); values caller-supplied | `trusted.principal.employee_id`; typed `Scope` | `tests/test_operations_query_service.py` | Test construction found; production authorizer binding unknown |
| `VentureIntakeApplicationService` | Permission refs injected; exact values not established by constructor shape | Trusted employee; typed intake scope | `tests/test_api_venture_intake.py`, `tests/test_strategy_venture_intake.py`, `tests/test_api_company_blueprints.py`, `tests/test_api_venture_evaluation.py`, `tests/test_strategy_venture_classification.py` | Test construction found; production binding unknown |
| `SLAIncidentDeadLetterGovernanceService` | Class-level exact map: `operations.outbox.dead_letter.read`, `operations.outbox.dead_letter.replay` | Trusted employee; exact Business `Scope` required | `tests/test_sla_dead_letter_governance.py` | Permission IDs source-visible; authorizer construction only found in tests |
| `CompanyBlueprintApplicationService` | Permission refs injected; exact values not established here | Trusted employee; typed scope | `tests/test_api_company_blueprints.py`, `tests/test_strategy_company_blueprint.py` | Test construction found; production binding unknown |
| `VentureEvaluationApplicationService` | Permission refs injected; exact values not established here | Trusted employee; typed scope | `tests/test_strategy_venture_evaluation_persistence.py`, `tests/test_api_venture_evaluation.py` | Test construction found; production binding unknown |
| `VentureClassificationApplicationService` | Permission refs injected; exact values not established here | Trusted employee; typed scope | `tests/test_api_company_blueprints.py`, `tests/test_api_venture_evaluation.py`, `tests/test_strategy_venture_classification.py` | Test construction found; production binding unknown |
| `VentureEvaluationReportApplicationService` | Permission refs injected; exact values not established here | Trusted employee; typed scope | `tests/test_api_venture_evaluation.py`, `tests/test_strategy_venture_evaluation_report.py` | Test construction found; production binding unknown |
| `VentureApprovedDraftTaskCreationService` | Delegates through nested task-creation authorizer and permission ref | Trusted employee; proposal scope | `tests/test_venture_approved_draft_task_creation.py` | Test construction found; production binding unknown |
| `IncidentApplicationService` (`incident_workflow.py`) | Caller-dynamic `permission` | `trusted.principal.employee_id`; `scope` | `tests/test_internal_notification_inbox_and_incident_workflow.py` | Test construction found; caller-dynamic permission and production authorizer binding remain unknown |
| `SLATaskClockControlService` | Exact equality-validated map: `pause` → `sla.task.pause`; `resume` → `sla.task.resume` | `trusted.principal.employee_id`; `record.scope` | `tests/test_sla_clock_pause_resume.py` | Exact source permission values proven; injected authorizer construction only found in tests |
| `SQLiteAccountingApplicationService` | Exact required keys, values caller-supplied | Trusted employee; record scope | `tests/test_finance_double_entry_ledger.py` | Test construction found; key-set validation does not prove exact permission IDs or production binding |
| `TaxEvidenceApplicationService` | Exact required keys, values caller-supplied | Trusted employee; record scope | `tests/test_finance_tax_evidence.py` | Test construction found; production binding unknown |
| `InternalNotificationService` | Class-level permission map; source values are `operations.notification.read`, `operations.notification.acknowledge`, `operations.notification.resolve` | Trusted employee; exact notification Business scope | `tests/test_internal_notification_inbox_and_incident_workflow.py` | Source permission values proven; authorizer construction only found in tests |
| `BudgetApplicationService` | Exact required keys, values caller-supplied | Trusted employee; plan scope | `tests/test_finance_budget_service.py` | Test construction found; production binding unknown |
| `KnowledgeApplicationService` | Exact six-key map; values caller-supplied | Trusted employee; record scope | `tests/test_knowledge_learning_management.py` | Test construction found; production binding unknown |
| `TaskSLAApplicationService` | Exact required keys, values caller-supplied | Trusted employee; record scope | `tests/test_task_sla_workflows.py`, `tests/test_sla_breach_incident_linkage.py` | Test construction found; production binding unknown |
| `TaskHandoffApplicationService` | Caller-supplied permission map | Trusted employee; source/target typed scopes | `tests/test_task_handoff_workflow.py`, `tests/test_d01_integrated_task_cycle.py` | Test construction found; production binding unknown |
| `AgentCapabilityProfileService` | Caller-configured permission references | Trusted employee; profile scope | `tests/test_agent_capability_registry.py` | Test construction found; keep distinct from human talent profile service; production binding unknown |
| `TaskOutputApplicationService` | Permission inputs injected; exact values not established in this search | Trusted employee; task scope | `tests/test_task_output_application_service.py`, `tests/test_d01_integrated_task_cycle.py` | Test construction found; production binding unknown |
| `ResearchIntelligenceApplicationService` | Exact 13-key map; values caller-supplied | Trusted employee; source/project/evidence scope | `tests/test_research_jurisdiction_context.py`, `tests/test_research_authorized_reads.py`, `tests/test_research_intelligence_workflows.py` | Test construction found; production binding unknown |
| `StrategyApplicationService` | Exact 13-key map; values caller-supplied | Trusted employee; record scope | `tests/test_strategy_business_development_workflows.py` | Test construction found; production binding unknown |
| `SLAReviewOperationalReportService` (`sla_review_reporting.py`) | Constructor permission input requires separate source expansion | Trusted employee; report scope | `tests/test_sla_review_operational_reporting.py` | Test construction found; production authorizer binding unknown |
| `MarketingApplicationService` | Exact 20-key map; values caller-supplied | Trusted employee; record scope | `tests/test_marketing_communications_workflows.py` | Test construction found; production binding unknown |
| `TechnologyOperationsApplicationService` | Exact 25-key map; values caller-supplied | Trusted employee; record scope | `tests/test_technology_operations_workflows.py` | Test construction found; production binding unknown |
| `InvoiceApplicationService` | Exact eight-key map; values caller-supplied | Trusted employee; invoice/settlement scope | `tests/test_finance_invoice_lifecycle.py` | Test construction found; production binding unknown |
| `HRLifecycleApplicationService` | Exact 16-key map; values caller-supplied | Trusted employee; lifecycle record scope | `tests/test_hr_lifecycle_workflows.py` | Test construction found; production binding unknown |
| `SLAReviewCaseWorkflowService` (`sla_review_workflow.py`) | Constructor permission input requires separate source expansion | Trusted employee; review-case scope | `tests/test_sla_review_case_workflow.py` | Test construction found; production authorizer binding unknown |
| `TaskLifecycleApplicationService` | Caller-supplied transition permission map | Trusted employee; task scope | `tests/test_human_talent_registry.py`, `tests/test_agent_capability_registry.py`, `tests/test_d01_integrated_task_cycle.py`, `tests/test_task_lifecycle_application_service.py` | Test construction found; production binding unknown |
| `LearningManagementApplicationService` | Exact 14-key map; values caller-supplied | Trusted employee; learning record scope | `tests/test_knowledge_learning_management.py` | Test construction found; production binding unknown |

## 3. Permission-input findings

1. Exact source-visible permission IDs were confirmed for:
   - SLA dead-letter governance: `operations.outbox.dead_letter.read`, `operations.outbox.dead_letter.replay`.
   - SLA clock control: `sla.task.pause`, `sla.task.resume`, enforced by exact map equality.
   - Internal notifications: `operations.notification.read`, `operations.notification.acknowledge`, `operations.notification.resolve`.
   - Group Tool audit reader default: `group.tool.audit.read`, but constructor allows caller override.
   - Group Tool anchor defaults: `group.tool.audit.anchor`, `group.tool.audit.integrity.read`, but both are constructor-overridable.
2. Exact map key sets in accounting, tax, budget, knowledge, research, strategy, legal, operations, marketing, technology, invoice, HR lifecycle and other services validate shape only. Where values are supplied by the caller, this source review does not establish the runtime permission IDs.
3. A local map key such as `pause`, `read`, `task.read` or `invoice.create` is not itself proof of the Foundation permission ID. The value passed to `require_scope` is the candidate event action only if the concrete authorizer is proven to be Foundation.
4. A caller-dynamic `permission` or `permission_ref` remains unexpanded until every upstream caller and composition input is identified.
5. No active permission-catalogue snapshot or role/grant mapping was inspected. Source literals do not prove active catalogue membership.

## 4. Actor and scope findings

- Most injected callers derive the actor from `trusted.principal.employee_id` after invoking an injected context verifier. This is source evidence of the expression used at the call boundary, not proof that the injected verifier is a production Foundation session verifier.
- Task lifecycle/application callers use a trusted principal employee reference and a typed Foundation `Scope` carried by the task/envelope/record.
- The Group Tool factory's Foundation authorizer calls Foundation with the trusted employee ID and the typed `Scope` supplied by the broker task.
- Direct Foundation calls in `foundation_context.py` are concretely bound through a supplied `FoundationApplication`; they are not evidence that the containing factory or broker is production-reachable.
- No opaque scope-string parsing was found or inferred. The source schedule's Scope-derived resource mapping remains the applicable producer contract.

## 5. Transaction, audit and acceptance limits

These constructor searches do not prove that the authorization producer's Foundation AuditEvent append shares a transaction with the caller's domain write, that the injected audit sink is durable, or that the caller has a production transaction participant. Several services use a caller-supplied transaction context for their own repository and audit-sink calls; the service constructor generally does not prove the sink's concrete backing connection. Do not conflate those domain audit sinks with the Foundation `require_scope` authorization event.

No source result here closes D02 R8, D01 durable denial-gap visibility, the 38 injected Foundation authorizer bindings, active catalogue membership, external ingress, stable identity across restart, or the 11 D05 EC-02 rows. All 11 rows remain UNKNOWN / NOT_PROVABLE; W1 remains NOT ACCEPTED and W2 remains BLOCKED.

## 6. Next evidence steps

1. The exact permission inputs, trusted actor and scope lineage for IncidentApplicationService, SLAReviewOperationalReportService and SLAReviewCaseWorkflowService are now source-mapped in section 8.3. The remaining work is to trace aliases, factories and application-entry-point reachability beyond their test constructors.
2. Trace the Group Tool factory and adapter authorizers, including whether the existing FoundationGroupToolAuthorizer has any non-test construction path.
3. Establish authoritative ACTIVE catalogue membership, role mapping and employee/Business grants only from an authorized source; source literals and test fixtures are insufficient.
4. Continue the bounded source-to-composition audit without creating a production composition root or changing runtime behavior merely to make the evidence appear.

**Disposition:** evidence addendum only. No permission activation/grant, schema change, migration, production binding, provider selection, deployment, external communication, or W1 acceptance is authorized or implied.


## 7. Additional concrete-authorizer wiring search

A follow-up current-main search for concrete Foundation authorizer construction and common injection forms found:

- `FoundationGroupToolAuthorizer(` appears in `src/group_operating_systems/tools/foundation_context.py` inside `build_foundation_group_tool_broker`, and in `tests/test_foundation_group_tool_audit_adapter.py`. The source factory explicitly delegates to the supplied `FoundationApplication.access.require_scope`; the bounded search still found no non-test caller of that factory.
- `authorizer=foundation.access` appears in `tests/test_operations_tool_adapters.py`. This is a test broker construction, not a production binding.
- No `FoundationScopedTaskAuthorizer(` constructor result was returned. `ScopedTaskAuthorizer` is a Protocol declaration in `tasks/application.py`, not a concrete adapter.
- No result was returned for the simple injection pattern `require_scope=self.`. This is only a query-specific negative result and does not prove that no wrapper, alias, attribute assignment, closure, or external adapter exists.

This strengthens the bounded finding that the source contains a deliberate Foundation-bound Group Tool adapter/factory, while the broad service Protocol population still lacks proven production concrete bindings in the repository search. It does not establish that an external composition does not exist.


## 8. Current-main authorizer implementation inventory (follow-up)

A separate source-code search for `def require_scope(self`, common assignment/injection forms, `ScopedTaskAuthorizer`, `GroupToolAuthorizer`, and `FoundationGroupToolAuthorizer` returned the following relevant source definitions:

| Source location | Definition kind | What it establishes |
|---|---|---|
| `src/group_operating_systems/tasks/application.py::ScopedTaskAuthorizer` | Protocol | Declares the required method contract; it is not an implementation or binding. |
| `src/group_operating_systems/tools/broker.py::GroupToolAuthorizer` | Protocol | Declares the Group Tool authorizer contract; it is not an implementation or binding. |
| `src/group_operating_systems/tools/foundation_context.py::FoundationGroupToolAuthorizer` | Concrete adapter | Holds a supplied `FoundationApplication` and delegates `require_scope` to `foundation.access.require_scope`. Its only bounded source construction is within `build_foundation_group_tool_broker`; no non-test factory caller was found. |
| Test-local `Authorizer` / `_Authorizer` classes | Test doubles | Provide allow/deny behavior or capture arguments for tests; they do not prove Foundation production authorization. |
| `src/group_foundation/scoped_access.py::ScopedAccessMixin.require_scope` | Producer implementation | The shared Foundation producer that emits authorization audit events; it is not itself a concrete injected service adapter. |

The bounded code search did not return any other source-level `require_scope(self, ...)` implementation. This is a search result over the indexed default-branch source, not an exhaustive AST or runtime composition proof. It cannot exclude a class with a different method shape, inherited implementation, wrapper/decorator, dynamic proxy, attribute alias, external package, or deployment-only binding.

### 8.1 Strongest source conclusion

- The 38 service callers are typed against injected authorizer Protocols or untyped authorizer ports. The Protocol declarations do not force the supplied object to be Foundation-backed.
- The source tree contains one explicit concrete adapter, `FoundationGroupToolAuthorizer`, but its factory reachability beyond tests is not established.
- The source search therefore does not provide a production concrete binding for the 38 injected service calls. This remains UNKNOWN rather than a proven global absence.
- No source-level result here closes D02 R8 or qualifies any D05 EC-02 row as accepted.

### 8.2 Additional exact permission literals confirmed

Further exact-value checks confirmed:
- `SLAReviewCaseWorkflowService` requires the exact map `claim → operations.sla.review.claim` and `decide → operations.sla.review.decide`; it rejects a different map.
- `SLAReviewOperationalReportService` defaults to `operations.sla.review.report` and enforces equality, so the value cannot be overridden to a different permission.
- `AuditChainAnchorCoordinator` has constructor defaults `group.tool.audit.anchor` and `group.tool.audit.integrity.read`, but these are caller-overridable and remain injected-authorizer calls.
- These source literals/guards do not prove catalogue ACTIVE state, role mappings, grants, or that the injected object is Foundation-bound.

 
### 8.3 Incident and SLA review permission-input expansion — 16 December 2026

A direct read of the three services and exact-name construction search refines the caller map:

| Service | Permission passed to injected require_scope | Actor and scope at authorization | Source-level conclusion |
|---|---|---|---|
| IncidentApplicationService — src/ai_group_platform/incident_workflow.py:15–64 | get/list_active: operations.incident.read; transition map: operations.incident.acknowledge, operations.incident.mitigate, operations.incident.resolve, operations.incident.close | _trusted verifies TrustedRequestContext, then uses trusted.principal.employee_id; requires typed Scope with business_id. Scope is supplied by caller, not reconstructed from the stored incident. | Permission literals and status map are source-visible. No ACTIVE catalogue/grant or Foundation authorizer binding is proven. |
| SLAReviewOperationalReportService — src/group_operating_systems/tasks/sla_review_reporting.py:50–105 | Constructor default operations.sla.review.report; rejects any other value. | Verified trusted.principal.employee_id; caller supplies Scope requiring Group and Business. The service checks the stored SLA record and SLA profile match that exact Scope. | Exact permission is source-enforced. Case/workflow/SLA repositories must share one SQLite connection. Audit sink is separately injected. |
| SLAReviewCaseWorkflowService — src/group_operating_systems/tasks/sla_review_workflow.py:124–176 | Exact constructor map: claim → operations.sla.review.claim; decide → operations.sla.review.decide. | Verified trusted.principal.employee_id; Scope is reconstructed from the stored case Group/Company/Business tuple. | Exact permission map is source-enforced. Case/workflow repositories share one SQLite connection; reviewer/evidence verifiers, authorizer and audit sink remain injected. |

The exact-name construction search for all three classes finds test constructors only:
- IncidentApplicationService: tests/test_internal_notification_inbox_and_incident_workflow.py.
- SLAReviewOperationalReportService: tests/test_sla_review_operational_reporting.py.
- SLAReviewCaseWorkflowService: tests/test_sla_review_case_workflow.py.

The audit sinks above are service-specific injected ports. Their presence does not prove a Foundation audit append, durable acknowledgement, read-back, quarantine or recovery path. Likewise, caller-side permission literals and test fixtures do not prove authoritative ACTIVE catalogue membership, role mappings, employee assignments, Business grants, or a Foundation-bound authorizer.

**Disposition unchanged:** no D05 row is promoted; all 11 rows remain UNKNOWN / NOT_PROVABLE; 38 injected bindings remain unproven; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains open and W2 blocked. Evidence-only update; no runtime, database or external state change.

 
### 8.4 Complete source-level require_scope callsite register — census v2

The W1 D05 AST census v2 generated the following 43 source call expressions across 37 files. The source tree had 425 Python files and zero parse errors. This register is the persisted counterpart of the JSON artifact from census run #49687591943; the final exact-head census run #49687613684 also passed.

| Source | Class.method | Classification | Actor expression | Permission expression | Scope expression |
|---|---|---|---|---|---|
| ai_group_platform/incident_workflow.py:64 | IncidentApplicationService._trusted | injected | trusted.principal.employee_id | permission | scope |
| ai_group_platform/internal_notifications.py:190 | InternalNotificationService._actor | injected | trusted.principal.employee_id | self.PERMISSIONS["read"] | scope |
| ai_group_platform/internal_notifications.py:217 | InternalNotificationService.transition | injected | trusted.principal.employee_id | self.PERMISSIONS[permission] | scope |
| group_foundation/application.py:680 | FoundationApplication.check_scope_access_as | direct Foundation | employee_id | permission | scope |
| group_operating_systems/finance/budget_service.py:36 | BudgetApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/finance/invoice_service.py:40 | InvoiceApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/finance/ledger_service.py:34 | SQLiteAccountingApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/finance/tax_service.py:35 | TaxEvidenceApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/hr/lifecycle_service.py:54 | HRLifecycleApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/hr/service.py:90 | HumanTalentProfileService._authorize | injected | trusted.principal.employee_id | permission | target_scope |
| group_operating_systems/knowledge/learning_service.py:44 | LearningManagementApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/knowledge/service.py:41 | KnowledgeApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/legal/service.py:57 | LegalGovernanceApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/marketing/service.py:54 | MarketingApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/operations/query_service.py:119 | OperationsQueryApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[permission_key] | scope |
| group_operating_systems/research/service.py:57 | ResearchIntelligenceApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/strategy/company_blueprint.py:303 | CompanyBlueprintApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/strategy/service.py:43 | StrategyApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/strategy/venture_approved_draft_task_creation.py:163 | VentureApprovedDraftTaskCreationService.create_draft | injected | trusted.principal.employee_id | self.permission_ref | proposal.scope |
| group_operating_systems/strategy/venture_approved_draft_task_creation.py:323 | VentureApprovedDraftTaskCreationService.create_draft | injected | trusted.principal.employee_id | self.task_creation.create_permission_ref | proposal.scope |
| group_operating_systems/strategy/venture_classification.py:315 | VentureClassificationApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/strategy/venture_evaluation.py:435 | VentureEvaluationApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/strategy/venture_evaluation_report.py:432 | VentureEvaluationReportApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/strategy/venture_intake.py:247 | VentureIntakeApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/tasks/application.py:127 | TaskCreationApplicationService.create_task | injected | principal.employee_id | self.create_permission_ref | envelope.scope |
| group_operating_systems/tasks/handoffs.py:590 | TaskHandoffApplicationService.create_handoff | injected | trusted.principal.employee_id | permission | source_scope |
| group_operating_systems/tasks/handoffs.py:708 | TaskHandoffApplicationService._transition | injected | trusted.principal.employee_id | permission | scope |
| group_operating_systems/tasks/lifecycle_application.py:176 | TaskLifecycleApplicationService.transition | injected | principal.employee_id | permission | scope |
| group_operating_systems/tasks/outputs.py:410 | TaskOutputApplicationService._authorize | injected | trusted.principal.employee_id | permission | scope |
| group_operating_systems/tasks/sla_clock.py:126 | SLATaskClockControlService.pause | injected | trusted.principal.employee_id | self.permission_refs["pause"] | record.scope |
| group_operating_systems/tasks/sla_clock.py:157 | SLATaskClockControlService.resume | injected | trusted.principal.employee_id | self.permission_refs["resume"] | record.scope |
| group_operating_systems/tasks/sla_dead_letter_governance.py:92 | SLAIncidentDeadLetterGovernanceService._authorize | injected | trusted.principal.employee_id | self.PERMISSIONS[action] | scope |
| group_operating_systems/tasks/sla_review_reporting.py:103 | SLAReviewOperationalReportService.build | injected | trusted.principal.employee_id | self.permission_ref | scope |
| group_operating_systems/tasks/sla_review_workflow.py:175 | SLAReviewCaseWorkflowService._authorize | injected | trusted.principal.employee_id | self.permission_refs[action] | scope |
| group_operating_systems/tasks/sla_service.py:39 | TaskSLAApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/technology/service.py:45 | TechnologyOperationsApplicationService._authorize | injected | trusted.principal.employee_id | self.permission_refs[key] | scope |
| group_operating_systems/tools/audit.py:503 | SQLiteGroupToolAuditReader.list_events | injected | trusted.principal.employee_id | self.permission_ref | scope |
| group_operating_systems/tools/audit_anchor.py:98 | AuditChainAnchorCoordinator._authorize | injected | trusted.principal.employee_id | permission | Scope(self.group_id) |
| group_operating_systems/tools/broker.py:357 | GroupToolBroker.invoke | GroupToolBroker adapter | trusted.principal.employee_id | manifest.required_permission_ref | task.scope |
| group_operating_systems/tools/foundation_context.py:50 | FoundationGroupToolAuthorizer.require_scope | direct Foundation | actor_id | permission | scope |
| group_operating_systems/tools/foundation_context.py:92 | FoundationAuditAppendWitnessAuthorizer.authorize | direct Foundation | employee_id | self.permission_ref | Scope(event.group_id, company_id=event.company_id, business_id=event.business_id) |
| group_operating_systems/tools/foundation_context.py:102 | FoundationAuditAppendWitnessAuthorizer.authorize_envelope | direct Foundation | employee_id | self.permission_ref | Scope(str(envelope["group_id"]), company_id=envelope.get("company_id"), business_id=envelope.get("business_id")) |
| group_operating_systems/workforce/agent_service.py:87 | AgentCapabilityProfileService._authorize | injected | trusted.principal.employee_id | permission | scope |

**Interpretation:** 43 is a call-expression count, not a count of unique runtime service instances or proven production bindings. Two calls occur in VentureApprovedDraftTaskCreationService, two in InternalNotificationService, two in TaskHandoffApplicationService, two in SLATaskClockControlService and three direct Foundation calls occur in foundation_context.py. The 38 injected expressions are not proof that 38 authorizers are instantiated or Foundation-bound. The AST classifier is source-path/receiver-shape based.

The report captures argument expressions, not evaluated permission IDs. In particular, values sourced from permission_refs, PERMISSIONS, permission_ref, permission or manifest.required_permission_ref require a concrete production composition and authoritative ACTIVE catalogue/grant evidence before they can be accepted. The actor expressions trusted.principal.employee_id and principal.employee_id are source expressions; only the service's runtime context-verifier wiring can establish their trust provenance.

**Disposition unchanged:** all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; no production binding or grant is inferred; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2.
