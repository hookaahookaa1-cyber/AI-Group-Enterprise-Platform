# W1 D05 Proposed Audit Event-Class Catalogue

**Document type:** Policy-class proposal for review — not an approved policy  
**Policy steward:** D05 Legal & Governance  
**Technical custodian:** D02 Technology & AI Systems  
**Operational workflow owner:** D01 Operations & Organizational Management  
**Records lifecycle consultation:** D04 Learning, Development & Knowledge Management  
**Independent assurance:** AD-040  
**Decision basis:** Owner-approved responsibility allocation DEC-W1-001  
**Review date:** 2026-12-04  
**Source baseline:** bounded producer inventory `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`; project source documents and current-main producer paths inspected for this draft.

> **Status warning:** All class IDs, names, boundaries and control objectives below are proposals for D05 review. They are not approved taxonomy values. No severity, sensitivity, retention, legal-hold, deletion, exception or mandatory witness rule is selected here.

## 1. Design rules

1. A **policy event class** is a governed control category. A producer's `action` string is an implementation identifier and must not be treated as the policy class itself.
2. Preserve the difference between source event, Foundation `AuditEvent`, source outbox, Group Tool `PreparedGroupToolAuditEvent`, witness proof and recovery evidence.
3. Classification must retain source provenance: producer/component, action identifier, actor, resource, scope, outcome, occurrence time and correlation where available.
4. The project Blueprint describes a common event contract with Event ID, Correlation ID, Entity ID, Business ID, time, source, event type and schema version, plus idempotency, retry, dead-letter, acknowledgement, ordering where needed, transactional outbox where needed, controlled replay and audit log. This is a design requirement, not proof that the Foundation envelope currently contains every field.
5. Human approval and reserved Owner decisions remain in force. No classification may imply delegated authority to accept a binding commercial/financial/legal commitment or change critical permissions.
6. Where source completeness, history enumeration or witness evidence cannot be proven, the result must remain unknown/not provable rather than inferred complete.

## 2. Candidate policy classes

| Proposed ID | Proposed class name | Included source/action families (illustrative, not exhaustive) | Draft control objective | Known source/evidence path | Open D05 disposition |
|---|---|---|---|---|---|
| W1-EC-01 | Identity, Authentication & Session | `identity.*`, `identity_session.*`, `external_identity.*` | Preserve attributable records of authentication outcomes, identity lifecycle and session revocation, including denied/failed outcomes | Foundation `AuditEvent` producers in application, request-boundary and workforce-identity modules | Confirm class boundary; decide which events are control-significant and whether separate sub-classes are required |
| W1-EC-02 | Access, Permission & Authority Changes | `access.grant/revoke`, `permission.*`, `role_permission.*`, `authority_rule.*`, `permission_catalog.*` | Make grants, revocations and authority-rule transitions traceable to actor, target, scope, decision basis and outcome | Foundation `AuditEvent` in access-control, scoped-access and permission-governance modules | Confirm treatment of denied attempts, privileged changes, temporary grants and emergency revocation |
| W1-EC-03 | Approval, Decision & Reserved Authority | `approval_request.*`, `approval.record`, `decision.*`, provider-usage-overrun approval/revocation; catalog approval case/event workflow; `company_factory.owner_decision.create`; RFQ dispatch approval basis `tia.rfq.dispatch` | Preserve who requested, prepared, independently reviewed and decided; retain catalog case/version and reserved Owner-decision evidence | Foundation approval/governance producers and Group Operating Systems catalog approval workflow; distinct catalog case events and Foundation audit mirrors | D05 supplemental decision D05-W1-EC03-002 records bounded catalog approval and Company Factory Owner-decision preparation scope; no package activation or work creation implied |
| W1-EC-04 | Policy, Governance & Control Configuration | `policy.*`, `foundation.sod_policy.*` | Trace creation, approval and lifecycle transitions of policies and segregation-of-duties rules | Foundation governance/SoD producers | Catalog approval case/event workflow was separately assigned to EC-03 by D05-W1-EC03-002; EC-04 remains policy/control configuration only |
| W1-EC-05 | Evidence, Records & Audit-History Access | `evidence.*`, `metadata_read`, `integrity_verify`, `audit_history.read`, `research.source.coverage.read` (D05-W1-EC05-002; FOUNDATION_ONLY; existing `research.read` permission) | Preserve evidence registration/integrity activity and access to audit/evidence history, with source and integrity context | Foundation evidence and application producers; evidence/records stores | Confirm access-event coverage, integrity-check outcomes and records-lifecycle linkage |
| W1-EC-06 | Registry, Ownership & Entity Changes | `registry.create.{resource_type}`, `registry.owner_write.{resource_type}`, external identity bind/state | Trace material changes to governed registry records and ownership/identity bindings | Foundation registry service and application producers; dynamic values require call-site enumeration | Define the in-scope resource types and distinguish ordinary writes from sensitive owner/authority changes |
| W1-EC-07 | Workflow, Task & Operational Output | `venture.task_binding.proposed/reviewed/read/list`; `output.submit/submit.replay/review_queue.read/review.accepted/rejected`; `company_factory.provision/workforce_fit.assess/workforce_preparation.create` | Trace task-package binding proposals/reviews, evidence-backed task outputs and Company Factory operational workflow outcomes | Bounded Group Operating Systems producers; TaskOutputAuditSink remains an injected protocol pending concrete sink evidence | D05-W1-EC07-001 approves only these exact action values; catalog approvals and company_factory.owner_decision.create are EC-03, registry creation is EC-06, Group Tool execution/witness is EC-10 |
| W1-EC-08 | TIA Commercial Process & Tool Activity | `tia.request.create/read`, `tia.counterparty.create/read`, `tia.evidence.add`, `tia.discovery.run`, `tia.evidence.add.website_inspection`, `tia.website.inspect`, `tia.verification.record`, `tia.rfq.create/read/submit_for_approval/dispatch`, `tia.offer.receive/read`, `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`, `tia.tool.invoke` | Preserve attributable evidence of the commercial lifecycle from request/counterparty intake through discovery, evidence/verification, RFQ approval/dispatch, offer intake, analysis, risk review and reporting | TIA application audit helper, TIA tool audit sink and Foundation append path | Confirm required coverage and distinguish draft, submitted-for-approval, dispatched, received and reviewed states; validate which read actions are policy-significant |
| W1-EC-09 | Provider, Model & Usage Accounting | `tia.provider_reconciliation.settle_confirmed_result/release_confirmed_not_executed/owner_approved_usage_overrun`; `tia.provider_usage.reservation_recorded/settled/released_before_invocation`; `tia.model_usage.reservation_created/released_before_invocation/invocation_counted/invocation_outcome_uncertain` | Preserve source-outbox delivery, provider metering/settlement, model invocation accounting and coordinated reconciliation outcomes | Separate reconciliation, provider-usage and model-usage SQLite outboxes relayed to Foundation `AuditEvent` | D05-W1-EC09-001 approves exact values only; protocol-only reconciliation audit calls and production actor resolver remain unresolved; no paid usage or spending approved |
| W1-EC-10 | Group Tool Execution & Witness Proof | `PreparedGroupToolAuditEvent` outcomes started/completed/idempotent_replay/failed/outcome_unknown; witness PREPARED/COMMITTED; local outbox PENDING_WITNESS/WITNESSED/LOCAL_COMMITTED/COMPLETED; separate AuditChainAnchor and witness-history proof records | Preserve ordered payload-minimized Group Tool execution, per-event witness receipt, hash-chain integrity and separate anchor/history proof | Separate Group Tool stream/hash/witness protocol; not Foundation `AuditEvent` | D05-W1-EC10-001 approves bounded evidence only; production witness/anchor adapter, authenticated receipt and complete-history proof remain blockers |
| W1-EC-11 | Recovery, Reconciliation & Evidence-Completeness Proof | Group Tool RecoveryRecord, signed RecoveryManifest/pages, RecoveryWriteReceipt, monotonic RecoveryCheckpoint, VerifiedRecovery, recovery/witness reconciliation and append-blocked restore/write-resolution states | Preserve independently verifiable payload-free recovery records, ordered completeness, durable-write assertion, checkpoint lineage and fail-closed restore classification | Provider-neutral reference models and verifier/reader ports; no concrete independent durable AuditRecoverySource implementation identified | D05-W1-EC11-001 approves Group Tool recovery proof only; Foundation and Secret recovery coverage UNKNOWN / NOT_PROVABLE; no restore permission or production activation |
| W1-EC-12 | Secrets & Credential Material Lifecycle | Separate `SecretAccessAuditEvent` actions: `secret.write`, `secret.activate`, `secret.read`, `secret.list_versions`, `secret.retire`; denied/not-found outcomes | Preserve metadata-only traceability of secret material staging, activation, JIT retrieval, version listing and retirement; never expose secret bytes in audit evidence | Separate `src/group_foundation/secrets.py` audit port/event model and in-memory reference sink; not Foundation `AuditEvent` | Decide whether this remains a separate class or is a sub-class of access/security; decide evidence anchoring and operational durability requirements |

## 3. Mapping rules and unresolved producer details

- The source inventory is bounded to inspected paths, not a repository-wide census. It must not be represented as complete coverage.
- Dynamic templates require concrete call-site enumeration: `registry.create.{resource_type}`, `registry.owner_write.{resource_type}`, `evidence.{action}`, `catalog.approval.{event}`, `output.review.{target.value}`, `tia.provider_reconciliation.{action.lower()}` and `tia.model_usage.{event_type}`.
- The class mapping is many-to-many where necessary: one policy class may include multiple producer actions; a single producer family may require separate classes after D05 reviews control purpose.
- Read/list/metadata events must not automatically be treated as equivalent to state-changing or approval events. D05 must decide their policy treatment from requirements and risk context.
- The TIA business source requires Evidence First, traceability to source/date/verification and a historical record of decisions/changes. It does not itself define this enterprise audit taxonomy.
- The Group Blueprint requires event identifiers, correlation/entity/business scope, time/source/type/schema version, idempotency, bounded retry, dead-letter, acknowledgement, ordering where needed, transactional outbox where needed and controlled replay. Map these as control requirements; do not claim the current Foundation schema implements all of them.

## 4. Coverage decision register — intentionally open

For each proposed class, D05 must record a decision for each of the following; this draft does not preselect an answer:

1. Required source actions and known producer call sites.
2. Required actor/resource/scope/correlation attribution.
3. Required evidence path: Foundation audit, source outbox, Group Tool witness, document/record evidence, or combination.
4. Whether independent witness is required, optional, not applicable or unresolved, with rationale.
5. Required outcome coverage, including denied, failed, replayed and outcome-unknown cases where applicable.
6. Data sensitivity and payload minimization constraints.
7. Retention, legal hold, deletion and access constraints, after applicable legal/compliance review.
8. Exception, unavailable-source and incomplete-history treatment.
9. Monitoring, operational acknowledgement and escalation requirements.
10. Acceptance evidence and independent assurance method.

## 5. Responsibility and approval sequence

| Step | Accountable / responsible party | Required output | Gate |
|---|---|---|---|
| 1 | D05 | Review class boundaries, source requirements and draft control objectives; record unresolved legal/compliance questions | D05 policy draft review |
| 2 | D02 | Validate each proposed producer/action mapping; enumerate dynamic call sites; document current envelope gaps and versioned contract options | No schema implementation before policy disposition |
| 3 | D01 | Define operational event lifecycle, acknowledgement, quarantine, incident, retry/replay and escalation states | No replay/restore permission implied |
| 4 | D04 with D05/D02 | Review records lifecycle, provenance, retention constraints and technical control feasibility | No retention period selected by this draft |
| 5 | AD-040 | Independently review control design, evidence completeness and segregation from authors/implementers/operators | Independent assurance record |
| 6 | Owner/CEO where reserved | Decide matters reserved under the authority framework | Explicit approval required where applicable |

## 6. Source alignment

- **TIA Master Project Spec:** Evidence First; every commercial fact linked to source/date/confidence/verification; decision/change history; human approval for binding financial/legal/commercial actions.
- **AI Group Organizational & Leadership Manual:** D05 governance policies, authority/approval framework, legal/regulatory risk, compliance, decision/approval records; reserved Owner authority; important approvals and decisions recorded for review.
- **Architecture Master Register:** AD-003 data ownership/provenance/lifecycle; AD-016 risk and internal controls; AD-038 document/content/records lifecycle; AD-040 independent audit and assurance; AD-073 shared services.
- **Implementation Master Blueprint:** shared audit/log/metrics/tracing; event identity/correlation/entity/business/time/source/type/schema version; idempotency, retry, dead-letter, acknowledgement, ordering, outbox, controlled replay and audit log.

These source requirements support the draft control objectives but do not define the proposed class IDs/names. Those remain D05 proposals.

## 7. Explicit non-decisions and implementation boundary

This draft does **not**:
- approve any proposed class ID/name or final taxonomy;
- assign severity, sensitivity, mandatory witness coverage or exception status;
- set retention periods, deletion rules, legal holds or records-storage provider;
- authorize new fields, schema/API versions, Foundation-to-witness bridge or reconciler implementation;
- grant permissions or authorize replay, restore, append release or deployment;
- certify complete Foundation history enumeration or independent production durability;
- change GAP-06/GAP-07, W1/#521, Phase 6/#455, Group W7 or TIA production sequencing.

**Requested D05 disposition:** review each candidate class and return Approved / Revise / Reject / Defer with rationale and source references. Until then, treat all candidate IDs and mappings as Proposed.


## 3.1 Bounded enumeration of selected dynamic action values

The following values were verified from current-main producer call sites and are more specific than the initial templates in §3. They are implementation values, not policy classes.

| Producer template | Observed concrete values | Current source evidence | Scope / limitation |
|---|---|---|---|
| `registry.create.{resource_type}` | `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship` | `src/group_foundation/registry_service.py`, `register_*()` methods | Values are the current methods routed through `_record_registry_creation`; does not prove all repository registries use this path |
| `registry.owner_write.{resource_type}` | `group`, `company`, `business`, `legal_entity`, `department`, `employee`, `role`, `assignment`, `principal_identity`, `reporting_relationship` | `src/group_foundation/application.py`, Owner-only creation methods plus `create_company_and_business_as_owner()` | These are the concrete values routed through `_audit_owner_registry_write()` in the inspected application module; bounded to these current call sites |
| `evidence.{action}` | `metadata_read`, `integrity_verify` | `src/group_foundation/application.py`, `get_evidence_as()`, `verify_evidence_integrity_as()` | Evidence registration and integrity-check use fixed actions `evidence.register`, `evidence.integrity_check` in `src/group_foundation/evidence.py` |
| `catalog.approval.{event}` | `case.created`, `case.read`, `events.read`, `submitted`, `reviewed`, `ceo_decision`, `director_decision`, `withdrawn` | `src/group_operating_systems/catalog/approval_application.py` | First three are fixed case/read actions; transition values arise from the submit/review/CEO/director/withdraw methods |
| `output.review.{target.value}` | `accepted`, `rejected` | `src/group_operating_systems/tasks/outputs.py`, `TaskOutputStatus` and `review_output()` | Review target is restricted to ACCEPTED or REJECTED; fixed related actions are submit, submit.replay and review_queue.read |
| `tia.provider_reconciliation.{action.lower()}` | `settle_confirmed_result`, `release_confirmed_not_executed` | `src/tia/agents/reconciliation.py`, `ReconciliationAction`; `src/tia/agents/reconciliation_outbox.py` | Emitted only through reconciliation audit outbox; reference composition/production durability remain separately gated |
| Provider usage outcome map | `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation` | `src/tia/agents/reconciliation_outbox.py` | Fixed allowlist mapping from outbox outcomes; does not establish external provider receipt authenticity |
| `tia.model_usage.{event_type}` | `reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain` | `src/tia/agents/model_usage_governance.py`, `src/tia/agents/model_usage_audit.py` | Payload-minimized Foundation relay; does not prove independent witness anchoring or production durability |

**Explicit scope limit:** the ten `registry.owner_write.{resource_type}` values above are enumerated for the inspected Owner-only creation methods in `src/group_foundation/application.py`, including `create_company_and_business_as_owner()`. This does not establish that every registry-write path across the repository uses this helper or that no additional resource types exist elsewhere. Other dynamic actions may exist outside the inspected modules. Treat the list as bounded evidence, not a complete repository-wide action registry.


## 3.2 Separate secret-access audit model — source-backed addition

The repository also defines `SecretAccessAuditEvent` in `src/group_foundation/secrets.py`, distinct from Foundation `AuditEvent` and Group Tool `PreparedGroupToolAuditEvent`. Its fields are actor, secret reference, scope, action, outcome, optional version ID and occurrence time. Current action values are:

- `secret.write` — successful staging outcome `staged`;
- `secret.activate` — activation outcome `active`;
- `secret.read` — retrieval outcomes `allowed` or `not_found`, plus `denied` from authorization failure;
- `secret.list_versions` — metadata-list outcome `allowed`;
- `secret.retire` — retirement outcome `retired`.

The inspected module uses a separate `SecretAuditPort`; its included `InMemorySecretAuditStore` is explicitly a test/development reference, not a durable production secret manager or independent audit anchor. D05 must decide whether W1-EC-12 remains separate or nests under another approved class. No secret-provider or durable-audit activation is implied.


## 3.3 TIA application action values — current call-site inventory

The inspected `src/tia/application.py` uses a shared `_audit()` helper with the following fixed action values at its current call sites:

- Trade requests: `tia.request.create`, `tia.request.read`.
- Counterparties: `tia.counterparty.create`, `tia.counterparty.read`.
- Evidence and website inspection: `tia.evidence.add`, `tia.evidence.add.website_inspection`, `tia.website.inspect`.
- Discovery and verification: `tia.discovery.run`, `tia.verification.record`.
- RFQ lifecycle: `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit_for_approval`, `tia.rfq.dispatch`.
- Offer lifecycle: `tia.offer.receive`, `tia.offer.read`.
- Analysis, risk and reporting: `tia.analysis.run`, `tia.risk.review`, `tia.report.generate`.

These actions append Foundation `AuditEvent` through the TIA application helper. The list is bounded to the inspected application module and should be revalidated when call sites change. It does not establish that external messages were actually delivered unless the relevant dispatch result/evidence says so.
