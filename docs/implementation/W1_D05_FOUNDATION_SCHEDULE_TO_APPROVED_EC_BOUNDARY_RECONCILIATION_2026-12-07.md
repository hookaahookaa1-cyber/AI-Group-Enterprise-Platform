# W1 D05 Foundation Schedule Reconciliation to Approved Event-Class Boundaries

**Date:** 2026-12-07  
**Status:** INTERNAL RECONCILIATION / CORRECTIVE ADDENDUM; NO NEW POLICY APPROVAL  
**Baseline:** `main` at `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** `W1_D05_FOUNDATION_PRODUCER_ACTION_COVERAGE_SCHEDULE_PROPOSAL_2026-12-07.md`; `W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`; D05-W1-EC01-001 through D05-W1-EC12-001; GAP-06/GAP-07; PR #1067

## 1. Why this reconciliation is required

The v0.1 producer/action schedule proposal was drafted from the source inventory, but it did not sufficiently reconcile the exact action boundaries already approved by D05 in EC-01 through EC-12. In particular, it sometimes treated an event's lack of a Group/Company/Business scope key as if it were outside an event class, and it sometimes treated read actions as excluded even where an approved D05 class explicitly includes them as evidence.

This addendum corrects that distinction.

**Three different questions must remain separate:**

1. **D05 policy-class membership:** which exact action/source families belong to EC-01…EC-12 under the recorded D05 decisions.
2. **D02 source/scope mapping feasibility:** whether the exact producer, identity, scope and historical lineage can be technically mapped without inference.
3. **Independent witness/bridge coverage:** whether a separately approved architecture and technical contract requires a witness, receipt or complete-history proof for that exact event.

An approved policy class does **not** automatically approve a Foundation-to-witness bridge, witness-required disposition, schema, resolver, provider or production operation. Conversely, a source event lacking an organizational scope tuple is not thereby excluded from its approved policy class.

## 2. Corrected class-to-action schedule

The following is the controlling class-boundary reconciliation for future revisions of the v0.1 schedule. Exact scope and technical mapping remain subject to the class decision's stated conditions.

| D05 class | Exact source/action boundary already recorded | Correction to v0.1 proposal |
|---|---|---|
| **EC-01 Identity, Authentication & Session** | Workforce/workload authentication outcomes, identity-session lifecycle/inventory, external identity binding/state, workforce principal identity lifecycle. `access.revoke.identity_lifecycle` remains EC-02. | Authentication/session events remain EC-01 even when their scope key is `employee:{id}` or identity-domain scoped. Lack of Group/Company/Business scope is a mapping issue, not class exclusion. |
| **EC-02 Access, Permission & Authority Changes** | `access.grant`, `access.revoke`, `permission.grant`, `permission.revoke`, `role_permission.grant`, `role_permission.revoke`, `authority_rule.create`, `authority_rule.transition`, plus allow/deny/target-not-found authorization evaluations from `AccessController.require` and `require_scope`; also `access.revoke.identity_lifecycle`. | Keep authorization evaluations in EC-02 as explicitly approved. Do not collapse them into underlying business-operation events. `permission_catalog.*` is EC-04, not EC-02. Exact producer/outcome mapping and append-failure conditions in D05-W1-EC02-001 remain binding. |
| **EC-03 Approval, Decision & Reserved Authority** | Approval request lifecycle and approved `approval.record`; `decision.create/transition`; provider-usage-overrun approval artifacts; catalog approval case creation/read/event-read/submitted/reviewed/CEO/director decision/withdrawal; `company_factory.owner_decision.create`. | Catalog case/event reads are explicitly included as access evidence, not approval decisions. They must not be labelled excluded from EC-03. `company_factory.owner_decision.create` is EC-03; provisioning/workforce preparation remains EC-07. |
| **EC-04 Policy, Governance & Control Configuration** | `policy.create/transition`, `permission_catalog.create/transition`, `foundation.sod_policy.create_draft/approve`. | Permission catalogue and SoD actions belong here. Catalog approval cases remain EC-03. Grants, role mappings and authority rules remain EC-02. |
| **EC-05 Evidence, Records & Audit-History Access** | `evidence.register`, `evidence.integrity_check`, `evidence.metadata_read`, `evidence.integrity_verify`, `audit_history.read`. | These actions remain EC-05 even though the observed evidence scope key may be a resource reference such as `{resource_type}:{resource_id}`. Do not classify them as outside D05 coverage solely because that key is not an organizational scope tuple. |
| **EC-06 Registry Record Creation & Owner-Authorized Structural Writes** | Bounded `registry.create.{resource_type}` and `registry.owner_write.{resource_type}` actions for the resource types enumerated by D05-W1-EC06-001. `principal_identity` creation is EC-01; assignment is deferred; external identity binding/state is EC-01. | Do not infer a blanket ten-resource-type EC-06 approval from helper capabilities. Follow the exact bounded resource list in D05-W1-EC06-001 and preserve the explicit exclusions/deferments. |
| **EC-07 Workflow, Task & Operational Output** | `venture.task_binding.proposed/reviewed/read/list`; exact five Task Output actions (`output.submit`, `output.submit.replay`, `output.review_queue.read`, `output.review.accepted`, `output.review.rejected`); `company_factory.provision`, `company_factory.workforce_fit.assess`, `company_factory.workforce_preparation.create`. | The class decision includes the bounded Company Factory operational actions. Do not misassign them as unknown merely because their producer scopes differ. Keep catalog approval and Owner-decision preparation in EC-03. |
| **EC-08 TIA Commercial Process & Tool Activity** | Exact list in D05-W1-EC08-001: request/counterparty create/read; evidence add and website-inspection evidence; discovery, website inspection, verification; RFQ create/read/submit-for-approval; offer receive/read; analysis, risk review, report; `tia.tool.invoke`. | No blanket `tia.*`. `tia.rfq.dispatch` is an EC-03 approval-request action identifier, not an outbound dispatch event. Evidence registry actions remain EC-05. |
| **EC-09 Provider, Model & Usage Accounting** | Exact list in D05-W1-EC09-001: reconciliation `settle_confirmed_result`, `release_confirmed_not_executed`, `owner_approved_usage_overrun`; provider usage `reservation_recorded`, `settled`, `released_before_invocation`; model usage `reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain`. | Replace generic `tia.provider_reconciliation.{action}` and `tia.model_usage.*` claims with this exact list. Injected protocol sink calls are not Foundation actions absent a concrete producer/adapter. |
| **EC-10 Group Tool Execution & Witness Proof** | Group Tool PreparedGroupToolAuditEvent execution outcomes, witness intents/receipts, chain-anchor and witness-history proof records. | Remains a distinct source model/stream; no coverage transfer to Foundation AuditEvent. |
| **EC-11 Recovery, Reconciliation & Evidence-Completeness Proof** | Group Tool recovery records/manifests/pages/write receipts/checkpoints and reconciliation states. | Remains Group Tool-only under the current decision. Foundation and Secret recovery coverage remain UNKNOWN / NOT_PROVABLE. |
| **EC-12 Secret Access & Credential Material Lifecycle Audit** | Separate SecretAccessAuditEvent / SecretAuditPort, including its D05-defined TIA-local, Foundation authorization and SecretAccessService source boundaries. | Remains a separate model and evidence path; do not silently merge into Foundation AuditEvent or Group Tool streams. |

## 3. Specific corrections to v0.1

1. **FND-12 evidence actions:** replace “excluded from this organizational-scope witness schedule” with “EC-05 class member; organizational-scope resolver not applicable to its resource-reference key; source-specific evidence mapping remains required.” Do not imply excluded from D05 policy coverage.
2. **FND-16 catalog approval reads:** replace “PROPOSED EXCLUDED_WITH_REASON for read/events.read” with “EC-03 class member as access evidence under D05-W1-EC03-002.” This does not, by itself, require independent witness coverage.
3. **FND-18 Company Factory:** split the actions. `company_factory.owner_decision.create` is EC-03; `company_factory.provision`, `company_factory.workforce_fit.assess`, and `company_factory.workforce_preparation.create` are bounded EC-07 actions. Do not leave the approved EC-07 actions collectively UNKNOWN due to producer-scope complexity.
4. **FND-02/FND-03 authorization evaluations:** preserve EC-02 class membership, including allowed, denied and target-not-found outcomes. Do not invent a wildcard permission list or infer witness coverage; D02 must enumerate exact call sites, permission identifiers and outcomes under EC-02's conditions.
5. **TIA-03/TIA-04:** replace action templates with the exact EC-09 action values above. Keep protocol-only injected audit calls unclassified unless an actual Foundation producer is evidenced.
6. **Registry resources:** constrain EC-06 to the exact D05-W1-EC06-001 list and exclusions. Helper acceptance of a resource type is not itself D05 policy approval.
7. **Scope heterogeneity:** employee, identity-domain and evidence-resource keys remain opaque source references. The resolver contract must not force every class into a Group/Company/Business tuple. For classes whose policy boundary includes these records, use the class-specific identity/resource binding and only resolve organizational scope where the source contract actually supplies it.

## 4. Witness eligibility and productivity

D05 class membership records what evidence is governed. It does not determine that every event must synchronously call a witness or block business activity.

- Do not infer mandatory witness from class membership.
- Do not infer exclusion from class membership based on absence of an organizational scope key.
- Do not make ordinary Group-wide internal reads/research/comparison/analysis depend on a witness service or per-record approval.
- If a later, separately approved control requires a witness for a material authority change, reserved decision, secret operation or financial settlement, enforce it at that operation's own commit/acknowledgement boundary.
- Keep routine collaboration and commercial work available while preserving accurate UNKNOWN/NOT_PROVABLE evidence status for any incomplete witness/recovery history.

This is the required separation between D05 policy and D02/Architecture/Security implementation design.

## 5. Authority and state

This reconciliation follows the existing D05-W1-EC01-001 through D05-W1-EC12-001 decisions and their exact boundaries. It does not revise those decisions or approve any new class/action, event schema, Foundation-to-witness bridge, resolver, mapping authority, permissions, retention, provider, credentials, keys, replay/restore, deployment or production operation.

The v0.1 schedule remains a proposal and must be revised against this reconciliation before it is used as a D05 review artifact. GAP-06/GAP-07 remain OPEN; W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.


## 6. Current-main revalidation note — 2026-12-08

Revalidated at main `2d406c78032d767da5d4e6457fb3d0b23a384996`. The D05 policy-class decisions remain the authority for class membership; this reconciliation remains an editorial/source-boundary correction, not a new policy approval. The exact producer/action schedule is still incomplete and the v0.1 schedule proposal remains not approved. PR #1073's denial-preservation fix changes the evidence for selected EC-02 failure paths but does not expand the EC-02 class or imply witness coverage.
