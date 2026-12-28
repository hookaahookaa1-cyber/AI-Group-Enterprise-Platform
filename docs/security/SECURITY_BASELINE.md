# Security and Secrets Baseline

## Mandatory Rules

- Never commit API keys, access tokens, passwords, private keys, session cookies, or production credentials.
- Use environment variables or an approved secrets/configuration service when runtime implementation begins.
- Separate development, test, and production credentials and data.
- Apply least privilege, role-based access, business/tenant isolation and traceable accountability. Do not require multiple human actors where the Owner-only operating model has no such participants.
- Log sensitive administrative actions without logging secret values.
- Do not place personal or commercially confidential production data in test fixtures.
- Rotate and revoke exposed credentials immediately; record the incident and remediation.
- Do not enable paid plans, billing, subscriptions, or paid provider fallback without explicit Owner approval.

## Repository Hygiene

- Review staged changes before every commit.
- Keep local environment files out of version control.
- Use non-sensitive examples in `.env.example`; never include real values.
- Require controlled change, automated verification and Owner approval where reserved for changes to access control, secrets handling, approval rules and tenant boundaries; no independent human reviewer is a project prerequisite.

## Current Status

This document is a policy baseline only. No secrets manager, identity provider, production environment, or security control has yet been deployed or tested.


## Owner-Only Decision Workflow — DEC-AUTH-005

- The Owner is the sole human authority and final decision-maker. No independent human reviewer, reviewer committee or second human approval is a mandatory project-wide prerequisite.
- Foundation approval requests may proceed from Submitted directly to an authenticated Owner decision, even when legacy authority-rule records retain `independent_review_required=true`.
- Optional functional review/challenge records may be retained when useful, but they are not independent assurance and their absence does not block Owner decision.
- Preserve exact scope, authenticated actor derivation, active Owner-reserved permission and authority, evidence integrity/readback, audit transactionality, expiry/revocation, least privilege and tenant isolation.
- Never fabricate reviewer identities, signatures, qualifications or approvals. The assistant may perform cross-functional analysis and internal challenge under the Owner delegation; it must not describe this as independent assurance.
- Legal/statutory qualified-person or signatory requirements remain only where an applicable law, binding contract or regulator actually requires them; scope any such hold to the affected act.
- Repository branch protection and required automated checks remain binding; no bypass, fake review or self-approval.
- See `docs/governance/DEC-AUTH-005_OWNER_ONLY_NO_MANDATORY_INDEPENDENT_HUMAN_REVIEW.md`.


## Workforce Identity Lifecycle — Development Control

- Identity lifecycle states are modeled as Planned, Provisioned, Active, Suspended and Revoked.
- Lifecycle transitions are Owner-controlled in the current development implementation; suspension/revocation require a reason.
- Revoked is terminal. Suspended identities may be reactivated by an explicit Owner transition, but prior grants are not restored automatically.
- Suspending or revoking an identity automatically revokes all active business permission grants for its employee principal and records each revocation plus the lifecycle transition in audit history.
- Suspended/revoked identities are denied authorization and cannot receive new business grants.
- Tests verify lifecycle transitions, invalid transitions, Owner-only control, persistence across SQLite reopen, automatic grant revocation, and denial of new grants/access while suspended or revoked.
- This remains a domain-level development control. Actor IDs are still supplied by the application caller; production authentication, trusted principal derivation, secure sessions and identity-provider integration are not implemented. Planned baseline identities retain compatibility with existing development authorization tests and are not evidence of provisioned production identities.


## Business Access — Employee and Assignment Scope Enforcement

- A business access grant must target an employee present in the workforce registry; unknown employee identifiers are rejected.
- Grant creation and every access check require at least one assignment whose status is Assigned, Accepted, In Progress, Pending Review or Pending Approval, whose referenced role exists, and whose group/company/business scope covers the target business.
- Group-scoped assignments cover businesses within that group; company-scoped assignments cannot cross into another company; business-scoped assignments cannot cross into another business.
- Draft, Blocked, Completed and Cancelled assignments do not authorize access.
- An Owner-approved permission grant remains necessary and does not override employee, assignment, role-record or scope validation.
- Suspended/revoked identity denial remains an additional independent control.
- Regression tests cover unknown employees, assignment scope boundaries, explicit Owner grants, revocation and the integrated SQLite acceptance path.
- **Remaining RBAC work:** the current domain does not yet define or persist a permission-by-role matrix. Role presence is validated through the assignment, but no permission is inferred from a role title or department. Permission-specific role mappings must be explicitly governed and implemented before claiming complete RBAC enforcement.
- This is a development-domain control only. Actor identity is still caller-supplied; no production authentication boundary is claimed.

## Owner-Controlled Role-Permission Registry

- Added a separate Role-Permission Grant record; it is distinct from an employee's individual business Permission Grant.
- A role-permission mapping identifies one registered JobRole, one explicit permission identifier, one Group/Company/Business scope and the Owner approver.
- Only the Owner may create or revoke a role-permission mapping. Creation and revocation are audited.
- A mapping cannot be broader than at least one active assignment for that role. Draft, Blocked, Completed and Cancelled assignments cannot establish mapping scope.
- Effective business access now requires all three independent controls: (1) a registered employee with an active assignment covering the business, (2) an active Owner-approved role-permission mapping for the assigned role and requested permission covering that business, and (3) an active individual employee Permission Grant approved by the Owner.
- A role mapping or individual grant being revoked immediately denies the corresponding authorization; neither substitutes for the other.
- No permission is inferred from a role title, department, seniority or reporting relationship. The permission identifiers and mappings must be explicitly registered by the Owner.
- SQLite reference persistence survives close/reopen for role-permission mappings and revocation state. This remains a development control, not a production authentication boundary.
- Regression tests cover absent mappings, non-Owner mapping creation, mapping scope broader than assignment, cross-business boundaries, immediate denial after mapping revocation, audit evidence and SQLite reopen persistence.

## Permission Catalogue & Authority Controls

- Added a governed PermissionDefinition catalogue with a stable permission identifier, human-readable description, explicit Owner-reserved classification and lifecycle status: Draft, Active or Retired.
- Catalogue entries are not grants. Registering a permission creates it in Draft; only the Owner may activate or retire it. Retirement requires a reason and is terminal in this increment.
- Role-permission mappings and individual employee grants can only reference Active catalogue entries. A retired permission is denied at authorization time even if older role mappings or employee grants remain persisted.
- Owner-reserved classification is explicit catalogue metadata, not inferred from names or departments. For an Active Owner-reserved permission, an additional explicit Owner approval must exist for the exact business scope before the action is authorized.
- The catalogue is persisted by the SQLite reference adapter and tested across close/reopen. Create and lifecycle transitions produce audit events.
- No operational permission catalogue or role matrix is pre-populated for production. The entries used in unit tests are isolated test fixtures, not production defaults.
- This remains a development/reference control. Production identity authentication and trusted actor derivation remain outstanding.

## Approval Authority Registry

- Added scoped approval-authority rules linking an Active Owner-reserved permission to an exact business scope.
- Rules carry an explicit approver type, an independent-review requirement and Draft/Active/Retired lifecycle. Rule registration starts in Draft; only the Owner can activate or retire it, and retirement requires a reason.
- This increment intentionally supports only `OWNER_ONLY` approver type. Role-based or delegated approver classes are rejected; no delegated authority or approval matrix has been inferred.
- Recording an Owner approval now requires a matching Active authority rule for the exact permission and business scope.
- Where the rule requires independent review, approval evidence must include registered preparer and reviewer identities, and preparer, reviewer and final Owner approver must be three distinct principals.
- Approval records now persist preparer/reviewer evidence. SQLite applies additive nullable-column migration for existing approval rows; rule records persist across reopen. Audit events cover rule creation and lifecycle transitions.
- This is a development/reference enforcement layer. The acting Owner ID and workforce identities are still supplied at application level; production authentication and trusted-principal derivation remain outstanding.

## Approval Workflow & Evidence Lifecycle

- Added a persisted `ApprovalRequest` workflow with Draft, Submitted, Reviewed, Approved, Rejected and Withdrawn states.
- A request is created only for an Active Owner-reserved permission with an Active authority rule matching the exact business scope. Requester and preparer must be registered workforce principals.
- Only the registered requester may submit or withdraw their request. Withdrawal requires a reason and is limited to pre-final states.
- Review is performed by a registered principal distinct from requester, preparer and Owner. Reviewer rejection requires a reason and ends the request in Rejected.
- Final approval or rejection is Owner-only. If the authority rule requires independent review, the request must first reach Reviewed; preparer, reviewer and final approver remain distinct.
- Final approval creates the linked approval record and moves the request to Approved. A final rejection requires a reason. Evidence references are immutable request data and are retained with the request; this increment stores references, not the referenced files themselves.
- Direct approval-record writes are blocked. All successful approvals must pass through the request workflow, preventing a bypass of the authority lifecycle.
- Request creation, submission, review, final decision and withdrawal create audit events. Requests, evidence references and approval records persist across SQLite reopen.
- This remains a development/reference implementation; production identity authentication and trusted actor derivation are not yet implemented.


## Trusted Identity Application Wiring — Development Increment

- Added a repository-owned SQLite connection accessor and a process-local in-memory binding adapter for development/test use.
- FoundationApplication can now be configured with a provider-neutral credential verifier, expected issuer and audience; partial configuration is rejected.
- Authentication resolves the external subject to an existing PrincipalIdentity and Employee, and requires the workforce identity to be Active. No identity or Owner record is auto-created.
- Application-issued request contexts are checked by object identity within the issuing application instance; each protected call rechecks the external binding and current workforce lifecycle state. This is a development-process boundary, not a distributed session or production middleware.
- Added context-derived business authorization and approval-request create/submit/review/withdraw/final-decision entry points. These methods do not accept caller-supplied actor identifiers. Owner operations require a previously enrolled Owner principal; this increment does not bootstrap or enroll one.
- External identity binding and activation changes are Owner-only, audited, and require a pre-existing Active target PrincipalIdentity.
- Legacy actor-string APIs remain for compatibility/development and are not production entry points. Provider cryptographic verification, session persistence/revocation, API middleware, Owner enrollment/MFA and Telegram pairing remain unimplemented.
- New integration tests were added but intentionally not run under the agreed batch-testing approach.


## Trusted-Context Governance Entry Points and SoD Preservation

- Added context-derived entry points for decision creation/transitions, policy lifecycle, permission catalogue administration, approval-authority rules, role-permission mappings and individual business grants/revocations.
- Owner-only operations derive Owner authority from an already authenticated principal whose internal principal ID is the registered Owner ID; no caller-supplied actor/approver/owner string is accepted by these entry points.
- Trusted Owner principals are prevented from creating/preparing approval requests or acting as independent reviewers. Final approval additionally checks that the Owner's linked employee did not prepare or review the request.
- Decision finalization similarly checks the linked Owner employee against preparer/reviewer records before invoking the Owner-reserved transition.
- Legacy actor-string methods remain compatibility/development methods and must not be exposed as production API routes. The trusted facade remains an in-process development boundary until provider verification, durable session management, middleware, and Owner enrollment are implemented.
- Tests covering Owner self-approval and the new trusted governance entry points were added but intentionally not run.


## Trusted Owner Administrative Coverage

- Added trusted-context Owner-only entry points for role-permission mapping revocation and filtered audit-history access.
- These administrative reads/writes derive Owner authority from the authenticated enrolled Owner principal and do not accept caller-supplied actor IDs.
- Audit-history access is not exposed through the trusted facade to non-Owner principals in this increment; finer delegated audit permissions remain a governed future decision.
- Tests for this final wrapper increment are included in the Phase 1 batch and intentionally not run.


## Identity Session Lifecycle — Development/Reference Increment

- Added immutable session records with session ID, principal/employee binding, issuer/subject provenance, authentication timestamp, verified credential expiry, revocation timestamp and reason.
- Added In-Memory and SQLite session-store adapters. SQLite persists sessions and indexes them by principal/expiry; session state survives repository close/reopen.
- FoundationApplication creates a bounded session after successful credential verification and Active workforce identity resolution. Every trusted facade call checks session existence, revocation, expiry and principal/employee binding in addition to context provenance, external binding status and workforce lifecycle.
- Added self-logout revocation and Owner-only administrative revocation of another session. Administrative revocation requires a reason; both paths write audit events.
- Revocation is effective on the next protected facade call. This remains a reference implementation: no HTTP session middleware, refresh-token flow, provider back-channel logout, session listing UI or concurrent-device policy is implemented.
- Tests for self-revocation, SQLite persistence/reopen and Owner/non-Owner administrative boundaries were added but intentionally not run under the batch-testing policy.


## Workforce Lifecycle Integration with Session Revocation

- Owner suspension or revocation of a workforce PrincipalIdentity now revokes all active sessions belonging to its linked employee, in addition to the existing grant revocation and access denial controls.
- Each session revocation is audited with the lifecycle reason. Session revocation is persisted by the SQLite adapter and shared across in-memory application facades that use the same repository instance.
- Reactivation does not restore old sessions; the employee must authenticate again to establish a new session.
- A regression test for automatic session revocation on workforce suspension was added but intentionally not run.


## Owner Session Inventory and Bulk Revocation

- Added Owner-only employee-scoped session inventory, returning session metadata but never credentials or bearer secrets.
- Added Owner-only bulk revocation of all active sessions for a specified registered employee. A non-empty reason is mandatory and each revoked session creates its own audit event.
- Non-Owner session inventory and bulk-revocation attempts are denied. These controls are application-facade capabilities only; no administrative UI or API route has been selected.
- Tests for Owner-only inventory, bulk revocation and non-Owner denial were added but intentionally not run.


## Authentication Event Audit

- Successful authentication now writes an audit event linked to the created session and resolved employee.
- Credential-verification/trusted-resolution failures and workforce-lifecycle denials write generic security audit events with no credential, bearer token or raw external subject recorded.
- Failed attempts use a system actor and a generic resource reference; no automatic account lockout, rate-limit threshold or alert escalation is assumed by this increment.
- Tests for success/failure audit evidence and credential non-disclosure were added but intentionally not run.


## Framework-Neutral API Request Authentication Boundary — Development Adapter

- Added `RequestAuthenticationGuard` and immutable `AuthenticatedRequest` as a framework-neutral adapter contract. An HTTP framework may extract a credential and pass it to the guard without passing request-supplied actor, employee, Owner, reviewer, approver, role or scope identifiers as identity evidence.
- The guard delegates credential verification and principal resolution to the configured `FoundationApplication.authenticate()` boundary, then revalidates the resulting context through the application's trusted-context/session checks.
- The request actor is derived exclusively from the verified context's linked employee. The envelope stores no credential, bearer token, cookie or raw authentication payload.
- Correlation IDs are generated when absent and otherwise constrained to 1–128 safe ASCII characters. `bind()` propagates the ID through the existing operation-scoped correlation context while protected work executes.
- This increment intentionally does not choose FastAPI, Flask, Django or another framework; it does not parse HTTP headers/cookies, implement CSRF/CORS/rate limiting, create production middleware, or configure an identity provider. Legacy actor-string methods remain development/compatibility-only and must not be routed from production endpoints.
- Focused boundary tests cover actor derivation, credential non-retention, missing credentials, forged contexts, correlation validation/propagation and revalidation. Tests are included in the current batch and intentionally not run until the agreed integrated checkpoint.


## Owner Session Inventory and Bulk Revocation — Implemented Reference Controls

- Implemented Owner-only employee-scoped session inventory and reasoned bulk revocation in `FoundationApplication`.
- Inventory returns a redacted immutable summary (session/principal/employee IDs, authentication time, expiry, revocation state and reason); external issuer and subject values are withheld.
- Bulk revocation requires a non-empty reason, revokes only active sessions for the selected registered employee, and writes an audit event per revoked session. Non-Owner callers are denied.
- These are application-facade reference controls only. No production admin API/UI, provider back-channel logout, or distributed session service is implemented.
- The initial CI run exposed missing test imports and missing application methods; both were corrected in the current branch batch. The integrated workflow for the corrected head is pending; no pass result is claimed.


## Integrated Phase 1 Identity/Request Boundary Verification

- Corrected-head GitHub Actions PR run 45912028350 passed on Python 3.12 with 89 tests, 0 failures and 0 errors at commit `96d0ab192e9c8c02ced58fe187a79dbce894af19`.
- The passing suite includes trusted identity/session lifecycle, Owner session inventory and bulk revocation, redacted session summaries, and the framework-neutral request authentication boundary.
- This is automated development/reference test evidence only. It does not establish a production identity provider, HTTP middleware, secure cookie/CSRF configuration, Owner enrollment/MFA, Telegram pairing, deployment or production readiness.


## Evidence Registry — Metadata and Integrity Controls (Development Reference)

- Evidence metadata records bind an immutable evidence reference to a resource, registered uploader, original filename, declared media type, byte length, SHA-256 digest, opaque storage key and integrity status.
- Registration rejects path-bearing/control-character filenames, empty/non-byte content, unregistered uploaders and content above the configured byte limit.
- Integrity verification retrieves bytes from the injected content-store adapter and compares byte length plus SHA-256. Mismatch is recorded as `INTEGRITY_FAILED`; match is recorded as `INTEGRITY_VERIFIED`.
- These checks establish byte integrity only. They do not establish source authenticity, legal validity, truth, malware absence or evidence approval. Declared media type is not content-sniffed.
- The content-store adapter is provider-neutral. The included in-memory adapter is ephemeral and development/test-only; SQLite persists metadata, not file bytes. No production storage provider, scanner, encryption/key-management, retention policy or download endpoint is selected or implemented.
- Existing approval evidence references remain opaque and backward-compatible; legacy references are not silently promoted to verified file evidence.


## Approval Evidence Linkage Controls

- Registered `evidence://` references may be attached only by the approval requester while the request is Draft.
- Attachment requires a registered evidence record whose uploader is the requester, whose target is the exact approval request, and whose integrity status is `INTEGRITY_VERIFIED`.
- Submission, independent review and final Owner decision re-check registered evidence status and target binding. Missing, failed or unverified registered evidence blocks progression.
- Legacy external references remain opaque and backward-compatible; they are not treated as verified files.
- This control checks registry metadata and the most recently recorded integrity result. It does not make underlying storage immutable or re-hash content automatically at each workflow transition; production storage immutability/versioning remains a separate control.


## Approval Evidence Requester Ownership

- At submission, review and final decision, every registered evidence reference must be integrity-verified, bound to the exact approval request and uploaded by the registered requester.
- The same ownership rule is enforced even if a caller attempts to insert an evidence reference through the legacy request-creation parameter rather than the explicit attach workflow.
