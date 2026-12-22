# Foundation and TIA Cross-Store Persistence Register

**Status:** inventory checkpoint, refreshed 2026-12-22  
**Scope:** shared Foundation persistence and TIA infrastructure stores that interact with identity, audit, task execution, usage accounting, outboxes and evidence. This is not a complete inventory of every TIA business-domain repository (for example, trade requests, discovery and outreach adapters).

## 1. Shared Foundation registry

`SQLiteRegistryRepository` declares 24 tables in `src/group_foundation/sqlite_repository.py`. All 24 now have a checksummed migration/baseline verification path or an earlier dedicated migration. The current registry components include organization/workforce/assignment/identity/reporting, access-control catalogue and grants, approval authority and workflow records, provider usage-overrun artifacts, evidence metadata, governance records and audit events.

Key contracts:

- Foundation repository transactions own the shared `BEGIN IMMEDIATE` Unit-of-Work for record mutation plus `audit_events` append.
- Nested service calls join the repository transaction; rollback reloads the read model.
- Migration runner `apply` owns its own transaction and rejects caller-owned transactions. In a caller-owned transaction, components perform read-only `verify` only.
- `audit_events` v1 is a checksummed post-compatibility baseline. The existing additive `occurred_at`/`correlation_id` path and blank-time backfill remain unchanged. The baseline itself has no DDL or row mutation.
- SQLite is a reference/development adapter, not production persistence.

## 2. Identity and workload credential stores

| Store | Persistence | Schema/transaction boundary | Decision |
|---|---|---|---|
| `SQLiteIdentityBindingStore` | `external_identity_bindings` | Checksummed migration runner; exact composite issuer/subject PK and unique principal/employee bindings; apply before caller Unit-of-Work, verify read-only inside it | Migrated; keep identity resolution and link/revoke policy unchanged |
| `SQLiteIdentitySessionStore` | `identity_sessions` | Checksummed migration runner, including additive `csrf_token_digest`; session lifecycle and audit composition remain service-owned | Migrated; no session lifecycle or CSRF policy change |
| `SQLiteWorkloadCredentialReplayStore` | `workload_credential_replays` | Four columns; composite PK `(issuer, subject, credential_id)`; no secondary indexes/FKs/triggers. Constructor schema setup participates in a caller transaction and never commits/rolls it back. `consume` requires an idle connection, deletes expired markers, inserts the replay key, commits on success and rolls back uniqueness conflicts | Intentionally remains a separate inline initializer with no migration. A migration-runner first-time apply would conflict with its tested caller-transaction schema-setup contract. Preserve the independent consume commit boundary |

The replay store's expired-marker cleanup has a dedicated regression test. It does not change cleanup timing or replay semantics.

## 3. Separate audit systems

| Store | Persistence | Boundary | Decision |
|---|---|---|---|
| Foundation audit | `audit_events` in the 24-table registry | Append-only repository API; mutation + append join caller Unit-of-Work; rowid insertion order and chronological filtered listing are distinct contracts | Checksummed baseline adopted after legacy compatibility; no DB immutability trigger, hash chain, retention or tamper-proof claim |
| Group Tool audit | `group_tool_audit_events`, `group_tool_audit_outbox` plus three indexes | Separate metadata-only hash chain; legacy `prev_hash`/`event_hash` backfill; constructor commits; staged outbox/witness protocol and local append have their own durable steps; external witness and anchor workflows are separate | Keep separate from Foundation audit. Do not fold into Foundation migration runner or treat a second table/file under the same boundary as an independent witness |

Group Tool Audit's hash chain and external-witness protocol do not make Foundation `audit_events` hash-chained. The two audit systems have different schemas, readers, authority and durability contracts.

## 4. Provider and model usage accounting

| Store | Tables | Schema/transaction boundary | Relay |
|---|---|---|---|
| `SQLiteProviderUsageGuard` (`src/ai_group_platform/usage.py`) | `provider_usage_policies`, `provider_usage_reservations`, `provider_usage_audit_outbox` | Caller-managed connection; constructor DDL participates in caller transaction and does not commit. Policy registration commits independently. Reserve/settle own immediate transactions; usage state and corresponding outbox event are written atomically. | `ReconciliationOutboxRelay` transports pending provider-usage audit rows to Foundation using append-or-confirm, then acknowledges through the store |
| `SQLiteModelUsageGuard` (`src/tia/agents/model_usage_governance.py`) | `tia_model_usage_policies`, `tia_model_usage_reservations`, `tia_model_usage_audit_outbox`, `tia_model_usage_events` | Constructor creates tables/indexes, applies additive identity columns and commits. Reservation/event/outbox creation is atomic; reserve requires an independent transaction. | `SQLiteModelUsageAuditOutboxRelay` delivers to Foundation with append-or-confirm semantics |
| `SQLiteModelInvocationLedger` | `tia_model_invocations`, `tia_model_invocation_events` | Constructor creates tables/index and commits; each invocation lifecycle transition commits atomically. It is a separate effect ledger, not the usage quota ledger. | No Foundation audit outbox; it records model attempt lifecycle and uncertainty locally |
| `SQLiteTIAReconciliationStore` | `tia_reconciliation_cases`, `tia_reconciliation_audit_outbox` | Uses `executescript` during schema setup; SQLite implicitly commits pending work before executing the script. Case creation/resolution own explicit immediate transactions. Enforces exact connection identity with invocation ledger, usage guard and optional Foundation approval revalidator. | `ReconciliationOutboxRelay` appends/confirms the exact Foundation event before source acknowledgement |
| `SQLiteTIAUsageOverrunStore` | `tia_provider_usage_overruns`, shared `tia_reconciliation_audit_outbox` | Uses `executescript` during initialization; created by the reconciliation store with the same connection. Settlement owns explicit immediate transactions and revalidates Foundation approval in the transaction. | Same reconciliation outbox transport; it is not the provider-usage reservation ledger |

Do not merge provider usage accounting, LOCAL/FREE model quotas, model invocation effects and provider overrun reconciliation into one table or one transaction owner. Their policy, idempotency, uncertainty, approval and commit boundaries differ.

## 5. TIA agent task store

`SQLiteAgentTaskStore` owns `tia_agent_tasks` and `tia_agent_task_attempt_events`, plus ready/lease/attempt indexes. It supports additive `fencing_generation`, `selected_worker_id` and `last_attempt_id` columns. Its constructor commits schema setup. Task claims and lifecycle changes own their immediate transactions. Attempt history is protected by explicit no-update/no-delete triggers. Workforce capacity reservations are a separate joined store with its own authoritative resolver requirements.

Do not replace task lease/fencing/attempt-history transactions with the Foundation repository Unit-of-Work. Do not infer that task attempt events are Foundation audit events.

## 6. Evidence content storage

Foundation `evidence_records` stores metadata only. Bytes live behind the injected `EvidenceContentStore` adapter (in-memory test/development or filesystem reference implementation). Registration writes content before metadata/audit transaction and deletes the object as compensation if metadata/audit persistence fails. Integrity verification reads bytes, compares size/SHA-256, then updates only allowed metadata and audit within the repository transaction.

The SQLite schema migration never accesses the content store. A digest match proves byte integrity only; it does not prove evidence truth, authenticity, malware-free status, legal validity or production retention. No durable production content provider is selected.

## 7. TIA outbox relays are transport, not stores

- `ReconciliationOutboxRelay` reads `provider_usage_audit_outbox` from `SQLiteProviderUsageGuard` and reconciliation audit rows from their source store.
- `SQLiteModelUsageAuditOutboxRelay` reads `tia_model_usage_audit_outbox` from `SQLiteModelUsageGuard`.
- Relays deliver to Foundation `audit_events` using append-or-confirm semantics and preserve source outbox identity for retries.
- Relays do not own a new Foundation table. Their acknowledgement behavior belongs to the source store and must not be silently moved into Foundation transactions.

## 8. Constructor transaction-ownership risks

The following direct-schema constructors still perform schema initialization that commits the supplied connection when started idle: `SQLiteGroupToolAuditSink`, `SQLiteModelUsageGuard`, `SQLiteModelInvocationLedger` and `SQLiteAgentTaskStore`. `SQLiteTIAReconciliationStore` and `SQLiteTIAUsageOverrunStore` use `executescript`, which can implicitly commit pending work. **PR #661 adds an early active-transaction guard to all six**, so these constructors now fail before schema mutation if the caller already owns a transaction.

The additional `SQLiteCatalogApprovalRepository` and `SQLiteVentureTaskPackageBindingRepository` `executescript` constructors have the same early guard from PR #668. PR #669 adds early active-transaction guards at the `PlatformRuntime` and `build_sla_scan_reference_runtime` composition roots, preventing them from composing commit-owning stores over a caller-owned active transaction. See Sections 11, 14 and Follow-up implementation status.

Wider platform store constructors may still own schema commits when initialized on idle connections; the composition-root guards do not convert every store to a shared Unit-of-Work. Preserve independent operation boundaries and the distinct `SQLiteWorkloadCredentialReplayStore` schema-init/consume contract. Do not infer production persistence or universal cross-store atomicity from these reference guards.

## 9. Migration and architecture policy

1. The 24-table Foundation registry inventory is complete; this does not imply that every SQLite table in the repository belongs to Foundation.
2. Keep stores with independent commit boundaries independent. A shared connection does not imply a shared Unit-of-Work.
3. Use the Foundation migration runner only where its runner-owned apply / read-only verify contract matches the store's initialization boundary.
4. If an external store schema evolves, design and test its migration at that store's own boundary. Do not centralize it by weakening caller transaction ownership or silently committing.
5. Preserve outbox idempotency, audit ordering, hash-chain/witness semantics, lease fencing, replay protection and evidence compensation.
6. Do not claim production readiness: paid API credits, live external providers, production database, production KMS/HSM, independent external audit witness deployment, durable evidence provider and production deployment remain separate approvals/gates.

## 10. Next review — refreshed 2026-12-02

The original six-store initializer hazard and the subsequently identified wider composition-root hazards have been addressed in bounded increments:

- PR #661 added early active-transaction guards and sentinel tests for the six initially identified stores.
- PR #668 added the separately approved catalog-approval and venture-binding constructor guards and clarified SLA schema-initialization versus operation Unit-of-Work ownership.
- PR #669 added early guards at `PlatformRuntime` and `build_sla_scan_reference_runtime`, with sentinel coverage for both and the delegated `run_model_research_once` entry point.
- PR #670 and PR #677 strengthened deterministic audit-witness reference/conformance tests; neither creates an independent production trust domain.

These changes close those specific initializer hazards; they do **not** close the broader W1 persistence, audit, identity or operational acceptance gates.

### Next review priorities — reconciled through PR #735 and current-main source inspection

The following bounded reference-path gaps have already received focused follow-up evidence in PRs #681, #683, #685, #687, #688, #689, #690, #692, #694, #696, #698, #701, #703, #705, #707, #709, #711, #713, #715, #719, #721, #724, #725, #726, #728, #729, #730, #731, #732, #733 and #734. Do not reopen the same failure window without new evidence:

- Foundation Unit-of-Work, inbox and repository commit-failure/cancellation rollback: #681, #683, #685, #694.
- Workload replay commit/cleanup failure recovery: #687, #692.
- Model-usage, provider-usage and TIA reconciliation outbox append/ack, caller-transaction ownership, cancellation/retry and batch health: #688–#690, #705, #707, #709, #711, #715.
- Owner session inventory/authentication/audit-history transaction evidence: #696, #698.
- Evidence content compensation and read-only orphan discovery: #701, #713.
- Group Tool audit append rollback: #703.
- Shared Platform Incident Registry transaction ownership and trusted active-list read: #719, #721.
- D01 SLA incident/dead-letter cancellation rollback: #724.
- Shared Platform Event Outbox transaction ownership and crash recovery: #725.
- Shared worker-heartbeat constructor and record transaction recovery: #726.
- Shared Consumer Inbox constructor transaction ownership: #728.
- Shared recurring schedule store constructor transaction ownership: #729.

These PRs prove only their named SQLite/reference failure windows. They do not establish production durability, distributed atomicity, an independent audit witness, production identity/key custody or operational acceptance.

1. **Completed — model configuration store constructor ownership (PR #731):** `SQLiteModelConfigurationStore.__init__` rejects an active caller transaction before changing `row_factory`, creating its version/head/audit tables or committing.
2. **Completed — model candidate catalog constructor ownership (PR #732):** `SQLiteModelCandidateCatalog.__init__` rejects an active caller transaction before changing `row_factory`, creating its append-only candidate version/head/audit tables or committing.
3. **Completed — model evaluation report transaction ownership (PR #733):** the report-store constructor rejects active caller transactions before DDL/index initialization, and `save` rejects them before insert/commit.
4. **Completed — model research source registry initialization (PR #734):** the registry constructor rejects active caller transactions before changing `row_factory`, creating source/observation tables and indexes or committing. `record_observation` continues to join caller-owned Unit-of-Work transactions.
5. **Completed — D01 SLA review case repository constructor ownership (PR #735):** the constructor rejects active caller transactions before changing `row_factory` or creating the case table/index. Schema initialization commits only on an idle connection; case-operation methods remain non-committing and the inbox Unit-of-Work owns case mutation commit/rollback.
6. Complete the final source/callsite audit for W1 stores not covered by the named evidence. Record schema owner, transaction owner, migration contract, retry/unknown-outcome behavior and exact tests before selecting any additional increment.
7. Preserve the workload-credential replay store's intentionally separate inline schema initialization and independent consume transaction. Do not force it into the Foundation migration runner or a universal Unit-of-Work.
8. Keep witness and recovery-source obligations distinct: authenticated committed-history completeness, cryptographic receipt verification, independent durability/retention, anti-rollback and restore remain open under #521.
9. Keep production workload issuer/verifier, key lifecycle/custody, distributed session/revocation and unknown credential-issuance reconciliation behind approved provider-neutral contracts and the applicable Owner decision.
10. Complete Group-wide operator exception/recovery workflow, independent reviewer operations, scheduler/alerting/on-call, dead-letter and owner-reviewed remediation, restore drills and runbooks.
11. Coordinate TIA usage reservation/settlement, provider-receipt trust and overrun/reconciliation with #455; keep model-usage controls under #417 as consumers of shared #521 contracts. No paid provider, production database, KMS/HSM, external witness or production activation is selected.

Issue #521 and Phase 6 remain open until shared persistence, identity, independent audit/recovery and operational acceptance are evidenced and accepted. SQLite remains reference/test-only.


## 5A. TIA reconciliation and usage-overrun case stores

These are two classes sharing one SQLite connection and part of one reconciliation transaction boundary; they are not part of the 24-table Foundation registry.

| Store | Tables | Constructor behavior | Operation boundary |
|---|---|---|---|
| `SQLiteTIAReconciliationStore` (`src/tia/agents/sqlite_reconciliation.py`) | `tia_reconciliation_cases`, `tia_reconciliation_audit_outbox` | Calls `connection.executescript` to create both tables, then constructs `SQLiteTIAUsageOverrunStore` on the same connection. `executescript` can implicitly commit a pending caller transaction. | `settle_both` coordinates case, invocation ledger, provider usage reservation and outbox in one explicit immediate transaction with commit/rollback. |
| `SQLiteTIAUsageOverrunStore` (`src/tia/agents/sqlite_usage_overrun.py`) | `tia_provider_usage_overruns` and the same `tia_reconciliation_audit_outbox` created by the reconciliation store | Also calls `executescript`; no explicit constructor commit, but pending caller transactions can still be implicitly committed. It can also be instantiated from the reconciliation store's constructor. | Owner-approved overrun resolution coordinates case, invocation, usage settlement and audit outbox in one explicit immediate transaction, with Foundation approval revalidation on the exact shared connection. |

Connection identity is enforced: invocation ledger, provider usage guard and optional Foundation approval repository must use the exact same `sqlite3.Connection`. The reconciliation store owns construction of the usage-overrun store. Both classes currently use inline DDL and have no Foundation migration-runner component. Do not split the shared outbox into separate tables or move either store's operation transaction into the Foundation registry.

### Shared TIA/Group Tool initializer transaction-safety — implemented

The following six constructors are documented as transaction-risk initializers:

1. `SQLiteGroupToolAuditSink` — executes DDL/index creation, additive hash-column migration/backfill, then commits the supplied connection.
2. `SQLiteAgentTaskStore` — creates task/attempt tables, additive fencing/worker columns, indexes and append-only triggers, then commits.
3. `SQLiteModelInvocationLedger` — creates invocation/event tables and index, then commits.
4. `SQLiteModelUsageGuard` — creates policy/reservation/event/outbox tables, applies additive actor/target/contract/worker columns and indexes, then commits.
5. `SQLiteTIAReconciliationStore` — executes scripts that may implicitly commit; also initializes the overrun store.
6. `SQLiteTIAUsageOverrunStore` — executes scripts that may implicitly commit and shares the reconciliation audit outbox.

The proposed guard is an early `if connection.in_transaction: raise ...` before any DDL, ALTER, index, backfill, trigger or `executescript`. Its intended effect is fail-closed initialization only; idle startup and operation-level transaction boundaries would remain unchanged.

**Status update — implemented:** the six named TIA/Group Tool constructor guards were Owner-approved and merged in PR #661 (see Section 11). The constructors reject an already-active caller transaction before schema mutation; idle startup and operation-level transaction ownership remain unchanged. The additional catalog/venture `executescript` guards and PlatformRuntime/SLA composition-root guards were separately approved and merged in PRs #668/#669 (see Section 14 and Follow-up implementation status).

**Acceptance delivered:** sentinel-row tests prove fail-before-schema-mutation, caller transaction preservation and rollbackability for the six constructors under PR #661, plus the separately approved constructor/composition-root cases under PRs #668/#669. Exact-head evidence is recorded in Sections 11 and 14. The counterexample stores below remain unchanged.

Counterexamples that must remain unchanged:
- `SQLiteTIAToolInvocationLedger` uses individual `execute` DDL and does not commit in its constructor; its schema setup participates in the caller's transaction.
- `SQLiteProviderUsageGuard` also uses individual `execute` DDL without a constructor commit; its reserve/settle methods own their operation transactions.
- `SQLiteWorkloadCredentialReplayStore` deliberately joins caller transaction during schema setup, while `consume` requires an idle connection and owns its independent commit.
- Wider platform constructor-commit stores (`SQLiteEventOutbox`, `SQLiteConsumerInbox`, recurring schedule, incident/heartbeat, model configuration/catalog/report and model research source stores) are outside this six-store TIA/Group Tool scope and require a separate platform-wide review.

This register is documentation only; the guard implementation and its exact scope are recorded in PRs #661, #668 and #669. No migration, schema or operation-level transaction behavior was changed by those guards.


## 11. Implemented six-store initializer active-transaction guard — PR #661

PR #661 merged on 2026-12-02 at `461c140dfcdab13dff118b987ec5d8c2418fe99d`. The six constructors listed in the transaction-ownership risk inventory now check `connection.in_transaction` and raise before changing row factory or mutating schema when the caller already owns an active transaction.

Acceptance evidence:
- Six sentinel-row tests cover all six constructors.
- Each test verifies fail-fast behavior, no target schema mutation, active caller transaction preservation and rollback of the sentinel row.
- TIA Reconciliation CI: 58 tests passed; TIA Agent Runtime: 169 passed; Final Enterprise Batch: 927 passed with zero failures/errors/skips.
- Audit Append Witness Protocol, Prepared Audit Envelope and Project Activity Ledger workflows passed on the exact PR head.

The earlier proposal-only statements in Sections 5A and 8–10 are superseded for these six named constructors: the narrow guard is now approved, implemented and merged. Sections 12–14 also contain historical pre-PR #668/#669 assessments; the later Follow-up implementation status records their completion. The exclusions remain unchanged: `SQLiteTIAToolInvocationLedger`, `SQLiteProviderUsageGuard`, `SQLiteWorkloadCredentialReplayStore`, and wider platform stores are not included. No migration/schema change or production persistence claim follows from this guard. Issue #521 and Phase 6 remain open.


## 12. Wider platform SQLite initializer inventory — first pass (2026-12-02)

This is a separate inventory from the six-store guard in Section 11. It records observed constructor behavior only; it does not authorize a wider guard or transaction-policy change.

### 12.1 Constructors with explicit initialization commits

The following constructors execute schema DDL and then call commit() on the supplied/shared connection:

| Store | Source | Startup/composition evidence | Transaction boundary note |
|---|---|---|---|
| SQLiteEventOutbox | src/ai_group_platform/events.py | Constructed by PlatformRuntime and D01 SLA scan composition | PR #725 guards constructor initialization against caller-owned transactions; publish/claim/cancel/acknowledge/retry owned transaction paths have cancellation rollback, with caller-owned `commit=False` preserved |
| SQLiteConsumerInbox | src/ai_group_platform/inbox.py | Constructed by PlatformRuntime and D01 SLA scan composition | PR #728 adds an early active-transaction constructor guard before DDL; `process_once` still rejects an active caller transaction and delegates handler writes to the same-connection UoW |
| SQLiteRecurringScheduleStore | src/ai_group_platform/schedule_store.py | Default-created by SQLiteRecurringScheduler using the outbox connection | PR #729 adds an early active-transaction constructor guard before `row_factory`/DDL; scheduler tick coordinates schedule advancement and outbox publication through a shared transaction boundary |
| SQLiteWorkerHeartbeatStore | src/ai_group_platform/worker.py | Constructed by PlatformRuntime | PR #726 guards constructor initialization and cancellation rollback in its owned heartbeat record transaction |
| SQLiteIncidentRegistry | src/ai_group_platform/incidents.py | Constructed by PlatformRuntime | PR #719 guards constructor initialization and cancellation rollback in its owned incident transactions |
| SQLiteModelConfigurationStore | src/ai_group_platform/model_registry.py | Constructed by PlatformRuntime | PR #731 adds an early active-transaction guard before `row_factory`/DDL; append-only versions, head pointer and audit contract preserved |
| SQLiteModelCandidateCatalog | src/ai_group_platform/model_catalog.py | Constructed by PlatformRuntime and direct store tests | PR #732 adds an early active-transaction guard before `row_factory`/DDL; append-only candidate versions, head pointer and audit contract preserved |
| SQLiteModelEvaluationReportStore | src/ai_group_platform/model_evaluation_store.py | Constructed by PlatformRuntime and direct store tests | PR #733 adds active-transaction guards before constructor DDL/commit and `save` insert/commit; immutable report archive contract preserved |
| SQLiteModelResearchSourceRegistry | src/ai_group_platform/model_research_sources.py | Constructed by PlatformRuntime and shared consumer UoW | PR #734 adds an early active-transaction guard before `row_factory`/DDL; `record_observation` continues to join caller-owned transactions |
| SQLiteSLAReviewCaseRepository | src/group_operating_systems/tasks/sla_escalation.py | Constructed by build_sla_scan_reference_runtime before the inbox/UoW | PR #735 adds a local active-transaction guard before `row_factory`/DDL; schema setup commits only on an idle connection, while case operations remain owned by the inbox Unit-of-Work |

### 12.2 Constructors using executescript with active-transaction guards

- SQLiteCatalogApprovalRepository — src/group_operating_systems/catalog/approval_application.py.
- SQLiteVentureTaskPackageBindingRepository — src/group_operating_systems/strategy/venture_task_binding_application.py.

Both use connection.executescript(...) during construction. PR #668 added early active-transaction guards before PRAGMA/executescript and sentinel tests; preserve those guards because SQLite executescript can implicitly commit a pending transaction.

### 12.3 Relevant non-committing / caller-transaction participants observed

- SQLiteProviderUsageGuard — src/ai_group_platform/usage.py: constructor DDL uses individual execute calls and does not commit; reserve/settle operations own their explicit transactions.
- SQLiteSLABreachIncidentInbox — src/group_operating_systems/tasks/sla_incident_linkage.py: constructor DDL and inbox writes participate in the caller-owned incident transaction.
- SQLiteDeadLetterGovernanceRepository — src/group_operating_systems/tasks/sla_dead_letter_governance.py: constructor DDL does not commit; the repository shares the outbox transaction connection.
- SQLiteInternalNotificationInbox — src/ai_group_platform/internal_notifications.py: constructor DDL/additive column setup does not commit; its writes can participate in a caller transaction.
- SQLiteSLAReviewWorkflowRepository — src/group_operating_systems/tasks/sla_review_workflow.py: constructor DDL does not commit; docstring assigns transaction ownership to caller.
- SQLiteRegistryRepository remains a distinct Foundation composition root: when given an external connection it rejects connection.in_transaction before schema preparation, then prepares versioned components and creates the remaining registry schema. Do not infer that its contract applies to unrelated stores.

### 12.4 Startup composition and CI coverage

- PlatformRuntime.__init__ constructs the outbox, model research source registry, inbox, worker heartbeat, scheduler (which creates the recurring schedule store), incident registry, model configuration store, model candidate catalog, model evaluation report store and provider usage guard on one caller-supplied SQLite connection.
- PR #1919 adds separate PostgreSQL incident and notification adapters on a caller-owned psycopg connection. They are not yet part of PlatformRuntime or the PostgreSQL TIA runtime composition; SQLite remains the reference adapter.
- build_sla_scan_reference_runtime constructs an outbox, recurring schedule store through the scheduler, SLA review case repository and consumer inbox on one connection. The review repository's constructor commit is a separate schema-initialization boundary; PR #735 adds a direct-constructor idle-connection guard, while case-operation methods remain caller-owned by the inbox Unit-of-Work.
- .github/workflows/phase1-tests.yml runs the Final Enterprise Batch via tests.run_enterprise_department_acceptance. The workflow's explicit shared-platform step now lists `tests.test_platform_incidents`, `tests.test_foundation_incident_authorization`, `tests.test_platform_outbox_crash_recovery`, `tests.test_platform_worker`, `tests.test_platform_inbox` (PR #728) and `tests.test_platform_schedule_store_port` (PR #729), `tests.test_model_registry` and `tests.test_authorized_model_configuration` (PR #731), plus `tests.test_model_catalog` and `tests.test_authorized_model_catalog` (PR #732), plus `tests.test_model_evaluation_store` (PR #733) and `tests.test_model_research_sources` (PR #734) and `tests.test_sla_scan_escalation_consumer` (PR #735). this is a runner-list observation, not proof that no other workflow or integration test exercises them.
- .github/workflows/tia-agent-tests.yml covers TIA task/model runtime modules; .github/workflows/platform-outbox-crash-recovery.yml covers the dedicated outbox crash-recovery test. Neither is a substitute for constructor sentinel tests.

### 12.5 Review disposition and next bounded action

The initial register wording about `SQLiteSLAReviewCaseRepository` was stale: its source docstring explicitly separates the constructor's schema-initialization commit from case-operation transactions. The local guard in this increment protects direct construction from consuming a caller-owned transaction; it does not change the inbox Unit-of-Work or case-operation semantics. Keep migration adoption, runtime operation transactions and Workload Replay boundaries separate.




PR #663 merged this first-pass wider-platform initializer inventory at `ad6050b364581770e3e18cd6f5bd392c0a9ce0c4`. Exact-head Final Enterprise Batch and Project Activity Ledger passed (runs 46801752938 and 46801752934). **Historical status:** no constructor behavior changed in PR #663 itself. PR #669 later added the approved active-transaction guards at the PlatformRuntime and SLA composition roots; see the Follow-up implementation status below. Individual wider platform store constructors were not all changed.



## 13. Wider-store callsite reconciliation — second pass (2026-12-02)

The follow-up trace is recorded in Issue [#521 comment 7333830534](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521#issuecomment-7333830534).

- `PlatformRuntime` is called by the model-research one-shot runner, the platform-capacity script and tests. The CLI path opens a fresh connection and invokes it while idle. The public `run_model_research_once` API accepts a caller-supplied connection, and `PlatformRuntime` does not reject an active transaction before composing stores whose constructors commit.
- `build_sla_scan_reference_runtime` is the D01 SLA composition root. It constructs `SQLiteEventOutbox`, `SQLiteRecurringScheduleStore` via `SQLiteRecurringScheduler`, `SQLiteSLAReviewCaseRepository` and `SQLiteConsumerInbox` on the same connection. Inspected fixtures use idle in-memory connections; the direct-constructor sentinel test is now in `tests.test_sla_scan_escalation_consumer` (PR #735).
- `SQLiteSLAReviewCaseRepository` performs a constructor commit after schema DDL/index setup; PR #735 adds the direct-constructor guard. Its data methods do not commit; the Inbox Unit of Work owns the case mutation transaction.
- `SQLiteCatalogApprovalRepository` and `SQLiteVentureTaskPackageBindingRepository` are used in injected repository setup/tests in the inspected search; no production source composition callsite was identified. Both use `executescript` and need an explicit initialization-contract review.
- The D01-D09 runner includes SLA, catalog and venture suites and selected platform runtime/event/worker/probe suites, but does not explicitly list standalone platform inbox/incidents or model registry/catalog/evaluation/research test modules. Coverage by other workflows has not yet been established.

**Historical disposition, superseded by later approvals:** PR #668 added the two catalog/venture `executescript` constructor guards and PR #669 added the PlatformRuntime/SLA composition-root guards. Their sentinel tests and exact-head evidence are recorded in the Follow-up implementation status below. The inventory findings remain useful; the proposed implementation actions are complete for those named boundaries. PRs #731–#735 extend the direct-constructor guards to the model stores and D01 SLA review-case repository; other store constructors retain their documented schema/operation ownership.


## 14. executescript initializer hazards and workflow coverage follow-up (2026-12-02)

Follow-up findings are recorded in Issue [#521 comment 7333935776](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521#issuecomment-7333935776).

### Transaction behavior

- SQLiteCatalogApprovalRepository.__init__ enables foreign keys and calls connection.executescript to create its case and event tables. There is no explicit commit(), but SQLite executescript commits a pending transaction before running the script. Therefore construction inside a caller-owned active transaction can commit caller work.
- SQLiteVentureTaskPackageBindingRepository.__init__ similarly calls executescript to create proposal/review tables and an index, with the same implicit pre-script commit hazard.
- Both repositories' inspected data operations use ordinary execute(); catalog persistence tests use connection context managers to keep case/event changes atomic. This operation-level behavior does not remove the constructor hazard.
- Inspected catalog and venture fixtures initialize the repositories on idle connections. The venture fixture explicitly commits earlier Foundation/plan setup before constructing its binding repository. No sentinel-row initializer test was found in the inspected modules.

### Test workflow coverage

- The D01-D09 runner explicitly lists catalog approval persistence/application and venture binding persistence/application/API suites, as well as selected platform runtime, worker, probes, health, events, Unit of Work and schema migration suites.
- Its enumerated module tuple does not list standalone platform inbox/incidents or platform model registry/catalog/evaluation/research-source persistence modules.
- The inspected TIA Agent workflow runs TIA model/agent modules, not the separate platform model persistence modules. The inspected Phase 1 workflow command does not list those modules either. Other path-filtered workflows were not exhaustively enumerated; absence from these inspected commands is not proof of absence from every workflow.
- No direct production composition root constructing the catalog/venture repositories was identified in this bounded search pass; the classes are injected into application services.

### Disposition

**Historical pre-implementation disposition, superseded:** PR #668 subsequently added early active-transaction guards and sentinel tests for both `executescript` constructors and corrected the SLA review repository's schema-initialization versus operation-Unit-of-Work docstring. PR #669 added the approved PlatformRuntime and SLA composition-root guards with sentinel tests. See the Follow-up implementation status below. The underlying SQLite `executescript` implicit-commit behavior remains; the guards reject active caller transactions before reaching it.

## Follow-up implementation status — PRs #668 and #669 (2026-12-02)

The previously recorded proposed constructor/composition-root guards have now been implemented in bounded, Owner-approved increments:

- PR #668 merged at `5220011c263cc748847ca08e028debd9e2264fe7`: early active-transaction guards and sentinel tests for `SQLiteCatalogApprovalRepository` and `SQLiteVentureTaskPackageBindingRepository`; corrected the SLA review repository docstring to distinguish schema initialization commit from inbox Unit-of-Work operation ownership.
- PR #669 merged at `ce813d5320cd547a52abd68399ee2e37d4ff90e3`: early active-transaction guards in `PlatformRuntime` and `build_sla_scan_reference_runtime`, plus sentinel tests for those composition roots and the `run_model_research_once` entry point.

These increments do not change store schemas, migrations, operation semantics, production database selection or production activation. SQLite remains reference/development persistence. See the [Master Execution Plan](MASTER_EXECUTION_PLAN.md) for the consolidated current sequence and status.


## 15. Audit-witness conformance follow-up — PRs #670 and #677 (2026-12-02)

- PR #670 added adversarial reference tests for local SQLite backup rollback against a retained in-memory witness high-water mark, stable-intent scope rebinding, witness-head truncation, prepared-envelope tampering and witness-unavailable recovery. Its exact-head Audit Witness Conformance run `46806272686` passed 38 tests; Final Enterprise Batch run `46806272600` passed 931 tests. These are reference tests only.
- PR #677 added explicit stream-ID rebinding rejection, recovery after a lost finalize response following local commit, and concurrent prepare/finalize coverage across distinct stream IDs using the SQLite test-only adapter. Exact-head Audit Witness Conformance run `46814411785`, Audit Append Witness Protocol run `46814411747`, and Final Enterprise Batch run `46814411741` all succeeded.
- The production adapter contract now explicitly records that the current five-operation port provides point reads and unresolved-intent listing only; it does not expose authenticated complete committed-history enumeration or cryptographic receipt verification. Those production obligations remain open and must be addressed through an approved, versioned provider-neutral contract and independent recovery-source design.
- No production witness, recovery source, database, KMS/HSM, provider, credential or deployment has been selected or activated. SQLite and in-memory witness stores remain test doubles.


## 16. Evidence object compensation on cancellation — PR #701 (2026-12-02)

- PR [#701](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/701) merged to `main` as `5bdba86d212828b3751b314c9b1e1c5e2c958707`; exact tested head `845b75d7d610b4fc4d3aa2940136eb145c19227a`.
- `EvidenceRegistryService.register` writes the content object before the Foundation metadata/audit Unit-of-Work. Its compensation handler now catches `BaseException`, deletes the just-written object, and re-raises if metadata/audit persistence is interrupted by cancellation-like failures.
- Added `test_register_compensates_content_object_on_base_exception`, which injects a cancellation-like failure before metadata persistence and verifies: no evidence metadata row, no audit event, no content object in the resource scope, and no open SQLite transaction.
- Exact-head Final Enterprise Batch Acceptance [46826484652](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46826484652) and Project Activity Ledger [46826484680](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46826484680) both succeeded.
- This closes only the identified reference-path cancellation-compensation gap. It does not select or provide durable production content storage, encryption, retention enforcement, independent backup/restore or production evidence acceptance.

### Remaining evidence-storage obligations

- Select and approve a durable production `EvidenceContentStore` adapter and its security/retention guarantees.
- Define and test recovery for a failed compensation delete (including orphan discovery/reconciliation); the current increment proves the normal compensation path, not every object-store outage mode.
- Preserve the distinction between byte integrity and evidence authenticity, truth, malware status or legal validity.


## 17. Group Tool audit append cancellation rollback — PR #703 (2026-12-02)

- PR [#703](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/703) merged to `main` as `a3d39e5254889ba354c10341abcd3c3b9d421180`; exact tested head `5c04987fb0cfb7472c195906dfd215e3d99b3d94`.
- `SQLiteGroupToolAuditSink.append_prepared` now catches `BaseException` and rolls back the adapter-owned transaction. The local hash-chain event and outbox transition to `LOCAL_COMMITTED` remain atomic when cancellation interrupts commit.
- The regression uses a SQLite connection subclass that raises a cancellation-like `BaseException` from `commit()`. It verifies the connection is idle, the local event is absent, the outbox remains `WITNESSED`, chain verification passes, and retry commits the same prepared event exactly once.
- Exact-head Audit Append Witness Protocol [46827014210](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014210), Audit Witness Conformance [46827014105](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014105), Prepared Audit Envelope [46827014093](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014093), Final Enterprise Batch [46827014230](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014230), and Project Activity Ledger [46827014128](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827014128) all succeeded.
- This is local SQLite/reference transaction recovery only. The independent production witness, authenticated complete history, independent retention/restore, cryptographic receipt verification and operational monitoring remain separate acceptance obligations.


## 18. TIA model-usage audit relay cancellation recovery — PR #705 (2026-12-02)

- PR [#705](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/705) merged to `main` as `cb88ad3c208e8ec97a3894d15c839016908e1c6f`; exact tested head `63b210b391ea8fff4e4205dc58364c8f1e777096`.
- `SQLiteModelUsageAuditOutboxRelay` now uses the Foundation repository Unit-of-Work when the SQLite connection is idle. Cancellation-like `BaseException` failures roll back any still-open Foundation transaction and refresh the reference read model as needed, then propagate without acknowledging the TIA source outbox.
- Added `test_sqlite_foundation_commit_cancellation_rolls_back_and_keeps_source_pending`, proving the Foundation audit event is absent after rollback, the connection is idle, the source outbox remains pending, and retry delivers the event exactly once.
- Exact-head TIA Agent Runtime [46827848124](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827848124), Final Enterprise Batch [46827848061](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827848061), and Project Activity Ledger [46827848052](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46827848052) all succeeded.
- Remaining: durable production persistence, production actor resolution, relay scheduling, alerting/on-call and independent audit/recovery acceptance. SQLite remains reference/development/test-only.


## 19. TIA reconciliation case and settlement cancellation recovery — PR #707 (2026-12-02)

- PR [#707](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/707) merged to `main` as `e8b08c97c2510ef4a4ed241d265ad8af73b77751`; exact tested head `344ff3a3221e0a9abe443b2972ce35d5883c5a1d`.
- `SQLiteTIAReconciliationStore.create_open` and `_resolve` now catch `BaseException`, roll back an active adapter transaction, and re-raise. This protects case creation and coordinated case/invocation/usage/outbox transitions from cancellation leaving partial state.
- Added tests inject cancellation at case insertion and invocation-state transition after the usage update; both prove the connection is idle and no partial business-state/outbox transition remains.
- Exact-head TIA Reconciliation [46828623567](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46828623567), TIA Agent Runtime [46828623588](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46828623588), Final Enterprise Batch [46828623577](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46828623577), and Project Activity Ledger [46828623697](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46828623697) all succeeded.
- Remaining: production database adapter, distributed transaction/recovery semantics, durable relay operations, monitoring/on-call and independent recovery acceptance. SQLite remains reference/development/test-only.


## 20. TIA provider-usage-overrun cancellation recovery — PR #709 (2026-12-02)

- PR [#709](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/709) merged to `main` as `5e54a5dc2617bfb40acd92b610c9fc1c5e6a93be`; final exact tested head `f2de23f2f2938c230bba5a875b470be4e6b7d043`.
- `SQLiteTIAUsageOverrunStore.create_open` and `settle_overrun` now catch `BaseException`, roll back an active adapter transaction, and re-raise. This protects the Owner-approved usage-overrun case, usage reservation, invocation state and audit-outbox transition from partial state after cancellation.
- Added a deterministic regression injecting cancellation after the usage reservation update and before invocation transition; it proves the connection is idle, usage remains `RECONCILIATION_REQUIRED`, invocation remains `outcome_unknown`, case remains OPEN and audit outbox is unchanged.
- Exact final-head TIA Reconciliation [46829307903](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46829307903), TIA Agent Runtime [46829307902](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46829307902), Final Enterprise Batch [46829307921](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46829307921), and Project Activity Ledger [46829307982](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46829307982) all succeeded.
- Remaining: production database adapter, durable approval evidence and verification, operational relay/alerting, restore drills and independent recovery acceptance. SQLite remains reference/development/test-only.


## W1 TIA audit outbox cancellation/retry conformance — PR #711 (2026-12-02)

- PR [#711](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/711) merged to `main` as `c3a2b004af85ed0e1c155b0a8147733bb5bc0013`; exact tested head `5c8103b61309506c5b206be74b0d56da72d999be`.
- Added deterministic cancellation-like `BaseException` tests for both reconciliation and provider-usage audit outbox relays. Cancellation after the immutable Foundation event append but before source acknowledgement propagates while leaving the source event pending; retry confirms the exact Foundation event without duplication.
- Exact-head TIA Reconciliation Audit Outbox [46830001081](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001081), TIA Reconciliation [46830001042](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001042), Governed Provider Integration [46830001150](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001150), Final Enterprise Batch [46830001201](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001201), and Project Activity Ledger [46830001072](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830001072) all succeeded.
- Classification: test-only conformance evidence for the existing idempotent append-or-confirm relay. No runtime, schema, migration, approval policy, provider, credential or deployment changes. Durable production persistence, relay scheduling/monitoring and independent recovery remain open acceptance obligations; SQLite remains reference/development/test-only.


## 21. Evidence compensation failure and scoped orphan discovery — PR #713 (2026-12-02)

- PR [#713](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/713) merged to `main` as `10df0ec1ba7f3babece52e827ee8ebdc7f2d307e`; exact tested head `340c94b871ba5c72299c9b8fa65be0b09ad7da4d`.
- When metadata/audit persistence fails and compensating object deletion also fails, `EvidenceRegistryService.register` now preserves the original registration failure as the primary exception and retains the cleanup failure as its explicit cause.
- Added read-only, resource-scoped `list_orphaned_content_objects`, which compares content-store listings with registered evidence metadata. It is diagnostic only, should be run against a quiescent scope, and never deletes objects.
- Regression injects cancellation during metadata persistence and a failed compensation delete; it verifies no evidence metadata/audit partial commit, an idle SQLite connection, preserved primary cancellation, and discovery of the remaining object without modification.
- Exact-head Final Enterprise Batch [46830524056](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830524056) and Project Activity Ledger [46830524074](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46830524074) succeeded.
- Remaining: approved durable production EvidenceContentStore, production encryption/retention/access controls, scheduled orphan inventory and owner-reviewed remediation, backup/restore and operational monitoring. No automated deletion policy was introduced.


## W1 TIA audit outbox batch isolation and health visibility — PR #715 (2026-12-02)

- PR [#715](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/715) merged to `main` as `a148bc97dbb4674a9be6145c0e0676ac6457d263`; exact tested head `89e01cfbaa22ca55543b11fbe67416ca0230bd75`.
- Added bounded `relay_batch` and `relay_provider_usage_batch` APIs for the SQLite reference reconciliation and provider-usage audit outboxes. Ordinary per-event failures are reported by event ID and do not prevent later independent events in the same batch from progressing. Cancellation-like `BaseException` is not swallowed; the source remains pending for idempotent retry.
- Added payload-free health snapshots: pending count, delivered count and oldest pending timestamp. No event payloads or exception details are exposed in batch results.
- Existing fail-fast relay APIs remain compatible. No scheduler, retry timer, dead-letter schema, monitoring vendor, production persistence, migration or deployment was introduced.
- Exact-head TIA Reconciliation Audit Outbox [46841133118](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133118), TIA Reconciliation [46841133164](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133164), TIA Governed Provider Integration [46841133149](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133149), TIA Async Provider Usage [46841133202](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133202), TIA Agent Runtime [46841132891](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841132891), Final Enterprise Batch [46841133249](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133249), and Project Activity Ledger [46841133093](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46841133093) all succeeded.
- Remaining operational acceptance: durable production stores, a governed scheduler/retry policy, monitored alerting/on-call, dead-letter and owner-reviewed recovery workflow, restart/restore evidence and independent audit witness. SQLite remains reference/development/test-only.


## 22. Platform incident registry transaction ownership — PR #719 conformance (2026-12-02)

Current-main source inspection of `src/ai_group_platform/incidents.py` and `tests/test_platform_incidents.py` identified an additional shared operational-store boundary. The bounded reference-path gap is now closed by PR #719.

- `SQLiteIncidentRegistry` owns `platform_incidents` and `platform_incident_events`, plus the active-fingerprint and Business/status indexes. This remains a Platform Runtime incident store, separate from Foundation `audit_events`, Group Tool hash-chain audit and the D01 SLA dead-letter operator-action ledger.
- PR #719 merged to main as `35233ed7ecc42ba91b9d2c99bf8e3f49b210acd9`; exact tested head `eb178506bf1accc0306c66df8e87ce611f84bf47`.
- The constructor now rejects a caller-owned active transaction before changing `row_factory` or creating schema. `open_or_get(commit=True)` and `transition` now roll back and re-raise cancellation-like `BaseException` at their adapter-owned `BEGIN IMMEDIATE` boundaries.
- `open_or_get(commit=False)` preserves caller commit/rollback ownership, including when cancellation occurs after the incident row write but before the event append.
- `IncidentApplicationService` trusted-context, exact Business scope and action-specific Foundation permission checks remain unchanged. No new incident/exception service was created.
- Added five focused regressions; corrected the pre-existing health-incident test to verify per-service deduplication rather than assuming only one non-healthy probe.
- Exact-head Final Enterprise Batch [46884545034](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884545034): `tests.test_platform_incidents` plus `tests.test_foundation_incident_authorization` **12 passed**; D01–D09 enterprise acceptance **939 passed, 0 failures, 0 errors, 0 skipped**. Project Activity Ledger [46884559631](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46884559631) succeeded.

**Limitations:** this closes only the SQLite reference transaction-ownership and cancellation failure window. It does not add schema migrations, production persistence, notification delivery, scheduler, alerting/on-call, independent reviewer operations, restore drills or production deployment. SQLite remains reference/development/test-only. W1/#521, #455, Phase 6 and W7 remain open.


## 23. Incident and operator/recovery source-of-truth crosswalk — current-main review (2026-12-02)

This section records the storage and transaction boundaries behind Dependency Map §5.4. The purpose is to preserve one source of truth per record type, not to combine all operational records into one queue.

| Record / component | Storage owner and source of truth | Transaction / authority boundary | Reuse rule |
|---|---|---|---|
| Incident state | Platform Runtime `platform_incidents` and `platform_incident_events`; SQLite reference `SQLiteIncidentRegistry` plus PostgreSQL `PostgreSQLIncidentRegistry` | PR #719/#721 preserve the SQLite reference lifecycle. PR #1919 adds PostgreSQL migration 0002, partial active-fingerprint uniqueness, exact Business reads, transitions and event history. | This remains the incident lifecycle record. PostgreSQL adapter is implemented and conformance-tested but not yet composed into an activated runtime; do not copy incident state into D01 notifications or dead-letter actions. |
| Health-to-incident projection | `HealthIncidentBridge` over the shared `HealthRegistry` snapshot | Opens/deduplicates non-healthy checks by Business/service/reason; it does not auto-close incidents on a healthy snapshot. | Reuse the incident registry for state; manual close/resolve remains an authorized transition. |
| Event delivery state | Platform `platform_event_outbox`; `SQLiteEventOutbox` | PR #725 hardens schema initialization, owned transaction boundaries, publish/claim/cancel/acknowledge/retry rollback and caller-owned `commit=False` behavior. Owns pending/in-flight/acknowledged/dead-letter state, attempts and leases. | The outbox remains the source of truth for event delivery, separate from incident lifecycle. |
| Worker heartbeat | Platform Runtime `platform_worker_heartbeats`; `SQLiteWorkerHeartbeatStore` | PR #726 rejects schema initialization inside a caller-owned transaction and rolls back its owned `record()` transaction on cancellation-like `BaseException`. Stores bounded worker completion counters/timestamp only. | Health probes may consume the heartbeat; it is not an incident queue, process supervisor, delivery record or production monitoring service. |
| SLA incident inbox | D01 `operations_sla_incident_inbox`; `SQLiteSLABreachIncidentInbox` | PR #724 hardens `SLABreachIncidentEventHandler.handle` to roll back and re-raise cancellation-like `BaseException` across incident creation, inbox marker and optional notification. | Preserve the event ID and atomic idempotent linkage; do not duplicate the shared incident registry or notification inbox. |
| SLA dead-letter operator actions | D01 `platform_dead_letter_operator_actions`; `SQLiteDeadLetterGovernanceRepository` | PR #724 hardens `SLAIncidentDeadLetterGovernanceService.replay` to roll back and re-raise cancellation-like `BaseException` across the outbox status reset and replay-action insert. | Keep this ledger as the audit trail for SLA-specific replay; do not replace it with a generic queue. |
| Internal notifications | D01 `platform_internal_notifications` and `platform_internal_notification_actions`; SQLite reference plus PostgreSQL `PostgreSQLInternalNotificationInbox` | `InternalNotificationService` retains exact Business scope, read/ack/resolve permissions and Foundation active-role membership. PR #1919 adds PostgreSQL migration 0002, stable source/recipient uniqueness, versioned transitions and idempotent actions. | This is work assignment/notification state, not incident state or delivery state. PostgreSQL adapter is tested but not yet production-composed. |
| Group Tool audit chain / anchor | D02 Group Tool audit chain plus provider-neutral `AuditAnchorStore` port | `AuditChainAnchorCoordinator` verifies and anchors the chain; `AuditAnchorHealthProbe` writes bounded health to a supplied `HealthRegistry`. Production independent store/trust material remains under #455. | Keep audit integrity history and anchor receipts separate from incident and event-outbox records. |
| TIA audit outboxes | TIA reconciliation/model-usage source outboxes; Foundation audit events are the append-only destination | PR #715 provides caller-operated batch relay and payload-free pending/delivered/oldest-pending snapshots. | Source outboxes own delivery/ack state. No automatic shared HealthRegistry/incident wiring or production scheduler is established. |

**W1 bounded source/callsite audit status (PR #746):** the final bounded pass found and closed the `TelegramOwnerCommandGateway` constructor commit window. The constructor now rejects an active caller transaction before schema mutation; the focused test proves sentinel and transaction preservation. The bounded search found no production composition callsite, so mobile integration remains unactivated. The W1 1A persistence/transaction evidence matrix is recorded in §25. The next W1 action is architecture/security review of the proposed `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`; do not add runtime APIs or cryptographic algorithms before review, and do not infer production durability, cross-store atomicity or W1 closure from SQLite reference tests.

**Non-goals:** no new generic incident/dead-letter/notification table; no new permission; no external alert provider, scheduler, production database, KMS/HSM, anchor provider or production activation. SQLite remains reference/development/test-only.


## 24. D01 SLA incident and dead-letter cancellation rollback — PR #724 (2026-12-02)

- PR #724 merged to main as `11c6cacb2e6de5d05b876d4f3f372e8728c95f33`; exact tested head `9f6fee0568a56690d20ee28b586e2277a01385f7`.
- `SLABreachIncidentEventHandler.handle` now rolls back and re-raises cancellation-like `BaseException` across its existing transaction containing incident state, SLA inbox marker and optional internal notification.
- `SLAIncidentDeadLetterGovernanceService.replay` now rolls back and re-raises cancellation-like `BaseException` across its existing transaction containing the source outbox status reset and operator replay-action record.
- Failure-injection tests prove no partial incident/inbox/notification writes, no partial outbox/replay-action update, idle connections and successful retry.
- Final Enterprise Batch [46887540664](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887540664): **942 passed, 0 failures, 0 errors, 0 skipped**. Group Operating Systems Reference Persistence [46887540586](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887540586) and Activity Ledger [46887465297](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46887465297) succeeded.
- No schema, permission, event contract, queue, provider, scheduler, production database or deployment changed. SQLite remains reference/development/test-only.

## 25. Shared Platform Event Outbox transaction ownership — PR #725 (2026-12-02)

- PR #725 merged to main as `36b664b27728a8590a2dd6f0fa72280e048473e4`; exact tested head `fc32421bf8f2dad97941d32b7260b01d54e74787`.
- `SQLiteEventOutbox` rejects schema initialization inside a caller-owned transaction before changing connection row factory/schema; schema initialization uses an owned transaction and rolls back on cancellation.
- Owned transaction context, `publish(commit=True)`, `claim`, `cancel(commit=True)`, `acknowledge` and `retry` roll back and re-raise cancellation-like `BaseException`.
- Explicit caller-owned `publish(commit=False)` and `cancel(commit=False)` remain caller-owned; state methods do not commit transactions opened by another caller.
- Platform Outbox Crash Recovery [46888415451](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415451), Final Enterprise Batch [46888415472](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415472) and Activity Ledger [46888415455](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46888415455) all succeeded.
- No new table, schema version, broker, scheduler, provider, production persistence or deployment. Existing outbox remains the source of truth for delivery state.

## 26. Shared worker heartbeat transaction ownership — PR #726 (2026-12-02)

- PR #726 merged to main as `2ddf16068fae9313af55b6cf35c632fd789bbad0`; exact tested head `90c9bd04ae70ec5d4e6e7c10e927b25ee5886d13`.
- `SQLiteWorkerHeartbeatStore` rejects constructor schema initialization inside an active caller-owned transaction before changing `row_factory` or creating schema.
- Its adapter-owned `record()` transaction now rolls back only while a transaction remains active and re-raises cancellation-like `BaseException`, preserving the original failure if commit has already completed.
- Added sentinel-row constructor preservation and commit-interruption/retry tests. The Final Enterprise Batch now explicitly includes `tests.test_platform_worker`.
- Exact-head Final Enterprise Batch [46902739793](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46902739793) and Activity Ledger [46902739777](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46902739777) succeeded.
- No new schema, heartbeat contract, scheduler, incident queue, monitoring vendor, production database or deployment. `platform_worker_heartbeats` remains a metadata-only reference store, not an external process supervisor or production monitoring service.

**Non-goals:** no new generic incident/dead-letter/notification table; no new permission; no external alert provider, scheduler, production database, KMS/HSM, anchor provider or production activation. SQLite remains reference/development/test-only.


## 27. Shared Platform Consumer Inbox constructor transaction ownership — PR #728 (2026-12-02)

- PR #728 merged to main as `0630f945dd366e27147133d69898e0d23636b280`; exact tested head `fee2887ff2a787413182a427f5fe5f79e308c195`.
- `SQLiteConsumerInbox.__init__` now rejects a caller-owned active SQLite transaction before assigning the connection or creating inbox schema/indexes. This prevents constructor `commit()` from committing unrelated caller work.
- The sentinel regression constructs the Unit-of-Work factory while idle, begins a caller transaction, writes a sentinel row, then verifies the inbox constructor fails without closing that transaction, changing `row_factory` or creating `platform_consumer_inbox`; caller rollback removes only the sentinel write.
- The Final Enterprise Batch explicitly includes `tests.test_platform_inbox`. Exact-head Final Enterprise Batch [46904253015](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904253015): **944 D01–D09 acceptance tests passed**; the explicit shared-platform incident/authorization/outbox/worker/inbox step passed **46 tests**. Activity Ledger [46904241419](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904241419) succeeded.
- A pre-existing commit-failure retry fixture was corrected to commit its parent-row setup before retrying through the inbox's idle-connection API. The production guard and fail-fast behavior were not weakened.
- No new inbox, schema version, event contract, permission, delivery behavior, provider, scheduler, production database or deployment. SQLite remains reference/development/test-only.

## 28. Shared recurring schedule store constructor transaction ownership — PR #729 (2026-12-02)

- PR #729 merged to main as `89a54892a021aaf4c08c6681d5b4f51121d42616`; exact tested head `b0606482fdfa16f756b9944a68da2ff32fdf744b`.
- `SQLiteRecurringScheduleStore.__init__` now rejects a caller-owned active transaction before changing `row_factory` or creating `platform_recurring_schedules` and `platform_schedule_control_actions`.
- The sentinel regression verifies the transaction remains open, the original row factory and sentinel data remain intact, neither schedule table is created and caller rollback removes only the sentinel write.
- The Final Enterprise Batch explicitly includes `tests.test_platform_schedule_store_port`. Exact-head Final Enterprise Batch [46904657181](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904657181): **944 D01–D09 acceptance tests passed**; the explicit shared-platform incident/authorization/outbox/worker/inbox/schedule-store step passed **49 tests**. Activity Ledger [46904590009](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46904590009) succeeded.
- No new schedule store, table, schema version, schedule/event contract, permission, scheduler behavior, provider, monitoring service, production database or deployment. SQLite remains reference/development/test-only.

**Next review note:** model configuration, candidate catalog, evaluation report and model research source stores remain separate existing records. Review each constructor and its direct callsites independently; do not combine their schemas or turn the four stores into one new database abstraction.


## 24. Final bounded W1 source/callsite audit — Group Mobile Telegram inbox (PR #746)

**Status:** bounded reference-path constructor transaction window closed; no production mobile composition identified.

- PR [#746](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/746) merged as `ab1c02eac2f512be449c1b1f7f0925306508bc7b`.
- `TelegramOwnerCommandGateway` receives the exact same SQLite connection as `SQLiteEventOutbox`. Its constructor creates `telegram_owner_inbox` and commits schema initialization.
- The bounded audit identified a caller-transaction hazard: a transaction could be started after outbox construction and before gateway construction; the gateway's constructor commit would then commit unrelated caller work.
- The constructor now rejects `inbox_connection.in_transaction` immediately after the exact-connection identity check and before assigning state or changing schema.
- The runtime `receive` operation remains unchanged: inbox deduplication marker and outbox publication still share one `BEGIN IMMEDIATE` transaction and one connection.
- Added a sentinel-row regression proving the constructor raises, preserves the caller's active transaction and its uncommitted sentinel row, and does not create `telegram_owner_inbox`.
- Focused workflow [46935471055](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46935471055) passed **12 tests, 0 failures, 0 errors** for the exact source/test/workflow blobs merged by PR #746.
- Bounded callsite search found the implementation, package export and unit-test usage; no production composition callsite was found. Keep mobile integration unactivated pending its own integration and operational gates.

This closes one named SQLite/reference constructor ownership window only. It does not establish a production Telegram adapter, production persistence, independent audit durability or W1 acceptance.


## 25. W1 1A persistence and transaction acceptance evidence matrix

**Overall status:** Partial — substantial provider-neutral contract and SQLite reference evidence exists; repository-wide adoption, production persistence and operational recovery are not accepted.

| Acceptance criterion | Current evidence | What the evidence establishes | Residual gap / status |
|---|---|---|---|
| Repository and Unit-of-Work transaction contract | Provider-neutral repository/Unit-of-Work contract and SQLite reference adapter (PR #585); transaction and rollback tests in PRs #681, #683, #685 and #694; `src/ai_group_platform/unit_of_work.py` | Explicit transaction owner, shared-connection composition, atomic commit/rollback and cancellation-like failure handling for tested reference paths | Not universal adoption; does not establish production multi-process or cross-database atomicity |
| Optimistic concurrency and independent connections | PRs #613/#614; repository concurrency conformance tests | Version/head compare-and-set semantics and independent-connection conflict behavior for covered repositories | Per-store adoption and production database concurrency semantics remain incomplete |
| Checksummed schema migrations | PR #611; 24-table Foundation registry inventory/adoption PR #654; `src/ai_group_platform/schema_migrations.py`; `SCHEMA_MIGRATION_AND_RECOVERY_CONTRACT.md` | Immutable ordered migration plans, checksum/history validation, runner-owned atomic apply, read-only verify, preflight and fail-closed drift/history behavior | Not every independently owned repository has a complete historical plan; production migration locking, online migration and operator forward-fix/rollback policy remain open |
| Cross-store transaction ownership and composition | Cross-Store Register PR #659; constructor/composition guards PRs #661, #668 and #669; shared Platform Outbox/worker/Consumer Inbox/schedule/model-store/D01 guards PRs #725–#735; Group Mobile gateway guard PR #746; `W1_1A_CROSS_STORE_ATOMICITY_BOUNDARY_REVIEW.md` (2026-12-03) | Identified transaction owners and bounded protections against constructors or composition roots committing caller-owned transactions; exact same-connection requirements are preserved where declared. The 1A review confirms local SQLite Unit-of-Work atomicity only; it does not establish multi-database/distributed atomicity or remote provider/witness inclusion. | Bounded source/callsite audit only; not a certification of every repository, production adapter or every call path |
| Commit failure, cancellation and retry recovery | PRs #681, #683, #685, #694, #703, #705, #707, #709, #711, #713, #715, #724 and #725–#746; focused tests recorded in their PRs | Local SQLite reference rollback, append-before-ack, retry/idempotency and cancellation-like failure behavior for named paths | No general proof of crash consistency across independent production stores; unknown external outcomes still require explicit reconciliation |
| Connection lifecycle, restart and unknown outcomes | Consumer Unit-of-Work and transaction-boundary contract; repository concurrency/idempotency contract; file-backed runtime restart test | Some connection ownership, retry, reopen and idempotency behavior is tested in the reference runtime | End-to-end restart/recovery across all independently owned stores and production adapters remains partial/open |
| Backup, restore and integrity | `src/ai_group_platform/backup.py`; `tests/test_platform_backup.py`; `tests/test_platform_runtime.py::test_file_backed_runtime_survives_backup_restore_and_reopen`; `W1_1A_BACKUP_RESTORE_PRODUCTION_ACCEPTANCE_REVIEW.md` (2026-12-03) | Local SQLite backup, SHA-256 verification, integrity check, restore/reopen and selected inbox/outbox state continuity; review records exact limits and restore acceptance questions. | No encrypted remote backup, independent retention, immutable/offline copy, trusted manifest custody, multi-store consistency, measured RTO/RPO, restore drill or production DR acceptance |
| Production persistence and cross-database atomicity | Provider-neutral ports and contracts only; no production database selected under #521 | Production choice remains intentionally uncommitted | Open — requires separate Owner decision, adapter conformance and operational evidence |
| Retention, durability, anti-rollback and acceptance | Related requirements are tracked separately under W1 1B/1C and Issue #521 | Boundaries and missing production evidence are explicit | Open — independent witness/history, authenticated receipts, anti-rollback, key custody, retention, restore/DR, runbooks and Owner acceptance are not satisfied by SQLite tests |

**Interpretation:** this matrix is an evidence inventory, not a pass certificate. SQLite is reference/development/test-only. W1 1A remains partial until per-store conformance and production/operational acceptance gaps are resolved. W1 1B independent witness/history and 1C workload-identity/key-custody obligations remain separate gates.


## 26. W1 1D draft Foundation audit/identity/recovery runbook

- Added `docs/implementation/W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md` as a provider-neutral draft covering witness outage, unknown prepare/finalize outcomes, outbox retry/dead-letter, recovery-source integrity conflicts, workload credential replay/revocation, and backup/restore.
- Defines incident coordinator, executor, evidence custodian, independent reviewer and Owner decision-maker separation; requires fresh Foundation authorization and exact scope for each action.
- Explicitly prohibits manual audit edits, sequence/head rollback, new intent identities after unknown outcomes, bypassing replay protection, and fallback to in-memory test doubles.
- Does not select production providers, define numeric RTO/RPO/retention/alert thresholds, or authorize live operations.
- **Status remains draft:** no production alert/on-call integration, independent witness/recovery source, key custody, restore drill or operational acceptance is claimed. W1 1D remains partial until the procedures are exercised and accepted in the approved environment.


## 27. TIA model-usage relay preflight read exception — GAP-06 (2026-12-02)

- PR [#768](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/768) merged as `54f4f22775edecdfe946d567d0f0c56060fbadb6`; exact tested head `634a68005762034b6252e20a61114eba42f63254`.
- The regression forces Foundation `list_audit_events` to raise during the initial deterministic-idempotency read. The relay propagates the exception, does not call `append_audit`, and leaves the source model-usage outbox row `PENDING`.
- Exact-head TIA Agent Runtime [46966585946](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46966585946): **171 passed**.
- Exact-head Final Enterprise Batch [46966585914](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46966585914): **974 passed, 0 failures, 0 errors, 0 skipped**.
- This is a test-only reference-path assurance. It does not prove production append durability, independent witness, complete authenticated history, receipt authenticity, anti-rollback or production recovery.
- Issue #521 and Phase 6 remain open; SQLite remains reference/development/test-only.



## W1 GAP-07 — committed Foundation append with unavailable confirmation read (2026-12-02)

- PR [#771](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/771) merged as `6f997f9e735ed42b35ac64d111c56da66fedc144`; exact tested PR head `1d3d8045ac1eb741c4cb5de6305cb2ae4ffa05ba`.
- Test-only regression in `tests/test_tia_model_usage_audit.py`: Foundation commits the deterministic event, the append response is lost, and the immediate confirmation read raises. The source outbox remains `PENDING`; retry confirms the committed immutable event, does not append again, and only then acknowledges the source.
- Exact-head TIA Agent Runtime [46971157223](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46971157223): **171 passed, 0 failures, 0 errors**.
- Exact-head Final Enterprise Batch [46971157615](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46971157615): **974 passed, 0 failures, 0 errors, 0 skipped**; audit baseline/idempotency and D01-D09 acceptance steps succeeded.

**Evidence limit:** reference relay test only. It does not prove production persistence, independent witness, complete authenticated history, cryptographic receipt verification, anti-rollback, production key custody, retention, disaster recovery, multi-process conformance or operational acceptance. Issue #521 remains OPEN; Phase 6 remains In Progress; SQLite remains reference/development/test-only.




## W1 GAP-08 — source outbox acknowledgement commit with lost response (2026-12-02)

- PR [#773](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/773) merged as `2166a05d75ca14742b791b8bcabf75eb92cfb789`; exact tested PR head `f973ea0ab6f510633c98b6a758a25ffb06609196`.
- Test-only regression in `tests/test_tia_model_usage_audit.py`: Foundation append succeeds; the source outbox acknowledgement transaction commits `DELIVERED`, but the commit response is lost and the relay call raises.
- The test verifies the persisted source row is `DELIVERED`, the Foundation event remains singular, and retry observes the delivered state and returns without appending again.
- Exact-head TIA Agent Runtime [46971990210](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46971990210): **171 passed, 0 failures, 0 errors**.
- Exact-head Final Enterprise Batch [46971990329](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46971990329): **974 passed, 0 failures, 0 errors, 0 skipped**; D01-D09 enterprise acceptance step passed.

**Evidence limit:** this is a test-only result for the SQLite/reference source acknowledgement path. It does not prove production cross-database atomicity, production durability, independent witness, complete authenticated history, receipt verification, anti-rollback, key custody, retention, disaster recovery or operational acceptance. Issue #521 remains OPEN; Phase 6 remains In Progress; SQLite remains reference/development/test-only.




## W1 GAP-09 — source acknowledgement commit failure before durability (2026-12-02)

- PR [#775](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/775) merged as `cdb2dd23fabbad827b71bd6fcbe084dd6bfe200a`; exact tested PR head `4f2a52ecbb009c3f72aa75b8d6278910b9da0160`.
- Test-only regression in `tests/test_tia_model_usage_audit.py`: Foundation append succeeds, the source acknowledgement UPDATE executes, but the source commit fails before durability.
- The test proves the source transaction is rolled back, the outbox remains `PENDING`, and a retry confirms the existing Foundation event without a duplicate append before acknowledging the source.
- Exact-head TIA Agent Runtime [46972599244](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46972599244): **171 passed, 0 failures, 0 errors**.
- Exact-head Final Enterprise Batch [46972599285](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46972599285): **974 passed, 0 failures, 0 errors, 0 skipped**; D01-D09 enterprise acceptance step passed.

**Evidence limit:** this is test-only evidence for the SQLite/reference source acknowledgement path. It does not prove production cross-database atomicity, production persistence, independent witness, complete authenticated history, receipt verification, anti-rollback, production key custody, retention, restore/DR or operational acceptance. Issue #521 remains OPEN; Phase 6 remains In Progress; SQLite remains reference/development/test-only.

## 28. TIA model-usage relay mixed batch failure isolation — GAP-10 (2026-12-02)

- PR [#777](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/777) merged to `main` as `aecef37af2be69b3861dda0b9edee6389504f6a4`; exact tested PR head `055b721a3493e30f77c11cd170d46ac56549aabd`.
- Test-only regression in `tests/test_tia_model_usage_audit.py`: a three-item `relay_batch` experiences a per-item Foundation append failure for the first event while later independent items still deliver.
- The test verifies `attempted_count=3`, `delivered_count=2`, the exact failed ID, one pending row, and two delivered rows. A later batch attempts only the pending row, delivers it once, and leaves three unique Foundation events with zero pending rows.
- Exact-head TIA Agent Runtime [46975404766](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46975404766): **171 passed, 0 failures, 0 errors**.
- Exact-head Final Enterprise Batch [46975404786](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46975404786): **974 passed, 0 failures, 0 errors, 0 skipped**; the one-shot D01-D09 enterprise acceptance step passed.
- Project Activity Ledger [46975404751](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46975404751) completed successfully; it is event capture, not a test suite.

**Evidence limit:** test-only evidence for per-item failure isolation and retry behavior in the SQLite/reference model-usage relay. It does not prove production cross-database atomicity, production persistence/durability, independent witness, complete authenticated history, receipt verification, anti-rollback, production key custody, retention, restore/DR or operational acceptance. Issue #521 remains OPEN; Phase 6 remains In Progress; SQLite remains reference/development/test-only.

**Next dependency-safe action:** continue the bounded W1 persistence/audit/identity failure-window review and reconcile the W1 1A/1B/1C/1D acceptance evidence. Keep TIA Discovery PR #744 deferred until Group W7 acceptance.

## 29. TIA reconciliation relay duplicate-ID read-back ambiguity — GAP-11 (2026-12-02)

- PR [#779](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/779) merged to `main` as `2d8332c4a0354f6a617e0a830d3e1e442e62e2a1`; exact tested PR head `42e970379891101804172f7e63b59fcdc855db74`.
- Bounded source fix in `src/tia/agents/reconciliation_outbox.py`: after an append exception, the relay now requires exactly one Foundation read-back record with the deterministic event ID and exact immutable event content. Zero matches, multiple same-ID matches or conflicting content remain unconfirmed.
- Regression in `tests/test_tia_reconciliation_outbox.py` returns the expected event plus a conflicting duplicate with the same event ID. The relay reports one failed event, zero delivered, and preserves the source outbox row as pending.
- Exact-head TIA Reconciliation Audit Outbox [46976511373](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511373): **15 passed**; includes the new duplicate-ID ambiguity regression.
- Exact-head TIA Reconciliation [46976511036](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511036): **73 passed**.
- Exact-head TIA Agent Runtime [46976511199](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511199): **171 passed**.
- Exact-head TIA Governed Provider Integration [46976511381](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511381): passed.
- Exact-head Final Enterprise Batch [46976511231](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511231): **974 passed, 0 failures, 0 errors, 0 skipped**; the one-shot D01-D09 acceptance step passed.
- Project Activity Ledger [46976511378](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46976511378) completed successfully; it is event capture, not a test suite.

**Evidence limit:** this is bounded correctness evidence for ambiguous read-back handling in the SQLite/reference reconciliation relay. It does not establish production read consistency, cross-database atomicity, independent witness acceptance, authenticated receipt verification, complete-history proof, anti-rollback, production persistence, key custody, retention, restore/DR or operational acceptance. SQLite remains reference/development/test-only. Issue #521 remains OPEN; Phase 6 remains In Progress; TIA Discovery PR #744 remains deferred until Group W7 acceptance.

**Next dependency-safe action:** reconcile the existing W1 review PRs and the 1B history-proof / 1C workload-credential / 1D operations findings with Architecture, Security and Operations. Continue only bounded, non-duplicative reference conformance work; do not add runtime APIs, cryptographic algorithms, key custody, numeric RTO/RPO/retention thresholds, production providers or activation before the applicable review and Owner decisions.

## 30. Durable SQLite test-witness PREPARE/FINALIZE unknown-response recovery — GAP-12 (2026-12-02)

- PR [#781](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/781) merged to `main` as `e1ce0620b42ca17cd74874a016f01964d275bd32`; exact tested PR head `f2915bfdb1b32e37767b2014447c3b5d5ee819c6`.
- Test-only extension in `tests/test_group_tool_audit_witness.py` exercises the SQLite durable *test adapter*: PREPARE commits but its response is lost; after database reopen the same PREPARED intent is found and the same request is safely retried.
- A parallel FINALIZE case commits the COMMITTED receipt/head but loses the response; after reopen the same receipt is returned and the stream head remains at sequence 1, with no second advance.
- Existing tests also cover prepared/committed restart, independent-connection prepare/finalize concurrency, one-winner stream ordering and independent stream heads.
- Exact-head Audit Witness [46977716637](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46977716637): **43 passed**.
- Exact-head Append Witness Protocol [46977716651](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46977716651): **72 passed**.
- Exact-head Final Enterprise Batch [46977716569](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/46977716569): **976 passed, 0 failures, 0 errors, 0 skipped**; D01-D09 acceptance step passed.

**Evidence limit:** this is a deterministic test-only SQLite witness-adapter conformance result. It does not establish independent production durability, separate failure-domain custody, authenticated cryptographic receipts, complete-history enumeration, anti-rollback, production key custody, retention, restore/DR or operational acceptance. The helper is defined in the test module and is not a production witness service. Issue #521 remains OPEN; Phase 6 remains In Progress; SQLite and in-memory witness components remain reference/development/test-only; TIA Discovery PR #744 remains deferred until Group W7 acceptance.

**Next dependency-safe action:** reconcile the existing W1 1B history-proof and 1D operations review drafts with Architecture, Security and Operations. Define the Foundation-to-witness event-class coverage and reconciliation boundary (matrix GAP-06/GAP-07) before any bridge runtime or production claim. Do not choose cryptographic algorithms, trust roots, providers, KMS/HSM, retention/RTO/RPO thresholds or production activation without the applicable review and Owner decisions.
## 31. W1 decision and acceptance matrix — review baseline (2026-12-03)

**Purpose:** consolidate decision ownership and acceptance evidence for the existing W1 audit/witness gaps without creating a parallel contract, runtime API, schema, service, or system of record. This matrix supplements §25 (W1 1A persistence evidence) and the canonical contracts/runbook listed below.

**Decision-state rule:** no item is Approved unless an authorized independent reviewer/Owner records the decision and its evidence. The current PR #761 review history contains assistant-authored inventory/review-agenda comments but no submitted Architecture/Security/Operations approval review. The current #455/#521 issue-comment history inspected for this refresh contains implementation/evidence updates, not an explicit approval of the decisions below. Therefore, statuses below are review states, not approvals.

| Item | Requirement / decision to resolve | Canonical source (reuse; do not duplicate) | Decision owner(s) | Evidence required for acceptance | Current status |
|---|---|---|---|---|---|
| Matrix GAP-06 — Foundation-to-witness event-class bridge | Approve the authoritative event classes across Foundation audit, Group Tool audit/witness and TIA source outboxes; assign source-of-record ownership for identity, canonical metadata, ordering/stream scope and delivery state; define exact event-to-intent/receipt mapping and payload/secret exclusions; define omission, duplicate/conflict, scope-mismatch and unknown-outcome handling. | Existing Foundation audit/outbox and Group Tool witness contracts; production witness contracts; TIA relay source contracts; PR #761 gap matrix. | Architecture + Security; Owner for unresolved scope/risk decisions. | Reviewed event-class coverage/mapping schedule; source/field ownership; threat and failure-boundary review; deterministic reference conformance cases for omission, duplicates, conflicts, scope mismatch and unknown outcomes; recorded decision and reviewer. | **Review required** — design only. Runtime bridge is blocked pending approval. |
| Matrix GAP-07 — cross-store completeness/reconciliation inventory | For every in-scope store, identify system of record/data owner, record/event classes and stable identity/scope, commit/ack boundary, independent failure/rollback domain, recovery source, witness/anchor evidence, retention/restore dependency, and completeness checks for missing, duplicate, reordered, stale or conflicting records. | This cross-store persistence register; INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md; existing outbox and witness contracts. | Architecture + Security; Operations validates recoverability; Owner accepts residual risk. | Reconciled store-by-store inventory linked to actual repositories/contracts; explicit boundary and recovery evidence per store; gap/incident classification; reviewer sign-off. | **Review required** — extend/reconcile existing register only; no parallel inventory/API. |
| Matrix GAP-08 — authenticated history proof / receipt | Decide and approve the proposed versioned history-proof capability: authenticated manifest, contiguous paginated history, page/range/count/root verification, authenticated final receipt and terminal high-water binding; keep it separate from the existing five-operation append-witness port unless an explicit architecture change is approved. | AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md (Proposed); PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md; existing five-operation AuditAppendWitnessStore boundary. | Architecture + Security; Owner for trust/failure-domain and production acceptance. | Explicit contract decision; normative field/canonicalization/version semantics; deterministic positive/adversarial conformance evidence; independently trusted verification material; approved production failure-domain design; restore/rollback evidence; explicit Owner acceptance. | **Review required** — contract remains Proposed; authenticated history claims and implementation are blocked. |
| Matrix GAP-09 — restore / checkpoint skew | Define how restore-source history, witness history, local chain and independently trusted monotonic checkpoint are compared; resolve stale backup, lower checkpoint, same-sequence/different-root, epoch transition and unknown checkpoint-write outcomes. | INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md; AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md; PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md; backup/restore contract. | Architecture + Security define trust/consistency; Operations defines exercise; Owner approves recovery authority and residual risk. | Approved recovery/checkpoint contract; stale/rollback/skew adversarial tests; independent checkpoint and recovery-source failure-domain evidence; witnessed restore/rollback drill; independent reviewer report and Owner decision. | **Review required** — recovery contract and production restore evidence are not accepted; implementation/cutover blocked. |
| Matrix GAP-10 — operations lifecycle / incident response | Assign service ownership, on-call/escalation and alert delivery; approve operator roles, fresh authorization and independent review; cover outage, unknown PREPARE/FINALIZE, dead-letter, manifest mismatch, rollback, restore cutover and reactivation. | W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md (Draft); AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md (Proposed); incident registry and existing outbox/operations records. | Operations + Security; Owner approves operational policy and reactivation. | Named service/on-call owners; approved alert routes and runbooks; role/separation-of-duties evidence; incident and restore-drill records; independent review; explicit reactivation decision. | **Review required** — runbook is Draft; production lifecycle/activation blocked. |
| W1 1B — history-proof contract decisions | Resolve the six Architecture questions and Security trust/key lifecycle questions recorded in PR #761 comment #7365238730; explicitly allocate history retrieval, cryptographic verification, trust-policy resolution and monotonic checkpoint custody. | AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md; PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md; PR #761 review agenda. | Architecture + Security; Owner for accepted trust boundaries and production risk. | Decision-by-decision disposition (Approved / Approved with changes / Blocked), reviewer identity, rationale, approved normative requirements, follow-up issue and conformance evidence. | **Review required** — no independent approval recorded in inspected PR review history. |
| W1 1D — runbook and operational decisions | Review role separation (incident coordinator, executor, evidence custodian, independent reviewer, Owner); identify actions requiring fresh authorization; approve incident/recovery/restore sequence, monitoring, alerting and escalation. Do not infer numeric RTO/RPO/retention/retry thresholds from drafts. | W1_FOUNDATION_AUDIT_IDENTITY_RECOVERY_OPERATIONS_RUNBOOK.md; AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md; existing incident/outbox records. | Operations + Security; Owner approves thresholds, residual risk and production reactivation. | Approved responsibility/authorization matrix; tested alert and escalation path; tabletop and technical restore exercises; evidence custodian/reviewer records; Owner acceptance. | **Review required** — draft procedure only; no completed production drill evidenced. |
| Phase 6 Recovery Source / Issue #455 | Separately approve the independent source retaining complete permitted payload-free event metadata, exact identity/scope, manifests, integrity and restore semantics; establish its independence from local DB/witness/checkpoint administration. | INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md (Owner gate #455); AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md; PR #761 GAP-07/GAP-09 dependencies. | Owner (gate #455), with Architecture, Security, Operations and Legal review as applicable. | Explicit Owner decision; approved source and administrative/failure domains; exact read/write/manifest/restore conformance; retention/legal-hold policy; independent restore and rollback exercises; operational monitoring and acceptance record. | **Blocked — separate #455 Owner gate remains open.** Do not treat W1 1B approval as satisfying #455. |

### Dependency and sequencing rules

1. Resolve Matrix GAP-06 and GAP-07 design/ownership before proposing or implementing any Foundation-to-witness runtime bridge.
2. Resolve Matrix GAP-08 and approve the history-proof contract before making authenticated complete-history or final-receipt claims.
3. Resolve Matrix GAP-09 against the approved recovery-source/checkpoint contract before restore/checkpoint implementation or restore cutover.
4. Complete Matrix GAP-10 Operations approval and required exercises before production activation or reactivation.
5. Issue #455 remains a separate Recovery Source/Operations Owner gate; closure or approval of another W1 row does not close it.
6. W1 1A persistence evidence in §25, W1 1B witness/history, W1 1C workload identity/key custody, W1 1D operations, Issue #521 and Phase 6 remain distinct acceptance obligations.
7. Test-only SQLite/in-memory evidence may support reference conformance only. It does not establish independent production durability, trust/key custody, independent failure domains, retention, restore/DR or operational acceptance.
8. Do not select cryptographic algorithms, trust roots, KMS/HSM, providers, credentials, numeric RTO/RPO/retention/SLO thresholds or production deployment/activation through this matrix. Each requires its own authorized decision and evidence.

**Review disposition format:** for each row, record Approved, Approved with changes, or Blocked, together with the authorized reviewer/Owner, date, rationale, evidence reference, residual risk and follow-up issue. Until that record exists, retain the status above. This matrix is a documentation-only decision register and does not authorize runtime work or production activation.


### W1 1A bounded design-review dispositions — 2026-12-03

- **Cross-store atomicity:** the named Unit-of-Work and TIA reconciliation/usage-overrun reference paths prove local atomicity only where participating repositories share one SQLite connection. The provider operation, independent audit destination/witness and later outbox acknowledgement are separate boundaries. No distributed transaction or production multi-database atomicity is established.
- **Backup/restore:** local file-backed SQLite backup, checksum/integrity verification and selected runtime state restoration are demonstrated. Encryption, remote/independent retention, trusted manifest custody, multi-store consistent recovery, filesystem directory-entry durability, immutable artifact handling, measured RPO/RTO and production restore drills remain open.
- Source-backed review notes are recorded in `W1_1A_CROSS_STORE_ATOMICITY_BOUNDARY_REVIEW.md` and `W1_1A_BACKUP_RESTORE_PRODUCTION_ACCEPTANCE_REVIEW.md`. They are technical review artifacts, not independent assurance, formal Architecture/Security/Operations approvals, or Owner acceptance.
- W1 1A remains **Partial**; Issue #521 remains **OPEN**. SQLite stays reference/development/test-only. No provider, distributed transaction mechanism, encryption/key custody, retention, runtime API/schema or production deployment is authorized.


## 12. TIA Agent/Runtime transaction and event-class matrix — current-main review 2026-12-11

**Review basis:** current-main source for `src/tia/agents/runtime.py`, `task_store.py`, `invocation_ledger.py`, `model_invocation_ledger.py`, `model_usage_governance.py`, `model_usage_audit.py`, `sqlite_reconciliation.py`, `sqlite_usage_overrun.py`, `reconciliation_outbox.py`, `src/ai_group_platform/usage.py`, and `src/ai_group_platform/unit_of_work.py`. This section classifies the reference implementation; it does not authorize a runtime migration or create a new source of record.

### 12.1 Composition and store ownership

| Component | State owned / source of record | Atomic boundary and exact composition | Classification |
|---|---|---|---|
| `SQLiteAgentTaskStore` | TIA task rows, leases, fencing generation, selected worker/attempt identity, append-only task-attempt events and task results | Task claim/transition owns its SQLite transaction. Constructor creates/updates schema and commits on an idle connection. The store is the lease validator consumed by fenced tool claims. | TIA runtime state; SQLite reference adapter; PostgreSQL migration blocked on preserving lease fencing and shared transaction composition. |
| `SQLiteTIAToolInvocationLedger` | Effect idempotency claim, payload/scope binding, terminal result and UNKNOWN/reconciliation state | `claim_fenced` requires the exact same SQLite connection as the task store, validates worker + attempt + fencing generation inside the same immediate transaction as the invocation claim. Downstream tool execution is outside that transaction. | Separate effect ledger; must remain distinct from task attempts and model attempts. No blind replay after uncertain outcome. |
| `SQLiteAgentCapabilityRepository` | Versioned Group-scoped AI-agent capability profiles used by governed workforce candidate resolution | Runtime composition requires its exact SQLite connection to be the task-store connection. Workforce resolution reads Foundation identity/assignment data and capability profiles; it is an eligibility snapshot, not a task claim or capacity reservation. | Separate workforce capability source; must remain aligned with Foundation identity and exact task scope. No PostgreSQL-compatible workforce composition is currently wired. |
| `SQLiteDiscoveryCandidateToolAdapter` | Business-scoped discovery candidate destination write | Requires task store, tool invocation ledger, trade-request repository and discovery-candidate repository to share one exact SQLite connection. It validates current worker/attempt/fencing generation and commits the candidate write under the same immediate transaction as destination checks; candidate natural key suppresses duplicate entities. | Concrete local INTERNAL_WRITE adapter, reference-only. Crash after candidate commit but before invocation completion leaves an ambiguous started invocation; reconcile, do not replay. No production runtime composition found. |
| `SQLiteModelInvocationLedger` | Model provider attempt lifecycle and attempt events | Create/transition writes the attempt and its event atomically in its own transaction. Constructor commits schema. Routed runtime requires the exact same connection as its model usage guard. | Separate model-effect ledger; not a quota ledger and has no Foundation outbox of its own. |
| `SQLiteModelUsageGuard` | LOCAL/FREE Business-scoped policy, reservations, lifecycle events and `tia_model_usage_audit_outbox` | Reservation + lifecycle event + payload-free outbox row commit atomically in the source DB. Constructor creates/updates schema and commits. | Separate quota state machine; do not combine with provider spend accounting. |
| `SQLiteModelUsageAuditOutboxRelay` | No master state; transport only | Resolves/fixes Foundation actor in the source outbox, builds a payload-free allowlisted event, append-or-confirms exact immutable Foundation content, then acknowledges the source row in a separate transaction using PENDING→DELIVERED compare-and-set. | Two-transaction relay; Foundation append is not source-DB atomicity or independent witness acceptance. |
| `SQLiteProviderUsageGuard` (`src/ai_group_platform/usage.py`) | Business-scoped provider usage reservations, spend/quota lifecycle and `provider_usage_audit_outbox` | Reserve/settle and the corresponding source outbox event are one transaction when an audit envelope is supplied. It is a Group platform store consumed by TIA, not a TIA model quota store. | Separate provider usage control; keep its policy and approval semantics intact. |
| `SQLiteTIAReconciliationStore` | TIA reconciliation cases and `tia_reconciliation_audit_outbox` | Resolution coordinates reconciliation case + exact tool invocation state + provider reservation settlement/release + reconciliation outbox in one immediate transaction. Enforces exact connection identity with invocation ledger and provider usage guard. Constructor uses `executescript`, which can implicitly commit. | TIA settlement transaction owner; PostgreSQL cutover requires all participants on one transaction boundary or a separately approved protocol. |
| `SQLiteTIAUsageOverrunStore` | Owner-approved provider-usage overrun cases; shares reconciliation audit outbox | Settlement coordinates overrun case, invocation, usage state and outbox; revalidates Foundation approval inside the transaction. Constructor also uses `executescript`. | Separate overrun state machine; same reconciliation transport, not the provider reservation ledger. |
| Foundation registry / capability / approval repositories | Canonical Foundation identity, workforce, capability, approval and `audit_events` state | Strict workforce runtime composition requires Foundation repository, capability profile repository, task store and tool invocation ledger to share the exact SQLite connection. Overrun approval revalidation also requires Foundation approval repository to share the exact settlement connection. | Current reference topology is a single-connection composition. A PostgreSQL TIA store plus separate SQLite Foundation store cannot satisfy these existing identity checks or atomicity assumptions. |
| `RepositoryUnitOfWorkFactoryPort` / PostgreSQL UoW | Transaction lifecycle and named repository composition | PostgreSQL UoW validates every registered repository exposes the exact same psycopg connection and reports COMMITTED / ROLLED_BACK / UNKNOWN. It does not bridge different connections/databases or convert a Foundation SQLite repository into a PostgreSQL participant. | Useful local transaction owner only; not a distributed transaction coordinator. |

### 12.2 Event classes — do not collapse into one generic outbox

| Event class | Source transaction | Destination / transport | Identity and acknowledgement rule |
|---|---|---|---|
| Task attempt lifecycle | Task/attempt state and append-only attempt event are written by the task store's transaction. | Local TIA task history; no Foundation relay implied. | Task/attempt/fencing identity is authoritative for lease history. It is not a tool audit or model usage event. |
| Tool invocation/effect lifecycle | Invocation claim/state/result is owned by the tool invocation ledger; fenced claim shares the task-store connection and transaction. | Local TIA invocation ledger; payload-free tool audit uses its separately injected sink. | Exact task + tool ref + idempotency key + scope + payload digest. UNKNOWN requires reconciliation; never infer safe replay from a timeout. |
| Model invocation lifecycle | Model attempt row and lifecycle event commit together in the model invocation ledger. | Local TIA model-attempt history. | Attempt ID and task idempotency identity; states after possible provider entry remain non-replayable until reconciled. |
| LOCAL/FREE model usage audit | Reservation + model usage lifecycle event + model-usage outbox row commit together. | Foundation `audit_events` through `SQLiteModelUsageAuditOutboxRelay`. | Source outbox ID maps to deterministic Foundation event ID; exact immutable event read-back required after uncertain append; source acknowledgement occurs only after confirmation. Prompts, outputs, tokens and costs are excluded by the relay allowlist. |
| Provider usage audit | Provider reservation/settlement and provider-usage outbox row commit together when the audit envelope is supplied. | Foundation `audit_events` through `ReconciliationOutboxRelay`. | Deterministic event ID; append-or-confirm; acknowledge source only after exact event confirmation. This is provider usage, not LOCAL/FREE model quota. |
| Reconciliation decision audit | Reconciliation/overrun decision and reconciliation audit outbox row commit with the invocation and usage state changes. | Foundation `audit_events` through the reconciliation relay. | Deterministic event ID binds case/action/evidence digest. Acknowledgement is a later source transaction. It is distinct from provider usage and model usage event classes. |
| Foundation authorization / approval / workforce audit | Foundation repository transaction owns canonical Foundation mutation + audit append where that repository contract applies. | Foundation `audit_events`; no automatic witness inclusion is established by TIA relay success. | Foundation event identity and scope remain Foundation-owned. No universal Foundation-event-to-witness bridge is evidenced. |
| Group Tool audit / witness | Separate Group Tool audit chain and PREPARED→local append→COMMITTED witness protocol. | Group Tool witness/anchor contracts. | Separate schema, stream and trust boundary; cannot be treated as proof that Foundation `audit_events` or all TIA source events were witnessed. |

### 12.3 Failure and acknowledgement matrix

| Failure window | Existing reference behavior/evidence | Required invariant for PostgreSQL design |
|---|---|---|
| Fenced tool claim races with lease renewal/reassignment | Exact task-store connection; lease is revalidated inside the same immediate transaction as invocation claim. | Keep lease read + fencing comparison + unique invocation claim atomic on one transaction owner; stale worker/attempt/generation must fail before effect. |
| Provider/tool call may have executed but response is lost | Invocation state transitions to `outcome_unknown`; reconciliation is required. | Preserve immutable invocation key and UNKNOWN state. Never replay the provider/tool effect merely because DB or caller acknowledgement is unknown. |
| Model invocation may have reached provider | Model attempt records execution/uncertain states; a prior attempt outside safe pre-execution terminal states blocks retry. | Preserve attempt identity and no-blind-replay semantics separately from quota reservations. |
| Source outbox transaction commits but response is lost | Source state can be reread by stable source ID; model relay validates already-DELIVERED event reference. | Return UNKNOWN until exact source-row read-back proves PENDING or DELIVERED with the same destination event identity. |
| Foundation append commits but response is lost | Relays use deterministic event IDs and exact immutable event read-back; unavailable, duplicate or conflicting matches remain unconfirmed. | Do not append under a new ID. Require destination read-after-unknown contract and exact event match before source acknowledgement. |
| Foundation append succeeds; source acknowledgement fails | Source row remains pending; retry confirms the same Foundation event before acknowledgement. | Source ACK is a separate idempotent transition; no distributed atomicity claim. |
| Source acknowledgement commits but response is lost | Model relay uses PENDING→DELIVERED CAS and validates terminal Foundation event reference on retry; reconciliation uses deterministic event identity and source state. | Exact source read-back must resolve the ACK outcome; a delivery count alone is not proof of destination completeness. |
| Foundation read-back is unavailable, incomplete, duplicate or conflicting | Relay leaves the source event pending / reports failure; exact-match ambiguity is rejected. | Keep UNKNOWN/pending; do not acknowledge, discard, rewrite identity or blindly replay. Quarantine/incident ownership remains a separate approved contract. |
| UoW COMMIT acknowledgement is unknown | PostgreSQL UoW exposes UNKNOWN when transaction outcome cannot be proven. | Reconcile by stable operation identity and exact read-back; do not infer rollback or retry non-idempotent effects. |
| Foundation audit exists but witness/recovery record is missing | Existing TIA relay success only proves Foundation append/confirmation. The current reviewed paths do not establish a complete Foundation-to-witness bridge. | Keep witness coverage, receipt verification and independent recovery as explicit W1/#521 gates; do not report fully witnessed or production-audited. |

### 12.4 Runtime cutover decision

**Decision for this work package: NO Agent/Runtime PostgreSQL cutover yet.** This is a source-backed technical boundary, not a request to pause all independent TIA business-repository work.

A cutover is blocked until all of the following are demonstrated without weakening existing contracts:
1. A provider-neutral transaction composition for task lease + tool invocation claim that preserves exact fencing and one-winner semantics.
2. A compatible Foundation workforce/identity/capability/approval access boundary. The present strict reference composition checks exact shared SQLite connection identity; the accepted PostgreSQL UoW only composes exact shared PostgreSQL connections.
3. Explicit ownership and transaction boundaries for model invocation, model quota, provider usage, reconciliation and overrun. These remain distinct state machines and event classes.
4. Durable source outbox + destination append-or-confirm + explicit source ACK/read-back semantics for each relay, including UNKNOWN and duplicate/conflict behavior.
5. A separately reviewed Architecture/Security disposition for the existing W1 GAP-06/GAP-07 event-class coverage and cross-store completeness contracts before any Foundation-to-witness bridge or production claim.
6. PostgreSQL 17 + SQLite conformance and fault-injection coverage for the exact composition, followed by the existing TIA and Enterprise acceptance suites.



### 12.5 Additional runtime dependency and deployment census

- The governed workforce path also depends on `SQLiteAgentCapabilityRepository` (`src/group_operating_systems/workforce/agent_repository.py`) on the exact task-store connection. `TIAWorkforceCandidateResolver` reads Foundation employee/identity/assignment state plus the Group capability profile; it produces candidate eligibility only and does not reserve capacity or claim a task.
- `SQLiteDiscoveryCandidateToolAdapter` (`src/tia/discovery/tool_adapter.py`) is a concrete local `INTERNAL_WRITE` destination adapter. Its task store, tool invocation ledger, TIA Trade Request repository and Discovery Candidate repository must share one exact SQLite connection. It revalidates the task worker/attempt/fencing generation and writes the candidate within that transaction. The adapter's own contract warns that a crash after candidate commit but before invocation completion leaves an ambiguous started invocation that must be reconciled, not replayed.
- The current capability assessment records the Agent runtime as a partial reference composition: no non-test production TIA runtime composition was identified. `build_tia_agent_runtime` is a composition helper; it does not start workers, select a model, or activate tools. Therefore the accepted repository adapters must not be represented as a deployed PostgreSQL Agent runtime.

**Safe conclusion:** business-domain TIA PostgreSQL repositories already merged remain accepted; Agent/Runtime stores remain SQLite reference adapters until the above transaction and Foundation boundary is resolved. No schema was applied to Supabase or production, no runtime was activated, and no provider/outreach/Telegram action is enabled by this review.


## 13. Provider-neutral Foundation workforce read port — PR #1364

Merged PR #1364 (`49a75270bec4f8a1c2b3f7d5228883366e93cbce`) introduces `FoundationWorkforcePort` and `RepositoryFoundationWorkforceAdapter` in `src/tia/agents/foundation_workforce_port.py`. TIA's governed workforce candidate resolver now obtains immutable employee/identity facts through the port rather than directly reading Foundation repository dictionaries. The repository-backed adapter also owns the exact Group/Company/Business assignment hierarchy and uniqueness check; the existing principal-reference and assignment collaborators delegate through it.

**Validation:** TIA Agent Runtime workflow passed **172 tests**; Final Enterprise Batch Acceptance passed **1,034 tests, 0 failures, 0 errors, 0 skips**. The initial CI attempt exposed lightweight identity fixtures without `identity_id`; the adapter was corrected to tolerate the optional fixture attribute, and the successful CI run is for the corrected PR head.

**Boundary:** This is a read-port extraction and SQLite/reference adapter, not a Foundation PostgreSQL adapter, cross-store transaction coordinator, or runtime cutover. Existing strict shared-SQLite connection composition remains unchanged. The Foundation auth/session/audit and approval repositories still have to be composed with TIA on one proven transaction boundary before PostgreSQL runtime use. No schema, permissions, D03, Supabase or production changes occurred.


## 14. Foundation workforce port composition — PR #1366

Merged PR #1366 as `ad2a34a5428f015f46f68d0da56a9b85d624a8fc`.

The follow-up removes TIA candidate resolution's remaining direct dependency on the Foundation repository object:

- `FoundationWorkforcePort` now includes a caller-transaction `refresh_read_model` operation. The repository-backed adapter refreshes its cached read model only when the caller's connection is already inside a transaction; if a transactional reference adapter cannot refresh, it fails closed.
- `TIAWorkforceCandidateResolver`, principal-reference resolution and exact assignment verification consume the port. Repository dictionary and refresh mechanics remain inside `RepositoryFoundationWorkforceAdapter`.
- `AgentCapabilityProfilePort` defines the capability-profile and capacity operations required by governed claims, without typing the resolver to the SQLite concrete repository.
- `build_tia_agent_runtime` composes one Foundation workforce port and preserves the existing exact shared SQLite connection checks for Foundation, task store, capability profiles and tool invocation ledger.
- The TIA Agent Runtime workflow now executes the Foundation workforce port contract tests, including caller-owned refresh, no transaction ownership, and fail-closed missing-refresh behavior.

**Exact-head validation:** TIA Agent Runtime workflow run [48814781490](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781490) passed **181 tests**. Final Enterprise Batch Acceptance run [48814781517](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781517) passed **1,034 tests, 0 failures, 0 errors, 0 skips**. Project Activity Ledger run [48814781404](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48814781404) succeeded.

**Boundary:** this is a provider-neutral port/composition improvement using the SQLite reference adapter. It does not add a Foundation PostgreSQL adapter, a cross-store transaction coordinator, a PostgreSQL Agent/Runtime store, or a runtime cutover. It does not change authorization permissions, Foundation audit contracts, approval rules, schemas, W1 evidence policy, or production state. The separate Foundation authorization/session/approval transaction composition and W1 GAP-06/GAP-07 Architecture/Security gates remain open under #1358/#521.


## 15. Foundation usage-overrun approval transaction port — PR #1368

Merged PR #1368 as `95dc237167696398266852c36ab436c61bce0eed`.

The TIA Owner-approved provider usage-overrun settlement path now consumes `FoundationProviderUsageOverrunApprovalPort` rather than reading the Foundation approval repository directly:

- The port exposes the exact connection identity, current approval-artifact lookup and live verification operations.
- `RepositoryFoundationProviderUsageOverrunApprovalAdapter` owns repository-specific access and refreshes the Foundation read model before returning an artifact. It fails closed if the read model cannot be refreshed, and binds the verifier to the exact same repository instance.
- `FoundationOwnerFinancialApprovalVerifier` uses the port for initial verification and settlement-time revalidation and exposes the port connection as its transaction-participant identity.
- SQLite reconciliation and usage-overrun stores validate that participant connection against the exact TIA settlement connection. Legacy test/reference revalidators retain a repository-connection fallback.
- The existing Foundation verifier owns a bounded read transaction when called independently; when settlement already owns the shared transaction, it reuses that transaction for the live approval snapshot.

**Exact-head validation:** TIA Agent Runtime workflow run [48816645131](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645131) passed **204 tests**; TIA Reconciliation run [48816645123](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645123) passed **79 tests**; Final Enterprise Batch Acceptance run [48816645246](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645246) passed **1,034 tests, 0 failures, 0 errors, 0 skips**; Project Activity Ledger run [48816645043](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48816645043) succeeded.

**Boundary:** this is a provider-neutral approval transaction-participant port with the existing SQLite Foundation adapter. It does not add a Foundation PostgreSQL adapter, cross-store PostgreSQL coordinator, or Agent/Runtime PostgreSQL cutover. Workload authentication/session composition remains a separate boundary; W1 GAP-06/GAP-07 and Architecture/Security gates remain open. No approval authority, permission, schema, audit event class, provider spend or production behavior changed.


## 16. Foundation workload authorization port — PR #1370

Merged PR #1370 as `c9cc9e4aa97974d7af2f1589a0d4c1460ef5ddc4`.

TIA's task/tool capability authorizer, model-usage actor resolver and provider-usage-overrun authorizer now depend on the provider-neutral `FoundationWorkloadAuthorizationPort` rather than importing or typing against the concrete `FoundationApplication` class. The port covers exactly three Foundation-owned operations: workload credential authentication, exact-scope permission checking and temporary-session revocation. The existing Foundation Application Service satisfies the port structurally; no replacement authorization implementation was introduced.

The TIA composition validates the three required methods and routes all auth/session operations through the port. Existing behavior remains: fresh short-lived credential retrieval, worker/employee binding, exact Group/Company/Business scope, per-capability Foundation permission checks, and mandatory temporary-session revocation (revocation failure still denies execution).

**Exact-head validation:** TIA Agent Runtime workflow run [48817428257](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428257) passed **206 tests**; Final Enterprise Batch Acceptance run [48817428192](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428192) passed **1,034 tests, 0 failures, 0 errors, 0 skips**; Project Activity Ledger run [48817428218](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48817428218) succeeded.

**Boundary:** this is an application-service port, not a transaction coordinator. Credential replay consumption, session creation/audit, permission checks and session revocation retain their existing Foundation transaction ownership. It does not assert atomicity with task claim or tool invocation, and it does not add a Foundation PostgreSQL adapter or Agent/Runtime cutover. W1 GAP-06/GAP-07 remains separate and open. No permission, audit class, schema, approval authority, provider or production behavior changed.


## 17. Provider-neutral AgentTaskStore port — PR #1372

Merged PR #1372 as `78a0e6bd2cca1e31714d6e5aea1ccf028f871fc3`.

- Added the `AgentTaskStore` protocol for task enqueue, lease claims/renewal, completion/retry/review/dead-letter transitions, exact attempt/lease validation, read-back and append-only attempt history.
- `SQLiteAgentTaskStore` now exposes a provider-neutral `.connection` property while retaining `.db` for compatibility.
- `TIAAgentTaskWorker` depends on the protocol rather than the SQLite concrete class.
- `ToolInvocationLedger.claim_fenced` types its lease validator against the protocol and prefers its exact `.connection` identity, retaining the legacy `.db` fallback.
- A structural test proves that the fenced tool-effect claim accepts a lease validator exposing only the provider-neutral connection and exact attempt-validation contract.

**Exact-head validation:** TIA Agent Runtime run [48818679121](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679121) passed **230 tests**; Governed Tool Broker run [48818679199](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679199) passed **54 tests**; Governed Provider Integration run [48818679152](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679152) passed **72 tests**; Final Enterprise Batch Acceptance run [48818679314](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679314) passed **1,034 tests, 0 failures, 0 errors, 0 skips**; Project Activity Ledger run [48818679254](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48818679254) succeeded.

**Boundary:** this is a provider-neutral port plus SQLite reference conformance. It does not add PostgreSQL task/attempt persistence or PostgreSQL tool invocation ledger adapters. It does not change task lifecycle semantics, effect idempotency, UNKNOWN handling, or authorize Agent/Runtime cutover. Strict governed PostgreSQL composition still requires Foundation workforce and capability-profile participation on the exact transaction connection and the open W1 gates.


## 17. PostgreSQL Foundation identity binding and session adapters — PR #1385

PR #1385 merged as `70868e78542a676c5a8b5e076184f8d4f6251e2e`.

- Added `PostgreSQLIdentityBindingStore` and `PostgreSQLIdentitySessionStore` in `src/group_foundation/postgres_identity_stores.py`, exported from `group_foundation`.
- Both stores use the shared checksummed PostgreSQL migration runner. Identity binding verification checks the exact six-column shape, data types/nullability/default, composite issuer/subject primary key, unique principal/employee constraints, and absence of foreign keys. Session verification checks the exact ten-column shape, defaults, primary key, exact principal/expiry index shape and index count, absence of foreign keys/triggers, and row invariants.
- The session migration preserves the additive `csrf_token_digest` adoption path. Legacy sessions receive an empty digest; existing session resume policy remains fail-closed as before.
- CRUD methods never commit or roll back. Schema apply requires an idle connection; an already-applied schema is read-only verified inside a caller-owned transaction. This is an adapter contract, not proof that Foundation and TIA are composed on one connection.
- Disposable PostgreSQL 17 conformance run [48887555693](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555693): **376 passed**. Final Enterprise Batch Acceptance run [48887555576](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555576): **SUCCESS**. Project Activity Ledger run [48887555666](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48887555666): **SUCCESS**.

**Boundary at PR #1385:** no OIDC/JWT verifier, credential issuance, permission policy, session lifecycle policy, workforce/capability store, runtime composition or cutover was added. The separate Foundation audit participant is recorded in §18 / PR #1386. SQLite remains the active reference adapter. Production persistence and W1/W0/#521 gates remain separate.


## 18. PostgreSQL Foundation audit transaction participant and atomic scope authorization writes — PR #1386

PR #1386 merged as `d2bcf026793a284dd9d7dd795edb2169a90d8dd3`.

- Added `PostgreSQLFoundationAuditStore` as a caller-managed audit transaction participant. It preserves the SQLite baseline's ten columns, nullable `event_id` and `correlation_id`, one unique event-ID index, no foreign keys and no triggers. It does not claim a typed append receipt, exact-event read-back, stable retry identity or complete-history proof.
- Exposes the exact psycopg connection and a transaction context that owns an idle-connection transaction or joins an outer transaction through a savepoint. Conformance proves the audit append commits/rolls back with another repository participant on the same exact Unit-of-Work connection.
- Authorization success/denial audit appends now use the repository transaction boundary. Scoped permission grant/revoke state changes and their audit append now execute inside one repository transaction. This closes the previously documented SQLite append-rejection / append-then-error split outcome for repository adapters whose transaction context provides rollback.
- Updated EC-02 tests prove that audit rejection or append-then-error rolls back both the grant/revocation mutation and the corresponding audit row. No permission key, Owner authority, scope matching rule or identity policy changed.
- PostgreSQL 17 conformance: **397 passed** (run [48888337696](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337696)). Final Enterprise Batch Acceptance succeeded (run [48888337648](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337648)); Project Activity Ledger succeeded (run [48888337672](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48888337672)).

**Remaining boundary:** D02 append acknowledgement/read-back remains unaccepted and unimplemented. No PostgreSQL Foundation authorization-read snapshot, workforce/capability stores, full RegistryRepository, FoundationApplication runtime composition, cross-store audit relay, Agent/Runtime cutover, W1 acceptance or production readiness is implied.


## 19. Provider-neutral scoped authorization read snapshot — PR #1388

PR #1388 merged as `debaf5464e96ee5ae197c8336e431d4460188863`.

- Added `FoundationAuthorizationReadPort` and immutable `ScopeAuthorizationSnapshot`. The contract is read-only: it returns scope hierarchy, permission definition, actor workforce existence, assignments/roles/departments, role-permission mappings, scoped/legacy grants, identity state and exact-scope Owner approval facts. It does not decide or grant permissions.
- `InMemoryRegistryRepository` now implements a deterministic reference snapshot; `SQLiteRegistryRepository` inherits that reference implementation. `ScopedAccessMixin.require_scope` evaluates the unchanged authorization rules from that snapshot.
- The port contract requires a coherent one-snapshot result and deterministic collection ordering. This PR does not yet provide a PostgreSQL snapshot adapter or prove PostgreSQL authorization reads.
- Exact-head PostgreSQL conformance workflow [48889044768](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044768): **399 passed**. Final Enterprise Batch Acceptance [48889044790](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044790): **SUCCESS**. Project Activity Ledger [48889044796](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48889044796): **SUCCESS**.

**Next:** implement the PostgreSQL read adapter against canonical Foundation Group/Company/Business/workforce/permission/approval tables, then migrate the required workforce and capability stores. Preserve one coherent authorization snapshot and exact same-connection Unit-of-Work. No permission catalogue or Owner authority changes.


## 20. PostgreSQL Foundation scoped-authorization read adapter — PR #1390

PR #1390 merged as `eb4953606f499a4ea4fa8f4e39986ea08ef897d8`.

- Added `PostgreSQLFoundationScopedAuthorizationStore` implementing the read-only `FoundationAuthorizationReadPort` over canonical Foundation table names: Groups, Companies, Businesses, Departments, Employees, Job Roles, Assignments, Principal Identities, Permission Catalogue, Role Permission Grants, Individual Grants, Scoped Grants, Business Approvals and Scoped Approvals.
- The checksummed schema baseline verifies exact column order/names/types/nullability, exact key/FK definitions and index counts, and absence of unexpected triggers. Composite foreign keys enforce Group/Company/Business hierarchy for assignments, mappings and scoped grants.
- Each authorization snapshot is returned by one SQL statement (one MVCC statement snapshot), with deterministic JSON aggregation. If the connection is idle, the adapter owns only the read transaction; inside a caller transaction it does not commit/rollback. The same exact psycopg connection also owns the Foundation audit participant.
- The existing `ScopedAccessMixin` policy remains the decision-maker; the adapter only returns facts. PostgreSQL integration tests exercise AccessController success/denial, Owner-reserved approval, inactive identity, exact scope, hierarchy constraints, caller rollback and audit append rollback.
- Exact-head PostgreSQL 17 conformance [48890088151](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088151): **407 passed**. Final Enterprise Batch Acceptance [48890088059](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088059): **SUCCESS**. Project Activity Ledger [48890088119](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48890088119): **SUCCESS**.

**Boundary:** this is a read adapter plus canonical schema baseline, not a full PostgreSQL Foundation RegistryRepository/write path. No SQLite-to-PostgreSQL data migration, FoundationApplication composition, Foundation workforce write stores, TIA runtime cutover, W1 acceptance or production readiness is claimed. SQLite remains active reference.


## 21. Group PostgreSQL Agent Capability Repository — PR #1392

PR #1392 merged as `8c9236ce216d4cdea1c08e4796a2bae0a0db09f3`.

- Added `PostgreSQLAgentCapabilityRepository` for Group-owned capability profiles, immutable profile-version history and task-slot reservations. It reuses the SQLite reference repository's pure JSON codec and preserves record semantics.
- All operations are caller-transaction-owned; exposes exact psycopg connection for Unit-of-Work enlistment. Migration verification checks exact column order/types/nullability, key/index counts, absence of foreign keys/triggers and fails closed on drift.
- `save` and `reserve_task_slot` lock the employee profile row. Concurrent reservations serialize per employee; task-ID uniqueness prevents a task from being silently reassigned while active. Tests cover capacity, idempotency, release/re-reserve, conflicts, immutable identity/scope, optimistic versions and active-reservation restrictions.
- Same-connection UoW tests prove profile changes and Foundation audit append commit or roll back together.
- PostgreSQL 17 conformance [48891043852](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043852): **416 passed**. Final Enterprise Batch Acceptance [48891043882](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043882): **SUCCESS**. Project Activity Ledger [48891043836](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891043836): **SUCCESS**.

**Boundary:** capability profiles are now PostgreSQL-persistable, but no PostgreSQL Foundation workforce write RegistryRepository, full RegistryRepository, FoundationApplication runtime composition, SQLite data migration, TIA Agent Runtime activation, W1 acceptance or production cutover is claimed.


## 22. PostgreSQL Foundation Workforce Port — PR #1393

PR #1393 merged as `607b4b2b8cb852512d5c4a9d73a1759a5aa6e899`.

- Added `PostgreSQLFoundationWorkforcePort` implementing the existing read-only provider-neutral Foundation workforce port over the canonical PostgreSQL tables from PR #1390.
- Reads employee workforce type and registered principal identities; stable principal resolution fails closed unless exactly one identity exists.
- Verifies exactly one active assignment at the exact Group/Company/Business scope and allowlisted role, with hierarchy joins and active assignment status. Missing employee, wrong scope/role, inactive assignment or duplicate matching assignments do not qualify.
- Standalone reads own short read transactions; calls inside a caller transaction do not commit/rollback. The port exposes the exact psycopg connection.
- Updated `PostgreSQLAgentCapabilityRepository` standalone read methods to close their own read transactions while joining a caller Unit-of-Work.
- Conformance: **422 passed** (PostgreSQL run [48891536780](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891536780)). TIA Agent Runtime [48891536676](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891536676), Final Enterprise Batch [48891536697](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891536697), and Project Activity Ledger [48891536695](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48891536695) all succeeded.

**Boundary:** this is read-only workforce access. No full RegistryRepository/Application composition, SQLite data migration, TIA runtime cutover, W1 acceptance or production readiness is claimed. PR #1394 subsequently proves one same-connection UoW across identity binding/session, authorization snapshot, audit, workforce repository/read port and Group capability store.


## 23. PostgreSQL Foundation workforce and authorization write repository — PR #1394

PR #1394 merged as `c4142b2ae55806c9122203f5a8ca741da7dfc320`.

- Added bounded `PostgreSQLFoundationWorkforceRepository` writes for Group/Company/Business, Departments, Employees, Job Roles, Assignments, Principal Identities, Permission Catalogue, Role Permission Grants, individual/scoped grants and Group/Company/Business approvals.
- Added provider-neutral repository getters and moved scoped grant/revoke precondition reads inside the same transaction as the mutation and audit append. PostgreSQL getters take key/share/update locks where required to prevent stale scope, permission or grant facts during the write.
- Exact-scope hierarchy is enforced by canonical composite FKs. SQLSTATE duplicate/missing-parent failures are translated to Foundation domain errors.
- Same-connection UoW conformance now covers identity binding, identity session, authorization read store, audit, Foundation workforce write repository/read port and Group capability profile store in one transaction. Commit and coordinated rollback were both tested.
- PostgreSQL 17 conformance [48892699552](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48892699552): **429 passed**. Final Enterprise Batch Acceptance [48892699649](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48892699649): **SUCCESS**. Project Activity Ledger [48892699709](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48892699709): **SUCCESS**.

**Boundary:** this is still a bounded workforce/authorization repository, not the full `RegistryRepository` or `FoundationApplication`. Evidence records, decisions, policies, audit listing and remaining Foundation services still require PostgreSQL persistence/composition. No SQLite data migration, runtime cutover, W1 acceptance or production readiness is claimed.


## 24. PostgreSQL Foundation legal, reporting and approval-governance records — PR #1395

PR #1395 merged as `109a0b574476d1f4bc8b5434e458dbce7241cb72`.

- Added caller-owned PostgreSQL persistence for `LegalEntity` and `ReportingRelationship`, with parent, duplicate and self-reporting integrity checks.
- Added `ApprovalAuthorityRule` create/update, Business/Company/Group approval-request create/update, and approval-verification snapshot reads covering request, approval, permission catalogue entry, scoped authority rules and Owner employee identities.
- Company-scoped approval requests now enforce exact Company/Group linkage through a composite foreign key.
- Composed the governance store into the bounded PostgreSQL Foundation workforce repository and exported it.
- Same-connection UoW rollback was tested across governance records, workforce, identity binding/session, capability profile and Foundation audit.
- PostgreSQL 17 conformance [48921628449](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48921628449): **433 passed**. Final Enterprise Batch Acceptance [48921628360](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48921628360): **SUCCESS**. Project Activity Ledger [48921628446](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48921628446): **SUCCESS**.

**Boundary:** this does not implement the full Foundation `RegistryRepository` or `FoundationApplication`. Permission catalogue update and ProviderUsageOverrunApproval persistence remain, followed by full FoundationApplication composition and provider-neutral contract acceptance. No SQLite data migration, runtime cutover, W1 acceptance or production readiness is claimed.


## 25. PostgreSQL Foundation evidence, decision, policy and audit-history records — PR #1396

PR #1396 merged as `e21aee9efffab72ff49d9321e652adc457bfea16`.

- Added caller-managed PostgreSQL EvidenceRecord metadata persistence and read-back. Source/content identity, uploader and digest metadata remain immutable; only verification status/time/note can be updated. Content bytes remain outside this store.
- Added DecisionRecord and PolicyRecord persistence, read-back and lifecycle updates.
- Refactored `DecisionPolicyService` to use provider-neutral scope, decision, policy and Owner-identity read methods while retaining the existing transition, Owner-approval and preparer/reviewer separation rules.
- Added parameterized PostgreSQL audit-history filters for correlation ID, resource type and resource ID, with deterministic chronological ordering.
- Extended the RegistryRepository protocol and in-memory reference implementation with evidence/decision/policy/Owner reads.
- Same-connection UoW rollback tested across evidence, decisions, policies and audit.
- PostgreSQL 17 conformance [48922274275](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922274275): **437 passed**. Final Enterprise Batch Acceptance [48922274268](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922274268): **SUCCESS**. Project Activity Ledger [48922274250](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922274250): **SUCCESS**.

**Boundary:** the PostgreSQL workforce repository now implements all methods declared by the current RegistryRepository protocol, including permission-catalogue update and ProviderUsageOverrunApproval create/read/update. This is method-level repository coverage, not proof of full FoundationApplication composition, production data migration, runtime cutover, W1 acceptance or production readiness.


## 26. PostgreSQL RegistryRepository method coverage completed — PR #1397

PR #1397 merged as `ab191d3ddf98af6f6e79dce4836d7fd275e0cffe`.

- Added PostgreSQL create/read/update for immutable provider usage-overrun approval artifacts.
- New artifacts bind only to the exact Business, Group and Company and a matching Draft `provider.usage.overrun` approval request.
- State changes are constrained to PENDING → APPROVED after re-reading the approved request, independent reviewer, matching approval record, active Owner-reserved permission and active OWNER_ONLY authority rule; APPROVED → REVOKED requires validated revocation metadata.
- Immutable artifact bindings and financial terms are protected by row locking and payload/state compare-and-swap.
- Added provider-neutral artifact lookup and changed the overrun verifier to use repository reads and support SQLite and psycopg transaction ownership.
- Implemented the last missing current RegistryRepository operation: permission catalogue update.
- PostgreSQL 17 conformance [48922929694](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922929694): **442 passed**. Final Enterprise Batch Acceptance [48922929676](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922929676): **SUCCESS**. Project Activity Ledger [489229296?](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48922929737): **SUCCESS**.

**Next boundary:** all current RegistryRepository protocol methods have PostgreSQL implementations, but the full FoundationApplication service graph and runtime composition still need to be wired and proven. This does not authorize SQLite migration, cutover, production activation or W1 closure.


## 27. RegistryService moved to provider-neutral read ports — PR #1398

PR #1398 merged as `77260fac8de916caf12fd6dd61eab1aa81fea393`.

- Removed mutable in-memory dictionary attributes from the provider-neutral `RegistryRepository` protocol.
- Added provider-neutral getters for LegalEntity, Department, JobRole, Assignment and PrincipalIdentity, plus deterministic identity listing by employee. Both the in-memory reference adapter and PostgreSQL workforce repository implement these reads.
- Refactored `RegistryService` registration preconditions to use read methods rather than direct dictionary membership/lookups.
- PostgreSQL integration test exercises group/company/business, legal entity, department, employee, role, assignment, identity and reporting-relationship registration through `RegistryService`.
- PostgreSQL 17 conformance [48923338369](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923338369): **443 passed**. Final Enterprise Batch Acceptance [48923338379](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923338379): **SUCCESS**. Project Activity Ledger [48923338307](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923338307): **SUCCESS**.

**Boundary:** this is the first Foundation application-service read-port slice. FoundationApplication and TIA workforce candidate verification still need PostgreSQL composition/read-port work. No full FoundationApplication composition or runtime cutover is claimed.


## 28. EvidenceRegistryService moved to provider-neutral read ports — PR #1399

PR #1399 merged as `2ee981ba140672d3c4907f8d41b99634ca33e0ea`.

- Added provider-neutral approval-request lookup and filtered evidence-record listing to the RegistryRepository contract and both reference/PostgreSQL adapters.
- Refactored EvidenceRegistryService resource existence, uploader, duplicate, get and orphan-discovery checks to use repository reads instead of in-memory dictionaries.
- PostgreSQL integration exercised evidence registration, metadata read-back, byte-integrity check, verification status update and scoped orphan discovery using the in-memory content-store fixture. This verifies repository composition only; the content store remains an injected separate port.
- PostgreSQL 17 conformance [48923737664](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923737664): **444 passed**. Final Enterprise Batch Acceptance [48923737608](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923737608): **SUCCESS**. Project Activity Ledger [48923737613](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48923737613): **SUCCESS**.

**Boundary:** EvidenceRegistryService no longer depends on in-memory registry collections. Permission governance, approval workflow, identity lifecycle, FoundationApplication and TIA workforce candidate verification still require read-port refactoring. No runtime cutover is claimed.


## 29. Authorization, approval and identity services moved to read ports — PR #1400

PR #1400 merged as `a8f43c5413c260ba48f96a1c41fa3fc8f3529693`.

- Added provider-neutral reads for authority rules, role permissions, assignments, permission grants, scoped grants and approval records in PostgreSQL and in-memory repositories.
- Refactored PermissionGovernanceMixin, ApprovalWorkflowMixin, ScopedAccessMixin, AccessController, IdentityLifecycleService and FoundationActiveWorkforceAssignmentVerifier to use read methods rather than direct in-memory collections.
- Preserved deny-by-default checks: active assignment and role, exact Group/Company/Business coverage, active permission catalogue, Owner-approved mappings/grants, identity status and separation of duties.
- Added PostgreSQL integration coverage for permission/role grant creation, access allow/revoke/deny, identity suspension and grant revocation, active assignment verification, and the full Owner approval request → submission → independent review → final decision flow.
- PostgreSQL 17 conformance [48924526863](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48924526863): **446 passed**. Final Enterprise Batch Acceptance [48924526853](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48924526853): **SUCCESS**. Project Activity Ledger [48924526883](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48924526883): **SUCCESS**.

**Boundary:** the Foundation authorization/workforce service layer is now read-port compatible. FoundationApplication still auto-composes SQLite identity/session/replay stores and contains direct in-memory collection assumptions; the TIA FoundationCandidateVerificationAdapter also needs an explicit PostgreSQL composition path. No cutover is claimed.


## 30. FoundationApplication PostgreSQL identity/replay composition — PR #1401

PR #1401 merged as `0ff2e9fc82f9ffd229585007c6c02c30cc4c61a8`.

- Added provider-neutral Company and Business list reads in PostgreSQL and in-memory repositories.
- Refactored FoundationApplication's remaining registry collection reads to repository methods.
- PostgreSQL Foundation repository now composes PostgreSQL identity-binding and identity-session stores.
- Workload replay store creation is deferred to FoundationApplication: it requires an idle psycopg connection, initializes the replay table, then commits the application-owned bootstrap. Active caller transactions fail closed; no implicit commit of caller work.
- SQLite store selection now uses an actual sqlite3 connection; non-SQLite repositories must supply their matching identity/session/replay stores.
- PostgreSQL conformance [48925027240](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925027240): **448 passed**. Final Enterprise Batch Acceptance [48925027461](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925027461): **SUCCESS**. Project Activity Ledger [48925027221](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925027221): **SUCCESS**.

**Boundary:** FoundationApplication now selects the PostgreSQL identity/session/replay participants and its registry reads no longer require in-memory collections. The TIA FoundationCandidateVerificationAdapter still needs a PostgreSQL read-port implementation; full application workflow acceptance, data migration, runtime cutover, W1 acceptance and production readiness remain unclaimed.


## 31. TIA FoundationCandidateVerificationAdapter PostgreSQL read-port integration — PR #1402

PR #1402 merged as `24768d4e217036d3a61d45458af6d25ff9b723dd`.

- Added provider-neutral role-title query in Foundation RegistryRepository and PostgreSQL/in-memory implementations.
- Refactored TIA FoundationCandidateVerificationAdapter to use repository reads for employee, exact Group/Company/Business, role title, principal identities, assignments and evidence references. It no longer requires direct collection attributes on the PostgreSQL path.
- Preserved unique role-title resolution, exactly one principal identity, exact Company/Business assignment equality, active assignment statuses, employee-scoped integrity-verified evidence and live read-only evidence integrity recheck.
- Mandatory independent Separation-of-Duties verifier remains injected; the adapter does not synthesize SoD decisions or policy refs.
- Legacy in-memory fixture compatibility is retained for existing acceptance tests.
- PostgreSQL 17 conformance [48925519144](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925519144): **449 passed**. Final Enterprise Batch Acceptance [48925519138](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925519138): **SUCCESS**. Project Activity Ledger [48925519276](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/48925519276): **SUCCESS**.

**Boundary:** the candidate-verification adapter is now PostgreSQL-read compatible, but full TIA Agent Runtime composition and exact shared UoW acceptance across Foundation authorization, capability, task leases and tool/model effect ledgers remain. No data migration, runtime cutover or production activation is claimed.


## 32. PostgreSQL Platform Incident Registry and Internal Notification Inbox — PR #1919 (2026-12-22)

- PR #1919 merged to main as `861fb48d7fbc3c0afe6fc8cde6ea04997223c3fb`; exact tested head `be857df90fbc248da9f9af646c5d7b6f154a8e07`.
- Added `PostgreSQLIncidentRegistry` and `PostgreSQLInternalNotificationInbox`, with migration `db/migrations/platform/0002_create_incident_notification_stores.sql`. The incident adapter owns active-fingerprint deduplication and event history; the inbox adapter owns stable source/recipient identity, exact Business reads, versioned state transitions and idempotent action records.
- `IncidentApplicationService` now depends on `IncidentRegistryPort`; `InternalNotificationService` depends on a repository contract implemented by SQLite and PostgreSQL adapters. Existing SQLite behavior remains covered by the reference regression suite.
- Disposable PostgreSQL tests prove active-fingerprint replay, event history, exact Business scope, stable notification source replay, idempotent actions and recovery after an incident write succeeds while the notification transaction fails. The TIA reconciliation case remains the durable retry source; no second queue/outbox or processed marker was introduced.
- Exact-head checks: TIA PostgreSQL Persistence Conformance `50919606376` SUCCESS; Final Enterprise Batch Acceptance `50919606600` SUCCESS; Project Activity Ledger `50919606496` SUCCESS; DB2-L Census `50919606411` SUCCESS; W1 D05 Census `50919606447` SUCCESS. Post-merge Project Activity Ledger `50919883261` and W1 D05 Census `50919883405` SUCCESS.
- The adapters are not yet composed into `build_postgres_tia_agent_runtime`; no runtime cutover or production persistence acceptance is claimed. SQLite remains reference/development/test-only until the required PostgreSQL runtime, restore/restart, independent audit and operational gates are accepted.

## 33. TIA PostgreSQL incident projection recovery and audit boundary — PRs #1921, #1923, #1925, #1927 (2026-12-22)

### Delivered and verified

- PR #1921 merged as `fc5ce267bbba62e244e9a6f7e6c5809e6a21d071`. It composes the PostgreSQL reconciliation store, incident registry, notification inbox, Foundation workforce/scope provider, per-case context resolver, invoker and recovery runner into the existing non-activatable TIA worker runtime. Composition enforces exact shared connection identity and exact service/repository dependencies; severity and recipient queue remain explicit caller configuration.
- PR #1923 merged as `0dea02672ceb22bfeadee350ddb0f34d62e2d6d8`; exact tested head `a2b5696f16d1f0fc258ec360b7599547d710721f`. Disposable PostgreSQL proves incident commit followed by notification interruption, adapter/worker recreation, stable-identity replay, no duplicate incident, no provider re-execution and idempotent subsequent scan. The test uses a controlled invoker; it does not claim real Foundation authentication.
- PR #1925 merged as `3f1233d20267d8c1b3368e90b2cf999f666d24e6`; controlled Foundation/workforce revocation test proves fresh per-case authorization denial leaves the case OPEN and prevents projector invocation.
- PR #1927 merged as `029165e63c03dd54cf8d81c3f59f3d6530a5f982`; disposable PostgreSQL proves assignment revocation before per-case authorization leaves the durable case OPEN, writes no incident/notification, revokes the temporary Foundation session and does not repeat provider execution. Foundation/workforce remain controlled test doubles, not live production services.
- PR #1932 merged as `560e4418d048f5dcf3562367fa5656821fda60a8`; exact tested head `b25d33cd3342451fc4395f5659770c39629912b2`. It corrects the composition boundary by supplying the PostgreSQL TIA tool-invocation ledger and Group provider-usage guard (distinct from model invocation/model usage), verifies exact participant identity, and proves recovery through `TIAAgentTaskWorker.run_once` using actual PostgreSQL task/reconciliation/incident/notification stores plus Foundation workforce enumeration. Foundation authorization and synthetic role queue remain controlled test dependencies. All six exact-head workflows succeeded: PostgreSQL Conformance `50948646801`, TIA Runtime `50948646297`, DB2-L AST Census `50948646888`, W1 D05 Census `50948646634`, Project Activity Ledger `50948646316`, Enterprise Acceptance `50948646376`.

### Transaction ownership — source inspection

- `PostgreSQLIncidentRegistry.open_or_get(commit=True)` rejects an already-active transaction and owns a `connection.transaction()` for the incident row plus `platform_incident_events` append.
- `IncidentApplicationService.open_from_source` first performs its exact-scope read, then invokes the registry's owned create-or-confirm transaction. The deterministic source-derived incident ID/fingerprint and unique active-fingerprint constraint preserve idempotency across races/retries.
- `InternalNotificationService.create_incident_notification` opens `inbox.transaction()`; `PostgreSQLInternalNotificationInbox.transaction()` rejects nesting and delegates to the same caller-managed psycopg connection's transaction context. Notification row creation and its immutable source/recipient identity check therefore commit as a separate transaction.
- The runtime composition's exact-connection identity check means both adapters use the same connection object; it does **not** combine their two transaction contexts into one atomic unit. The intentional failure window is incident committed / notification absent. The OPEN TIA reconciliation case is the durable retry source that repairs this partial projection. Do not claim cross-store atomicity or replace this with a speculative second queue/outbox.
- `PostgreSQLAgentTaskStore.get()` and `list_attempt_events()` now own a short transaction when called on an idle connection, but join an existing caller-owned transaction without committing it. This prevents the per-case context resolver's task read from leaking an implicit PostgreSQL read transaction into the subsequent incident-create transaction.
- The PostgreSQL adapter's direct notification insert participates in the service-owned inbox transaction; callers must continue to use the trusted application service rather than treating the low-level repository as an authorization boundary.

### Audit and delivery boundaries — do not conflate

- `platform_incident_events` is the incident lifecycle/history record. `platform_internal_notification_actions` records inbox acknowledgement/resolution actions. The notification inbox is internal work-assignment state; none of these records is an external alert-delivery receipt, independent witness or EC-08 typed Foundation audit.
- The TIA incident projector composes `IncidentApplicationService` and `InternalNotificationService`; it does not inject or invoke `FoundationAuditAppendPort` or `FoundationRegistryToolAuditSink`.
- The provider-neutral `FoundationAuditAppendPort` contract remains distinct from the current PostgreSQL `PostgreSQLFoundationAuditStore`, which exposes the legacy `AuditEvent` repository and `append_audit_once` / `lookup_audit_event` receipt/read-back contract. No source-grounded evidence here authorizes treating that legacy interface as the new source-namespaced envelope contract.
- `FoundationRegistryToolAuditSink` still calls legacy `append_audit`, generates a fresh event ID per call, and maps metadata into the legacy `reason` field. The PostgreSQL TIA runtime composition explicitly excludes ToolBroker and ToolAuditSink; EC-08 remains a separate hard gate.
- Model-usage audit relay composition is also a separate opt-in path using its separately configured Foundation audit connection. It is not evidence that incident projection or ToolBroker audit is accepted.
- No parallel audit table, speculative adapter, external delivery, independent witness, EC-08 acceptance or production activation is established by PRs #1921–#1927 or #1932. PR #1932 proves bounded PostgreSQL worker-loop recovery only; it does not close the Foundation typed-audit contract.

### Next bounded action

Preserve the current incident-first / notification-second recovery contract. Do not merge the two transactions or add a duplicate outbox. Keep the EC-08 ToolBroker typed-audit work separate: reconcile the existing D02 source map with D04 minimization/provenance, D05 actor/effect/scope rules and D01 UNKNOWN/quarantine/recovery handling, then obtain the required Foundation and Architecture/Security acceptance before implementing a PostgreSQL `FoundationAuditAppendPort` adapter or migrating the legacy sink. Reassess #521, DB2-L #1358 and TIA Production #455 only against their own evidence; the full PostgreSQL TIA runtime remains `NON_ACTIVATABLE`.

