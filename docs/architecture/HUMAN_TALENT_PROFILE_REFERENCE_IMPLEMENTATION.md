# Human Talent Profile and Competency Registry

**Status:** Reference HR subsystem; production HRIS not selected or deployed  
**Implementation:** `src/group_operating_systems/hr/`

## Separation of identities

This subsystem applies only to human employees. It does not rename, replace or reconfigure AI agents. AI-agent display name, voice and communication persona remain presentation attributes of the same stable agent identity. Foundation remains authoritative for human employee identity, active role assignments and permissions.

## Profile contents

The profile is keyed by the stable Foundation employee ID and Group scope. It deliberately excludes direct personal contact and demographic fields such as name, email, phone, date of birth and address.

It stores:
- Employment status and work responsibilities.
- Competency levels under the Owner-approved D09 six-point rubric: Level 0 NOT_ASSESSED is absence of qualifying evidence; Levels 1–5 map to NOVICE/BASIC/INTERMEDIATE/ADVANCED/EXPERT. A verified competency must be Level 1–5.
- Competency evidence with proficiency level, evidence source, verifier, verification date, review date and expiry.
- Verified qualifications and credential expiry.
- Verified experience by domain and months.
- Training completion evidence.
- Objective, evidence-backed performance metrics by review period (not unsupported subjective scores or free-form sensitive notes).
- Development goals and learning references.
- Capacity snapshots, existing allocation and reservations.
- Conflict-of-interest references and review status.

Self-reported competency is distinguished from independently verified evidence and cannot satisfy verified minimum proficiency by itself. Expired, disputed or revoked evidence does not qualify.

## Task requirements and matching

Approved task definitions must specify:
- Every required competency and its minimum proficiency.
- Required qualification references where applicable.
- Minimum verified experience by domain where material.
- Positive estimated effort hours for capacity planning.

The matching engine checks employment status, active Foundation role assignment and exact task scope, current verified competency evidence, qualification validity, verified experience, current capacity and active conflicts of interest. It returns reason codes and evidence gaps, not a black-box score.

The assignment resolver returns only the stable employee ID to the task lifecycle service. It does not expose the HR profile to the agent or task prompt.

## Capacity reservations

The SQLite reference repository reserves estimated task hours within the employee's current capacity period. Reservations are idempotent per task and checked atomically. The task lifecycle service and HR repository must share one transaction connection:
- Assignment creates the reservation and task state together.
- Completion/cancellation releases the reservation in the same transaction.
- Reassignment releases the previous reservation before reserving the new assignee.
- HR capacity cannot be reduced, its period changed or the employee deactivated while active task reservations would be invalidated.

## Privacy and governance

- HR profile reads and writes require separately configured Foundation HR permissions and a documented purpose.
- Reads, writes, historical-version access and matching decisions are audited without copying profile content into audit events.
- Profile versions are preserved for correction and historical review.
- Foundation role assignments are never duplicated as authoritative HR role data.
- The matching service requires a dedicated HR match-access authorization in addition to task assignment authorization.
- No sensitive personal attributes are used for task allocation.

## Current limitations

- No HRIS, employee import, credential issuer, evidence verification provider or production database is selected.
- The reference profile service and SQLite repository are not production deployment.
- Performance evidence is structured and objective; formal performance-management workflows, employee self-service, training-provider integrations, retention schedules and legal jurisdiction rules remain future work.
- Capacity reservation is atomic only when the resolver, task repositories and audit sink participate in the same transaction.
- Human profiles do not represent AI-agent capabilities; a separate verified agent capability/availability registry is still required.
