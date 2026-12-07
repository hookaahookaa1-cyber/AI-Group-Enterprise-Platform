# W1 D02 EC-09 — Provider, Model & Usage Accounting: Exact Source / Outbox / Relay Mapping

**Date:** 2026-12-07  
**Status:** CURRENT-SOURCE MAPPING / TECHNICAL REVIEW REQUIRED — NOT ACCEPTED CONTRACT  
**Source baseline:** current main `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Policy authority:** D05-W1-EC09-001 — APPROVE-WITH-CONDITIONS, bounded policy-class boundary only

> EC-09 comprises three distinct transactional source/outbox families. This mapping does not approve paid usage, provider/model selection, procurement, spending, payment, production persistence or a common event stream.

## 1. Exact D05 action boundary

| Source family | Exact Foundation AuditEvent action values |
|---|---|
| Provider-attempt reconciliation | `tia.provider_reconciliation.settle_confirmed_result`, `tia.provider_reconciliation.release_confirmed_not_executed`, `tia.provider_reconciliation.owner_approved_usage_overrun` |
| Provider usage | `tia.provider_usage.reservation_recorded`, `tia.provider_usage.settled`, `tia.provider_usage.released_before_invocation` |
| Model usage | `tia.model_usage.reservation_created`, `tia.model_usage.released_before_invocation`, `tia.model_usage.invocation_counted`, `tia.model_usage.invocation_outcome_uncertain` |

Cross-class:
- Overrun preparation/approval/revocation, Foundation ApprovalRequest and ApprovalRecord: EC-03.
- TIA ToolBroker `tia.tool.invoke`: EC-08.
- Group Tool execution/witness: EC-10.
- SecretAccessAuditEvent/credential lifecycle: EC-12.
- ReconciliationAuditSink Protocol calls for inspect, approval_verified, decision_authorized, transaction_failed_or_ambiguous, partial/mismatched outcomes are not among the approved Foundation action values. Do not imply their delivery from the terminal outbox relay.

## 2. Provider-attempt reconciliation stream

**Sources:** `src/tia/agents/reconciliation.py`, `sqlite_reconciliation.py`, `sqlite_usage_overrun.py`, `reconciliation_outbox.py`.

### 2.1 Case creation and coordinated resolution

- `ReconciliationCase` binds exact Group/Company/Business Scope, task, executor role, provider and contract version, service/tool/contract ref, invocation idempotency key, usage reservation/policy, payload digest, reserved units/cost and currency.
- `SQLiteTIAReconciliationStore` requires invocation ledger and usage guard to share the exact caller-managed SQLite connection. Case creation verifies that the matching tool invocation is `outcome_unknown` and the exact provider reservation is still RESERVED.
- `settle_both` / `release_both` use one `BEGIN IMMEDIATE` transaction to compare-and-set the case, invocation ledger and provider usage reservation together. Terminal audit outbox insertion occurs in that same transaction.
- Deterministic source event ID is SHA-256 of case ID + action + verified evidence digest. Same exact resolved case/action/digest/actor can return the committed result; conflicting evidence or a different resolution fails closed.
- Settlement evidence must bind provider, contract, service, request/attempt reference, units/cost/currency and digest; values above original reservation are rejected in ordinary settlement. No-execution proof must bind to the original idempotency key hash.
- Original executor cannot resolve its own case; evidence submitter and reviewer role must differ. Exact-scope Foundation authorization and evidence verifier are injected Protocols; actual production composition is not established by this mapping.

### 2.2 Exact terminal actions

| Source outbox action | Relay Foundation action | Resource / actor / scope |
|---|---|---|
| `SETTLE_CONFIRMED_RESULT` | `tia.provider_reconciliation.settle_confirmed_result` | `tia_provider_reconciliation` / case ID; actor role ID; Business scope |
| `RELEASE_CONFIRMED_NOT_EXECUTED` | `tia.provider_reconciliation.release_confirmed_not_executed` | Same shape |
| `OWNER_APPROVED_USAGE_OVERRUN` | `tia.provider_reconciliation.owner_approved_usage_overrun` | Same shape; actor role ID is Owner-authorized resolver, approval evidence remains EC-03 |

Overrun store requires a live revalidated Foundation Owner approval inside the settlement transaction, exact binding to case/reservation/provider/service/scope/task/executor/contract/tool/idempotency/payload/receipt digests, actual units/cost, approved ceiling and expiry. It atomically settles usage, marks invocation reconciled and case resolved, and inserts the EC-09 outbox row. EC-03 approval artifact and EC-09 settlement result remain distinct.

### 2.3 Reconciliation outbox relay

- `ReconciliationOutboxRelay` maps deterministic event ID `tia-reconciliation-outbox:{source_event_id}`, action, case resource, Business scope, actor role ID, evidence digest and case-derived correlation.
- It appends to Foundation, then acknowledges the source row. If append raises, it queries Foundation by resource and confirms exactly one matching event ID and complete AuditEvent equality before acknowledging.
- Provider-usage relay is implemented by the same relay class but a distinct outbox and mapping.
- Batch relay isolates failures and reports failed event IDs/pending health; a failed row remains pending.
- Source event is not a Group Tool witness, and successful Foundation append/ack does not prove independent audit anchoring or production failure-domain separation.

**Unresolved:** `TIAReconciliationService` injects `ReconciliationAuditSink(Protocol)` for inspect/decision/transaction failure/partial mismatch. Bounded search found no concrete implementation or production composition. Those calls are not the D05 terminal outbox actions and remain UNKNOWN / NOT_PROVABLE. Do not claim the service's full operational decision history is durable because the terminal outbox exists.

## 3. Provider usage reservation / settlement / release

**Source:** `src/ai_group_platform/usage.py`; relay: `src/tia/agents/reconciliation_outbox.py`.

- `SQLiteProviderUsageGuard` maintains provider policy and reservation records on one caller-managed SQLite connection. Reservation enforces active Business policy, time window, currency, unit/spend ceilings and paid-usage Owner approval before positive-cost reservation.
- The audit outbox is a separate table in the same database. When the producer supplies the required immutable audit metadata, reservation and `reservation_recorded` outbox row are written in the same `BEGIN IMMEDIATE` transaction.
- Settlement validates exact reservation identity, provider receipt/request references, actual units/cost/currency and deterministic reservation-bound event ID. It inserts the `usage_settled` outbox row in the same transaction as SETTLED state.
- Before-invocation release records `released_before_invocation` in the same transaction as RELEASED state. It is permitted only when the exact attempt has not been invoked.
- If actual units or cost exceed reservation, state becomes `RECONCILIATION_REQUIRED`; it is not silently settled/released. A separate overrun case/Owner approval flow is required.
- Outbox stores bounded provider/task/service/tool/idempotency/payload digest/request/receipt/metering/currency/outcome metadata. This is accounting evidence, not payment authorization or independent provider attestation.

### 3.1 Exact relay mapping

| Provider usage outbox outcome | Foundation action |
|---|---|
| `reservation_recorded` | `tia.provider_usage.reservation_recorded` |
| `usage_settled` | `tia.provider_usage.settled` |
| `released_before_invocation` | `tia.provider_usage.released_before_invocation` |

The Foundation event resource is `tia_provider_usage` / reservation ID; actor is supplied actor ID; scope is Business; event ID is deterministic `tia-provider-usage-outbox:{event_id}`; correlation is preserved. Relay appends/confirms then acknowledges.

**Important source boundary:** the outbox insertion is conditional on an audit-event envelope being supplied to the usage guard. The provider integration composition and every caller supplying the exact required envelope must be enumerated before universal coverage is claimed. D05 action approval is not proof every producer path supplies it.

## 4. Model usage lifecycle

**Sources:** `src/tia/agents/model_usage_governance.py`, `model_usage_audit.py`, runtime composition in `runtime.py`.

- `SQLiteModelUsageGuard` is a separate source from provider usage. It restricts the inspected quota path to LOCAL/FREE model tiers, exact Group/Company/Business + provider/model policy, active time window and Business invocation limit.
- Reservation, release-before-invocation, count and outcome-uncertain transitions use `BEGIN IMMEDIATE`. Each transition writes a source lifecycle event and a payload-minimized audit outbox row in the same transaction. Failed event/outbox insertion rolls back the source transition.
- Exact actions map directly from event type: `reservation_created`, `released_before_invocation`, `invocation_counted`, `invocation_outcome_uncertain`.
- Source outbox includes stable outbox/source-event IDs, reservation, time, exact scope, provider/model/target/contract, task/correlation/idempotency, actor role, optional worker/attempt, lifecycle status and bounded failure code. Prompt, token content, output and details_json are not copied to Foundation reason.
- `SQLiteModelUsageAuditOutboxRelay` resolves role or worker+role+scope through `ModelUsageActorResolver`, freezes Foundation actor ID in the outbox before append, uses deterministic outbox ID as Foundation event ID, verifies exact existing event content, appends if absent, then compare-and-set acknowledges source outbox.
- The source relay has explicit worker resolver path requiring worker ID + task attempt. `FoundationModelUsageActorResolver` uses a fresh virtual-agent credential and exact Foundation authentication; worker path checks authenticated employee equals worker ID. Session is revoked after resolution.
- Runtime factory wires the model-usage relay when the executor is a `RoutedLLMRoleExecutor`. It does not select a model/provider or activate execution. Credential provider remains injected; no production credential/provider configuration is approved.

## 5. Actor and scope matrix

| Stream | Source actor | Foundation actor currently emitted | Scope |
|---|---|---|---|
| Reconciliation terminal outbox | `actor_role_id` | Same role ID | Business |
| Provider usage outbox | `actor_id` supplied by provider-usage caller | Same supplied actor ID | Business |
| Model usage outbox | `actor_role_id` plus optional worker/attempt | Resolver-produced Foundation employee ID, persisted before append | Business |

These actor representations are not interchangeable. Reconciliation and provider usage currently preserve role/supplied actor strings in Foundation; model usage resolves to an authenticated employee. D02 must prove the exact trusted actor source and caller/worker mapping for reconciliation and provider usage. Do not infer a role ID is a human principal. Business scope is explicitly persisted in all three EC-09 streams.

## 6. Append/ack and technical gaps

1. **ReconciliationAuditSink:** Protocol only in bounded search; no concrete adapter/runtime selection. Service inspect, decision-authorized, transaction-failed/ambiguous and partial/mismatched audit calls can fail independently of terminal outbox.
2. **Actor trust:** Reconciliation and provider usage preserve role/actor IDs without a Foundation actor resolver in the relay. Model usage has a concrete resolver implementation, but actual production credential provider and role/worker source remain unselected.
3. **Foundation read completeness:** Reconciliation relay and model relay use `list_audit_events` to confirm deterministic event IDs/content after append ambiguity. Foundation repository API does not expose a pinned snapshot, completeness token or declared count/root; a filtered read returning no event is not itself a proof of absence under partial/incomplete source conditions. No blind append or ack should occur on UNKNOWN.
4. **Failure domains:** source outboxes and Foundation reference SQLite may be separate databases, same machine/admin, or shared failure domain. No approved production persistence, backup/restore or independent anchor configuration is identified.
5. **Provider usage envelope coverage:** prove every reserve/settle/release producer supplies the outbox metadata and that the outbox is in the same transaction as the source state for all reachable production call sites.
6. **Provider metering authenticity:** provider receipt reference/digest and metering are recorded, but D02 must verify adapter-specific evidence validation and that actual units/cost/currency correspond to the exact provider request/attempt. An outbox proves local recording, not independent provider attestation.
7. **Overrun authorization:** Owner approval and exact reservation linkage are checked in the SQLite reference transaction, but production Foundation approval repository must share the settlement connection under current adapter design; no production provider topology or paid-usage decision is approved.
8. **Outbox acknowledgement:** source acknowledgement failure after Foundation append should safely re-confirm deterministic event; fault tests and conflicting same-ID content behavior need to be reviewed for every stream, not generalized from one relay's tests.
9. **Reconciliation case evidence:** evidence verifier, authorizer and reconciliation sink are injected ports; their production implementations and trust roots remain unresolved.
10. **Independent witness:** none of these Foundation events is a Group Tool witness or EC-10 history proof.

## 7. Tests inspected (not executed)

D05 decision identifies these focused suites:
- `tests/test_tia_reconciliation_outbox.py`
- `tests/test_tia_reconciliation.py`
- `tests/test_platform_usage.py`
- `tests/test_provider_execution.py`
- `tests/test_tia_model_usage_governance.py`
- `tests/test_tia_model_usage_audit.py`
- `tests/test_tia_usage_overrun.py`
- `tests/test_tia_governed_provider_integration.py`

The source/test design includes transaction/outbox atomicity, deterministic append-or-confirm, retry after append-before-ack, exact event confirmation, actor resolution, overrun approval binding and ambiguous terminal behavior. This review did not execute tests and does not claim all failure cases are covered or production durability is proven.

## 8. D01 / D04 / Architecture-Security closure

- **D01:** operational queue/incident states for pending/failed/ambiguous outbox, exact retry identity, quarantine, no-blind-retry and owner escalation for unresolved financial settlement.
- **D04:** retain source outbox/event and Foundation relay copy as distinct linked records; minimize cost/receipt/identity metadata; no raw payload/secret; determine retention/legal record treatment separately.
- **Architecture/Security:** verify actor resolver/caller trust, same-connection source mutation + outbox, deterministic Foundation append-or-confirm and completeness, source ack ordering, provider evidence validation and independent failure domains.
- **EC-03:** Owner approval artifact is distinct from actual EC-09 overrun settlement.
- **EC-08:** tool invocation is distinct from provider usage/settlement.
- **AD-040:** independent assurance remains separate and outstanding.

## 9. Collaboration / commercial throughput

EC-09 is accounting/reconciliation evidence, not a general access-control layer. It must not add per-record approvals or witness lookups to routine Group-wide commercial discovery, internal reading, comparison, analysis, verification or coordination. Existing approved Group knowledge-sharing decisions remain intact. Reserve Owner approval for actual reserved financial/paid-usage or overrun commitments where required by the existing policy, not ordinary internal work.

## 10. Non-authorization and status

No paid usage, provider/model selection, procurement, subscription, spending, payment, external provider contract, new event schema/API, common outbox, universal resolver, witness bridge, credentials/key custody, retention/legal hold/deletion, export, replay/restore, deployment or production operation is approved.

EC-09 D02 mapping remains REVIEW REQUIRED pending exact caller/source coverage, trusted actor resolution for reconciliation/provider usage, concrete reconciliation audit-sink disposition, complete-history confirmation semantics and production failure-domain/provider decisions. W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three production gates NOT PROVEN; TIA production integration remains after accepted W7.
