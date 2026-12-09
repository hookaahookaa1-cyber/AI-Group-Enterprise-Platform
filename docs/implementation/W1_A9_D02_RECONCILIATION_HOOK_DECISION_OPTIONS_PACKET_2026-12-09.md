# W1 A9 / D02 — Provider Reconciliation Hook Decision Options Packet

**Date:** 2026-12-09  
**Evidence baseline:** `main` at `15ad744169f035604704eaad313bf2a2559ff781`  
**Status:** DECISION OPTIONS ONLY — D02 / D04 / D01 / ARCHITECTURE-SECURITY / OWNER REVIEW REQUIRED; NOT ACCEPTED

## 1. Decision requested

Resolve the narrow post-provider-entry exception boundary in TIA ToolBroker:

- whether provider-usage reconciliation remains a structurally discovered adapter hook;
- who owns and may implement that hook;
- what bounded data may cross it;
- what happens for unsupported exception types and failures in reconciliation or terminal audit append;
- which exception, if any, may reach the caller after an adapter may have executed.

This packet does not approve a runtime change, a universal exception envelope, an exception bus, a new alert channel, or any production composition.

## 2. Verified source and test evidence

The current-main records establish the following bounded facts:

1. ToolBroker catches an adapter exception after provider entry, marks the invocation `outcome_unknown`, then uses `getattr(adapter, "record_reconciliation_case", None)` and passes the original exception object as `error=invocation_error`. The post-entry ordering and raw-object identity are now executable characterization in `tests/test_tia_tool_broker.py` (PR #1202, merged at the evidence baseline).
2. The concrete factory path creates `_DiscoveryToolAdapter` and `_WebsiteInspectionToolAdapter`, both inheriting `_ProviderUsageAdapter.record_reconciliation_case`. That implementation filters the two typed provider failure forms and validates reservation/provider/receipt data before writing a reconciliation case.
3. This does not close the boundary: ToolBroker accepts an injected mapping of arbitrary adapters; the provider registry stores `adapter: Any`; the optional hook is discovered structurally. A custom adapter can therefore expose a different hook or none.
4. The current repository review has not established a complete production composition root joining provider registry, usage binding, adapter factory and TIA runtime. External/dynamic registration and deployed composition remain UNKNOWN / NOT PROVEN.
5. The current hook implementation does not need exception message text for its typed persistence path. This positive bounded behavior does not constrain other reachable hook implementations.
6. If reconciliation-hook handling fails, ToolBroker raises a normalized error chained from the reconciliation exception. If the subsequent outcome-unknown audit append fails, it raises a normalized error chained from the audit exception. If both succeed, the original adapter exception is re-raised. The descriptor proposal alone does not resolve these separate exception-chain surfaces.
7. The descriptor proposal notes that `ProviderUsageReceipt` is frozen/slotted and validates currency, units and cost, but identifier strings currently have no maximum-length limits. A D02 decision must not silently treat this as bounded input.

Evidence sources:
- `W1_A9_D02_RECONCILIATION_FAILURE_DESCRIPTOR_PROPOSAL_2026-12-08.md`
- `W1_A9_PROVIDER_ADAPTER_COMPOSITION_CENSUS_2026-12-08.md`
- `W1_A9_EXCEPTION_SINK_CONFORMANCE_MATRIX_2026-12-08.md`
- `W1_A9_CI_TELEMETRY_AND_RUNTIME_COMPOSITION_FOLLOWUP_2026-12-08.md`
- PR #1202 test characterization and Issue #521 update.

These are source/test facts, not proof of external telemetry redaction, durable exception delivery, production adapter composition, provider-side status, or no-effect.

## 3. Contract invariants that every option must preserve

- The durable invocation state remains `outcome_unknown` after provider entry when the result is ambiguous.
- No blind provider replay; a retry must not be inferred safe from an exception class, local audit result or reconciliation-hook outcome.
- Provider-usage reconciliation remains source-specific and Business-bound; it must not become a universal Foundation/TIA/Group Tool exception schema.
- No raw provider payload, task payload, arbitrary message, exception args, context, cause or traceback is added to a reconciliation record.
- The business outcome and the audit/reconciliation outcome remain distinct. An audit failure must not convert a denied or unknown business operation into success.
- A9 remains broader than this one hook: logging, tracing, metrics, incident/notification, CI artifacts, crash reporting, recovery/export and deployed telemetry remain separate evidence surfaces.

## 4. Decision options

### Option A — Retain structural hook; replace exception with a closed descriptor

ToolBroker continues to discover an optional hook, but passes a frozen source-specific descriptor only after exact recognition of `ProviderOperationFailed` or `ProviderAccountingFailed`.

Candidate descriptor fields:
- closed `failure_kind`;
- exact `reservation_id`;
- optional exact `ProviderUsageReceipt`.

The descriptor excludes exception object/message/args/context/cause/traceback and arbitrary metadata.

**Advantages:** smallest conceptual change to the current call path; reuses the existing typed provider reconciliation logic.

**Costs / risks:** the generic structural hook remains reachable by arbitrary injected adapters unless registration/composition is separately closed; protocol versioning and hostile-hook conformance are required; a descriptor does not resolve separately chained reconciliation/audit exceptions or caller-facing raw re-raise.

### Option B — Explicit provider-usage reconciliation port with descriptor

Remove provider-usage semantics from generic structural discovery. ToolBroker or its narrowly owned runtime coordinator receives an explicit, typed provider-reconciliation port. Only the approved provider adapter factory/composition may bind it. The port receives the same closed descriptor, never the raw exception object. Its identity, version, allowed adapter classes and missing/unsupported behavior are explicit.

**Advantages:** makes ownership and reachability reviewable; prevents arbitrary adapters from gaining provider-case persistence merely by exposing a method with a matching name; keeps the descriptor source-specific.

**Costs / risks:** requires a proven composition root and a clear dependency boundary; the current production composition is not established; additional wiring and conformance evidence are required. A separately chained failure and caller-facing exception policy still need explicit decisions.

### Option C — Remove synchronous reconciliation hook from ToolBroker

ToolBroker records `outcome_unknown` and stops at the generic broker boundary. Provider-specific reconciliation is deferred to an explicitly owned workflow that consumes only approved, durable source facts. No exception object is passed to an adapter hook.

**Advantages:** strongest separation between generic tool execution and provider-usage reconciliation; removes the raw hook handoff entirely.

**Costs / risks:** may leave the existing provider-usage reconciliation case unrecorded at the point of failure; requires a separately approved durable input, operator workflow, ownership and recovery semantics. No queue, notification path or new durable store is assumed or authorized by this option.

## 5. Recommended review direction (not a decision)

Prefer **Option B** for further design review, subject to these prerequisites:

1. D02 identifies the owner of the port, its exact call contract, versioning and failure semantics.
2. A semantic composition census proves which production components can bind the port; arbitrary ToolBroker adapters cannot register it implicitly.
3. The descriptor uses a closed failure kind and exact typed receipt; D02/D04 decide explicit maximum lengths and field minimization for all copied identifiers.
4. Unsupported exception types do not get converted into a generic provider failure descriptor. The invocation remains UNKNOWN/non-replayable and the handling path is explicit.
5. The contract separately specifies hook failure, outcome-unknown audit append failure, both failing, and caller-visible exception behavior without leaking/chaining raw exception data across the approved boundary.
6. No option is implemented until D02, D04, D01, D05 as applicable, Architecture/Security and Owner review have recorded their decisions.

Option B is a design preference for review, not an approval, assignment or permission to alter runtime composition.

## 6. Decision register — intentionally unresolved

| Decision | Accountable review | Required determination | Current state |
|---|---|---|---|
| Hook ownership and interface boundary | D02 / Architecture | Structural hook vs explicit port vs deferred workflow; exact owner and version | OPEN |
| Reachable implementation set | D02 / Architecture | Approved adapter/port implementations and production composition evidence | UNKNOWN / NOT PROVEN |
| Descriptor fields and limits | D02 / D04 | Exact type policy, receipt identity fields, max lengths, repr/persistence policy | OPEN |
| Unsupported exception behavior | D02 / D01 | Preserve UNKNOWN, no blind retry, no generic substitute; operator/recovery handling | OPEN |
| Hook and audit failure propagation | D02 / Architecture | Separate outcomes, exception chaining/context, safe caller result | OPEN |
| Source/action and witness disposition | D05 | Exact policy treatment; no witness eligibility inferred | OPEN |
| Data lifecycle and minimization | D04 | Record purpose, ownership, retention/export and field allowlist | OPEN |
| Security challenge | Architecture/Security | Hostile hook, common-mode, sinks, failure isolation | OPEN |
| Reserved authority and phase gate | Owner | Accept/reject chosen contract and any reserved production decisions | NOT REQUESTED / NOT ACCEPTED |

## 7. Minimum acceptance evidence before implementation

- Contract tests prove only approved port implementations are reachable; arbitrary injected adapters cannot smuggle in a hook.
- Exact recognized failure forms map to the correct closed descriptor; unsupported classes, wrong receipt types and mismatched reservation/provider/service/attempt/currency/units/cost fail closed.
- Descriptor and all persisted/diagnostic representations exclude sentinel message, args, context, cause, traceback and unapproved metadata.
- Tests cover hook success, hook failure, outcome-unknown audit append rejection/append-then-error/lost acknowledgement, both failures, and caller-visible exception behavior.
- Invocation remains non-replayable across every ambiguous post-entry failure path.
- Any deferred workflow option has a separately approved durable source, exact owner, authorization, recovery and operator procedure; no implicit queue is introduced.
- A9 sink inventory and production telemetry evidence remain separately required; passing local tests or CI does not establish production redaction or independent delivery.

## 8. Non-authorization and status

This packet selects no option and closes no finding. It changes no runtime, test, schema, API, permission, provider, credential, key, telemetry, retention, export, deployment or production behavior. It does not authorize external provider calls, spending, RFQ dispatch or outreach.

D02 remains DRAFT / NOT ACCEPTED. A9 remains OPEN / NOT PROVEN. EC-09 and EC-12 remain PARTIAL / OPEN. W0 remains ACTIVE / NOT CLOSED; W1 / Issue #521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.

**Validation:** documentation-only proposal; no application tests were run for this document.
