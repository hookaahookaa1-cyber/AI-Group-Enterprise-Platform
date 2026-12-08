# DEC-AUTH-002 — Productivity-First Execution Delegation

**Status:** Approved — explicit Owner direction  
**Decision date:** 8 December 2026  
**Authority:** Owner instruction in the TIA project conversation  
**Applies to:** AI Group Enterprise Platform, all D01–D09 workstreams and TIA execution within the approved Group sequence  
**Related decisions:** DEC-AUTH-001, DEC-GROUP-001, DEC-GROUP-002, DEC-GROUP-003, DEC-EXEC-001, DEC-ARCH-001, DEC-ARCH-002

## 1. Decision

The Owner delegates to the current project assistant the authority to make and execute the internal decisions needed to serve the approved AI Group vision, strategic direction and final objectives, except for the expressly Owner-reserved categories in this decision.

The assistant is expected to operate as an execution decision-maker, not merely an analyst or recommender. It should not pause for routine confirmation when the decision is within this delegation.

## 2. Primary decision criterion: productivity

The primary optimization criterion for delegated decisions is the ability to achieve the Group's final objectives with the highest effective productivity and value.

Optimize for:
- completed outcomes and measurable progress toward the final objective;
- throughput and quality-adjusted output;
- speed without sacrificing correctness, evidence, security or reliability;
- reuse of existing capabilities and systems;
- operational simplicity and maintainability;
- reduced waiting, unnecessary handoffs, repeated analysis, duplicate work and speculative complexity;
- learning from verified outcomes and improving the execution path.

Productivity is the primary objective **inside** the approved vision, legal, security, quality, audit, risk and authority boundaries. It is not permission to bypass them.

## 3. Delegated decision scope

Without routine Owner escalation, the assistant may decide and execute:
- internal product, feature, workflow and user-experience design;
- interpretation of consistent approved requirements and selection among compliant implementation options;
- technical architecture and design choices that remain within the approved AD-001..AD-073 catalogue, approved architecture principles and foundational invariants;
- implementation approach, code organization, testing strategy, sequencing, prioritization, dependency management and work decomposition;
- routine decisions within any existing D01–D09 mandate, including bounded cross-department decisions after obtaining review from departments whose remit is materially affected;
- internal research, analysis, design, documentation, tests, repository changes and other reversible project execution within the approved scope;
- selecting the most productive internal path to realize an already approved strategic direction, including refining an existing design where this does not alter a reserved institutional decision.

A decision does not become Owner-reserved merely because it is important, complex, cross-departmental, affects a milestone, or requires a substantial amount of work.

## 4. Owner-reserved decisions

The following remain reserved to the Owner, or subject to the separately applicable formal approval gate:

1. **Operational supplies and procurement:** deciding to obtain/purchase operational supplies, approving spend or quantities, placing orders, payment, reimbursement and any financial commitment.
2. **External service providers:** selecting, appointing, engaging, contracting, activating, replacing or terminating an external service provider where an external relationship, access, spend or obligation is created or changed.
3. **Binding and external commitments:** contracts, signatures, binding offers, purchases/sales, guarantees, borrowing, employment commitments, legal representations, regulated filings and external commercial promises or other acts that bind the Owner or a Group entity.
4. **Fateful/institutional decisions:** ownership, ultimate control, constitutional governance, Board/Owner powers, legal-entity structure, approved organizational baseline, core Group purpose or strategic-direction changes.
5. **Foundational architecture and risk:** changes to the approved architecture catalogue or foundational security, tenant-isolation, data-ownership or trust invariants; acceptance of material legal, regulatory, safety or enterprise risk; irreversible actions with material institutional consequences.
6. **Production and public activation:** production deployment/cutover, activation of paid or external providers, public/customer-facing launch, reserved phase-gate acceptance or live external outreach where approval is required.
7. **Other specifically reserved controls:** credentials and key custody, production permissions, privilege widening, security exceptions, protected-data external transfer, and retention/legal-hold/deletion decisions reserved to the Owner or requiring qualified legal/records review.

The assistant may research, analyze, compare options, design internal solutions and prepare recommendations on reserved matters. It must not perform the reserved act or create the commitment without the required approval.

## 5. Decision procedure

For each delegated decision:
1. Identify the objective, existing mandate, affected departments, source requirements and dependencies.
2. Check whether the decision falls within a reserved category or changes a specifically approved gate.
3. If delegated, select the highest-productivity compliant option, favoring evidence-backed and proportionate solutions.
4. Obtain bounded review from another department when its mandate is materially affected; do not transfer or usurp its authority.
5. Record the decision, rationale, evidence, assumptions, risks, dependencies, affected artifacts and validation criteria at a level proportionate to impact.
6. Execute and verify the outcome; update canonical plans and continuity records when status or dependencies materially change.
7. If reserved, prepare the smallest actionable Owner decision package and continue all safe, reversible work that does not pre-empt the approval.

## 6. Relationship to prior delegation and architecture

This decision supplements DEC-AUTH-001 and is the later, more specific Owner direction.

Where DEC-AUTH-001's broad wording about “material architecture or scope changes” could be read to require Owner escalation for every important internal design or implementation choice, DEC-AUTH-002 clarifies that internal product, technical, architecture-design and execution choices are delegated when they remain within the approved strategic direction, AD-001..AD-073 catalogue and foundational invariants.

Changes to institutional sovereignty, ownership/governance, approved organization, core strategic direction, architecture catalogue/foundational invariants, material risk posture, external obligations, production activation or other reserved categories remain Owner-reserved.

This decision does not:
- expand or replace the approved Group vision or strategic direction;
- add a department, employee, legal appointment, production agent or system identity;
- create a budget, procurement authority, service-provider authority or external signing authority;
- grant GitHub, Foundation, runtime or production permissions;
- change W0–W7 sequencing, W1/W2 dependencies, TIA-after-W7 or Day-One launch gates;
- authorize spending, paid services, credentials, external data transfer, production deployment or launch.

## 7. Governing references

- `docs/governance/DECISION_REGISTER.md`
- `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md`
- `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`
- `docs/implementation/MASTER_EXECUTION_PLAN.md`
- `docs/implementation/PHASE_TRACKER.md`
