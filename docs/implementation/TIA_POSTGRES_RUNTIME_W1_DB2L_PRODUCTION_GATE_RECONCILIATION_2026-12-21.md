# TIA PostgreSQL Runtime — W1 / DB2-L / Production Gate Reconciliation

**Snapshot:** 21 December 2026  
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Baseline main:** `bffa999dce788199013f43d777e037ee0b790b66`

## Executive status

The PostgreSQL worker-only runtime and model-usage path now have substantial disposable-PostgreSQL integration evidence. This is an engineering milestone, not a production-readiness or activation decision.

The current composition is explicitly `NON_ACTIVATABLE`. It does not create/start a worker process, scheduler, ToolBroker, tool adapters or secret gateway. Model execution and Foundation audit delivery are exercised only with synthetic adapters/identities in tests. No live provider, credentials, paid usage, external data transfer or external side effect is authorized.

## Gate-by-gate reconciliation

| Gate / issue | Implemented and tested on current main | Remaining acceptance / blockers |
|---|---|---|
| **TIA DB2-L — #1358** | PostgreSQL Task Store; Foundation Workforce Port; Group capability repository; PostgreSQL model invocation ledger; PostgreSQL model usage guard; PostgreSQL reconciliation components; worker-only runtime composition; exact shared-connection identity checks; disposable-PostgreSQL governed claim/completion; routed model and quota lifecycle; model-usage outbox and FND-079 relay integration. Direct-SQLite module classification exists in `TIA_DB2L_DIRECT_SQLITE_AGENT_MODULE_CLASSIFICATION_2026-12-21.md`. | Complete the entire direct-SQLite/runtime consumer inventory, including dynamic/reflection/external factory/deployment reachability. Define and verify all transaction owners, commit ambiguity, cross-store consistency, backup/restore, retention, migration lifecycle and connection ownership. Current worker integration is a bounded slice, not a complete DB2-L cutover or operational acceptance. |
| **Shared Foundation engine — #521** | Existing Foundation workload authorization and workforce read ports are consumed by the PostgreSQL TIA composition. FND-079 model-usage relay uses a separate Foundation PostgreSQL audit store; tests cover append acknowledgement loss, exact read-back recovery and incomplete lookup quarantine. | Foundation provider-neutral UoW/persistence contracts, independent durable audit/witness anchor, KMS/HSM/key custody, workload credential issuer/verifier, rotation/revocation, cross-department isolation, backup/restore and operational recovery remain incomplete. FND-079 model-usage audit is not the new EC-08 `FoundationAuditAppendPort` contract. |
| **Productionization — #455** | Reference PostgreSQL components and failure-window tests now exist for model usage and audit relay. Exact Business quota enforcement, pre-entry denial, ambiguous outcome retention and no-blind-replay behavior are covered in synthetic integration. | No production DB/infrastructure/provider selection; no production backup/restore/DR/retention/SLO/monitoring; no production credential issuer or key custody; no signed provider receipt authenticity; no accepted operational queues, independent reviewer workflow or production release evidence. |
| **Model routing — #417** | Versioned provider adapter registry, configured routing, `RoutedLLMRoleExecutor`, attempt-bound provider/model identity, Business-scoped LOCAL/FREE usage reservation/counting, durable model invocation ledger, uncertain outcome retention and outbox integration are implemented/tested with synthetic adapters. | No live provider or paid target; no trusted cryptographic provider receipt attestation/settlement; token-budget semantics remain deferred pending a trusted deterministic tokenizer/meter; production routing/secret/credential and provider conformance remain gated by #455/#521. |
| **AI Group engine parent — #510** | TIA runtime now consumes a real subset of the shared Foundation/Workforce PostgreSQL contracts. | The wider AI Group engine, nine departmental P0 capabilities, Company Factory lifecycle, cross-department workflows, shared persistence/authority controls and formal Group-engine acceptance must be completed before TIA production, as directed by #510. |
| **EC-08 ToolBroker audit** | D02 owner selections, eight ToolBroker semantic source rows, D04/D05 conditional dispositions and cross-domain acceptance package are documented. | D01 UNKNOWN operational ownership/queue/escalation/release; D04 final data/provenance bounds and lifecycle; D05 actor/effect/scope/witness acceptance; Foundation + Architecture/Security approval of authoritative PostgreSQL typed append, exact primary read-back/completeness, transaction ownership, restore and failure-domain behavior remain open. Do not implement or activate the ToolBroker typed-audit adapter or parallel audit store. |

## Current engineering evidence

The following are **Implemented / Tested** as bounded slices, not operationally accepted:

1. PostgreSQL TIA worker-only composition over the existing Task Store, Foundation Workforce Port, Group Capability Repository, model invocation ledger and usage guard.
2. Exact Python connection identity checks for caller-owned TIA persistence participants and executor/ledger/guard alignment.
3. Synthetic governed worker claim, exact employee/scope authorization, task completion and capacity release on disposable PostgreSQL 17.
4. Synthetic routed-model invocation with Business-scoped LOCAL usage reservation, quota count and durable usage outbox.
5. Ambiguous model outcome after adapter entry: task moves to `NEEDS_REVIEW`, attempt remains `outcome_uncertain`, quota remains consumed and no automatic retry occurs.
6. Business quota exhausted before adapter entry: attempt is `failed_before_execution`, adapter is never entered, no new reservation/outbox event is created, task remains held for review.
7. Opt-in FND-079 model-usage relay on a distinct Foundation connection, including delivery, source ACK, append acknowledgement loss, runtime reconstruction, exact read-back without duplicate append, and incomplete lookup quarantine.

PR #1854 extends relay recovery by reconstructing the runtime/relay after the injected source-ACK failure and verifies no duplicate Foundation event, no second actor resolution and no second model invocation.

## Explicit non-authorizations

- No live provider/model, provider account, API credential or secret issuance.
- No paid model target, paid usage or automatic paid fallback.
- No confidential or external data transfer; no external correspondence or side effect.
- No production worker process, scheduler, background relay, deployment, release or production cutover.
- No ToolBroker typed Foundation audit implementation/activation before EC-08 cross-domain gates.
- No Owner production acceptance or claim of production readiness.

## Recommended dependency order

1. **Finish DB2-L inventory:** classify every direct SQLite consumer and dynamic composition path; close #1358's inventory/transaction-owner evidence.
2. **Close Foundation and EC-08 domain contracts:** obtain accountable D01/D04/D05 and Foundation + Architecture/Security decisions; implement only the accepted authoritative PostgreSQL typed-audit contract.
3. **Close workload identity:** define issuer/verifier, exact scope/capability binding, token expiry/replay protection, revocation and key custody under #521/#455.
4. **Close operational recovery:** define outbox scheduler/monitoring/age thresholds, queues, escalation, backup/restore, incident and operator workflows; keep execution opt-in until separately accepted.
5. **Close model provider trust:** trusted receipt authenticity, deterministic token metering if approved, provider/adapter conformance and approval revalidation under #417/#455.
6. **Run end-to-end acceptance:** crash/restart, concurrent claims, duplicate delivery, lost acknowledgement, conflicting/incomplete read-back, restore and isolation scenarios across the agreed transaction boundaries.
7. **Owner review:** prepare a bounded activation proposal only after the above evidence and applicable domain approvals exist. Production deployment/release remains Owner-reserved.

## Interpretation rule

CI success and synthetic PostgreSQL integration prove the behavior of the tested code paths. They do not select infrastructure, create external permission, prove real provider trust, close Group/Foundation governance, constitute operational acceptance, or authorize production activation.


## Current-main implementation correction — 22 December 2026 (PRs #1948–#1962)

The earlier EC-08 row and statements above predate the following merged implementation and must not be read as saying the typed ToolBroker path is still unwired:

- PR #1948 atomically persists selected typed source intents with PostgreSQL ToolBroker invocation-ledger transitions on one exact caller-owned connection.
- PR #1953 adds `build_postgres_tia_tool_broker`, composing the invocation ledger, source outbox, typed Foundation relay and ToolBroker with explicit component identity checks.
- PRs #1955/#1958 add exact Foundation read-back recovery and exercise the full started/completed ToolBroker journey against the actual `PostgreSQLFoundationAuditStore` in disposable PostgreSQL schemas.
- PR #1959 enforces D05 effect classes: policy-bound READ_ONLY is Foundation-only; INTERNAL_WRITE/EXTERNAL_SIDE_EFFECT require the TIA witness; role-only identity remains UNKNOWN/NOT_PROVABLE.
- PR #1962 adds the TIA-specific witness coordinator and typed contract. The in-memory witness store is test-only; no durable independent provider, signing custody, anti-rollback, complete-history, backup/restore or independent failure domain is proven.

This is a bounded ToolBroker composition and integration journey, not the complete PostgreSQL Agent Runtime composition, live Foundation workload identity, cross-domain acceptance or production activation. The existing worker runtime builder remains a separate composition boundary and `NON_ACTIVATABLE`; #521, #1358, #455 and W1 remain open/gated. No production migration, live provider, credential, paid usage, external delivery or deployment is authorized.
