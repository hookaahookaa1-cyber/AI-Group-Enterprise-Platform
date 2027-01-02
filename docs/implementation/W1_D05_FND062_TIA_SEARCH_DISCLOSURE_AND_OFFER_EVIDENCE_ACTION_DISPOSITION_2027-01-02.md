# D05-W1-FND062-008 — Exact TIA Search Disclosure and Offer Evidence-Mapping Actions

**Decision date:** 2 January 2027  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Authority:** Owner-delegated D05 decision-surrogate under DEC-AUTH-001/002, DEC-AUTH-004/005 and DEC-W1-001  
**Event class:** W1-EC-08 TIA Commercial Process & Tool Activity  
**Related:** D05-W1-EC08-001; D05-W1-FND062-001 through -007; TIA Application Audit Callsite Register (2027-01-02); TIA Application Audit D02 Callsite Reconciliation (2027-01-02)

## 1. Decision

Classify only the following five exact Foundation `AuditEvent.action` values under W1-EC-08 with **FOUNDATION_ONLY** disposition:

| Exact action | Exact resource type | Canonical producer | Existing authorization permission |
|---|---|---|---|
| `tia.research.search_disclosure.prepare` | `search_disclosure_approval` | `TIAApplication._prepare_research_desk_search_disclosure_for_provider_as` | `tia.discovery.run` |
| `tia.offer.evidence.map` | `offer_fact_evidence_link` | `TIAApplication.record_offer_fact_evidence_link_as` | `tia.analysis.run` |
| `tia.offer.evidence_mappings.read` | `supplier_offer` | `TIAApplication.list_offer_evidence_mappings_as` | `tia.offer.read` |
| `tia.offer.evidence.coverage.read` | `supplier_offer` | `TIAApplication.validate_offer_evidence_coverage_as` | `tia.analysis.run` |
| `tia.analysis.input.evidence.map` | `analysis_input_evidence_link` | `TIAApplication.record_analysis_input_evidence_link_as` | `tia.analysis.run` |

This decision closes only these five exact audit action/resource/producer combinations. It does not approve a wildcard `tia.*`, `tia.evidence.*`, `tia.offer.*` or any future helper action. The authorization permission is a separate control from the audit action. No permission definition, activation, role mapping, employee entitlement or grant is created by this decision.

## 2. Operation semantics and exact event identity

### 2.1 Search disclosure preparation

`tia.research.search_disclosure.prepare` records TIA's preparation of one exact provider-bound SearchDisclosureApprovalCase for a current TradeRequest version, provider ID/version and service ID. The operation validates the query plan/payload digest, Business scope, task, source-lineage references and idempotency binding, and creates or reuses the linked Foundation approval request/evidence.

The action is emitted after the Foundation disclosure workflow's create-and-submit operation. It does **not** mean that a provider reservation or invocation occurred, that the query was externally disclosed, or that any search result was received. The linked Foundation ApprovalRequest/ApprovalRecord remains EC-03; its evidence record remains governed by the applicable Foundation evidence/records boundary. This EC-08 event records the TIA commercial research workflow preparation only.

- `resource_id`: exact `approval_request_id`.
- `actor_id`: authenticated Foundation employee ID returned by the existing TIA Business authorization.
- `scope_key`: exact `business:{business_id}`.
- `outcome`: existing helper emits `completed` after the preparation workflow returns.
- Existing authorization: `tia.discovery.run`; no new permission.

### 2.2 Offer fact/evidence mapping

`tia.offer.evidence.map` records creation of one TIA-owned relationship between an exact Offer fact and an existing Business-scoped TIA EvidenceItem. It is a commercial analysis/provenance mapping, not creation of an Evidence Registry record, a source-provider confirmation, or proof that the mapped evidence establishes the claim.

- `resource_id`: returned `OfferFactEvidenceLink.link_id`.
- `actor_id`: authenticated Foundation employee ID from `tia.analysis.run` authorization.
- `scope_key`: exact Business scope from the persisted link.
- `outcome`: `completed` after validation and mapping persistence.
- Existing authorization: `tia.analysis.run`; no new permission.

### 2.3 Offer evidence mapping read

`tia.offer.evidence_mappings.read` records reading one exact Offer version and its Offer-fact and analysis-input evidence mapping collections, after validating the exact TradeRequest/Offer relationship and scope.

- `resource_id`: exact `offer_id`.
- `actor_id`: authenticated Foundation employee ID from `tia.offer.read` authorization.
- `scope_key`: exact Business scope.
- `outcome`: `completed` after the read and scope checks.
- Existing authorization: `tia.offer.read`; no new permission.

### 2.4 Offer evidence coverage read

`tia.offer.evidence.coverage.read` records the exact current Offer version's fact/evidence coverage validation. The operation reads the Offer, mapping records and referenced EvidenceItems, then validates the coverage before returning mapping records.

- `resource_id`: exact `offer_id`.
- `actor_id`: authenticated Foundation employee ID from `tia.analysis.run` authorization.
- `scope_key`: exact Business scope.
- `outcome`: `completed` after validation.
- Existing authorization: `tia.analysis.run`; no new permission.

### 2.5 Analysis-input evidence mapping

`tia.analysis.input.evidence.map` records creation of one TIA-owned evidence-provenance mapping for a non-Offer calculation input. Offer scalar facts remain governed by the separate OfferFactEvidenceLink path.

- `resource_id`: returned `AnalysisInputEvidenceLink.link_id`.
- `actor_id`: authenticated Foundation employee ID from `tia.analysis.run` authorization.
- `scope_key`: exact Business scope from the persisted link.
- `outcome`: `completed` after validation and mapping persistence.
- Existing authorization: `tia.analysis.run`; no new permission.

## 3. Cross-class boundaries

1. The five events are TIA commercial/research workflow activity under EC-08. They are not Foundation Evidence Registry create/integrity/metadata/history actions under EC-05.
2. Existing TIA EvidenceItems remain separate source/evidence records. A mapping event does not upgrade evidence classification, prove source authenticity, certify a supplier, confirm stock/availability, validate regulatory compliance or create a binding offer.
3. The Search Disclosure ApprovalRequest and its ApprovalRecord remain EC-03 approval/authority evidence. The EC-08 preparation event is not the approval decision, a provider invocation, or a disclosure receipt.
4. Provider reservations, invocation and usage settlement remain Group-owned EC-09 controls. The new actions do not authorize or activate any provider.
5. No outbound supplier/buyer communication, RFQ dispatch/delivery, offer acceptance, contracting, spend or external commitment is included.
6. No evidence bytes, full source documents, query payloads, offer content, supplier commercial details, credentials, secrets, prompts or raw provider responses are to be copied into these Foundation audit events.

## 4. D02, D01 and D04 conditions

- **D02 — producer/append contract:** `TIAApplication._audit` currently creates a fresh random event ID for each call and invokes legacy `append_audit` without a typed receipt, exact event read-back or UNKNOWN reconciliation. This decision does not accept that technical contract or prove durable audit conformance.
- **Search disclosure ordering:** the Foundation disclosure workflow's create/submit or exact replay resolution occurs before the separate transaction that emits `tia.research.search_disclosure.prepare`. If the later append fails, the approval/evidence workflow may already have completed. The method also emits a new helper event on exact replay. D02/D01 must define whether this represents a new preparation attempt, stable semantic event identity, retry and append-ambiguity handling; do not blindly retry with a new ID.
- **Mapping write ordering:** the two mapping-write methods require explicit shared-connection checks for their Offer, Evidence and mapping repositories, then persist and append within the Foundation transaction. This is useful source evidence but does not replace typed append acknowledgement, exact read-back, restart recovery or deployed composition proof.
- **Read ordering:** mapping and coverage reads append before returning results. An append failure withholds the result from the caller, but it occurs after underlying records were accessed. D02 must retain read-after-access and append-then-error/lost-ack cases.
- **D01:** preserve operation result, audit append result and any external effect as separate states. UNKNOWN remains visible; no automatic retry may duplicate a disclosure preparation or other side effect.
- **D04:** keep audit events to actor, exact action, resource type/ID, Business scope and outcome. Detailed mapping values, source/evidence content and commercial data remain in their authorized TIA records, not duplicated in Foundation audit metadata.

## 5. Explicit non-authorization

This disposition does not create/activate/grant any permission, add a role mapping, approve external provider selection/activation, reserve or spend provider credits, invoke a provider, transfer data to a model, retrieve new sources, send supplier/buyer communications, dispatch RFQs, accept offers, sign contracts, commit funds, change retention/classification/legal-hold/export rules, apply migrations, deploy or activate production.

It does not close D02, D01, D04, Architecture/Security, W0/W1, Group W7, DB2-L/#1358 or TIA Production/#455. The production-first product direction remains intact; these are internal audit-class boundaries, not a reason to suppress otherwise authorized discovery or useful leads.

## 6. Evidence reviewed

- `src/tia/application.py` current main blob `8ba6b7cf944eb76c8828bfbd02680922b8b12286`, including the five exact producers and `_authorize`/`_audit`.
- `docs/implementation/W1_D05_EC08_TIA_COMMERCIAL_PROCESS_TOOL_ACTIVITY_DECISION.md`.
- `docs/implementation/W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md`.
- `docs/implementation/TIA_APPLICATION_AUDIT_CALLSITE_REGISTER_2027-01-02.md`.
- `docs/implementation/TIA_APPLICATION_AUDIT_D02_CALLSITE_RECONCILIATION_2027-01-02.md`.
- `docs/implementation/D04_W1_EC08_TIA_COMMERCIAL_APPLICATION_AUDIT_PROVENANCE_PROPOSAL_2026-12-09.md`.

**Disposition:** APPROVE-WITH-CONDITIONS for these five exact TIA application audit actions under EC-08 FOUNDATION_ONLY. No wildcard, permission grant, technical conformance, production activation or external commercial action is approved.
