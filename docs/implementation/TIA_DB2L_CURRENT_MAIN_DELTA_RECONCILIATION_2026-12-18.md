# TIA DB2-L current-main delta reconciliation — 18 December 2026

**Parent:** Issue #1358 — TIA Agent/runtime persistence and cross-store audit consistency  
**Baseline:** `main` at `36c72f04ecc13e15b2d22696cc8cd2566838da3b` (revert commit restoring the pre-accidental-write tree state)  
**Disposition:** Bounded source/call-site reconciliation; documentation only. No runtime, schema, migration, provider, credential, database, deployment or production changes.  
**Supersedes:** stale statements in the 14 December reconciliation that described the PostgreSQL Discovery destination adapter as missing. The 15 December current-main reconciliation already corrected that finding; this note refreshes the exact source baseline and records the 18 December continuation boundary.

## 1. Executive result

The current `main` baseline confirms that the PostgreSQL Discovery Candidate destination adapter is implemented. It is **not** the remaining SQLite-only gap.

The current bounded disposition is:

1. The PostgreSQL task store, fenced tool invocation ledger, model invocation ledger, model usage guard, model-usage audit relay, reconciliation/overrun stores, and Discovery Candidate destination adapters exist.
2. The Discovery PostgreSQL destination is explicitly injected and requires the exact same psycopg connection object across task store, invocation ledger, TradeRequest repository and Discovery repository. Its transaction revalidates the task/worker/attempt/fencing tuple, immutable task policy, started invocation claim and payload digest, Business scope, and `IN_DISCOVERY` request lifecycle before candidate insertion.
3. The existing `build_tia_agent_runtime` remains an explicitly SQLite-bound reference composition. Exact-name searches on this baseline find its executable call site in tests, not a production composition caller.
4. `build_postgres_tia_composition` is a reusable PostgreSQL **business HTTP** composition helper. It is not a PostgreSQL Agent Runtime factory and does not start workers or construct the complete Agent/Runtime participant graph.
5. The portable `ai-group-tia-worker` runner is only a process shell. It requires an externally supplied `AI_GROUP_TIA_WORKER_FACTORY`; the repository search found the runner consumer and test configuration, not a concrete production factory.
6. A PostgreSQL-backed Foundation workload-authentication/session/authorization application path is already implemented and integration-tested: the generic `FoundationApplication` composes PostgreSQL identity binding/session/replay participants when given `PostgreSQLFoundationWorkforceRepository`, and the test exercises authenticate, exact-scope permission check, audit and session revocation. The remaining gap is not missing Foundation application functionality; it is the absence of a demonstrated trusted production factory that configures the verifier/issuer/audience and binds this application into the TIA worker/API composition. Complete Agent Runtime composition, indirect connection graph, independent failure domains, backup/restore and recovery acceptance remain open.

Therefore no new Discovery adapter should be written, no Agent/Runtime migration should be added to the business migration plan, and no PostgreSQL Agent Runtime should be activated as a shortcut around W1/#521 or TIA production/#455.

## 2. Exact baseline and source evidence

The branch `main` was re-read at the exact commit shown above. Its tree state is the restored pre-accidental-write state; the preceding source baseline commit was `3e9d95e6cc34b55c41d62eb597e2dd3e71c16be6`. The current source blobs fetched for this review are:

| Source | Blob SHA | Current evidence |
|---|---|---|
| `src/tia/discovery/postgres_tool_adapter.py` | `12a5fedf0419f91f1395cfa878dac3e02e3cc72e` | PostgreSQL Discovery destination adapter; exact-connection guard and fenced write transaction |
| `src/tia/discovery/tool_adapter.py` | `c0f979a94cf4fbd729fb45ee5dadfe2ae4978fff` | SQLite reference adapter; same candidate contract and no-blind-replay warning |
| `src/tia/agents/postgres_task_store.py` | `ea668a9d491b851e10da0d606f0277b8b9e2657b` | Caller-owned PostgreSQL task store; workforce/capability participation and lease/fencing |
| `src/tia/agents/postgres_invocation_ledger.py` | `38a41b42d74ae6b28a8108f79d60e21252bb2e1f` | Fenced invocation claim; exact task-store connection identity |
| `src/tia/agents/postgres_model_invocation_ledger.py` | `601539c15d68ec81c722fe0b4d3a5c21f400ad81` | Separate model-attempt state machine; advisory-lock serialization |
| `src/tia/agents/postgres_model_usage_governance.py` | `7300e99e2ec8759b45d7f1a7e1cbcd3e3272916e` | Business-scoped LOCAL/FREE reservation and source outbox transactions |
| `src/tia/agents/postgres_model_usage_audit.py` | `d5138b3fd916233e6dbe2ece843724fcdff19f86` | Foundation append/confirm relay; source ACK after exact event confirmation |
| `src/tia/agents/postgres_reconciliation.py` | `38303be1a283d926c2be94d509def458682a6ce4` | TIA reconciliation/usage-overrun participant composition |
| `src/tia/agents/runtime.py` | `38b875e4d14a734725ca5a4d079140af7bec61ab` | SQLite-bound reference Agent Runtime factory |
| `src/tia/postgres_runtime.py` | `378550b6be2b34b7dce108f144608afe503ed540` | PostgreSQL business HTTP composition only |
| `src/group_foundation/postgres_workforce_repository.py` | `559cfdde45e1557b5ab3578397a79351bfad6fe8` | Bounded Foundation PostgreSQL workforce/authorization write adapter; intentionally a repository participant, composed by the generic FoundationApplication |
| `src/group_foundation/postgres_authorization_read_store.py` | `4489fd675109d25e683adf3a11ae7559787ffc35` | Scoped authorization read adapter; one participant within the PostgreSQL-backed FoundationApplication composition |
| `src/group_foundation/postgres_identity_stores.py` | `3df4b734775a53a729561b265f614267c002c5c8` | PostgreSQL identity-binding and session CRUD participants |
| `src/group_foundation/postgres_trusted_identity.py` | `4e6f1e0ea0be6c56cc1f9bca809d6aa231711381` | PostgreSQL one-time workload credential replay guard |
| `src/group_foundation/application.py` | `416b91cec66eef0e86ff40717ffb2c17a7334220` | Generic FoundationApplication selects PostgreSQL identity/session/replay participants from the PostgreSQL repository and implements workload authentication, scope authorization and session revocation |
| `tests/test_postgres_foundation_workforce_repository.py` | `59f9a5eadd44d5bd82424792682d6314a437f1e9` | Integration test for FoundationApplication composition and authenticate/authorize/revoke over PostgreSQL; this packet did not rerun it |
| `scripts/tia_db2l_dependency_census.py` | `fa6f432509a6c2aee1bd3469dce8626b57797567` | Bounded read-only AST census; documented static-analysis limitations |
| `tests/test_tia_postgres_discovery_tool_adapter.py` | `a9b1a025716fc0ca6d1ec7cf9fec4f6c1aee648c` | Disposable PostgreSQL integration tests for the Discovery destination adapter |
| `src/group_operating_systems/workforce/postgres_agent_repository.py` | `7419e157365c31cc950dcc5d435a5e34636d7772` | PostgreSQL capability profile/version/reservation participant |
| `src/tia/agents/audit_sink.py` | `b6d82699fb4c1f6beb11838f20687bb038aab2ef` | FoundationRegistryToolAuditSink; legacy append-only adapter, no typed receipt or exact lookup contract |
| `src/tia/agents/tool_broker.py` | `922636fe5d60788d6e612a92055cfbd76c4126f9` | Provider-neutral ToolBroker and ToolAuditSink Protocol; record_attempt returns no receipt |
| `src/tia/agents/model_provider_registry.py` | `7d855cf1da9a7c6939a4208514b626a6e03f666a` | RoutedLLMRoleExecutor; SQLite-typed usage guard and explicit shared-connection validation |
| `src/tia/agents/postgres_model_usage_audit.py` | `d5138b3fd916233e6dbe2ece843724fcdff19f86` | PostgreSQL model-usage audit relay with append-or-confirm / quarantine protocol |

These hashes identify the fetched files on this baseline. They are not a claim that tests were run in this documentation task.

## 3. Discovery Candidate destination — corrected status

### 3.1 Implemented PostgreSQL adapter

`PostgreSQLDiscoveryCandidateToolAdapter` exists in `src/tia/discovery/postgres_tool_adapter.py`. Its constructor requires:
- a caller-managed psycopg connection with cursor and transaction support;
- `PostgreSQLAgentTaskStore`;
- `PostgreSQLTIAToolInvocationLedger`;
- `PostgreSQLTradeRequestRepository`;
- `PostgreSQLDiscoveryRepository`.

It compares the exact `connection` object exposed by all four participants with the supplied connection and rejects any mismatch. The fenced write uses a caller-owned transaction and revalidates:
- exact Business scope and complete invocation identity;
- payload shape and canonical SHA-256 digest;
- current task, worker, attempt and fencing generation;
- immutable task policy and allowed role/worker binding;
- started invocation claim, scope and payload digest;
- TradeRequest exact scope and `IN_DISCOVERY` state;
- existing Discovery natural-key uniqueness for duplicate suppression.

The tool is an internal candidate destination only. It does not fetch websites, call a provider, contact a counterparty or send an RFQ.

### 3.2 Existing test evidence and its limit

`tests/test_tia_postgres_discovery_tool_adapter.py` contains disposable-PostgreSQL integration cases for:
- successful fenced candidate creation in exact Business scope;
- natural-key duplicate suppression;
- stale fencing generation;
- wrong scope and wrong request lifecycle;
- mixed-connection rejection;
- lost destination COMMIT acknowledgement, with the candidate durable but the invocation remaining non-replayable and requiring reconciliation.

The historical exact-head evidence is recorded in the 15 December reconciliation: PR #1488 PostgreSQL 17 conformance **488 passed**, plus its bounded Discovery/Operational/Enterprise/Census/Ledger checks. This is historical evidence for that exact PR head, not a fresh test run on 18 December.

**Disposition:** adapter exists and has focused integration evidence. No replacement adapter or duplicate effect journal is needed.

## 4. Current composition boundary

| Layer | Current source fact | What it does not prove |
|---|---|---|
| TIA business PostgreSQL repositories | Eleven repositories are constructed by `build_postgres_tia_composition` over the caller's exact connection shared with the supplied Foundation application | Agent task/worker/model/tool runtime composition |
| PostgreSQL Agent/Runtime adapters | Individual adapters exist and enforce their documented local connection/transaction contracts | That all adapters are constructed together by a production factory |
| SQLite Agent Runtime | `build_tia_agent_runtime` composes the reference worker/broker path using SQLite-bound stores and relays | PostgreSQL runtime compatibility or production use |
| TIA worker launcher | `ai-group-tia-worker` loads `AI_GROUP_TIA_WORKER_FACTORY`; returned object must expose `worker.run_once` and `close()` | It does not construct Foundation, persistence, permissions, audit sinks, provider registry or Agent Runtime |
| Foundation PostgreSQL application path | `FoundationApplication(self.repository)` automatically composes the repository's PostgreSQL identity-binding/session stores and creates `PostgreSQLWorkloadCredentialReplayStore` when none is injected; the test configures a verifier/issuer/audience and exercises workload authenticate, scoped authorization with durable audit, and self-revocation | No concrete in-repository production factory/configuration caller is established; verifier/issuer/audience provisioning, trusted credential provider wiring and deployment invocation remain external/Owner-gated or UNKNOWN |
| Repository deployment wiring | Exact-name searches for `build_tia_agent_runtime(`, `PostgreSQLAgentTaskStore(`, `PostgreSQLDiscoveryCandidateToolAdapter(`, `PostgreSQLModelInvocationLedger(` and `AI_GROUP_TIA_WORKER_FACTORY` show definitions/tests/runner consumers in the inspected results | External host configuration is outside this repository search; external deployment wiring remains UNKNOWN |

The business HTTP factory does not close the Agent Runtime gap. The module-level default API app still has no injected TIA application. The generic `FoundationApplication` implements the workload authorization methods exercised by the TIA Foundation authorization port, and its PostgreSQL-backed path is integration-tested; what is not established is a trusted non-test factory that configures its credential verifier, expected issuer/audience and credential provider, composes the full PostgreSQL Agent Runtime, and is invoked by the worker/API launchers. The worker launcher is intentionally factory-driven and must not be given a fabricated production factory or a test identity.

### 4.1 Agent Runtime compatibility gaps after the PostgreSQL adapters

The source inventory now separates adapter existence from runtime compatibility:

| Concern | Existing PostgreSQL/reference source | Exact remaining issue |
|---|---|---|
| Workforce eligibility and capacity | `PostgreSQLFoundationWorkforcePort` + `PostgreSQLAgentCapabilityRepository` + `PostgreSQLAgentTaskStore` | Test integration proves exact-connection candidate resolution, reservation, claim/fencing and attempt history; no production factory wires the complete graph. |
| Tool invocation/effect ledger | `PostgreSQLTIAToolInvocationLedger` + `PostgreSQLDiscoveryCandidateToolAdapter` | Bounded integration tests exist; tool adapter registration and the complete runtime composition remain caller-supplied. |
| Model attempt and usage quota | `PostgreSQLModelInvocationLedger` + `PostgreSQLModelUsageGuard` | `RoutedLLMRoleExecutor` is annotated against `SQLiteModelUsageGuard` and its checks/documentation say SQLite, even though both adapters expose a connection. Do not assume PostgreSQL compatibility solely from structural similarity; an explicit conformance seam is needed before composition. |
| Model-usage Foundation audit | `PostgreSQLModelUsageAuditOutboxRelay` | A PostgreSQL relay exists with append-or-confirm and quarantine behavior; it is not wired by `build_tia_agent_runtime`, which explicitly constructs `SQLiteModelUsageAuditOutboxRelay`. |
| ToolBroker audit | `ToolAuditSink` / `FoundationRegistryToolAuditSink` | The Protocol returns `None`; the Foundation sink calls only `append_audit`, generates a fresh `tia-audit:{uuid}` per call, and exposes no stable event identity, typed append receipt or exact event lookup. The existence of `PostgreSQLFoundationAuditStore` typed receipts does not make this legacy sink use them. W1/D02/EC-08 must settle the contract before a production PostgreSQL sink is implemented or treated as accepted. |
| Runtime builder and lifecycle | `build_tia_agent_runtime` + portable `ai-group-tia-worker` runner | Builder is explicitly SQLite-bound (`SQLiteAgentTaskStore`, SQLite model-usage relay and exact SQLite connection checks); the launcher expects an injected managed factory with `worker.run_once` and `close()`. Neither is a PostgreSQL production factory. |
| Provider execution | `ModelProviderAdapterRegistry` and `RoutedLLMRoleExecutor` | Paid model targets are explicitly disabled pending #455; this work must not add paid providers, select a vendor, or enable provider execution. |

This narrows the next technical task: a **contract and conformance design** for the PostgreSQL runtime composition, not another persistence adapter and not immediate production factory activation. It must preserve distinct task, tool invocation, model invocation, model-usage, reconciliation and audit state machines; define which components share the exact caller-owned TIA connection; document the separate Foundation append/confirm connection and recovery boundary; and leave unresolved ToolBroker audit semantics blocked on W1 decisions.

## 5. Transaction and state-machine boundaries

Do not merge these into one generic ledger:

| State machine | Bounded transaction evidence | Remaining boundary |
|---|---|---|
| Agent task claim / lease / capacity | PostgreSQL task store joins workforce and Group capability checks/reservation and attempt/fencing writes on one caller-owned connection | No complete production runtime wiring |
| Tool invocation | Fenced claim validates task lease on the exact same connection; destination candidate write revalidates claim/digest and writes candidate under one transaction | Tool invocation completion and destination effect remain separate lifecycle transitions; crash/lost-ack requires reconciliation, not blind replay |
| Model invocation | Separate ledger; each lifecycle status/event transition is atomic; attempt creation serializes task/idempotency pair with transaction advisory lock | Not the tool ledger and not proof of one global task/model transaction |
| LOCAL/FREE model usage | Quota/reservation/lifecycle/outbox transition uses one TIA-side transaction | Foundation audit delivery is a separate durable boundary |
| Model-usage audit relay | Source outbox is ACKed only after Foundation append-or-confirm and exact event read-back | Not a distributed transaction; real TCP COMMIT-ack loss can leave Foundation outcome UNKNOWN and source quarantined |
| Reconciliation / usage overrun | TIA invocation, provider usage, reconciliation case/outbox and optional live Foundation approval revalidator use exact same TIA-side connection where composed | No global Foundation/TIA transaction or approved quarantine release |
| Business request create | The bounded `tia.request.create` protected-operation slice is merged and uses one caller-owned PostgreSQL UoW for the allowed Foundation authorization receipt, TradeRequest write and TIA action audit | One vertical slice only; not general proof for other mutations or complete workload identity/runtime |

Accepted FND-079 behavior remains binding: quarantined rows are terminal/read-only until a separately approved same-identity reconciliation/release capability exists. A fresh read proving the Foundation event exists does not itself grant authority to release the source hold. Do not manually update quarantined rows, weaken terminal guards, or introduce blind replay.

## 6. Migration boundary

The 13-component TIA business migration plan applied on the explicitly approved `AI-Group-W1-Test` database is a business-schema result only. It intentionally excludes Agent/Runtime tables while #1358 and the Foundation cross-store transaction/audit boundary remain open.

The existence of PostgreSQL adapters, disposable integration tests or a business HTTP composition helper does not authorize:
- adding Agent/Runtime tables to the business migration plan;
- running Agent/Runtime migrations against Supabase or another database;
- production connection-pool, worker or runtime activation;
- replication, cutover, backup-provider or restore-order decisions.

## 7. Reproducible census status on this baseline

The current AST scanner source is present and bounded. Its own documented limitations remain:
- no resolution of reflection, dynamic imports, runtime-generated factories or external repositories;
- connection-like parameter names and transaction calls are indicators, not proof of physical connection identity or transaction ownership;
- source call-site matches do not prove production reachability or runtime activation.

The historical census artifact recorded in the 15 December reconciliation is tied to an earlier PR baseline, not this 18 December main SHA. Targeted exact-name searches on the current baseline still show:
- `build_tia_agent_runtime`: definition/export and test call sites;
- PostgreSQL Agent/Runtime constructors: integration/conformance test call sites;
- `PostgreSQLDiscoveryCandidateToolAdapter`: test construction;
- `AI_GROUP_TIA_WORKER_FACTORY`: runner consumer and test configuration, no concrete in-repository factory definition in the returned matches.

A fresh AST census artifact was **not** generated for this packet. Do not reuse historical file counts as if freshly measured on this baseline.

## 8. Remaining #1358 work — dependency-ordered

1. **Complete current-main consumer census:** run the existing AST census on a fresh governed main baseline and review the artifact; trace any indirect/dynamic consumers the scanner cannot resolve. Do not infer completeness from the previous 21 direct SQLite-import count.
2. **Close the production Foundation configuration boundary:** the generic FoundationApplication + PostgreSQL repository authentication/session/replay/authorization path is already integration-tested. Establish the approved credential verifier/issuer/audience configuration, trusted credential provider and non-test factory binding under W1/#521; do not duplicate the application or replay store.
3. **Define the complete PostgreSQL Agent Runtime composition contract:** map every required adapter and external dependency (task store, worker, ToolRegistry, tool/model ledgers, model usage guard, PostgreSQL model-usage relay, reconciliation/overrun, Foundation application/ports, ToolAuditSink) to one explicit caller-owned lifecycle and transaction topology. Resolve the ToolBroker audit receipt/identity contract under D02 before implementing or accepting a PostgreSQL sink. No duplicate launcher.
4. **Prove the remaining cross-store failure domains:** independent Foundation/TIA storage and administrative failure domains, PostgreSQL server crash/power/storage loss, backup/restore ordering and measured RPO/RTO. Preserve the already-proven child-process and real TCP ACK-loss cases as bounded evidence; do not repeat or overstate them.
5. **Resolve quarantine only through a separately approved capability:** no implementation or state transition is authorized by this packet.
6. **Only after accepted gates:** propose any remaining schema/migration or runtime changes, preserving SQLite conformance and the exact per-operation failure matrix.

## 9. Live gate and non-claims

At the time of this review:
- Issue #1358: OPEN.
- W1 / #521: OPEN / BLOCKING W2.
- TIA production / #455: OPEN / GATED.
- W2–W7: NOT ACCEPTED.
- Agent/Runtime schema migration: NOT INCLUDED in the accepted business migration plan.
- PostgreSQL Agent Runtime production composition: NOT ESTABLISHED.
- External deployment invocation: UNKNOWN.
- No runtime/test execution was performed by this documentation packet.

No production readiness, production factory invocation, cross-database atomicity, full history completeness, independent witness, quarantine release, production database cutover, provider activation, external data transfer, RFQ dispatch, outreach or contract commitment is claimed or authorized.

---
End of reconciliation.



## Current-main addendum — PR #1834–#1857 model-only runtime and relay evidence, 21 December 2026

This 18 December reconciliation remains a historical source snapshot. The following is the current-main delta; it supersedes only statements that the PostgreSQL Agent Runtime composition root is wholly absent. It does **not** supersede the full DB2-L, Foundation or production gates.

### 1. New PostgreSQL model-only runtime

`src/tia/agents/postgres_runtime.py` now defines `PostgreSQLTIAAgentRuntime` and `build_postgres_tia_agent_runtime`. It is a non-activatable, caller-composed model-task worker path, separate from the business HTTP factory at `src/tia/postgres_runtime.py`.

The factory injects and composes:
- `PostgreSQLAgentTaskStore` and `TIAAgentTaskWorker`;
- `PostgreSQLFoundationWorkforcePort` and `PostgreSQLAgentCapabilityRepository`;
- `FoundationAgentCapabilityAuthorizer` over an injected Foundation authorization port and workload credential provider;
- `PostgreSQLModelInvocationLedger` and `PostgreSQLModelUsageGuard`;
- an injected executor, including the tested `RoutedLLMRoleExecutor` path.

The TIA-side persistence participants are required to retain the exact same caller-owned psycopg connection. The factory does not apply migrations, close the connection, start a worker loop or activate providers. Its default activation status is `NON_ACTIVATABLE`.

### 2. Model-usage audit relay boundary

When explicitly injected, a separate Foundation PostgreSQL audit repository enables `PostgreSQLModelUsageAuditOutboxRelay`. The source TIA outbox and Foundation audit append are separate transactions and connections. The relay freezes the exact worker actor, confirms the deterministic event ID and immutable content through Foundation exact lookup/append-or-confirm, then ACKs the TIA source row.

Current disposable PostgreSQL integration evidence covers:
- a real governed task claim and completion through the composed worker;
- synthetic routed model invocation and Business-scoped LOCAL quota reservation/counting;
- quota denial before model adapter entry, with no second reservation;
- ambiguous post-entry model outcome retained as `OUTCOME_UNCERTAIN`, task held for review and no blind retry;
- successful delivery of the two model-usage lifecycle events to a separate Foundation audit connection;
- Foundation append acknowledgement loss and exact same-event read-back recovery;
- source outbox ACK transaction failure after Foundation commit, followed by runtime/relay reconstruction and exact read-back recovery without duplicate Foundation events, second actor resolution or second model call;
- incomplete Foundation lookup quarantined without append. Immutable conflict and other relay failure windows remain covered by component-level tests.

The integration tests use synthetic identities/adapters and isolated schemas on disposable PostgreSQL 17. A separate connection/schema in one CI PostgreSQL service is **not** proof of independent database, administrative or infrastructure failure domains. The relay remains opt-in; there is no scheduler, operator queue or automatic quarantine release.

### 3. What remains outside this composition

The new factory is not a complete DB2-L Agent/Runtime composition. It deliberately excludes:
- ToolBroker, PostgreSQL tool invocation ledger, secret gateway and external tool adapters;
- legacy `ToolAuditSink` / `FoundationRegistryToolAuditSink` and EC-08 ToolBroker typed audit;
- PostgreSQL reconciliation/usage-overrun service and its approval revalidation participants;
- a concrete managed production worker factory compatible with `AI_GROUP_TIA_WORKER_FACTORY`.

The portable worker runner still requires a factory result exposing both `worker.run_once` and `close()`. The new runtime dataclass leaves connection/resource lifecycle to its caller and does not itself expose that managed `close()` contract. Current exact-name source search found the runner consumer and test configuration, not a concrete in-repository production factory definition/caller.

### 4. Revised #1358 acceptance status

| #1358 requirement | Current disposition |
|---|---|
| Inventory/classify TIA Agent/Runtime direct SQLite modules | Bounded classification exists; PostgreSQL counterparts exist for the identified task, invocation, model-usage, reconciliation and overrun stores. Reflection/dynamic imports/external factories remain outside static proof. |
| PostgreSQL model-only worker composition | IMPLEMENTED / TESTED at the bounded injected factory and disposable integration seam. |
| Complete Agent Runtime including ToolBroker and reconciliation | NOT IMPLEMENTED / NOT ACCEPTED; EC-08 and remaining participant composition are separate gates. |
| Foundation trusted production identity and credential lifecycle | NOT ESTABLISHED in a non-test factory; integration uses synthetic Foundation authorization/credentials. |
| Cross-store append/read-back recovery | Bounded FND-079 model-usage relay behavior is implemented/tested; no distributed transaction or independent failure-domain claim. |
| D01 operator queue, alerts, SLA, quarantine inspection/release | NOT OPERATIONALLY ACCEPTED; no automatic or manual release authority is inferred from tests. |
| Hosted backup/restore, RPO/RTO, failover/failback | NOT VERIFIED; DB3 hosted Supabase/Neon exercise remains outstanding. |
| Production factory, deployment and activation | NOT ESTABLISHED / OWNER-RESERVED. |

### 5. Live gates and non-claims

- W1 / #521 remains OPEN / BLOCKING W2.
- DB2-L / #1358 remains OPEN.
- TIA production / #455 remains OPEN / GATED.
- Model routing / #417 remains OPEN: LOCAL/FREE invocation-count governance is implemented, but provider receipt authenticity, token/cost settlement and production provider controls are not complete.
- AI Group engine / #510 remains OPEN and precedes TIA production integration under the Owner execution direction.
- No paid provider, real credential, live model, external data transfer/effect, production worker loop, scheduler, deployment, cutover or production release is authorized.
- Synthetic PostgreSQL CI evidence is engineering/test evidence only; it does not self-accept W1, DB2-L, DB3, #455 or production readiness.

**Updated disposition:** the model-only PostgreSQL Agent Runtime is IMPLEMENTED and TESTED. The full PostgreSQL Agent/Runtime, production factory, cross-domain operational acceptance and production readiness remain NOT ESTABLISHED / NOT ACCEPTED.


## Current-main addendum — complete direct-SQLite inventory, 21 December 2026

The bounded direct-import scan found 21 modules under `src/tia/`, expanding the earlier eight-module Agent/Runtime subset:
- 12 business-domain repository modules (commercial/risk/operational analysis, offers, evidence, outreach, requests, companies, reporting, discovery, verification and D03 link references).
- Nine Agent/Runtime/tool-execution modules, including the previously omitted `src/tia/discovery/tool_adapter.py`.

A PostgreSQL counterpart exists in source for all 21. This does not establish adapter parity or production use. The model-only `build_postgres_tia_agent_runtime` remains partial and non-activatable; ToolBroker/EC-08, reconciliation/overrun composition, and managed worker lifecycle are not part of that factory. The FND-079 relay is distinct from EC-08 typed ToolBroker audit.

The complete row-by-row mapping, test-tree evidence and explicit scan limitations are in `TIA_DB2L_COMPLETE_DIRECT_SQLITE_CONSUMER_INVENTORY_2026-12-21.md`. The identified PostgreSQL conformance tests are not comprehensive across all twelve business-domain repositories; the next dependency-safe increment is a consolidated disposable-PostgreSQL conformance suite for those existing adapters, not new duplicate adapters.

**Updated disposition:** direct SQLite imports boundedly inventoried (21); indirect/dynamic/deployment reachability remains open; adapter parity and complete transaction-owner acceptance remain partial; full DB2-L and production readiness remain NOT ACCEPTED.
