# W1 D02 EC-09 — Provider / Model Usage Current-Main Revalidation

**Date:** 2026-12-09  
**Baseline:** `main` at `fed10c868452e957ad21527a45641aee0f59fdbb`  
**Status:** Source/call-site revalidation only — technical contract NOT ACCEPTED  
**Authority boundary:** D05-W1-EC09-001, APPROVE-WITH-CONDITIONS for the exact bounded action values only.

## 1. Executive determination

The stale PR #1067 EC-09 mapping is useful source evidence but must not be copied forward as a current accepted contract. This revalidation confirms three distinct local source/outbox families and their different relay/actor paths. It also narrows the remaining coverage claim:

- Provider usage reserve and settle APIs accept `audit_event=None`; their source outbox insertion is conditional on the caller supplying the required envelope. The inspected repository search found test call sites supplying such envelopes, but did not establish universal production caller coverage or a production provider-usage composition.
- Provider pre-invocation release requires an audit envelope and checks reservation-bound identity, but this does not prove all reserve/settle paths are covered.
- Reconciliation terminal outbox and provider-usage relay behavior are implemented in a shared relay class, but the bounded current-main search found test constructions rather than an authoritative production relay composition.
- `TIAReconciliationService` still accepts an injected `ReconciliationAuditSink` Protocol. Current source and repository search do not establish a concrete production implementation or configuration for inspect, pre-decision, transaction-failure/ambiguous and partial/mismatch calls.
- Model usage has a separate relay and an actor resolver. The runtime factory wires that relay only when the executor is a `RoutedLLMRoleExecutor`; the resolver's credential provider and production trust/composition remain injected and unselected.

These gaps are material. A terminal transactional outbox does not prove every producer supplied an envelope, that service-level audit calls are covered, or that a production relay and trusted actor path are configured.

## 2. Exact D05 action boundary

D05-W1-EC09-001 approves only these Foundation AuditEvent actions:

| Source family | Approved exact actions |
|---|---|
| Provider-attempt reconciliation | `tia.provider_reconciliation.settle_confirmed_result`; `tia.provider_reconciliation.release_confirmed_not_executed`; `tia.provider_reconciliation.owner_approved_usage_overrun` |
| Provider usage | `tia.provider_usage.reservation_recorded`; `tia.provider_usage.settled`; `tia.provider_usage.released_before_invocation` |
| Model usage | `tia.model_usage.reservation_created`; `tia.model_usage.released_before_invocation`; `tia.model_usage.invocation_counted`; `tia.model_usage.invocation_outcome_uncertain` |

No wildcard provider/model action family is approved. Provider-overrun approval artifacts and ApprovalRecords remain EC-03; the actual overrun settlement is EC-09. TIA ToolBroker invocation is EC-08. Group Tool witness is EC-10. Secret/credential lifecycle is EC-12.

The D05 decision explicitly excludes injected `ReconciliationAuditSink` and `TIAProviderUsageOverrunService.audit_sink` service-level calls unless a concrete producer/adapter and exact approved mapping are separately evidenced. Do not infer that inspect, approval_verified, decision_authorized, transaction_failed_or_ambiguous or partial/mismatched outcomes are delivered by the terminal outbox.

## 3. Current-main source inventory

| Source | Current-main blob SHA | Revalidated boundary |
|---|---|---|
| `src/tia/agents/reconciliation.py` | `608bded9ccb50b0d9b3ea78f7d2d1f3483431232` | Defines `ReconciliationAuditSink(Protocol)` and injects it into `TIAReconciliationService`; inspect and resolve paths call it directly. |
| `src/tia/agents/sqlite_reconciliation.py` | `e5b06000e375e4e2e45966ae407c59e81bf6808a` | SQLite reference store coordinates reconciliation case, invocation and provider reservation; exposes pending outbox/health and uses caller-managed shared connection. |
| `src/tia/agents/reconciliation_outbox.py` | `7220b6e62d7280fcc42f24f9e54b898191a4f30a` | Shared relay maps reconciliation and provider-usage source rows to exact Foundation actions; append-or-confirm then source acknowledgement. |
| `src/ai_group_platform/usage.py` | `cdae7d2d0b7d8e94ef9e54f243c1cfaec475aaaf` | Provider usage reserve/settle accept optional audit envelope; pre-invocation release requires one. Outbox is in the source SQLite database. |
| `src/tia/agents/model_usage_governance.py` | `5bf809ba09b5d642ff7e78b8a0347b6da2c38a88` | Separate LOCAL/FREE Business-scoped model quota/reservation lifecycle and model outbox. |
| `src/tia/agents/model_usage_audit.py` | `a6f13df53bcc372b21ebbf36ccc104c6a2763a85` | Separate model-usage relay with role/worker actor resolution, frozen Foundation actor and append-or-confirm. |
| `src/tia/agents/sqlite_usage_overrun.py` | `1793d3fcaaf3bff75afa0f5e20566da842140691` | Owner-approved overrun reference transaction checks exact unknown invocation/reservation linkage and inserts terminal reconciliation outbox. |
| `src/tia/agents/runtime.py` | Current-main source inspected | Wires model-usage relay for routed LLM executor; credential provider and broader production dependencies remain injected. |
| `docs/implementation/W1_D05_EC09_PROVIDER_MODEL_USAGE_ACCOUNTING_DECISION.md` | Current-main source inspected | Bounded action approval and explicit exclusions remain unchanged. |

## 4. Stream-by-stream revalidation

### 4.1 Provider-attempt reconciliation

- `SQLiteTIAReconciliationStore` requires the invocation ledger and usage guard to share the exact caller-managed SQLite connection.
- Case creation checks exact Group/Company/Business scope, task/tool/idempotency identity, payload digest, `outcome_unknown` invocation state and RESERVED provider usage.
- Coordinated settlement/release compares and sets case, invocation and provider reservation in one SQLite transaction; terminal outbox insertion belongs to that source transaction.
- Owner-approved overrun is a distinct path. The overrun store rechecks exact invocation/reservation binding and Owner approval before writing the EC-09 terminal outbox action.
- The relay derives deterministic Foundation event IDs, appends, and on append exception reads by resource and confirms exactly one event with identical immutable content before acknowledging the source row.
- A failed relay row remains pending; batch relay isolates row failures.

**Limit:** this is reference SQLite/source logic. The repository search did not establish a production composition selecting a concrete `ReconciliationAuditSink`, source store, Foundation repository or scheduler/worker for this stream.

### 4.2 Provider usage reservation / settlement / release

- `SQLiteProviderUsageGuard.reserve(..., audit_event=None)` allows the audit envelope to be omitted. When supplied, the guard validates required metadata and inserts `reservation_recorded` into `provider_usage_audit_outbox` in the same transaction as the reservation.
- `settle(..., audit_event=None)` likewise allows omission. The settlement state and `usage_settled` outbox row are coupled only when the caller supplies the required envelope. Above-reservation actual units/cost transition to `RECONCILIATION_REQUIRED` rather than ordinary settlement.
- `release_before_invocation(..., audit_event=...)` requires a complete envelope and checks reservation-bound idempotency/provider/service/currency identity before the release/outbox transition.
- The provider usage relay maps only the three approved outcomes. It uses Business scope, reservation resource identity, caller-supplied actor ID and deterministic source-derived Foundation event ID. It appends/confirms before source acknowledgement.
- Provider request/receipt references and metering fields are copied into the Foundation reason string. This is local accounting evidence; it is not independent provider attestation or payment authorization.

**Coverage finding:** repository search for `audit_event=` with `SQLiteProviderUsageGuard` returned focused test call sites. No production caller set was established by that search. Because reserve/settle allow omission, the current source contract does not guarantee that every producer creates a source outbox row. This remains a D02 caller/composition census requirement, not a claim that all current callers omit the envelope.

### 4.3 Model usage

- `SQLiteModelUsageGuard` is separate from provider usage and restricts the inspected quota path to LOCAL/FREE targets under exact Business policy.
- Reservation, release-before-invocation, invocation-counted and outcome-uncertain transitions use a source transaction and payload-minimized model-usage outbox.
- The separate relay requires a repository capable of append and list, and an actor resolver.
- The relay resolves either role or exact worker+task-attempt actor, persists the resolved Foundation actor before append, and uses deterministic outbox identity for retry/confirmation.
- `build_tia_agent_runtime` constructs this relay when the executor is a `RoutedLLMRoleExecutor`; it passes the Foundation repository and a `FoundationModelUsageActorResolver` configured with the injected credential provider.

**Limit:** the factory does not select/activate a production model/provider. The credential provider, identity trust, source database durability, worker assignment source and deployment composition remain external/injected. The presence of a factory branch is not production activation evidence.

## 5. Actor and scope distinctions

| Stream | Source actor | Foundation actor | Scope |
|---|---|---|---|
| Reconciliation terminal outbox | `actor_role_id` | Same role ID | Business key |
| Provider usage outbox | Caller-supplied `actor_id` | Same supplied actor ID | Business key |
| Model usage outbox | Role ID plus optional worker/attempt | Resolver-produced employee/principal ID frozen before append | Business key |

These actor forms are not interchangeable. A role ID is not proof of a human principal. A caller-supplied provider usage actor is not independently authenticated by the relay. The model resolver path is stronger at the source boundary but remains dependent on trusted credential/worker configuration and exact assignment evidence.

Foundation Business scope key alone does not prove full Group/Company ancestry. The source outboxes retain their full source scope; the relay's Business key must not be treated as a replacement for that ancestry.

## 6. Append, acknowledgement and completeness limits

1. Reconciliation and provider usage relay append exceptions trigger a filtered Foundation read and exact event ID/content comparison before source acknowledgement.
2. Model usage uses its own resolver and append-or-confirm implementation, then compare-and-set acknowledges its source outbox.
3. Foundation `RegistryRepository.list_audit_events` does not declare a pinned immutable snapshot, completeness token, expected count, terminal cursor or high-water proof. A filtered empty result is not an authoritative proof of absence under partial/incomplete reads.
4. Source acknowledgement failure after a successful Foundation append leaves the source pending; retry must reuse the same deterministic event identity and confirm exact immutable content.
5. Same-ID/different-content, duplicate exact matches, unavailable read-back and incomplete history must remain unresolved/quarantined; no blind append with a new ID and no source acknowledgement on UNKNOWN.
6. Local source/outbox atomicity does not prove Foundation independent durability, separate administration, backup/restore, or independent failure domains.
7. The three source streams and their Foundation relay copies remain distinct correlated evidence; do not merge or double-count them.

## 7. Unresolved service-level audit and production composition

The current `TIAReconciliationService` constructor requires a `ReconciliationAuditSink` Protocol. Its inspect/decision/failure/partial/final calls are separate from the terminal transactional outbox. The current-main search found no concrete implementation or production composition for this Protocol; tests use fakes. A terminal outbox relay cannot retroactively prove these calls.

The current-main bounded search also found no authoritative production construction of `ReconciliationOutboxRelay` or provider usage relay. The model relay is wired in one runtime factory branch, but the factory still receives its critical dependencies and does not establish production persistence, credentials, scheduler or activation.

## 8. Required D02 / D01 / D04 / Architecture-Security evidence

- **D02:** enumerate all provider-usage reserve/settle/release callers and runtime composition roots; prove the audit envelope is supplied and validated on every approved path, or retain explicit uncovered paths. Prove actor principal/role binding for reconciliation and provider usage. Review the model resolver's worker assignment and credential trust. Resolve `ReconciliationAuditSink` with a concrete exact-action mapping or keep its calls UNKNOWN / NOT_PROVABLE.
- **D01:** define pending/failed/ambiguous outbox ownership, monitoring, quarantine, escalation and no-blind-retry handling for unresolved usage settlement and lost acknowledgement. Preserve separate business, source-outbox and Foundation-delivery outcomes.
- **D04:** classify/minimize provider request/receipt, cost, units, service/tool, task, idempotency and actor metadata across source and Foundation copies; preserve provenance and lifecycle; do not impose unsupported blanket byte ceilings or silent truncation.
- **Architecture/Security:** establish actual composition, trusted actor/scope, source/outbox transaction identity, relay scheduling, exact Foundation read-back completeness, independent failure domains, backup/restore and provider evidence validation.
- **EC-03 / EC-08 / EC-10 / EC-12:** retain their distinct approval, tool invocation, witness and credential boundaries.
- **AD-040:** independent assurance remains a separate gate; this source review is not certification.

## 9. Tests and evidence limitations

Relevant tests inspected in the stale source mapping include:
- `tests/test_tia_reconciliation_outbox.py`
- `tests/test_tia_reconciliation.py`
- `tests/test_platform_usage.py`
- `tests/test_provider_execution.py`
- `tests/test_tia_model_usage_governance.py`
- `tests/test_tia_model_usage_audit.py`
- `tests/test_tia_usage_overrun.py`

This increment did not execute application tests. CI for the documentation PR, if passed, is not a substitute for these application fault tests or production evidence.

## 10. Status and non-authorization

EC-09 remains **SOURCE-MAPPED / REVIEW REQUIRED — NOT D02 ACCEPTED**. D05 approval remains limited to the exact action list. D01/D04/Architecture-Security remain open.

No paid usage, provider/model selection, procurement, subscription, spending, payment, provider contract, production credential/key, permission, event schema/API, common outbox, universal actor resolver, witness bridge, retention/legal-hold/deletion, export, replay/restore, deployment or production activation is approved.

No runtime, test, schema, API, permission, provider, credential, key, telemetry, retention, export, deployment or production setting is changed by this packet. No application tests were run. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; production gates NOT PROVEN; TIA production integration remains after accepted W7.
