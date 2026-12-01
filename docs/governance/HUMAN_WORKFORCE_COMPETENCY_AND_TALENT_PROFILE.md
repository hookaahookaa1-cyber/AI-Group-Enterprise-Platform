# Human Workforce Competency & Talent Profile

**Status:** Owner-approved target capability; no production HRIS or automated competency engine is claimed.

## 1. Purpose

Support future human employees with an evidence-based talent profile so the organization can allocate work based on capability and availability, not title alone. This model is distinct from AI-agent identity and presentation settings.

## 2. Employee record

A human employee has a stable employee identity and a governed HR record. The HR record may include, where relevant and lawfully collected:

- Identity and employment relationship details required for administration.
- Education, qualifications, professional licenses and verified certifications.
- Employment history, domain/sector experience, project history and demonstrated achievements.
- Skills taxonomy with proficiency level, evidence/source, assessor and last-verified date.
- Functional, technical, interpersonal and leadership competencies relevant to the role.
- Language and specialist knowledge relevant to work.
- Training completed, learning needs, development goals and mentoring.
- Performance objectives, review history, outcomes and manager feedback.
- Current role, responsibilities, reporting relationship and approved delegations.
- Availability, workload/capacity, work arrangement and shift constraints where relevant.

Do not collect unrelated personal data or infer sensitive characteristics.

## 3. Competency evidence

A skill/competency entry should distinguish:
- Self-reported skill from independently verified skill.
- Qualification/certification from practical experience.
- Proficiency level from the evidence supporting that level.
- Current competence from expired or stale evidence.

Where practical, record source, assessor, verification date, expiry/review date and confidence. Competency levels should use an organization-wide rubric rather than free-form labels alone.

### Owner-approved D09 proficiency scale — 2026-12-01

The shared six-point rubric is Owner-approved for human and virtual AI-agent competency records, while preserving separate evidence methods and workforce profiles:

| Level | Name | Definition |
|---:|---|---|
| 0 | NOT_ASSESSED | No evidence / not assessed; absence of an assessed proficiency, not a competence claim. |
| 1 | NOVICE | Foundational knowledge; requires close guidance. |
| 2 | BASIC | Performs standard tasks with periodic review. |
| 3 | INTERMEDIATE | Independently handles routine work and resolves common exceptions. |
| 4 | ADVANCED | Handles complex work, reviews others and improves practice. |
| 5 | EXPERT | Recognized specialist/authority; mentors and defines standards. |

Human assessments retain source, assessor, verification date, confidence, expiry/review date and scope. AI-agent assessments retain versioned evaluation suite/run, evidence references, evaluated-at time and expiry. Level 0 is missing evidence and cannot satisfy a task threshold or be recorded as verified proficiency. Human and Agent results are not combined into a cross-population ranking; human employment decisions retain human oversight.

## 4. Work allocation

Matching people to work should consider:
1. Required skills and minimum proficiency.
2. Verified qualifications or licenses when legally/operationally required.
3. Relevant experience and domain familiarity.
4. Availability and capacity.
5. Existing responsibilities and priority conflicts.
6. Conflicts of interest, separation-of-duties and approval requirements.
7. Development opportunities, where appropriate and not at the expense of safety or delivery requirements.

A job title is not proof that an employee has every competency associated with that title. Recommendations should explain the matching evidence and gaps. Managers retain appropriate human oversight for consequential employment decisions.

## 5. Performance and development

- Goals should be role-relevant, clear and reviewable.
- Reviews should retain dates, reviewer, employee response and supporting evidence.
- Training and development plans should map to identified skill gaps and future organizational needs.
- Performance data must not be silently repurposed for unrelated decisions.
- Correct inaccurate records through an auditable amendment process; preserve legitimate historical records.

## 6. Privacy, access and governance

- Apply data minimization and purpose limitation.
- Restrict HR records to authorized HR/management roles and the employee as appropriate.
- Separate sensitive HR data from general agent/task context and commercial workflows.
- Define retention, correction, export and deletion procedures under applicable law and policy.
- Avoid opaque automated hiring, promotion, discipline or termination decisions. Use explainable recommendations with human review.
- Do not use protected or sensitive personal attributes as proxies for competence.

## 7. Acceptance criteria before production

1. Separate employee identity from job/role assignments.
2. Store skills with proficiency, evidence, source and review date.
3. Distinguish verified credentials from self-reported information.
4. Generate explainable task/person matching based on skills, experience and capacity.
5. Surface skill gaps and conflicts rather than silently assigning unsuitable work.
6. Enforce HR-specific access controls and audit reads/changes.
7. Support correction, retention and lawful privacy controls.
8. Keep performance assessment and consequential employment decisions subject to human oversight.

This document defines the target capability only. It does not authorize collection of real employee data or deployment of an HR system.


## Reference implementation update — 2026-11-28

A reference HR subsystem now exists under `src/group_operating_systems/hr/`:
- Evidence-based competency, qualification and experience records with verification, review and expiry.
- Training evidence, objective performance metrics and development goals.
- Group-scoped human talent profiles with no direct contact/demographic PII.
- Version-preserving SQLite profile repository and atomic task-capacity reservations.
- HR read/write service with separate Foundation permission references, documented purpose and payload-minimized audit.
- Explainable matching for competency proficiency, qualifications, verified experience, current capacity and conflicts of interest.
- Human assignee resolver that separately checks Foundation principal mapping, active scoped role assignment and dedicated HR match access.

Approved task definitions now require a minimum proficiency for every required competency and an estimated effort in hours. Required qualification and experience thresholds can also be specified.

The resolver returns only the employee ID and reserves capacity in the same transaction as task assignment. The lifecycle service releases capacity on completion/cancellation. Production HRIS, identity/credential verification, HR permission seed/grants and database deployment remain unconfigured.
