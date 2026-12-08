# W1 Foundation Audit Event Producer Inventory

**Document type:** Bounded source-code inventory for policy/contract drafting  
**Status:** Descriptive evidence only — not an approved event-class catalogue  
**Review date:** 2026-12-08  
**Repository baseline:** `main` at `44cc337e5923bd7b162c8202c55f761c0077b7ab`  
**Purpose:** Give D05 Legal & Governance a source-backed view of existing audit producers and action identifiers before it drafts governed event classes and control objectives.

> This inventory lists implementation-level event producers/actions found in the inspected paths. It does not decide which events are legally or operationally significant, which classes require witnessing, or which events may be excluded. A producer action is not itself an approved policy class.

## 1. Existing Foundation event envelope

The inspected `src/group_foundation/repository.py` defines the immutable Foundation `AuditEvent` with:

- `event_id`
- `actor_id`
- `action`
- `resource_type`
- `resource_id`
- `scope_key`
- `outcome`
- `reason`
- `occurred_at`
- `correlation_id`

The inspected model does not contain an explicit event-class identifier, event-schema version, source-outbox identity, stream/epoch, sequence, witness intent or receipt. The action is supplied by the producer and is therefore an implementation-level identifier today.

The Foundation repository contract exposes `append_audit` and `list_audit_events`; the latter currently filters by correlation ID, resource type and resource ID. The reviewed interface does not provide a bounded cursor, snapshot token, high-water mark or completeness assertion. This is not a complete-history enumeration contract.

## 2. Foundation producer inventory

The following are representative producer paths and observed action names/templates from the inspected current-main source. This list is bounded, not an exhaustive repository-wide census.

| Producer area | Source paths | Observed action names / templates |
|---|---|---|
| Access and permission grants | `src/group_foundation/access_control.py`; `scoped_access.py`; `permission_governance.py` | `access.grant`, `access.revoke`, `permission.grant`, `permission.revoke`, `authority_rule.create`, `authority_rule.transition`, `permission_catalog.create`, `permission_catalog.transition`, `role_permission.grant`, `role_permission.revoke` |
| Authentication and session lifecycle | `src/group_foundation/application.py`; `request_boundary.py`; `workforce_identity.py` | `identity.authentication.failure`, `identity.authentication.denied`, `identity.authentication.success`, `identity.workload.authentication.failure`, `identity.workload.authentication.denied`, `identity.workload.assignment.denied`, `identity.workload.authentication.success`, `identity_session.revoke_self`, `identity_session.revoke_admin`, `identity_session.inventory`, `identity_session.revoke_employee`, `identity_session.revoke_external_identity`, `identity_session.revoke_lifecycle`, `identity_session.revoke_boundary_validation_failure`, `external_identity.bind`, `external_identity.state`, `identity.lifecycle.transition`, `access.revoke.identity_lifecycle` |
| Approval and authority workflow | `src/group_foundation/approval_workflow.py` | `approval_request.create`, `approval_request.evidence.attach`, `approval_request.submit`, `approval_request.review`, `approval_request.final_decision`, `approval_request.withdraw`, `approval.record`, `provider_usage_overrun_artifact.create`, `provider_usage_overrun_artifact.approve`, `provider_usage_overrun_artifact.revoke` |
| Evidence and evidence access | `src/group_foundation/evidence.py`; `src/group_foundation/application.py` | `evidence.register`, `evidence.integrity_check`, `evidence.{action}`, `metadata_read`, `integrity_verify`, `audit_history.read` |
| Segregation-of-duties policy | `src/group_foundation/sod_policy_registry.py` | `foundation.sod_policy.create_draft`, `foundation.sod_policy.approve` |
| Decision and policy governance | `src/group_foundation/governance.py` | `decision.create`, `decision.transition`, `policy.create`, `policy.transition` |
| Registry and owner writes | `src/group_foundation/registry_service.py`; `src/group_foundation/application.py` | `registry.create.{resource_type}`, `registry.owner_write.{resource_type}` |
| Catalog approval records | `src/group_operating_systems/catalog/approval_application.py` | `catalog.approval.case.created`, `catalog.approval.case.read`, `catalog.approval.events.read`, `catalog.approval.{event}` |
| Venture task binding | `src/group_operating_systems/strategy/venture_task_binding_application.py` | `venture.task_binding.proposed`, `venture.task_binding.reviewed`, `venture.task_binding.read`, `venture.task_binding.list` |
| Company Factory and workforce preparation | `src/group_operating_systems/strategy/company_provisioning.py`; `src/group_operating_systems/workforce/company_factory_fit_service.py`; `company_factory_owner_decision.py`; `company_factory_workforce_preparation.py` | `company_factory.provision`, `company_factory.workforce_fit.assess`, `company_factory.owner_decision.create`, `company_factory.workforce_preparation.create` |
| Task output lifecycle | `src/group_operating_systems/tasks/outputs.py` | Separate injected `TaskOutputAuditSink` Protocol; five EC-07 action values are recorded in the D05 decision, but there is no direct Foundation `AuditEvent(...)` constructor in this source file |

**Dynamic templates:** values such as `registry.create.{resource_type}`, `registry.owner_write.{resource_type}`, `evidence.{action}`, `catalog.approval.{event}` and `output.review.{target.value}` are assembled by application code. Their runtime value set must be enumerated from the relevant call sites/configuration before D05 treats the list as complete.

## 3. TIA Foundation audit producers and relays

| Producer / relay | Source path | Observed action family |
|---|---|---|
| TIA tool audit sink | `src/tia/agents/audit_sink.py` | `tia.tool.invoke` |
| TIA RFQ application | `src/tia/application.py` | `tia.rfq.dispatch` |
| Reconciliation outbox relay | `src/tia/agents/reconciliation_outbox.py` | `tia.provider_reconciliation.{action.lower()}` |
| Provider usage outbox relay | `src/tia/agents/reconciliation_outbox.py` | `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation` |
| Model usage outbox relay | `src/tia/agents/model_usage_audit.py` | `tia.model_usage.{event_type}` |

The reconciliation and usage relays append Foundation `AuditEvent` records from their source outboxes and acknowledge source rows only after exact append/confirmation. This establishes source-outbox-to-Foundation delivery semantics; it does not call the Group Tool `AuditAppendWitnessCoordinator` and does not prove independent witness coverage.

The model-usage relay deliberately uses an allowlisted, payload-minimized reason builder; it does not serialize prompts, tokens, detailed JSON or model outputs into the Foundation event.

## 4. Separate Group Tool witnessed event model

The inspected `src/group_operating_systems/tools/audit.py` defines `PreparedGroupToolAuditEvent`, which is not the Foundation `AuditEvent` type. Its immutable fields include:

- sequence, event ID, principal ID and employee ID;
- task ID and correlation ID;
- Group, optional Company and optional Business scope;
- tool reference, idempotency key and payload digest;
- outcome, optional approval reference and occurrence time;
- previous hash, event hash, schema version and stream ID.

The Group Tool outcomes currently allow `started`, `completed`, `idempotent_replay`, `failed` and `outcome_unknown`. The stream currently declares schema version 1 and `group-tool-audit/global-v1`. The witness protocol in `audit_witness.py` uses PREPARED/COMMITTED intents and receipts over this separate event model.

This is a distinct path. The existence of this witnessed Group Tool model does not mean Foundation events are automatically transformed into or represented by Group Tool witnessed records.

## 5. Implications for D05's policy catalogue

D05 should use this inventory as a producer/action index, then derive the governed policy catalogue from approved organizational, architecture, legal/compliance and control requirements. The catalogue should keep the following concepts separate:

1. **Policy event class** — governed control category and required treatment.
2. **Producer action** — concrete code/workflow action identifier listed above.
3. **Resource and scope** — what record and Group/Company/Business scope the event concerns.
4. **Evidence path** — Foundation append, source outbox, Group Tool witness, proof/recovery evidence or other required control.
5. **Coverage rule** — whether that event class requires witnessing, reconciliation, retention treatment or a documented exception, and why.
6. **Lifecycle owner** — policy steward, technical custodian, operational workflow owner and independent assurance.

The inventory does not propose or select actual policy-class values. D05 must not infer that every event action is a distinct policy class, or that all Foundation events must be witnessed. The D05 catalogue draft should include traceability from each proposed class to its source requirement and actual producer call sites.

## 6. Inventory limitations and next actions

- The review is bounded to the paths listed above; it is not a full repository-wide AST/static-analysis census.
- Dynamic action templates require call-site/value enumeration before the catalogue can be considered complete.
- This document does not classify severity, sensitivity, legal retention, mandatory witnessing or exception policy.
- No runtime/schema/API/bridge/reconciler change is included.
- No permissions, replay/restore authority, provider, key custody, retention value or production service is selected.
- GAP-06/GAP-07 and W1/#521 remain open; Phase 6/#455 and Group W7 remain gated.

**Next:** D05 completes the exact producer/action/control-objective schedule under the recorded EC-01–EC-12 class boundaries. D02 maps each exact row to the source-specific envelope/scope/transaction/acknowledgement contract; D01 specifies the operational UNKNOWN/quarantine/replay lifecycle; D04 reviews records lifecycle and minimization. External independent assurance remains a separate scope and is not an internal delivery prerequisite under DEC-GROUP-003.


## 2.1 Bounded concrete values for selected dynamic templates

Current-main call-site inspection confirmed the following values:
- Registry creation: `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship`.
- Evidence helper: `metadata_read`, `integrity_verify`; fixed evidence producers also emit `evidence.register` and `evidence.integrity_check`.
- Catalog approval: `case.created`, `case.read`, `events.read`, `submitted`, `reviewed`, `ceo_decision`, `director_decision`, `withdrawn`.
- Task output review: `accepted`, `rejected`; fixed actions include `output.submit`, `output.submit.replay`, `output.review_queue.read`.
- TIA provider reconciliation: `settle_confirmed_result`, `release_confirmed_not_executed`.
- Provider usage: `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation`.
- Model usage: `reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain`.

The `registry.owner_write.{resource_type}` helper's current callers in `src/group_foundation/application.py` were enumerated and use the same ten resource types as registry creation: `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship`. The Owner-only wrappers include the atomic `create_company_and_business_as_owner()` path. This is bounded to the inspected module and does not prove repository-wide completeness.


## 4.1 Separate Foundation secret-access audit model

The inspected `src/group_foundation/secrets.py` defines `SecretAccessAuditEvent`, not the Foundation repository's `AuditEvent` and not the Group Tool witnessed event type. It records `actor_id`, `secret_id`, `scope_key`, `action`, `outcome`, optional `version_id` and `occurred_at`.

Observed action values:
- `secret.write` — outcome `staged`;
- `secret.activate` — outcome `active`;
- `secret.read` — outcomes `allowed`, `not_found` or `denied`;
- `secret.list_versions` — outcome `allowed`;
- `secret.retire` — outcome `retired`.

Authorization failures are audited as `denied`. The module exposes a separate `SecretAuditPort` and an `InMemorySecretAuditStore` described as test-only; this is not evidence of durable production audit anchoring. D05 must decide its policy-class relationship and D02 must separately assess the evidence-path integration, if required.


## 3.1 TIA application action values — current call-site inventory

The inspected `src/tia/application.py` shared `_audit()` helper appends Foundation `AuditEvent` for these current fixed call-site actions:

`tia.request.create`, `tia.request.read`, `tia.counterparty.create`, `tia.counterparty.read`, `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.website.inspect`, `tia.discovery.run`, `tia.verification.record`, `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.rfq.dispatch`, `tia.offer.receive`, `tia.offer.read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`.

This list is bounded to the inspected `src/tia/application.py` call sites. The event records reflect the application operation being audited; external delivery must not be inferred solely from the presence of an action named `dispatch`.

## 7. Current-main call-site revalidation — 2026-12-08

A bounded GitHub code-search and direct source-file pass captured **77 direct Foundation `AuditEvent(...)` constructor occurrences across 21 source files**. The row-level expressions are recorded in `W1_D05_FOUNDATION_PRODUCER_ACTION_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`. This is a bounded search result, not an AST/static-analysis proof or exhaustive repository census; shared helper constructors are recorded once and their callers/dynamic value sets remain to be expanded.

`src/group_operating_systems/tasks/outputs.py` does not directly construct Foundation `AuditEvent`. Its `TaskOutputAuditSink` is a separate injected Protocol; no concrete durable sink is established by the bounded review. `SecretAccessAuditEvent`, Group Tool `PreparedGroupToolAuditEvent`/witness, and the other injected audit ports remain separate source models and are not counted in the 77 Foundation constructor rows.

The 77 candidate rows are not D05 row-level approvals and do not imply witness eligibility. Dynamic `permission` actions, `governance._audit`, TIA `_audit`, registry resource templates, outbox action values, model-usage event types and alternate call sites remain open. D05 must disposition exact rows; D02 must prove actor/resource/scope/transaction/acknowledgement semantics before any bridge proposal.