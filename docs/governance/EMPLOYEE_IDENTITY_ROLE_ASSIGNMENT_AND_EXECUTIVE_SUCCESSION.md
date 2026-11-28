# Employee Identity, Role Assignment & Executive Succession

**Status:** Owner-approved governance design; production lifecycle operations are not yet implemented.

## 1. Purpose

Keep the identity and history of each employee/virtual agent stable while allowing the Owner to change names, presentation, departments, job assignments and executive office holders without rebuilding agents or corrupting audit history.

## 2. Three separate records

### 2.1 Employee / principal identity

- Every employee/agent has a stable Employee ID and Foundation principal identity.
- This identity owns the person's work history, task attribution, authenticated actions, audit events, communications and voice profile.
- It is not renamed, reassigned to another employee or transferred during promotion, demotion, suspension or CEO succession.
- Workload credentials and grants remain bound to the exact principal, employee, active workforce state, role assignment, scope and permission. They are never inherited by a successor.

### 2.2 Role definition and assignment

- A role definition (for example, AI Group CEO, Marketing Director or HR Manager) is separate from the employee.
- A role assignment identifies the employee/principal, role, organizational scope, effective interval, status, authorizing Owner decision and any required approval evidence.
- Appointment, removal, suspension and replacement are Owner-controlled actions for executive roles and must be audited.
- A CEO assignment is unique and Group-scoped: at most one active holder at any time.
- A succession operation closes the outgoing assignment and activates the successor assignment atomically. If validation or persistence fails, it must not leave an ambiguous or overlapping CEO state.
- A successor's former assignments are not silently retained or removed. The Owner explicitly decides their disposition and any temporary overlap, subject to separation-of-duties rules.
- CEO authority is effective only with an active assignment and separately governed Foundation role mappings, scoped grants and reserved-approval controls. Role title text alone never grants permissions.

### 2.3 Presentation profile

- Display name, preferred form of address, language, speaking style and synthetic voice catalog key are presentation attributes, separate from identity and authorization.
- A presentation-profile update is versioned and Owner-authorized where it affects official identity or communication.
- The voice profile remains associated with the employee/principal, not with the job title. Promotion to CEO does not replace the employee's voice with the previous CEO's voice.
- A profile change never grants a role or permission. A role change never changes the person's identity or automatically changes their voice.
- No real-person voice cloning or voiceprint authentication is implied.

## 3. CEO succession example

If the Owner appoints Norhan El-Sayed (EMP-006) as CEO instead of Ahmed El-Masry (EMP-001):

1. The Owner approves the succession and determines Norhan's previous HR/Learning assignment disposition.
2. The system ends Ahmed's active CEO assignment and creates Norhan's active CEO assignment in one audited transaction.
3. Ahmed retains EMP-001, his principal, prior CEO history, work records and his own voice profile. His next role/status is determined separately by the Owner.
4. Norhan retains EMP-006, her principal, existing work history and her own voice profile. She does not inherit Ahmed's identity, credentials, call history or voice.
5. CEO capabilities are effective only after the authoritative assignment is active and the relevant Foundation permission mappings/grants/approval rules are valid.
6. The Owner-call policy resolves the current CEO from the active assignment at call time. The former CEO immediately ceases to qualify for CEO-only incoming calls once succession is effective.

Changing Ahmed's display name or voice without changing role assignments is only a presentation update; it does not appoint another CEO.

## 4. Required lifecycle controls

- Owner-only initiation and authorization for appointing/removing the CEO.
- Unique active CEO constraint at Group scope.
- Atomic transfer with concurrency protection and idempotency.
- Effective dates and immutable assignment history; no destructive overwrite.
- Revalidation of employee active/suspended/revoked state and scope.
- Foundation authorization on every protected action; role assignment is necessary but not sufficient.
- Explicit handling of current and former assignments, including conflicts and separation of duties.
- Audit event includes actor, affected principal, prior and new assignment, scope, reason, decision/evidence reference, correlation ID and timestamp.
- Fail closed if the current CEO cannot be resolved uniquely.
- No implicit transfer of credentials, permission grants, owner approvals, call sessions or voice identity.
- Existing tasks and historic communications remain attributed to the principal that actually performed them.

## 5. Call and voice integration

- Owner-initiated calls continue to follow the active participant and exact Business-scope rules.
- Incoming calls to the Owner are allowed only from the principal holding the current active Group CEO assignment.
- Resolve this principal from the authoritative assignment registry for each invitation and re-check it at session establishment; do not cache a permanent CEO name or principal in client state.
- On succession, revoke or invalidate pending invitations and sessions for the outgoing CEO as required by call-session policy.
- The successor uses their own approved synthetic voice profile. A role title does not select a voice.
- Current `OwnerCallPolicy` reference code accepts configured principal references. Dynamic registry resolution and Foundation reauthorization remain implementation work.

## 6. Acceptance criteria before production

1. Appoint and remove an existing employee as CEO without changing Employee ID or principal ID.
2. Reject a second simultaneous active Group CEO.
3. Prove atomic rollback/fail-closed behavior for failed succession.
4. Prove former CEO loses CEO-only call eligibility and successor gains it only after effective authorized assignment.
5. Prove successor keeps their own voice profile and former CEO retains theirs.
6. Prove historic tasks, messages, calls and audit events retain their original actor attribution.
7. Prove former assignments are not silently retained or dropped.
8. Prove title/name/profile changes alone never grant CEO permissions.
9. Prove suspended/revoked/inactive principals cannot exercise CEO authority.
10. Prove every appointment and protected action is auditable and Owner-authorized.

This document defines the approved target behavior. It does not claim that employee administration, dynamic succession, production identity provisioning or live calling is operational.
