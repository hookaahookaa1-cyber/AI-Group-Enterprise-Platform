# W1 A9 / D02 — Exact failure-type and descriptor boundary review

**Date:** 2026-12-09  
**Evidence baseline:** `main` at `6d0207ce71771673f713ec9afca97cbbf29b9bfc`  
**Status:** TECHNICAL REVIEW — NO RUNTIME AUTHORIZATION

## 1. Purpose

Record the remaining D02 decisions that become visible when the Option A proposal is compared against the current ToolBroker and concrete provider adapter source. This is a review note, not implementation approval.

## 2. Current source observations

1. `src/tia/agents/tool_broker.py` transitions the invocation ledger to `outcome_unknown` before it discovers and invokes the optional provider reconciliation hook.
2. The hook is discovered structurally with `getattr(adapter, "record_reconciliation_case", None)`. The registry stores adapters as `Any`; the generic ToolBroker receives an adapter mapping. The in-repository provider factory creates the known Discovery and Website Inspection adapters, but the full deployed/custom composition boundary remains unproven.
3. `src/tia/provider_tool_adapters.py::_ProviderUsageAdapter.record_reconciliation_case` currently uses `isinstance(error, (ProviderOperationFailed, ProviderAccountingFailed))`. Thus subclasses are accepted by the concrete hook today. It then reads `error.reservation_id`, and for the overrun branch reads `error.receipt`.
4. `ProviderUsageReceipt` is frozen/slotted and validates required strings, currency, units and cost, but does not independently bound identifier lengths. A subclass is not excluded by the current `isinstance(receipt, ProviderUsageReceipt)` check in the executor.
5. The proposed descriptor's purpose is to ensure the hook can receive only a closed, source-specific failure record, not an exception object or exception-derived ambient state.
6. If hook processing fails, ToolBroker raises a normalized error chained from the hook exception and does not proceed to the terminal outcome-unknown audit append. If the hook succeeds but the terminal audit append fails, a separate normalized error is raised from the audit exception. If both succeed, the original provider invocation exception is re-raised to the caller. The descriptor alone does not sanitize that caller-visible exception or other exception sinks.

## 3. D02 decisions required before implementation

### 3.1 Exact class matching

The implementation contract should explicitly choose between exact-type matching and subclass matching.

**Recommended narrow rule for review:** map only when `type(invocation_error) is ProviderOperationFailed` or `type(invocation_error) is ProviderAccountingFailed`. Unsupported subclasses and all other exception types produce no provider-usage descriptor. This avoids invoking overridable subclass attributes/properties while constructing the descriptor and matches the proposal's closed-form intent.

D02 must confirm whether exact type identity is required, or identify a concrete trusted subclass contract and tests if subclass support is intentionally retained. Do not leave this implicit.

### 3.2 Receipt type and descriptor invariants

The descriptor should be a frozen/slotted record with only:
- `failure_kind`: one of the two fixed literals;
- `reservation_id`: the typed failure's reservation identifier;
- `receipt`: absent for operation failure; optional exact `ProviderUsageReceipt` for accounting failure.

D02 must decide whether receipt acceptance uses exact type identity (`type(receipt) is ProviderUsageReceipt`) or a documented trusted subtype protocol. The descriptor constructor must reject inconsistent combinations (operation failure with receipt; unknown kind; wrong receipt type; malformed reservation ID). The adapter must continue independently revalidating reservation, Business scope, provider, service, attempt, currency, units and cost before persistence.

### 3.3 Descriptor construction location and trust boundary

Construct the descriptor at the ToolBroker catch boundary, after durable `outcome_unknown` transition and before optional hook invocation. Do not pass the raw exception, its message/args, class-name string, traceback, context/cause, or arbitrary metadata to the hook. Do not move provider identity, policy, or reservation authority into task payload fields. The existing provider-specific adapter/factory route remains; no new port, service, queue, store, or composition layer is proposed.

For unsupported exception types, do not call the provider-usage hook with a generic descriptor. Preserve `outcome_unknown` and non-replayability, then continue the existing terminal audit attempt.

### 3.4 Hook and audit failure ordering

The current sequential behavior has an important limitation: a hook exception prevents the terminal audit append from being attempted. D02/D01 must explicitly decide whether this ordering is accepted for this bounded increment or whether the hook failure should be captured locally while the terminal audit attempt still runs. Any change must preserve both independent outcomes, must not mask one with the other, and must treat append-then-error/lost acknowledgement as UNKNOWN. No blind replay is permitted.

This is not silently solved by the descriptor. If the ordering remains unchanged, document and test it as a deliberate limitation; if changed, define deterministic caller-visible precedence and both-fail evidence.

### 3.5 Caller-visible exception behavior

When hook and audit both succeed, the original invocation exception remains caller-visible. The descriptor constrains only the hook argument. D01/D02 must decide whether this is acceptable for the present narrow change and explicitly keep other sinks (logging, tracing, crash reports, metrics, CI artifacts, exports and recovery tooling) in the A9 evidence scope. Do not claim global exception sanitization.

## 4. D04 storage-path observations to retain

The source-bound census confirms:
- `ProviderUsagePolicy` limits policy/business/provider/service IDs to 128 characters.
- `SQLiteProviderUsageGuard.reserve` limits reservation IDs to 128 characters and idempotency keys to 256 characters.
- `ProviderUsageReceipt.provider_request_id` and `provider_receipt_ref` have no constructor-level maximum. They are persisted in `provider_usage_audit_outbox` and in `tia_provider_usage_overruns`, both using SQLite `TEXT` columns without length `CHECK` constraints.
- `ProviderContract.contract_version` is required but not length-bounded and is copied into reconciliation/overrun records, also stored as SQLite `TEXT` without a length check.
- The ordinary `tia_reconciliation_cases` schema does not store provider request/receipt reference fields; the overrun path and provider usage audit outbox do.

The earlier blanket UTF-8-byte candidate ceilings remain withdrawn. D04 must validate any new limit against producers, consumers, tool references, audit relay, exports, Owner-approval bindings and historical rows. Do not silently truncate or impose a stricter byte limit on fields whose existing bounds are character-count based.

## 5. Minimum D02 acceptance tests

1. Exact `ProviderOperationFailed` maps to operation failure with no receipt.
2. Exact `ProviderAccountingFailed` maps to accounting failure and carries only an exact typed optional receipt.
3. Subclasses and unrelated exceptions do not reach the provider hook.
4. The hook cannot access exception message, args, context, cause, traceback or arbitrary attributes.
5. Descriptor rejects unknown kind, malformed reservation ID, wrong receipt type and inconsistent kind/receipt combinations.
6. Adapter independently rejects wrong Business reservation, provider, service, attempt, currency, units and cost.
7. Missing hook remains a no-op and is not counted as successful reconciliation.
8. Hook failure, audit failure, both-fail, and append-then-error/lost-ack cases retain UNKNOWN/non-replayable state and preserve business-vs-audit outcome separation.
9. Caller-visible exception behavior is asserted for every branch; no test claims that the descriptor sanitizes unrelated sinks.

## 6. Status

This note changes documentation only. It does not change runtime, tests, schema, APIs, permissions, provider configuration, credentials, keys, telemetry, retention, exports, deployment or production behavior. No application tests were run.

D02 remains DRAFT / NOT ACCEPTED pending explicit technical review of exact-type semantics, descriptor invariants, hook/audit ordering and caller-visible behavior. D04, D01 and Architecture/Security remain OPEN. A9 remains OPEN / NOT PROVEN. W1/#521 remains OPEN / BLOCKING W2.
