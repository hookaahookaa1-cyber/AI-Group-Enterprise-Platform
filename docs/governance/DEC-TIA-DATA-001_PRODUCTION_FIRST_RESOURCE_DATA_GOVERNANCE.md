# Production-First Resource Data Governance & Versioned Record Lifecycle

**Decision ID:** DEC-TIA-DATA-001  
**Status:** APPROVED — Owner direction  
**Approval basis:** Explicit Owner instruction in the TIA project conversation, 6 December 2026  
**Scope:** TIA initially; reusable across AI Group businesses subject to each business's data boundary  
**Related architecture:** AD-003 Unified Data Architecture; AD-005 Unified Security, Identity & Access; AD-009 Workflow; AD-016 Risk & Internal Control; AD-018 Knowledge & Intelligence; AD-036 Data Governance & Quality; AD-038 Document, Content & Records Management; AD-041 Analytics; AD-057 Provenance & Chain of Custody  
**Related implementation contracts:** EC-05 Evidence Registry and D02 Audit/Authorization contract  
**Implementation status:** Approved design requirement; implementation remains subject to the existing W0–W7 sequence and applicable contract/acceptance gates.

---

## 1. Owner decision

AI Group and TIA shall treat business data, evidence, records, offers, supplier information, product information, and other authorized information as **productive resources for the Agents**.

The default design objective is to enable authorized Agents to discover, read, reuse, compare, analyze, enrich, recheck, and update the resources needed to complete their assigned business workflows. Data governance must protect integrity, provenance, history, company boundaries, and consequential actions without creating unnecessary access friction or repeated permission requests.

The system shall therefore follow:

**Production-First Resource Access + Versioned Records + Traceable Changes + Verified Replacement + Controlled Destruction.**

This decision rejects uploader-identity restrictions as a general rule for ordinary business reuse. The fact that an Agent originally created or uploaded a record does not make that Agent its exclusive user or owner.

## 2. Core principles

1. **Resources are reusable:** An authorized Agent may use relevant records created by another Agent within the same authorized business scope and workflow.
2. **Task and business scope govern access:** Authorization is based on the Agent's authenticated identity, assigned capability/task, business scope, and applicable policy—not merely the uploader or creator identity.
3. **Read and analytical reuse are the low-friction default:** Reading, comparing, deriving, rechecking, and using existing information in an authorized workflow should not require a new approval merely because another Agent collected it.
4. **Changes are traceable:** Every accepted change must identify the actor, time, target record, operation, reason, source/evidence, and before/after values or a secure reference to the change payload.
5. **History is preserved:** Ordinary updates must not silently overwrite or erase the prior business state.
6. **Replacement is explicit and verified:** A replacement record must be linked to the record it replaces and pass the applicable validation before it becomes the current accepted record.
7. **Destructive actions are exceptional:** Permanent deletion or destruction is denied by default and governed separately from ordinary invalidation, supersession, or archival.
8. **Company isolation remains mandatory:** Production-first access never permits one business to access another business's restricted records. Explicitly approved shared/reference data remains governed by its sharing policy.
9. **Business actions remain separately authorized:** Permission to read or use a resource does not grant permission to contact an external party, send a binding offer, accept terms, spend money, alter an approved commitment, or perform another reserved action.

## 3. Resource access model

### 3.1 Default permitted use

Within the Agent's authenticated business scope and assigned task/capability, the system should permit, without per-record approval where no specific risk requires it:

- Read and retrieve relevant records and evidence.
- Reuse records collected or uploaded by another authorized Agent.
- Search, compare, correlate, classify, summarize, and analyze records.
- Recheck company, supplier, buyer, product, source, offer, and order information.
- Create derived records, observations, findings, and new versions.
- Mark information as stale, unverified, disputed, invalid, or superseded with a reason and supporting provenance.
- Initiate internal workflow steps that do not themselves cross a separately controlled external-action boundary.

### 3.2 Authorization is not uploader ownership

The uploader/creator is provenance metadata, not an exclusive access-control principal. The system shall not deny an otherwise authorized Agent solely because a different Agent uploaded or created the record.

The authorization decision must still enforce:
- authenticated Agent/workload identity;
- business/company scope;
- task/capability authorization;
- record classification and any justified sensitivity restrictions;
- applicable workflow and action policy.

No broad cross-company access is implied.

### 3.3 Separate data access from business action authorization

The system must distinguish:
- **Resource access:** read, reuse, analyze, recheck, and create/update a version.
- **Business action:** contact supplier/customer, issue RFQ, send an offer, confirm terms, place/accept an order, incur cost, or make a binding commitment.

An Agent may be allowed to recheck an existing supplier or quote without being allowed to contact the supplier or request a new quote. A one-hour age interval alone does not automatically require a new supplier quotation; freshness is evaluated by field, source, quote validity, volatility, and business context.

## 4. Versioned change history

Every material record change must create an attributable change event and preserve the prior accepted state. The implementation may use immutable versions, append-only change events, or a combination, provided the observable guarantees below are met.

Each change must capture, as applicable:

- stable Record ID and Business ID;
- new Version ID/sequence and prior Version ID;
- operation type (create, amend, invalidate, supersede, restore, replace, archive);
- authenticated Agent/workload identity and acting role/task;
- event timestamp and recorded timestamp;
- reason/change description;
- previous and new values, or protected references/diffs sufficient to reconstruct them;
- source/evidence references and provenance;
- validation status and validation evidence;
- correlation/operation ID and audit acknowledgement/status.

For commercial facts such as supplier prices, preserve the historical value, currency, unit, quantity basis, applicable Incoterm/terms, source, observed time, and validity period when available. A changed price creates a new version/observation; it does not erase the earlier price.

The system must distinguish at least:
- **Observed/Reported:** collected but not yet sufficiently verified;
- **Verified:** passed the applicable verification policy;
- **Stale:** no longer fresh enough for the relevant decision;
- **Disputed:** conflicting evidence exists;
- **Invalid:** known to be incorrect or unusable;
- **Superseded:** replaced by a newer accepted record/version;
- **Archived:** retained but not current for operational use.

A status change must itself be recorded with actor, time, reason, and supporting evidence.

## 5. Replacement and retirement lifecycle

### 5.1 Normal replacement

A record must not be silently deleted to make room for a replacement. The workflow is:

1. Create a candidate replacement record/version.
2. Link it to the prior record using explicit `replaces` / `replaced_by` relationships.
3. Validate the candidate against the applicable record-type rules.
4. If validation succeeds, mark the candidate as current/accepted and the prior record as superseded, preserving both histories.
5. If validation fails or remains inconclusive, do not promote the candidate to current/verified status. Preserve the previous record and record the failed/pending replacement attempt.

### 5.2 When the prior record is known to be invalid

The system must not keep presenting a known-invalid prior record as valid merely because a replacement has not yet passed validation. Mark the prior record Invalid, explain why, and retain it for traceability. The replacement remains pending/unverified until it passes validation. The workflow must clearly expose that no currently verified replacement exists.

### 5.3 Correction, merge, and duplicate handling

Corrections and duplicate merges must preserve stable identity and lineage. A merge must record all source record IDs and the resulting canonical record. No operation may silently destroy the only trace of a source record or its provenance.

## 6. Deletion and destruction policy

- Ordinary Agents and workflows must not permanently delete business records, evidence, audit events, or their history.
- Normal operational retirement uses status transitions such as Invalid, Superseded, or Archived.
- Permanent destruction is a separate, exceptional operation governed by the approved retention/legal-hold policy, explicit authorization, and auditable evidence.
- A record must not be permanently destroyed while it is the only verified/current replacement for an active business process, while it is referenced by an active decision/commitment, or while a retention/legal hold applies.
- Any approved destruction must preserve a minimal lawful destruction tombstone/receipt where policy permits, without retaining content that the approved deletion requires to be destroyed.
- This decision does not override legal privacy/deletion obligations. Such cases require a controlled policy-based process that preserves only what may lawfully be retained.

## 7. Freshness and recheck behavior

Freshness is field-, source-, and decision-specific; it is not governed by one universal time-to-live.

Rechecks should reuse prior records and evidence, recording what was checked, when, by which Agent, against which source, and what changed. A recheck does not automatically create a new supplier-contact requirement.

The workflow should distinguish:
1. Company identity, existence, status, and risk signals.
2. Product identity and specification match.
3. Offer price, quantity, currency, validity, and commercial terms.
4. Stock, production capacity, and lead time.
5. Order/consumer approval state and whether material changes invalidate or stale that approval.

If a material commercial term changes, the system must flag the affected prior approval as potentially stale and route it for the appropriate renewed decision. It must not silently rewrite the approved snapshot or assume that an earlier approval automatically applies to materially changed terms.

## 8. Audit and integrity requirements

The implementation must provide:
- stable operation/change IDs and idempotent handling;
- durable acknowledgement of accepted change/audit writes;
- explicit UNKNOWN/incomplete status when durable recording or terminal proof cannot be established;
- no false success when audit/history publication fails;
- no blind retry after an ambiguous mutation;
- reconstructable record lineage and version history;
- detection of missing, conflicting, or orphaned resource references;
- company-scope enforcement at service/API boundaries, not only UI;
- appropriate protection for sensitive values and secrets in audit payloads.

Audit failure must not silently convert a denied operation into an allowed one, and must not falsely report a change as durably recorded. Exact failure behavior must follow the accepted D02 contract.

## 9. Non-goals and boundaries

This decision does not:
- authorize unrestricted access across companies;
- remove authentication, task authorization, or justified sensitivity controls;
- authorize Agents to make binding commercial/legal/financial commitments;
- authorize external communications or paid provider activation by itself;
- require a human approval for every ordinary data read, analysis, recheck, or versioned update;
- mandate a specific database, event store, object store, or vendor;
- authorize implementation that bypasses EC-05/D02 contract reconciliation or existing W0–W7 gates.

## 10. Required implementation outcomes and acceptance criteria

The design is considered correctly implemented only when tests and evidence demonstrate:

1. An authorized Agent can read/reuse a relevant record created by another Agent in the same business scope without uploader-based denial.
2. An Agent cannot use this rule to cross into another business's restricted data.
3. A recheck can reuse existing evidence and produce a new timestamped result without automatically contacting the supplier.
4. A material update creates a new version/change history and preserves the prior state.
5. The history identifies who/which Agent changed what, when, why, and based on which source.
6. A candidate replacement cannot become current/verified before required validation succeeds.
7. Failed replacement validation preserves the previous record and clearly reports the current validity state.
8. Known-invalid data is not presented as valid merely because replacement is pending.
9. Ordinary Agents cannot permanently delete records or audit history.
10. Supersession, invalidation, archive, correction, and restoration remain traceable.
11. Changes are idempotent and have durable audit/change acknowledgements; ambiguous outcomes are represented as UNKNOWN rather than guessed.
12. External actions and reserved commitments remain separately authorized.
13. All behavior is enforced at backend/service boundaries and covered by positive, negative, cross-scope, failure-injection, and regression tests.

## 11. Impact on existing architecture and delivery

This decision elaborates existing AD-003, AD-005, AD-036, and AD-038 principles; it does not create a new architecture ID or change the approved architecture count.

EC-05 must be reconciled to support reusable business resources, version/lineage semantics, verified replacement, and non-destructive retirement. D02 must provide the corresponding durable audit/change acknowledgement and ambiguous-outcome behavior. The contract and call-site matrix must be reconciled before runtime changes are made.

Implementation remains inside the existing W0–W7 plan. This decision does not declare EC-05 complete, D02 accepted, W1 exited, W2 unblocked, or production readiness achieved. No live integration, external communication, paid service, deployment, or production cutover is authorized by this document.

---

**Decision recorded:** Approved by Owner direction, 6 December 2026.  
**Execution authority:** Implement incrementally under existing project governance, technical contracts, and acceptance gates.

## 12. Relationship to the Group Intelligence Authority

This decision's company-boundary rule remains controlling for ordinary company Agents: an Agent working for one Company/Business does not gain access to another Company's restricted records merely because the information would be useful.

The later Owner-approved **DEC-GROUP-004** defines one explicit, separate exception: a dedicated, stable, authenticated and auditable central Group Intelligence principal may read the underlying cross-company business records and source evidence required for its assigned Group-wide analytical purpose. This is not an ordinary company Agent and does not weaken company isolation for other principals.

For this central principal:
- access is purpose/task-bound and enforced by the backend/service boundary;
- the authorized service may decrypt required business records inside its approved trust boundary, while keys, credentials and unrelated privileged personal material remain excluded;
- reads, searches, evidence retrieval and derived opportunity creation require attributable audit and explicit UNKNOWN/incomplete handling under the accepted D02 contract;
- the principal may prepare evidence-backed opportunity cases and proposals, but cannot mutate source records, contact external counterparties, dispatch RFQs, issue binding offers, spend money or make commitments without the separate authorization applicable to those actions.

DEC-GROUP-004 does not replace the versioned-record, provenance, verified-replacement, non-destructive-retirement or company-isolation requirements in this decision. Both decisions are implemented together within W0–W7. No runtime access grant is created by this documentation reconciliation.

