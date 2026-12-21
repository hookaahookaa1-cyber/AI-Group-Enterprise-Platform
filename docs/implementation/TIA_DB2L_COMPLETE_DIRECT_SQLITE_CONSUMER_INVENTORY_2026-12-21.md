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
| TIA business-domain repositories outside Agent/Runtime | 12 | PostgreSQL counterpart found for all 12; integration/conformance evidence is uneven and must not be inferred from class existence. |
| Agent/Runtime, model/tool execution and audit consumers | 9 | PostgreSQL counterpart found for all 9; complete production Agent Runtime is still not established. |
| **Total direct-SQLite modules** | **21** | Bounded source census only. |

## 3. TIA business-domain repositories — 12 modules

| Direct-SQLite module | SQLite responsibility | PostgreSQL counterpart | Current disposition |
|---|---|---|---|
| `src/tia/analysis/repository.py` | Business-scoped commercial analysis records | `src/tia/analysis/postgres_repository.py::PostgreSQLCommercialAnalysisRepository` | PG adapter exists; no complete cross-repository conformance claim. |
| `src/tia/analysis/risk_repository.py` | Manual offer risk reviews | `src/tia/analysis/postgres_repository.py::PostgreSQLRiskReviewRepository` | PG adapter exists in the same module as commercial analyses. |
| `src/tia/analysis/operational_repository.py` | Versioned operational assessments | `src/tia/analysis/operational_postgres_repository.py::PostgreSQLOperationalAssessmentRepository` | PG adapter and migration contract exist. |
| `src/tia/offers/sqlite_repository.py` | Supplier offer persistence and optimistic versioning | `src/tia/offers/postgres_repository.py` | PG counterpart exists; dedicated parity evidence must be verified. |
| `src/tia/evidence/sqlite_repository.py` | Evidence metadata and claim assessments | `src/tia/evidence/postgres_repository.py` | PG counterpart exists; does not authorize source retrieval or evidence trust. |
| `src/tia/outreach/sqlite_repository.py` | RFQ draft persistence | `src/tia/outreach/postgres_repository.py` | PG counterpart exists; dispatch/external communication remains separately gated. |
| `src/tia/requests/sqlite_repository.py` | Trade request persistence and versioning | `src/tia/requests/postgres_repository.py` | PG counterpart exists; `tests/test_tia_postgres_repository.py` covers exact Business scope, caller transaction, rollback and concurrent stale-version writers. |
| `src/tia/companies/sqlite_repository.py` | Counterparty profile persistence | `src/tia/companies/postgres_repository.py` | PG counterpart exists; do not infer legal-entity or Company Factory acceptance. |
| `src/tia/reporting/sqlite_repository.py` | Generated TIA report persistence | `src/tia/reporting/postgres_repository.py` | PG counterpart exists; report correctness/acceptance is a separate concern. |
| `src/tia/discovery/sqlite_repository.py` | Discovery candidate persistence and duplicate suppression | `src/tia/discovery/postgres_repository.py` | PG counterpart exists; integration with the governed tool adapter is separately tested. |
| `src/tia/verification/sqlite_repository.py` | Counterparty verification checks | `src/tia/verification/postgres_repository.py` | PG counterpart exists; verification evidence quality remains separate. |
| `src/tia/research_integration/link_repository.py` | TIA-owned immutable D03 project-version links | `src/tia/research_integration/postgres_link_repository.py` | PG counterpart exists; D03 remains system of record for project/evidence data. |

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
| `src/tia/agents/runtime.py` | SQLite reference composition of worker, ToolBroker, model usage and audit dependencies | `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime` | **Partial counterpart only:** PostgreSQL factory is model-only and non-activatable. It deliberately excludes ToolBroker, secret gateway, EC-08 ToolAuditSink and reconciliation/overrun composition. |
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

This filename/source inventory does **not** prove that all twelve business-domain repositories have complete PostgreSQL parity tests. In particular, the bounded test-tree review did not identify dedicated repository conformance modules for every offers/evidence/outreach/company/reporting/verification/risk repository. Treat these as **coverage to verify**, not as proof of failure or proof of acceptance. The next focused test package should exercise every repository against its shared port/codec contract.

## 6. Composition and transaction ownership findings

1. The SQLite `src/tia/agents/runtime.py::build_tia_agent_runtime` remains a SQLite reference composition. It is not the PostgreSQL worker factory.
2. `src/tia/agents/postgres_runtime.py::build_postgres_tia_agent_runtime` is a bounded model-only composition. The caller owns the psycopg connection, migrations and process lifecycle; exact connection identity is checked for TIA-owned participants. It does not expose the managed `close()` contract required by `worker_runner.py`.
3. `src/tia/postgres_runtime.py::build_postgres_tia_composition` is a separate business HTTP/API composition helper, not the Agent worker runtime.
4. The PostgreSQL Discovery Tool Adapter has a separate destination/ToolBroker integration test path, but it does not make the legacy `FoundationRegistryToolAuditSink` conform to EC-08. That sink still lacks the approved typed append receipt and exact read-back contract.
5. The FND-079 model-usage relay uses a separate Foundation connection and append-or-confirm recovery. It is a distinct outbox protocol; it does not establish cross-store atomicity or independent infrastructure failure domains.
6. No direct-SQLite import scan can prove that indirect consumers, dynamically loaded modules, external factories or deployment manifests do not instantiate SQLite.

## 7. Revised DB2-L disposition

- **Direct-import inventory:** 21 modules identified; 21 mapped to a PostgreSQL counterpart, with the Agent Runtime row explicitly marked partial. This is a bounded static census, not a complete reachability proof.
- **Agent/Runtime classification:** 9 direct consumers, not 8; the missing row is `src/tia/discovery/tool_adapter.py`.
- **PostgreSQL adapter existence:** established for the listed rows by source. Adapter existence is not parity, composition, migration, operational or production acceptance.
- **Complete Agent Runtime:** NOT IMPLEMENTED / NOT ACCEPTED. The model-only factory is IMPLEMENTED / TESTED but excludes ToolBroker/EC-08 and reconciliation/overrun composition.
- **Transaction-owner inventory:** PARTIAL. Exact same-connection rules are proven for selected composed slices; the full set of repository, Foundation, approval, audit and deployment boundaries is not accepted.
- **Production readiness:** NOT ESTABLISHED. W1/#521, DB2-L/#1358, production/#455, model routing/#417 and AI Group engine/#510 remain open/gated.

## 8. Recommended next engineering increment

Do not create another PostgreSQL adapter merely because a SQLite adapter exists. First deliver one parameterized PostgreSQL repository-conformance package for the twelve business-domain repositories, reusing their existing domain ports/codecs and migration definitions. At minimum it should verify:
- create/read/list round trips and codec fidelity;
- exact Business/Company/Group scope isolation where applicable;
- uniqueness and natural-key duplicate behavior;
- optimistic version/CAS behavior where the domain exposes it;
- caller-owned transaction semantics (commit, rollback and no hidden commit);
- migration idempotency and schema verification.

Run it against a disposable PostgreSQL database and record per-repository coverage. Keep the model-only Agent Runtime non-activatable, and keep ToolBroker/EC-08 implementation blocked until D01/D04/D05 plus Foundation/Architecture-Security accept the authoritative typed-audit contract.

**Conclusion:** the prior eight-module direct-SQLite Agent inventory was a useful subset, not the complete TIA direct-SQLite inventory. The expanded bounded census finds 21 modules, including nine Agent/Runtime/tool execution consumers. PostgreSQL counterparts exist for all rows, but the remaining issue is parity/conformance, complete composition, transaction ownership and operational acceptance—not simply the absence of adapter files.
