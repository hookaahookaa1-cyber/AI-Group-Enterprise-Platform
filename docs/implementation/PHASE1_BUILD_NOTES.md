# Phase 1 — Holding Foundation Build Notes

**Status:** Phase 1 Foundation domain layer and governance increments committed to the dedicated work branch; full phase acceptance remains pending.  
**Branch:** `phase-1/holding-foundation-domain`  
**Architecture:** Provider-neutral; no runtime or hosted environment selected.

## Implemented

- Immutable domain records for Group, Company, Business, Legal Entity, Department, Employee, Job/Role, Assignment, workforce Principal Identity, Reporting Relationship and explicit Scope.
- Assignment lifecycle values aligned with the Phase 1 design baseline.
- In-memory repository adapter for unit tests and early validation.
- Provider-neutral RegistryRepository contract used by application services, with in-memory and SQLite adapters.
- SQLite development/reference persistence adapter for Group, Company, Business, Legal Entity, departments, employees, roles, assignments, planned workforce identities, reporting relationships, permission grants, approvals and audit events.
- Relational constraints and scope triggers enforce organization references, parent relationships and assignment company/group/business consistency.
- Explicit transaction boundary for compound grant/revoke/approval plus audit writes; failed transactions roll back persisted data and refresh the adapter read model.
- Registry application facade for creating Group, Company, Business and Legal Entity records and listing companies/businesses using explicit scope filters.
- Parent/group consistency checks and duplicate-ID rejection.
- Deny-by-default business-scoped access.
- Explicit Owner approval for business access grants and Owner-only revocation.
- Owner-reserved action approval constrained to registered actions and a valid business scope.
- Transactional registry-creation audit events for Group, Company, Business, Legal Entity, organization and workforce records, in addition to grants, revocations, approvals, allowed access and denied access.
- Deterministic seeding of the approved nine departments and eight central virtual employees, preserving the distinct temporary multi-assignments for EMP-003 and EMP-006.
- Separate reporting-relationship records for the approved CEO-to-director reporting baseline.
- Planned workforce principal identity records are separate from role, assignment and permission records; they contain no credentials or authentication sessions.
- Decision Registry and Policy Registry persist scoped records with evidence references, linked requirement IDs, requester/preparer/reviewer/approver fields, rationale, effective/expiry/review dates and supersession references. Decision lifecycle transitions are distinct from approval workflow records; final approve/reject transitions and policy lifecycle changes require Owner authority.
- Audit events carry UTC occurrence timestamps and correlation IDs. An operation-scoped ContextVar correlation context propagates one upstream/request ID across registry creation, access grants and governance events; nested contexts restore their parent and concurrent task contexts remain isolated. Events created outside an explicit context receive a fresh ID. SQLite applies additive schema migration and backfills timestamps for legacy audit rows without discarding existing events.
- Governance tests cover lifecycle separation, Owner controls, scope validation, versioned supersession rules, SQLite reopen durability, audit metadata, legacy schema migration and transaction rollback.
- Correlation tests verify propagation across registry/access/governance, nested-context restoration, no context leakage, and rejection of blank explicit IDs.

**Operation correlation propagation GitHub Actions verification**
- Push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45892725420 — passed.
- Runtime: Python 3.12; 36 tests passed, 0 failures, 0 errors.
- The first run exposed a missing module file during the initial commit sequence; the module was added and the subsequent complete push run passed.

**Governance increment GitHub Actions verification**
- Push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45884838643 — passed.
- Pull request run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45884844895 — passed.
- Runtime: Python 3.12; 33 tests passed, 0 failures, 0 errors.
- This remains a local SQLite development/reference implementation, not a production System of Record or deployed service.

**Current boundaries**
- Authentication provider, production database, API framework, hosting and deployment remain undecided/unimplemented.
- Full Phase 1 acceptance and Owner gate approval remain pending.

## Deliberate boundaries

- In-memory storage remains a test-only adapter. SQLite is a local development/reference adapter; it is not a production System of Record and does not select the production database provider.
- Persistence verification tests cover reopen durability, scoped grant state, approval/audit retention, cross-group relational rejection and transaction rollback.

**SQLite persistence GitHub Actions verification**
- Push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45879445964
- Pull request run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45879449949
- Runtime: Python 3.12 on GitHub Actions.
- Result: complete foundation unit-test job passed in both runs, including the new SQLite persistence tests.
- No database, hosting, authentication provider, API framework or deployment topology has been selected.
- Owner identity is represented by a development-time identifier; production identity authentication and authorization integration remain unimplemented.
- Identity registry rows are marked planned and do not instantiate live user accounts or agents. No credentials, authentication sessions, secrets or production data are created.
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

**Organization persistence verification**
- Added tests for reopen durability of departments, employees, roles, assignments, planned workforce identities and reporting relationships.
- Added tests for atomic rollback of a failed baseline seed, self-reporting rejection and database-level assignment scope integrity.
- Added an integrated Phase 1 acceptance scenario covering one company/two businesses, a Business A-scoped employee assignment, default isolation from Business B, separately approved/revoked cross-business access, Owner-reserved action approval, audit history and no fabricated Legal Entity.
- Latest GitHub Actions push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45880712601 — passed, Python 3.12, 26 tests.
- Latest GitHub Actions pull request run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45880719096 — passed, Python 3.12, 26 tests.
- The 26-test suite includes organization persistence, registry audit and the integrated Phase 1 acceptance scenario.
- No deployment or production operation is claimed, and full Phase 1 acceptance remains pending.


## Queryable Audit History — Operation Trace Verification

- Added provider-neutral audit-history filtering by correlation ID, resource type and resource ID.
- SQLite executes parameterized filters against persisted audit records and returns a stable chronological sequence; the in-memory adapter provides the same query contract.
- Exposed the query through the Foundation application facade for operation-level investigation.
- Added tests for reconstructing a single operation across Group/Company/Business records, composing operation/resource filters, empty-result behavior and audit-history survival after database close/reopen.
- GitHub Actions push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45895106712 — passed.
- Runtime: Python 3.12; 40 tests passed, 0 failures, 0 errors.
- This is a development/reference audit query capability. It does not imply a production log platform, external observability service or deployed runtime.


## End-to-End Phase 1 Operation Trace Acceptance

- Added an integrated scenario covering Group/Company/Business creation, Owner-approved business access grant, successful authorization, decision submission/review/Owner approval, and policy creation/Owner activation under one explicit correlation ID.
- Verified that audit history contains registry, access and governance events with the same correlation ID and timestamps.
- Closed and reopened the SQLite reference database, then verified the same ordered event IDs, authorization evidence and final decision/policy states persisted.
- Added a separate-operation isolation test to prove one operation's trace does not include another operation's events.
- GitHub Actions push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45895553077 — passed.
- Runtime: Python 3.12; 42 tests passed, 0 failures, 0 errors.
- This is an end-to-end automated acceptance test against the SQLite development/reference adapter, not production deployment or full Phase 1 Owner acceptance.


## Separation of Duties — Decision Workflow

- Enforced independent preparation, review and final approval in the decision lifecycle.
- The preparer is blocked from reviewing or approving the same decision.
- The reviewer is blocked from final approval; the final approver must be distinct from both preparer and reviewer.
- The Owner remains the only final decision approver/rejector.
- Reviewer identity spoofing via a mismatched reviewer_id argument is rejected; reviewer_id, when supplied, must equal actor_id.
- Added three regression tests covering self-review/self-approval, reviewer self-approval, Owner reviewer/approver collision and reviewer identity spoofing.
- GitHub Actions push run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45895854198 — passed.
- Runtime: Python 3.12; 45 tests passed, 0 failures, 0 errors.
- Production identity assurance is still pending: actor_id is not yet derived from an authenticated session or identity provider.


## Workforce Identity Lifecycle and Access Revocation

- Added provider-neutral identity lifecycle states: Planned → Provisioned → Active → Suspended → Revoked, with controlled reactivation from Suspended and no transition out of Revoked.
- Lifecycle changes require Owner authority; suspension and revocation require a reason.
- Suspension/revocation automatically revoke all active permission grants for the employee principal and write audit events.
- Suspended/revoked principals cannot obtain new business grants and are denied access even if a stale grant exists.
- Reactivation does not restore previously revoked grants; a new explicit Owner grant is required.
- SQLite persistence supports identity status updates and survives repository reopen.
- Regression tests cover lifecycle state transitions, invalid transitions, Owner-only authority, automatic grant revocation, no grant restoration, blocked new grants/access, audit evidence and persistence.
- Latest GitHub Actions run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45896703766 — Python 3.12, **50 tests passed**, 0 failures, 0 errors.
- Production authentication and trusted identity derivation remain pending; application-supplied actor IDs are not a production security boundary.


## Employee and Assignment-Aware Business Authorization

- Business access grants now reject subjects that are not registered employees.
- Grant creation and each authorization check require a qualifying active assignment for the target business. Assignment status must be Assigned, Accepted, In Progress, Pending Review or Pending Approval.
- Assignment scope is checked against the target business's group, company and business IDs; narrower company/business assignments cannot cross their boundaries.
- The referenced JobRole must exist; invalid/missing role references cannot support access.
- Owner approval remains an explicit independent requirement and cannot override assignment-scope checks.
- Legacy tests were updated to create registered employees, roles and assignments rather than relying on unregistered fixture identifiers.
- GitHub Actions run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45897492545 — Python 3.12, **52 tests passed**, 0 failures, 0 errors.
- **Open RBAC item:** no permission-by-role matrix is currently defined in the source baseline or persisted in this implementation. The code validates that an assignment's role exists but deliberately does not infer permission rights from job titles or department names. A governed role-permission mapping remains a required next increment.
- Production authentication/trusted-principal derivation remains unimplemented. This does not complete Phase 1 or authorize merge/deployment.


## Role-Permission Registry and Three-Gate Authorization

- Added a separate RolePermissionGrant domain record and repository contract, in-memory adapter storage and SQLite reference persistence.
- Added Owner-controlled application operations to create and revoke role-permission mappings.
- Each mapping binds a registered JobRole and permission identifier to an explicit Group/Company/Business scope. Mapping scope must be covered by at least one active assignment for that role.
- Authorization now requires three independent conditions: a registered employee's active assignment covers the target business; an active Owner-approved role-permission mapping for the assigned role covers the requested permission and business; and an active Owner-approved employee PermissionGrant exists for that exact business and permission.
- Owner approval of one layer cannot bypass either of the other layers. Revoking a role mapping or employee grant denies access immediately.
- Role titles and department names never imply permissions. No default permission matrix has been fabricated; all effective role-permission mappings are explicit Owner actions.
- SQLite close/reopen tests verify mapping durability and revoked-state persistence.
- GitHub Actions run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45898902585 — Python 3.12, **54 tests passed**, 0 failures, 0 errors.
- This is still a development/reference authorization implementation. Trusted production identity derivation and production authentication remain unimplemented.

## Permission Catalogue & Authority Controls

- Added `PermissionDefinition` and `PermissionStatus` domain records, repository contract and SQLite persistence.
- Exposed Owner-only registration and lifecycle operations through `FoundationApplication`.
- New permissions begin in Draft. Owner activation is required before a role mapping or employee grant may reference them. Owner-only retirement requires a reason and cannot be reversed in this increment.
- Authorization checks the active catalogue on every request. Retired or missing permissions are denied immediately, including previously mapped/granted permissions.
- Owner-reserved status is an explicit property of the catalogue entry. Such actions require a separate Owner approval for the exact business scope; permission names alone do not determine the classification.
- Added tests for non-Owner denial, Draft denial, activation, retirement, Owner-reserved approval, and catalogue persistence across SQLite reopen.
- GitHub Actions run: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45899588419 — Python 3.12, **57 tests passed**, 0 failures, 0 errors.
- Test-only permission fixtures are not production seed data. No default operational permission matrix has been approved or installed.

## Approval Authority Registry

- Added immutable `ApprovalAuthorityRule` records and `AuthorityRuleStatus` lifecycle, repository operations, SQLite schema/persistence and application facade operations.
- Rules bind an Active Owner-reserved permission to an exact registered business scope. Rules begin Draft and only the Owner may activate or retire them; retirement requires a reason.
- Only `OWNER_ONLY` approver type is supported. Attempts to register delegated/role-based approver types are rejected pending explicit Owner-approved delegation policy.
- `record_owner_approval` now requires a matching Active authority rule for the exact action and business. If independent review is required, preparer and reviewer must be registered employees and must be distinct from each other and the final Owner approver.
- Approval evidence stores preparer and reviewer IDs; SQLite adds these columns through an additive migration and persists authority rules across reopen.
- Tests cover missing/draft/wrong-scope rules, non-Owner administration, rejection of unsupported delegation, independent-review evidence and separation of duties, plus SQLite persistence.
- GitHub Actions: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45900568658 — Python 3.12, **60 tests passed**, 0 failures, 0 errors.
- Test-only authority fixtures are explicitly non-production defaults. No role-based authority matrix has been created.

## Approval Workflow & Evidence Lifecycle

- Added `ApprovalRequest` immutable record and lifecycle statuses: Draft, Submitted, Reviewed, Approved, Rejected and Withdrawn.
- Added repository contract, in-memory adapter and SQLite persistence for request state, requester/preparer/reviewer/approver identities, decision reason, evidence references and timestamps.
- Exposed create, submit, review, final decision and withdraw operations through `FoundationApplication`.
- Creation requires an Active Owner-reserved permission and matching Active business-scoped authority rule. Requester/preparer must be registered employees.
- Submission and withdrawal are requester-only; withdrawal requires a reason and is available only before a final decision. Review requires a registered reviewer independent from requester, preparer and Owner; review rejection requires a reason.
- Final approval/rejection is Owner-only. Rules requiring independent review cannot receive a final decision before Reviewed. Final approval creates the linked approval record; final rejection requires a reason.
- Direct approval-record writes are denied so the governed request lifecycle cannot be bypassed.
- Audit events cover creation, submission, review, final decision and withdrawal. SQLite reopen tests verify request status, evidence references and linked approval record persistence.
- GitHub Actions: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/45901840271 — Python 3.12, **64 tests passed**, 0 failures, 0 errors.
- Evidence references are stored as references only; referenced files are not ingested or verified in this increment. Production authentication/trusted actor derivation remains outstanding.
