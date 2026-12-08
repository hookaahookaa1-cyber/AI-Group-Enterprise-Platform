# W1 D05 Foundation Producer/Action Coverage Schedule — Proposal v0.1

**Date:** 2026-12-07  
**Owner:** D05 Legal & Governance (proposal prepared from current-main source evidence)  
**Status:** PROPOSED v0.1 — REQUIRES CORRECTION AGAINST APPROVED EC BOUNDARIES / NOT APPROVED / NO WITNESS COVERAGE AUTHORIZED  
**Source baseline:** `main` at `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** Foundation producer inventory; producer/scope/call-site addendum; D05/D04 metadata decision; GAP-06/GAP-07 contracts; Issue #521; PR #1067

## 1. Purpose and decision boundary

This document converts the bounded producer/call-site evidence into a reviewable D05 schedule. It is deliberately a **proposal**, not a final legal, compliance or operational policy determination. It does not approve any Foundation producer/action pair for witness mapping. No Foundation event family is currently authorized for new witness append or mandatory witness coverage by this document.

Each row gives a recommended policy disposition for D05 review:
- **PROPOSED WITNESS_REQUIRED:** candidate for a separately approved witness obligation because it changes authority, access, identity trust or a consequential governed state.
- **PROPOSED FOUNDATION_ONLY:** retain the existing Foundation audit record; no additional witness obligation is recommended on current evidence. This is not an exemption from ordinary source integrity, access policy or retention obligations.
- **PROPOSED EXCLUDED_WITH_REASON:** keep outside this Foundation witness schedule because it is a different evidence model, resource-reference event or routine read observation. This does not mean suppress or delete its native record.
- **UNKNOWN / NOT_PROVABLE:** source/scope/action lineage is insufficient for a safe schedule decision.

These are policy recommendations for review, not approved dispositions. D05 must confirm the policy basis, control objective, materiality threshold and exception owner for every accepted row. D04 must review minimization/records implications. D02 must confirm source and scope mapping feasibility. Owner-reserved architecture, trust, production and legal-retention decisions remain reserved.

## 2. Governing commercial-throughput rule

Witness eligibility is an evidence-control classification, **not an access-control classification**.

- Do not restrict authorized Group-wide commercial knowledge sharing because an event is Foundation-only, excluded from this schedule or not yet witness-mapped.
- Routine internal reading, research, comparison, verification, analysis and coordination should remain low-friction under existing Group collaboration decisions.
- Read/list events may be logged without creating new approval prompts or per-record authorization friction.
- Apply scope checks only where needed to prevent genuine cross-Group disclosure, protected-data exposure or access beyond the existing authorization context.
- Reserve approvals for consequential external communications/transactions, binding legal/financial commitments, Owner-reserved actions and genuinely sensitive data access under existing policy.
- A witness failure must not silently turn ordinary internal business knowledge into unavailable data. If a witness is required for a critical control action, isolate that action's commit/acknowledgement boundary; do not block unrelated research or read workflows.

## 3. Proposed producer/action schedule

| ID | Producer / exact action(s) | Source/resource and observed scope | Proposed disposition | Rationale / unresolved condition |
|---|---|---|---|---|
| FND-01 | `access.grant`, `access.revoke` | `access_control.py`; permission_grant; `business:{id}` | **PROPOSED WITNESS_REQUIRED** | Changes access authority. Confirm exact Business registry validation and stable scope mapping. |
| FND-02 | Dynamic permission-name actions emitted by `AccessControl.require` for denied/allowed checks | `access_control.py`; business; `business:{id}` | **UNKNOWN / NOT_PROVABLE** | Action value is caller/catalogue supplied and not a finite approved list. Denial reason may contain detail excluded by D05/D04. Enumerate permission catalogue and call sites before deciding. |
| FND-03 | Dynamic permission-name actions emitted by `ScopedAccess` allow/deny | `scoped_access.py`; Group/Company/Business resource chosen from structured Scope; producer-local `scope_key_for` | **UNKNOWN / NOT_PROVABLE** | Scope is structured at call site but exact helper/version and historical resolution contract must be bound. Dynamic permission values not yet scheduled. |
| FND-04 | `permission.grant`, `permission.revoke` | `scoped_access.py`; Group/Company/Business resource from Scope | **PROPOSED WITNESS_REQUIRED** | Changes scoped permission authority. Exact scope serialization/version and ancestry evidence required. |
| FND-05 | `authority_rule.create`, `authority_rule.transition` | `permission_governance.py`; approval_authority_rule; caller-supplied scope key | **PROPOSED WITNESS_REQUIRED** | Changes approval authority. Scope provenance must be traced at each public call site; no trust in raw supplied string. |
| FND-06 | `permission_catalog.create`, `permission_catalog.transition`, `role_permission.grant`, `role_permission.revoke` | `permission_governance.py`; permission_definition / role_permission; governance label or Group/Company/Business scope | **PROPOSED WITNESS_REQUIRED** | Changes permission definitions and role mappings. Separate governance catalogue scope from organizational scopes; exact field allowlist only. |
| FND-07 | `identity.authentication.failure`, `identity.authentication.denied`, `identity.authentication.success`; `identity.workload.authentication.failure`, `identity.workload.authentication.denied`, `identity.workload.assignment.denied`, `identity.workload.authentication.success` | `application.py`; authentication_attempt / principal_identity / workload_credential / workload_identity; identity, employee or Business references | **PROPOSED WITNESS_REQUIRED** | Trust-boundary events. They are identity-domain evidence, not automatically Business/Group scope. Need separate identity source mapping; no ancestry inference. |
| FND-08 | `identity_session.revoke_self`, `identity_session.revoke_admin`, `identity_session.inventory`, `identity_session.revoke_employee`, `identity_session.revoke_external_identity`, `identity_session.revoke_lifecycle`, `identity_session.revoke_boundary_validation_failure` | `application.py` and workforce identity call sites; identity_session / employee; employee reference | **PROPOSED WITNESS_REQUIRED** for revocations; **PROPOSED FOUNDATION_ONLY** for inventory read | Session revocation changes active trust/access; inventory is read-only observation. Keep exact actions separate. Employee references do not resolve organizational scope. |
| FND-09 | `external_identity.bind`, `external_identity.state`, `identity.lifecycle.transition`, `access.revoke.identity_lifecycle` | `workforce_identity.py`; external identity / employee / permission grant; employee or Business scope depending on action | **PROPOSED WITNESS_REQUIRED** | Identity binding/state/lifecycle and lifecycle-driven access revocation affect trust. Exact per-action source and scope must be verified independently. |
| FND-10 | `approval_request.create`, `approval_request.evidence.attach`, `approval_request.submit`, `approval_request.review`, `approval_request.final_decision`, `approval_request.withdraw`, `approval.record` | `approval_workflow.py`; approval records; single-level Group/Company/Business key after producer-local parent-child validation | **PROPOSED WITNESS_REQUIRED** for submit/review/final_decision/record; **PROPOSED FOUNDATION_ONLY** for create/evidence.attach/withdraw pending D05 threshold | Final decisions and reviews are consequential governed state. Create/attach/withdraw may remain Foundation-only unless policy requires complete lifecycle witnessing. Source-local hierarchy check exists; historical mapping version still needed. |
| FND-11 | `provider_usage_overrun_artifact.create`, `provider_usage_overrun_artifact.approve`, `provider_usage_overrun_artifact.revoke` | `approval_workflow.py`; provider usage overrun artifact; approval scope | **PROPOSED WITNESS_REQUIRED** for approve/revoke; create Foundation-only pending threshold | Approval/revocation may authorize exceptional provider spend. Confirm Owner/approval boundary and exact scope source. |
| FND-12 | `evidence.register`, `evidence.integrity_check`, `metadata_read`, `integrity_verify`, `audit_history.read`, `evidence.{action}` | `evidence.py`; evidence resource; `{resource_type}:{resource_id}` reference key | **PROPOSED EXCLUDED_WITH_REASON** from this organizational-scope witness schedule; native evidence path remains | Resource-reference key is not organizational scope. Evidence service has a distinct evidence lifecycle; do not coerce it into Foundation Group/Company/Business mapping. D05/D04 may separately require its own evidence controls. |
| FND-13 | `foundation.sod_policy.create_draft`, `foundation.sod_policy.approve` | `sod_policy_registry.py`; policy/approval records; exact scope unresolved | **PROPOSED WITNESS_REQUIRED** for approve; **UNKNOWN / NOT_PROVABLE** for create_draft | Approved SoD policy affects control enforcement. Exact scope/actor lineage and source validation must be inspected before mapping. |
| FND-14 | `decision.create`, `decision.transition`, `policy.create`, `policy.transition` | `governance.py`; decision/policy; shared helper accepts caller-provided scope string | **UNKNOWN / NOT_PROVABLE** | Scope provenance is not established by helper. Trace each caller; do not infer policy sensitivity solely from action name. |
| FND-15 | `registry.create.{resource_type}`, `registry.owner_write.{resource_type}` for the ten observed resource types | `registry_service.py` and `application.py`; group, company, business, legal_entity, department, employee, role, assignment, principal_identity, reporting_relationship; caller-supplied scope key | **PROPOSED WITNESS_REQUIRED** for Owner writes to authority/identity/organizational root records; **UNKNOWN / NOT_PROVABLE** for remaining resource/action combinations | Dynamic resource values are bounded in the inspected application module but scope/parent validation varies. Need per-resource creation/Owner-write call-site schedule; no wildcard. |
| FND-16 | `catalog.approval.case.created`, `catalog.approval.case.read`, `catalog.approval.events.read`, `catalog.approval.submitted`, `reviewed`, `ceo_decision`, `director_decision`, `withdrawn` under `catalog.approval.{event}` | `catalog/approval_application.py`; catalog_approval_case; composite Group/Company/Business scope | **PROPOSED WITNESS_REQUIRED** for submitted/reviewed/ceo_decision/director_decision; **PROPOSED FOUNDATION_ONLY** for created/withdrawn; **PROPOSED EXCLUDED_WITH_REASON** for read/events.read | State-changing decisions may be material; reads are observations and must not create internal access friction. Composite scope is producer-specific and needs versioned mapping. |
| FND-17 | `venture.task_binding.proposed`, `venture.task_binding.reviewed`, `venture.task_binding.read`, `venture.task_binding.list` | `venture_task_binding_application.py`; venture_task_binding / venture_evaluation_plan; composite Group/Company/Business scope | **PROPOSED FOUNDATION_ONLY** for proposed/reviewed pending materiality evidence; **PROPOSED EXCLUDED_WITH_REASON** for read/list | Internal planning/task coordination records; no evidence here that every transition needs independent witness. Read/list remain low-friction. D05 may elevate specific binding approvals if they create external/financial commitments. |
| FND-18 | `company_factory.provision`, `company_factory.workforce_fit.assess`, `company_factory.owner_decision.create`, `company_factory.workforce_preparation.create` | Company Factory and workforce-preparation services; Group/Company/Business structured scope with service-specific validation | **UNKNOWN / NOT_PROVABLE** | Source family spans assessment, provisioning and Owner decision; exact call-site scope serialization and consequential commit boundaries require separate trace. |
| FND-19 | Task Output actions `output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected` | `tasks/outputs.py`; existing EC-07 exact five-action scope | **EXISTING EC-07 ONLY; NO EXTENSION** | Preserve exact existing EC-07 boundaries. Do not expand to task create/transition/handoff or Operations read/evaluation without separate approval. Foundation event bridge is not implied. |
| TIA-01 | Fixed TIA application actions: `tia.request.create/read`, `tia.counterparty.create/read`, `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.website.inspect`, `tia.discovery.run`, `tia.verification.record`, `tia.rfq.create/read/submit_for_approval/dispatch`, `tia.offer.receive/read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate` | `tia/application.py`; TIA trade/evidence/RFQ/offer/analysis resources; `business:{id}` | **PROPOSED FOUNDATION_ONLY** for ordinary research/read/analysis lifecycle; **UNKNOWN / NOT_PROVABLE** for `tia.rfq.dispatch` until external-send evidence and acknowledgement boundary are traced | TIA commercial workflow audit should not become a bottleneck. External dispatch is consequential, but this audit action alone does not prove delivery. Existing user approval-before-send rule remains. |
| TIA-02 | `tia.tool.invoke` | `tia/agents/audit_sink.py`; tia_tool_invocation; Business/Company/Group selected from Scope | **UNKNOWN / NOT_PROVABLE** | Actor-role to employee binding and exact selected-scope validation unresolved. Group Tool witness path does not automatically cover this source. |
| TIA-03 | `tia.provider_reconciliation.{action}`; `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation` | `reconciliation_outbox.py`; provider reconciliation/usage; Business scope; source outbox identity preserved | **PROPOSED WITNESS_REQUIRED** for settled financial usage/reconciliation; **PROPOSED FOUNDATION_ONLY** for reservation/release lifecycle pending D05 financial materiality rule | Source outbox append/confirm is not witness proof. Exact outbox action values and receipt/acknowledgement boundary need validation. |
| TIA-04 | `tia.model_usage.reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain` | `model_usage_audit.py`; tia_model_usage; Business scope; dedicated outbox identity and minimized reason | **PROPOSED FOUNDATION_ONLY** for reservation/release; **PROPOSED WITNESS_REQUIRED** for counted/uncertain invocation only if D05 treats provider spend/reconciliation as material | Do not export raw reason or prompts. The existing D05/D04 allowlist excludes reason and its digest. Outbox delivery confirmation remains distinct from witness receipt. |
| SEP-01 | `secret.write`, `secret.activate`, `secret.read`, `secret.list_versions`, `secret.retire` | Separate `SecretAccessAuditEvent` / `SecretAuditPort`; not Foundation AuditEvent | **PROPOSED EXCLUDED_WITH_REASON** from this Foundation schedule; separate security evidence decision required | Different model and port. Do not merge silently into Foundation or Group Tool event stream. Secret access controls remain independently governed. |

## 4. Mandatory metadata constraints

The schedule inherits the current D05/D04 decision:
- Exclude raw `reason`, its digest, encrypted/tokenized/derived copy and any reconstruction.
- Do not automatically include actor, resource or correlation references; each exact schedule row must justify them.
- Any permitted digest is a **metadata-linkage fingerprint**, not a full-record/full-event integrity digest.
- Foundation remains authoritative for the complete original event.
- Preserve exact source event ID, exact action/resource-type strings, opaque original scope reference and stored timestamp only under an approved versioned source adapter and exact field allowlist.
- Do not include credentials, tokens, keys, raw payloads, provider response bodies, documents, prompts or model outputs.

## 5. Scope, evidence and operational guardrails

1. No generic parser for `scope_key`; no prefix/fuzzy matching or inferred Group/Company/Business ancestry.
2. Each proposed witness-required row must identify the actual producer, source version, structured scope input, local validation path and historical resolvability.
3. If source lineage or historical scope cannot be proven, retain UNKNOWN / NOT_PROVABLE; do not widen scope or block unrelated Group collaboration.
4. Witness mapping, source append, outbox acknowledgement, receipt, complete-history proof and recovery are separate lifecycle boundaries.
5. Do not claim `tia.rfq.dispatch` means sent/delivered; use the actual external provider/send acknowledgement source.
6. Existing EC-07 exact Task Output action scope remains unchanged.
7. Read/list actions are not witness-required by default and must not be used to introduce routine internal approval prompts.
8. A critical-action witness requirement, if later approved, should be enforced at that action's own commit boundary; unrelated reads/research/analysis should remain available.

## 6. D05 review checklist

For each row D05 must confirm:
- source requirement and control objective;
- materiality/impact threshold that justifies witness rather than Foundation-only evidence;
- exact producer/action/resource-type and finite dynamic value set;
- required outcomes, including denied/failed/unknown/replay;
- source-of-record, outbox identity and external acknowledgement boundary where relevant;
- exact scope semantics and source-specific historical mapping;
- justified metadata allowlist under D04;
- exception/unknown owner and re-evaluation trigger;
- whether the control is internal evidence only or gates a consequential external/financial/legal action.

D04 reviews data minimization, retention, access and records obligations. D02 reviews source mapping, scope and enumeration contracts. Architecture/Security reviews the actual proposed trust and stream boundary. Owner decisions remain required for reserved architecture, provider, key/trust-root, production, legal retention/export, replay/restore and deployment matters.

## 7. Non-authorization and current gate state

This proposal authorizes no Foundation witness inclusion, new audit collection, source resolver, mapping authority/store, schema/API, permission, provider, credential, key/trust-root, retention, export, replay/restore, deployment or production action. It does not amend EC-07 or any existing source-port decision. No application tests were run for this document.

GAP-06 and GAP-07 remain OPEN. W1/#521 remains OPEN / BLOCKING W2. W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.


## 8. Reconciliation notice — 2026-12-07

This v0.1 proposal is superseded where it conflicts with the approved D05 class boundaries. Read it together with `W1_D05_FOUNDATION_SCHEDULE_TO_APPROVED_EC_BOUNDARY_RECONCILIATION_2026-12-07.md`. The reconciliation corrects (a) EC-05 evidence actions whose resource-reference scope is not an organizational scope, (b) EC-03 catalog read actions which are explicitly class members as access evidence, (c) the EC-03 / EC-07 Company Factory action split, (d) EC-02 authorization evaluation membership, (e) exact EC-09 action values, and (f) EC-06 resource-type bounds.

Do not use a v0.1 row to reclassify or exclude an action already assigned by D05. D05 class membership is not equivalent to mandatory witness coverage. No witness/bridge coverage is approved by either document.


## 6. Current-main note — 2026-12-08

This v0.1 schedule remains a historical proposal and is NOT APPROVED. The controlling class-boundary correction is recorded in `W1_D05_FOUNDATION_SCHEDULE_TO_APPROVED_EC_BOUNDARY_RECONCILIATION_2026-12-07.md`; the bounded current-main producer/action reconciliation remains explicitly non-exhaustive. No event is witness-eligible by implication and no runtime work is authorized.
