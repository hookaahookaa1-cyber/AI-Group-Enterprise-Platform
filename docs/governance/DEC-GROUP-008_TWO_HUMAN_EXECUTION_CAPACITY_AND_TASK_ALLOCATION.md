# DEC-GROUP-008 — Two-Human Execution Capacity & Human-in-the-Loop Task Allocation

**Status:** Approved — explicit Owner direction  
**Decision date:** 6 December 2026  
**Scope:** Group workforce model, task orchestration, human-assisted operations and physical-world execution  
**Related:** DEC-GROUP-002/003/005/006/007; AD-009/018/019/036/066; existing W0–W7 controls.

## 1. Decision

AI Group's approved target human operating capacity is two human principals: the Owner/President (who is also the current sole human Board member/chair, as stated by the Owner) and the Vice President. **Current occupancy clarification, 14 December 2026:** the Owner is the only current human participant; the Vice President office is vacant and intended for a future human appointment. Therefore, the two-human pool is a target capacity and is not currently active. The assistant is not a human execution resource and does not count toward the two-human pool. The second human capacity becomes available only after the Owner explicitly appoints the Vice President.

The Group must not assume that human-required work can only be performed by the Owner, nor that the Vice President is limited to executive oversight. Subject to each person's role authority, competence, availability, location, safety and applicable law, the Group may assign a suitable task to either the Owner/President or the Vice President. This applies to tasks of any size or duration—from a brief one-time check or confirmation to substantial on-site or operational work.

## 2. Human execution capability

Examples include, without limitation:
- Visiting or physically checking a location, facility, warehouse, supplier, customer site or other relevant place.
- Observing, photographing where permitted, verifying, collecting or delivering information/evidence.
- Conducting in-person meetings, inspections, visits, document handoffs or other legitimate business errands.
- Completing a required human interaction, identity check, physical confirmation, signature or other action that cannot appropriately be completed by an AI agent.
- Supporting business operations when an external provider, system or process requires a human participant.

These are illustrative task types, not a restriction or exhaustive list. The capability applies whenever human participation can legitimately advance Group business.

## 3. Allocation and orchestration

After the Vice President is explicitly appointed and activated, the Group task orchestrator should treat the Owner and Vice President as two distinct, addressable human resources in the workforce/capability model. Until then, the Owner is the only active human resource; do not create a fictitious Vice President assignment or claim that a second human is available. Once both are active, a task suitable for either person is a shared request, not a pre-assignment to one person. For each human-required task, it should:
- Identify the required human action, purpose, location, deadline, expected effort, skills/qualifications, safety considerations, evidence required and any approval prerequisites.
- Determine whether the task is suitable for the Owner, the Vice President, either of them, or neither.
- Assign based on competence, legal authority, availability, proximity/location, workload, urgency, cost and business priority—not solely on title or hierarchy.
- Present a clear task brief, instructions, contact/context, constraints, evidence expectations and completion criteria.
- Track acceptance, in-progress state, outcome, evidence, expenses where applicable, exceptions and completion.
- Reassign or escalate when the selected person is unavailable, the task changes scope, or a required authority/qualification is absent.

The system must not assume that both humans are interchangeable for every task. A task reserved to the Owner, requiring a particular statutory signatory, professional qualification, authorization or personal approval must be routed only to eligible people. The Vice President may perform any task within their competence and authority; the Owner may perform tasks within theirs.

### 3.1 Shared Human Task Request Distribution

When a task can legitimately be performed by either human and both the Owner and Vice President have been appointed/activated, publish one canonical **Shared Human Task Request** to both the Owner Dashboard and Vice President Dashboard at the same time. Until the Vice President is appointed, route eligible human-required work only to the Owner and do not represent a Vice President dashboard or claim as active. Do not create two independent copies. Owner-only, qualification-specific or otherwise restricted work is routed only to eligible people, with the eligibility reason recorded.

The job description includes, as applicable: stable task/request ID; originating Group/Company/Business, department and workflow; purpose and context; expected outcome and detailed action/instructions; location/site and safe-access requirements; deadline, priority and estimated effort; required competencies, qualifications and legal authority; safety, privacy and other constraints; prerequisites and approvals; explicit out-of-scope actions; required evidence/deliverables and submission method; and completion criteria. An expense ceiling or reimbursement rule appears only when separately authorized; a task request does not itself grant spending authority.

Both eligible humans see the same pending request and may accept it. Acceptance is an atomic, concurrency-safe claim on the canonical task record: the first valid claim becomes the accountable executor and the other dashboard immediately shows the claimant and updated state. Retries, delayed notifications and concurrent clicks must not create duplicate assignments or execution. Parallel work is permitted only when explicitly required by the workflow.

The lifecycle distinguishes at least: Draft/Prepared, Published to Eligible Humans, Available, Claimed/Accepted, In Progress, Submitted for Validation, Needs Rework, Completed, Declined, Expired, Blocked and Cancelled. Record claim owner, timestamps, state changes, reassignment, expiry and exceptions in the audit trail. If neither human accepts within the configured window, or the claimant declines/becomes unavailable, return the request to the eligible shared queue or escalate; never silently discard it.

The executor submits the result/evidence to the originating workflow. The responsible AI department validates completeness and provenance, requests clarification/rework if needed, and resumes the suspended workflow only after its completion conditions are met. Submission is not approval of an underlying transaction or external action.

**Example — social profile creation:** AI Marketing prepares the approved company identity, page name, description, branding assets, content and setup instructions. If the platform requires a human to create the initial page, one shared request appears on both dashboards. Either eligible human creates it and submits the URL plus required evidence. AI Marketing verifies the company/page identity and resumes setup, content and marketing work. Page creation does not authorize paid advertising, public posts or other separately controlled actions.

Notifications are delivery aids only; the canonical task/workflow record remains the system of record. Do not place passwords, recovery codes or reusable secrets in job descriptions, dashboard notifications or evidence payloads; use the approved secret/access mechanism.

## 4. Authority and control separation

Human task assignment does not change the governance hierarchy or decision rights:
- The Vice President remains subject to binding Board decisions and the limits in DEC-GROUP-007.
- The Owner retains Owner-reserved and appointment/removal powers.
- A task executor does not automatically gain authority to approve the underlying transaction, contract, payment, legal commitment or policy exception.
- Execution, decision approval, verification and payment authorization must remain distinct wherever the applicable control requires separation of duties.
- Human participation does not authorize unlawful, unsafe, deceptive or otherwise prohibited activity. Required permits, consent, privacy protections, site access and safety procedures remain applicable.
- No person should be directed to trespass, misrepresent identity, obtain information unlawfully, or perform work beyond their qualifications or authority.

## 5. Workforce and operating-mode implications

The Group may operate with AI-operated departments and agents while the Owner is the only current human participant. The Vice President is the intended second human resource, but the office is currently vacant; the two-human execution pool becomes active only after explicit appointment. Additional human staff may be added only where justified by business need, capacity, qualification, law or operational risk.

For each task, the system must truthfully record whether it was:
- AI/automation executed;
- human-assisted (AI prepared/orchestrated, human performed a defined part);
- human executed; or
- not completed / awaiting human capacity.

Do not describe a human task as automated merely because AI created, routed or tracked it. Record the actual human performer, required authorization, completion evidence and relevant timestamps, subject to privacy and retention rules.

## 6. Implementation

Implement this as a workforce/task-orchestration and capability-allocation requirement within existing architecture and W0–W7 work. Reconcile WorkItem/TaskRecord, assignment, agent execution and event contracts before changing them. Reuse existing identity, task, workflow, evidence, audit, dashboard and Company Factory models; do not create a parallel HumanTask system or duplicate system of record. Do not create a new department, architecture ID or project phase solely for this decision.

This is an approved operating requirement, not evidence that shared dashboard publication, atomic human claiming, mobile task delivery, location awareness, availability calendars, expense handling or field-verification workflows are already implemented. Any location tracking or sensitive personal data processing requires explicit purpose limitation, consent/authority, access controls and retention rules.
