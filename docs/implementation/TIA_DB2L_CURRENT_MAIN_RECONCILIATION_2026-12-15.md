# TIA DB2-L current-main reconciliation — 15 December 2026

**Parent:** Issue #1358 (TIA DB2-L); persistence rollout #1329  
**Baseline:** `main` at `aa93cf6624ef2482e8dea58a59052b9c9d30e38e`  
**Disposition:** Current-main evidence reconciliation. No runtime activation, production cutover, new database migration, or W1 waiver.

## 1. Executive result

The 14 December reconciliation is superseded for the governed PostgreSQL task/Discovery path. The bounded PostgreSQL implementation now includes task claims, invocation fencing, Discovery Candidate writes, real Foundation workforce/capability integration tests, and deterministic lease-clock handling.

The accepted TIA business repositories have also been applied and verified on the explicitly approved `AI-Group-W1-Test` database. That migration plan intentionally excludes Agent/Runtime persistence while #1358 and the Foundation cross-store transaction/audit boundary remain open.

**Issue #1358 remains OPEN.** The successful business migration is not Agent/Runtime migration acceptance and does not establish production runtime composition.

## 2. Current PostgreSQL Agent/Runtime implementation evidence

| Increment | Merged result | Verified scope |
|---|---|---|
| PR #1487 | `d03facf6685c5075023aae81d6e1c477e0c697f7` | PostgreSQL task claims, live worker/attempt/fencing validation, capability reservation and release in one caller-owned transaction; exact connection required across task store, Foundation workforce and capability ports. |
| PR #1488 | `351ee45297701fa3f629031b25e0eb7e4db9c180` | PostgreSQL Discovery Candidate INTERNAL_WRITE adapter; exact connection required across task store, invocation ledger, TradeRequest repository and Discovery repository; task/policy/fence/invocation digest/request lifecycle revalidated before candidate insertion. |
| PR #1490 | `41e5620fe51081f3ae11f501735332ee5d18cf2f` | Standalone lease validation owns a short read transaction only when idle; caller-owned transaction participation remains intact; ToolBroker preflight no longer leaves an implicit transaction open. |
| PR #1491 | `55680c7870c045abe3a3fc0d714d7231e3b25f73` | Test-only integration using real PostgreSQL Foundation workforce repository/read port and Group capability repository with PostgreSQL task store and fenced invocation ledger on one connection. |
| PR #1521 | `ac9b49ae93ab10543b55b6c111dccb4d93c7badf` | Injectable timezone-aware task-store clock; runtime default remains real UTC. Deterministic fixtures use the same clock for task lease creation and fenced validation; lease expiry checks are not weakened. |

### Exact-head evidence

- PR #1487: PostgreSQL 17 conformance, TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1488: PostgreSQL 17 conformance **488 passed**; Discovery Provider Tests, TIA Operational Acceptance, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1490: PostgreSQL 17 conformance **490 passed**; TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1491: PostgreSQL 17 conformance **492 passed**; Final Enterprise Batch and Project Activity Ledger succeeded.
- PR #1521: PostgreSQL 17 conformance **492 passed**; TIA Agent Runtime, Final Enterprise Batch **1,055 passed**, W1 D05 AST Census and Project Activity Ledger succeeded.

These are exact-head CI/test results for bounded adapters and test compositions. They do not prove a production ToolRegistry/runtime composition or end-to-end Foundation audit/authorization acceptance.

## 3. W1-Test business migration execution

The ordered business migration plan was introduced by PR #1531 and explicitly excludes Agent/Runtime tables while #1358 and the Foundation cross-store boundary remain open.

The manual-only W1 workflow was added by PR #1532 and hardened by PRs #1533–#1536:
- exact target project ref `vbecvsoguniwydhselvt`;
- project-scoped direct/session-pooler endpoint validation;
- PostgreSQL 17 and `public` schema preflight;
- shared checksummed migration ledger and guarded repeat execution;
- psycopg autocommit before preflight reads, leaving component transaction ownership with the migration runner.

**Observed execution:** GitHub Actions run [#49590142340](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49590142340) completed the `apply-business-migrations` job successfully on `AI-Group-W1-Test`. The job logs verified the ordered TIA business migration plan's 13 components, including the final business-security/RLS component. This is the business-schema execution record only.

PR #1537 merged as `0daadb4b05042c979bd232acef85f48298f3b791`, upgrading `actions/checkout` to v7 and `actions/setup-python` to v7. Exact-head workflow validation and Final Enterprise Batch Acceptance succeeded; the migration job was correctly skipped on the PR event. This removes the Node.js 20 deprecation warning without triggering another migration.

## 4. Direct SQLite consumer census and current adapter disposition

The bounded source search identifies 21 TIA Python modules that directly import/use SQLite. This is a direct-import census, not proof that all indirect connection consumers, composition roots or dynamic injections have been enumerated.

### 4.1 Business repository reference adapters — 12 modules

| SQLite reference module | PostgreSQL counterpart | Disposition |
|---|---|---|
| `src/tia/analysis/repository.py` | `src/tia/analysis/postgres_repository.py` — `PostgreSQLCommercialAnalysisRepository` | Adapter exists; shared conformance evidence recorded through PR #1351. |
| `src/tia/analysis/risk_repository.py` | `src/tia/analysis/postgres_repository.py` — `PostgreSQLRiskReviewRepository` | Adapter exists; shared conformance evidence recorded through PR #1351. |
| `src/tia/offers/sqlite_repository.py` | `src/tia/offers/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/evidence/sqlite_repository.py` | `src/tia/evidence/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/outreach/sqlite_repository.py` | `src/tia/outreach/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/requests/sqlite_repository.py` | `src/tia/requests/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/companies/sqlite_repository.py` | `src/tia/companies/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/reporting/sqlite_repository.py` | `src/tia/reporting/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/discovery/sqlite_repository.py` | `src/tia/discovery/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/verification/sqlite_repository.py` | `src/tia/verification/postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/analysis/operational_repository.py` | `src/tia/analysis/operational_postgres_repository.py` | Adapter exists; shared conformance suite. |
| `src/tia/research_integration/link_repository.py` | `src/tia/research_integration/postgres_link_repository.py` | Adapter exists; TIA-owned D03 version-link references only; D03 remains canonical. |

### 4.2 Agent/Runtime SQLite stores and composition — 9 modules

| SQLite reference module | PostgreSQL counterpart | Current boundary |
|---|---|---|
| `src/tia/agents/task_store.py` | `src/tia/agents/postgres_task_store.py` — `PostgreSQLAgentTaskStore` | Adapter exists; governed claim, capacity reservation, lease/fencing and attempt history require one caller-owned connection/transaction. |
| `src/tia/agents/invocation_ledger.py` | `src/tia/agents/postgres_invocation_ledger.py` — `PostgreSQLTIAToolInvocationLedger` | Adapter exists; fenced claim requires exact connection identity with task-store lease validator. |
| `src/tia/agents/model_invocation_ledger.py` | `src/tia/agents/postgres_model_invocation_ledger.py` — `PostgreSQLModelInvocationLedger` | Adapter exists; separate model-invocation lifecycle and task/idempotency reconciliation state machine. |
| `src/tia/agents/model_usage_governance.py` | `src/tia/agents/postgres_model_usage_governance.py` — `PostgreSQLModelUsageGuard` | Adapter exists; quota reservation, invocation lifecycle and model-usage outbox are one TIA-side transaction boundary. |
| `src/tia/agents/model_usage_audit.py` | `src/tia/agents/postgres_model_usage_audit.py` — `PostgreSQLModelUsageAuditOutboxRelay` | Adapter exists; Foundation append/confirm is outside the source transaction; source ACK follows exact append-or-confirm. No cross-store atomicity is implied. |
| `src/tia/agents/sqlite_reconciliation.py` | `src/tia/agents/postgres_reconciliation.py` — `PostgreSQLTIAReconciliationStore` | Adapter exists; case, tool-effect, usage reservation and TIA reconciliation outbox use the exact caller-owned connection. |
| `src/tia/agents/sqlite_usage_overrun.py` | `src/tia/agents/postgres_reconciliation.py` — `PostgreSQLTIAUsageOverrunStore` | Adapter exists; settlement revalidates the live Foundation approval participant on the exact same connection or fails closed. |
| `src/tia/discovery/tool_adapter.py` | `src/tia/discovery/postgres_tool_adapter.py` — `PostgreSQLDiscoveryCandidateToolAdapter` | Adapter exists; exact connection across task, invocation, TradeRequest and Discovery repositories; explicit injection only. |
| `src/tia/agents/runtime.py` | No PostgreSQL production composition root | Remains an SQLite reference composition helper; no production ToolRegistry/runtime wiring or activation. |

The bounded direct-import review therefore finds PostgreSQL adapter code for the 20 persistence/destination modules and one remaining SQLite-only composition helper. This does **not** mean all Agent/Runtime schema migrations are part of the approved migration plan: PR #1531 explicitly excludes Agent/Runtime tables, and Run #49590142340 applied only the 13 accepted business components.

### 4.3 What this census does and does not establish

- It updates the stale 14 December statement that the PostgreSQL Discovery destination adapter was missing; PR #1488 supplies that adapter.
- PR #1491 proves one real PostgreSQL test composition across Foundation workforce, Group capability, task store and fenced tool-invocation ledger on one connection. It is test composition, not a production runtime root.
- PR #1539 adds exact-head PostgreSQL conformance using `PostgreSQLModelUsageAuditOutboxRelay` and the real `PostgreSQLFoundationAuditStore` over separate psycopg connections and an isolated Foundation schema. The source ACK is confirmed only after exact event read-back. Both connections are in the same disposable database; this does not prove an independent failure domain.
- The PostgreSQL model-usage relay uses append-or-confirm and acknowledges its source outbox only after exact Foundation event confirmation. This is a two-boundary protocol, not a distributed transaction.
- PostgreSQL reconciliation/overrun adapters enforce exact connection identity among their TIA-side participants and optional Foundation approval revalidator. This does not prove every Foundation audit, identity, session, permission and runtime participant is composed into one accepted production UoW.
- The census is bounded to direct SQLite imports and named adapters. The indirect connection-consumer graph, all composition roots, migration ownership for every Agent/Runtime table, and end-to-end cross-store failure/recovery matrix remain to be accepted.

## 5. Transaction participant and cross-store matrix

| State machine / operation | Exact participants and transaction boundary | Evidence and remaining limit |
|---|---|---|
| Governed Agent task claim | `PostgreSQLAgentTaskStore` composes Foundation workforce repository/read port and Group capability repository on one exact caller-owned connection. Eligibility revalidation, capacity reservation, lease/fencing and attempt history join the same transaction. | PR #1491 test uses real Foundation workforce and capability ports. Test composition only; no production runtime root. |
| Fenced tool invocation claim | `PostgreSQLTIAToolInvocationLedger.claim_fenced` requires the exact same connection as the task-store lease validator, verifies worker/attempt/fencing generation, then claims the invocation in one transaction. | PRs #1487/#1491 and PostgreSQL conformance. A stale lease or mismatched connection fails closed. |
| Discovery Candidate INTERNAL_WRITE | PostgreSQL Discovery adapter requires exact connection identity across task store, invocation ledger, TradeRequest repository and Discovery repository; it revalidates the task, policy, fence, invocation digest and request lifecycle before insertion. | PR #1488 and exact-head PostgreSQL conformance. This is an internal destination adapter, not external discovery/provider activation. |
| Model invocation lifecycle | `PostgreSQLModelInvocationLedger` owns its lifecycle transactions and serializes the task/idempotency pair with a transaction-scoped advisory lock. It remains a distinct state machine from tool invocation. | PostgreSQL model-invocation conformance exists. No production runtime composition proves its connection topology with task execution. |
| LOCAL/FREE model usage reservation | `PostgreSQLModelUsageGuard` owns each quota/reservation/lifecycle/outbox transition transaction. It is distinct from provider billing/settlement usage. | PostgreSQL model-usage conformance exists. No accepted production runtime root wires all model lifecycle participants. |
| Model-usage Foundation audit relay | Source outbox read and ACK are separate source transactions. Foundation append-or-confirm and exact read-back occur between them; source ACK follows confirmation. Lost/unknown outcomes remain pending or quarantined, never blindly acknowledged. | PR #1539 proves the relay against the real PostgreSQL Foundation audit store over two connections in one disposable database; 496 PostgreSQL conformance tests passed. This is not an independent failure domain or production two-database proof. |
| Provider reconciliation / usage overrun | `PostgreSQLTIAReconciliationStore` composes TIA invocation ledger, provider usage guard and optional live Foundation approval revalidator on the exact same connection. Case, invocation, usage and TIA reconciliation outbox transitions share one TIA transaction. | PostgreSQL reconciliation tests prove exact-connection guards, rollback and standard settlement. Owner-approved overrun fails closed without a live Foundation approval participant. |
| Production runtime composition | No PostgreSQL production composition root is accepted. `src/tia/agents/runtime.py` remains the SQLite reference helper. | No production ToolRegistry, worker, model adapter, audit relay or provider-usage runtime activation is claimed. #521/W1 and #455 remain gates. |

### Transaction-topology conclusions

- The exact-connection guarantees above apply only to the named bounded operations; they do not establish one global transaction across all Foundation identity/session, authorization, audit, capability, approval, TIA task, tool/model invocation and usage state machines.
- The model-usage audit relay is an append-or-confirm + source-ACK protocol, not a distributed transaction. The PostgreSQL test uses two connections but one test database; independent storage/failure domains remain unproven.
- Tool invocation, model invocation, LOCAL/FREE quota, provider usage, reconciliation and usage-overrun must remain separate state machines. Do not flatten them into one generic ledger or infer shared commit semantics.
- No Agent/Runtime schema migration is included in the 13-component business plan. The adapters' presence and PostgreSQL tests do not authorize runtime migration or activation.

## 7. Indirect connection-consumer and composition-root census

The direct SQLite import census is now supplemented by repository-wide symbol/call-site searches on the current main baseline.

### 7.1 Runtime composition call sites

| Symbol / entry point | Source references | Current finding |
|---|---|---|
| `build_tia_agent_runtime` | Definition in `src/tia/agents/runtime.py`; package export in `src/tia/agents/__init__.py`; one executable call site in `tests/test_tia_runtime_composition.py`; remaining matches are documentation | No production application/worker call site was found in the repository search. |
| `TIAAgentRuntime` | Constructed only by the factory in `src/tia/agents/runtime.py` | No separate production runtime constructor/composition root found. |
| `build_sqlite_tia_usage_overrun_service` | Definition/export plus test `tests/test_tia_usage_overrun.py`; remaining matches are documentation | Explicitly SQLite-named composition helper; no PostgreSQL production counterpart. |
| PostgreSQL Agent/Runtime adapter constructors | Search for `PostgreSQLAgentTaskStore`, `PostgreSQLTIAToolInvocationLedger`, `PostgreSQLModelInvocationLedger`, `PostgreSQLModelUsageGuard`, `PostgreSQLTIAReconciliationStore` and `PostgreSQLDiscoveryCandidateToolAdapter` | Executable constructor references are in PostgreSQL integration/conformance tests; production source exports the classes but no production composition factory constructs the full set. |
| `PostgreSQLFoundationAuditStore` | Used by Foundation PostgreSQL adapters and integration tests | Foundation store availability does not wire it into a TIA production runtime. |

### 7.2 The existing TIA runtime factory is concretely SQLite-bound

The source implementation of `src/tia/agents/runtime.py::build_tia_agent_runtime` is not provider-neutral:
- Its required task-store annotation is `SQLiteAgentTaskStore`.
- It composes the SQLite `ToolInvocationLedger` and SQLite `ModelInvocationLedger` contracts from their reference modules.
- The routed model-usage guard is required to share the exact SQLite connection exposed by the model-invocation ledger; its failure message explicitly identifies the SQLite connection.
- It creates `SQLiteModelUsageAuditOutboxRelay` using that same connection and `foundation.repository`.
- Optional Foundation workforce and capability repositories are required to expose the exact same SQLite connection as the task store.
- The adjacent usage-overrun factory constructs `SQLiteTIAReconciliationStore` and is explicitly named `build_sqlite_tia_usage_overrun_service`.

The package `__init__.py` exports the PostgreSQL adapters, but exports are not runtime composition. No factory currently accepts a PostgreSQL connection and constructs the complete governed TIA runtime across task store, tool invocation, model invocation, model usage, audit relay, Discovery tool destination, Foundation identity/authorization/workforce/capability and approval ports.

### 7.3 Connection-consumer classification

| Consumer/callsite class | Classification | What is established |
|---|---|---|
| SQLite repository modules and reference runtime | SQLite-bound/reference | Direct imports and explicit SQLite composition contracts. |
| PostgreSQL Agent/Runtime adapters | PostgreSQL-ready bounded adapters | Constructors and exact-connection guards exist; exercised through focused integration/conformance tests. |
| PostgreSQL package exports | Discoverability only | Public imports do not establish construction, lifecycle ownership or application use. |
| PostgreSQL test composition | Test-only | Tests inject caller-managed connections and compose selected participants; no production callsite found. |
| Full production TIA runtime | Not composed / blocked | No production composition root, lifecycle manager or worker wiring for the complete PostgreSQL participant set was found. |
| Foundation shared services | Separate bounded adapters/contracts | PostgreSQL workforce, authorization and audit stores exist, but TIA production wiring and the complete cross-store transaction/audit contract are not established by their independent presence. |

### 7.4 Reproducible AST census implementation

PR #1546 adds `scripts/tia_db2l_dependency_census.py`, a read-only standard-library AST scanner. It scans TIA, Foundation and Group workforce source plus repository tests and emits deterministic JSON.

Run from the repository root:

```bash
python scripts/tia_db2l_dependency_census.py --output tia-db2l-dependency-census.json
```

The report records:
- SQLite and psycopg import sites;
- connection-like function/constructor parameters and assignments to `.connection` / `.db`;
- calls to transaction/connection methods (`commit`, `rollback`, `transaction`, `execute`, `executemany`, `executescript`);
- executable call sites for the named TIA runtime factories and persistence adapters, including directly imported aliases;
- source-versus-test location for each call site.

PR #1546 adds fixture tests for connection-consumer detection, aliased factory call sites and deterministic output. PR #1547 adds a current-repository integration test that confirms the runtime factory and PostgreSQL task-store constructor call sites remain test-only, while the runtime reference module remains SQLite-bound. Both PRs passed exact-head Final Enterprise Batch Acceptance.

This is a repeatable static baseline, not a complete dependency-injection or execution graph. It does not resolve reflection, dynamic imports, runtime-generated factories, external repositories, runtime reachability, or whether two injected connection objects identify the same physical database session. Its connection-parameter and transaction-method matches are investigation leads, not transaction proofs.

### 7.5 First executed AST census snapshot — 15 December 2026

PR #1549 adds a least-privilege GitHub Actions workflow at `.github/workflows/tia-db2l-ast-census.yml`. It runs on relevant pull requests or manual dispatch, writes the complete deterministic JSON report as a 14-day artifact, and prints a bounded classification summary. The workflow uses read-only repository permissions and no database/provider secrets.

First successful execution:
- Workflow run: `49602695600` (pull-request event; exact baseline `main` SHA `7bf5edd1aa288f3dc310658ad0ac6513b66074e7`).
- Artifact: `tia-db2l-dependency-census`, artifact ID `16909079636`.
- Scanner: `static_ast_repository_bounded`.
- Files scanned: **351 source** and **350 test** files.
- Files with one or more scanner indicators: **408** (**166 source**, **242 test**). This is a broad heuristic count, not a count of TIA persistence consumers.
- Files importing SQLite: **292**; files importing psycopg: **36** (source and tests combined).
- TIA-specific SQLite reconciliation: **21 source files under `src/tia` import SQLite**, matching the bounded manual 21-module inventory recorded in this document. This confirms the direct-import count only; it does not prove the completeness of indirect connection consumers.
- The scanner reported **14 named target symbols** and **162 call sites**. All seven named PostgreSQL Agent/Runtime adapter symbols had test-only call sites. The only source call sites among the named runtime/SQLite symbols were in `src/tia/agents/runtime.py`: `TIAAgentRuntime`, `SQLiteModelUsageAuditOutboxRelay`, and `SQLiteTIAReconciliationStore`.
- `build_tia_agent_runtime` and `PostgreSQLAgentTaskStore` remain test-only call-site findings.

Latest governed census rerun:
- Workflow run: `49609905635` (PR #1558 exact head `b1d2bf61630584367101fad022d984350bf11711`; code baseline includes merged PRs #1555–#1557).
- Artifact: `tia-db2l-dependency-census`, artifact ID `16914530265`, SHA-256 `704495835532a60f6a46d5ff93e4a47c772086703d3ae7b4a1d9d18954a16ba8`, retained until 29 December 2026.
- Same bounded scanner counts: **351 source**, **350 test** files; **408** indicator-bearing consumer files (**166 source**, **242 test**); **292** files importing SQLite and **36** importing psycopg across source/tests.
- The 21 direct TIA SQLite-import modules remain unchanged and match the manual TIA inventory. These repository-wide counts are indicators, not TIA-only consumer counts or proof of physical connection identity.

The first workflow attempt exposed a malformed line-continuation escape in `tests/test_tia_db2l_dependency_census.py`. PR #1549 corrects the test syntax; the successful run includes a `compileall` check of the scanner and its test module before report generation.

The JSON artifact and log are reproducible static evidence, not a complete DI/runtime graph. Counts are tied to this PR run and must be regenerated against each governed main baseline. No dynamic-import, reflection, external-consumer, physical-session-identity, transaction-owner, production-reachability or runtime-activation proof is implied.

### 7.6 Census confidence and limits

- The search establishes a strong negative finding for the named symbols and repository call sites on this exact main snapshot: no production caller of `build_tia_agent_runtime` and no production constructor composition for the named PostgreSQL TIA adapters were found.
- This is not a formal proof against dynamic imports, reflection, external deployment repositories, runtime-generated factories, or consumers outside this repository.
- The direct SQLite census, named factory/symbol call-site search and new AST scanner are now reproducible bounded source evidence. A complete dependency graph still needs resolution of dynamic dependency injection, reflection and external consumers.
- Do not treat a PostgreSQL business HTTP composition factory as a workaround for the still-open Foundation/W1 authority and audit gates. A reusable caller-managed factory may be developed under delegation, but production invocation/activation remains blocked until the approved architecture and transaction-owner decisions are closed.

### 7.7 Dynamic DI/factory and API reachability revalidation — 15 December 2026

This bounded follow-up revalidated the named runtime and API composition seams against `main` at `65f09f20ed68d36057a7c9ed8aa5238451db5602`, after the executed AST census.

| Search / source seam | Current-main result | Disposition |
|---|---|---|
| `TIAApplication(` | Constructor matches are in tests and the non-test source factory `src/tia/postgres_runtime.py`. | A reusable PostgreSQL business HTTP composition factory exists; no production deployment caller was identified. |
| `tia_application=` | API test composition plus `src/tia/postgres_runtime.py`, which explicitly injects the composed TIA application into `create_app`. | Source composition exists; no production deployment invocation is established. |
| `build_tia_agent_runtime` | Definition and package export; executable call sites remain in runtime-composition tests. | Reference factory is not called by a production source composition found in this repository. |
| `build_provider_tool_bindings(` | Definition in `src/tia/provider_tool_adapters.py`; call in the governed-provider integration test. | Provider adapter binding is test-composed in the inspected repository. |
| `TIAProviderRegistry(` / `ProviderRegistration(` | Executable construction matches are in provider-registry and governed-provider tests. | No production registration caller was established. |
| PostgreSQL Agent/Runtime adapter constructors | The AST census reports test-only call sites for all seven named PostgreSQL adapter symbols. | PostgreSQL adapter construction is test-only in the scanned repository snapshot. |
| `AgentWorkloadCredentialProvider` | Protocol definition and injection into the SQLite reference runtime; no concrete production implementation was found. | The credential issuer/provider remains an external composition dependency, not a concrete repository service. |

Source inspection confirms:
- `src/ai_group_api/app.py` accepts optional `tia_application`, validates that it shares the same `FoundationApplication`, and registers TIA routes only when it is non-null. The module-level `app = create_app()` supplies no TIA application.
- `src/tia/agents/runtime.py` requires `SQLiteAgentTaskStore`, composes SQLite invocation/model ledgers and `SQLiteModelUsageAuditOutboxRelay`, and enforces exact SQLite connection identity for the named participants. It does not construct the PostgreSQL adapter set.
- `pyproject.toml` declares only the one-shot `ai-group-model-research` console script; no API or TIA worker launcher is declared there.

Bounded dynamic-loading checks returned no matches for `importlib.import_module`, `entry_points(`, `dependency_injector` or `injector.Container`. The repository does contain `__import__` calls, including in `src/tia/analysis/commercial_codec.py`; the inspected TIA use resolves the standard-library `decimal` module for Decimal decoding, not a plugin, provider or runtime factory. Searches for `uvicorn` and `gunicorn` returned documentation references, not source launchers. These checks reduce, but do not eliminate, uncertainty: reflection, generated factories, unindexed/dynamic paths, external deployment repositories and host-level injection remain outside this evidence.

**Reconciliation result:** the direct TIA SQLite import count matches the manual 21-module inventory, and named PostgreSQL constructor/runtime/API composition call sites remain test-only in the scanned repository. This closes the bounded static reconciliation portion of acceptance item 1, but not the full direct/indirect consumer graph, physical connection identity, transaction ownership, or external composition inventory. #1358 therefore remains OPEN.

### 7.8 PostgreSQL Foundation identity/session and workload-authorization boundary — 15 December 2026

The PostgreSQL Foundation work is more advanced than a simple missing-store gap, but its storage adapters must not be conflated with the Foundation authorization application boundary required by TIA.

| Component | Source contract | Established boundary | Remaining gap |
|---|---|---|---|
| `PostgreSQLIdentityBindingStore` / `PostgreSQLIdentitySessionStore` | `src/group_foundation/postgres_identity_stores.py` | PostgreSQL CRUD adapters for external identity bindings and sessions; methods do not own commit/rollback. | They are storage participants, not the service that authenticates a workload, resolves active identity/assignment, issues a trusted context and coordinates session audit. |
| `PostgreSQLFoundationScopedAuthorizationStore` | `src/group_foundation/postgres_authorization_read_store.py` | Read-only scoped authorization snapshot plus same-connection audit participant. Its module explicitly says it is not a full `RegistryRepository` or `FoundationApplication`. | It does not implement the TIA workload authorization port's authenticate/check/revoke lifecycle. |
| `PostgreSQLFoundationWorkforcePort` | `src/tia/agents/postgres_foundation_workforce_port.py` | Read-only employee, identity and exact-scope active-assignment lookup; joins an existing caller transaction without committing it. | It does not authenticate workload credentials, create/revoke Foundation sessions, or perform the full scoped permission decision. |
| `PostgreSQLFoundationWorkforceRepository` | `src/group_foundation/postgres_workforce_repository.py` | Bounded write participant assembling scoped authorization, governance, evidence-governance, audit, usage-overrun approval, identity-binding and identity-session stores on one caller-managed connection. | Its module explicitly states it is not the full `RegistryRepository` or `FoundationApplication`; `workload_replay_store` is currently `None`. |
| `FoundationAgentCapabilityAuthorizer` | `src/tia/agents/foundation_authorizer.py` | Requires a `FoundationWorkloadAuthorizationPort` with `authenticate_virtual_agent`, `check_scope_access_as` and `revoke_current_session_as`; it uses a caller-injected workload credential provider. | Current-main exact source search found those three methods implemented by `FoundationApplication`, not by a PostgreSQL Foundation authorization application/adapter. |

### Existing PostgreSQL integration evidence — bounded meaning

- `tests/test_postgres_foundation_workforce_port.py` verifies exact worker identity/assignment reads, caller-transaction participation, and one-connection UoW composition of the Foundation workforce port, Group capability repository and Foundation audit store. It does not exercise TIA's workload credential authentication/session lifecycle.
- `tests/test_tia_postgres_governed_workforce_integration.py` verifies the PostgreSQL task store with the Foundation workforce read port and Group capability repository on the same connection for governed claim, capacity reservation, lease/fencing and attempt history. This is a task-claim/workforce integration test, not a complete Foundation workload authorization or production runtime test.
- `PostgreSQLFoundationAuditStore` and identity/session stores expose caller-owned transaction participation. Their presence does not itself compose successful/denied authentication, session creation/revocation and the corresponding audit events into a complete Foundation application service.
- The Foundation authorization read adapter's staged audit capability is bounded to a caller-owned transaction on the same connection. It is not an independent audit witness or a cross-database atomicity guarantee.

### Acceptance impact

This resolves the naming ambiguity: PostgreSQL Foundation identity/session/workforce/authorization *storage components* exist and selected participants have same-connection integration evidence. The TIA-required PostgreSQL Foundation workload-authentication/session *application boundary* remains unimplemented/unaccepted in the inspected repository. No test currently establishes the complete sequence of credential verification, external identity binding, active virtual-agent and exact role/scope assignment, trusted-context issuance, per-capability authorization, session revocation, and corresponding audit outcome through a PostgreSQL-backed Foundation workload-authorization implementation.

Do not adapt the SQLite `FoundationApplication` to a collection of PostgreSQL stores or create a parallel ad-hoc authorizer to bypass this gap. Any full PostgreSQL Foundation application/workload-authorization composition remains subject to #521/W1, the approved Foundation transaction/audit boundary and architecture review.

### 7.9 Real client-process termination recovery evidence — 15 December 2026

PRs #1552 and #1553 add two distinct PostgreSQL integration tests that terminate a real child process with `os._exit` at durable relay boundaries. Both run against the disposable `TIA_POSTGRES_DSN` PostgreSQL test service, not a live or production database.

| Boundary | Test | Recovery invariant | Exact-head evidence |
|---|---|---|---|
| Source actor freeze committed; Foundation append not started | `test_hard_process_exit_after_actor_freeze_recovers_without_resolving_actor_again` (PR #1553) | Source remains PENDING with the frozen actor; Foundation event is absent; recovery uses the frozen actor without calling the resolver again, appends exactly once, then ACKs. | PostgreSQL 17 conformance **500 passed**, run `49605802494`; Final Enterprise Batch Acceptance success, run `49605802446`. |
| Foundation append committed; source ACK not started | `test_hard_process_exit_after_foundation_commit_recovers_before_source_ack` (PR #1552) | Foundation contains the exact immutable event once; source remains PENDING; reconstructed relay confirms the existing event and ACKs without duplicate append or model-invocation replay. | PostgreSQL 17 conformance **499 passed**, run `49605206244`; Final Enterprise Batch Acceptance success, run `49605206221`. |

Both tests reconstruct source and Foundation participants on fresh connections after process termination and assert the final event/source state. PRs #1552/#1553 are merged; the current `main` includes both tests.

These tests establish client-process loss recovery at exactly these two boundaries only. They do **not** simulate PostgreSQL server crash, power loss, network partition, uncertain server-side COMMIT outcome due to a real transport failure, independent failure domain, cross-database atomicity, or production runtime operation. The deterministic commit-ack fault-injection evidence from PR #1544 remains separate and must not be described as a real network failure.

Remaining failure work includes PostgreSQL server crash/power/storage loss, independent Foundation/TIA failure domains, backup/restore ordering and measured recovery objectives. The two client-process termination tests and both real TCP COMMIT-ack-loss boundaries are now covered in §§7.9–7.12. Do not activate or modify replication/Neon as part of these tests.

## 8. Remaining #1358 acceptance work







The following remain open and must not be inferred complete from the evidence above:

1. Bounded static reconciliation is recorded in §7.5–§7.7: the 21-module TIA SQLite direct-import count matches the manual inventory, and named PostgreSQL/runtime/API construction sites remain test-only. Still trace unresolved indirect connection consumers, reflection/generated factories and external host/deployment composition. Complete classification with physical connection identity, schema owner, transaction owner, commit/rollback behavior, audit event class, retry/idempotency and UNKNOWN outcome.
2. Close the remaining participant edges not yet proven by the bounded matrix: a PostgreSQL-backed Foundation workload-authentication/session and authorization application boundary, production workforce/capability/approval composition, audit storage topology, and the complete runtime root. Storage adapters and same-connection test composition are not substitutes.
3. Bounded append-before-ACK, stable event identity, idempotent exact read-back, two client-process-loss boundaries, and both Foundation/source real TCP COMMIT-ack-loss boundaries now have PostgreSQL 17 tests (§§7.9–7.12). Remaining cross-store acceptance requires the complete participant matrix, independent Foundation/TIA storage and administrative failure domains, backup/restore ordering, and no-blind-replay evidence. Do not assume two physical databases share atomicity.
4. Keep `src/tia/agents/runtime.py` as the SQLite reference composition until the complete Foundation transaction and W1 authorization/audit gate is accepted. Do not create a production PostgreSQL runtime composition as a substitute for that gate.
5. Only after the above are accepted, define any remaining bounded adapters/migrations and run the complete PostgreSQL 17 plus SQLite conformance matrix.

## 9. Failure, UNKNOWN-outcome and recovery conformance matrix

The current PostgreSQL test suite covers meaningful bounded failure paths. These results must be kept distinct from full production/disaster-recovery acceptance.

| Failure / transition | Existing evidence | Proven behavior | Remaining limit |
|---|---|---|---|
| Foundation append duplicate with exact immutable content | `tests/test_foundation_postgres_audit_store.py::test_append_once_confirms_exact_duplicate_and_reports_content_conflict` | Same event ID and same content returns COMMITTED / `ALREADY_COMMITTED`; same ID with changed immutable content returns CONFLICT. | Does not establish an independent audit witness or a second database. |
| Foundation append/read while caller owns a transaction | `test_append_once_refuses_caller_owned_transaction_without_mutation`; `test_exact_lookup_inside_caller_transaction_is_unknown_and_does_not_take_ownership` | Returns UNKNOWN / incomplete evidence without taking ownership or mutating; caller transaction remains caller-owned. | Does not prove a multi-store production UoW. |
| Foundation append outcome / exact lookup uncertainty | Typed `AuditAppendReceipt` and `AuditEventLookupResult` in `src/group_foundation/postgres_audit_store.py`; PR #1544 deterministic post-commit acknowledgement fault; PR #1555 `test_real_tcp_loss_after_foundation_commit_ack_quarantines_until_authoritative_reconciliation` | PR #1544 confirms exact primary read-back can return COMMITTED / `ACK_LOSS_CONFIRMED` after a deterministic injected error. PR #1555 drops the actual TCP ReadyForQuery response after server COMMIT; original client returns UNKNOWN and source is quarantined, while a fresh primary connection confirms one exact event. | Server crash/power loss and independent failure domains remain unproven. Quarantine is intentionally terminal until a separately approved same-identity reconciliation capability exists (D01-W1-EC09-003 / D02-W1-EC09-004). |
| Foundation append succeeded; source ACK/process/transport recovery | PR #1542 `test_lost_source_ack_recovers_after_relay_reconstruction_with_same_event_id`; PR #1552 `test_hard_process_exit_after_foundation_commit_recovers_before_source_ack`; PR #1557 `test_real_tcp_loss_after_source_ack_commit_recovers_as_delivered_without_duplicate` | Trigger-based ACK failure plus fresh relay reconstruction; real process termination after Foundation COMMIT but before source ACK; and real TCP loss after the source ACK COMMIT has succeeded. The last case confirms DELIVERED and exact Foundation event once on fresh connections; reconstructed relay does not append again. | No PostgreSQL server crash, power loss, or independent database failure-domain proof. |
| Append/transport error after destination write | `test_append_then_transport_error_is_confirmed_without_duplicate`; PR #1555 real TCP Foundation COMMIT-ack loss | Deterministic test-double error confirms append-or-confirm behavior; separate real TCP test proves server commit, lost client ack, UNKNOWN/quarantine, and later exact read-back once. | Current accepted relay contract does not automatically release the resulting quarantine; see D01/D02 bounds and §7.11. |
| Foundation unavailable, incomplete read-back or event conflict | `test_foundation_unavailable_quarantines_source_and_stops_scheduler_retry`; `test_incomplete_exact_lookup_is_quarantined_without_append`; `test_conflicting_or_ambiguous_foundation_event_is_never_acknowledged`; `test_quarantine_is_terminal_and_does_not_block_unrelated_pending_rows`; PR #1555 | Affected source record is durably QUARANTINED, excluded from ordinary pending selection, direct relay fails closed, and unrelated pending records remain eligible. Real TCP test confirms later exact read-back does not silently release a held row. | No automatic release/replay is authorized by accepted D01/D02; any future same-identity resolution/release requires a separate reviewed capability. |
| TIA reconciliation outbox insertion fails | `tests/test_tia_postgres_reconciliation.py::test_outbox_failure_rolls_back_case_usage_and_invocation_together` | Case, usage reservation, invocation and outbox transition share the named TIA transaction: injected outbox failure leaves case OPEN, reservation RESERVED and invocation `outcome_unknown`. | Only the named PostgreSQL TIA transaction participants are covered. |
| Model invocation outcome uncertain | `tests/test_tia_postgres_model_invocation_ledger.py::test_uncertain_outcome_blocks_retry` | Uncertain provider/model effect blocks a new attempt; no blind retry. | Does not prove runtime worker orchestration or provider-side idempotency. |
| LOCAL/FREE model usage outcome uncertain | `tests/test_tia_postgres_model_usage_governance.py::test_uncertain_consumes_quota_and_paid_tier_is_rejected` | Uncertain outcome consumes quota and PAID tier remains rejected. | This is model quota governance, not provider billing/settlement evidence. |
| Provider usage overrun without live Foundation approval participant | `tests/test_tia_postgres_reconciliation.py::test_overrun_case_is_recorded_but_cannot_settle_without_foundation_participant` | Overrun remains OPEN and reservation moves to `RECONCILIATION_REQUIRED`; settlement fails closed. | Does not authorize financial settlement or establish production approval composition. |

### Exact-head evidence update

- PR #1539: PostgreSQL persistence conformance **496 passed** and Final Enterprise Batch Acceptance succeeded. It exercises the real PostgreSQL Foundation audit store from the TIA model-usage relay over separate connections in one disposable database.
- PR #1542 merged as `dd73e0835df0982c10e390835dc4f32a1bd25a7a`. PostgreSQL 17 conformance **497 passed**; Final Enterprise Batch Acceptance succeeded. The additional test reconstructs the relay and stores over fresh connections after source-ACK failure and verifies one exact Foundation event remains.
- The test-only source-ACK fault is injected through a PostgreSQL trigger. It proves the durable source-pending / exact-read-back recovery sequence across fresh connections; it does not simulate loss of the entire process or storage node.
- PR #1544 merged as `ca9fab1090c661c9dbc94ba7aeb51e35ed8dd5ea`. PostgreSQL 17 conformance **498 passed**; Final Enterprise Batch Acceptance succeeded. The commit-ACK fault is injected after the delegate PostgreSQL transaction commits. It exercises the real append-once exception/re-read-back branch, but is not a real network partition or server crash.
- PR #1545 merged as `29087e2181def48a4474ad99e98655d8cac32cb1`, recording the bounded Foundation commit-ACK recovery evidence.
- PR #1546 merged as `b1de3c89c5f39c280cb6b430a919554d7e9bfd0c`; PR #1547 merged as `e320fc26390da0bf75daf43a795a55231c1d0a26`. Both passed exact-head Final Enterprise Batch Acceptance and add the reproducible AST census plus current-repository guard.
- PR #1552 and #1553 add real child-process termination recovery tests; exact-head PostgreSQL conformance reached 499 and 500 passed respectively, with Final Enterprise Batch Acceptance success.
- PR #1555 adds real TCP loss of the Foundation COMMIT acknowledgement; PostgreSQL 17 conformance **501 passed** (run `49608478652`), Final Enterprise Batch Acceptance succeeded (run `49608478765`), and AST Census/Activity Ledger succeeded.
- PR #1557 adds real TCP loss of the source-ACK COMMIT acknowledgement; PostgreSQL 17 conformance **502 passed** (run `49609222130`), Final Enterprise Batch Acceptance succeeded (run `49609222111`), AST Census succeeded (run `49609222116`), and Activity Ledger succeeded.
- PR #1556 and #1558 update this reconciliation with the Foundation workload-authentication gap, real transport evidence and accepted quarantine boundaries; both documentation PRs passed AST Census and Final Enterprise Batch Acceptance.

### Recovery gaps that remain open

1. PR #1553 covers real client-process termination after actor freeze; PR #1552 terminates the client after Foundation COMMIT returns successfully but before source ACK. PR #1557 covers real TCP loss of the source ACK response after its server-side COMMIT succeeds. A PostgreSQL server crash, power/storage loss, and process termination during the source ACK commit itself remain untested.
2. PR #1555 demonstrates real TCP loss of the Foundation COMMIT acknowledgement. Fresh authoritative read-back proves the exact event committed once, but the source remains terminally quarantined. This is consistent with accepted D01/D02: no automatic release/replay; any same-identity reconciliation/release capability requires separate approval. PR #1557 separately demonstrates successful source-ACK commit with a lost client acknowledgement.
3. Independent Foundation/TIA databases, independent administrative/failure domains, backup/restore ordering and failover consistency are not proven by two connections or two schemas in one PostgreSQL test database.
4. Quarantined rows remain terminal and read-only by accepted FND-079 D01/D02 design. PR #1555 demonstrates fresh authoritative evidence may later resolve the destination fact, but it does not grant authority to release the source hold; do not bypass terminal guards.
5. The cross-store audit relay is not a distributed transaction. TIA source-state atomicity and Foundation append commit remain separate durable boundaries.

### 7.10 Real TCP loss of Foundation COMMIT acknowledgement — 15 December 2026

PR #1555 adds `test_real_tcp_loss_after_foundation_commit_ack_quarantines_until_authoritative_reconciliation` to `tests/test_tia_postgres_model_usage_audit.py`.

The test runs against the disposable PostgreSQL 17 CI service. A loopback TCP proxy parses PostgreSQL frontend/backend messages, observes the Foundation `INSERT INTO audit_events` and its subsequent `COMMIT`, then drops the backend `ReadyForQuery` response after the server has processed the COMMIT. The proxy does not modify SQL, server state or any external connection.

Observed exact-head behavior:
1. The original Foundation client connection loses transport before receiving the COMMIT acknowledgement.
2. `PostgreSQLFoundationAuditStore.append_audit_once` cannot perform authoritative read-back over the broken connection and returns `UNKNOWN / COMMIT_OUTCOME_UNKNOWN`.
3. The TIA relay fails closed: the source outbox becomes `QUARANTINED / FOUNDATION_OUTCOME_UNKNOWN`; it is not marked DELIVERED and is not blindly retried.
4. A fresh direct connection to the authoritative primary finds the exact immutable Foundation event, and a row count confirms exactly one event.
5. The source row remains quarantined and excluded from pending delivery even though fresh read-back now proves the Foundation commit succeeded.

Exact-head CI for PR #1555:
- PostgreSQL 17 persistence conformance: **501 passed** (run `49608478652`); includes the new real TCP COMMIT-ack-loss test and both prior child-process termination tests.
- Final Enterprise Batch Acceptance: success (run `49608478765`).
- TIA AST Census: success.
- Activity Ledger: success.
- PR #1555 merged as `827b72ba1cf428740e42c12c5ac0d2887baee225`.

This is the first real transport interruption in this TIA relay test suite at the post-server-COMMIT / pre-client-ack boundary. It is not a PostgreSQL server crash, storage/power failure, independent failure-domain test, or cross-database atomicity proof.

### 7.11 Recovery/liveness consequence exposed by the real transport test

The test confirms a deliberate safety property and a separate liveness gap:

- Safety: an ambiguous append is not falsely acknowledged; the source is quarantined while the broken client cannot establish the commit result.
- Later knowledge: authoritative read-back on a fresh connection can prove that the exact Foundation event exists once.
- Liveness gap: the current quarantine state is terminal. The relay does not consume that later exact read-back to transition the source row to DELIVERED, and there is no governed reconciliation/release endpoint in this slice.

This is consistent with the already accepted FND-079 bounded decisions, not an authorization to treat quarantine as a defect or add a release path in this work package. D01-W1-EC09-003 explicitly excludes held rows from ordinary relay until a separately approved same-identity reconciliation process resolves them; D02-W1-EC09-004 states that quarantined rows are read-only until a separately approved reconciliation/release capability exists and that no automatic release or replay is included.

Do not manually update quarantined rows or weaken terminal-state guards. Any future resolution capability requires its own reviewed authority and must perform authoritative-primary lookup by exact immutable event ID/content fingerprint; distinguish exact match, definitive complete absence, conflict and incomplete lookup; preserve actor/source preimage and original hold evidence; use an idempotent compare-and-set transition; retain a durable operator/audit record; and test races, repeated reconciliation and Foundation unavailability. It must preserve no-blind-replay and must not create a general-purpose quarantine bypass.

### 7.12 Real TCP loss of source-ACK COMMIT acknowledgement — 15 December 2026

PR #1557 adds `test_real_tcp_loss_after_source_ack_commit_recovers_as_delivered_without_duplicate` to the same disposable PostgreSQL 17 integration suite. It reuses the local PostgreSQL wire-protocol proxy, this time targeting the source outbox `UPDATE ... SET delivery_state='DELIVERED'` and dropping the backend `ReadyForQuery` response to the following source `COMMIT`.

Observed exact-head behavior:
1. Foundation append/confirmation completes normally.
2. The source ACK transaction updates the outbox to `DELIVERED` and PostgreSQL processes its COMMIT.
3. The proxy drops the source connection's COMMIT acknowledgement; the original caller receives `psycopg.OperationalError`.
4. A fresh source connection confirms the durable `DELIVERED` state, exact `foundation_event_id`, and non-null `delivered_at`.
5. A fresh Foundation connection confirms the exact immutable event exists once.
6. A reconstructed relay observes `DELIVERED`, returns without another append, and the Foundation event count remains one.

Exact-head CI for PR #1557:
- PostgreSQL 17 persistence conformance: **502 passed** (run `49609222130`), including both real TCP commit-ack-loss tests and the two child-process termination tests.
- Final Enterprise Batch Acceptance: success (run `49609222111`).
- TIA AST Census: success (run `49609222116`).
- Activity Ledger: success (run `49609222535`).
- PR #1557 merged as `27e05508abf05b09323a0fac3073b4a528290a1a`.

This demonstrates recovery from a lost client acknowledgement after the **source ACK commit actually succeeded**. It does not simulate a server crash, power loss, or independent failure domain.

## 10. Unchanged gates and safety boundaries



- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN and blocks W2.
- TIA production integration / Issue #455 remains OPEN and gated.
- Issue #1358 remains OPEN; this document does not close its inventory, cross-store or runtime acceptance criteria.
- The `AI-Group-W1-Test` database is a non-production test target. No production Supabase project, Neon project, production schema, live runtime, paid provider, external data transfer, supplier outreach or deployment is authorized by these changes.
- The 13-component business migration does not include Agent/Runtime tables. No Agent/Runtime migration was run in Run #49590142340.

## 11. Next dependency-safe sequence

1. Re-run the census on each governed main baseline; continue tracing indirect connection consumers, reflection/generated factories and external host/deployment composition not statically resolvable.
2. Extend the participant/failure matrix to the remaining Foundation identity/session, authorization, workforce/capability and approval boundaries. Keep PostgreSQL server crash/power loss, independent failure domains, backup/restore ordering and measured RPO/RTO open; do not repeat the already-proven bounded client-process and TCP acknowledgement tests as if they were untested.
3. Reconcile the full DB2-L matrix with the approved D01/D02 FND-079 contract and W1 backup/restore controls. Any quarantine resolution/release, independent audit topology, replication or restore-cutover decision remains separately governed and Owner-gated.
4. Keep Agent/Runtime migrations, production composition and activation blocked until #521/W1 and TIA #455 are accepted through their required governance process.


## 12. TIA cross-store backup/restore ordering constraints — 15 December 2026

This section translates the current DB2-L participant and failure evidence into a **recovery dependency map**. It is not a restore runbook, a chosen chronological restore order, or authorization to restore any database. Where stores have independent commit or backup points, their relative order cannot be inferred from the current tests.

| Recovery participant | Current evidence / boundary | Required restore-time verification | Current blocker / safe disposition |
|---|---|---|---|
| TIA business PostgreSQL schema and repositories | The 13-component business migration plan was applied and verified on the explicitly approved `AI-Group-W1-Test` target. Agent/Runtime components were excluded. | Verify the shared migration ledger, contiguous component versions, immutable checksums, required relations/sequences and the expected business component set before accepting restored business data. | The successful test migration is not Agent/Runtime migration acceptance. No new migration or live restore is authorized by this map. |
| TIA Agent task, invocation, model-usage, reconciliation and Discovery participants | PostgreSQL adapters and bounded transaction tests exist; the full PostgreSQL TIA runtime composition remains absent and adapter constructor call sites remain test-only in the bounded census. | If a future governed recovery set includes these stores, verify stable task/attempt/invocation identities, lease fencing, idempotency digests, usage reservations/settlements, reconciliation state and outbox linkage together. Preserve `UNKNOWN` where the authoritative commit/effect cannot be resolved. | Do not assume production Agent/Runtime rows or a complete application composition exists. Keep `src/tia/agents/runtime.py` SQLite reference-only and Agent/Runtime migration blocked by #521/W1 and #455. |
| Foundation audit destination | Foundation append and TIA source acknowledgement are separate durable transaction boundaries. Exact immutable event identity/read-back and both real TCP COMMIT-ack-loss cases are covered in bounded PostgreSQL tests. | For each source outbox reference, independently verify the exact Foundation event ID and immutable content. Distinguish destination append outcome from source ACK outcome; do not infer one store's commit from the other's state. | A Foundation append outcome that remains `UNKNOWN` on the original connection leaves the source quarantined. Later read-back does not itself authorize release. |
| TIA audit source outbox / relay state | Source ACK follows Foundation append-or-confirm. A lost source-ACK COMMIT response was resolved by a fresh source read showing durable `DELIVERED`; a lost Foundation COMMIT response produced `QUARANTINED / FOUNDATION_OUTCOME_UNKNOWN`. | Compare source state, `foundation_event_id`, delivery timestamp and exact destination event. For a pending source with an existing exact destination event, use only the accepted idempotent append/confirm path. | By D01-W1-EC09-003 and D02-W1-EC09-004, quarantined rows remain terminal/read-only until a separately approved same-identity reconciliation/release capability exists. No automatic release/replay or manual row update is authorized. |
| Foundation identity bindings, sessions, workload authorization and replay state | Current main contains PostgreSQL identity/session stores, `PostgreSQLWorkloadCredentialReplayStore`, and a bounded `FoundationApplication` authenticate/check/revoke path with disposable PostgreSQL integration coverage. The replay adapter is auto-composed by `FoundationApplication` when the repository has a psycopg connection; `PostgreSQLFoundationWorkforceRepository.workload_replay_store` itself remains `None`. | A future restore acceptance must verify principal/scope bindings, session validity/revocation, credential/token replay state and corresponding audit outcomes before any workload is allowed to resume. Preserve the separate replay-consume transaction and session+audit transaction. | This is not production TIA Agent/Runtime composition. Replay-table migration ownership, complete auth denial/UNKNOWN failure coverage, live verifier/credential custody and deployment reachability remain unaccepted. No live credential restoration or workload activation is authorized. |
| Evidence metadata and external content objects | The backup review requires application-level verification of evidence metadata/content references; no current TIA cross-store backup/restore proof establishes that metadata and object bytes share one recovery point. | Verify every restored content reference against the exact object bytes and expected digest; reject missing, substituted or scope-mismatched objects before exposing evidence. | Object-store provider, independent backup custody and coordinated metadata/content restore remain unestablished. |
| Recovery records, manifests, checkpoints and independent witness | Provider-neutral reference contracts and local conformance evidence exist, but no independent durable production recovery-source/witness adapter, separate administration or trusted checkpoint custody is established. | Verify signed manifests, completeness, ordered record roots, checkpoint lineage and anti-rollback state against a separately trusted recovery source before treating the restored history as complete. | A signed receipt or same-database copy is not proof of independent durability. Provider, trust-root, key-custody and independent-custody decisions remain governed. |
| Model/provider external effects and usage settlement | TIA invocation and usage ledgers explicitly preserve uncertain outcomes; external provider effects are not rolled back by restoring a local database. | Reconcile stable invocation/request identity and authoritative provider outcome before any retry or settlement. A restored local record alone must not turn an unknown external effect into success or failure. | Preserve no-blind-replay and approval gates. Financial/provider settlement remains Owner-gated. |

### Recovery acceptance invariants

A future controlled restore drill must prove all of the following for its explicitly approved recovery set; this list does not authorize such a drill:

1. **Schema lineage:** every included component has the expected migration version/checksum and no unexplained relation or sequence.
2. **Cross-store identity:** source outbox, Foundation audit event, invocation and reconciliation records retain exact stable identities and immutable-content bindings.
3. **No blind replay:** `UNKNOWN`, provider-effect uncertainty and terminal quarantine remain fail-closed; restore does not silently release, retry or settle them.
4. **Monotonic evidence:** audit sequence/high-water, witness/checkpoint lineage and manifest completeness do not move backward or conceal gaps.
5. **Identity safety:** restored sessions, revocations, credentials and replay state are revalidated before workload access; the bounded PostgreSQL Foundation authentication path must be reconciled with replay migration ownership, denial/UNKNOWN failure coverage and production TIA composition before workload access is accepted.
6. **Content integrity and scope:** evidence metadata resolves to the exact verified object bytes within the same authorized Group/Company/Business scope.
7. **Measured recovery:** record the actual recovery point, data-loss window, elapsed restore time, duplicate/missing effects and independent reviewer disposition. Numeric RPO/RTO and retention targets remain TBD until approved; do not invent defaults.

### Explicit ordering conclusion

The evidence supports **dependency checks**, not a universal chronological order such as “restore Foundation first” or “restore TIA first.” The stores have separate commit boundaries, and their backup timestamps, retention, failure domains and recovery points have not been established as a coordinated set. Any eventual sequence must be derived from an approved recovery-set manifest and tested against cross-store skew. Until then, all restore, replay, append-release and production cutover actions remain separately governed and fail-closed.

This map is documentation-only. It does not create a backup, perform a restore, change a schema, select a provider, authorize replication, release quarantine, or establish W1/#521 or TIA #455 acceptance.

 
## DB3 logical-replication CI slice — 16 December 2026

PR #1590 merged as `25240f7b358c1f00acd7d2ce0fcf160b74e19164`. It adds a disposable PostgreSQL 17 publisher/subscriber conformance test for initial snapshot, ordered INSERT/UPDATE/DELETE delivery, pause/resume catch-up, local identity-sequence non-replication and promotion-style sequence reseeding.

Exact-head validation on `c65913edd5ba914ffbbe97fad1ab7d134af53d96`: PostgreSQL Persistence Conformance #49685658493 passed 507 tests; Final Enterprise Batch #49685658346 passed 1,055 tests with zero failures/errors/skips; DB2-L AST Census #49685658196 and Project Activity Ledger #49685658233 succeeded.

This is a disposable CI mechanics proof only. It does not establish hosted Supabase/Neon connectivity or compatibility, schema/DDL migration, single-writer fencing, independent failure domains, measured RPO/RTO, automated failover/failback, backup/restore acceptance or production HA. No hosted provider, database, credential, replication slot or production data was changed. #1358 remains open.

## 13. TIA business HTTP PostgreSQL composition revalidation — 16 December 2026

PR #1644 merged as `796aadf07e7c6ec19d9749ea577b6617285bbfe0`; PR #1645 merged as `df4a38f27c97733045d333d29154607aaa55d291`.

A bounded **business HTTP application composition factory** now exists at `src/tia/postgres_runtime.py`:

- `build_postgres_tia_composition` requires a caller-managed PostgreSQL connection and a Foundation application whose repository exposes that exact same connection.
- It constructs all eleven TIA business PostgreSQL repositories over that object, verifies connection identity, composes the TIA services, and calls the existing API factory with the same Foundation application and the TIA application.
- An optional PostgreSQL D03 project-link repository is accepted only when it shares the exact same connection. The existing `PostgreSQLResearchProjectLinkRepository` remains the adapter; the factory does not create a parallel D03 master.
- The factory does not apply migrations, own/close the connection, start workers, activate providers, dispatch RFQs or perform external commercial actions.
- The explicit TIA business migration plan remains separate and opt-in. No migration was run by either PR.

Exact-head evidence:
- PR #1644: PostgreSQL Persistence Conformance 522 passed; Final Enterprise Batch 1,055 passed with zero failures/errors/skips; TIA Operational Acceptance, D03, provider, census and ledger checks succeeded.
- PR #1645: PostgreSQL Persistence Conformance 533 passed; Final Enterprise Batch 1,055 passed with zero failures/errors/skips; TIA Operational Acceptance 61 passed; D03, Discovery Provider, Governed Provider, DB2-L Census, W1 D05 Census and Project Activity Ledger checks succeeded.

### Revised composition disposition

The 15 December bounded negative finding that `TIAApplication(` had only test constructor call sites is superseded for the **TIA business HTTP application**: a non-test reusable factory now constructs it and injects it into `create_app`.

This does not change the separate Agent/Runtime findings:
- `src/tia/agents/runtime.py` remains the SQLite reference runtime.
- No PostgreSQL `TIAAgentRuntime`, worker lifecycle, provider registry, model runtime or Agent/Runtime production composition is claimed.
- The module-level `app = create_app()` in `src/ai_group_api/app.py` still passes no TIA application and therefore does not register TIA routes.
- No deployment source caller for `build_postgres_tia_composition` has been identified. Production API reachability remains UNKNOWN / NOT ESTABLISHED.

The new factory and request vertical-slice tests do not prove the complete request-to-report journey on PostgreSQL, persisted HTTP correlation, every read-after-access audit acknowledgement path, independent failure domains, backup/restore acceptance, W1/#521, DB2-L/#1358 or TIA Production/#455 closure. Those remain separate dependency gates.

No Supabase database was inspected, migrated or written during these code merges. Supabase verification remains deferred until the database integration step in the execution sequence.


## 14. PostgreSQL Foundation workload-authentication status correction — 19 December 2026

This section supersedes the stale negative finding in §7.8 and the original Foundation row in §12. Current main already contains a bounded PostgreSQL-backed Foundation application path; the remaining DB2-L gap is not total absence of authentication/session application code.

### 14.1 Verified current-main path

- `PostgreSQLFoundationWorkforceRepository` composes `PostgreSQLIdentityBindingStore` and `PostgreSQLIdentitySessionStore` over the caller-managed psycopg connection. Its `workload_replay_store` property remains `None`.
- `FoundationApplication` detects the psycopg repository connection and constructs `PostgreSQLWorkloadCredentialReplayStore` when no replay store is injected or exposed. It requires an idle connection for this composition and commits the replay table initialization.
- Configured workload verifier/issuer/audience produce the existing `WorkloadIdentityBoundary`; `FoundationApplication` exposes authenticate, exact-scope permission check and temporary-session revocation methods.
- `test_foundation_application_composes_postgres_identity_and_replay_participants` verifies the selected adapter types and shared identity/session objects.
- `test_foundation_application_authenticates_authorizes_and_revokes_on_postgres` uses a synthetic verifier and seeded identity, binding, active assignment and permission. It authenticates the virtual agent for exact role/scope, checks standalone scoped permission, revokes the session, verifies the session is inactive and the authentication/permission/revocation events exist, and confirms the revoked session cannot be resumed.
- Separate replay tests cover exact one-time identity, expiry cleanup, refusal inside an active caller transaction, schema initialization transaction ownership, cleanup rollback and concurrent same-credential consumption exactly once.

### 14.2 Transaction ownership correction under review

The successful authentication integration test previously called `self.connection.commit()` immediately after `authenticate_virtual_agent()`. Source inspection traced this to a plain SELECT in `PostgreSQLIdentityBindingStore.get()`: the external binding lookup opened an implicit psycopg transaction before the Foundation session+audit transaction began. The latter nested under that transaction and depended on caller-side commit.

PR #1719 was merged as `71a39e555bb3cc55113163a187eaf6976ca6d067`. It changes standalone binding reads to own/close a read transaction when idle and to participate without closing a caller-owned transaction when one is active. Its tests require idle return, fresh-connection visibility of the session and success audit without a caller commit, and preservation of caller-owned UoW state.

Exact-head results on `f98b0f590b3d0451ef84b26e091371504629e6eb`:
- TIA PostgreSQL Persistence Conformance run `50425915429`: SUCCESS — **538 passed in 16.27s**.
- TIA DB2-L AST Census run `50425915458`: SUCCESS.
- W1 D05 AST Audit Producer Census run `50425915452`: SUCCESS.
- Push Activity Ledger `50425910062` and pull-request Activity Ledger `50425915413` / `50425926056`: SUCCESS.
- Final Enterprise Batch Acceptance Tests run `50425915387`: SKIPPED; no enterprise batch pass is claimed.
PR #1719 is merged. These exact-head tests are bounded CI evidence, not DB2-L/W1 or production acceptance. PR #1720 merged as `3f8267bf30dc92b7c2a57e4949468cd6d22b6060`, implementing checksummed replay-table migration ownership in code and tests. No production schema migration or cutover was run.

### 14.3 Remaining acceptance limits

1. Current main now routes `workload_credential_replays` through the shared checksummed PostgreSQL migration runner under component `group_foundation.workload_credential_replays`, version 1. Exact verification covers the four columns, composite primary key, row invariants and absence of non-internal triggers; legacy tables are adopted only after verification. PR #1720 exact-head PostgreSQL conformance passed 542 tests. No production database migration/cutover was run.
2. Replay consumption is a separate adapter-owned committed transaction before identity binding/assignment validation and before session+audit creation. Do not flatten this into a single transaction or claim cross-store atomicity.
3. The integrated test uses a synthetic verifier. No production credential issuer/provider, key custody/rotation, attestation or live credential integration is established.
4. PR #1723 merged as `aa641fc7fed446a3f6c39ca001d9af4f2994a4f5` and adds disposable PostgreSQL integration tests for unmapped subjects, inactive bindings, role/assignment mismatch, human-workforce bindings presented as virtual agents, and success-audit append failure. Exact-head PostgreSQL conformance passed 547 tests in 16.49s. These tests prove the listed denial audits/no-session outcomes and session+audit rollback when success-audit append fails, while the earlier replay marker remains consumed. They do not prove every invalid issuer/audience/identity/assignment case, denial-audit append-failure handling, commit-ack-loss/UNKNOWN recovery, or process-loss recovery.
5. PR #1726 merged as `c0aef8a1e1fa64aa0d31c11c5a47e554573e05cb` adds a test-only commit-ack-loss characterization: the session+success-audit transaction commits, but the application raises before returning the context/session ID; the replay marker remains consumed and blind retry is denied. Exact-head PostgreSQL conformance passed 548 tests in 17.68s and the Final Enterprise Batch/D01-D09 suite passed. This demonstrates an unresolved UNKNOWN outcome, not recovery: no typed UNKNOWN, same-identity status/read-back resolution or process-loss recovery is implemented. The test still does not prove production wiring of `FoundationAgentCapabilityAuthorizer`, model-usage actor resolver, provider-usage-overrun authorizer, all injected authorizer ports, TIA worker/API factories or a PostgreSQL Agent/Runtime root.
6. No independent witness, complete GAP-07 history enumeration, independent Foundation/TIA failure domains, backup/restore or production runtime activation follows from this application test.

**Disposition:** bounded PostgreSQL Foundation authentication/session application code and tests exist; the earlier claim of total absence is superseded. Replay migration ownership is now implemented, and the denied-path plus commit-ack-loss characterization tests are in current main. DB2-L/#1358 remains OPEN pending explicit UNKNOWN recovery/status lookup, process-loss recovery, full Agent/Runtime consumer/participant inventory, production TIA composition, cross-store recovery and backup/restore evidence. W1/#521 and production/#455 remain separately OPEN/GATED.


## 15. Fresh bounded Agent/Runtime consumer census

The TIA DB2-L dependency census artifact from workflow run `50428274345` (head `03a4ec8ef93bc54cd7c5bcfd50d8160479a6832e`) was downloaded and inspected after PR #1727. It reports:

- 355 source Python files and 356 test/reference Python files.
- 410 files with bounded connection/transaction/target-symbol indicators: 167 source files and 243 test files.
- 14 target-symbol families in the report. For the inspected PostgreSQL Agent/Runtime adapter symbols, observed constructor call sites are test-only; no source call-site construction was found.
- `build_tia_agent_runtime` has 11 call sites, all in `tests/test_tia_runtime_composition.py`; its source definition remains `src/tia/agents/runtime.py`.
- The source runtime builder remains SQLite-bound: it accepts `SQLiteAgentTaskStore` and directly constructs `SQLiteModelUsageAuditOutboxRelay` and `SQLiteTIAReconciliationStore`.
- The census finds test-only constructor call sites for `PostgreSQLAgentTaskStore`, `PostgreSQLTIAToolInvocationLedger`, `PostgreSQLModelInvocationLedger`, `PostgreSQLModelUsageAuditOutboxRelay`, `PostgreSQLModelUsageGuard`, `PostgreSQLTIAReconciliationStore` and `PostgreSQLDiscoveryCandidateToolAdapter`.
- Existing PostgreSQL source adapters are present separately, including task store, tool invocation ledger, model invocation ledger, model usage audit/governance, reconciliation and Foundation workforce port. Their presence does not establish a PostgreSQL Agent/Runtime composition.

**Bounded interpretation:** this census strengthens the distinction between implemented PostgreSQL adapters and an activated/composed PostgreSQL TIA runtime. It does not prove global absence: reflection, dynamic imports, runtime-generated factories and external repositories are not resolved. Connection-like parameters and transaction calls are indicators, not proof of shared identity/transaction ownership; call-site matches do not establish production reachability.

**Disposition:** no production TIA runtime composition or cutover is evidenced. Continue the complete participant/transaction-owner and cross-store recovery inventory. Runtime builder/provider-neutral composition remains sequenced after W1 Foundation conformance under Option A; W1/#521 and DB2-L/#1358 remain OPEN. No runtime/schema/API/permission/credential/provider/deployment change is authorized by this census.


## 16. PostgreSQL workload-auth denial-audit failure characterization — 19 December 2026

PR #1730 merged as `c3f258be1adf196cbd7d599a49f00f155504483b`. It adds a test-only PostgreSQL characterization in `tests/test_postgres_foundation_workforce_repository.py`:

- A synthetic credential verifies for an unmapped subject. The replay marker is consumed by the separate replay-store transaction before Foundation workforce resolution.
- A disposable PostgreSQL trigger rejects the subsequent `identity.workload.authentication.failure` audit insert.
- `FoundationApplication.authenticate_virtual_agent()` propagates the database sink exception instead of returning its intended `AccessDeniedError`.
- The denial-audit transaction rolls back; no denial event and no identity session are persisted.
- The earlier replay marker remains committed, and the PostgreSQL connection returns idle after the failed append.

Exact-head validation on `fc35604e5e150baf52b349f217d8591ed09a4f35`:
- TIA PostgreSQL Persistence Conformance run `50430750776`: SUCCESS — 549 passed in 26.88s.
- TIA DB2-L AST Census run `50430750773`: SUCCESS.
- Project Activity Ledger run `50430750802`: SUCCESS.
- Final Enterprise Batch run `50430750840`: SKIPPED.

**Bounded interpretation:** the test covers the unmapped-subject / credential-verification-failure audit branch only. Source inspection also shows separate principal-denied and assignment-denied branches using the same `_append_audit_in_transaction` helper, but their audit-failure cases are not independently tested here. Do not claim the full denial matrix is closed.

**D01 consequence:** the replay marker is durable while the intended denial record is absent and the caller sees a database exception rather than a typed domain denial. This is fail-closed with respect to session creation, but it leaves an audit-evidence gap and an ambiguous caller-visible result. No typed UNKNOWN, durable recovery/quarantine record, same-identity status/read-back operation, process-loss recovery or retry protocol is implemented. Do not blindly retry or create a replacement credential identity.

No production code, schema, API, permission, identity, credential, provider, runtime, retention, deployment or external effect changed. DB2-L/#1358, W1/#521 and production/#455 remain OPEN/GATED.


## 17. Full observed workload-auth denial-audit failure matrix — 19 December 2026

PR #1732 merged as `39d3913303385656d257305cb3203491ce725318`, extending PR #1730's unmapped-subject test. The disposable PostgreSQL suite now injects audit append failure into all three observed `FoundationApplication.authenticate_virtual_agent()` denial branches:

| Denial branch | Audit action | Test evidence |
|---|---|---|
| Credential verification / replay rejection or unmapped subject | `identity.workload.authentication.failure` | PR #1730 injects a trigger failure for an unmapped subject after replay consumption. |
| Principal is not an active registered virtual agent (including human workforce binding) | `identity.workload.authentication.denied` | PR #1732 injects a trigger failure for a virtual-agent identity bound to a human workforce employee. |
| No active assignment matches requested role and exact scope | `identity.workload.assignment.denied` | PR #1732 injects a trigger failure for a valid virtual agent with a non-assigned role. |

For each branch, the tests establish:
- The PostgreSQL sink exception escapes rather than the intended `AccessDeniedError`.
- The replay marker was committed earlier and remains present.
- The denial-audit transaction rolls back; no corresponding denial event is present.
- No identity session is created.
- The connection returns idle after the failed append.

PR #1732 exact-head validation on `a2ab8e96dae0b777d5063e18fe9a890ffcd9236a`:
- TIA PostgreSQL Persistence Conformance run `50431139805`: SUCCESS — 550 passed in 27.14s.
- TIA DB2-L AST Census run `50431139796`: SUCCESS.
- Project Activity Ledger run `50431139777`: SUCCESS.
- Final Enterprise Batch run `50431139791`: SKIPPED.

**D01 interpretation:** the failure matrix is now covered for all three source branches, but only as test characterization. It proves fail-closed session behavior and an audit-evidence gap: replay is consumed, the denial event is absent, and the caller receives a raw persistence exception. It does not implement typed UNKNOWN, durable quarantine/incident state, same-identity status/read-back, process-loss recovery, or an approved retry/reconciliation protocol. No blind retry or replacement credential identity.

No production code/schema/API/permission/credential/provider/runtime/retention/deployment change. D01 operations closure, GAP-06/GAP-07, W1/#521, DB2-L/#1358 and production/#455 remain OPEN/GATED.


**Cause-coverage precision:** PR #1730 injects the `AuthenticationError` branch using an unmapped subject after valid synthetic claims and replay consumption. It does not independently inject a verifier exception, malformed claims, issuer/audience mismatch, expiry/not-before/lifetime rejection, duplicate replay, or missing credential. Those inputs also map into the same application-level catch block in source, but their distinct validation causes are not individually covered by this failure-injection test.


## 18. Workload credential-validation denial-audit failure causes — 19 December 2026

PRs #1734 and #1735 extend the PostgreSQL failure-injection tests for the `identity.workload.authentication.failure` branch. The injected denial-audit append failure now covers these underlying inputs:

| Validation cause | Test coverage |
|---|---|
| Verifier raises an exception | PR #1734 |
| Verifier returns malformed claims | PR #1734 |
| Issuer mismatch | PR #1734 |
| Audience mismatch | PR #1735 |
| Expired credential | PR #1734 |
| Future `issued_at` | PR #1735 |
| Future `not_before` | PR #1735 |
| Lifetime exceeds 900-second bound | PR #1735 |
| Missing credential ID | PR #1735 |
| Duplicate replay | PR #1734 |
| Missing credential | PR #1734 |
| Valid claims with unmapped subject | PR #1730 |

For each input, the trigger rejects `identity.workload.authentication.failure`; the raw PostgreSQL sink exception escapes rather than the intended domain denial. No denial audit or session is persisted. Replay state is cause-specific: invalid/missing claims do not consume a marker; the duplicate-replay case retains its pre-existing marker exactly once; the unmapped-subject case consumes and retains the marker before binding resolution.

Exact-head evidence:
- PR #1734: PostgreSQL conformance run `50431451061`: 551 passed in 16.39s; DB2-L AST and Activity Ledger succeeded; D01-D09 batch passed 1,055 tests.
- PR #1735: PostgreSQL conformance run `50431619786`: 551 passed in 25.75s; DB2-L AST run `50431619817` and Activity Ledger run `50431619861` succeeded; Final Enterprise Batch was skipped.

**Bounded disposition:** the observed credential-validation causes plus principal-denied and assignment-denied branches now have test-only denial-audit failure injection. This is not a production fix. The caller still receives a raw persistence exception, the denial evidence is absent, and no typed UNKNOWN/quarantine/status-read-back/process-loss recovery exists. No blind retry or replacement credential identity. D01 operational closure and DB2-L acceptance remain OPEN/GATED.


## 19. Foundation workload-auth denial source identity and recovery boundary — 19 December 2026

Current `FoundationApplication.authenticate_virtual_agent()` has three distinct denial audit producers:

| Branch | Action | Event identity / target metadata | Scope metadata |
|---|---|---|---|
| Credential verification, replay rejection, unmapped/inactive external binding | `identity.workload.authentication.failure` | `event_id` is generated as a fresh random UUID per call; `resource_type=workload_credential`; `resource_id=credential_attempt`; actor SYSTEM. | `identity:workload` |
| Principal is not an active registered virtual agent | `identity.workload.authentication.denied` | Fresh random UUID per call; `resource_type=workload_identity`; `resource_id=principal_id`; actor SYSTEM. | `employee:{employee_id}` |
| No active assignment for requested role/scope | `identity.workload.assignment.denied` | Fresh random UUID per call; `resource_type=workload_identity`; `resource_id=principal_id`; actor employee ID. | `business:{business_id}` |

The success path similarly generates a fresh random event ID inside the session+audit transaction. The current audit producer interface is `append_audit(...)` through `_append_audit_in_transaction`; this path does not expose a source-stable attempt/event ID to the caller, a typed append receipt, an exact event read-back handle, or a durable recovery status.

### Transaction and failure topology

- `WorkloadIdentityBoundary` validates claims and consumes the replay identifier in a separate adapter-owned committed transaction before external identity binding and Foundation workforce/assignment resolution.
- A successful authentication writes the identity session and success audit together in a later Foundation repository transaction.
- PRs #1730/#1732/#1734/#1735 characterize denial-audit append failures: the raw persistence exception escapes instead of the intended `AccessDeniedError`; the denial audit transaction rolls back; no session is created; and any replay marker committed earlier remains.
- PR #1726 separately characterizes success-session+audit commit acknowledgement loss: the session and success audit can exist although the caller receives an exception before the trusted context/session ID is returned. The replay marker remains consumed and blind retry is denied.

### GAP-06 / GAP-07 consequence

The observed workload-auth denial producer currently lacks the stable source-to-target identity and typed append/read-back contract needed to resolve a lost acknowledgement safely. A newly generated random event ID is not durably bound to the replay credential identity or to a recoverable authentication attempt before the append. The fixed `credential_attempt` target is not a unique source identity. The existing exact-event lookup primitive cannot help unless the original immutable event identity/content can be reconstructed and authorized.

The Foundation audit history API also does not yet provide GAP-07 pinned snapshot/high-water, deterministic page order, bound cursor, count/root and terminal completeness proof. Exact-event lookup is not complete enumeration.

### Governance boundary / next dependency order

- D01-W1-GAP06-GAP07-001 already requires PENDING/COMMITTED/REJECTED/UNKNOWN distinction, quarantine on ambiguity, same stable identity, incident handling, no blind retry and fresh authorization. Operational ownership, alerting/escalation and runbook acceptance remain open.
- D02 must first prepare a source-specific identity/actor/scope/UoW/receipt/acknowledgement/recovery proposal. This analysis does not approve a new event ID derivation, claims fingerprint, credential metadata, audit schema, API, replay-store association or recovery endpoint.
- D04 must review any proposed credential/identity linkage and metadata minimization. Do not place bearer credentials or raw token material in audit.
- D05 must confirm the exact policy/action boundary before any new cross-domain witness mapping; do not infer a wildcard or include these actions in EC-07.
- Architecture/Security review the concrete proposal and failure-domain/read-back model; D01 then converts only an accepted contract into an operational procedure.
- No runtime/API/schema/migration/permission/credential/provider/retention/deployment or production change is made or authorized. W1/#521, DB2-L/#1358 and production/#455 remain OPEN/GATED.


## 20. Workload-auth denial-audit COMMIT acknowledgement loss — 19 December 2026

PR #1738 merged as `1f013d6f33889f9653dcc65243a1a2404f1e6e11`. It adds a PostgreSQL test-only characterization where the denial audit transaction commits successfully, but the application loses the COMMIT acknowledgement:

- A valid synthetic credential for an unmapped subject consumes the replay marker in the separate replay-store transaction.
- `authenticate_virtual_agent()` attempts the `identity.workload.authentication.failure` audit append.
- The real Foundation repository transaction commits the denial event; an injected exception is raised immediately after commit.
- The caller receives `psycopg.OperationalError` rather than the intended `AccessDeniedError`.
- Exact database inspection confirms the denial event exists, the replay marker remains, no session exists, and the connection is idle.
- The committed event uses a random per-call event ID and generic `workload_credential / credential_attempt` target. The caller receives neither that ID nor a typed receipt/read-back handle.

Exact-head validation on `9943f298755902e5c7436b2371dba1f3aeb0b8e2`:
- TIA PostgreSQL Persistence Conformance run `50432240063`: SUCCESS — 552 passed in 21.13s.
- TIA DB2-L AST Census run `50432239916`: SUCCESS.
- Project Activity Ledger run `50432240132`: SUCCESS.
- Final Enterprise Batch run `50432239914`: SKIPPED.

### Distinguish the two denial-audit failure outcomes

- PRs #1730/#1732/#1734/#1735 inject append rejection before commit: no denial event is persisted; replay state is retained according to the validation stage; no session is created; raw sink exception escapes.
- PR #1738 injects acknowledgement loss after commit: the denial event is persisted, replay remains, no session is created, but caller still receives a raw persistence exception and cannot identify the event through a returned receipt.

**D01/GAP-06 consequence:** both outcomes fail closed for session creation, but they are different durable states. Without a caller-known stable event/attempt identity and typed receipt/status lookup, the caller cannot distinguish them safely. Do not retry, mint a replacement identity, or infer event absence from the exception. Typed UNKNOWN, same-identity read-back/reconciliation, durable quarantine/incident handling and process-loss recovery remain unimplemented. No production code/schema/API/permission/credential/provider/runtime/deployment change.


## 21. Existing Foundation typed-denial receipt pattern versus workload-auth path — design reference only

Current `ScopedAccessMixin` provides an existing internal reference pattern:

- `_append_authorization_audit(event)` calls `repository.append_audit_once(event)` and validates an `AuditAppendReceipt` with schema `tia.foundation.audit-append.v1`, exact event ID, exact content SHA-256, typed status/result code and transaction-reference constraints.
- COMMITTED is accepted only for an approved committed result code and no transaction reference. STAGED is accepted only when explicitly allowed and the repository declares atomic staged append in the caller-owned UoW with a non-empty transaction reference.
- `_append_denial_audit(event)` preserves the original `AccessDeniedError` / `RecordNotFoundError`; an unconfirmed receipt produces only a fixed payload-free diagnostic, and logging-handler failures are suppressed.

The workload-auth path in `FoundationApplication` does **not** currently use this helper. It calls `_append_audit_in_transaction(event)`, which wraps `repository.append_audit(event)` in a repository transaction and returns no typed receipt. The PR #1730/#1732/#1734/#1735/#1738 tests show the consequences: append rejection or lost commit acknowledgement can replace the intended AccessDeniedError with a raw persistence exception.

**Important limitation of the reference pattern:** the existing typed denial helper is best-effort diagnostic behavior. It does not create a durable denial-gap record, quarantine the affected identity/scope, create an Operations incident, provide alert delivery, or support restart/process-loss recovery. Its in-memory receipt tests are not proof of PostgreSQL workload-auth conformance.

### D02 proposal questions — no choice made

Before any implementation, D02 should evaluate a source-specific Foundation workload-auth receipt path against these questions:

1. **Identity:** What immutable attempt/event ID is known before append and durably bound to the replay marker without storing bearer credentials or raw token material? No derivation is selected.
2. **Content:** What exact minimal immutable metadata is fingerprinted, and what canonicalization version applies? Claims fingerprint and credential-linkage fields require D04 review.
3. **Transaction owner:** Does the denial audit append join the Foundation transaction or own a separate commit? How is this reconciled with the already separate replay-marker commit?
4. **Receipt:** Which typed statuses/result codes and transaction references are valid? How does a caller distinguish REJECTED from UNKNOWN and COMMITTED-with-lost-response?
5. **Read-back:** What exact same-identity status/read-back operation is available, and how does it avoid relying on incomplete history enumeration?
6. **Operations:** What durable quarantine/incident record, alert ownership, escalation, retry limit and restart procedure implement D01's approved UNKNOWN rule?
7. **Policy:** Which exact D05 action schedule and actor/scope mapping covers each of the three workload-auth denial actions? No wildcard or EC-07 inclusion is inferred.

Dependency order remains D02 source proposal → D04 metadata/minimization review and D05 exact policy mapping → Architecture/Security review → D01 operational procedure/acceptance → Owner gates where applicable. No production code, schema, API, permission, credential, provider, retention, deployment or runtime behavior is changed or approved by this reference analysis.
