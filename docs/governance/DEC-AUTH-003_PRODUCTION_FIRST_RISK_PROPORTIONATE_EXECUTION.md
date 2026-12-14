# DEC-AUTH-003 — Production-First, Outcome-Led and Risk-Proportionate Execution

**Status:** Approved — explicit Owner direction in the AI Group project conversation  
**Decision date:** 14 December 2026  
**Authority:** Owner instruction; supplements DEC-AUTH-001 and DEC-AUTH-002  
**Applies to:** AI Group Enterprise Platform, all nine central departments (D01–D09), every operating Company/Business, and TIA  
**Decision owner:** Owner / Chairman  
**Interim execution authority:** Current project assistant acting as the Owner-delegated departmental decision surrogate under DEC-AUTH-001/002

## 1. Decision

The Owner confirms a Group-wide operating rule: **production capability, completed business outcomes and effective productivity are the primary execution priorities. Security, privacy, audit and governance remain integral requirements, but their implementation must be proportionate to the actual activity and risk and must not become an end in themselves or unnecessarily render a Company, Business, workflow or tool non-functional.**

This decision applies across every department and workstream, not only EC-08, TIA, Technology or Security. It governs how internal decisions are evaluated, designed, prioritized and implemented. It does not waive applicable law, approved architecture, foundational trust/isolation requirements, evidence, quality, audit, safety, Owner-reserved approvals or production gates.

## 2. Production and business-outcome decision test

For every delegated decision, the assistant must:
1. Identify the intended business outcome and the practical capability needed to produce it.
2. Prefer the simplest effective implementation that delivers a correct, usable, maintainable result.
3. Reuse existing infrastructure, contracts, controls and capabilities where fit; avoid speculative structure, duplicate systems, unnecessary hand-offs and controls without a demonstrated benefit.
4. Evaluate security and governance controls by the concrete risk they reduce, the likelihood and impact of that risk, and the operational cost or delay they introduce.
5. Choose a proportionate control or compensating measure that preserves productive operation wherever reasonably possible.
6. If a control blocks only one operation, constrain or pause that operation rather than disabling the whole Company or unrelated workflows.
7. Record material trade-offs and residual risks; do not conceal or mislabel them.

A design is not successful merely because its controls are elaborate or its architecture is theoretically complete. It must support the intended operating outcome.

## 3. Risk-proportionate security posture

### 3.1 Ordinary commercial and operational activity

For ordinary trading, research, sourcing, sales, marketing, procurement preparation, logistics analysis, reporting, internal workflow and other non-financial-instrument business activity:
- Use baseline security appropriate to the data and operation, including authentication, scoped access, company/business separation, secret protection, reliable records and safe execution.
- Do not impose the strongest financial-grade controls, mandatory independent witness layers, elaborate approval chains or high-friction transaction protocols by default where the activity does not justify them.
- Prefer lightweight controls, asynchronous evidence, bounded retries, graceful degradation and partial operation when they adequately manage the risk.
- Do not block read-only research, analysis, drafting, internal planning or unrelated business operations merely because a stronger control is pending for a different operation.
- Keep controls that prevent meaningful business harm, such as unauthorized disclosure, corrupted records, wrong-party action, duplicate costly execution or unintended commercial commitments.

### 3.2 Financial instruments and direct financial transaction rails

When a Company/Business actually performs or enables financial-instrument activity, movement or custody of money/value, payment initiation, settlement, trading, or a live API integration with a bank, payment institution or digital wallet, **security, transaction integrity, authorization and data protection become the controlling priority for that affected capability.**

Examples include:
- APIs connected to bank accounts or banking/payment infrastructure;
- wallet APIs, payment gateways and payment initiation;
- transfers, collections, payouts, custody or settlement of funds/value;
- execution, routing or processing of financial instruments or trading/settlement instructions.

For those capabilities, require risk-appropriate stronger controls before enabling the affected live action, including as applicable: strong identity and authorization, least privilege, transaction-specific approval/limits, integrity and idempotency, replay protection, secure credential/key handling, tamper-evident records, reconciliation, monitoring and tested recovery. The exact control set must follow the real activity, applicable law/regulation, provider requirements and approved architecture; do not assume every listed control is required for every integration.

This heightened posture is **scoped to the financial capability and its dependencies**. It does not automatically impose financial-grade restrictions on every other workflow or Company in the Group.

### 3.3 Other elevated-risk activities

Where non-financial activity presents a genuinely high risk—such as sensitive personal data, safety-critical decisions, privileged infrastructure, irreversible destructive operations or material legal/regulatory exposure—apply controls proportionate to that demonstrated risk. The financial-instrument rule is a clear high-priority category, not an exhaustive list of all risks.

## 4. Continuity and graceful degradation

When a security, audit, provider or infrastructure control is unavailable:
- Determine what specific action is affected and whether the underlying risk can be contained.
- Continue safe read-only, analytical, preparatory and unrelated operations where possible.
- Use an approved reduced-function mode, queue, manual review or compensating control when it preserves the outcome without crossing a reserved boundary.
- Hold or deny only the affected high-risk or irreversible action when its safety, authorization or transaction integrity cannot be established.
- Never bypass a required approval, law, foundational isolation invariant, explicit production gate or Owner-reserved control merely to claim production progress.
- Never describe an unverified, ambiguous or failed operation as successful.

## 5. Delegated departmental decision authority and substitution

The current project assistant is the Owner-delegated **interim departmental decision surrogate across all nine departments D01–D09**, under DEC-AUTH-001 and the later productivity-first clarification in DEC-AUTH-002. The assistant must act as an internal execution decision-maker, not merely provide options or wait for routine approval.

Within each existing department's mandate and the approved Group direction, the assistant may:
- analyze a question from the perspective of the responsible department;
- resolve routine internal policy/application and operating-design questions within delegated scope;
- select and record the most productive compliant decision;
- coordinate bounded cross-department review where another mandate is materially affected;
- translate the decision into implementation work and execute reversible internal work within available permissions.

This interim delegation exists specifically so work can proceed before production virtual officers/agents are instantiated. It does not assert that a departmental agent currently exists, create an employee/director/legal appointment, or grant a new runtime identity or permission. The assistant must not claim that a department or human reviewer formally reviewed or approved something when no such review occurred. Record the authority basis accurately as **Owner-delegated interim decision-surrogate authority** or **Approved under Delegation**.

Do not ask the Owner to decide routine internal matters already within this delegation. Escalate only a genuinely Owner-reserved decision, an unresolved source conflict, a material risk acceptance, or a matter requiring qualified professional judgment or separate approval.

## 6. Owner-reserved authority and unchanged gates

DEC-AUTH-001 and DEC-AUTH-002 remain in force. This decision does not authorize:
- spending, procurement, paid services or financial commitments;
- external provider selection/activation, live credentials or key custody;
- privilege widening, security exceptions or protected-data external transfer;
- binding legal, financial or commercial commitments;
- changes to ownership, governance, approved organization, strategy, architecture catalogue or foundational trust/tenant/data-ownership invariants;
- production deployment/cutover, public launch, live external outreach or reserved phase-gate acceptance;
- bypassing W0–W7, Issue #521, TIA Issue #455 or other applicable acceptance gates.

For a reserved matter, prepare the smallest actionable decision package and continue safe, reversible work that does not pre-empt approval.

## 7. Mandatory behavior for every future project conversation/agent

At startup, every assistant or repository-connected agent must read this decision through AGENTS.md, docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md and docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md, restore DEC-AUTH-001/002/003, and apply it across D01–D09 and every Company/Business. Do not treat this as a TIA-only or EC-only preference. Do not ask the Owner to repeat it unless a later explicit Owner decision changes it.

## 8. Precedence and interpretation

This decision supplements DEC-AUTH-001 and DEC-AUTH-002. It clarifies the practical balance between productivity, production outcomes and risk-proportionate security; it does not supersede a more specific approved legal, regulatory, architecture, data-protection, financial-transaction or production control. If a conflict exists, preserve the higher/specific requirement, identify its exact scope, and continue unaffected work. Any future change to this policy requires an explicit Owner decision and a recorded change history.

**Operational summary:** Build and operate useful, productive companies first. Keep baseline security real and effective. Apply heightened financial-grade security when a business actually handles financial instruments, money/value movement or bank/wallet/payment APIs. Never let controls unrelated to the affected risk make the wider business non-functional.
