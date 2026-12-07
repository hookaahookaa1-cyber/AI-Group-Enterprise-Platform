# AD-047 — Unified Enterprise Travel, Mobility, Business Visits & Field Operations Management Architecture

**Scope:** Group / Business  
**Status:** Owner-approved canonical specification (2026-12-07). Execution, spending, booking and external commitments remain subject to applicable delegated authority and controls.  
**Catalogue dependencies:** AD-046, AD-048.

## 1. Purpose and scope

Establish a reusable framework to plan, authorize, coordinate, record and review business travel, mobility, business visits and field operations across the Group and its Companies. The architecture provides traceability from business purpose and request through approvals, arrangements, costs, visit outcomes and follow-up actions.

Applicability is determined by each Company's actual operating model. This architecture does not assume that every Company has employees, offices, fleet, travel volume or field operations.

## 2. Architecture principles

1. Every request records business purpose, destination or field location, participants, intended outcomes, expected duration and sponsoring Company/Business.
2. Travel, mobility, business visit and field-operation records are distinguishable but may share one coordinated itinerary or work item.
3. Approval authority follows current delegation, budget and applicable policy; this architecture creates no new approval limits.
4. Booking, purchase, payment, contract, visa, regulated activity and external commitment remain separate controlled actions.
5. A visit plan is not proof that a visit occurred; attendance, evidence, observations and outcomes are recorded separately.
6. Visit findings distinguish direct observation, statements by a host, documentary evidence, third-party verification and analyst inference.
7. Supplier, factory, customer, partner and site visits link to the relevant counterparty, opportunity, product, project or business record.
8. Actual costs, estimates, commitments and reimbursements remain distinct and reconcile through existing finance capabilities.
9. Preserve itinerary changes, cancellations, exceptions, approvals, evidence and follow-up history.
10. Safety, security, accessibility, privacy, insurance and jurisdictional requirements are assessed when applicable to the actual trip/activity.
11. No travel provider, booking platform, insurance coverage or paid service is activated by this architecture.
12. Reuse existing identity, task, approval, finance, legal, counterparty, asset and records systems; do not create parallel systems of record.
13. Group visibility is subject to authorized purpose and information classification; sharing does not merge Company budgets, contracts or transaction authority.
14. No assumption of owned fleet, premises, accommodation, travel desk or permanent field workforce.


## 2A. Preserved task-assignment decision

Travel/field tasks may be assigned to the Owner, VP or an eligible external provider under the existing authority model. If both Owner and VP are eligible, the shared task must be published to both dashboards and claimed atomically, preventing duplicate execution. Functional traceability includes D06 Finance & Administration, D01 Operations and D05 Legal & Governance. This preserves the existing task/workforce decision; it does not grant new authority or create a separate task system.

## 3. Functional domains

A. Travel and Mobility Request & Planning.  
B. Business Visits, Delegations & Site Access Coordination.  
C. Itinerary, Logistics & Arrangement Tracking.  
D. Field Operations, Activity & Safety Coordination.  
E. Expense, Commitment & Reconciliation References.  
F. Visit Evidence, Findings & Follow-up.  
G. Travel/Visit Performance, Exceptions & Learning.

## 4. Logical record coverage

Travel Request; Mobility Request; Business Visit; Field Operation; Itinerary; Trip Segment; Participant; Host/Contact; Visit Agenda; Site Access Requirement; Travel Arrangement; Approval Record; Travel Commitment; Expense Reference; Visit Attendance; Observation; Visit Evidence; Visit Finding; Safety/Incident Reference; Follow-up Action; Cancellation/Change; Trip/Visit Review.

These are logical record families, not a mandate for separate tables or services. Reuse AD-003/009/016/017/018/021/029/030/036/038/040/041/046/048 and existing Group Foundation capabilities.

## 5. Lifecycle

Request and business-purpose definition → scope/risk/budget review → applicable approvals → arrangement and itinerary coordination → travel/visit/field activity → evidence and expense capture → findings and follow-up → reconciliation and review.

A lifecycle state does not itself authorize the next controlled action. Approval, booking, payment, external contact and field execution retain their respective authorization checks.

## 6. Governance and responsibility

The sponsoring Company/Business identifies the business need and accountable trip/visit owner. D01 coordinates applicable operational workflows and handoffs; D06 handles finance records and reconciliation; D05 advises on applicable legal obligations and risk; D02 provides authorized system access and audit controls; relevant domain departments contribute visit objectives and evaluate findings. Actual authority remains with the roles defined in the current Organization & Authority Baseline and delegation instruments.

## 7. Integration boundaries

- **AD-046:** facilities, workplace, site and safety coordination.
- **AD-048:** insurance, claims and risk-financing interfaces.
- **AD-021:** counterparties, hosts and external relationships.
- **AD-029:** expenses, budgets, commitments and reconciliation.
- **AD-030:** legal obligations, contracts and jurisdictional review.
- **AD-009/018/038:** tasks, evidence, knowledge and records.

AD-047 coordinates these capabilities; it does not replace them.

## 8. Explicit exclusions and acceptance boundary

No automatic booking, payment, reimbursement, visa/legal determination, insurance binding, external communication, site-access grant or safety clearance is authorized by this document. No travel thresholds, per-diem rates, approval limits, retention periods or jurisdiction-specific rules are invented here; applicable approved policies govern.

This specification records architecture approval only. It is not implementation, test, integration, operational or production acceptance. Such evidence is assessed separately under W0–W7 and applicable governance gates.
