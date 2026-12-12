# TIA PostgreSQL Persistence Work Package — Technical Plan and Execution Record

**Date:** 2026-12-11  
**Tracking issue:** #1327  
**Status:** Initial Trade Request slice and subsequent business-repository PostgreSQL rollout are CI-accepted through #1360; Agent/Runtime persistence and Foundation audit consistency remain open under #1329/#1358  
**Scope:** TIA non-production MVP persistence only

## 1. Objective

Add a generic PostgreSQL persistence adapter for TIA without changing business rules, authorization semantics, D03 ownership, or the existing SQLite reference/test path.

The migration is incremental. SQLite remains available until each repository family has equivalent conformance evidence. PostgreSQL is accessed through a generic driver and platform-owned contracts; TIA must not depend on Supabase-specific SDKs or services.

## 2. Verified baseline

- The repository's current mainline includes commit `b3071e75ecd607711fbca7cedb32856bfe8d5649` (DEC-PROGRAM-002 documentation merge).
- The existing TIA Operational Acceptance workflow is scoped to request, operational-analysis, reporting and API test files. It installs the project with `.[test]` and does not currently provision PostgreSQL.
- The TIA request repository (`src/tia/requests/sqlite_repository.py`) accepts a caller-managed `sqlite3.Connection`, creates `tia_trade_requests` itself, and stores a JSON text snapshot plus indexed scope/status/version columns.
- The TIA offer repository (`src/tia/offers/sqlite_repository.py`) follows the same caller-managed SQLite pattern and adds a business/request/counterparty/source uniqueness constraint.
- `TIAApplication` currently imports and annotates multiple concrete SQLite repository classes. Persistence portability therefore requires a composition/typing seam, not only a new SQL driver.
- The Group platform has `UnitOfWorkFactoryPort` and a SQLite reference implementation in `src/ai_group_platform/unit_of_work.py`. The UoW port intentionally exposes repositories, not raw connections. Its current transaction implementation is SQLite-specific and uses `BEGIN IMMEDIATE`; PostgreSQL semantics must be implemented and tested separately.
- The existing Supabase project `AI-Group-W1-Test` is PostgreSQL 17.12.0.002. Its recorded application migrations are W1-only (`w1_s1_s2_test_schema`, `w1_s1_s2_schema_evolution`, `w1_s1_s2_test_cleanup`). No TIA application tables were found. This project is not modified by this work package.

## 3. Preliminary TIA persistence inventory

The following concrete SQLite consumers were identified in repository search. This is an initial inventory, not yet a complete repository-by-repository audit:

### TIA repositories / services
- `src/tia/requests/sqlite_repository.py` — trade requests.
- `src/tia/companies/sqlite_repository.py` — counterparties.
- `src/tia/evidence/sqlite_repository.py` — TIA evidence associations/references (not D03 evidence masters).
- `src/tia/discovery/sqlite_repository.py` — discovery candidates.
- `src/tia/offers/sqlite_repository.py` — supplier offers.
- `src/tia/outreach/sqlite_repository.py` — RFQ drafts/lifecycle.
- `src/tia/analysis/repository.py` — commercial analysis records.
- `src/tia/analysis/risk_repository.py` — risk reviews.
- `src/tia/reporting/sqlite_repository.py` — TIA reports.
- `src/tia/research_integration/link_repository.py` — immutable TIA request-version to D03 project-version links; TIA-owned link only, D03 remains canonical for research records.
- Additional direct SQLite use appears in TIA agent/runtime/audit components and must be inventoried before declaring the migration complete.

### Cross-cutting composition
- `src/tia/application.py` currently names concrete SQLite repositories in imports and constructor annotations.
- Existing Group Unit-of-Work contracts are a candidate reference for transaction lifecycle, but the TIA adapter must not assume Foundation audit storage shares the same PostgreSQL transaction unless the composition explicitly proves a shared transaction boundary.

## 4. Chosen first vertical slice: Trade Requests

Trade Requests are the first adapter slice because they are foundational to downstream discovery, offers, analysis and reporting, and the repository already has explicit version and exact-Business operations.

The first implementation must:
1. Define a repository Protocol independent of `sqlite3` and psycopg.
2. Preserve the existing domain model and JSON serialization semantics, including Decimal values encoded as decimal strings.
3. Keep scope, creator and request identity immutable across updates.
4. Preserve exact-Business filtering and deterministic ordering.
5. Preserve optimistic concurrency using a conditional update on the expected version.
6. Map PostgreSQL uniqueness/constraint failures into the existing domain exceptions without leaking driver exceptions through the application boundary.
7. Accept a caller-managed PostgreSQL connection/transaction; repository methods must not commit or roll back.
8. Use explicit, versioned migrations rather than creating tables in repository constructors.
9. Run the same repository conformance cases against SQLite and PostgreSQL.

## 5. PostgreSQL design constraints

- Use a generic PostgreSQL driver (candidate: psycopg 3) behind an optional dependency extra; do not couple repository code to Supabase.
- Use PostgreSQL parameter binding (`%s` for psycopg) and never interpolate user-controlled values into SQL.
- Keep JSON as portable JSON text initially unless query/index requirements justify JSONB. Do not introduce vendor-specific features merely because they are available.
- Keep Decimal values exact; no float conversion.
- Make transaction ownership explicit and caller-managed.
- Use conditional writes / row counts for optimistic concurrency. Add a concurrency test using separate database connections.
- Treat a lost COMMIT acknowledgement as UNKNOWN until reconciled; never blindly retry a non-idempotent write.
- Do not introduce RLS policies, grants, auth claims or new permissions as part of this repository slice. Application authorization remains in the trusted TIA/Foundation boundary.
- Keep D03 ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding and ResearchReport canonical in D03. No duplicate TIA research masters.

## 6. Test plan

### Shared conformance tests (both adapters)
- create then get round-trip (all fields populated, including Decimal, enum, optional fields and tuples);
- duplicate request ID;
- exact Business get/list isolation;
- deterministic list order and limit boundaries;
- reject non-v1 creates;
- immutable scope and creator on update;
- expected-version mismatch and concurrent stale update;
- transaction rollback leaves no row;
- repository does not commit caller-owned transaction.

### PostgreSQL-specific integration tests
- use a disposable PostgreSQL service in CI with synthetic fixtures;
- verify migrations from an empty database and migration re-application behavior;
- run concurrent updates from independent connections and assert exactly one expected-version write succeeds;
- verify uniqueness and transaction rollback;
- verify SQL parameterization with hostile-looking input treated as data;
- cleanly isolate each test schema/database and never point tests at the Supabase W1 project.

### Regression
- retain current TIA request/API/operational/report acceptance tests on SQLite;
- add PostgreSQL adapter conformance to a dedicated CI job;
- do not claim baseline or adapter acceptance until CI evidence is available.

## 7. Sequencing

1. Complete inventory of TIA SQLite repositories, service imports, composition and cross-store transaction boundaries.
2. Define repository Protocol and shared conformance fixture for Trade Requests.
3. Implement PostgreSQL Trade Request repository + versioned migration.
4. Add disposable PostgreSQL CI service and run both adapter suites.
5. Review and accept the vertical slice.
6. Extend the same pattern to Counterparties, Discovery, Evidence associations, Offers, RFQ, Commercial Analysis, Risk, Reports and D03 link references in dependency order.
7. Only after repository migrations and CI pass, consider applying the reviewed TIA migrations to the already-existing W1-Test project as a bounded integration experiment. This requires a separate explicit migration/deployment step and does not imply production readiness.

## 8. Explicit non-claims

This plan does not claim:
- TIA currently runs on PostgreSQL;
- PostgreSQL concurrency, rollback or restore tests have passed;
- a TIA schema has been deployed to Supabase;
- identity, authorization, audit, W1 or production gates are accepted;
- live suppliers, buyers, external research providers or outreach are enabled.


## 9. Accepted first vertical slice — 2026-12-11

The Trade Request adapter slice has been implemented on branch `feat/tia-postgres-request-adapter` and validated with:

- A driver-independent `TradeRequestRepository` Protocol and shared domain exceptions.
- PostgreSQL and SQLite adapters using one driver-neutral JSON codec.
- A versioned PostgreSQL migration for `tia_trade_requests`.
- Shared behavioral conformance tests executed against both SQLite and disposable PostgreSQL 17.
- PostgreSQL-specific tests for independent-connection optimistic concurrency, rollback, uniqueness and parameter binding.
- TIA application composition accepts the repository Protocol for Trade Requests.
- TIA Operational Acceptance regression suite.

Latest validation on PR head `52f4065d93a6a198de545cd8497107765e3ccacc`:
- PostgreSQL + SQLite request persistence suite: **31 passed**.
- TIA Operational Acceptance: **42 passed, 1 warning**.
- No TIA schema was applied to Supabase; no production deployment occurred.

This acceptance is limited to the Trade Request vertical slice. It does not mean all TIA repositories are PostgreSQL-ready and does not provide a migration runner or cross-store atomicity between TIA and Foundation audit. Those remaining items, along with the full repository inventory and remaining repository families, are tracked in [#1329](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/1329).


## 10. Current execution record — 2026-12-11 14:08 UTC

The following bounded slices are merged to `main`; each has PostgreSQL 17 + SQLite shared conformance and TIA/enterprise regression evidence:

| Slice | Merged PR | Accepted scope |
|---|---:|---|
| Trade Requests | #1328 | Provider-neutral request repository, PostgreSQL adapter/migration, concurrency and shared conformance |
| PostgreSQL migration runner | #1333 | Ordered/checksummed migration history, drift/ahead checks, atomic apply and verification |
| PostgreSQL Unit of Work | #1336 | Exact shared-connection registration, transaction owner, COMMITTED / ROLLED_BACK / UNKNOWN |
| Counterparties | #1339 | Provider-neutral port, SQLite/PostgreSQL adapters |
| Discovery | #1342 | Provider-neutral port, SQLite/PostgreSQL adapters |
| TIA evidence associations | #1345 | TIA-owned evidence association persistence only; no D03 master duplication |
| Supplier Offers | #1347 | Provider-neutral port, Decimal-safe codec, PostgreSQL adapter and optimistic versioning |
| RFQ drafts | #1349 | Provider-neutral port and draft-only PostgreSQL persistence; no dispatch |
| Commercial Analysis + Risk Reviews | #1351 | Immutable analysis snapshots and human-entered risk review persistence |
| TIA Reports | #1353 | Full structured report and rendered Markdown persistence |
| Operational Assessments | #1355 | Versioned readiness history, module fingerprints and provenance |
| D03 project-version links | #1357 | TIA-owned immutable request-version ↔ D03 project-version references only |
| Verification checks | #1360 | Criterion-level human-reviewed evidence checks |

Latest focused PostgreSQL persistence CI for Verification: **311 passed**. TIA Operational Acceptance: **42 passed, 1 existing Starlette/httpx deprecation warning**. Final Enterprise Batch Acceptance: **1,034 passed, 0 failures, 0 errors, 0 skips**.

### Remaining bounded work

- #1358: TIA Agent/Runtime stores, complete direct SQLite/constructor-DDL/composition census, and cross-store Foundation audit/outbox/reconciliation proof.
- TIA AgentTask leases, ToolInvocation idempotency, ModelInvocation lifecycle, ModelUsage reservation/outbox, ProviderUsage reconciliation and usage-overrun stores remain separate state machines. They must not be flattened into ordinary CRUD repositories or one generic audit outbox.
- No claim of cross-database atomicity: the accepted PostgreSQL UoW only composes repositories sharing one exact PostgreSQL connection. Foundation identity/authorization/audit and TIA business stores are not yet proven to share that same transaction topology.
- No TIA migration has been applied to Supabase or production. No live runtime, model provider, external outreach, Telegram, paid resource or production cutover is enabled by these merges.

This execution record does not close #1329, W0, W1 or #521 and does not waive any reserved Owner decision or production gate.


## 11. Agent/Runtime PostgreSQL boundary — current-main review 2026-12-11

The detailed source-backed store/event/failure matrix is maintained in [FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md, Section 12](FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md#12-tia-agentruntime-transaction-and-event-class-matrix--current-main-review-2026-12-11).

### Findings accepted for the next implementation increment

- TIA task leases and tool invocation claims must share one transaction because the exact worker/attempt/fencing generation is revalidated inside the same transaction as the unique effect claim. The downstream effect remains outside that transaction; UNKNOWN must never trigger blind replay.
- Model invocation lifecycle, LOCAL/FREE model quota, provider usage, reconciliation and Owner-approved overrun are distinct state machines. Their source records and audit event classes must remain distinct.
- Model-usage and reconciliation/provider-usage relays already implement deterministic event identity, append-or-confirm and source acknowledgement after confirmation. These are two-boundary protocols, not cross-database atomicity.
- The strict current SQLite workforce composition and overrun approval revalidation require Foundation repositories to share the exact SQLite connection with TIA state. The accepted PostgreSQL UoW only composes repositories on one exact PostgreSQL connection; it does not bridge SQLite and PostgreSQL.
- No end-to-end Foundation-event-to-witness bridge is established by TIA relay success. W1 GAP-06/GAP-07 review remains a separate Architecture/Security gate.

### Delivery disposition

No Agent/Runtime PostgreSQL adapter or cutover is safe until a provider-neutral task+tool transaction composition and a compatible Foundation workforce/identity/approval boundary are demonstrated, with the outbox failure matrix passing on PostgreSQL 17 and SQLite. Do not close #1358 by merely adding CRUD adapters. The existing business repository slices through #1360 remain accepted and independent of this blocker. No Supabase or production migration/runtime activation is authorized.


## 12. Foundation workforce port — completed implementation slice

PR #1364 merged as `49a75270bec4f8a1c2b3f7d5228883366e93cbce`. Added the provider-neutral `FoundationWorkforcePort` and repository-backed reference adapter, moved TIA candidate resolver's employee/identity reads and exact assignment checks behind that boundary, and added tests for immutable records, missing/ambiguous identity, exact scope hierarchy, role filtering and duplicate active assignments.

CI evidence on the corrected PR head: **TIA Agent Runtime 172 passed**; **Final Enterprise Batch Acceptance 1,034 passed, 0 failures, 0 errors, 0 skipped**. An earlier attempt failed on a lightweight test fixture lacking `identity_id`; that was corrected before the successful run.

This does not supply a PostgreSQL Foundation adapter or resolve shared-transaction composition. The next bounded slice must define the Foundation authorization/audit/approval transaction participant contract and the shared connection/transaction identity expected across Foundation, capability, task and invocation repositories. No runtime cutover is approved by this merge.


## 13. Workforce port composition follow-up — PR #1366

PR #1366 merged as `ad2a34a5428f015f46f68d0da56a9b85d624a8fc`.

- Extended `FoundationWorkforcePort` with a caller-owned transaction read-model refresh operation; the SQLite reference adapter fails closed if a cached read cannot be refreshed inside the active transaction.
- Removed direct Foundation repository-object dependence from TIA candidate resolution and its principal/assignment collaborators. The runtime composition now constructs one port and preserves exact shared-connection identity checks.
- Added `AgentCapabilityProfilePort` for the profile and capacity operations used by governed task claims.
- Added and wired Foundation workforce port contract tests into the TIA Agent Runtime workflow.

**Validation on the exact merged PR head:** TIA Agent Runtime **181 passed** (run [48814781490](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781490)); Final Enterprise Batch Acceptance **1,034 passed, 0 failures, 0 errors, 0 skips** (run [48814781517](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781517)); Project Activity Ledger **SUCCESS** (run [48814781404](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781404)).

This is still the SQLite reference composition. It does not supply a Foundation PostgreSQL adapter, a cross-store coordinator, or Agent/Runtime PostgreSQL cutover. The next implementation slice must establish the provider-neutral Foundation authorization/session/approval transaction participant boundary and prove its exact relationship to task leases, tool invocation and audit delivery without merging distinct event classes or weakening W1 controls. #1358 and #1329 remain open.


## 14. Foundation usage-overrun approval participant — PR #1368

PR #1368 merged as `95dc237167696398266852c36ab436c61bce0eed`.

- Added `FoundationProviderUsageOverrunApprovalPort` with exact connection identity, artifact lookup and live verification operations.
- Added the repository-backed reference adapter; it refreshes Foundation's read model before returning the artifact, rejects a verifier bound to a different repository, and fails closed when refresh is unavailable.
- Refactored `FoundationOwnerFinancialApprovalVerifier` to use the port and expose its connection to the TIA settlement stores.
- Updated SQLite reconciliation and usage-overrun stores to validate the exact approval participant connection, retaining a compatibility fallback for older reference revalidators.
- Settlement-time approval revalidation continues to use the caller-owned exact SQLite transaction. Initial verification may use the Foundation verifier's own bounded read transaction.

**Exact-head validation:** TIA Agent Runtime **204 passed** (run [48816645131](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645131)); TIA Reconciliation **79 passed** (run [48816645123](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645123)); Final Enterprise Batch Acceptance **1,034 passed, 0 failures, 0 errors, 0 skips** (run [48816645246](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645246)); Project Activity Ledger **SUCCESS** (run [48816645043](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645043)).

This remains a SQLite reference implementation, not a Foundation PostgreSQL adapter or runtime cutover. Workload authentication/session still needs its own provider-neutral boundary; W1 audit/completeness gates remain independent. #1358 and #1329 remain open.


## 15. Foundation workload authorization port — PR #1370

PR #1370 merged as `c9cc9e4aa97974d7af2f1589a0d4c1460ef5ddc4`.

- Added `FoundationWorkloadAuthorizationPort` for workload credential authentication, scoped permission checks and temporary-session revocation.
- Refactored the TIA capability authorizer, model-usage actor resolver and provider-usage-overrun authorizer to depend on the port rather than the concrete `FoundationApplication` type.
- Added structural-port validation and tests proving TIA can authorize through a non-`FoundationApplication` implementation while preserving authenticate → exact-scope authorization → revoke order.

**Exact-head validation:** TIA Agent Runtime **206 passed** (run [48817428257](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428257)); Final Enterprise Batch Acceptance **1,034 passed, 0 failures, 0 errors, 0 skips** (run [48817428192](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428192)); Project Activity Ledger **SUCCESS** (run [48817428218](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428218)).

This port is not a transaction coordinator. Foundation retains transaction ownership for replay consumption, session creation/audit, permission checks and session revocation. No atomicity with task claims is claimed; no Foundation PostgreSQL adapter or Agent/Runtime cutover is implemented. W1 GAP-06/GAP-07 remains open. #1358 and #1329 remain open.


## 16. Provider-neutral AgentTaskStore port — PR #1372

PR #1372 merged as `78a0e6bd2cca1e31714d6e5aea1ccf028f871fc3`.

- Added `AgentTaskStore` as the provider-neutral task/lease/state contract.
- Exposed `.connection` from `SQLiteAgentTaskStore` and retained `.db` compatibility.
- Changed `TIAAgentTaskWorker` to depend on the protocol.
- Changed fenced invocation validation to use the task-store connection port first, with legacy fallback.
- Added structural tests for a connection-port-only lease validator in the atomic task-lease + tool-effect claim.

**Exact-head validation:** TIA Agent Runtime **230 passed** (run [48818679121](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679121)); Governed Tool Broker **54 passed** (run [48818679199](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679199)); Governed Provider Integration **72 passed** (run [48818679152](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679152)); Final Enterprise Batch Acceptance **1,034 passed, 0 failures, 0 errors, 0 skips** (run [48818679314](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679314)); Project Activity Ledger **SUCCESS** (run [48818679254](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679254)).

This does not add PostgreSQL task or invocation persistence. The next slice is the PostgreSQL implementation of task/attempt state and fenced tool invocation over one exact PostgreSQL connection, while preserving no-blind-replay and UNKNOWN semantics. Strict governed runtime activation remains blocked on Foundation workforce/capability transaction participation and W1 acceptance. #1358 and #1329 remain open.


## 17. Foundation identity/session PostgreSQL adapter slice — 2026-12-11 22:18 UTC

PR #1385 merged as `70868e78542a676c5a8b5e076184f8d4f6251e2e`.

- Implemented PostgreSQL Foundation external identity binding and identity session stores using the shared migration runner.
- Exact schema verification now covers column count/names/types/nullability/defaults, key constraints, session index definition/count, absence of foreign keys/triggers, and existing-row invariants.
- Preserved additive legacy `csrf_token_digest` migration and caller-owned CRUD transaction boundaries.
- PostgreSQL 17 disposable conformance: **376 passed** (run [48887555693](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555693)). Final Enterprise Batch Acceptance succeeded (run [48887555576](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555576)); Project Activity Ledger succeeded (run [48887555666](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555666)).

### Next implementation increment

1. Implement PostgreSQL Foundation permission-check and audit transaction participants against the existing source-backed contracts. Keep session creation/revocation, permission decisions and audit append within the required exact caller-owned transaction; do not add permissions or change policy.
2. Add PostgreSQL Foundation workforce and capability-profile stores, then prove all required participants can join the same physical PostgreSQL connection/Unit-of-Work.
3. Complete direct and indirect SQLite call-site census, including runtime composition and event-class-specific outboxes/relays.
4. Only after those contracts and W1 Architecture/Security conditions pass, consider a separate runtime-composition proposal. No cutover is implied by PR #1385.

**Explicit non-claims:** identity provider cryptography/credential issuance, Foundation permission policy, cross-store audit atomicity, PostgreSQL workforce/capability composition, Agent/Runtime activation, W1 acceptance and production readiness are not delivered by this slice.


## 18. Foundation audit participant and scope authorization atomicity — 2026-12-11 22:25 UTC

PR #1386 merged as `d2bcf026793a284dd9d7dd795edb2169a90d8dd3`.

- Added `PostgreSQLFoundationAuditStore` with exact legacy-compatible audit schema semantics and caller-owned transaction participation.
- Verified exact same-connection Unit-of-Work commit/rollback behavior. PostgreSQL 17 conformance: **397 passed** (run [48888337696](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337696)). Final Enterprise Batch Acceptance [48888337648](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337648) and Project Activity Ledger [48888337672](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337672) succeeded.
- Scoped grant/revoke state change and audit append are now atomic under the repository transaction. Append rejection and append-then-error regression tests confirm rollback of both sides.
- Authorization audit appends use repository transaction ownership for standalone and caller-owned transactions.

### Next implementation increment

1. Implement a provider-neutral Foundation authorization read snapshot/port for exact Group/Company/Business scope checks; the PostgreSQL adapter must read the required records from one consistent snapshot and preserve all existing assignment, role-permission, active-grant, identity-status and Owner-approval gates.
2. Add PostgreSQL workforce and capability-profile stores and prove same-connection Unit-of-Work composition with identity/session/audit participants.
3. Do not compose a PostgreSQL FoundationApplication or switch TIA runtime until the complete registry/authorization transaction boundary and W1 Architecture/Security conditions are satisfied.

**D02 boundary:** typed append acknowledgement, stable retry identity, exact-event read-back and complete-history proofs remain open. No permission policy or permission catalogue changes are included.


## 19. Scoped authorization read port — 2026-12-11 22:28 UTC

PR #1388 merged as `debaf5464e96ee5ae197c8336e431d4460188863`.

- Provider-neutral `FoundationAuthorizationReadPort` and immutable `ScopeAuthorizationSnapshot` are now defined.
- In-memory/SQLite reference repository returns deterministic facts; `require_scope` applies the existing authorization rules from the snapshot without changing scope matching, grant semantics, identity status or Owner approval policy.
- Exact-head conformance: **399 passed** (run [48889044768](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044768)); Final Enterprise Batch [48889044790](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044790) and Project Activity Ledger [48889044796](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044796) succeeded.

### Next implementation increment

1. Implement PostgreSQL Foundation workforce directory/assignment/principal read and write adapters over the canonical authorization schema; the Group Agent Capability Repository is now available in PostgreSQL.
2. Prove the complete same-connection Unit-of-Work across Foundation identity binding/session, authorization snapshot, audit, workforce assignments/principals and Group capability profiles.
3. Implement full Foundation RegistryRepository/Application composition and test read/write authorization and audit behavior against PostgreSQL before any runtime selection.
4. Keep data migration/reconciliation, SQLite cutover and production activation separate until the full dependency census and W1 Architecture/Security conditions are satisfied.


## 20. PostgreSQL scoped authorization read adapter — 2026-12-11 22:34 UTC

PR #1390 merged as `eb4953606f499a4ea4fa8f4e39986ea08ef897d8`.

- Implemented the PostgreSQL scoped-authorization schema baseline and read-only `PostgreSQLFoundationScopedAuthorizationStore`.
- Snapshot retrieval is one SQL statement and returns deterministic Group/Company/Business scope, permission definition, employee, assignments/roles/departments, role permissions, grants, identity state and exact Owner approval facts.
- Composite FKs enforce hierarchy; schema drift fails closed. Audit appends share the same exact psycopg connection and caller-owned Unit-of-Work.
- PostgreSQL 17 conformance: **407 passed** (run [48890088151](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088151)); Final Enterprise Batch [48890088059](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088059) and Project Activity Ledger [48890088119](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088119) succeeded.

### Next implementation increment

1. Implement PostgreSQL Foundation write repositories/ports for the canonical organization registry and workforce/authorization tables so the new read schema can be populated through governed application writes, not manual SQL.
2. Add the PostgreSQL capability-profile store and prove exact same-connection UoW across identity binding/session, authorization snapshot, workforce/capability and audit participants.
3. Implement full Foundation RegistryRepository/Application composition and test read/write authorization and audit behavior against PostgreSQL before any runtime selection.
4. No data cutover or production activation until data migration/reconciliation, complete direct/indirect SQLite census, recovery, and W1 Architecture/Security gates pass.


## 21. Group PostgreSQL Agent Capability Repository — 2026-12-11 22:42 UTC

PR #1392 merged as `8c9236ce216d4cdea1c08e4796a2bae0a0db09f3`.

- Added PostgreSQL persistence for Group Agent Capability Profiles, immutable versions and task reservations.
- Preserved caller-owned transaction semantics and same-connection UoW enlistment. Profile row locks serialize capacity checks and task reservation writes.
- PostgreSQL conformance: **416 passed** (run [48891043852](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043852)); Final Enterprise Batch [48891043882](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043882) and Project Activity Ledger [48891043836](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043836) succeeded.

### Next implementation increment

1. Implement PostgreSQL Foundation workforce directory, assignment and principal read/write adapters using the canonical authorization tables from PR #1390.
2. Prove same-connection UoW across Foundation identity/session, authorization snapshot, audit, workforce assignments/principals and Group capability profiles.
3. Build Foundation RegistryRepository/Application composition and run complete read/write acceptance against PostgreSQL; no production runtime selection or data cutover yet.


## 22. PostgreSQL Foundation Workforce Port — 2026-12-11 22:48 UTC

PR #1393 merged as `607b4b2b8cb852512d5c4a9d73a1759a5aa6e899`.

- Added PostgreSQL implementation of FoundationWorkforcePort over the canonical PostgreSQL Group/Company/Business, Employee, Assignment, Job Role and Principal Identity tables.
- Enforces exactly one active assignment at exact Business scope and allowlisted role; principal resolution requires exactly one identity.
- Read methods own a short transaction only when idle and join caller-owned transactions. PostgreSQL Agent Capability Repository standalone reads now close their own read transaction.
- PostgreSQL conformance **422 passed** (48891536780); TIA Agent Runtime, Final Enterprise Batch Acceptance and Project Activity Ledger all succeeded (48891536676, 48891536697, 48891536695).

### Next implementation increment

1. Complete remaining Foundation PostgreSQL persistence for Legal Entities, Reporting Relationships, Authority Rules, Approval Requests, Evidence/Governance records and other RegistryRepository surfaces.
2. Compose the full PostgreSQL Foundation RegistryRepository/Application over the accepted stores and verify all methods against the provider-neutral contract.
3. Run full Foundation/TIA governed task-claim and authorization acceptance through one exact-connection UoW; no runtime cutover until data migration/reconciliation, full SQLite census and W1 Architecture/Security gates pass.


## 23. PostgreSQL Foundation workforce and authorization writes — 2026-12-11 22:55 UTC

PR #1394 merged as `c4142b2ae55806c9122203f5a8ca741da7dfc320`.

- Implemented caller-owned PostgreSQL writes for Group/Company/Business, departments, employees, job roles, assignments, principal identities, permission catalogue, role permission mappings, grants and approval records.
- Scoped grant/revoke precondition reads now execute inside the same transaction as the mutation and audit append. PostgreSQL row locks protect exact scope, permission and grant facts during those writes.
- Proven one same-connection UoW across identity binding/session, authorization snapshot, audit, workforce repository/read port and Group capability store. Both commit and rollback paths pass.
- PostgreSQL conformance **429 passed** (48892699552); Final Enterprise Batch Acceptance **SUCCESS** (48892699649); Project Activity Ledger **SUCCESS** (48892699709).

### Next implementation increment

1. Complete remaining PostgreSQL Foundation persistence: LegalEntity, ReportingRelationship, AuthorityRule, ApprovalRequest, evidence/governance and remaining RegistryRepository records.
2. Compose the full PostgreSQL Foundation RegistryRepository/Application and prove provider-neutral contract parity.
3. Run full governed TIA task claim and authorization acceptance on the same UoW. No data migration/cutover or production activation until reconciliation, full SQLite census and W1 Architecture/Security gates pass.


## 24. PostgreSQL Foundation governance records completed — 2026-12-12

PR #1395 merged as `109a0b574476d1f4bc8b5434e458dbce7241cb72`.

- Legal entities and reporting relationships persisted with PostgreSQL constraints.
- Authority rules and Business/Company/Group approval requests support create/update; verification snapshot reads request, approval, permission, authority rules and Owner identity together.
- Company-scoped approval requests enforce Company/Group exact-scope integrity.
- Same-connection UoW rollback spans governance, workforce, identity/session, capability and audit participants.
- PostgreSQL 17 conformance **433 passed** (48921628449); Final Enterprise Batch Acceptance **SUCCESS** (48921628360); Project Activity Ledger **SUCCESS** (48921628446).

### Next implementation increment

1. Complete the remaining RegistryRepository methods: permission-catalogue update and ProviderUsageOverrunApproval create/update/read semantics.
2. Complete the direct/indirect SQLite persistence census and compose the PostgreSQL Foundation RegistryRepository/Application over all canonical participants; prove provider-neutral contract parity.
3. Run full governed TIA task-claim and authorization acceptance on the same UoW. No migration/cutover or production activation until data reconciliation, full SQLite census and W1 Architecture/Security gates pass.


## 25. PostgreSQL Foundation evidence/decision/policy/audit persistence completed — 2026-12-12

PR #1396 merged as `e21aee9efffab72ff49d9321e652adc457bfea16`.

- EvidenceRecord metadata create/read/update with immutable source, uploader and content-digest fields; content bytes remain an external storage responsibility.
- DecisionRecord and PolicyRecord persistence/read-back and lifecycle update methods.
- DecisionPolicyService now resolves scope, decision, policy and Owner employee identity through provider-neutral repository reads, preserving its existing state machine and Owner-separation rules.
- Parameterized audit history filters and deterministic ordering.
- Same-connection UoW rollback proven across evidence, decisions, policies and audit.
- PostgreSQL 17 conformance **437 passed** (48922274275); Final Enterprise Batch Acceptance **SUCCESS** (48922274268); Project Activity Ledger **SUCCESS** (48922274250).

### Next implementation increment

1. Complete the direct/indirect SQLite persistence census and compare every FoundationApplication dependency with the PostgreSQL RegistryRepository method surface.
2. Compose the full PostgreSQL Foundation RegistryRepository/Application and prove provider-neutral contract parity, including exact same-connection identity, authorization, audit, capability/workforce, task and effect participants.
3. Execute governed TIA task-claim and authorization acceptance through the composed UoW. No migration/cutover or production activation until data reconciliation, complete SQLite census and W1 Architecture/Security gates pass.


## 26. Current PostgreSQL RegistryRepository method coverage completed — 2026-12-12

PR #1397 merged as `ab191d3ddf98af6f6e79dce4836d7fd275e0cffe`.

- Added PostgreSQL ProviderUsageOverrunApproval create/read/update, with exact Business/Group/Company binding, Draft-request attachment, immutable financial/binding fields, row locking and compare-and-swap state transitions.
- Approval activation re-reads the exact approved request, independent reviewer, matching approval record, active Owner-reserved permission and active OWNER_ONLY rule. Revocation requires validated timestamp and reason.
- ProviderUsageOverrunApprovalVerifier now uses provider-neutral artifact/business read methods and supports psycopg transaction ownership without changing SQLite behavior.
- Implemented permission catalogue update, closing the last missing method in the current RegistryRepository protocol.
- PostgreSQL 17 conformance **442 passed** (48922929694); Final Enterprise Batch Acceptance **SUCCESS** (48922929676); Project Activity Ledger **SUCCESS** (48922929737).

### Next implementation increment

1. Refactor EvidenceRegistryService, PermissionGovernanceMixin, ApprovalWorkflowMixin and IdentityLifecycleService to consume provider-neutral read ports instead of in-memory collections.
2. Refactor FoundationApplication and TIA workforce candidate verification, then complete the direct/indirect SQLite persistence census.
3. Compose full PostgreSQL FoundationApplication and prove same-connection identity, authorization, audit, workforce/capability, task and effect participation. No data migration/cutover or production activation until reconciliation and W1 Architecture/Security gates pass.


## 27. RegistryService provider-neutral read-port increment completed — 2026-12-12

PR #1398 merged as `77260fac8de916caf12fd6dd61eab1aa81fea393`.

- Removed dictionary attributes from the RegistryRepository protocol and introduced typed read methods for legal entities, departments, roles, assignments, identities and identity listing by employee.
- PostgreSQL and in-memory adapters implement the new reads.
- RegistryService now validates group/company/business, employee, department, role, assignment and identity preconditions through repository methods; its PostgreSQL integration test passes.
- PostgreSQL conformance **443 passed** (48923338369); Final Enterprise Batch Acceptance **SUCCESS** (48923338379); Project Activity Ledger **SUCCESS** (48923338307).

### Next implementation increment

1. Refactor PermissionGovernanceMixin, ApprovalWorkflowMixin and IdentityLifecycleService to consume provider-neutral read ports.
2. Refactor FoundationApplication and TIA workforce candidate verification, then complete direct/indirect SQLite census.
3. Compose full PostgreSQL FoundationApplication and prove exact same-connection identity, authorization, audit, workforce/capability, task and effect participation. No migration/cutover until reconciliation and W1 Architecture/Security gates pass.


## 28. EvidenceRegistryService provider-neutral read-port increment completed — 2026-12-12

PR #1399 merged as `2ee981ba140672d3c4907f8d41b99634ca33e0ea`.

- Added approval-request lookup and filtered evidence metadata listing to the provider-neutral repository contract.
- EvidenceRegistryService now uses read ports for supported resource types, registered uploader, duplicate detection, evidence retrieval and orphan discovery.
- PostgreSQL integration test verifies metadata registration/read-back, content integrity, verification update and orphan enumeration with a synthetic in-memory content-store adapter.
- PostgreSQL conformance **444 passed** (48923737664); Final Enterprise Batch Acceptance **SUCCESS** (48923737608); Project Activity Ledger **SUCCESS** (48923737613).

### Next implementation increment

1. Refactor PermissionGovernanceMixin, ApprovalWorkflowMixin and IdentityLifecycleService to use provider-neutral read ports.
2. Refactor FoundationApplication and TIA workforce candidate verification; complete direct/indirect SQLite census.
3. Compose full PostgreSQL FoundationApplication and prove exact same-connection identity, authorization, audit, workforce/capability, task and effect participation. No migration/cutover until reconciliation and W1 Architecture/Security gates pass.


## 29. Foundation authorization/identity service read-port increment completed — 2026-12-12

PR #1400 merged as `a8f43c5413c260ba48f96a1c41fa3fc8f3529693`.

- PostgreSQL and in-memory repositories now expose reads for authority rules, role permissions, assignments, individual/scoped grants and approvals.
- PermissionGovernanceMixin, ApprovalWorkflowMixin, ScopedAccessMixin, AccessController, IdentityLifecycleService and FoundationActiveWorkforceAssignmentVerifier no longer depend on in-memory collection attributes.
- PostgreSQL integration tests verify permission grant/revoke/deny, identity suspension with grant revocation, active workforce assignment and Owner approval workflow with independent review.
- PostgreSQL conformance **446 passed** (48924526863); Final Enterprise Batch Acceptance **SUCCESS** (48924526853); Project Activity Ledger **SUCCESS** (48924526883).

### Next implementation increment

1. Refactor remaining FoundationApplication collection reads and inject PostgreSQL identity binding/session/workload-replay stores rather than selecting SQLite based only on a generic connection.
2. Implement PostgreSQL FoundationCandidateVerificationAdapter over the provider-neutral workforce/identity/assignment ports and complete direct/indirect SQLite census.
3. Compose full PostgreSQL FoundationApplication and prove exact same-connection identity, authorization, audit, workforce/capability, task and effect participation. No cutover until reconciliation and W1 Architecture/Security gates pass.


## 30. FoundationApplication PostgreSQL identity/replay composition completed — 2026-12-12

PR #1401 merged as `0ff2e9fc82f9ffd229585007c6c02c30cc4c61a8`.

- FoundationApplication registry reads now use repository ports; Company/Business listing exists in PostgreSQL and in-memory adapters.
- PostgreSQL identity-binding and identity-session stores are composed from the PostgreSQL Foundation repository.
- PostgreSQL workload replay store is created at the application composition boundary only when the connection is idle; the application commits its own replay-table bootstrap and rejects active caller transactions.
- SQLite selection is based on sqlite3 connection type; no generic psycopg connection is passed into SQLite adapters.
- PostgreSQL conformance **448 passed** (48925027240); Final Enterprise Batch Acceptance **SUCCESS** (48925027461); Project Activity Ledger **SUCCESS** (48925027221).

### Next implementation increment

1. Implement PostgreSQL FoundationCandidateVerificationAdapter over provider-neutral workforce/identity/assignment reads and test candidate plus separation-of-duties outcomes.
2. Complete direct/indirect SQLite census across Foundation/TIA: connection identity, transaction ownership and cross-store audit event classes.
3. Run full FoundationApplication acceptance over PostgreSQL with exact same-connection identity, authorization, audit, workforce/capability, task and effect participants. No migration/cutover until reconciliation and W1 Architecture/Security gates pass.


## 31. TIA FoundationCandidateVerificationAdapter PostgreSQL read integration completed — 2026-12-12

PR #1402 merged as `24768d4e217036d3a61d45458af6d25ff9b723dd`.

- Added provider-neutral role-title listing and refactored the candidate adapter to repository reads for employee/scope/role/identity/assignment/evidence.
- Exact scope, unique role, single principal identity, allowed active assignment states, exact Company/Business match and employee-scoped integrity-verified evidence are preserved.
- Live evidence integrity recheck remains; independent SoD evaluator remains mandatory and injected.
- Legacy in-memory fixture compatibility preserved.
- PostgreSQL conformance **449 passed** (48925519144); Final Enterprise Batch Acceptance **SUCCESS** (48925519138); Project Activity Ledger **SUCCESS** (48925519276).

### Next implementation increment

1. Complete full direct/indirect SQLite call-site census across Foundation/TIA, including constructor DDL/commit, transaction ownership, failure/UNKNOWN outcomes and audit event classes.
2. Compose TIA Agent Runtime over PostgreSQL FoundationApplication and one exact physical connection/UoW across workforce/capability, authorization/session/audit, task leases and tool/model/provider effect ledgers.
3. Run governed-task end-to-end acceptance and cross-store commit/rollback/failure matrix. No data migration/cutover until reconciliation and W1 Architecture/Security gates pass.
