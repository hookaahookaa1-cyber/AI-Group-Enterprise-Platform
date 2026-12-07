# W1 D02 EC-09 Provider, Model & Usage Accounting — Exact Source / Outbox / Relay / Actor Mapping
**Date:** 2026-12-07  
**Status:** D02 source mapping / current-main reconciliation only; not an accepted technical contract  
**Policy source:** D05-W1-EC09-001  
**Sources inspected:** `src/tia/agents/reconciliation.py`, `sqlite_reconciliation.py`, `sqlite_usage_overrun.py`, `reconciliation_outbox.py`, `src/ai_group_platform/usage.py`, `src/tia/agents/model_usage_governance.py`, `model_usage_audit.py`, and bounded persistence/F07 review records.  
**Tests inspected (not executed):** `tests/test_tia_reconciliation_outbox.py`, `test_tia_sqlite_reconciliation.py`, `test_tia_reconciliation.py`, `test_platform_usage.py`, `test_tia_model_usage_governance.py`, `test_tia_model_usage_audit.py`, `test_tia_usage_overrun.py`.

## 1. Exact D05 policy boundary

D05-W1-EC09-001 approves exactly:
- `tia.provider_reconciliation.settle_confirmed_result`
- `tia.provider_reconciliation.release_confirmed_not_executed`
- `tia.provider_reconciliation.owner_approved_usage_overrun`
- `tia.provider_usage.reservation_recorded`
- `tia.provider_usage.settled`
- `tia.provider_usage.released_before_invocation`
- `tia.model_usage.reservation_created`
- `tia.model_usage.released_before_invocation`
- `tia.model_usage.invocation_counted`
- `tia.model_usage.invocation_outcome_uncertain`

No blanket `tia.provider_*` or `tia.model_usage.*` family is approved. Provider-overrun approval artifacts/requests/ApprovalRecords remain EC-03; actual owner-approved overrun settlement is EC-09. TIA ToolBroker invocation is EC-08; Group Tool witness is EC-10; SecretAccess is EC-12.

The injected `ReconciliationAuditSink` and `TIAProviderUsageOverrunService.audit_sink` protocol calls (inspect, approval_verified, decision_authorized, transaction_failed_or_ambiguous, partial/mismatched and other service-level outcomes) are **not** among the approved Foundation action values unless a concrete producer/adapter and exact mapping are separately evidenced. A terminal transactional outbox does not prove those protocol calls are durably recorded.

## 2. Three distinct source authorities

| Source | Source state and local evidence | Foundation relay |
|---|---|---|
| Provider-attempt reconciliation | `SQLiteTIAReconciliationStore` case/invocation/provider-usage coordinated transaction and `tia_reconciliation_audit_outbox`; includes Owner-approved overrun settlement in `SQLiteProviderUsageOverrunStore` using same outbox table | `ReconciliationOutboxRelay` |
| Provider usage | `SQLiteProviderUsageGuard` reservation state and `provider_usage_audit_outbox` | Provider-usage branch of `ReconciliationOutboxRelay` |
| Model usage | `SQLiteModelUsageGuard` reservation/lifecycle event and `tia_model_usage_audit_outbox` | Separate `SQLiteModelUsageAuditOutboxRelay` |

These are three source streams, not a single usage ledger. Source rows and Foundation relay copies are linked transport evidence; they must not be merged or double-counted. Relay delivery is not Group Tool witnessing, an independent recovery proof or a provider payment authorization.

## 3. Provider-attempt reconciliation exact mapping

### 3.1 Reconciliation settlement/release

`TIAReconciliationService.resolve`:
1. requires exact Group/Company/Business `Scope`, actor role ID and correlation ID;
2. performs fresh Foundation authorization for `tia.provider_reconciliation.resolve`;
3. reads the case in exact scope and enforces executor/reviewer/evidence-submitter separation;
4. verifies typed provider-result or authoritative no-execution evidence and exact attempt/provider/contract/service/currency binding;
5. calls injected `ReconciliationAuditSink.record(... decision_authorized ...)` before the transaction port;
6. calls `settle_both` or `release_both`, checks coordinated invocation/usage/case states, and calls the injected sink for transaction failure/ambiguity, partial/mismatch or final resolution.

The service-level sink is a Protocol and its concrete composition was not identified in the bounded F07 review. Its events are not automatically Foundation AuditEvents and are not covered by the approved EC-09 relay actions. The terminal source outbox is a separate record written by the transaction store.

`SQLiteTIAReconciliationStore._resolve`:
- verifies the exact stored case, invocation task/tool/idempotency/payload digest/scope and RESERVED usage reservation;
- updates provider usage (SETTLED or RELEASED), invocation state (completed/not_executed) and case state (RESOLVED_SETTLED/RESOLVED_NOT_EXECUTED) in one `BEGIN IMMEDIATE` transaction on the same SQLite connection;
- creates a deterministic source `event_id = SHA256(case_id | action | evidence_digest)`;
- inserts the reconciliation outbox row with case/group/company/business, actor_role_id, action, outcome, evidence digest and creation time in the same transaction;
- commits only after all three state changes and outbox insertion succeed. Identical resolution/evidence is idempotent; conflicting evidence/state is rejected.

| Source action | Source action value | Foundation action | Foundation event shape |
|---|---|---|---|
| `ReconciliationAction.SETTLE_CONFIRMED_RESULT` | `SETTLE_CONFIRMED_RESULT` | `tia.provider_reconciliation.settle_confirmed_result` | resource `tia_provider_reconciliation / case_id`; actor is actor_role_id; Business scope; outcome `RESOLVED_SETTLED`; reason includes source outbox event ID and evidence digest |
| `ReconciliationAction.RELEASE_CONFIRMED_NOT_EXECUTED` | `RELEASE_CONFIRMED_NOT_EXECUTED` | `tia.provider_reconciliation.release_confirmed_not_executed` | same shape; outcome `RESOLVED_NOT_EXECUTED` |
| Owner-approved overrun | `OWNER_APPROVED_USAGE_OVERRUN` in `SQLiteProviderUsageOverrunStore.settle_overrun` | `tia.provider_reconciliation.owner_approved_usage_overrun` | same outbox relay; outcome `RESOLVED_SETTLED`; event ID binds case ID and approval evidence digest |

### 3.2 Owner-approved overrun

The overrun settlement path revalidates the live Foundation Owner approval inside the settlement transaction and compares it to exact case, reservation, Business scope, provider/service, currency, actual units/cost, task, executor role, contract/tool version, idempotency key, payload digest, receipt digest and approved ceiling. It updates usage reservation, invocation ledger and overrun case, then inserts a deterministic outbox event in the same SQLite transaction. The approval artifact itself remains a separate EC-03 record; the EC-09 event is the resulting settlement.

### 3.3 Reconciliation relay

`ReconciliationOutboxRelay._event` maps the source event ID to `tia-reconciliation-outbox:{event_id}`, actor_role_id, Business scope, case resource, source action/outcome, evidence digest and case-derived correlation ID. It attempts Foundation append; if append raises, it queries the exact resource and requires exactly one matching event ID with identical immutable content before treating it as delivered. Source acknowledgement follows append/confirmation only. The source row remains pending if exact confirmation is unavailable, absent, duplicated or conflicting.

The relay batch is bounded and reports pending/delivered/failed IDs and oldest pending time. This proves a reference relay algorithm, not production anchor independence or complete Foundation history.

## 4. Provider usage reservation / settlement mapping

`SQLiteProviderUsageGuard` uses explicit immediate transactions for reserve/settle/release. It validates exact Business policy, active window, currency, quota and paid-use approval. For the EC-09 audit outbox:
- `reserve(... audit_event=...)` accepts optional audit metadata. When supplied, it requires exact deterministic ID `provider-usage-reserved:{reservation_id}`, validates policy/provider/service/business/idempotency/currency binding, and inserts `reservation_recorded` outbox row in the same transaction as RESERVED state. If `audit_event` is omitted, no provider-usage audit outbox row is inserted. Exact caller/composition coverage must therefore be verified before claiming universal reservation audit coverage.
- `settle(... audit_event=...)` accepts optional metadata. When supplied, it requires `provider-usage-settled:{reservation_id}`, validates reservation identity and receipt/metering fields, inserts `usage_settled` outbox row and changes reservation to SETTLED in the same transaction. If audit_event is omitted, no settlement outbox row is inserted.
- `release_before_invocation(... audit_event=...)` requires metadata and exact `provider-usage-not-invoked:{reservation_id}`, validates it against the original reservation outbox, changes RESERVED to RELEASED and inserts `released_before_invocation` outbox row atomically.
- The separate `release()` helper changes a RESERVED reservation without the EC-09 pre-invocation outbox metadata; it is not one of the D05-approved action values and must not be silently treated as `released_before_invocation`.

The provider-usage relay maps only:
- `reservation_recorded` → `tia.provider_usage.reservation_recorded`;
- `usage_settled` → `tia.provider_usage.settled`;
- `released_before_invocation` → `tia.provider_usage.released_before_invocation`.

It creates Foundation IDs prefixed `tia-provider-usage-outbox:`, actor from the source `actor_id`, resource `tia_provider_usage / reservation_id`, Business scope, source outcome/time/correlation, and allowlisted metadata (task/provider/service/tool/idempotency/digest/provider request/receipt refs/units/cost/currency). The relay reuses exact append-or-confirm and acknowledges only after confirmation.

**Important source gap:** if actual units or cost exceed the reservation, the provider usage guard commits `RECONCILIATION_REQUIRED` and raises `UsageSettlementExceeded` before inserting the normal settled outbox row. The later approved reconciliation/overrun path has its own EC-09 event. Do not label the initial overrun state as `settled`; the exact initial state-transition evidence mapping remains to be reconciled against D05 and source requirements.

## 5. Model usage lifecycle mapping

`SQLiteModelUsageGuard` applies only to LOCAL/FREE model tiers. It requires exact Group/Company/Business, provider/model, task/correlation/idempotency/reservation, actor role, target and contract version; worker ID and task-attempt ID must be supplied together when worker-bound.

Every lifecycle event is inserted into `tia_model_usage_events` and `tia_model_usage_audit_outbox` in the same SQLite transaction as reservation state:
- `reserve` → `reservation_created` / Foundation action `tia.model_usage.reservation_created`;
- `release_before_invocation` → `released_before_invocation` / `tia.model_usage.released_before_invocation`;
- `count_invocation` → `invocation_counted` / `tia.model_usage.invocation_counted`;
- `mark_outcome_uncertain` → `invocation_outcome_uncertain` / `tia.model_usage.invocation_outcome_uncertain`.

The local source event ID is generated once and stored; outbox ID is `tia-model-usage:{source_event_id}`. Reservation uniqueness on Business + idempotency key prevents duplicate attempt reservation. OUTCOME_UNCERTAIN consumes quota and cannot be released as pre-invocation.

`SQLiteModelUsageAuditOutboxRelay`:
- requires an injected `ModelUsageActorResolver`;
- resolves role to authenticated Foundation actor for exact scope, or uses the worker-specific resolver with exact worker/role/scope when worker-bound;
- persists `foundation_actor_id` before external append so later retries do not change actor provenance;
- builds Foundation event ID from outbox ID, action from exact event type, resource `tia_model_usage / reservation_id`, Business scope, lifecycle status, event time and correlation;
- uses a bounded reason allowlist; does not serialize details JSON, prompts, tokens, costs or outputs;
- confirms exact immutable event identity/content before source acknowledgement; source ack is a separate transaction and retry-safe.

**Composition limitation:** the resolver is an injected Protocol. Tests demonstrate exact-role and exact-worker behavior, but no concrete production resolver configuration was identified in the bounded source review. Do not claim a production actor resolver exists.

## 6. Actor, scope, identity and transaction matrix

| Stream | Actor currently persisted | Scope | Source identity / idempotency | Mutation + outbox atomicity |
|---|---|---|---|---|
| Reconciliation terminal | `actor_role_id` | Full Group/Company/Business in source row; Foundation event stores Business key only | Deterministic hash of case/action/evidence digest | Same connection transaction with invocation, usage and case |
| Owner-approved overrun | `actor_role_id`; separate Owner approval artifact | Full Group/Company/Business in source row; Foundation Business key | Deterministic hash of case/owner-settlement/approval digest | Same connection transaction with usage, invocation, overrun case and outbox |
| Provider usage | Caller-supplied `actor_id`; source code does not resolve it in relay | Group/Company/Business in outbox; Foundation Business key | Caller-supplied deterministic reservation-bound event ID; reservation/idempotency key | Same provider-usage SQLite transaction when audit_event is supplied |
| Model usage | Role ID plus optional worker/attempt; relay resolves and persists Foundation actor | Full Group/Company/Business; Foundation Business key | Source UUID event ID, stable outbox ID, reservation/idempotency unique constraint | Same model-usage transaction for state, local event and outbox |

The Foundation `AuditEvent` model still lacks event-class ID, source outbox ID, stream/sequence and schema version. Foundation relay copies preserve event IDs and source metadata in bounded reason fields but do not prove independent witness/recovery.

## 7. Excluded service-level reconciliation sink

The `TIAReconciliationService` separately calls injected `ReconciliationAuditSink` for inspect, decision_authorized, transaction_failed_or_ambiguous, partial_or_mismatched_state and final resolved result. This sink is a Protocol; F07 review found tests inject fakes and did not identify a concrete configured durable adapter. D05 EC-09 §2 explicitly excludes these protocol actions from the approved Foundation action list pending a concrete producer/adapter and exact mapping. The terminal transactional outbox does not cover these service-level calls. Do not reuse the terminal outbox or invent new `tia.provider_reconciliation.*` action values to imply coverage.

F07 tests show:
- inspect reads cases before sink append; sink failure prevents returning the list;
- decision_authorized sink failure prevents transaction port entry;
- failure/partial-state sink failure can mask the intended reconciliation partial-failure classification;
- final sink failure after transaction commit is reported as ambiguous and must not invite blind retry.

These are service-level test fakes, not durable Foundation audit evidence.

## 8. Test evidence inspected (not run)

| Test family | Representative coverage | Limits |
|---|---|---|
| `tests/test_tia_reconciliation_outbox.py` | deterministic relay event, append-before-ack retry, lost response, exact conflict, incomplete/duplicate read, provider usage batch and pre-invocation release events | Reference Foundation repository and SQLite source stores; not independent production durability |
| `tests/test_tia_sqlite_reconciliation.py` | coordinated case/usage/invocation transaction, idempotent identical resolution, conflicting evidence denial, rollback, split-connection rejection and ack transaction | Reference SQLite transaction adapter |
| `tests/test_tia_reconciliation.py` | exact scope, Foundation denial, role separation, authoritative no-execution proof, pre-mutation audit failure, final audit ambiguity and service-sink masking characterization | Injected in-memory service audit fake; no concrete sink |
| `tests/test_platform_usage.py` | provider quota, paid-use approval, idempotency, settlement/release, scope isolation, persistence and outbox acknowledgement transaction | Not all callers shown to supply audit_event; no independent source anchor |
| `tests/test_tia_model_usage_governance.py` | exact scope, worker/attempt linkage, quota, uncertain outcome, release, duplicate attempt and persistence | Local model usage guard reference store |
| `tests/test_tia_model_usage_audit.py` | atomic source event/outbox, resolver, exact worker resolution, append/lost-ack/ack retry, incomplete/conflicting read and restart | Fake resolver and reference SQLite/Foundation repositories |
| `tests/test_tia_usage_overrun.py` | Owner approval revalidation, exact binding, idempotent retry, rollback and shared connection checks | Reference runtime factory; not production composition |

Tests were inspected, not executed. No application test pass is claimed.

## 9. D02 / D01 / D04 / Architecture-Security closure conditions

1. Enumerate actual caller/composition paths for provider-usage reserve/settle/release; prove required audit_event metadata is supplied on every approved path or preserve explicit coverage gaps.
2. Reconcile the `RECONCILIATION_REQUIRED` transition and service-level reconciliation audit calls without inventing D05 action values or merging source streams.
3. Identify concrete production composition for `ReconciliationAuditSink` and `ModelUsageActorResolver`, or retain UNKNOWN / NOT_PROVABLE.
4. Prove trusted actor mapping for reconciliation/provider usage role IDs and provider usage actor_id; prove model role/worker resolver against exact scope and assignment. Preserve source actor kind.
5. Preserve full source scope in source records; Foundation Business scope key alone is not full Group/Company ancestry proof. No parsing or inference.
6. Define boundary-specific source append, relay acknowledgement, UNKNOWN, retry and conflict behavior; retain deterministic same-event identity and source outbox pending until exact confirmation.
7. Test actual source/relay composition for append rejection, lost ack, process restart, source ack failure, stale/incomplete Foundation reads, duplicate/conflicting event IDs, provider overrun and model uncertain outcome.
8. Distinguish local source outbox atomicity from Foundation durability and independent recovery. Relay does not imply witness, anchor or EC-11 recovery proof.
9. Reconcile D01 pending/ambiguous settlement and no-blind-retry operations; D04 financial metadata provenance, minimization, historical access and lifecycle; Architecture/Security actor/scope and common-mode failure domains.
10. Apply DEC-GROUP-003: AD-040 external reviewer assignment is not an internal W1 delivery prerequisite. Owner-led internal verification remains required; no independent certification is claimed.

## 10. Non-authorization and disposition

No paid usage, provider/model selection, subscription, procurement, spending, payment, new event action, schema/API/runtime, provider credential/key, permission, retention/legal hold/deletion, witness bridge, replay/restore, deployment or production activation is authorized.

**Disposition:** EC-09 exact source mapping recorded with material conditions. D02 cross-class contract remains draft/unaccepted. D01/D04/Architecture-Security remain bounded/conditional. EC-09 protocol-only service audit and provider usage caller coverage remain unresolved. W1/#521 OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 unaccepted; three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.
