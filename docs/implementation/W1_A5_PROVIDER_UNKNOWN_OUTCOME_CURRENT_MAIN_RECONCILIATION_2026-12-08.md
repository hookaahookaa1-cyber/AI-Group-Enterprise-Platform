# W1 A5 — Provider UNKNOWN Outcome Current-Main Reconciliation

**Status:** SOURCE RECONCILIATION COMPLETE; PROVIDER-SPECIFIC NO-EFFECT / STATUS EVIDENCE OPEN  
**Inspected main:** 240576aa72176e9195829a1ee13dbfd70564a894  
**Latest application-code baseline:** 2d406c78032d767da5d4e6457fb3d0b23a384996  
**Related:** W1 A5 provider failure and UNKNOWN outcome review; TIA_TOOL_ADAPTER_EFFECT_FENCING_MATRIX.md; W1_1A_CROSS_STORE_ATOMICITY_BOUNDARY_REVIEW.md; D05-W1-EC09-001; D02 EC-09 source mapping

## 1. Current source findings

### 1.1 GovernedProviderExecutor

Source: src/ai_group_platform/provider_execution.py.

- The executor validates Business/provider/service policy identity and reserves usage before entering the async provider operation.
- The reservation identity is Business/provider/service/idempotency-bound; duplicate reservation keys are rejected.
- After entering the async operation, ordinary exceptions and asyncio cancellation are represented as ProviderOperationFailed. The reservation remains reserved and a best-effort usage_reconciliation_required event is attempted.
- ProviderOperationFailed explicitly covers “failed or unknown outcome”. It is not proof of provider rejection before processing.
- A typed ProviderUsageReceipt is required. The receipt is validated against provider_id, service_id, attempt_id (equal to the reserved idempotency key) and currency.
- Missing/malformed/mismatched receipt, receipt extraction failure and settlement failure become ProviderAccountingFailed; a usage overrun moves the reservation to RECONCILIATION_REQUIRED and retains the receipt where available.
- Successful settlement and immutable usage audit outbox insertion are transactional in the SQLite reference adapter. This proves local state/outbox co-commit only, not Foundation delivery, remote provider state or production durability.

The synchronous execute method is coarser than execute_async and does not implement the async pre-invocation audit-release protocol. It remains a separate path; do not infer async safeguards from it.

### 1.2 TIA Discovery

Source: src/tia/provider_tool_adapters.py.

Discovery enters GovernedProviderExecutor after the exact Business-scoped reservation. The operation key is passed to the registered provider, and the adapter requires a typed ProviderAdapterResponse with a usage receipt and CandidateSeed results.

What this proves:
- local reservation before provider entry;
- exact Business/provider/service/attempt identity binding;
- local duplicate-key rejection and non-replay after ambiguous entry;
- receipt validation and local usage settlement path.

What this does not prove:
- that the remote provider durably deduplicates the passed key;
- that the provider exposes request status or exact receipt lookup;
- that timeout/cancellation means no processing;
- that a returned receipt is cryptographically authenticated or independently verified merely because it has the typed local shape;
- that task fencing generation is enforced atomically at the remote provider destination.

### 1.3 Website Inspection split

Website Inspection has two distinct boundaries:
1. Pinned HTTP fetch, before parser usage reservation.
2. Registered parser provider execution, after the parser usage reservation.

The fetcher and parser are not one atomic operation and neither interface accepts a task fencing token. Parser usage reservation does not meter the preceding fetch. If the fetch request was attempted and the parser was not entered, the complete adapter operation must not be labelled “no network activity” or globally NOT_EXECUTED.

The code disables external browser providers pending a separate network-security contract. No production fetch billing or remote fetch status capability is established by this review.

### 1.4 ToolBroker and reconciliation

ToolBroker marks an operation outcome_unknown after adapter entry when the result is ambiguous, retains the invocation claim, and does not automatically replay the same identity. Provider adapters may register a trusted reconciliation-case hook after the ledger state is durably outcome_unknown.

The reconciliation path requires exact Business scope, provider/service/contract identity, invocation key, usage reservation and payload digest. The SQLite reference store coordinates invocation, usage and case transitions on one connection. Its atomicity does not extend across a remote provider operation or prove production cross-store durability.

The current registered provider kinds are Discovery and Website Inspection. No concrete TIA external-send adapter is established; no external buyer/supplier dispatch is implied.

## 2. Source-derived outcome interpretation

| Observed boundary | Current source representation | Safe interpretation |
|---|---|---|
| Policy/provider/service mismatch before operation entry | UsageControlError | This executor path did not enter the provider operation |
| Pre-invocation usage-reserved audit fails and exact release succeeds | ProviderInvocationNotStarted | Provider operation was not entered by this executor path; reservation was released with a source-bound not-invoked record |
| Pre-invocation release fails or cannot be proven | ProviderAccountingFailed | Reservation remains unresolved; do not infer release or retry |
| Provider operation raises after entry, including timeout/cancellation | ProviderOperationFailed | Provider operation was entered; outcome may be unknown; reservation retained; no automatic replay |
| Provider returns without a valid matching typed receipt | ProviderAccountingFailed | Result was returned but accounting identity/usage is unproven; do not repeat provider call |
| Typed receipt exceeds reservation | ProviderAccountingFailed plus retained receipt; reservation RECONCILIATION_REQUIRED | Preserve overrun for exact reconciliation; no silent quota increase or spend approval |
| Local settlement and source outbox transaction commits | ProviderExecutionReceipt | Local usage settlement/outbox committed; not proof of independent Foundation delivery or remote effect beyond provider receipt semantics |

## 3. Execution decision

Within the Owner's productivity-first delegation, preserve the current fail-closed UNKNOWN behavior after provider entry.

Do not introduce a universal PROVIDER_REJECTED_NO_EFFECT classification or automatic retry path until a concrete provider-specific contract proves that the exact request was rejected before processing. Do not infer no-effect from exception names/messages, HTTP/transport status defaults, local reservation state, a passed idempotency key or the shape of a local receipt object.

The proposed A5 outcome classes remain a review framework, not an accepted shared enum/API:
1. Local pre-entry / provider operation not entered.
2. Provider-specific definitive rejection with authoritative proof.
3. Provider outcome UNKNOWN after entry.
4. Result received but accounting/settlement UNKNOWN.
5. Provider result settled locally.
6. Settlement conflict.

Keep provider state, local usage state, ToolInvocationLedger state and audit delivery as separate facts.

## 4. Existing test evidence inspected (not executed in this increment)

The current test source includes:
- tests/test_provider_execution.py: reservation-before-call, policy mismatch, ambiguous failure retaining reservation, duplicate idempotency blocking, async timeout/cancellation retention, pre-invocation audit failure release, missing/mismatched receipt, overrun and settlement behavior.
- tests/test_tia_governed_provider_integration.py: Discovery success and replay, Foundation denial, scope mismatch, unknown Discovery outcome creating one reconciliation case and blocking replay, cancellation retention, usage audit failure and Website Inspection evidence/usage path.
- tests/test_tia_sqlite_reconciliation.py: exact scope, identity-bound provider evidence, coordinated local invocation/usage/case transitions, idempotent same-evidence resolution, conflicting evidence rejection, transaction rollback and outbox acknowledgement.

The Discovery unknown-outcome test uses a fake provider that records the call before raising, then asserts one provider call and same-identity replay rejection. This is local fake-provider evidence; it does not prove a real provider committed or supports remote status lookup.

The latest exact-head Final Enterprise Batch on PR #1088 passed 1,007 tests (run 48068063340). This is prior CI baseline evidence only; no tests were run for this documentation increment.

## 5. Required evidence before A5 closure

1. Provider-specific idempotency scope, retention and payload-binding contract.
2. Provider request ID, receipt semantics, authenticated status lookup and same-operation result/no-execution evidence.
3. Definitive rejection codes whose documented meaning proves no processing/effect; otherwise preserve UNKNOWN.
4. Stable operation identity across task retry, worker attempt, process restart and caller retry; no replacement key to bypass RESERVED/UNKNOWN.
5. Separate Website fetch and parser outcomes, metering and failure states.
6. Fault injection for provider commit followed by lost response, cancellation after remote commit, malformed/mismatched receipt, settlement commit with lost acknowledgement, restart and concurrent same-key calls.
7. Caller/ToolInvocationLedger/usage reservation/outbox/provider state matrix for every failure boundary.
8. Redaction, production persistence/failure-domain evidence and bounded D01/D02/D04/Architecture-Security review.

No provider is presumed to support remote deduplication, definitive rejection or status lookup until its exact contract and evidence are reviewed.

## 6. Scope and phase status

No code or tests were changed in this reconciliation. No provider, credential, paid usage, subscription, permission, external action, API/schema, deployment or production activation is authorized. Provider selection and engagement remain Owner-reserved.

A5 remains OPEN / PARTIALLY EVIDENCED. D02 EC-09 and W1/#521 remain OPEN / NOT ACCEPTED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 unaccepted; TIA production integration remains after accepted W7.
