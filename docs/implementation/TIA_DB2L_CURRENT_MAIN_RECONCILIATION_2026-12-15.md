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

### 7.4 Census confidence and limits

- The search establishes a strong negative finding for the named symbols and repository call sites on this exact main snapshot: no production caller of `build_tia_agent_runtime` and no production constructor composition for the named PostgreSQL TIA adapters were found.
- This is not a formal proof against dynamic imports, reflection, external deployment repositories, runtime-generated factories, or consumers outside this repository.
- The direct SQLite module census plus the named factory/symbol call-site search is now a reproducible bounded source census; a complete dependency graph still needs automated import/AST and dependency-injection tracing.
- Do not introduce a PostgreSQL runtime factory as a workaround for the still-open Foundation/W1 authority and audit gates. First close the approved architecture and transaction-owner decisions.

## 8. Remaining #1358 acceptance work







The following remain open and must not be inferred complete from the evidence above:

1. Complete the direct and indirect TIA Agent/Runtime persistence consumer census. Classify every store/callsite as PostgreSQL-ready, migrated, intentionally SQLite-bound/reference-only, or blocked by Foundation composition. Include connection identity, schema owner, transaction owner, commit/rollback behavior, audit event class, retry/idempotency and UNKNOWN outcome.
2. Close the remaining participant edges not yet proven by the bounded matrix: Foundation identity/session and authorization, production workforce/capability/approval composition, audit storage topology, and the complete runtime root.
3. Prove the cross-store audit/outbox contract, including append-before-ack, stable event identity, idempotent read-back, commit acknowledgement loss, restart recovery and no-blind-replay. Do not assume two physical databases share atomicity.
4. Keep `src/tia/agents/runtime.py` as the SQLite reference composition until the complete Foundation transaction and W1 authorization/audit gate is accepted. Do not create a production PostgreSQL runtime composition as a substitute for that gate.
5. Only after the above are accepted, define any remaining bounded adapters/migrations and run the complete PostgreSQL 17 plus SQLite conformance matrix.

## 9. Unchanged gates and safety boundaries

- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN and blocks W2.
- TIA production integration / Issue #455 remains OPEN and gated.
- Issue #1358 remains OPEN; this document does not close its inventory, cross-store or runtime acceptance criteria.
- The `AI-Group-W1-Test` database is a non-production test target. No production Supabase project, Neon project, production schema, live runtime, paid provider, external data transfer, supplier outreach or deployment is authorized by these changes.
- The 13-component business migration does not include Agent/Runtime tables. No Agent/Runtime migration was run in Run #49590142340.

## 10. Next dependency-safe sequence

1. Automate the source-to-test dependency graph using AST/import analysis and DI/factory tracing, then reconcile any dynamic or external consumers.
2. Extend the transaction failure/recovery matrix across all remaining Foundation and TIA participants, including commit acknowledgement loss, restart recovery, duplicate delivery, quarantine and UNKNOWN outcomes.
3. Resolve only evidence gaps that do not require changing the W1 authority, audit topology, independent-assurance or production-provider decisions.
4. Keep Agent/Runtime migrations, production composition and activation blocked until #521/W1 and TIA #455 are accepted through their required governance process.
