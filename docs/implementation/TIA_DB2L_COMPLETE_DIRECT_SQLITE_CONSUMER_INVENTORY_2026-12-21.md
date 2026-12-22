# TIA DB2-L — Complete Direct-SQLite Consumer Inventory

**Snapshot:** 21 December 2026  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Baseline main:** `8939e86df3b80dcb9d2f6366497aaf257b179602`  
**Issue:** #1358  
**Purpose:** Expand the earlier eight-module Agent/Runtime classification into a bounded repository-wide direct-SQLite inventory of `src/tia`, distinguish domain repositories from Agent/Runtime dependencies, and record the current PostgreSQL counterpart and evidence limits.

## 1. Method and limits

A bounded GitHub source search for `sqlite3`, `from sqlite3`, and `import sqlite3` across the current `src/tia/` tree identified **21 distinct Python modules** with direct SQLite imports. The inventory below is a source-level census of direct imports, not a proof of all runtime database use.

It does not establish:
- indirect or dynamically imported SQLite consumers, reflection, plugin entry points, externally supplied factories, deployment reachability or environment-specific composition;
- complete parity between every SQLite and PostgreSQL adapter;
- that a PostgreSQL counterpart is called by a production composition root merely because the class exists;
- production schema migration, backup/restore, retention, connection lifecycle, independent failure domains or cutover readiness.

The earlier `TIA_DB2L_DIRECT_SQLITE_AGENT_MODULE_CLASSIFICATION_2026-12-21.md` remains useful for the eight modules it classified. This document adds the ninth Agent/ToolBroker-adjacent direct consumer (`discovery/tool_adapter.py`) and the twelve non-Agent TIA domain repositories.

## 2. Inventory summary

| Classification | Count | Disposition |
|---|---:|---|
| TIA business-domain repositories outside Agent/Runtime | 12 | PostgreSQL counterparts and shared SQLite/PostgreSQL conformance suites exist for all 12; coverage is distributed across eleven conformance files plus the ordered migration-plan suite. This is not a complete parity or production-acceptance claim. |
| Agent/Runtime, model/tool execution and audit consumers | 9 | PostgreSQL counterpart found for all 9; complete production Agent Runtime is still not established. |
| **Total direct-SQLite modules** | **21** | Bounded source census only. |

## 3. TIA business-domain repositories — 12 modules

| Direct-SQLite module | SQLite responsibility | PostgreSQL counterpart | Current disposition |
|---|---|---|---|
| `src/tia/analysis/repository.py` | Business-scoped commercial analysis records | `src/tia/analysis/postgres_repository.py::PostgreSQLCommercialAnalysisRepository` | Shared SQLite/PostgreSQL port, codec, duplicate, scope, ordering and transaction conformance: `tests/test_tia_analysis_risk_conformance.py`. |
| `src/tia/analysis/risk_repository.py` | Manual offer risk reviews | `src/tia/analysis/postgres_repository.py::PostgreSQLRiskReviewRepository` | Covered in `tests/test_tia_analysis_risk_conformance.py` alongside commercial analysis; manual disposition/evidence, duplicate, business isolation, ordering and transaction behavior. |
| `src/tia/analysis/operational_repository.py` | Versioned operational assessments | `src/tia/analysis/operational_postgres_repository.py::PostgreSQLOperationalAssessmentRepository` | Shared conformance and two-connection version-race tests: `tests/test_tia_operational_assessment_conformance.py`; migration is included in the ordered plan. |
| `src/tia/offers/sqlite_repository.py` | Supplier offer persistence and optimistic versioning | `src/tia/offers/postgres_repository.py` | Shared conformance covers decimal/source fidelity, natural-key and ID duplicates, business isolation, optimistic versioning, immutable identity and transaction ownership: `tests/test_tia_offer_conformance.py`. |
| `src/tia/evidence/sqlite_repository.py` | Evidence metadata and claim assessments | `src/tia/evidence/postgres_repository.py` | Shared conformance covers evidence/assessment round-trip, cross-business references, classification stability, scoped lists and transaction ownership: `tests/test_tia_evidence_conformance.py`. It does not authorize source retrieval or evidence trust. |
| `src/tia/outreach/sqlite_repository.py` | RFQ draft persistence | `src/tia/outreach/postgres_repository.py` | Shared lifecycle/version/scope/approval-reference conformance: `tests/test_tia_rfq_conformance.py`; dispatch/external communication remains separately gated. |
| `src/tia/requests/sqlite_repository.py` | Trade request persistence and versioning | `src/tia/requests/postgres_repository.py` | Shared port conformance: `tests/test_tia_trade_request_conformance.py`; additional PostgreSQL row-lock, rollback and two-connection stale-writer tests: `tests/test_tia_postgres_repository.py`. Both PostgreSQL suites now use unique schemas after PR #1864. |
| `src/tia/companies/sqlite_repository.py` | Counterparty profile persistence | `src/tia/companies/postgres_repository.py` | Shared conformance covers roles, sources, status, natural-key uniqueness, same-name cross-business separation, scoped reads and transactions: `tests/test_tia_counterparty_conformance.py`. Do not infer legal-entity or Company Factory acceptance. |
| `src/tia/reporting/sqlite_repository.py` | Generated TIA report persistence | `src/tia/reporting/postgres_repository.py` | Shared structured-field/Markdown codec, duplicate, scope, ordering and transaction conformance: `tests/test_tia_report_conformance.py`. Report correctness/acceptance is a separate concern. |
| `src/tia/discovery/sqlite_repository.py` | Discovery candidate persistence and duplicate suppression | `src/tia/discovery/postgres_repository.py` | Shared conformance covers retry idempotency, normalized identity, exact business/request reads, deterministic bounds, status CAS and transactions: `tests/test_tia_discovery_conformance.py`; governed ToolBroker adapter is separately tested. |
| `src/tia/verification/sqlite_repository.py` | Counterparty verification checks | `src/tia/verification/postgres_repository.py` | Shared conformance covers review/evidence fields, unverified outcome, duplicates, business isolation, ordered history and transactions: `tests/test_tia_verification_conformance.py`. Verification evidence quality remains separate. |
| `src/tia/research_integration/link_repository.py` | TIA-owned immutable D03 project-version links | `src/tia/research_integration/postgres_link_repository.py` | Shared conformance covers exact Group/Company/Business scope, bidirectional version uniqueness, retry identity and transaction ownership: `tests/test_tia_d03_link_postgres_conformance.py`. D03 remains system of record for project/evidence data. |

## 4. Agent/Runtime, model/tool execution and audit — 9 modules

| Direct-SQLite module | Responsibility | PostgreSQL counterpart | Current disposition |
|---|---|---|---|
| `src/tia/agents/task_store.py` | Task envelopes, leases, attempts and worker claims | `src/tia/agents/postgres_task_store.py` | PG adapter and real disposable-PostgreSQL worker integration tests exist. |
| `src/tia/agents/invocation_ledger.py` | Tool invocation idempotency, fencing and uncertainty | `src/tia/agents/postgres_invocation_ledger.py` | PG adapter and focused ToolBroker integration tests exist; EC-08 audit remains separate and gated. |
| `src/tia/agents/model_invocation_ledger.py` | Model attempt lifecycle and no-blind-replay | `src/tia/agents/postgres_model_invocation_ledger.py` | PG adapter and focused conformance tests exist. |
| `src/tia/agents/model_usage_governance.py` | Business-scoped LOCAL/FREE invocation reservations and outbox | `src/tia/agents/postgres_model_usage_governance.py` | PG adapter and focused conformance tests exist; token/cost settlement is not established. |
| `src/tia/agents/model_usage_audit.py` | FND-079 model-usage outbox relay | `src/tia/agents/postgres_model_usage_audit.py` | PG relay and recovery tests exist; it is not the EC-08 ToolBroker typed-audit port. |
| `src/tia/agents/sqlite_reconciliation.py` | Atomic reference coordination of reconciliation case, invocation and usage state | `src/tia/agents/postgres_reconciliation.py::PostgreSQLTIAReconciliationStore` | PG counterpart exists; complete runtime composition and all operational recovery controls remain open. |
| `src/tia/agents/sqlite_usage_overrun.py` | Owner-approved usage-overrun case store | `src/tia/agents/postgres_reconciliation.py::PostgreSQLTIAUsageOverrunStore` | PG counterpart exists; approval/settlement and production acceptance remain gated. |
| `src/tia/agents/runtime.py` | SQLite reference composition of worker, ToolBroker, model usage and audit dependencies | `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime` | **Partial counterpart:** PR #1985 lets the PostgreSQL worker runtime optionally expose the typed EC-08 ToolBroker graph under the exact same connection and Foundation authorizer; incident reconciliation must share the same invocation ledger. Still caller-composed and `NON_ACTIVATABLE`; managed close/resource ownership, full dependency graph and production acceptance remain open. |
| `src/tia/discovery/tool_adapter.py` | SQLite ToolBroker destination adapter for discovery candidate creation; exact same-connection fence across task store, invocation ledger, request and candidate repositories | `src/tia/discovery/postgres_tool_adapter.py::PostgreSQLDiscoveryCandidateToolAdapter` | PG counterpart and disposable integration tests exist, including scope, lease/fencing and lost destination commit-ack cases. This was omitted from the earlier eight-module Agent/Runtime table and is added here as the ninth direct consumer. |

## 5. Test evidence located in the current test tree

The following focused PostgreSQL test modules were found:
- `tests/test_tia_postgres_agent_task_store.py` and `tests/test_tia_postgres_agent_task_store_governed.py`;
- `tests/test_tia_postgres_tool_invocation_ledger.py`;
- `tests/test_tia_postgres_model_invocation_ledger.py`;
- `tests/test_tia_postgres_model_usage_governance.py`;
- `tests/test_tia_postgres_model_usage_audit.py`;
- `tests/test_tia_postgres_reconciliation.py`;
- `tests/test_tia_postgres_discovery_tool_adapter.py`;
- `tests/test_tia_postgres_runtime_composition.py`;
- `tests/test_tia_postgres_repository.py` (Trade Request repository);
- `tests/test_tia_d03_link_postgres_conformance.py`;
- `tests/test_tia_postgres_migrations.py`.

The initial inventory pass undercounted the existing business-domain conformance tests because it focused on dedicated PostgreSQL-prefixed filenames and did not inspect the shared SQLite/PostgreSQL mixin suites. The corrected source review found **eleven shared conformance modules covering all twelve business-domain direct-SQLite modules** (the analysis suite covers both commercial analysis and risk review). The suites instantiate both SQLite and PostgreSQL implementations against shared behavior contracts. The exact map is:
- Commercial analysis + risk review: `tests/test_tia_analysis_risk_conformance.py`.
- Operational assessments: `tests/test_tia_operational_assessment_conformance.py`.
- Offers: `tests/test_tia_offer_conformance.py`.
- Evidence + claim assessments: `tests/test_tia_evidence_conformance.py`.
- RFQ/outreach: `tests/test_tia_rfq_conformance.py`.
- Trade requests: `tests/test_tia_trade_request_conformance.py` and additional integration tests in `tests/test_tia_postgres_repository.py`.
- Counterparties/companies: `tests/test_tia_counterparty_conformance.py`.
- Reports: `tests/test_tia_report_conformance.py`.
- Discovery candidates: `tests/test_tia_discovery_conformance.py`.
- Verification checks: `tests/test_tia_verification_conformance.py`.
- D03 project links: `tests/test_tia_d03_link_postgres_conformance.py`.

`tests/test_tia_postgres_migrations.py` separately verifies the complete ordered business migration plan, read-only verification, repeat-apply idempotency and the expected relation/RLS inventory. `.github/workflows/tia-postgres-persistence.yml` provisions disposable PostgreSQL 17 and runs these suites. On PR #1864's exact head, PostgreSQL Persistence Conformance run `50824628830` succeeded.

This establishes existing test execution coverage, not exhaustive semantic parity. Tests cover the declared repository ports and their selected invariants; they do not prove every Group/Company/Business scope permutation, every database failure mode, indirect runtime reachability, complete Agent Runtime composition, operational acceptance or production readiness. The Trade Request tests' prior use of the default schema was corrected in PR #1864: both suites now create/drop unique schemas, and the second writer connection is bound to that same isolated schema.

## 6. Composition and transaction ownership findings

1. The SQLite `src/tia/agents/runtime.py::build_tia_agent_runtime` remains a SQLite reference composition. It is not the PostgreSQL worker factory.
2. `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime` is a bounded PostgreSQL worker composition. PR #1985 adds an optional typed EC-08 ToolBroker graph, sharing the exact Foundation agent authorizer and caller-owned connection; optional incident projection/reconciliation must share the same ToolBroker invocation ledger. PR #1987 adds `manage_postgres_tia_agent_runtime` / `ManagedPostgreSQLTIAAgentRuntime`, which adapts this graph to `worker_runner.py` with an explicit caller-supplied cleanup callback. The callback's actual resource ownership and cleanup ordering remain the responsibility of the host factory; no connection is implicitly closed.
3. `src/tia/postgres_runtime.py::build_postgres_tia_composition` is a separate business HTTP/API composition helper, not the Agent worker runtime.
4. The PostgreSQL Discovery Tool Adapter has a separate destination/ToolBroker integration test path, but it does not make the legacy `FoundationRegistryToolAuditSink` conform to EC-08. That sink still lacks the approved typed append receipt and exact read-back contract.
5. The FND-079 model-usage relay uses a separate Foundation connection and append-or-confirm recovery. It is a distinct outbox protocol; it does not establish cross-store atomicity or independent infrastructure failure domains.
6. No direct-SQLite import scan can prove that indirect consumers, dynamically loaded modules, external factories or deployment manifests do not instantiate SQLite.
7. **RLS/runtime database-role acceptance remains UNKNOWN:** TIA migration enables RLS on thirteen business tables and the shared migration ledger, but the bounded repository search found no CREATE POLICY or FORCE ROW LEVEL SECURITY declarations. The migration test verifies catalog flags only; it does not exercise a non-owner app role. The HTTP composition enforces shared connection identity but does not establish database role or tenant session context. See TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md. This is not a live deployment defect claim.

## 7. Revised DB2-L disposition

- **Direct-import inventory:** 21 modules identified; 21 mapped to a PostgreSQL counterpart, with the Agent Runtime row explicitly marked partial. This is a bounded static census, not a complete reachability proof.
- **Agent/Runtime classification:** 9 direct consumers, not 8; the missing row is `src/tia/discovery/tool_adapter.py`.
- **PostgreSQL adapter existence:** established for the listed rows by source. Adapter existence is not parity, composition, migration, operational or production acceptance.
- **Complete Agent Runtime:** NOT IMPLEMENTED / NOT ACCEPTED. The PostgreSQL worker composition now optionally exposes the typed ToolBroker graph and optional incident recovery graph, with exact authorizer/connection/invocation-ledger identity checks. It remains caller-composed, lacks the worker-runner managed `close()`/resource-owner contract, and does not prove live Foundation workload identity, independent production Witness, full cross-store acceptance or operational activation.
- **Transaction-owner inventory:** PARTIAL. Exact same-connection rules are proven for selected composed slices; the full set of repository, Foundation, approval, audit and deployment boundaries is not accepted.
- **RLS/runtime role:** UNKNOWN / NOT ACCEPTED. RLS-enabled catalog flags do not prove tenant policy enforcement; the production app role, BYPASSRLS posture, tenant-context lifecycle and policy matrix require Architecture/Security acceptance.
- **Production readiness:** NOT ESTABLISHED. W1/#521, DB2-L/#1358, production/#455, model routing/#417 and AI Group engine/#510 remain open/gated.

## 8. Recommended next engineering increment

Do not create another PostgreSQL adapter or duplicate conformance package. The existing eleven shared SQLite/PostgreSQL conformance modules cover all twelve business-domain direct-SQLite modules, and the central migration test covers ordered apply/verify/idempotency. The next increment should be **targeted gap analysis**, driven by failures or untested invariants visible in those suites:
- verify the exact per-repository port contract and distinguish Business-scoped reads from the D03 link's exact Group/Company/Business tuple;
- add only missing failure-mode, concurrency, commit-ack, schema-verification or codec cases supported by a concrete source-level requirement;
- keep migration verification and runtime composition reachability separate from repository-level conformance;
- do not infer full parity from the green shared suite.

The exact-head PR #1864 PostgreSQL Persistence Conformance run `50824628830` passed after Trade Request test schema isolation. Keep the model-only Agent Runtime non-activatable, and keep ToolBroker/EC-08 implementation blocked until D01/D04/D05 plus Foundation/Architecture-Security accept the authoritative typed-audit contract.

A separate security/operational gap now takes priority over further repository test duplication: obtain Architecture/Security disposition for the PostgreSQL app role and RLS trust boundary, as detailed in TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md. Do not add policies, grants or runtime tenant-context behavior before the role and policy contract is accepted.

**Conclusion:** the prior eight-module direct-SQLite Agent inventory was a useful subset, not the complete TIA direct-SQLite inventory. The expanded bounded census finds 21 modules, including nine Agent/Runtime/tool execution consumers. PostgreSQL counterparts exist for all rows, but the remaining issue is parity/conformance, complete composition, transaction ownership and operational acceptance—not simply the absence of adapter files.


## 9. RLS/runtime-role characterization update — PR #1869

A disposable PostgreSQL test now confirms default-deny behavior for a temporary NOLOGIN non-owner role with explicit table privileges when RLS is enabled and no policy exists. It confirms zero row visibility, zero UPDATE/DELETE effects, rejected INSERT and owner visibility. Exact-head PostgreSQL Persistence Conformance 50831085802 passed. This is not application-role or tenant-policy acceptance; see TIA_DB2L_POSTGRES_RLS_RUNTIME_ROLE_ACCEPTANCE_GAP_2026-12-21.md.

## 10. PR #1872 RLS characterization follow-up — 21 December 2026

- PR #1872 expanded the RLS default-deny test in `tests/test_tia_postgres_migrations.py` from one TIA business table to all thirteen RLS-enabled TIA business tables.
- Each table receives one synthetic owner-seeded row. A temporary NOLOGIN non-owner role with explicit table privileges is then denied SELECT visibility, UPDATE, DELETE and INSERT across all thirteen; catalog assertions confirm RLS enabled and zero row policies. The test confirms owner visibility and removes temporary grants/role.
- Exact-head PostgreSQL Persistence Conformance `50833929423`: **584 passed**. Final Enterprise Batch Acceptance `50833929653`, DB2-L AST Census `50833929827`, and Project Activity Ledger `50833929594` / `50833884033`: SUCCESS.
- PR #1872 merged as `371f9e897f0cd9e5e750b53b69e56a76a5e3e935`. This remains default-deny semantic characterization only; no app-role/tenant policy was selected and no production behavior changed.
- Existing repository-level conformance coverage remains eleven shared SQLite/PostgreSQL suites across twelve business-domain modules. RLS runtime-role acceptance is a separate Architecture/Security gate.


## 11. PR #1874 — PostgreSQL model-invocation COMMIT-acknowledgement loss characterization — 21 December 2026

- Added deterministic test-only fault injection in `tests/test_tia_postgres_model_invocation_ledger.py`: PostgreSQL COMMIT completes, then the caller-visible acknowledgement is dropped.
- First-attempt creation read-back finds exactly one durable attempt and `attempt_created` event; retry is blocked by the existing reconciliation-required guard.
- The `execution_started` transition read-back confirms durable state and event history; replaying the transition or creating a replacement attempt is rejected.
- Exact-head PostgreSQL Persistence Conformance `50839041257`: **586 passed**; Final Enterprise Batch Acceptance `50839041279`, DB2-L AST Census `50839041287`, and Project Activity Ledger PR/push runs `50839041197` / `50839014042`: SUCCESS.
- PR #1874 merged as `b1d4e75bb046dbf8542a8705d33cf8f93f711054`. Test-only: no production ledger behavior, schema, migration, runtime or provider behavior changed.
- This supplements the existing model-usage audit outbox and task-store commit-ack recovery tests; it does not close the full DB2-L runtime recovery gate or authorize activation.


## 12. PR #1877 — PostgreSQL Tool Invocation COMMIT-acknowledgement loss — 21 December 2026

- Added two deterministic test-only post-COMMIT acknowledgement-loss cases in `tests/test_tia_postgres_tool_invocation_ledger.py`.
- A committed first claim is read back as exactly one durable `started` invocation; a same-identity retry is blocked.
- A committed completion retains its cached result; only explicit completed-result replay returns it, and the ordinary claim path remains blocked.
- PR #1877 merged as `ae4100c5043443bed682c62adee77e3cd6e93f3f`. Exact-head PostgreSQL Persistence Conformance: **588 passed**; Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger: SUCCESS.
- Test-only; no production behavior, schema, migration, runtime or provider behavior changed.

## 13. PR #1878 — coordinated PostgreSQL reconciliation COMMIT-acknowledgement loss — 21 December 2026

- Added deterministic test-only post-COMMIT acknowledgement-loss coverage to `tests/test_tia_postgres_reconciliation.py`.
- The test proves the reconciliation case, provider usage reservation, tool invocation status and TIA audit outbox event commit atomically on the exact shared connection. Exact read-back confirms one event; replaying the identical decision/evidence returns the existing result without a duplicate.
- PR #1878 merged as `9431cd8ec9d6d5124e4926c157b607c25e4c7e7c`. Exact-head PostgreSQL Persistence Conformance: **589 passed**; Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger: SUCCESS.
- This closes only the tested acknowledgement-loss characterization for this transaction. It does not close cross-store Foundation delivery, EC-08 typed audit, RLS app-role acceptance, complete runtime composition, DB2-L #1358 or production readiness.


## 14. PR #1879 — reconciliation audit outbox source acknowledgement COMMIT loss — 21 December 2026

- Added deterministic test-only acknowledgement-loss coverage for `PostgreSQLTIAReconciliationStore.acknowledge_audit_outbox`.
- The committed source `delivered_at` transition is confirmed through exact pending-outbox and health read-back after the caller-visible COMMIT acknowledgement is lost. Repeating the same acknowledgement is an idempotent no-op.
- PR #1879 merged as `5262eac0d587bd0d073bddbcb48a44d10f191bfe`. Exact-head PostgreSQL Persistence Conformance: **590 passed**; Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger: SUCCESS.
- This is TIA source-side outbox state only. It does not claim successful Foundation destination delivery, independent witness durability, EC-08 acceptance or production relay readiness.


## 15. Transaction ownership and operational recovery review — 21 December 2026

See `TIA_DB2L_TRANSACTION_OWNERSHIP_AND_OPERATIONAL_RECOVERY_REVIEW_2026-12-21.md` for the bounded current-source review across the PostgreSQL business composition, model-only worker composition, worker runner, FND-079 relay, reconciliation and fenced Discovery adapter.

Key additions to the disposition:
- The PostgreSQL model-only runtime is caller-resource-owned and does not expose `close()`; the worker runner requires a managed factory result with `worker.run_once` and `close()`. A concrete production factory/resource owner remains absent.
- FND-079 source outbox and Foundation append remain separate transaction owners. Relay scheduling is opt-in; no production scheduler, health integration, alert transport or escalation ownership is established by the relay methods alone.
- Quarantine is intentionally terminal and cannot be reset to PENDING by ordinary SQL. No automatic replay or release is authorized; same-identity resolution requires the applicable approved evidence/authorization procedure.
- Distinct connection objects in a disposable shared database do not prove independent failure domains, backup/restore ordering or measured RPO/RTO.
- Agent/Runtime migration ownership and the RLS application-role/tenant-context contract remain separate unaccepted gates.

This is source/test review and documentation only. It does not close #1358 or authorize runtime, role, policy, scheduler, quarantine-release or production changes.


## 10. PR #1985 — optional typed ToolBroker integration in PostgreSQL Agent Runtime — 22 December 2026

- PR #1985 merged as `aeccab5b7fe961fa5acd3f30730e28ed2a246448`.
- `PostgreSQLTIAAgentRuntime` optionally exposes `tool_broker` and its typed components. The runtime builder requires exact caller-owned connection identity and the same `FoundationAgentCapabilityAuthorizer` instance for worker and per-tool authorization.
- When the optional incident projection graph is also supplied, its reconciliation store must use the exact ToolBroker invocation ledger. This composes the bounded worker, typed ToolBroker and incident-recovery graph without creating a second tool-effect ledger.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.
- Remaining: caller-owned schema/connection and managed resource-close lifecycle; live Foundation workload identity; accepted Foundation transaction/audit contract; independent durable production witness; app-role/RLS acceptance; indirect/dynamic consumer census; backup/restore and operational acceptance. No production runtime activation is authorized.


## 11. PR #1987 — managed PostgreSQL Agent Runtime lifecycle adapter — 22 December 2026

- PR #1987 merged as `22cc90657095a45a9a59a7a478c1ac4f018f24f5`.
- `manage_postgres_tia_agent_runtime` wraps a composed PostgreSQL Agent Runtime with the exact `worker.run_once` + `close()` contract expected by `worker_runner.py`.
- The wrapper requires an explicit caller cleanup callback, does not infer or close injected connections, supports sync/awaitable cleanup and makes repeated close idempotent.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Audit Producer Census, DB2-L AST Census and Project Activity Ledger succeeded.
- This is a lifecycle interface, not proof of a production host factory. Resource creation, ownership, cleanup ordering, session revocation, connection pool shutdown and shutdown-time error handling still require a concrete managed factory and tests. Production remains gated.

## 12. PR #1989 — PostgreSQL Agent Runtime graph composition update

- PR #1989 merged as `d417d9344b7fd35afd31dacc624e7f8381fb290f`.
- A construction-level conformance test now composes the PostgreSQL worker, typed EC-08 ToolBroker, and incident/reconciliation recovery graph in one runtime build.
- It verifies the exact same Foundation agent authorizer and caller-owned connection across worker/ToolBroker, and the same ToolBroker invocation ledger for incident reconciliation. Runtime remains `NON_ACTIVATABLE`.
- This closes a composition-test gap only. It does not establish a concrete production host factory, resource lifecycle, live Foundation identity, independent witness domain, RLS app-role policy, restore/failover, or production acceptance.
