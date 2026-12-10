# W1 A9 — Post-Merge Current-Main Revalidation (2026-12-10)

**Baseline:** `main` at `77ca520ff02c01f6820ccd42e2c773f91dd03e2f`  
**Review type:** bounded source revalidation after PRs #1252, #1253, #1257, #1262 and #1264  
**Disposition:** ledger-transition proof is implemented; D01 independent hook/audit ordering is not yet implemented; A9 remains OPEN / NOT PROVEN  
**Scope:** TIA ToolBroker post-entry UNKNOWN path, provider reconciliation hook, Foundation audit append boundary  
**Non-goals:** production activation, provider calls, paid use, external outreach, schema/provider selection, witness bridge, W1 acceptance

## 1. Merged decision and implementation evidence

The following records are now on current main:

| Item | Current-main evidence | Bounded meaning |
|---|---|---|
| D04-W1-EC08-002 | PR #1252, merge `29736cfbe83a2a3f720924c9768006d8a34a024f` | Accepts minimization/provenance objectives only for the EC-08 `tia.tool.invoke` Foundation source record. |
| D01-W1-A9-001 | PR #1253, merge `8ec3b282b2ac3fb846e2ad5796afa00df6a63d7d` | Accepts independent reconciliation-hook and terminal UNKNOWN-audit attempts after exact invocation-ledger transition proof. |
| D02 append/ack internal decision + Owner-led Architecture/Security review | PR #1257, merge `77ca520ff02c01f6820ccd42e2c773f91dd03e2f` | Accepts the five provider-neutral contract semantics for continued planning only, with conditions; does not authorize generic runtime migration. |
| Exact invocation UNKNOWN transition | PR #1262, merge `102098cbea49d5de221d1b7fc96add448fb41506` | Implements exact-key transition proof and prevents duplicate hook/audit effects when the row is already UNKNOWN. |
| Foundation append contract core | PR #1264, merge `2a289445c1726aa026d14c548103dbeb1f74ebe5` | Adds versioned envelope, typed receipts, unit-of-work binding and reference adapters. It explicitly migrates no legacy producer. |

The Owner-led Architecture/Security review is internal verification under DEC-GROUP-003. It is not independent assurance or external certification. No external reviewer appointment is required for this internal delivery path.

## 2. Current-main source revalidation

### 2.1 Invocation-ledger transition proof — implemented

Source: `src/tia/agents/invocation_ledger.py`, blob `7e1e9ed5ee11a6e52c887c2026af6ff61b88b495`.

- `mark_unknown` now targets the exact composite identity `(task_id, tool_ref, idempotency_key)` and only transitions `started → outcome_unknown`.
- Exactly one updated row returns `TRANSITIONED`.
- A zero-row update is accepted only when exact-key read-back proves the same row is already `outcome_unknown`, returning `ALREADY_UNKNOWN`.
- A lost transaction acknowledgement is resolved only by exact-key read-back; missing, conflicting or unavailable state fails closed.

This closes the bounded ledger-transition proof increment. It does not prove the hook or terminal audit ran.

### 2.2 ToolBroker still violates the accepted independent-attempt ordering

Source: `src/tia/agents/tool_broker.py`, blob `3cf8f1d422fc27115fd5a6146c36df7f95be40b6`, post-entry path around lines 610–640.

Current sequence:
1. Calls `mark_unknown`.
2. Stops without repeating downstream effects if result is `ALREADY_UNKNOWN`.
3. On `TRANSITIONED`, invokes the optional `record_reconciliation_case` hook.
4. If the hook raises, immediately raises `ToolBrokerError`; the terminal `outcome_unknown` audit append is not attempted.
5. The terminal audit append is attempted only if the hook succeeds or is absent.

That behavior does **not** satisfy D01-W1-A9-001, which requires the terminal UNKNOWN-audit attempt to proceed independently even when reconciliation-case creation fails, after the exact ledger transition has been proven. This is a concrete current-main implementation gap, not merely a missing test.

### 2.3 Raw exception object still crosses the hook boundary

The current ToolBroker passes `error=invocation_error` to the dynamically discovered hook. The concrete provider hook still receives a Python exception object and uses `isinstance` checks for `ProviderOperationFailed` / `ProviderAccountingFailed`.

The source-specific `ProviderReconciliationFailure` descriptor remains a proposal, not an accepted runtime contract. Exact-type matching, receipt-type acceptance, descriptor invariants, unsupported exception behavior and caller-visible failure precedence remain D02 decisions. A descriptor must not contain exception messages, args, context, cause, traceback or arbitrary metadata.

### 2.4 D04 EC-08 minimization decision does not cover provider reconciliation records

D04-W1-EC08-002 applies only to the `tia.tool.invoke` Foundation source record. It does not approve provider usage overrun/reconciliation record fields, receipt identifier lengths, retention or a generic exception descriptor.

The current provider overrun path persists typed values including provider request/receipt references, units, actual cost and currency. The descriptor and the persistent reconciliation record are separate concerns. D04 review is still required for the exact provider-reconciliation fields and lifecycle; no numeric limits or retention duration are inferred here.

### 2.5 Foundation append contract is not yet wired into legacy producers

Source facts:
- `src/group_foundation/audit_contract.py` defines `FoundationAuditEnvelopeV1`, typed append receipts and exact-event lookup outcomes.
- `src/group_foundation/audit_adapters.py` contains in-memory and SQLite reference adapters.
- `src/group_foundation/repository.py` still exposes legacy `append_audit(AuditEvent) -> None` and filtered `list_audit_events`.
- `src/tia/agents/audit_sink.py`, blob `e9c66bb7acf0f890dd1426b55e566ae38d01b50e`, still generates a fresh `tia-audit:{uuid4()}` event ID per call and calls the legacy append method. It still duplicates `task_id` in the free-form `reason` while also using it as `resource_id`, contrary to the bounded D04 EC-08 minimization direction.

PR #1264 expressly states that no producer was migrated or declared conformant. Therefore the new contract core must not be mistaken for a completed TIA or Group producer integration.

## 3. Required next work and gates

1. **D04:** issue a bounded source-specific disposition for the provider reconciliation descriptor and the exact provider receipt fields persisted by the overrun path. Do not invent new length limits or retention rules.
2. **D02:** finalize exact-type and receipt-type semantics, descriptor construction boundary, unsupported-hook behavior, deterministic caller-visible precedence, and independent hook/audit outcome capture.
3. **Owner-led Architecture/Security review:** challenge the exact revised D02 contract, hostile hook reachability, exception propagation and failure-domain assumptions. This is internal verification, not an external independent-review requirement.
4. **Runtime increment:** only after the preceding contract inputs are accepted, implement the closed descriptor and independent terminal-audit attempt. Add fault-injection tests for hook failure + audit success, hook success + audit failure, both failures, unsupported exception, lost audit acknowledgement, and restart. Preserve UNKNOWN and no-blind-replay behavior.
5. **Foundation producer migration:** treat as a separate bounded increment after exact D05 producer/action/actor/scope mapping and source-specific identity/transaction acknowledgement are accepted. Do not migrate all producers or infer witness eligibility from the shared contract types.

## 4. Status and non-authorization

- Ledger transition proof: **implemented** (bounded PR #1262 scope).
- Foundation append contract core: **implemented as reference contract/adapters** (bounded PR #1264 scope).
- D01 independent hook/audit ordering: **accepted as a decision, not yet implemented**.
- Provider failure descriptor: **proposal only / not accepted**.
- TIA legacy audit sink migration: **not implemented**.
- A9 / GAP-06 / GAP-07 / W1 Issue #521: **OPEN**.
- W0: **ACTIVE / NOT CLOSED**. W1 remains **OPEN / BLOCKING W2**. W2–W7 remain unaccepted.

This is a documentation-only current-main revalidation. It changes no runtime, tests, schema, API, permissions, credentials, provider configuration, retention, deployment, production behavior or external actions.
