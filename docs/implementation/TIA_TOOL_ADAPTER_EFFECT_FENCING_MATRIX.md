# TIA Tool Adapter Effect, Idempotency & Fencing Matrix

**Status:** design/implementation gate  
**Scope:** ToolBroker adapters and provider integrations  
**Current rule:** no alternate-worker failover; ambiguous adapter outcomes are non-replayable and require reconciliation.

## 1. What the current code guarantees

The current governed ToolBroker path performs the following checks:

1. Validate the task's current lease and primary-worker identity.
2. Re-authorize the exact capability through Foundation.
3. Atomically validate the task lease and claim the existing `ToolInvocationLedger` record on the same SQLite connection (`BEGIN IMMEDIATE`).
4. Persist the payload-free `started` audit event.
5. Re-check the task lease immediately before adapter entry.
6. Invoke the adapter; then mark the invocation `completed`, `not_executed_before_provider`, or `outcome_unknown` according to the observed boundary.

The atomic transaction in step 3 ends before adapter execution. The final local check in step 5 also has a check-to-invoke interval. Therefore neither step is a downstream atomic effect fence. The current no-replay rule and task `NEEDS_REVIEW` quarantine prevent automatic duplicate task execution after ambiguous outcomes; they do not prove that a remote effect did not occur.

For policy-bound `INTERNAL_WRITE` and `EXTERNAL_SIDE_EFFECT` tools, ToolBroker additionally requires an adapter to declare `supports_atomic_idempotency=True` and `supports_monotonic_fencing=True` and implement the dedicated fenced invocation method (including the secret-aware variant where needed). Missing declarations/methods fail closed before the invocation-ledger claim. These declarations are an admission gate, not proof: the adapter implementation and destination conformance tests must establish the guarantees.

## 2. Adapter inventory and current evidence

| Adapter/effect class | Current implementation | Idempotency evidence | Downstream fencing evidence | Current gate |
|---|---|---|---|---|
| Discovery provider (`READ_ONLY`) | `tia/provider_tool_adapters.py::_DiscoveryToolAdapter` | Stable usage identity is derived from Business/provider/idempotency key; `GovernedProviderExecutor` reserves with `reject_existing=True`; the idempotency key is passed to the provider; typed usage receipt and reconciliation path exist | No adapter-side monotonic task-generation enforcement is defined by `ToolAdapter` or `ProviderRegistration` | Keep non-replayable on unknown outcome; do not claim remote deduplication unless the concrete provider contract proves it |
| Website inspection (`READ_ONLY`) | `_WebsiteInspectionToolAdapter` | Parser operation uses the governed provider usage reservation and typed receipt | HTTP fetch is performed by `PinnedWebsiteHTTPFetcher` before the parser's usage reservation; neither fetcher nor parser interface accepts a task fencing token | Keep non-replayable on unknown outcome; separately account for fetch cost/usage where applicable |
| Internal write (`INTERNAL_WRITE`) | `SQLiteDiscoveryCandidateToolAdapter` / `discovery_candidate_tool_spec()` is a concrete local SQLite reference adapter for `tia.discovery.candidate.create`; explicitly injected, not automatically wired into runtime | ToolInvocationLedger claim is bound to task/tool contract/idempotency key/scope/payload digest; candidate natural key suppresses duplicate entities | Adapter requires task store, invocation ledger, TradeRequest repository and candidate repository to share the exact SQLite connection; `BEGIN IMMEDIATE` checks current worker/attempt/fence, task state, role, exact scope, correlation/request, effect policy and started invocation claim before candidate insert/commit | Reference-only. Adapter rejects ungoverned/non-policy-bound calls and fails closed on stale/mismatched claims; no production composition or distributed fencing is established |
| External side effect (`EXTERNAL_SIDE_EFFECT`) | ToolBroker requires exact human approval for task/action/scope/payload digest; no concrete TIA external-send adapter was found in the current adapter inventory | Approval binds the reviewed payload digest; invocation ledger prevents blind replay | Approval is not an idempotency key and does not prevent a duplicate downstream send | Keep outbound adapters disabled until destination-side deduplication and reconciliation are implemented |
| Secret-aware adapter | ToolBroker supports a registered secret alias and a dedicated secret-aware adapter | Tool invocation ledger applies as above | Secret retrieval and local lease re-check do not create a downstream fence | Keep secret access JIT and allowlisted; require the same destination idempotency/fencing gate as the underlying effect |

## 3. Required contract before a governed adapter may perform effects

A concrete adapter must document and test all applicable items below:

- **Stable idempotency key:** the destination stores the key with the effect and returns the original result for duplicate submissions; key scope includes tenant/Business and operation identity.
- **Payload binding:** reuse of a key with a different canonical payload is rejected.
- **Atomic destination commit:** deduplication and the effect commit in one destination transaction. A client-side cache or preflight lookup is insufficient.
- **Monotonic fencing:** the destination rejects a stale worker/attempt generation at the same atomic point as effect commit. Merely receiving a generation number is insufficient unless the destination can compare it with an authoritative current generation.
- **Ambiguous response handling:** timeout, cancellation, connection loss, or lost response after adapter entry is treated as `outcome_unknown`; the adapter must expose a receipt/status lookup or a deterministic reconciliation workflow.
- **Evidence and audit:** retain only payload-free identifiers, destination receipt/reference, safe error code, and evidence references; never place secrets or raw private payloads in the ledger.
- **Conformance tests:** duplicate concurrent submission, same key/different payload, stale generation, generation advance racing with effect commit, timeout after destination commit, and restart/reconciliation.

## 4. Effect-class policy

- `READ_ONLY` does not mean zero cost or zero external uncertainty. Provider calls can consume quota, incur charges, and return ambiguous results. Preserve usage reservations and non-replay behavior.
- `INTERNAL_WRITE` requires destination-side atomic idempotency even when the destination is owned by the platform.
- `EXTERNAL_SIDE_EFFECT` additionally requires exact human approval for the payload digest. Approval never replaces idempotency or fencing.
- `ToolInvocationLedger` remains the single TIA effect record. Do not add a parallel effect journal.
- If a downstream cannot satisfy the contract, fail closed for policy-bound effectful execution. Do not silently downgrade to local lease checks.

## 5. Current activation boundary and next work

- SQLite task store, capability repository and invocation ledger are reference/development adapters, not production distributed coordination.
- The current strict workforce composition is opt-in and requires a shared SQLite connection.
- Primary-worker pinning remains active; alternate-worker failover remains disabled.
- No paid provider, live credential, external outreach, production scheduler, or production deployment is enabled by this matrix.

**Next implementation slice:** select one concrete downstream adapter and verify whether it supports durable idempotency and authoritative monotonic fencing. If it does not, keep its governed effect path disabled and document the blocker rather than claiming that the local ToolBroker checks provide an atomic remote fence.


### 2.1 Current-main Discovery Candidate internal-write detail (2026-12-09)

The previous statement that no concrete TIA internal-write adapter existed is superseded. `SQLiteDiscoveryCandidateToolAdapter` is present in `src/tia/discovery/tool_adapter.py`:

- It declares `supports_atomic_idempotency=True` and `supports_monotonic_fencing=True`, and implements `invoke_fenced`.
- Its plain `invoke` rejects with `ToolLeaseFenceRejected`; candidate writes require a policy-bound worker, attempt and destination fence.
- Constructor enforces that task store, invocation ledger, request repository and candidate repository share the exact SQLite connection.
- Destination `BEGIN IMMEDIATE` validates the current task attempt, task IN_PROGRESS state, worker, attempt, fencing generation, exact Business Scope, correlation/request binding, role ID, immutable execution-policy effect class and the matching started invocation claim/payload digest before confirming the TradeRequest remains IN_DISCOVERY and inserting the candidate.
- The transaction commits the candidate under the same connection. A crash after candidate commit but before ToolBroker marks the invocation completed remains ambiguous and non-replayable; the adapter does not claim exactly-once execution.
- This is a development/reference adapter. It is not automatically composed into `build_tia_agent_runtime`; no production ToolRegistry, scheduler or deployment is established.

The current TIA provider and website-inspection adapters are READ_ONLY. No concrete TIA EXTERNAL_SIDE_EFFECT adapter was found. ToolRegistry/adapters are injected into the reference runtime builder; the bounded source search did not establish a production registry/composition.

### 4.1 Role-only / ungoverned task effect boundary (current-main)

`AgentExecutionService.execute` permits a task with no immutable execution_policy to use role-only authorization. In `ToolBroker.invoke`, the task effect-class ceiling and destination-fenced adapter requirement are conditional on `policy_bound`; the generic broker therefore does not itself enforce those two gates for an ungoverned task. The current concrete TIA INTERNAL_WRITE adapter, `SQLiteDiscoveryCandidateToolAdapter`, independently rejects its plain `invoke` path and requires the policy-bound worker/attempt/fence contract in `invoke_fenced`. No other concrete TIA internal-write adapter or production ToolRegistry was found. Any future injected effectful adapter must independently fail closed for ungoverned tasks or be protected by an approved broker-level policy gate before production composition; this matrix does not authorize a runtime change.
