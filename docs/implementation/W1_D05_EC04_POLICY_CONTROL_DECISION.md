# D05-W1-EC04-001 — Policy, Governance & Control Configuration

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — policy-class boundary only

## 1. Decision

Approve W1-EC-04 **Policy, Governance & Control Configuration** as a standalone policy event class, distinct from EC-02 Access/Permission/Authority Changes and EC-03 Approval/Decision/Reserved Authority.

Bounded included families:
- General governed policy lifecycle: `policy.create`, `policy.transition` for PolicyRecord creation and status transitions (DRAFT, ACTIVE, INACTIVE, RETIRED).
- Permission catalogue lifecycle: `permission_catalog.create`, `permission_catalog.transition`, including Owner-only activation/retirement. This is the family explicitly deferred from EC-02.
- Foundation workforce separation-of-duties policy version lifecycle: `foundation.sod_policy.create_draft`, `foundation.sod_policy.approve`, retaining policy ID/version, Group scope and approval reference.

## 2. Boundary

- Permission grants, role-permission mappings, authority rules and authorization decisions remain EC-02. A permission definition's catalogue lifecycle is EC-04; assigning that permission to a role or subject remains EC-02.
- Approval requests and ApprovalRecord remain EC-03. A SoD policy approval event is EC-04 policy configuration evidence that references a separate EC-03 Owner approval request; do not merge the records.
- DecisionRecord create/transition remains EC-03, not a policy lifecycle.
- Catalog approval case creation/read, event reads, submissions, reviews, CEO/director decisions and withdrawals are not included in this disposition; their source semantics and relationship to EC-03/EC-05 require a separate D05 decision. Do not infer that all registry writes or catalog approval events are EC-04.
- No other policy, configuration, registry, catalog, workflow or dynamic event family is included without producer-level D05 disposition.
- Existing Owner-only activation/retirement and SoD approval controls remain intact; this decision does not approve any individual policy, permission definition, policy content or exception.

## 3. Control objective

Preserve attributable, versioned evidence of policy/control configuration creation and lifecycle changes, including exact policy or permission-definition identity, version, Group/Company/Business scope where supported, actor, status transition, bounded reason and linked approval evidence. Preserve immutable SoD policy version and exact Owner approval reference/integrity-verification outcome.

## 4. Source-grounded conditions

1. **D02 mapping:** enumerate all create/transition producers and valid/invalid state transitions, including dynamic or alternate call paths. Distinguish general PolicyRecord, PermissionDefinition and immutable SoD policy version envelopes.
2. **Owner authority and approval binding:** preserve explicit Owner-only activation/retirement of permission definitions and exact Owner approval for SoD policy approval. SoD approval requires same SQLite connection for policy and Foundation repositories and verifies exact current Foundation Owner approval through the evidence-integrity verifier.
3. **Atomicity and failure:** current governance policy and permission catalogue lifecycle paths use repository transactions around state mutation and audit append; SoD draft/approve uses Foundation repository transaction and shared SQLite connection. Validate actual selected adapter rollback and commit durability; transaction syntax alone is not production proof. Test append rejection/lost acknowledgement and preserve UNKNOWN where commit cannot be established.
4. **Version and latest-state semantics:** preserve policy version/supersession rules and SoD append-only version history. For SoD policy, latest-version reads are authoritative: a latest DRAFT or RETIRED version blocks fallback to an older APPROVED version.
5. **Minimization:** audit metadata must not duplicate full policy statements, policy payloads, incompatible-role lists, approval evidence bytes or unnecessary employee/commercial details. Retain stable IDs/version/scope/status and approved bounded references.
6. **Cross-department review:** D01 operational handling; D04 records/provenance and historical-access advice; D02 technical contract and fault tests; Architecture/Security trust-boundary review; AD-040 independent assurance by an independently appointed reviewer.

## 5. Evidence and limitations

Bounded current-main source review: `src/group_foundation/governance.py`, `permission_governance.py`, `sod_policy_registry.py`, `access_control.py`, and Foundation producer inventory. Observed general policy and permission catalogue creation/transitions append audit within repository transactions; permission catalogue activation/retirement is Owner-only. SoD policy draft/approval is append-only versioned SQLite persistence; it requires a shared SQLite connection with Foundation repository, and approval verifies exact current Owner approval plus evidence integrity before transactionally updating status and appending audit.

This is a bounded source review, not a complete producer census, legal opinion, technical acceptance or independent assurance. Foundation AuditEvent remains distinct from Group Tool witnessed events and SecretAccessAuditEvent.

## 6. Not approved

No individual policy/permission approval, policy content, exception, authority delegation, schema/API/event envelope, witness requirement or bridge, provider/topology, storage or trust anchor, permission grant, credentials/key custody, historical-read permission, retention period, legal hold, deletion rule, replay/restore, deployment, production activation or phase acceptance is approved. EC-05 through EC-11 remain pending D05 disposition. W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.
