# Virtual Company Operating & Approval Model

**Status:** Owner-approved operating policy baseline  
**Applies to:** AI Group and its virtual operating businesses, including TIA  
**Decision basis:** DEC-ORG-003

## 1. Operating model

AI Group is designed as a virtual, AI-operated organization. The Owner is the sole human participant in the current operating model. The CEO, department directors, specialists, reviewers, and personal assistants are AI agents / virtual assistants assigned to defined organizational roles.

The organization chart is a functional governance and execution model. It does not imply that the virtual agents are human employees, independent legal persons, shareholders, directors under company law, or authorized signatories.

Each agent must have:
- A stable principal/agent identity.
- A distinct role assignment and organizational scope.
- Explicit Foundation permissions and tool capabilities.
- Bounded task definitions and output contracts.
- Audit attribution to the agent identity that performed the action.
- Clear escalation and refusal rules.

Changing an agent's display name, persona, language, or voice does not change its identity, role, permission, or approval authority.

## 2. Routine department catalog approval

The Owner approves the following internal approval policy:

1. The relevant Department Director is the accountable owner of the department task definition/capability package. The Director may prepare it directly or delegate drafting to a department specialist/agent. The package must include the task contract, required competencies, evidence, prompt, tools, evaluation suite, acceptance criteria, and version history.
2. A reviewer distinct from the preparer performs the required independent quality, security, scope, and policy review. The reviewer may be another designated AI agent; it must not be the same principal as the preparer.
3. The active AI Group CEO and the relevant Department Director provide the required joint internal approval before the package can be marked Approved and released for governed internal use.
4. The approval record must bind the exact package ID/version, scope, review evidence, both approver principal IDs, decision, timestamp, and audit correlation.
5. A missing approver, missing review, stale role assignment, missing permission, or incomplete evidence causes fail-closed rejection. No implied, silent, or model-generated approval is accepted.
6. The CEO and Department Director are distinct agent principals for this control. The preparer may be the Department Director because the Director is accountable for the package, but the independent reviewer and CEO must be distinct from the preparer. The Department Director must also be distinct from the reviewer and CEO. If one agent temporarily holds both CEO and Department Director roles, it cannot satisfy both approvals; the approval must be escalated to a separately authorized approver and must not self-approve.
7. This policy is for internal catalog/task-definition governance. It does not authorize task dispatch, external communication, spending, procurement, legal representation, contract signature, company formation, or production launch.

## 3. Owner-reserved decisions

The Owner is removed from routine catalog approval and ordinary internal operating approvals. The Owner remains the sole human owner and retains reserved authority over matters such as:
- Legal entity formation, ownership, and structural changes.
- Material financial commitments, spending limits, paid providers, subscriptions, and borrowing.
- Binding contracts, guarantees, legal representations, and external commitments where human/legal authorization is required.
- Material changes to business scope, risk appetite, regulated activity, or market entry.
- Appointment/removal of the AI Group CEO and changes to reserved authority.
- Production launch and any other action explicitly reserved to the Owner by an approved decision or applicable law.

The system must distinguish an internal AI approval from a legally effective human authorization. An AI agent's approval must never be presented as the Owner's signature or as a legally binding act by a company or person.

## 4. Permission and implementation requirements

This decision defines the approval policy, not an automatic permission grant.

- Implement the approval workflow using stable principal IDs, active role assignments, exact scope, versioned artifacts, and Foundation permission checks.
- CEO and Department Director permissions must be composition-configured and explicitly granted through Foundation. Do not hardcode display names, role labels, or agent IDs into authorization logic.
- The CEO approval and Department Director approval must be separate recorded acts; neither can be inferred from the other. The Director may also be the preparer, but cannot be the independent reviewer.
- Independent review remains a separate control from joint approval.
- Preserve audit history and immutable approval evidence.
- Do not automatically seed or grant new Foundation permissions at startup.
- Keep the catalog lifecycle fail-closed until the required permissions, active role assignments, reviewer separation, and persistence/audit adapters are configured and tested.
- A future role reassignment or CEO succession must be resolved from the current authoritative Foundation assignment registry.

## 5. Virtual operation and legal form

A virtual operating model does not by itself determine the legal form of the business. AI agents are software systems acting under configured instructions and permissions; they do not acquire legal personality or become human signatories merely by holding internal roles.

The business may use a lean virtual operating structure while legal registration, contracting entity, jurisdiction, tax, privacy, and sector-specific obligations are assessed separately. The Owner or a duly authorized human representative must handle legal acts and signatures unless applicable law expressly provides another valid mechanism.

Do not create a complex corporate structure or assume a separate subsidiary is required solely because the internal organization has departments and a CEO. Equally, do not assume that operating online or using AI removes legal, tax, consumer, data-protection, licensing, or contractual obligations.

## 6. Acceptance criteria

Before enabling catalog approval in a deployed environment, prove that:
- The preparer cannot approve their own package as independent reviewer.
- The reviewer is distinct from the preparer.
- CEO and Department Director approvals are both required and bound to the same exact package version and scope.
- One agent identity cannot satisfy both approver roles when roles overlap.
- The Department Director may prepare the package but cannot act as its independent reviewer.
- Revoked, inactive, stale, or out-of-scope assignments fail closed.
- Missing Foundation grants or approval evidence fail closed.
- Every approval and rejection is auditable and immutable.
- No catalog approval can trigger task creation, assignment, dispatch, spending, external action, or legal commitment.
- Owner-reserved actions remain unavailable to agent roles unless separately and explicitly delegated within lawful limits.

This document establishes internal governance policy. It does not claim the approval lifecycle is already implemented or production-ready.


## Group and Company scoped approval requests

Approval requests may be bound to an exact Group, Company or Business scope. The request scope key is respectively `group:{group_id}`, `company:{company_id}` or `business:{business_id}`; the Foundation validates the Group/Company/Business parent-child hierarchy before accepting the request. Existing Business-scoped request behavior remains unchanged.

The trusted request entry point derives requester/preparer identity from the authenticated context and prevents the Owner from preparing a request they may later approve. Final decisions remain Owner-only; where the active exact-scope authority rule requires independent review, the reviewer must remain separate from requester, preparer and Owner. The action still requires an active Owner-reserved permission definition and active `OWNER_ONLY` authority rule for the exact scope. Adding scoped request support does not activate a permission or authority rule.

For Company Factory, this enables (but does not authorize by itself) a Group-scoped approval for creating a platform Company record and a Company-scoped approval for provisioning a Business within an existing Company. The approved request must bind the exact versioned Company Blueprint evidence reference before provisioning is attempted. Legal Entity formation remains a separate legal/evidence/Owner decision.


## Company Factory provisioning control

Platform Company/Business registry creation is an Owner-reserved action. The Company Factory must submit the exact versioned Company Blueprint as evidence on an exact Group-scoped or Company-scoped `company.registry.create` approval request. The Foundation must have an active Owner-reserved permission definition and an active exact-scope `OWNER_ONLY` authority rule requiring independent review. The requester/preparer, independent reviewer and Owner final approver remain distinct. A live Owner-authenticated action revalidates the approval and blueprint version in the registry transaction. This only creates planned platform Company/Business records; legal incorporation, permissions, workforce, systems, external commitments and launch remain separate decisions and gates.
