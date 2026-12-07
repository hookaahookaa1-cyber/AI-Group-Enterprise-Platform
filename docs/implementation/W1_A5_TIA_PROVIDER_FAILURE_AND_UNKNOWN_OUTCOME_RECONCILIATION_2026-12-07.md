# W1 A5 — TIA provider failure and UNKNOWN outcome reconciliation

**Date:** 2026-12-07  
**Status:** SOURCE RECONCILIATION / PARTIALLY EVIDENCED / OPEN  
**Scope:** Current PR branch inspection of GovernedProviderExecutor, ProviderUsageGuard/SQLite usage reservations, TIA Discovery and Website Inspection adapters, ToolBroker outcome handling, effect/fencing matrix and existing tests.  
**Authority boundary:** Documentation/source inspection only. No runtime implementation, provider contract, API/schema, permission, credential, key, retention, replay, restore, deployment or production action is authorized.

## 1. Executive disposition

The current implementation has a meaningful reservation and non-replay foundation:
- Business-scoped usage is reserved before Discovery provider entry.
- Reservation identity is derived from exact Business, registered provider and invocation idempotency key; reservation uses `reject_existing=True`.
- Async provider timeout, cancellation and generic operation exceptions become `ProviderOperationFailed`; the reservation remains `RESERVED`.
- ToolBroker records ambiguous provider entry as `outcome_unknown`; a repeated invocation is blocked by the existing ToolInvocationLedger and provider usage reservation.
- A typed provider receipt is validated against provider, service, attempt identity and currency. Usage settlement and its immutable usage-audit outbox record are committed together in the SQLite reference adapter.
- Missing/mismatched receipt or settlement failure becomes `ProviderAccountingFailed`; usage remains reserved or becomes `RECONCILIATION_REQUIRED`, and the ToolBroker invocation is not safely replayable.

However, A5 is not closed. The current provider executor classifies every ordinary exception thrown after entering `operation()` as `ProviderOperationFailed`, without distinguishing provider-declared definitive rejection/no-effect from timeout, connection loss, cancellation or lost response. The caller cannot use this exception to infer whether the provider performed work. This is conservative for replay, but too coarse for operational reconciliation.

There is also a separate boundary in Website Inspection: the pinned HTTP fetch occurs before the governed parser usage reservation and has no task fencing token. A fetch failure can occur after the ToolBroker adapter was entered but before parser provider execution. The parser and fetch are separate operations; neither local usage reservation nor ToolInvocationLedger proves an atomic downstream fence or a zero-effect outcome for the fetch.

**A5 disposition: PARTIALLY EVIDENCED / OPEN.** Current behavior preserves ambiguity and blocks blind replay in tested paths, but per-provider definitive failure semantics, status/receipt resolution, and exact caller/ledger/usage/provider state conformance remain incomplete.

## 2. Source-level state and error classification

### 2.1 Existing provider executor contract

Source: `src/ai_group_platform/provider_execution.py`.

Observed exception types:
- `ProviderInvocationNotStarted(reservation_id)`: documented as provider adapter not entered and exact reservation released.
- `ProviderOperationFailed(reservation_id)`: message explicitly says provider operation failed **or has an unknown outcome**; reservation retained.
- `ProviderAccountingFailed(reservation_id, receipt=None)`: usage cannot be safely metered; reservation retained. A typed receipt may be attached for overrun reconciliation.

The async execution sequence is:
1. Validate operation/receipt callbacks and reserve usage under exact Business/provider/service/policy/idempotency identity.
2. Emit `usage_reserved`.
3. If this pre-invocation event fails, attempt atomic `release_before_invocation` with a source-bound not-invoked outbox event. If release succeeds, raise `ProviderInvocationNotStarted`. If release is unavailable/fails, raise `ProviderAccountingFailed`; the provider operation was not entered by this executor path, but the exception type alone does not express that fact.
4. Enter and await the provider operation.
5. Any `Exception` or `asyncio.CancelledError` after operation entry emits best-effort `usage_reconciliation_required` and raises `ProviderOperationFailed`. The reservation remains RESERVED. No provider-native definitive-no-effect classification is currently consumed here.
6. On a returned result, extract and validate a typed `ProviderUsageReceipt`. Provider ID, service ID, attempt ID and currency must match the reserved operation.
7. Settle from the receipt. Successful settlement and immutable usage-audit outbox record are written transactionally by the SQLite usage guard.
8. Receipt extraction/validation, cancellation or settlement failures become `ProviderAccountingFailed`; over-reservation moves the reservation to `RECONCILIATION_REQUIRED` and retains the typed receipt when available.

The synchronous `execute` variant has coarser handling: operation exceptions become `ProviderOperationFailed`; metering/settlement exceptions become `ProviderAccountingFailed`. It does not provide the async pre-invocation release protocol.

### 2.2 What current exceptions do and do not prove

| Observed condition | Current representation | What is established | What is not established |
|---|---|---|---|
| Policy/provider/service mismatch before reserve/operation | UsageControlError | Provider callback is not entered by this path | No provider operation occurred elsewhere |
| `usage_reserved` audit fails and release succeeds | ProviderInvocationNotStarted | Executor did not enter provider operation; reservation released with not-invoked record | No separate Website HTTP fetch occurred before executor entry |
| Pre-invocation release fails | ProviderAccountingFailed | Provider operation was not entered by this executor sequence | Exception class alone does not expose definitive no-invocation state to all callers |
| Provider operation raises timeout/connection error/cancellation | ProviderOperationFailed | Provider operation was entered; reservation retained; automatic replay blocked | Whether provider committed/processed the request |
| Provider operation raises a deterministic-looking exception | ProviderOperationFailed | Operation raised after entry | That it was rejected before processing; no provider-specific contract currently proves this |
| Provider returns but receipt missing/malformed/mismatched | ProviderAccountingFailed | Result was returned to executor; accounting identity is untrusted/incomplete; reservation retained | Exact billable usage or a complete provider operation receipt |
| Typed receipt exceeds reservation | ProviderAccountingFailed + receipt; reservation RECONCILIATION_REQUIRED | Provider reported usage/cost above reserved ceiling | Any permission to silently accept the overrun or raise quota |
| Settlement transaction commits | ProviderExecutionReceipt; reservation SETTLED | Local usage settlement and immutable usage-audit outbox event committed together in the reference SQLite adapter | Foundation delivery completed, production durability, or downstream business effect beyond the provider receipt |
| Settlement commits but best-effort usage notifier fails | Executor still returns receipt when settlement event is transactionally recorded | Local settlement/outbox remains authoritative | External Foundation audit delivery/notification completed |

The `ProviderOperationFailed` name is not a definitive failure code. Its explicit contract intentionally combines known operation failure and unknown outcome. Do not infer safe retry from exception message, HTTP status, exception class name, or transport-library defaults without a provider-specific accepted contract.

## 3. TIA adapter-specific boundaries

### 3.1 Discovery

`_DiscoveryToolAdapter` calls the registered provider inside `GovernedProviderExecutor.execute_async` after a Business-scoped reservation. The invocation key is passed to the provider, and the adapter requires `ProviderAdapterResponse` with a typed receipt and CandidateSeed results.

The stable usage identity is derived from Business ID, provider ID and ToolBroker idempotency key. Existing reservation rejects reuse. A provider timeout or cancellation retains the reservation and is non-replayable.

Limits:
- Passing the idempotency key does not prove remote provider deduplication.
- ProviderOperationFailed does not distinguish provider-side definitive rejection from a processed request with lost response.
- There is no common provider status lookup interface in the inspected adapter contract.
- No monotonic task-generation fence is defined by the Discovery adapter/provider registration interface.
- A provider receipt proves only what its provider-specific semantics define; current typed shape does not itself document a remote atomic deduplication guarantee.

### 3.2 Website Inspection

`_WebsiteInspectionToolAdapter` first calls `PinnedWebsiteHTTPFetcher.fetch`; only after receiving the page document does it enter the governed parser executor and reserve parser usage.

Therefore there are at least two external/read boundaries:
1. HTTP fetch (before governed parser reservation).
2. Registered parser provider operation (after reservation).

The fetcher and parser interfaces do not accept a task fencing token. Fetch cost/usage is not represented by the parser usage reservation. A fetch exception after adapter entry may be represented by ToolBroker as generic ambiguous adapter failure even though parser execution was not entered; the HTTP fetch itself may nevertheless have made a network request. Do not label this globally as `NOT_EXECUTED` or `no external effect`.

A5 must keep fetch and parser outcomes separately attributable and account for fetch usage where applicable. No production fetch billing or remote status capability is established by this source review.

### 3.3 ToolBroker and task lifecycle

The existing effect/fencing matrix states:
- ToolBroker's local claim and lease checks do not create a downstream atomic effect fence.
- Ambiguous adapter outcomes are non-replayable and require reconciliation.
- Task `NEEDS_REVIEW` quarantine prevents automatic duplicate task execution; it does not prove that a remote provider did not process the request.
- READ_ONLY calls may still consume quota, incur charges and return ambiguous results.
- No concrete TIA external-send adapter was found; outbound paths remain disabled pending destination idempotency and reconciliation.
- No alternate-worker failover after ambiguous provider/tool entry.

Do not promote task terminal status or a local usage status into proof of provider-side outcome without the corresponding provider receipt/status evidence.

## 4. Existing test evidence inspected (not executed)

Inspected `tests/test_provider_execution.py` includes:
- reserve before provider and settle from explicit metering;
- policy/provider/service mismatch prevents provider callback;
- ambiguous provider failure retains RESERVED reservation;
- metering failure retains reservation;
- usage overrun moves to RECONCILIATION_REQUIRED and blocks future reservations;
- duplicate idempotency key blocks provider operation replay;
- async usage-reserved audit failure can release before provider entry;
- reservation-audit outbox insertion failure rolls back the local reservation;
- concurrent pre-invocation release has one winner;
- async provider timeout retains reservation and blocks replay;
- async cancellation retains reservation;
- missing/mismatched typed receipt retains reservation;
- typed receipt over reservation requires reconciliation.

Inspected `tests/test_tia_governed_provider_integration.py` includes:
- Discovery provider success through ToolBroker and cached replay without second provider call;
- Foundation denial and scope mismatch block provider call;
- unknown Discovery outcome is not replayed and creates one reconciliation case;
- cancellation after provider entry retains reservation and blocks replay;
- usage-reserved audit failure produces ProviderInvocationNotStarted and blocks replay;
- usage overrun creates a separate case after invocation becomes unknown;
- Website Inspection persists typed evidence and usage settlement;
- URL/private-DNS and provider-contract admission checks.

These tests provide useful local reference-adapter evidence, not provider-specific remote idempotency/status proof, production durability, or complete lost-response behavior. No tests were run in this increment.

## 5. Required A5 classification and evidence contract (proposal; not accepted)

The following is a source-reconciliation proposal for review, not an approved shared enum/API or a request to change runtime now.

| Proposed class | Required proof | Replay/retry posture |
|---|---|---|
| `REJECTED_BEFORE_PROVIDER` | Trusted local pre-entry boundary proves provider operation was not entered; any earlier separate fetch/network action is accounted for independently | A retry may be considered only after same operation identity and reservation-release evidence are reconciled |
| `PROVIDER_REJECTED_NO_EFFECT` | Concrete provider contract and authenticated provider evidence prove request was rejected before processing/effect; provider-specific code/status semantics documented | Retry only if provider contract explicitly permits it and the same operation identity is preserved |
| `PROVIDER_OUTCOME_UNKNOWN` | Provider operation entered but timeout/cancellation/connection loss/lost response or ambiguous exception prevents proof of outcome | No automatic replay or alternate-worker failover; same-identity receipt/status reconciliation |
| `PROVIDER_RESULT_RECEIVED_ACCOUNTING_UNKNOWN` | Provider returned a result but receipt validation, usage metering, settlement or local acknowledgement is incomplete/ambiguous | Preserve result reference and reservation; do not repeat provider call; reconcile accounting |
| `PROVIDER_SETTLED` | Exact typed provider receipt accepted and local usage settlement/outbox committed; provider contract defines receipt meaning | Do not repeat; downstream evidence delivery remains separate |
| `PROVIDER_SETTLEMENT_CONFLICT` | Conflicting provider receipts, mismatched identity, duplicate/conflicting status, or inconsistent local settlement evidence | Quarantine for same-identity review; never widen scope or select a convenient receipt |

Minimum metadata is payload-free: stable operation/idempotency identity, exact Business scope, provider ID and contract version, service/tool identity, provider request/receipt reference when supplied, normalized error code, reservation ID/status, timestamps, evidence references and correlation. Do not store secret material, credentials, tokens, raw provider response bodies or unbounded exception text.

### Retry rule

Retry is not a synonym for exception handling. It is a separately authorized decision that requires:
- definitive no-effect proof for the exact provider operation, or provider-documented idempotent replay that returns the original operation result;
- same Business/provider/service/operation identity and canonical payload binding;
- no replacement key merely to bypass an existing RESERVED/UNKNOWN record;
- no worker failover after ambiguous entry;
- destination/provider contract proof for any claim of remote deduplication.

If the provider cannot supply these capabilities, retain UNKNOWN and require manual or deterministic reconciliation. Do not block unrelated authorized Group-wide commercial research/reads; this rule applies to the exact operation with uncertain provider state.

## 6. Required conformance evidence before A5 closure

1. **Provider contract matrix:** each registered provider/service's definitive rejection codes, processing semantics, idempotency scope/retention, request ID, receipt semantics, status lookup, cancellation behavior, rate-limit behavior, retry-after contract, and remote deduplication evidence.
2. **Operation identity:** verify stable provider key and payload binding across task retry, worker attempt, process restart and repeated call. Document whether attempt identity is intentionally stable or distinct from business operation identity.
3. **Failure injection:** pre-entry policy failure; usage reservation failure; reserved-audit failure with successful release; reserved-audit failure with failed/ambiguous release; provider definitive reject; timeout before server receipt; timeout after server commit; cancellation during request; connection loss after provider commit; result returned but receipt malformed/missing; receipt identity mismatch; settlement DB failure before commit; settlement commit with lost acknowledgement; outbox relay failure.
4. **State matrix:** for every case, record caller result, ToolInvocationLedger state, usage reservation/outbox state, provider state/evidence, whether provider/fetcher/parser was entered, and permitted next action.
5. **Website fetch split:** independently classify fetch success/failure/timeout, parser not entered/entered, fetch metering and parser metering; prove no false `NOT_EXECUTED` assertion for a fetch that was already attempted.
6. **Same-identity reconciliation:** receipt/status lookup or a deterministic provider-specific manual evidence workflow; conflicting/absent results remain UNKNOWN.
7. **Restart/concurrency:** prove existing no-replay and reservation identity across process restart, concurrent duplicate callers, task lease expiry and fencing-generation advance. SQLite tests remain reference evidence only.
8. **Redaction and audit:** verify all logs/events/receipts/errors/cases/outbox data contain only bounded metadata and preserve original source error classification without secrets/private response bodies.

No provider is presumed to support status lookup or definitive no-effect responses until its exact contract and tests are reviewed.

## 7. Commercial, security and governance guardrails

- This work does not add approvals to routine internal reads, research, comparison, verification or Group-wide knowledge reuse.
- READ_ONLY provider execution can still have cost/quota and uncertain remote outcomes; preserve its usage accounting and non-replay behavior without turning audit witness eligibility into access control.
- Approval for a future external commercial action remains separate from provider idempotency, delivery proof and status reconciliation.
- No paid provider, live credential, external outreach, production scheduler or production deployment is enabled by this review.
- No parallel effect journal; `ToolInvocationLedger` remains the single TIA effect record. Provider usage reservation and its audit outbox remain usage accounting evidence, not a second business-effect journal.
- Owner-reserved decisions remain required for material provider, topology, trust-root/key, retention/legal, deployment and production activation decisions.
- DEC-GROUP-003 means external independent reviewer appointment is not an internal delivery prerequisite. Owner-led internal verification remains required; no independent certification is claimed.

## 8. Current gate status

- A5: **PARTIALLY EVIDENCED / OPEN**.
- A1–A4 and A6–A10: unchanged; remain OPEN or partially evidenced as recorded in the crosswalk. This document does not close adjacent controls.
- D02 v0.2: DRAFT / NOT ACCEPTED.
- GAP-06 / GAP-07: OPEN.
- W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- Three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.

Documentation/source inspection only. No tests were run. No runtime/API/schema/provider/credential/key/permission/retention/replay/restore/deployment/production change was made or authorized.
