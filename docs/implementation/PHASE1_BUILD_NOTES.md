# Phase 1 — Holding Foundation Build Notes

**Status:** Initial domain layer and registry application committed to the Phase 1 work branch.  
**Branch:** `phase-1/holding-foundation-domain`  
**Architecture:** Provider-neutral; no runtime or hosted environment selected.

## Implemented

- Immutable domain records for Group, Company, Business, Legal Entity, Department, Employee, Job/Role, Assignment and explicit Scope.
- Assignment lifecycle values aligned with the Phase 1 design baseline.
- In-memory repository adapter for early validation; explicitly not a durable System of Record.
- Registry application facade for creating Group, Company, Business and Legal Entity records and listing companies/businesses using explicit scope filters.
- Parent/group consistency checks and duplicate-ID rejection.
- Deny-by-default business-scoped access.
- Explicit Owner approval for business access grants and Owner-only revocation.
- Owner-reserved action approval constrained to registered actions and a valid business scope.
- Audit events for grants, revocations, allowed access and denied access.
- Approved organization reference constants: nine departments and eight central virtual employees.

## Deliberate boundaries

- In-memory storage is a test/development adapter only; it is not durable and is not a production System of Record.
- No database, hosting, authentication provider, API framework or deployment topology has been selected.
- Owner identity is represented by a development-time identifier; production identity authentication and authorization integration remain unimplemented.
- No live user accounts, agents, credentials, secrets or production data are created.
- No legal entity is inferred from a Company or Business record. A Legal Entity record requires a registration evidence reference.
- This increment does not claim the full Phase 1 acceptance demonstration is complete.

## Verification evidence

**Initial GitHub Actions baseline**
- Workflow run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45876946208
- Runtime: Python 3.12 on GitHub Actions Ubuntu runner.
- Result: 9 tests passed.

**Expanded isolated development run**
- Command: `PYTHONPATH=src python -m unittest discover -s tests -v`
- Runtime: Python 3.13 isolated development runner.
- Result: 18 tests passed; 0 failures; 0 errors.
- Coverage includes registry listing and integrity, cross-group rejection, default business isolation, explicit grant, denial across business boundaries, Owner-only revocation, approval-scope validation, audit evidence, and approved organization counts.

The expanded test result has not yet been confirmed by a refreshed GitHub Actions run. Neither test run is evidence of durable database persistence, full Phase 1 acceptance, deployment or production operation.
