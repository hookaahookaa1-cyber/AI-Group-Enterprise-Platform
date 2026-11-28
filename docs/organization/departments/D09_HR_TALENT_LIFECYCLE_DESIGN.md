# D09 HR & Talent Management — Lifecycle Reference Design

## Existing talent profile foundation
The existing HR profile stores verified competencies, qualifications, experience, training, performance evidence, development goals, capacity, responsibilities and conflicts. Human talent records remain Group-scoped and separate from AI-agent identity/persona and role assignments. Reads require a documented HR purpose and are audited.

## Onboarding
- Draft onboarding requires an inactive Foundation employee profile, verified identity evidence, proposed role assignment, checklist evidence and named required training assignments.
- Submit and Owner approval are separate stages.
- Completion requires required training to be verified, Foundation role assignment active, access activation evidence and completion checklist evidence.
- The service records workflow evidence; it does not provision credentials or grants itself.

## Offboarding
- Draft offboarding records a non-sensitive reason code, effective time and retention deadline.
- A legal hold must be clear; Owner approval is separate.
- Completion requires verified asset return, access revocation, role revocation and session invalidation.
- Active task reservations and allocated workload block completion until handoff.
- Only after all checks does the HR profile transition to Terminated and capacity to zero. The service does not revoke credentials or sessions itself.

## Learning and training
- Training assignment is separate from completion and verification.
- Completion requires source evidence; a qualified independent assessor verifies it.
- Verified training evidence is added to the employee profile with assessor, date, source and optional expiry.
- Training attendance/completion is not itself a competency rating; competency requires a separate assessment.

## Performance and development
- Performance reviews preserve period, objectives, metric evidence, findings summary and development-plan references.
- Preparer submits; an independent qualified reviewer validates; employee can acknowledge or dispute with response evidence.
- No single score, automatic employee ranking or automated adverse employment action is produced.

## Privacy and audit
- Workflow records use employee references and evidence pointers, not unnecessary personal data.
- Explicit retention deadlines are stored.
- HR workflow reads require a documented purpose and are audited.
- HR profile data remains restricted to HR and dedicated authorized services; general agents do not receive unrestricted profile access.

## Deferred integrations
Production HRIS, LMS, payroll, identity provider, access/session revocation, legal-hold, asset-management and performance evidence integrations remain unconnected. Foundation role/permission grants and employment actions remain separately governed.

## Prepared final-batch acceptance
Training independent assessment and profile update; onboarding role/access/training gates; Owner approval; offboarding legal-hold/access/session/asset evidence; workload handoff; performance reviewer independence; employee acknowledgement/dispute; retention metadata; and purpose-audited access. Tests are prepared but not run until the single final enterprise batch.


## Employment location and jurisdiction boundary
The current human talent profile and HR lifecycle records are Group-scoped capability/workflow records. They are not an employment contract, legal-employer record, tax-residency determination or payroll registration.

- Do not assign Egypt or another country to a person's generic talent profile as a substitute for an employment relationship decision.
- When an actual employment relationship is established, record its legal employer/entity, employment location/work location, applicable contract evidence, effective dates and any cross-border facts as separate attributes on that relationship.
- A person's residence, citizenship, temporary travel, manager location or remote-work label alone does not establish the legal employer, tax residency, payroll jurisdiction or statutory obligations.
- Where an employment arrangement explicitly involves Egypt and another country, require an activity/relationship-specific legal review and Owner approval using the shared jurisdiction lifecycle before jurisdiction-sensitive onboarding or payroll integration is activated.
- The Group default remains Egypt for Group activities; this does not prove an Egyptian incorporated employer or tax registration. No legal entity, payroll country, employment contract or statutory obligation is inferred by this design.
- Production HRIS, payroll and employment-law integrations remain unselected and unconnected.
