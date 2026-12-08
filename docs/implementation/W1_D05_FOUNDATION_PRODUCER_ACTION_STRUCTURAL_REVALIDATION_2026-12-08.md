# W1 D05 Foundation Producer/Action Structural Revalidation — 2026-12-08

**Status:** BOUNDED STRUCTURAL REVALIDATION COMPLETE; REPOSITORY-WIDE CENSUS / ROW-LEVEL D05 DISPOSITION OPEN  
**Main inspected:** `117f627a6bc70523b9721ad4702f2bdb0e0f052f`  
**Latest application-code baseline:** `2d406c78032d767da5d4e6457fb3d0b23a384996`  
**Related:** `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`, `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`, `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_RECONCILIATION_2026-12-08.md`, `W1_EC02_AUTHORIZER_COMPOSITION_BINDING_AUDIT_DRAFT_2026-12-08.md`

## 1. Method and result

A quote/comment-aware, balanced-delimiter source scan was run against the 21 production source files represented in the existing bounded D05 schedule. It independently revalidated **77 direct Foundation `AuditEvent(...)` producer constructor expressions across 21 source files**. Per-file counts reconcile to the 77-row schedule.

This is a structural revalidation of the bounded inventory, **not** an exhaustive repository-wide AST census. It does not establish all alternate entry points, helper callers, dynamic values, production reachability, or runtime composition.

The broader code-search result includes similarly named but separate objects and deserialization sites. Excluded from the Foundation producer count:
- Two `SecretAccessAuditEvent` constructors in `src/group_foundation/secrets.py`.
- Group Tool event construction/deserialization in `src/group_operating_systems/tools/audit.py` and `audit_witness.py`.
- Two Foundation `AuditEvent` row-hydration constructors in `src/group_foundation/sqlite_repository.py`.

These are not additional Foundation producer call sites. Secret and Group Tool evidence models remain distinct.

## 2. Per-file constructor reconciliation

| Production source file | Count |
|---|---:|
| `src/group_foundation/access_control.py` | 11 |
| `src/group_foundation/permission_governance.py` | 6 |
| `src/group_foundation/approval_workflow.py` | 10 |
| `src/group_foundation/scoped_access.py` | 4 |
| `src/group_foundation/request_boundary.py` | 2 |
| `src/group_foundation/workforce_identity.py` | 2 |
| `src/tia/application.py` | 1 |
| `src/tia/agents/reconciliation_outbox.py` | 2 |
| `src/group_foundation/evidence.py` | 2 |
| `src/group_foundation/sod_policy_registry.py` | 2 |
| `src/group_foundation/application.py` | 19 |
| `src/group_foundation/governance.py` | 1 |
| `src/group_foundation/registry_service.py` | 1 |
| `src/tia/agents/model_usage_audit.py` | 1 |
| `src/tia/agents/audit_sink.py` | 1 |
| `src/group_operating_systems/catalog/approval_application.py` | 4 |
| `src/group_operating_systems/strategy/venture_task_binding_application.py` | 4 |
| `src/group_operating_systems/strategy/company_provisioning.py` | 1 |
| `src/group_operating_systems/workforce/company_factory_fit_service.py` | 1 |
| `src/group_operating_systems/strategy/company_factory_owner_decision.py` | 1 |
| `src/group_operating_systems/strategy/company_factory_workforce_preparation.py` | 1 |
| **Total** | **77** |

## 3. Exact helper and dynamic action expansion

| Producer/helper | Exact values observed | Disposition |
|---|---|---|
| `FoundationApplication._audit_evidence_access` | `evidence.metadata_read`, `evidence.integrity_verify` | EC-05. Both are called by metadata-read and integrity-verification facades; outcomes include missing, unauthorized and allowed. Evidence resource-reference scope remains distinct from organizational scope. |
| `RegistryService._record_registry_creation` | `registry.create.group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship` | Ten observed values are not ten approved EC-06 values. EC-06 includes only group, company, business, legal_entity, department, employee, role and reporting_relationship. `principal_identity` remains EC-01; `assignment` remains deferred. |
| `FoundationApplication._audit_owner_registry_write` | Same ten resource-type suffixes through Owner wrappers; company-and-business creation emits separate company and business events | Same bounded EC-06 list and exclusions. No update/delete/ownership-transfer scope is inferred. |
| `GovernanceService._audit` | `decision.create`, `decision.transition`, `policy.create`, `policy.transition` | Decision actions EC-03; policy actions EC-04. Shared helper does not make classes interchangeable. |
| `CatalogApprovalApplication._save_transition` | `catalog.approval.case.created`, `catalog.approval.case.read`, `catalog.approval.events.read`, `catalog.approval.submitted`, `catalog.approval.reviewed`, `catalog.approval.ceo_decision`, `catalog.approval.director_decision`, `catalog.approval.withdrawn` | Eight exact EC-03 actions under D05-W1-EC03-002. Read evidence is not an approval decision. |
| `TIAApplication._audit` | 17 fixed actions: `tia.request.create/read`, `tia.counterparty.create/read`, `tia.evidence.add`, `tia.discovery.run`, `tia.evidence.add.website_inspection`, `tia.website.inspect`, `tia.verification.record`, `tia.rfq.create/read/submit_for_approval`, `tia.offer.receive/read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate` | Exact EC-08 application set. `tia.tool.invoke` is a separate sink. `tia.rfq.dispatch` remains an EC-03 approval-basis identifier, not proof of external dispatch. |
| Reconciliation outbox | `tia.provider_reconciliation.settle_confirmed_result`, `release_confirmed_not_executed`, `owner_approved_usage_overrun` | First two derive from `ReconciliationAction`; third is the separate Owner-approved overrun terminal outbox row. Relay lowercases the stored exact action. |
| Provider-usage outbox | `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation` | Fixed allowlist mapping; separate from EC-03 overrun approval artifact and provider-reconciliation events. |
| Model-usage outbox | `tia.model_usage.reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain` | Four explicit source event types; preserve model lifecycle and Foundation relay acknowledgement as separate boundaries. |

The `TIAProviderUsageOverrunService.audit_sink.record` calls for `OWNER_APPROVED_USAGE_OVERRUN` (`approval_verified` and `transaction_failed_or_ambiguous`) use an injected Protocol; no concrete production Foundation binding was established. The terminal `OWNER_APPROVED_USAGE_OVERRUN / RESOLVED_SETTLED` record is separately inserted into the reconciliation source outbox in the same SQLite transaction as settlement and relayed through the existing reconciliation outbox path. Do not count Protocol calls as additional Foundation producers.

## 4. Authorization caller binding status

The current-main schedules and composition audit establish:
- 43 actual `require_scope` calls across 37 source files: four direct Foundation access delegations; one Group Tool builder-defined path whose builder has only a test caller; and 38 injected authorizer Protocol calls without proven concrete Foundation binding. Thus 39/43 are not established as in-repository production Foundation bindings.
- Ten `AccessController.require` calls across two files: four direct `FoundationApplication` calls; six `AuthorizedPlatformCommandService` calls through an injected controller whose concrete Foundation binding is unproven. Four exact service permission constants are recorded; dynamic FoundationApplication permission arguments and the complete caller/value set remain open.
- No non-test production composition root was established for the relevant Operations/Group Tool service graph. External deployment wiring remains UNKNOWN.

Do not create a new API launcher, composition root or runtime service graph as an incidental D05 fix. Do not treat injected Protocol calls or test-only builder invocations as active production Foundation producers.

## 5. Next dependency-safe work

1. Expand remaining dynamic permission/action maps and alternate entry points; retain unbound Protocol calls as candidates unless concrete production composition is proven.
2. Complete D05 row-level producer/action/control-objective dispositions against exact approved EC boundaries, preserving EC-06 exclusions and distinct evidence models.
3. Complete D02 actor/resource/opaque-scope/transaction/outcome/append/acknowledgement mapping for each approved row.
4. Complete D04 provenance/minimization and fingerprint constraints, D01 operational UNKNOWN/quarantine handling, then bounded Architecture/Security review of the concrete source-specific contracts.

## 6. Non-authorization and status

This is documentation/source inspection only. No application tests were run. No runtime, API, schema, permission, provider, credential, key, retention, external communication, deployment, recovery activation or production behavior changed.

The 77 direct rows are structurally revalidated; repository-wide exhaustive census, row-level D05 disposition, D02 technical acceptance, GAP-06/GAP-07 closure and W1 acceptance remain OPEN. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
