# D05-W1-EC03-002 — Catalog Approval & Company Factory Owner-Decision Evidence Extension

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — supplemental EC-03 policy-boundary extension only

## 1. Decision

Extend the existing EC-03 **Approval, Decision & Reserved Authority** policy boundary to include the following source-backed Group Operating Systems approval/decision evidence families:

### Department capability catalog approval workflow
- `catalog.approval.case.created`
- `catalog.approval.case.read`
- `catalog.approval.events.read`
- `catalog.approval.submitted`
- `catalog.approval.reviewed`
- `catalog.approval.ceo_decision`
- `catalog.approval.director_decision`
- `catalog.approval.withdrawn`

### Company Factory Owner-decision preparation artifact
- `company_factory.owner_decision.create`

The class extension includes the distinct approval-case records, case-event records and Owner-decision preparation artifact only as described below. It does not authorize any specific catalog package, task, provisioning action, spending or external commitment.

## 2. Evidence and boundary distinctions

1. The catalog approval application persists a versioned `CatalogApprovalCase` and its separate `catalog_approval_case_events` records. It also appends Foundation AuditEvent records for the corresponding case creation, access and transition actions. Preserve the catalog case/event stream and Foundation audit stream as distinct evidence objects; correlate them where supported, but do not merge or double-count them.
2. Catalog case/event reads (`case.read`, `events.read`) are access evidence, not approval decisions. Preserve the actor, case identity, exact Group/Company/Business scope and read outcome.
3. The `reviewed`, `ceo_decision` and `director_decision` transitions are distinct approval-stage evidence. Preserve the independent reviewer, active CEO, active Department Director, decision outcome, reason, case version and event order. A review or approval does not itself activate a catalog package or create work.
4. `company_factory.owner_decision.create` records creation of an immutable Owner-decision preparation artifact linked to a separate Foundation approval request. It is not the final Foundation approval, not an ApprovalRecord, and not a provisioning event. Preserve the artifact, approval request and eventual ApprovalRecord as distinct but correlatable records.
5. Company Factory provisioning (`company_factory.provision`) and workforce operational preparation/assessment actions are EC-07, not EC-03. Registry creation events remain EC-06. Correlate across classes without merging.
6. General PolicyRecord, permission catalogue and SoD policy lifecycle remain EC-04. Permission grants, authority rules and authorization outcomes remain EC-02. No other catalog registry/read/write action is included without a separate D05 disposition.

## 3. Control objective

Preserve attributable, versioned approval and reserved-decision evidence, including who prepared, independently reviewed, submitted, decided, withdrew or accessed a catalog approval case; preserve exact case/package fingerprint/scope and decision-stage order; preserve the immutable Company Factory Owner-decision preparation artifact and its exact Foundation approval-request linkage. Minimize event metadata and do not copy full catalog payloads, prompt/tool content or unnecessary employee/commercial data into audit records.

## 4. Source-grounded conditions

1. **D02 complete mapping:** enumerate every reachable catalog approval producer and valid/invalid state transition. Preserve exact event values and case versions. Confirm read events separately from approval transitions.
2. **Actor and segregation-of-duties:** prove trusted principal/employee binding; preparer and independent reviewer separation; active CEO and Department Director resolution for exact scope; reject missing or ambiguous authority resolution.
3. **Exact scope and snapshot binding:** preserve Group/Company/Business scope and package fingerprint. Prove stale package snapshot, stale case version and wrong-scope requests fail closed.
4. **Transaction and audit failure:** validate the shared Foundation SQLite connection and transaction boundaries for catalog case writes, catalog case events and Foundation AuditEvent append. Inject Foundation append rejection/lost acknowledgement and prove rollback or UNKNOWN behavior; do not treat catalog event persistence alone as Foundation audit success.
5. **Owner-decision linkage:** prove the Company Factory Owner-decision artifact is bound to the exact preflight, readiness snapshot, blueprint/version, business scope, requester/preparer and Foundation approval request. Distinguish draft creation from final Owner approval.
6. **No activation inference:** approval evidence does not imply package activation, task dispatch, Company Factory workforce provisioning, spending, legal formation or external commitments.
7. **Cross-department review:** D02 technical mapping/fault tests; D01 operational handling; D04 records/provenance advice; Architecture/Security trust-boundary review; AD-040 independent assurance by independently appointed reviewer.

## 5. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/group_operating_systems/catalog/approval_application.py`: case creation, submit/review/CEO/director/withdraw transitions, case/event reads, Foundation AuditEvent append and version/snapshot checks.
- `src/group_operating_systems/catalog/approval_policy.py`: pure approval transition rules and role-specific decision functions.
- `src/group_operating_systems/strategy/company_factory_owner_decision.py`: `company_factory.owner_decision.create` and linked Foundation approval request.
- `tests/test_catalog_approval_application.py`, `tests/test_catalog_approval_application_service.py`, `tests/test_catalog_approval_policy.py`, `tests/test_strategy_company_factory_owner_decision.py`: case persistence, versioning, transition rules, authority and Owner-decision linkage tests.

This is a bounded source review, not complete repository census, legal opinion, technical acceptance or independent assurance. Test existence does not prove every audit-append failure mode or production durability.

## 6. Not approved

No individual catalog package approval, permission grant, role assignment, task dispatch, Company Factory provisioning, workforce provisioning, spending, legal formation, external commitment, schema/API/event envelope, witness bridge, provider, retention, legal hold/deletion, replay/restore, deployment, production activation or phase acceptance is approved. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required. W1/#521 and Phase 6 remain open.
