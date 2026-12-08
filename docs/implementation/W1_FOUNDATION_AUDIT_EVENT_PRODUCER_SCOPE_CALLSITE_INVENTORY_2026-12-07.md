# W1 Foundation AuditEvent Producer / Scope / Call-Site Inventory

**Date:** 2026-12-07  
**Type:** Read-only current-main source reconciliation  
**Status:** BOUNDED INVENTORY; NOT AN APPROVED D05 EVENT-CLASS CATALOGUE; NO RUNTIME AUTHORIZATION  
**Source baseline:** `main` at `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`; GAP-06 scope-source inventory; D05/D04 metadata and D02 opaque-scope decisions; Issue #521; PR #1067

## 1. Purpose and governing limits

The existing `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md` is the starting inventory, not a complete producer/action policy catalogue. This addendum reconciles its bounded producer families against actual current-main call sites and records scope construction and identity caveats that matter before a D05 schedule can be proposed.

This is a source inventory only. It does not classify event severity, approve witness coverage, impose new audit collection, grant read permissions, or authorize runtime/schema/API/provider/key/retention/replay/restore/production changes.

**Business-throughput guardrail:** audit-witness eligibility is not an access-control rule. An event being excluded or not yet mapped for independent witness must not by itself hide ordinary commercial knowledge from authorized Group collaborators or block routine internal research, reading, comparison or analysis. Preserve existing Group-wide collaboration decisions. Apply exact scope controls where they prevent genuine cross-Group or protected-data exposure; do not turn this audit inventory into per-record approval gates or repeated internal authorization friction. External actions and binding commitments remain governed by their existing approval rules.

## 2. Source model and evidence boundary

At the baseline commit, Foundation `AuditEvent` contains `event_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `scope_key`, `outcome`, `reason`, `occurred_at` and `correlation_id`. The repository API exposes append and filtered listing; it does not provide a pinned complete-history snapshot, high-water mark, bounded cursor or terminal completeness proof.

The inventory below distinguishes:
- **Observed:** action/call-site and scope value are directly visible in inspected source.
- **Source-specific validation:** the producer performs a local check before append; this is not a universal Foundation guarantee.
- **Unresolved:** the source does not preserve enough typed/versioned historical scope evidence to safely infer a Group/Company/Business tuple later.
- **D05 status:** every row remains *unclassified for Foundation witness coverage* unless an existing explicit decision names that exact producer/action. The existing EC-07 Task Output decision is not a Foundation-wide approval.

## 3. Producer and call-site matrix

| Producer family / source | Observed action(s) and call-site behavior | Scope / identity facts observed | D05 / GAP-06 disposition at this review |
|---|---|---|---|
| Access grants — `src/group_foundation/access_control.py` | `access.grant`, `access.revoke`; authorization denials also emit the requested permission string as `action` | Grant/revoke use `business:{business_id}`; denials use Business scope. Dynamic permission action values are supplied by caller/catalogue. | Candidate security-control evidence, but no exact D05 action schedule or complete dynamic permission value list approved. |
| Scoped access / scoped grants — `src/group_foundation/scoped_access.py` | Dynamic requested permission for allow/deny; `permission.grant`, `permission.revoke` | Derives resource type/ID from the structured `Scope`; uses producer-local `scope_key_for(scope)`. | Producer-specific Scope path; exact helper semantics/version and historical reconstruction need to be bound per call site. No automatic witness inclusion. |
| Permission governance — `src/group_foundation/permission_governance.py` | `authority_rule.create`, `authority_rule.transition`; catalogue and role-permission actions listed in the existing inventory | Authority-rule and permission records carry their own scope key / referenced business or role data. | Existing inventory action family retained; exact scope provenance and per-action coverage remain to be scheduled. |
| Authentication / request boundary — `src/group_foundation/application.py`, `request_boundary.py` | Authentication success/failure/denied and workload authentication success/failure/denied; request-boundary denial | Uses non-organizational keys such as `identity`, `identity:workload`, and employee references such as `employee:{id}`; boundary failures use generic SYSTEM actor and do not trust caller identity. | These are identity/security events, not automatically Group/Company/Business scoped commercial records. No scope widening or guessed ancestry. Separate D05 class decision required. |
| Workforce identity lifecycle — `src/group_foundation/workforce_identity.py` | `identity.lifecycle.transition`, `access.revoke.identity_lifecycle` | Identity transition uses `employee:{employee_id}`; grant revocation uses `business:{business_id}`. | One file contains materially different scope semantics. Schedule exact action separately; do not group by file alone. |
| Approval workflow — `src/group_foundation/approval_workflow.py` | Approval request create/evidence attach/submit/review/final decision/withdraw, approval record, usage-overrun artifact lifecycle | Producer constructs a single-level `group:{id}`, `company:{id}` or `business:{id}` key after local Group/Company/Business parent-child validation. | Strongest currently observed producer-local hierarchy check; still requires exact action/outcome/metadata schedule and historical resolver version. |
| Evidence service — `src/group_foundation/evidence.py` | `evidence.register`, `evidence.integrity_check`; helper paths include metadata/integrity/history reads | Scope key is `{resource_type}:{resource_id}`, used as a resource/content reference; not a Group/Company/Business scope tuple. | Must not be parsed as organizational scope. Evidence read/write control class and its source-specific relationship require separate D05/D04 decision. |
| SoD policy registry — `src/group_foundation/sod_policy_registry.py` | `foundation.sod_policy.create_draft`, `foundation.sod_policy.approve` | Policy and approval records are versioned; exact scope semantics need action-level trace from the source before schedule inclusion. | Existing inventory action family retained; scope/identity mapping unresolved for witness eligibility. |
| Decision / policy governance — `src/group_foundation/governance.py` | `decision.create`, `decision.transition`, `policy.create`, `policy.transition` | Shared `_audit` helper accepts a caller-supplied `scope_key`; it does not itself prove how the key was created or validated. | Trace each caller to the source Scope and validation path. Caller-provided string alone is insufficient historical proof. |
| Registry creation / Owner writes — `src/group_foundation/registry_service.py`, `application.py` | `registry.create.{resource_type}`, `registry.owner_write.{resource_type}` | Helper receives a scope key from the caller. Existing bounded values include group, company, business, legal_entity, department, employee, role, assignment, principal_identity and reporting_relationship. | Dynamic values enumerated in existing inventory; scope provenance and exact Owner-write caller path must be attached per resource/action. |
| Catalog approval — `src/group_operating_systems/catalog/approval_application.py` | `catalog.approval.case.created`, `catalog.approval.case.read`, `catalog.approval.events.read`, `catalog.approval.{event}` | Serializes a composite Group/Company/Business key from a structured Scope; create/read/events/state-transition are distinct audited operations. | Composite producer-specific encoding; no generic parser. Read actions are not automatically witness-required merely because logged. |
| Venture task binding — `src/group_operating_systems/strategy/venture_task_binding_application.py` | `venture.task_binding.proposed`, `reviewed`, `read`, `list` | Composite Group/Company/Business key from the plan/proposal Scope; read/list have separate resource types and call sites. | Separate actions/outcomes; exact source Scope and historical resolver version required. Read/list events do not imply restriction of permitted Group collaboration. |
| Company Factory / workforce preparation — `company_provisioning.py`, `company_factory_fit_service.py`, `company_factory_owner_decision.py`, `company_factory_workforce_preparation.py` | Provision, workforce-fit assessment, Owner decision creation and workforce-preparation creation | Uses Group/Company/Business structured scope in the service inputs; exact serialization and validation differ by service and must be traced individually. | Do not infer one shared policy class from common product area. No Foundation witness inclusion approved. |
| TIA application audit — `src/tia/application.py` | Fixed actions include request/counterparty/evidence/website/discovery/verification/RFQ/offer/analysis/risk/report lifecycle, including `tia.rfq.dispatch` | Shared helper writes `business:{business_id}`; actor is the application principal's employee ID at inspected call sites. Presence of `dispatch` action is not proof of external delivery. | Business-scoped TIA source family; each exact action/outcome needs schedule decision. Do not treat audit event as delivery receipt. |
| TIA ToolAuditSink — `src/tia/agents/audit_sink.py` | `tia.tool.invoke` | Chooses Business/Company/Group scope from selected structured Scope. Actor-role versus employee identity mapping remains an Architecture/Security issue. | Separate source family; actor binding unresolved. No automatic transfer from Group Tool witness coverage. |
| TIA reconciliation/provider usage outboxes — `src/tia/agents/reconciliation_outbox.py` | `tia.provider_reconciliation.{action}`, provider usage settled/reservation/release events | Constructs Business scope from outbox `business_id`; preserves source outbox identity in event ID/reason metadata under current relay behavior. | Existing source-outbox append/confirm semantics are not witness proof. Exact producer/action and allowed metadata still require schedule approval. |
| TIA model usage outbox — `src/tia/agents/model_usage_audit.py` | `tia.model_usage.{event_type}` for reservation/invocation lifecycle | Constructs Business scope from the outbox item; actor identity is derived by relay; reason is payload-minimized by a dedicated builder. | Keep outbox delivery and witness coverage distinct. Actor/reason treatment follows D05/D04 allowlist decision; no action approved automatically. |

## 4. Cross-cutting findings

1. **Scope is heterogeneous.** Observed values include organizational scopes (`group:`, `company:`, `business:`), composite scope serialization, employee references, identity-domain labels and evidence resource references. They cannot be normalized by string parsing.
2. **A single source file can contain multiple scope classes.** Workforce identity lifecycle, for example, emits both employee-reference and Business-scoped events. D05 scheduling must be action/call-site-specific, not file-family-only.
3. **Dynamic actions need source enumeration.** Authorization denial actions reuse caller permission names; governance and registry helpers accept dynamic strings; approval/catalogue lifecycle actions are assembled from enum/state values. No wildcard is approved.
4. **Read events are not access policy.** Catalog and venture read/list events are audit observations. They do not authorize blocking Group-wide commercial knowledge sharing or adding approval prompts to ordinary internal reads.
5. **Outbox acknowledgement is not independent witnessing.** TIA relays' append-or-confirm behavior narrows duplicate delivery risk but does not create a witness receipt or complete-history proof.
6. **Secret access remains a separate model.** `SecretAccessAuditEvent` / `SecretAuditPort` are not Foundation `AuditEvent`; they require separate policy and evidence-path treatment.
7. **Unknown stays unknown.** If exact source/version, structured scope, validation lineage or historical facts cannot be established, mark UNKNOWN / NOT_PROVABLE; do not reconstruct history from today's mutable registry.

## 5. Required next decision artifact — D05 exact producer/action schedule

For each candidate row, D05 should decide one of: **WITNESS_REQUIRED**, **FOUNDATION_ONLY / NOT_WITNESS_REQUIRED**, **EXCLUDED_WITH_REASON**, or **UNKNOWN / NOT_PROVABLE**. The schedule must include:

- producer family, exact source file and concrete call site;
- exact action and resource type, including finite values for dynamic templates;
- source-of-record and whether a source outbox exists;
- allowed outcomes and whether denial/failure/unknown are covered;
- scope semantics, producer validation path, mapping authority/version and historical resolvability;
- only the metadata fields justified under the existing D05/D04 allowlist;
- witness/recovery obligation and acknowledgement boundary;
- policy reason for inclusion or exclusion.

No default-to-witness, wildcard action, inferred adjacent class or transfer from EC-07 is permitted.

## 6. Non-authorization and state

This inventory authorizes no new audit collection, witness append, resolver/parser, mapping store, schema/API, permissions, provider, credentials, key/trust root, retention/export, replay/restore, deployment or production action. It does not close GAP-06, GAP-07, W1 or issue #521.

W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN. PR #1067 remains Draft pending review and Owner-reserved decisions.

