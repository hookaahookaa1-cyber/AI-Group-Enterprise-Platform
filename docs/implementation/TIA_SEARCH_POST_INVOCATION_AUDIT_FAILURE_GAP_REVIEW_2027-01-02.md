# TIA Search Post-Invocation Audit Failure Gap Review — 2 January 2027

## 1. Purpose and boundary

This review records the exact current-main failure boundary when a governed Group Search provider has returned a result but the later TIA application-action audit append fails. It is a source-backed gap review, not a runtime design approval or implementation.

The key distinction is:

- Group provider invocation and usage settlement are governed by the Group Search runtime and its usage ledger/outbox.
- TIA's `tia.discovery.run` application audit is a later, separate Foundation operation.
- TIA Research Run attempt/coverage persistence is a further TIA-side operation performed only after the search method returns successfully.

These are separate state machines. A failure in the last state machine must not be described as proof that the provider did not execute or that its usage was not settled.

## 2. Current source paths

### 2.1 Primary Country Desk handoff path

In `TIAApplication.run_research_desk_as`:

1. The application creates the exact Group SearchRequest and deterministic execution key from the plan/task identity.
2. When no fallback runtime is configured, it calls `run_country_desk_search_as`.
3. `run_country_desk_search_as` authorizes `tia.discovery.run`, reads and validates the exact current TradeRequest, and invokes `execute_country_desk_search_governed`.
4. After the governed call returns, it opens a separate Foundation repository transaction and appends `tia.discovery.run` for resource `country_desk_search`.
5. Only after that method returns does `run_research_desk_as` call `_persist_research_run_coverage_as`.

Source: `src/tia/application.py`, `run_research_desk_as` and `run_country_desk_search_as` (current-main source; the latter's provider call precedes its application audit).

**Failure consequence:** if the TIA application audit append raises after the Group runtime returns, control never reaches `_persist_research_run_coverage_as`. The provider response/usage outcome and TIA coverage persistence are therefore not one atomic operation. This path does not create a TIA `STARTED` / `UNKNOWN` Research Run attempt event before the provider call.

### 2.2 Group SearchRequest execution path

For exploratory requests and the configured failover path, `run_research_desk_as` calls `_run_group_search_request_as` or `_run_group_search_request_with_failover_as`.

The single-provider method currently:

1. Validates the exact request, provider binding, query digest and idempotency key.
2. Attempts to append a payload-free TIA `STARTED` attempt event.
3. Invokes the governed Group runtime.
4. Validates the deterministic Group usage-reservation identity.
5. Opens a separate Foundation transaction and appends the TIA `tia.discovery.run` action.
6. Returns the execution to its caller; only then does the caller persist TIA Research Run coverage and a `FINALIZED` attempt event.

The failover method follows the same broad order: append per-provider `STARTED` intent, invoke the governed provider route, then append the final TIA application action; its caller persists coverage only after it returns.

**Failure consequence:** if the provider returns successfully but the final TIA application audit append raises, the caller does not reach coverage persistence. In the single-provider path the already-written TIA attempt history can remain at `STARTED`; the current code does not append a terminal `UNKNOWN` event specifically for this post-provider application-audit failure. In the failover path, per-provider `STARTED` events can remain without a TIA coverage record. Group usage settlement is a separate governed state and must be reconciled independently.

Sources:
- `src/tia/application.py`, `_run_group_search_request_as`
- `src/tia/application.py`, `_run_group_search_request_with_failover_as`
- `src/tia/application.py`, `_persist_research_run_coverage_as`
- `src/tia/application.py`, `_append_research_run_attempt_event`

## 3. Existing safeguards and their limits

- Group Search uses provider-scoped deterministic attempt/reservation identity derived from Business, provider/version and idempotency key.
- Group owns reservation, provider-receipt verification, settlement and provider-usage audit. These are not substitutes for TIA's application-action audit or TIA's Research Run coverage.
- TIA attempt events support `STARTED`, `FINALIZED`, `UNKNOWN` and `NOT_STARTED`; the PostgreSQL repository enforces one `STARTED` event per run/provider/service.
- TIA attempt-event append is best-effort in `_append_research_run_attempt_event`; exceptions are caught and reported as `False`.
- The existing retry path blocks unresolved `STARTED` or `UNKNOWN` attempts for a parent-linked subset retry and can replay an already-finalized child from durable coverage. That does not by itself establish recovery for a first/full Research Desk execution whose final TIA application audit append fails.
- `TIAApplication._audit` still uses the legacy Foundation `append_audit` call with a fresh random event ID. It does not supply a stable source event identity, typed receipt, exact primary read-back or explicit UNKNOWN reconciliation.

No conclusion is made here that a second provider invocation will necessarily occur: the Group usage guard may independently reject or reconcile reuse of the deterministic reservation. That behavior must be proven by an exact integrated test, not inferred from the TIA code alone.

## 4. Test coverage found and the missing scenario

Current tests cover:
- durable STARTED/UNKNOWN retry blocking for the bounded parent-linked retry flow;
- exact finalized-child replay from durable coverage without provider invocation;
- lost Group settlement commit-acknowledgement recovery for a retry child;
- Group provider/receipt failures remaining UNKNOWN in TIA;
- provider usage settlement evidence linked to TIA attempt metadata.

The bounded search of current-main tests did **not** find an integrated failure-injection case that:
1. lets a real governed test runtime return a successful provider result and settle usage;
2. injects failure at the subsequent TIA `tia.discovery.run` Foundation audit append;
3. inspects both Group usage/settlement and TIA attempt/coverage state;
4. closes and reopens the relevant repositories;
5. retries the exact same request/key; and
6. proves that the provider is not invoked a second time and that the user-visible outcome is accurately reconciled.

The existing tests therefore do not close this exact post-invocation audit-failure boundary.

## 5. Required implementation sequence

1. **Keep the three outcomes separate:** provider invocation/result, Group usage settlement, and TIA application-audit delivery. Never translate a later TIA audit failure into `NOT_STARTED`.
2. **Record ambiguity explicitly:** when the provider result exists but the TIA application audit is rejected, append a payload-minimized TIA `UNKNOWN` attempt outcome tied to the exact run/provider/request/query digest and Group usage-reservation reference, where the durable attempt store is available.
3. **Define recovery for a first/full run:** exact replay must reconcile the existing attempt and Group reservation/receipt before any provider call. An unresolved attempt must not silently become a fresh invocation. If the source cannot prove whether the provider ran, preserve `UNKNOWN`.
4. **Separate result durability from result release:** persist the minimal TIA coverage/result lineage needed for recovery without returning the search result to the caller until the required TIA audit outcome is resolved. Do not lose useful provider evidence merely because the final audit append failed.
5. **Cover both execution paths:** primary Country Desk handoff, single-provider Group SearchRequest, and failover; include first append rejection, append-then-error, lost commit acknowledgement, restart, exact replay, and partial provider completion.
6. **Preserve Group ownership:** do not duplicate provider usage accounting or build another provider ledger in TIA. Use Group's authoritative reservation/receipt/settlement references.

## 6. Non-goals and unchanged gates

This review does not:
- authorize provider activation, credential/account setup, paid use, auto-recharge or external data transfer;
- authorize supplier/buyer communication, RFQ dispatch, offer acceptance or contracting;
- persist raw provider response bodies, query text or snippets as part of this gap review;
- change D05 action classification or create/grant permissions;
- change D03 source retrieval authorization or source-domain policy;
- approve Research Lead persistence classification, retention, freshness or legal hold;
- claim production composition, deployment, worker scheduling or live-provider execution;
- close W0/W1/W2, DB2-L, TIA Production, D01/D02/D04 or Architecture/Security gates.

**Disposition:** SOURCE-BACKED GAP CONFIRMED — implementation and recovery contract remain OPEN. No runtime, test, schema, migration, API, permission, provider configuration, external communication or production behavior is changed by this document.
