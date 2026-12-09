# W1 A9 / D02 — Option A bounded contract review

**Date:** 2026-12-09  
**Evidence baseline:** `main` at `1674748e9337090f799aeb7086c81fb3e142a1d8` (source-bound follow-up census)  
**Status:** TECHNICAL REVIEW PACKET — OWNER DIRECTION RECORDED; D02 / D04 / D01 / ARCHITECTURE-SECURITY ACCEPTANCE REQUIRED; NO RUNTIME AUTHORIZATION

## 1. Purpose and scope

Translate Owner's selected Option A into a narrow, reviewable contract for the existing TIA provider-usage reconciliation hook. The intended implementation delta remains limited to replacing the raw exception-object argument with a closed, immutable, source-specific descriptor. It does not add a port, queue, service, durable store, alert path, or new composition layer.

This packet is a proposal for technical acceptance. It does not authorize runtime implementation, provider activation, credentials, external calls, deployment, or production changes.

## 2. Verified current-main facts

The following are source observations from the baseline above:

1. `ToolBroker` marks the invocation `outcome_unknown` before it dynamically discovers `record_reconciliation_case`; it currently passes the original exception as `error=invocation_error`.
2. The concrete provider adapters created by `build_provider_tool_bindings` are `_DiscoveryToolAdapter` and `_WebsiteInspectionToolAdapter`; both inherit `_ProviderUsageAdapter.record_reconciliation_case`.
3. The current hook filters `ProviderOperationFailed` and `ProviderAccountingFailed`, derives the expected reservation from authenticated Business scope plus invocation identity, checks the exact reservation, and uses a typed receipt for the `RECONCILIATION_REQUIRED` overrun case.
4. `ProviderOperationFailed` contains `reservation_id`. `ProviderAccountingFailed` contains `reservation_id` and optional `ProviderUsageReceipt`.
5. `ProviderUsageReceipt` is frozen/slotted and validates non-empty identifiers, three-letter uppercase currency, non-negative integer units and finite non-negative cost. It does not cap the lengths of `provider_id`, `service_id`, `attempt_id`, `provider_request_id`, or `provider_receipt_ref`.
6. The effective provider-usage path has existing **character-count** bounds in `ProviderUsagePolicy`: `policy_id`, `business_id`, `provider_id` and `service_id` must each be non-empty and at most 128 characters. `ProviderUsageBinding` itself checks only non-empty policy/service IDs, but the usage guard resolves the policy and enforces provider/service equality. `ProviderRegistration.provider_id` and `ProviderContract.contract_version` have no corresponding maximum in their own constructors; `contract_version` is copied into reconciliation/overrun records and therefore remains a distinct unbounded field.
7. `SQLiteProviderUsageGuard.reserve` already caps `reservation_id` at 128 characters and `idempotency_key` at 256 characters. The current derived reservation ID (`tia-usage-reservation:` plus a SHA-256 hex digest) is 87 ASCII characters; the derived attempt/idempotency key (`tia-usage:` plus provider ID, separator and digest) is at most 203 characters when the provider ID is at its effective 128-character policy limit. These are application-level checks; SQLite columns are `TEXT` without corresponding `CHECK(length(...))` constraints.
8. `ProviderUsageReceipt` itself does not bound `provider_request_id` or `provider_receipt_ref`. Both are persisted in `provider_usage_audit_outbox`; the overrun case stores both in `tia_provider_usage_overruns`, whose columns are also unconstrained `TEXT`. `provider_id` and `service_id` are indirectly limited by the matching usage policy in the governed path, not by the receipt constructor. `attempt_id` is checked against the generated bounded usage key by the executor/adapter path.
9. Registry storage accepts `adapter: Any`; the provider factory validates provider identity, contract version and provider operation capability, but does not validate a reconciliation-hook signature or hook implementation type. The generic ToolBroker adapter path remains structurally extensible. The source census is bounded evidence, not proof of every deployed composition or dynamic registration path.

## 3. Proposed descriptor and call shape

Candidate immutable descriptor:

```python
@dataclass(frozen=True, slots=True)
class ProviderReconciliationFailure:
    failure_kind: Literal[
        "provider_operation_failed",
        "provider_accounting_failed",
    ]
    reservation_id: str
    receipt: ProviderUsageReceipt | None = None
```

Candidate invariants:

- Only exact recognized `ProviderOperationFailed` and `ProviderAccountingFailed` instances may be mapped.
- `provider_operation_failed` carries no receipt.
- `provider_accounting_failed` carries an optional exact `ProviderUsageReceipt`; the existing adapter still requires a matching receipt when the reservation is `RECONCILIATION_REQUIRED`.
- `reservation_id` is copied from the typed failure and independently compared by the adapter with the reservation derived from the exact Business scope and invocation key.
- Receipt identity and accounting values are revalidated by the adapter against provider, service, attempt, currency, units and cost before persistence.
- The descriptor contains no exception object, message, args, class-name string, context, cause, traceback, formatted traceback, arbitrary provider payload, task payload, or caller-supplied metadata.
- No generic fallback descriptor is constructed for unsupported exception types.

Candidate hook call:

```python
await register_unknown(
    context=context,
    tool_ref=tool_ref,
    idempotency_key=idempotency_key,
    payload_digest=payload_digest,
    failure=failure_descriptor,
)
```

The existing provider-specific hook and factory path remain in place. The descriptor is not a universal error envelope and must not be reused for Foundation audit events, TIA tool audit events, SecretAccess audit, witness records, or provider-native receipts.

## 4. Field minimization and length bounds — D04 decision required

The follow-up source census distinguishes existing application-level limits from genuinely unbounded receipt fields. The limits below are source observations or candidate ceilings for D04 review; no new limit is accepted by this packet.

| Field | Current source-enforced bound | Proposed treatment |
|---|---|---|
| `reservation_id` | `SQLiteProviderUsageGuard.reserve`: non-empty, <=128 characters; current derived value is 87 ASCII characters | Reuse existing 128-character rule; do not introduce a stricter UTF-8-byte rule without compatibility evidence |
| `policy_id` | `ProviderUsagePolicy`: non-empty, <=128 characters | Reuse existing policy bound |
| `provider_id` | <=128 characters in `ProviderUsagePolicy`; registry/receipt constructors alone do not bound it | Preserve effective governed-path bound; decide whether registry constructor should mirror it |
| `service_id` | <=128 characters in `ProviderUsagePolicy`; `ProviderUsageBinding` itself only checks non-empty | Preserve effective governed-path bound; decide whether binding constructor should mirror it |
| `attempt_id` | Receipt constructor has no bound; executor/adapter requires exact generated usage key. The derived key is <=203 characters under the 128-character provider policy bound; reserve caps idempotency keys at 256 characters | Enforce exact derived-key equality; avoid an independent conflicting limit |
| `provider_request_id` | No maximum in receipt, outbox, or overrun-case validation/schema; stored as SQLite `TEXT` | Candidate ceiling 256 characters for D04 review only |
| `provider_receipt_ref` | No maximum in receipt, outbox, or overrun-case validation/schema; stored as SQLite `TEXT` | Candidate ceiling 512 characters for D04 review only |
| `contract_version` | Non-empty in `ProviderContract`, no maximum; persisted in reconciliation/overrun case records | Candidate ceiling 128 characters for D04 review only; check tool-reference and approval-binding compatibility |

The existing limits are expressed in **characters**, not UTF-8 bytes. The prior draft's blanket candidate-byte table is withdrawn: it did not adequately distinguish existing application bounds from unbounded fields and could impose stricter behavior on non-ASCII identifiers without evidence. D04 must choose one consistent measurement rule for any new ceilings and inspect all producers, consumers, persisted records, tool-reference derivation, audit outboxes, exports and approval bindings before accepting them.

Do not silently truncate. If a future accepted limit rejects a value, reject before creating the reconciliation/overrun record, keep the invocation `outcome_unknown`, preserve the reservation as unresolved/non-replayable, and ensure the failure itself does not leak raw provider data. D04 must also decide whether historical rows need read compatibility or a migration; SQLite `TEXT` declarations alone do not provide a maximum-length constraint.


## 5. Unsupported exceptions and adapter reachability

- For the two exact recognized provider usage exception forms, construct the descriptor and call the existing hook if present.
- For any other exception type, do not call the provider-usage hook with a generic descriptor. Keep the invocation `outcome_unknown`, keep it non-replayable, and continue the existing terminal audit attempt.
- A missing hook remains a no-op as today; it must not be interpreted as successful reconciliation.
- A structurally present hostile hook may receive only the descriptor and existing authenticated context/identity arguments, never the raw exception. It can still fail or misuse descriptor data; conformance and fault tests remain required.
- The source review establishes the in-repository factory path but not every deployed/custom adapter composition. Architecture/Security must decide whether the current bounded factory evidence is sufficient for this narrow change. Do not add a new composition layer by default; Option B is contingency-only if concrete evidence shows Option A cannot constrain reachability adequately.

## 6. Failure and caller-visible behavior matrix

The descriptor changes only the hook input. It does not, by itself, solve every exception sink or alter transaction semantics.

| Scenario | Existing behavior observed | Required contract decision / invariant |
|---|---|---|
| Recognized provider failure; hook succeeds; terminal audit succeeds | Original invocation exception is re-raised | Preserve caller-visible failure semantics unless D01/D02 explicitly accepts a narrower safe wrapper; no replay |
| Unsupported exception; audit succeeds | No provider descriptor should be sent; original exception currently re-raised | Keep `outcome_unknown`; no generic provider case; no replay |
| Hook fails | `ToolBrokerError` is raised chained from hook exception | D01/D02 must decide safe caller-visible form and diagnostic handling; raw hook exception must not be copied into the descriptor |
| Terminal outcome-unknown audit append fails | `ToolBrokerError` is raised chained from audit exception | Preserve unresolved audit delivery explicitly; decide exception chaining without conflating business outcome and audit outcome |
| Hook and terminal audit both fail | Current sequential path surfaces hook failure first and does not reach the terminal audit append | Fault-test and explicitly record this ordering; invocation remains `outcome_unknown` and non-replayable |
| Audit append commits but acknowledgement is lost | Caller cannot infer append outcome from exception alone | Preserve UNKNOWN/append-ack ambiguity; no blind replay or false claim of audit absence |

Important boundary: when hook and audit both succeed, the current caller still receives the original invocation exception. This packet does not claim that the descriptor sanitizes the caller, tracing, logs, crash reporting, CI artifacts, metrics, exports, or other sinks. Those remain separate A9 evidence and acceptance work. Do not expand this bounded Option A increment into a general exception-sanitization project without evidence and an explicit decision.

## 7. Minimum acceptance tests before runtime implementation

1. Exact `ProviderOperationFailed` maps to the operation-failed kind, exact reservation ID and no receipt.
2. Exact `ProviderAccountingFailed` maps to the accounting-failed kind and preserves only an optional exact typed receipt.
3. Unsupported exception subclasses/types do not reach the provider hook as a generic descriptor; ledger remains `outcome_unknown` and replay remains blocked.
4. Descriptor and receipt reject missing, wrong-type, malformed and over-limit fields; no truncation occurs.
5. Wrong reservation, provider, service, attempt, currency, units or cost cannot create a reconciliation/overrun case.
6. RESERVED and RECONCILIATION_REQUIRED paths retain their distinct existing semantics; overrun still requires the matching receipt.
7. Hostile hook tests prove that raw exception message, args, context, cause and traceback are not reachable from the hook argument.
8. Hook-success, hook-failure, audit-success, audit-failure, both-fail and append-then-error/lost-ack paths preserve UNKNOWN/non-replayable state and business/audit outcome separation.
9. Caller-visible exception behavior is asserted for every branch; no test assumes the descriptor sanitizes unrelated sinks.
10. Existing provider usage and reconciliation integration tests remain green.

## 8. Required decisions and owners

| Review | Required decision | Status |
|---|---|---|
| D02 | Exact hook contract, failure-kind mapping, unsupported type behavior, caller-visible semantics and append/ack ordering | OPEN |
| D04 | Field allowlist, byte/character measurement, all maximum lengths, receipt/case lifecycle and export/retention implications | OPEN |
| D01 | Operator handling for UNKNOWN, hook failure and audit uncertainty; no blind replay | OPEN |
| Architecture/Security | Trust boundary, hostile hook reachability, adapter registration evidence, sinks and failure isolation | OPEN |
| Owner / phase governance | Any separate runtime or production approval | NOT GRANTED BY OPTION A DIRECTION |

## 9. Non-authorization and status

This is a documentation-only contract review packet, corrected by a source-bound storage/length census. It changes no runtime, tests, schema, API, permission, provider, credential, key, telemetry, retention, export, deployment or production behavior. No application tests were run by this documentation increment.

A9 remains OPEN / NOT PROVEN. D02 remains DRAFT / NOT ACCEPTED pending technical contract review. D04 and D01 decisions remain open. W1/#521 remains OPEN / BLOCKING W2; W0 ACTIVE / NOT CLOSED; W2–W7 NOT ACCEPTED; AD-040 NOT ASSIGNED / NOT STARTED.
