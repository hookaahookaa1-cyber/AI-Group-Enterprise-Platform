# Department Operating Specification — D09 Human Resources & Talent Management

**Specification status:** Draft for enterprise capability audit  
**Department:** Human Resources & Talent Management  
**Current assignment:** EMP-006 نورهان السيد holds a temporary dual HR & Learning assignment; departments remain distinct.  
**Reports to:** AI Group CEO  
**Source baseline:** Organizational & Leadership Manual §§12.1–12.5, 22–24, 36–38; approved DEC-ORG-001/002 and `HUMAN_WORKFORCE_COMPETENCY_AND_TALENT_PROFILE.md`.

## 1. Mandate and identity distinction

Plan the workforce, design jobs and competencies, manage role/assignment lifecycle, support performance and development, and ensure staffing is based on real capability and availability.

The department must manage two distinct workforce profiles:

### AI agents
- Stable agent/principal identity, history and task attribution.
- Mutable presentation attributes: display name, preferred address, language/dialect, communication persona and synthetic voice.
- Separately governed role assignments, capabilities, model/tool bindings and permissions.
- Presentation changes never replace the agent or change technical authority.
- Role reassignment is a separate Owner-governed organizational action.

### Human employees
- Stable employee identity and lawful HR record.
- Verified qualifications, skills, experience, competency evidence and proficiency.
- Training, performance, responsibilities, availability, workload and capacity.
- Employment decisions remain subject to human oversight and applicable law.
- Human voice/identity is not replaced by synthetic voice profiles by default.

## 2. Service catalogue

| ID | Service | Output |
|---|---|---|
| HR-SVC-001 | Workforce planning | Workforce demand/capacity plan |
| HR-SVC-002 | Job/role architecture | Job catalogue, descriptions and competency requirements |
| HR-SVC-003 | AI-agent lifecycle | Agent identity, profile, assignment and lifecycle record |
| HR-SVC-004 | AI presentation profile | Versioned display/voice/language/persona profile |
| HR-SVC-005 | Human talent profile | Verified skills, qualifications and experience record |
| HR-SVC-006 | Skills/competency assessment | Evidence-based competency matrix |
| HR-SVC-007 | Capacity and workload | Availability and workload report |
| HR-SVC-008 | Skills-based task matching | Explainable eligible assignee recommendations |
| HR-SVC-009 | Performance and development | Review, goals, improvement and learning plan |
| HR-SVC-010 | Onboarding/offboarding | Checklist and controlled access lifecycle handoff |
| HR-SVC-011 | Staffing/role change proposal | Governed assignment or workforce recommendation |
| HR-SVC-012 | Workforce analytics | Headcount/virtual workforce, utilization and capability-gap report |

## 3. Required capability families

### HR-CAP-01 — Workforce and job architecture
- Organization chart, department and job catalogue.
- Job purpose, responsibilities, outputs, competencies and authority boundaries.
- Position demand, staffing plan and temporary multi-assignment controls.
- Reporting relationships and separation-of-duties.
- Stable employee/principal identity separate from role assignment.

### HR-CAP-02 — AI agent workforce lifecycle
- Agent registration and identity provisioning.
- Role profile and approved capability/tool ceilings.
- Versioned prompts, runtime bindings and model/tool metadata.
- Presentation profile editor for display name, address, language/dialect, persona and synthetic voice.
- Assignment lifecycle, suspension/revocation and audit history.
- Performance/quality review and improvement recommendations.
- No identity/memory/history reset when presentation changes.

### HR-CAP-03 — Human HR/talent record
- Lawfully collected employment/administrative record.
- Education, qualifications, licenses and verified certifications.
- Employment/project experience and demonstrated achievements.
- Skills taxonomy, proficiency rubric, evidence/source, assessor and last verification.
- Training, development needs, performance objectives and review history.
- Responsibilities, availability, workload and capacity.
- Privacy, correction, retention and access controls.

### HR-CAP-04 — Competency and skills-based allocation
- Task competency requirements and minimum proficiency.
- Verified vs self-reported skill distinction.
- Relevant experience and domain knowledge.
- Availability/capacity and priority conflict.
- Required license/qualification and expiration.
- Conflict of interest and separation-of-duties.
- Explainable recommendation, skill gaps and alternatives.
- Human oversight for consequential employment decisions.

### HR-CAP-05 — Performance and development
- Role-relevant goals and measurable outputs.
- Evidence-based performance reviews and response.
- Quality, timeliness, reliability and policy compliance.
- Development plan and learning path.
- Distinguish Agent task quality from human employee performance and avoid simplistic single-score ranking.
- Correct inaccurate records through auditable amendment.

### HR-CAP-06 — Onboarding, offboarding and access lifecycle
- Identity enrollment and verified identity binding.
- Role assignment and scope.
- Tool/access request and Owner-controlled grant workflow.
- Training/knowledge handover.
- Suspension/revocation and session/credential invalidation.
- Asset return and access closure for human employees where relevant.

## 4. Skills-based task allocation workflow

1. Read the task's required skills, minimum proficiency, scope, due date and risk.
2. Retrieve active eligible workforce identities and current role assignments.
3. For human employees, retrieve only authorized competency evidence, qualifications and availability.
4. For AI agents, retrieve registered role capabilities, model/tool profile and permission grants; never infer ability from persona or job title.
5. Check capacity, workload, conflicts, required license, independence and segregation-of-duties.
6. Exclude inactive, suspended, unqualified or out-of-scope candidates.
7. Generate explainable ranking with evidence, gaps and alternatives.
8. Manager/CEO approves assignment under delegated authority.
9. Record the rationale, assignment, task and subsequent outcome.
10. Compare predicted fit with actual performance to improve the rubric without automated adverse employment decisions.

## 5. Human competency rubric

The HR system must use a governed proficiency scale, with definitions and evidence requirements. **Owner decision: APPROVED on 2026-12-01.** The six-point scale below is the governing D09 proficiency rubric for human and AI-agent competency records. The shared implementation maps Level 1–5 to NOVICE, BASIC, INTERMEDIATE, ADVANCED and EXPERT respectively; Level 0 is the NOT_ASSESSED sentinel.

- Level 0 — No evidence / not assessed. This is not a proficiency claim, does not satisfy any minimum threshold and is represented by the absence of qualifying competency evidence.
- Level 1 — Foundational knowledge; requires close guidance.
- Level 2 — Performs standard tasks with periodic review.
- Level 3 — Independently handles routine work and resolves common exceptions.
- Level 4 — Handles complex work, reviews others and improves practice.
- Level 5 — Recognized specialist/authority; mentors and defines standards.

The rubric is shared across human and AI-agent capability records, but assessment evidence is not interchangeable: human assessments require authorized human assessor/evidence records; AI-agent assessments require technical evaluation suites/runs and verified evaluation evidence. A human level never proves agent capability, and an agent evaluation never proves human competence. The rubric does not create a combined human/Agent performance ranking or authorize automated hiring, promotion, discipline or termination decisions; consequential human employment decisions remain subject to human oversight and applicable law.

Every competency entry must identify self-reported vs verified status, evidence source, assessor, assessment date, confidence, expiry/review date and scope. Do not use the level without supporting evidence.

## 6. Tools and integration requirements

| Tool category | Purpose | Current baseline |
|---|---|---|
| Organization/workforce registry | Employees, roles, assignments and lifecycle | Foundation reference components exist |
| AI agent profile registry | Stable identity, role and configurable presentation | Presentation/persona behavior is approved in design; production editor/store not evidenced |
| HRIS | Human employee and employment record | No production HRIS evidenced |
| Skills/competency registry | Evidence-based skills and proficiency | Target data model documented; no full competency engine evidenced |
| Workforce planning/capacity | Workload, availability and skills matching | Needs specification and integration |
| Performance management | Goals, reviews and development | Generic task metrics exist; no complete HR performance system |
| Learning integration | Learning paths and training records | Shared Knowledge metadata exists; no LMS/learning engine evidenced |
| Identity/access lifecycle | Provision/revoke access and sessions | Foundation reference identity/workforce lifecycle exists; production IdP and operations incomplete |

## 7. Agent prompt/toolkit

**Role profile:** Workforce & Talent Operations Analyst.

Task modules:
- Workforce demand/capacity planning.
- Job description and competency requirements.
- AI agent lifecycle and presentation profile.
- Human competency evidence verification.
- Skills-based assignment recommendation.
- Performance review preparation.
- Learning/development needs analysis.
- Onboarding/offboarding checklist.
- Workforce analytics and privacy review.

Mandatory boundaries:
- Never infer identity, competence, license or availability.
- Do not confuse display name/persona/voice with identity, role or permission.
- Do not transfer an agent's memory/history/credentials to another agent.
- Do not create, assign or grant permissions beyond approved governance.
- Minimize HR data and segregate it from general agent/task context.
- Do not make automated hiring, promotion, discipline or termination decisions.
- Explain recommendation evidence and uncertainty.
- Respect applicable employment, privacy and data-protection law.

## 8. Repository evidence review — 2026-11-28

Inspected source baseline:
- `docs/governance/HUMAN_WORKFORCE_COMPETENCY_AND_TALENT_PROFILE.md` defines the target human talent record, evidence, allocation, performance and privacy model.
- `docs/governance/ORGANIZATION_AND_AUTHORITY_BASELINE.md` distinguishes employee identity, role assignment and AI-agent presentation.
- Foundation source includes `src/group_foundation/workforce_identity.py`, `trusted_identity.py` and organization/role/permission records.
- Generic task performance exists in `src/group_operating_systems/performance/task_metrics.py`; it is not a full HR performance system.

**Strengths:** organizational identity, workforce lifecycle and assignment/permission reference foundations exist; AI persona and human talent distinction is documented and Owner-approved.

**Gaps:** no production HRIS, verified credential workflow, competency evidence engine, proficiency rubric implementation, skills-based task matching, capacity planner, performance-review workflow, onboarding/offboarding application, or AI presentation editor/persistence/TTS catalog integration is evidenced. Human talent and agent presentation are target capabilities, not live systems.

## 8.1 Reference implementation increment — onboarding, offboarding, learning and performance

A D09 HR lifecycle increment is being prepared on branch feature/d09-hr-learning-performance-lifecycle, building on the existing evidence-based talent profile and capacity-matching components:

- **Onboarding workflow:** inactive employee profile, identity evidence, proposed Foundation role assignment, checklist evidence, required training assignments, Owner approval, and completion only after role/access activation is independently verified.
- **Offboarding workflow:** legal-hold clearance, Owner approval, verified asset return, access revocation, role revocation and session invalidation; the service records evidence and does not itself revoke access or terminate credentials.
- **Learning lifecycle:** assign training, record source-backed completion, independently verify by a qualified assessor, and update the talent profile's training evidence. Training completion does not automatically assert competency; competency must be separately assessed.
- **Performance review:** objective and metric evidence, manager submission, independent qualified reviewer, and employee acknowledgement or dispute with response evidence. No single-score ranking or automated adverse employment action.
- **Privacy and retention:** workflow records use stable employee references and evidence pointers rather than unnecessary personal details; retention deadlines are explicit and HR reads are purpose-audited.
- **Capacity and handoff:** offboarding is blocked while workload/capacity reservations remain; employment status changes only after the lifecycle evidence gate is complete.

**Prepared but not executed:** final-batch tests cover independent training verification, profile update, onboarding/Owner approval, offboarding/access closure, independent performance review, employee dispute and purpose-limited reads. No tests are run during the build programme.

**Limits:** Foundation identity, role assignment, access/session revocation, legal-hold, evidence, training assessor and performance reviewer integrations remain test ports. No production HRIS, LMS, identity provider or payroll is connected. Employment decisions remain human-governed and subject to applicable law.

## 9. Quality, privacy and evaluation

Measures:
- Workforce plan accuracy and role coverage.
- Job description and competency requirement completeness.
- Verified skill evidence coverage and freshness.
- Assignment suitability and capacity conflict rate.
- Access lifecycle/revocation timeliness.
- Agent presentation consistency without identity/permission drift.
- Performance review coverage and development effectiveness.
- HR privacy incidents and access-control violations.

Minimum tests:
1. Presentation change retains same agent/principal, history and assignment.
2. Presentation change cannot alter model, tools, permissions or approval authority.
3. CEO succession changes role assignment only through Owner-governed workflow.
4. Human self-reported skill is not labeled verified.
5. Expired credential does not satisfy a required qualification.
6. Assignment recommendation excludes inactive/out-of-scope/unqualified people.
7. Capacity conflicts and skill gaps are surfaced.
8. HR data is denied to unauthorized departments/agents.
9. HR correction preserves auditable history.
10. Agent cannot autonomously make consequential human employment decisions.

## 10. Implementation backlog

| ID | Work item | Priority |
|---|---|---|
| HR-IMP-001 | Map current Foundation workforce/identity/assignment lifecycle to HR service catalogue | P0 |
| HR-IMP-002 | Define competency taxonomy and evidence/proficiency rubric | P0 |
| HR-IMP-003 | Specify skills-based task matching and capacity contracts | P1 |
| HR-IMP-004 | Define human HRIS minimum data model and privacy policy | P1 |
| HR-IMP-005 | Define AI agent presentation profile schema/editor/versioning | P1 |
| HR-IMP-006 | Specify performance/development review and human oversight | P1 |
| HR-IMP-007 | Integrate onboarding/offboarding with identity and knowledge handover | P1 |
| HR-IMP-008 | Evaluate HRIS/skills/workforce tools after requirements and jurisdiction review | P2 |

## 11. Completion gate and open questions

Complete when AI and human workforce records are separate and governed; identity/role/presentation changes are independently tested; skills evidence and capacity inform explainable assignment; HR privacy and access controls pass; performance and development workflows are evidence-based; and CEO/Owner accept the workforce operating capability.

Open: what human employment jurisdiction and data retention rules will apply; which competency taxonomy/proficiency rubric should be approved; which HR data are necessary at initial launch; and when human recruitment is justified by actual workload and revenue.

## 12. Governed competency taxonomy contract — reference increment

The shared proficiency rubric is Owner-approved, but the competency taxonomy/content remains a separate D09-owned deliverable under HR-IMP-002. A reference contract now exists at `src/group_operating_systems/workforce/competency_taxonomy.py`:

- Taxonomy identity and semantic version are explicit.
- Each competency definition requires a canonical ID, family, definition, accountable owner and evidence criteria.
- Definitions and source-system aliases have independent lifecycle status.
- Approval requires approver identity, timestamp and an evidence reference.
- Alias resolution is exact and source-system-qualified; no fuzzy matching, inferred synonyms or silent ID migration is allowed.
- A taxonomy that is not approved never resolves IDs. A taxonomy cannot be approved while definitions remain Draft/In Review.
- No competency definitions or aliases are seeded by this increment; the module is a governance contract, not an approved competency catalogue.

**Status:** reference contract and tests are proposed on an isolated branch. No D09 competency content has been approved. Existing role/task identifiers such as `business_operations` remain unresolved until D09 supplies and approves an explicit mapping. HR-IMP-002 remains open until taxonomy content, evidence criteria and ownership are reviewed and approved through the governed process.
