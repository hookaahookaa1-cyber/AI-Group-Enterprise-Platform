# W1 A9 / D02 — Post-Merge Descriptor & Independent-Attempt Contract Review (2026-12-10)

**Evidence baseline:** `main` at `40735fb267d51eee5ee3940fd37fb523f6db6ecd`  
**Related decisions:** Owner-selected Option A; D01-W1-A9-001; D02 append/ack planning disposition; D04 EC-09 records review  
**Status:** D02 technical recommendation — NOT ACCEPTED; implementation remains gated  
**Scope:** TIA ToolBroker post-entry failure descriptor, provider reconciliation hook result, terminal UNKNOWN audit attempt and caller-visible failure behavior  
**Purpose:** turn the merged D01 sequencing decision and current-main findings into a precise implementation contract, while keeping D04 identifier disclosure/length decisions explicit

## 1. Current decision state

1. Owner selected **Option A**: retain the existing provider-specific reconciliation hook and replace the raw exception handoff with a closed source-specific descriptor. Do not add a new port, queue, service, durable store or composition layer unless concrete evidence proves Option A cannot meet the boundary.
2. D01-W1-A9-001 is **ACCEPT-WITH-CONDITIONS**: after exact invocation-ledger UNKNOWN transition proof, attempt the provider reconciliation hook and terminal Foundation UNKNOWN audit independently. Hook failure must not suppress the audit attempt; the outcomes remain separate; no blind replay.
3. PR #1262 implemented exact-key `mark_unknown` transition proof and `ALREADY_UNKNOWN` read-back semantics. ToolBroker intentionally does not repeat hook/audit effects when it receives `ALREADY_UNKNOWN`, because that does not prove which prior effects completed.
4. PR #1264 added the Foundation append contract core/reference adapters but explicitly migrated no legacy producer. The TIA ToolBroker sink remains on legacy `append_audit(AuditEvent) -> None`.
5. PR #1257 recorded D02 append/ack semantics for continued planning only. It did not authorize generic runtime migration.
6. The D04 provider-identifier review merged as PR #1278 is a recommendation packet, not a new D04 policy decision. It recommends minimizing raw provider request/receipt references in the general Foundation audit copy, but the disclosure choice, identifier limits, export inventory and historical compatibility remain OPEN.

## 2. Current-main source facts

| Source | Current behavior / limitation |
|---|---|
| `src/tia/agents/tool_broker.py` | After adapter entry, transitions the exact invocation to UNKNOWN; dynamically discovers `record_reconciliation_case`; passes the raw exception; hook failure immediately raises and suppresses the terminal audit attempt. |
| `src/tia/provider_tool_adapters.py` | The only reviewed concrete hook is inherited by the factory-created Discovery and Website Inspection adapters. It accepts `isinstance` matches, reads the exception's reservation ID/receipt, and returns `None` for multiple no-op paths. |
| `src/ai_group_platform/provider_execution.py` | `ProviderOperationFailed` carries reservation ID; `ProviderAccountingFailed` carries reservation ID and optional exact usage receipt. Receipt is frozen/slotted and validates non-empty identifiers, currency, units and cost, but does not cap provider request/receipt identifier lengths. |
| `src/tia/agents/sqlite_reconciliation.py` / `sqlite_usage_overrun.py` | Deterministic case IDs and transactional case creation exist. The hook currently does not convert a lost create acknowledgement into an exact same-case read-back result. |
| `src/tia/agents/audit_sink.py` | ToolBroker audit uses a fresh random event ID per sink call and a legacy append method with no typed acknowledgement. |
| `src/group_foundation/repository.py` | Legacy append returns no typed receipt; filtered listing does not provide a declared immutable snapshot/completeness token. |
| `src/group_foundation/audit_contract.py` | Versioned envelope and typed receipt/read outcomes exist as a separate contract core, not yet wired into this legacy TIA producer. |

## 3. Recommended descriptor contract

Use one frozen/slotted, TIA-provider-specific value object with only:

- `failure_kind`: one of `provider_operation_failed` or `provider_accounting_failed`;
- `reservation_id`: copied from the recognized typed failure;
- `receipt`: absent for operation failure; optional exact `ProviderUsageReceipt` for accounting failure.

### Exact-type rules

1. Accept only `type(error) is ProviderOperationFailed` or `type(error) is ProviderAccountingFailed`; subclasses and unrelated exception classes are unsupported.
2. If a receipt is present, accept only `type(receipt) is ProviderUsageReceipt`; do not accept subclasses whose attributes may be overridden.
3. Operation failure must not carry a receipt. Accounting failure may carry no receipt for the RESERVED path; a `RECONCILIATION_REQUIRED` overrun still requires the exact typed receipt.
4. The descriptor contains no exception object, message, `args`, class name, context, cause, traceback, formatted traceback, arbitrary metadata, provider payload or task payload.
5. The provider adapter independently recomputes the expected reservation from the authenticated Business scope, registered provider and invocation identity, then compares exact reservation ID. It independently validates provider, service, attempt, currency, units and cost against the registered binding and reservation.

### Existing bounds versus unresolved receipt fields

- The derived reservation ID is `tia-usage-reservation:` plus a SHA-256 hex digest (86 ASCII characters in the inspected implementation); the usage guard already enforces a 128-character reservation-ID ceiling.
- Provider/service identifiers are effectively bounded by the matching `ProviderUsagePolicy` (128 characters). The derived usage key is bounded by that policy and is compared exactly as the receipt attempt ID.
- `provider_request_id` and `provider_receipt_ref` have no maximum in `ProviderUsageReceipt`, outbox storage or overrun-case validation/schema.
- `provider_contract_version` has no universal bound in the inspected contract/registry model and participates in tool/approval identity.

Do not adopt the 256/512/128 candidate ceilings from the earlier Option A packet. The D04 census explicitly withdrew those candidates pending provider-contract, consumer/export and historical compatibility evidence. The D04 recommendation in PR #1278 is not an accepted policy. A receipt-bearing descriptor and overrun case remain gated until D04/D02 establish a source-backed field allowlist and bounds or another accepted safe representation.

If a receipt cannot satisfy the accepted field contract, do not truncate or synthesize one. Do not create an overrun case from incomplete evidence. Keep the reservation unresolved, preserve invocation UNKNOWN/non-replayability, and still attempt the terminal audit event.

## 4. Recommended independent-attempt orchestration

After and only after the exact invocation ledger transition returns `TRANSITIONED`:

1. Classify the caught failure using exact-type rules. Unsupported types do not invoke the provider hook with a generic substitute.
2. Attempt the existing source-specific reconciliation hook when a valid descriptor and eligible hook are present. Capture its result/failure in a bounded local outcome; do not raise from this point.
3. Regardless of hook success, failure, unsupported exception type or missing hook, attempt the terminal `outcome_unknown` Foundation audit append.
4. Preserve business outcome, reconciliation outcome and audit-delivery outcome as three independent facts.
5. If the ledger returns `ALREADY_UNKNOWN`, do not repeat either effect automatically. Require same-identity reconciliation/operator review; do not infer either prior effect completed.
6. No provider replay, reservation release or replacement invocation/event identity is authorized by any bookkeeping outcome.

### Hook outcome contract still required

The current hook returns `None` for successful creation and several no-op paths (no store, unsupported error, already-settled/non-reconcilable reservation). That return type cannot distinguish CREATED from NOT_REQUIRED or NOT_CONFIGURED.

D02 should define a small closed result type before implementation. At minimum it must distinguish:
- a case newly created or exact existing case confirmed;
- a case not required by the exact reservation state;
- no configured case store / no eligible hook;
- unsupported failure or invalid/unbounded receipt (hook not attempted);
- failed or ambiguous creation.

A create exception is not automatically proof that the case is absent. Use the deterministic case ID and exact Business-scoped read-back to compare the complete immutable case before classifying a prior create as confirmed. Same ID with different content, duplicate matches, unavailable read-back or incomplete source evidence remains UNKNOWN.

### Terminal audit outcome contract still required

The current ToolBroker sink returns `None` and creates a new random event ID for each attempt. The D02 append/ack contract requires source-stable identity and exact confirmation. For the terminal UNKNOWN event:
- derive one deterministic source event identity from the exact invocation identity and terminal action/outcome under a versioned source rule;
- append the same immutable event on retry; never create a new ID after ambiguous acknowledgement;
- classify an append exception as UNKNOWN unless a typed receipt/read-back proves REJECTED or COMMITTED;
- do not treat a filtered empty list as proof of absence where completeness is unproven;
- acknowledge/close the source attempt only after exact same-event confirmation.

The Foundation contract core is not yet wired into the legacy ToolBroker sink. This integration remains a separate bounded implementation item; no generic producer migration is implied.

## 5. Caller-visible error behavior — recommended, still D02 review

Preserve the existing caller-visible provider exception when both bookkeeping attempts complete successfully, unless a separately approved API contract changes it.

When reconciliation or audit bookkeeping fails:
- return/raise one stable, normalized ToolBroker error category;
- expose only closed outcome codes for reconciliation and audit delivery;
- never include provider exception text, raw hook/audit exception text, arbitrary attributes or traceback in the normalized diagnostic;
- if both fail, preserve both outcome codes in the same result; do not let the first failure suppress the second attempt or erase the second outcome;
- do not retain raw bookkeeping exceptions as the normalized error's cause or public attributes.

The exact exception-chain/context handling must be tested. `raise ... from None` alone must not be assumed to erase the underlying Python `__context__` object from programmatic inspection. If a strict no-raw-context boundary is required, structure the orchestration so raw exceptions are not attached to the normalized public error object.

This recommendation does not claim global exception sanitization. Logging, tracing, crash reporting, metrics, CI artifacts, incident/notification, recovery and export remain separate A9 sinks.

## 6. Minimum implementation acceptance matrix

| Scenario | Required result |
|---|---|
| Exact operation failure; hook and audit succeed | Hook receives descriptor only; audit attempted; invocation remains UNKNOWN; existing caller-visible failure preserved. |
| Exact accounting failure with valid receipt; hook succeeds; audit succeeds | Exact receipt is revalidated; case created/confirmed; terminal audit separately confirmed; no replay. |
| Hook fails | Terminal audit is still attempted; hook outcome remains separate; no raw hook exception leaks through normalized error. |
| Hook succeeds; audit append throws before known acknowledgement | Case outcome retained; audit remains UNKNOWN absent exact proof; no replay. |
| Hook fails; audit append also throws | Both attempts occur; both outcomes are independently observable; invocation remains UNKNOWN. |
| Append commits but acknowledgement is lost | Same deterministic event identity and exact read-back only; no duplicate/new identity. |
| Case creation commits but acknowledgement is lost | Exact case ID/scope/full immutable content read-back; otherwise UNKNOWN. |
| Unsupported exception subclass/type | No provider hook; terminal audit still attempted; no generic descriptor; no replay. |
| Receipt has wrong type or fails accepted field bounds | No case from malformed evidence; reservation remains unresolved; terminal audit still attempted. |
| Ledger is already UNKNOWN | No duplicate hook/audit effects; operator reconciliation; no replay. |
| Ledger transition missing/conflicting/ambiguous | Do not claim durable UNKNOWN; remain quarantined/non-replayable; no hook or provider replay. |
| Process restart after provider entry | Preserve exact invocation identity and UNKNOWN state; resume only from accepted reconciliation evidence. |

## 7. Required cross-department closure

| Function | Still required |
|---|---|
| D02 | Accept descriptor, exact-type rules, hook result, deterministic audit identity, append receipt/read-back, failure capture and caller-visible behavior. |
| D04 | Decide provider-reference disclosure/minimization and source field bounds; complete consumer/export and historical compatibility evidence. PR #1278 is recommendation only. |
| D05 | Confirm exact EC-09 action and field policy; no wildcard action or witness eligibility inferred. |
| D01 | Confirm operational handling for missing hook, invalid receipt, failed/ambiguous case creation and terminal audit UNKNOWN under D01-W1-A9-001. |
| Architecture/Security | Challenge actual hook reachability, exact adapter set, hostile hook behavior, exception sinks and common-mode/failure assumptions. |
| Owner / phase governance | Any separate production wiring, provider activation, credentials, external transmission, deployment or phase acceptance. |

## 8. Status and non-authorization

- Owner-selected Option A: **direction accepted**; exact runtime contract not accepted.
- D01 independent hook/audit sequencing: **ACCEPT-WITH-CONDITIONS**; current ToolBroker still short-circuits and is non-conformant.
- Exact descriptor / typed hook result: **OPEN / NOT ACCEPTED**.
- D04 provider-reference disclosure and length bounds: **OPEN**.
- Legacy TIA Foundation append acknowledgement integration: **NOT IMPLEMENTED**.
- A9 / GAP-06 / GAP-07 / W1 Issue #521: **OPEN**.
- W0: **ACTIVE / NOT CLOSED**; W1 remains **OPEN / BLOCKING W2**.

This is a documentation-only technical recommendation. It changes no runtime, tests, schema, API, permissions, credentials, provider configuration, spending, retention, export, deployment, production behavior or external action. No application tests were run.


## 9. Delegated D02 EC-09 relay-mapping decision addendum — 2026-12-12

**Decision:** D02-W1-EC09-002 — ACCEPT-WITH-BOUNDS. The provider-usage Foundation relay now uses a versioned deterministic JSON reason (`tia.provider_usage.audit.v2`) with a stable receipt-evidence digest; the Foundation event ID, exact EC-09 action, actor, Business scope, reservation resource, outcome, correlation and timestamp remain unchanged. On duplicate/ambiguous append, the relay accepts only one exact same-ID event whose immutable content matches either the new v2 mapping or the exact pre-v2 legacy mapping reconstructed from the same source row. Conflicts, duplicate matches and unavailable read-back leave the source outbox pending. Existing legacy events are never rewritten or duplicated.

This decision is limited to the EC-09 provider-usage relay. It does not accept the A9 provider-failure descriptor, change the legacy ToolBroker Foundation sink, introduce typed append receipts/completeness tokens, migrate other producer classes, or establish production durability. The A9 descriptor and independent hook/audit failure handling remain OPEN / NOT ACCEPTED pending D04/D02 source-boundary decisions and tests. See `W1_EC09_PROVIDER_USAGE_AUDIT_MINIMIZATION_DECISION_2026-12-12.md`.


## 10. Integrated implementation gate refresh — 2026-12-12

The source-backed current behavior and cross-domain implementation prerequisites are consolidated in `W1_D01_D02_A9_INDEPENDENT_ATTEMPT_IMPLEMENTATION_GATE_2026-12-12.md`. In particular, current ToolBroker still raises after reconciliation-hook failure and therefore suppresses the terminal UNKNOWN audit attempt; the hook's `None` result is insufficient to classify creation/no-op/not-configured/unsupported/ambiguous outcomes; and the legacy Foundation audit sink lacks typed append acknowledgement and deterministic retry identity.

This addendum is a programming-lead implementation gate, not a D02/D01/D04/D05 or Architecture/Security approval. No runtime behavior or tests changed. Implementation remains blocked until the required bounded decisions and the independent Architecture/Security challenge are recorded.
