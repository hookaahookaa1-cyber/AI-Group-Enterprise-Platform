# W1 A9 / D02 — Minimized Provider Reconciliation Failure Descriptor Proposal

**Date:** 2026-12-08  
**Baseline:** `main` at `409888a88d67d63935997ea018f578df6030a844`  
**Status:** PROPOSAL FOR D02 / ARCHITECTURE-SECURITY REVIEW — NOT ACCEPTED; NO RUNTIME AUTHORIZATION

## 1. Decision sought

Decide whether the post-provider-entry ToolBroker reconciliation extension point should stop receiving the original Python exception object and instead receive a closed, immutable, source-specific failure descriptor.

This proposal does not change runtime behavior, approve a universal exception schema, create a new exception channel, or close A9, EC-09, EC-12, or W1.

## 2. Current-main source facts

The bounded current-main source review confirms:

1. `src/tia/agents/tool_broker.py` catches the adapter exception, durably marks the invocation `outcome_unknown`, then dynamically discovers `record_reconciliation_case` and passes the original exception as `error=invocation_error`.
2. The only exact-match concrete implementation found in the reviewed repository search is `_ProviderUsageAdapter.record_reconciliation_case` in `src/tia/provider_tool_adapters.py`.
3. That implementation accepts only `ProviderOperationFailed` and `ProviderAccountingFailed`, validates the reservation identity against the registered provider adapter's Business-scoped reservation, and uses typed receipt fields for the overrun case.
4. `ProviderOperationFailed` currently carries `reservation_id`; `ProviderAccountingFailed` carries `reservation_id` and an optional `ProviderUsageReceipt`. Both are Python exceptions and therefore also carry `args`, message, traceback and exception context/cause.
5. `ProviderUsageReceipt` is already a frozen, slotted dataclass with provider/service/attempt/request identifiers, units, cost, currency and provider receipt reference. Its current validation requires non-empty identifier strings and validates currency, units and cost; it does not impose maximum lengths on identifier strings.
6. The reviewed adapter does not need arbitrary exception text for its current reconciliation persistence path. Its current positive behavior does not constrain the generic structural hook contract or future runtime-registered adapters.

These are source-level findings, not a complete runtime adapter-registration or production composition census.

## 3. Proposed source-specific descriptor (for review only)

Candidate shape:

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

- `failure_kind` is a closed enum/Literal; no arbitrary class name, message, reason, or caller-supplied string.
- `reservation_id` is copied only from an exact recognized typed provider exception and must match the reservation derived by the registered adapter.
- `receipt` is either absent or an exact `ProviderUsageReceipt` instance; the adapter revalidates provider, service, attempt, currency, units and cost against its registered binding and reservation before persistence.
- `provider_operation_failed` must not carry a receipt.
- `provider_accounting_failed` may carry no receipt for the RESERVED path; when the reservation is RECONCILIATION_REQUIRED, the existing adapter rule continues to require a matching typed receipt.
- The descriptor contains no exception object, exception message, `args`, `__context__`, `__cause__`, traceback, formatted traceback, arbitrary provider payload, task payload, or dynamically supplied metadata.
- The descriptor is source-specific to provider usage reconciliation. It is not a universal event/error envelope and must not be reused for Foundation AuditEvent, SecretAccessAuditEvent, TIA Tool audit, Group Tool witness, or provider-native receipts.

## 4. Candidate call contract

Replace the raw `error` parameter with a required keyword-only `failure` parameter on the approved provider reconciliation hook:

```python
await register_unknown(
    context=context,
    tool_ref=tool_ref,
    idempotency_key=idempotency_key,
    payload_digest=payload_digest,
    failure=failure_descriptor,
)
```

The descriptor must be constructed only after exact type checks for `ProviderOperationFailed` / `ProviderAccountingFailed`. For any other exception class, ToolBroker must not call this provider-usage reconciliation hook with a generic exception substitute. It must still retain `outcome_unknown`, record the source-specific unknown outcome where possible, and preserve no-blind-retry behavior.

The final interface owner, import boundary, versioning and behavior for an unsupported adapter/hook must be decided by D02; this note does not select them.

## 5. Required adversarial and fault tests before runtime approval

1. A hostile custom adapter hook receives the descriptor and attempts to access `args`, `__context__`, `__cause__`, traceback and arbitrary message fields: none are present or reachable.
2. Sentinel strings placed in exception message, args, chained cause and context do not appear in descriptor repr, reconciliation case, local diagnostic record, audit event or captured traceback for the tested path.
3. Exact `ProviderOperationFailed` maps only to the operation-failed kind and reservation ID; no receipt is synthesized.
4. Exact `ProviderAccountingFailed` maps to accounting-failed and preserves only an optional typed receipt.
5. A wrong exception type, wrong receipt type, wrong reservation ID, provider, service, attempt, currency, units or cost fails closed and cannot create a case.
6. `RESERVED` and `RECONCILIATION_REQUIRED` paths retain their current distinct behavior; overrun requires a matching typed receipt.
7. Hook failure, outcome-unknown audit append failure, and both failures together leave the invocation non-replayable and never trigger automatic provider replay.
8. Tests cover the exception propagation/chaining that occurs when reconciliation-case creation or outcome-unknown audit append fails. A descriptor alone does not sanitize a separately chained `reconciliation_error` or `audit_exc`.
9. A runtime adapter-registration/composition inventory proves which hook implementations can be registered; exact text search alone is insufficient.

## 6. Separate unresolved sinks and semantics

Even if this descriptor is accepted and implemented, it does not establish:

- redaction in framework tracing, exporters, hosted log pipelines, crash reporting, metrics, incident/notification systems, CI artifacts, recovery or export;
- durable or independent exception delivery, alert delivery, or operator acknowledgement;
- provider-side idempotency, definitive status lookup, remote read-back or proof of no effect;
- typed COMMITTED/REJECTED/UNKNOWN acknowledgement or same-event audit read-back;
- complete A9 producer/sink inventory or EC-12 A1–A10 acceptance.

The two recently merged ToolBroker logger regression increments cover only local pre-provider denial bookkeeping failures. They do not cover this post-entry hook.

## 7. Review and authorization gates

Required review before any runtime implementation:

- **D02:** exact source/action/outcome/actor/scope/transaction/append/ack mapping, interface ownership, descriptor versioning and adapter composition.
- **D04:** field-level minimization and record lifecycle review for receipt identifiers and reconciliation case data.
- **D05:** source-specific policy disposition; no witness eligibility is inferred from this descriptor.
- **D01:** UNKNOWN/quarantine/incident and operator handling; no parallel exception queue is proposed.
- **Architecture/Security:** trust boundary, hostile hook, redaction, common-mode and failure-domain review.
- **Owner:** applicable reserved decisions and phase acceptance.

Until these reviews accept the contract, retain the current runtime contract and do not implement this proposal.

## 8. Current status

D02 remains DRAFT / NOT ACCEPTED. A9 remains OPEN / NOT PROVEN. EC-09 and EC-12 remain PARTIAL / OPEN. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted. TIA production integration remains gated until accepted W7 and applicable Owner approvals.

**Validation:** documentation proposal only. No application tests run. No runtime, schema, API, permission, provider, credential, key, retention, export, deployment or production behavior changed.
