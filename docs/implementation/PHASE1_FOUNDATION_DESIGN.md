# Phase 1 — Holding Foundation Design

**Status:** Design baseline under incremental implementation. Decision/Policy Registry and audit timestamp/correlation support are implemented in the Phase 1 work branch; full Phase 1 acceptance remains pending.  
**Depends on:** Phase 0 gate acceptance.

## 1. Required Foundation Capabilities

1. Group / Company / Business Registry.
2. Organizational Structure and Authority.
3. Identity, Access and Tenant/Business Isolation.
4. Decision, Policy and Audit baseline.

## 2. Registry Concepts

The registry must keep the following concepts separate:

| Concept | Meaning | Key Controls |
|---|---|---|
| Group | Digital group-level organizational framework | Stable Group ID; no implied legal registration |
| Company | Organizational company record, which may represent a planned or actual company | Legal status is explicit and evidence-based |
| Business | Operating activity within the group | Stable Business ID; independent operational scope |
| Legal Entity | Legally registered person/entity | Exists only with verified legal evidence |
| Department | Central organizational unit | Nine approved departments remain distinct |
| Employee | Human or virtual workforce identity | Stable Employee ID and lifecycle |
| Job / Role | Position or functional responsibility | Separate from employee identity |
| Assignment | Time-bound responsibility given to an employee/agent | Draft → Assigned → Accepted → In Progress → Pending Review → Pending Approval → Blocked → Completed / Cancelled |
| Permission | Authorized action on a resource and scope | Least privilege; explicit scope |
| Approval Authority | Reserved or delegated approval right | No implicit or silent approval |
| Decision / Policy | Governed instruction or recorded decision | Versioned, attributable and auditable |

## 3. Tenant / Business Scope

- Every business-owned record must carry a Business ID or an explicitly approved group-level scope.
- Company-owned records must carry a Company ID where applicable.
- Access checks must validate both the actor's permission and the target record's scope.
- Shared reference data may be reused only through explicit policy; reuse does not grant access to another business's transactional data.
- Cross-business access is denied by default and granted only through an auditable authorization.
- Records must not be reassigned across business scopes without a controlled, audited operation.

## 4. Identity and Access Baseline

- RBAC is the baseline; contextual policy checks may further restrict access.
- Enforce least privilege and separation of duties.
- Distinguish user/agent identity from job, assignment and permission.
- Support temporary access and revocation.
- Reserve owner-only actions and approval boundaries.
- Record sensitive access and authorization outcomes in the audit trail.
- Do not grant permissions merely because an actor has a senior job title.

## 5. Decision / Policy / Audit Baseline

Each decision record should include:
- Decision ID and version.
- Decision type and status.
- Scope (group/company/business).
- Requester, preparer, reviewer and approver as applicable.
- Decision content and rationale.
- Supporting evidence and linked requirements.
- Effective time and expiry/review date where applicable.
- Change history and superseded decision reference.

Audit events should be append-oriented and include actor, action, resource, scope, timestamp, outcome, correlation reference and reason where available. Secret values must never be written to logs.

Decision lifecycle is separate from ApprovalRecord workflow: Draft → Submitted → Under Review → Approved / Rejected / Deferred, with controlled withdrawal and supersession. Final approval/rejection requires Owner authority. A new decision may supersede only an approved decision in the same scope, and its version increments from the superseded record. Policy lifecycle is Draft → Active / Retired, Active → Inactive / Retired, and Inactive → Active / Retired; lifecycle changes require Owner authority. A replacement policy may supersede only a retired policy in the same scope, with an incremented version. Lifecycle changes are captured in append-oriented audit events. New audit events include UTC occurrence time and correlation ID. SQLite migration adds audit metadata to existing databases and backfills timestamps for legacy audit rows. Audit history is queryable by correlation ID, resource type and resource ID, returning a stable chronological operation trace from persisted records.

## 6. Minimum Phase 1 Demonstration

The acceptance demonstration must:
1. Create one test company record and two separate test business records.
2. Create the approved group/department/employee/role/assignment records without adding an unauthorized central role.
3. Demonstrate that an actor assigned to Business A cannot read or modify Business B transactional records by default.
4. Demonstrate that explicit, approved cross-business access is recorded and can be revoked.
5. Demonstrate owner-reserved actions are blocked without explicit Owner approval.
6. Demonstrate audit history for registry, permission and approval changes.
7. Demonstrate that a business activity can exist without a fabricated legal-entity record.
8. Demonstrate one operation-level correlation trace across registry, access and governance events, and verify chronological history and persisted event identity after database reopen.

## 7. Not Yet Decided

- Database engine and hosting provider.
- Authentication provider and exact credential/session mechanism.
- API framework and service deployment topology.
- Whether registry access is initially API-only or includes a mobile-first administration interface.
- Final retention periods and jurisdiction-specific privacy rules.

These remain open and must not be guessed in implementation. This design does not authorize paid services or production deployment.
