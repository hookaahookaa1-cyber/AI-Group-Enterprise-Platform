# Company-Driven Priority & AI Group Continuity Decision

**Decision ID:** DEC-PROGRAM-002  
**Version:** 1.0  
**Decision date:** 2026-12-11  
**Status:** OWNER-APPROVED EXECUTION PRINCIPLE  
**Authority:** Explicit Owner approval in the TIA project conversation, 11 December 2026  
**Scope:** Portfolio execution priority and delivery sequencing for AI Group and its Owner-authorized operating businesses/projects.  
**Relationship:** Supplements DEC-PROGRAM-001. It does not amend or replace the Master Execution Plan, the Implementation Master Blueprint, W0-W7 acceptance criteria, or any production/security/governance gate.

---

## 1. Decision

AI Group shall use a **Company-Driven, Capability-Led, Parallel Delivery** model.

When the Owner authorizes a new operating company/business initiative for development, the immediate execution priority shifts from progressing the general AI Group Master Execution Plan to delivering that company's minimum viable product (MVP) and the AI Group capabilities/integrations required to make that MVP work.

This is a deliberate, bounded priority shift—not a cancellation, rewrite, or change to the Master Execution Plan.

Once the company has reached an operationally usable MVP and its minimum required AI Group integration has been demonstrated and accepted for that stage, execution priority returns to the AI Group Master Execution Plan. The company then continues its own product development and improvement in parallel with the Group plan.

The same cycle applies to each subsequent Owner-authorized company/business initiative.

## 2. Operating cycle

1. **Group baseline mode:** Progress the AI Group Master Execution Plan and its currently prioritized work.
2. **Company activation:** When an Owner-authorized company/business is selected for delivery, record its scope, intended MVP, critical workflows, required Group capabilities, dependencies and acceptance criteria.
3. **Company-first delivery mode:** Prioritize the company's MVP and the minimum Group capabilities/integrations it actually needs. The Master Execution Plan is not rewritten; its general execution is paused as the primary priority for this bounded delivery interval. Independent safety, security, maintenance and critical Group work may continue where needed.
4. **MVP and integration acceptance:** Confirm that the MVP performs its defined core workflow(s), that required Group integrations use governed contracts, and that known limitations/dependencies are explicit. A mock or local adapter is not represented as a production service.
5. **Return to Group baseline mode:** Resume the Master Execution Plan from its recorded position and priorities. Do not silently mark deferred Master Plan items complete or reorder/change the plan itself.
6. **Parallel product evolution:** Continue the company's product backlog and improvement alongside Group development. New company requirements may trigger another bounded capability-delivery increment under this decision.

TIA is the first application of this model. Its MVP has been launched; ongoing TIA work should follow its approved product backlog and required Group integration needs without making completion of the entire AI Group platform a prerequisite for every independent product increment.

## 3. Capability-driven implementation rules

For every company requirement:

- Identify the capability needed to support the business decision or workflow.
- Locate its canonical owner in AI Group, an existing company capability, or an approved external/provider adapter.
- Reuse an existing capability through its governed contract where suitable; do not create duplicate systems of record or competing engines.
- If the capability is absent or incomplete, implement the smallest useful increment required by the company, even if its broader departmental or Wave roadmap is scheduled later, provided the work does not conflict with approved architecture, ownership, security, authorization, data governance or other binding controls.
- Make dependencies explicit. A missing department-wide pipeline does not automatically block an independently safe capability; it does block decisions or actions that require the missing authority, evidence, control or acceptance.
- Keep implementations modular, versioned, testable and replaceable, with a clear path to convergence into the canonical Group capability.
- Distinguish company-specific functionality from genuinely reusable Group capability. Promote a company-developed capability into shared Group ownership only when its scope, owner, contract, data boundaries and reuse case are established.
- Preserve evidence, test results, limitations, technical debt and any deferred integration work in the relevant registers/issues.

## 4. Decision and execution boundaries

This model changes **delivery priority**, not authority or control requirements.

It does not:

- Amend, replace, renumber, or silently reorder the Master Execution Plan or W0-W7.
- Close W0/W1, unblock W2, satisfy Issue #521, or declare production prerequisites complete.
- Waive identity, authorization, exact-scope isolation, audit, data-governance, records, security, independent review, recovery, or required acceptance criteria.
- Authorize production deployment/activation, paid services, new spending, credentials, provider selection, third-party data transfer, external outreach, contracts, financial commitments, legal-entity formation, or other Owner-reserved actions.
- Permit a company to bypass the canonical owner of a shared capability or create a duplicate source/evidence/identity/transaction master.
- Treat MVP completion as production readiness or as acceptance of every future capability.

If a required capability is blocked by a genuine control or authority dependency, continue all independent work and mark only the dependent decision/action as pending, unknown, incomplete or blocked, as appropriate. Do not fabricate a successful result or bypass the missing control.

## 5. Priority and completion evidence

Each company delivery interval must record:

- Owner-authorized company/business scope and delivery objective.
- MVP definition and core user/business workflows.
- Required Group capabilities and their canonical owners.
- Existing capability reuse, new implementation increments and adapters.
- Dependency and conflict assessment, including W0-W7 and relevant issues.
- Acceptance tests and observed results for the MVP and each integrated capability.
- Open limitations, non-production substitutions, and production-only blockers.
- The explicit transition back to Master Execution Plan priority.

A company is ready to return the **primary execution priority** to the Group plan when its agreed MVP acceptance criteria and minimum required integrations for that stage pass. This is not a legal, commercial, operational or production launch approval unless those approvals are separately granted.

## 6. Relationship to existing decisions

- **DEC-PROGRAM-001:** Retains the coordinated parallel Group/TIA workstreams and all production gates. DEC-PROGRAM-002 generalizes the delivery principle to Owner-authorized companies and adds a bounded company-first priority interval followed by return to the Group Master Execution Plan.
- **DEC-EXEC-001 and Master Execution Plan:** Remain the governing Group plan and production acceptance framework. This decision does not delete or rewrite their content; it defines how execution priority temporarily shifts for an Owner-authorized company MVP.
- **DEC-ARCH-002:** Provider-agnostic, pluggable and replaceable design remains mandatory.
- **W0/W1 and Issue #521:** Remain open until their own acceptance requirements are met. Their status does not by itself stop independent company MVP development.

## 7. Acceptance

The Owner explicitly approved this principle on 11 December 2026: AI Group's general Master Execution Plan is not to hold company MVP delivery. When a company is introduced, execution priority moves to its MVP and required AI Group integration; after the MVP is working and its stage-specific integration is accepted, execution returns to the Master Execution Plan while the company continues evolving in parallel.

This document records the approved execution principle. It does not claim that a future company has been authorized, that any new MVP has been implemented, or that any production gate has passed.
