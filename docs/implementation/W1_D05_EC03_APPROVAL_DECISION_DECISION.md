# D05-W1-EC03-001 — Approval, Decision & Reserved Authority

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — policy-class boundary only

## 1. Decision

Approve W1-EC-03 **Approval, Decision & Reserved Authority** as a standalone policy event class, distinct from EC-01 Identity, Authentication & Session, EC-02 Access, Permission & Authority Changes, and EC-04 Policy, Governance & Control Configuration.

The class covers three related but distinct evidence families; they must not be collapsed into one record:
1. **Approval workflow:** `approval_request.create`, `approval_request.evidence.attach`, `approval_request.submit`, `approval_request.review`, `approval_request.final_decision`, `approval_request.withdraw`, and the successful `approval.record` authorization record.
2. **Governed decision lifecycle:** `decision.create` and `decision.transition` for versioned DecisionRecord objects, including draft, submitted, under-review, approved, rejected, deferred, superseded and withdrawn states as actually supported by the source transition model.
3. **Provider usage-overrun approval artifact lifecycle:** `provider_usage_overrun_artifact.create`, `provider_usage_overrun_artifact.approve`, and `provider_usage_overrun_artifact.revoke`. The immutable artifact is case-bound evidence supporting an approval; it is not itself the approval decision.

## 2. Explicit boundary exclusions

- Permission and role-permission grants/revocations, authority-rule create/transition, and authorization allow/deny/not-found outcomes remain EC-02. The active authority rule is a prerequisite referenced by the approval workflow; its lifecycle is not merged into an approval request.
- Policy creation and policy lifecycle (`policy.create`, `policy.transition`) remain EC-04.
- EC-03 does not grant, expand, delegate or reinterpret Owner/CEO authority. Owner-final decisions remain explicitly Owner-reserved under existing rules.
- A rejected final approval request is represented by its request transition and `approval_request.final_decision` event; the current source creates an `ApprovalRecord` only for an approved request. Do not fabricate an `approval.record` for rejection.
- DecisionRecord and ApprovalRecord are different source objects and must retain distinct identities, provenance and event histories even when they concern related actions.

## 3. Control objective

Preserve attributable evidence of who requested and prepared a controlled action, attached or relied on evidence, submitted it, independently reviewed it, and made the final decision; preserve the exact action and Group/Company/Business scope, status/outcome and bounded rationale; and link the decision/approval to the action or artifact it governs without treating an approval as proof that the guarded action occurred.

## 4. Source-grounded conditions

1. **D02 mapping:** enumerate all producers and transitions, including denied/invalid attempts and any paths that currently do not append an audit event. Map DecisionRecord and ApprovalRequest status transitions separately from ApprovalRecord creation and usage-overrun artifact transitions.
2. **Segregation of duties:** preserve requester/preparer/reviewer/approver identities separately. Verify reviewer is a registered principal independent of requester, preparer and Owner; final Owner approval remains Owner-only; do not infer that the current governance DecisionPolicyService has the same reviewer-registration checks as ApprovalWorkflow.
3. **Evidence binding:** preserve opaque evidence references and integrity-verification outcomes without copying evidence bytes, commercial documents, provider payloads, prompts, tokens or raw content into audit events. Distinguish registered integrity-verified evidence from legacy opaque external references.
4. **Atomicity and fault behavior:** test append failure, lost acknowledgement and rollback for request create/attach/submit/review/decision/withdraw, DecisionRecord create/transition, ApprovalRecord creation and usage-overrun artifact create/approve/revoke. Existing repository transactions do not establish production durability; test the selected adapter and preserve UNKNOWN when commit cannot be proved.
5. **Reserved authority:** retain the exact Owner-only action/scope rule and independent-review requirement. This policy decision does not approve any individual Owner-reserved action, spending, contract, legal execution, subscription, restructuring, production launch or usage-overrun exception.
6. **Minimization:** usage-overrun artifacts contain provider, tool, reservation, cost, unit and digest fields. Audit records should retain only the minimum identifiers/outcomes required by the approved contract, never full payloads, secrets or unnecessary commercial detail.
7. **Cross-department review:** D01 operational handling; D04 records/provenance and historical-access advice; D02 technical contract and fault tests; Architecture/Security trust-boundary review; AD-040 independent assurance by an independently appointed reviewer.

## 5. Evidence and limitations

Bounded current-main source review: `src/group_foundation/approval_workflow.py`, `governance.py`, `usage_overrun_approval.py`, `repository.py`, and `W1_FOUNDATION_AUDIT_EVENT_PRODUCER_INVENTORY.md`. The source uses repository transactions for key approval workflow state/audit changes and for DecisionRecord transitions; it records the final approval request and ApprovalRecord in one transaction when approved. The usage-overrun artifact is a separate immutable case envelope whose create/approve/revoke events are recorded within workflow transactions.

The review is bounded and is not a complete producer census, legal opinion, technical acceptance or independent assurance. Foundation AuditEvent remains distinct from Group Tool witnessed events and SecretAccessAuditEvent.

## 6. Not approved

No schema/API/event envelope, witness requirement or bridge, provider/topology, storage or trust anchor, approval of any individual request/action, new authority delegation, spending, credentials/key custody, historical-read permission, retention period, legal hold, deletion rule, replay/restore, deployment, production activation or phase acceptance is approved. EC-04 through EC-11 remain pending D05 disposition. W1/#521 and Phase 6 remain open.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.
