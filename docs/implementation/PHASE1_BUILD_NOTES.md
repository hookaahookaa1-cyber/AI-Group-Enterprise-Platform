# Phase 1 — Initial Domain Build Notes

**Status:** Initial provider-neutral domain layer committed to the Phase 1 work branch.  
**Branch:** `phase-1/holding-foundation-domain`  
**Environment:** Source repository only; no runtime or hosted environment selected.

## Implemented in this increment

- Immutable domain records for Group, Company, Business, Legal Entity, Department, Employee, Job/Role, Assignment and explicit Scope.
- Assignment lifecycle values aligned with the Phase 1 design baseline.
- Repository protocol and an in-memory adapter for early domain validation.
- Registry use cases with parent/group consistency checks.
- Deny-by-default, business-scoped permission checks.
- Explicit Owner approval checks for reserved actions.
- Explicit grant/revocation operations with audit events.
- Approved organization reference constants: nine departments and eight central virtual employees.

## Deliberate boundaries

- In-memory storage is a test/development adapter only; it is not durable and is not a production System of Record.
- No database, hosting, authentication provider, API framework or deployment topology has been selected.
- No live user accounts, agents, credentials, secrets or production data are created.
- No legal entity is inferred from a Company or Business record. A Legal Entity record requires a registration evidence reference.
- This increment does not claim the full Phase 1 acceptance demonstration is complete.

## Verification status

Automated unit tests are included for registry consistency, legal-entity evidence, business-scope denial, explicit cross-business grants and revocation, Owner-reserved approvals, and the approved organization counts.

**Test execution result:** Not yet recorded. The presence of test files is not evidence that they have run or passed. Record the actual command, environment, timestamp and result after execution.
