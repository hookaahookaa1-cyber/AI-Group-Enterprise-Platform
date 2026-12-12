# W1 A9 delegated decision and bounded implementation record

**Date:** 2026-12-12  
**Authority:** TIA-DEC-2026-12-10-01 plus the Owner's explicit instruction in this project conversation authorizing temporary decision-surrogate operation for currently unstaffed department-agent functions.  
**Decision-maker capacity:** temporary D01/D02/D04/D05 and Architecture/Security functional surrogate, returning to TIA technical/programming execution for implementation. This is an internal delegated decision record, not evidence that separate human/agent reviewers participated.  
**Scope:** A9 post-provider-entry ambiguous-outcome handling in ToolBroker; no group-wide D02 acceptance, producer migration, production wiring, provider activation, credential use, paid usage, deployment or phase transition.

## 1. Decisions

| Function | Disposition | Exact bounded decision |
|---|---|---|
| D01 — operational sequencing | **ACCEPT-WITH-BOUNDS** | Only after the exact invocation ledger returns a fresh TRANSITIONED, attempt the trusted reconciliation hook and terminal outcome_unknown audit independently and sequentially. A hook exception must not suppress the audit attempt. ALREADY_UNKNOWN repeats neither effect. An unproven/conflicting ledger transition invokes neither. |
| D02 — append/receipt semantics | **DEFER beyond legacy attempt sequencing** | The current ToolAuditSink.record_attempt returns no typed commit receipt and provides no exact-event read-back contract. A successful return is recorded only as ACKNOWLEDGED, not as independently proven durable commit; an exception is UNRESOLVED, not REJECTED. This bounded code change does not implement deterministic terminal event identity, typed append/commit receipt, complete read-back, or group-wide D02. |
| D04 — provider reference/descriptor boundary | **ACCEPT-WITH-BOUNDS** | This increment adds no provider identifier, receipt field, truncation, normalization, digest, payload copy or new descriptor. The pre-existing trusted hook call signature is unchanged. Raw hook/audit exception text is not copied into normalized ToolBroker errors or general audit events. Source-specific D04 lifecycle and disclosure approval remain open. |
| D05 — exact policy boundary | **ACCEPT-WITH-BOUNDS** | Reuse the existing audit_event and its exact action/resource/actor/scope/correlation fields; emit only the already-used outcome_unknown value. No new action, resource, actor, scope, wildcard, capability or witness eligibility is introduced. This decision does not classify any other producer/action tuple. |
| Architecture/Security functional challenge | **INTERNAL SURROGATE CHALLENGE RECORDED; independent assurance NOT CLAIMED** | The change preserves the exact invocation key and quarantine, never retries on ALREADY_UNKNOWN, runs both attempts only after TRANSITIONED, and suppresses raw bookkeeping exception details. Residual common-mode and crash-window risks remain because the legacy audit sink lacks typed receipt/read-back and the hook has no closed result contract. |

## 2. Runtime semantics implemented

After exact TRANSITIONED:
1. If the hook is callable, invoke it once. A normal return is ACKNOWLEDGED; an exception is UNRESOLVED because it may have committed before losing acknowledgement. If no hook exists, record NOT_CONFIGURED.
2. Regardless of the hook result, attempt the terminal outcome_unknown audit once.
3. A normal legacy sink return is ACKNOWLEDGED; an exception is UNRESOLVED because no typed receipt/read-back distinguishes rejection from lost acknowledgement.
4. If either attempt is unresolved, raise a bounded ToolBrokerError containing only the two status codes. Otherwise preserve the original provider exception.
5. In every case the invocation remains outcome_unknown and non-replayable. No usage release, provider retry, or automatic reconciliation is introduced.

The implementation intentionally does not claim that ACKNOWLEDGED equals durable commit, or that UNRESOLVED can be retried safely after process restart.

## 3. Evidence and test scope

Added focused tests for:
- hook exception followed by a successful terminal audit attempt;
- simultaneous hook and terminal audit exceptions, proving both attempts occur and exception text is not leaked;
- exact UNKNOWN ledger state and single provider invocation in both scenarios.

Existing ALREADY_UNKNOWN suppression and unproven-transition fail-closed tests remain unchanged. Exact PR-head validation completed successfully before merge: Final Enterprise Batch Acceptance Tests, TIA Agent Runtime, TIA Reconciliation, TIA Governed Tool Broker, TIA Governed Provider Integration and Project Activity Ledger all passed for head 2b17815456f80ed03cac7958e4558666c3a4c4d5. PR #1409 was squash-merged as 054ed821f874e5ac751f6c9645a6fec396d85571. The merge-commit Project Activity Ledger run 49019899075 was still in progress at the time this record was updated.

## 4. Explicitly unresolved D02 items

This decision does not close D02 R1–R8 or the four PR #1288 adapter gaps:
- begin failure without exact-absence proof;
- caller-owned append error without retained transaction reference/staged registration;
- process-local staged receipt recovery without adapter-restart proof;
- staged FOUND_CONFLICT collapsed into ordinary rejection.

Transaction-owner binding, adapter-specific complete-absence evidence, producer identity/preimage, immutable field allowlists/bounds and source-to-sink census remain open. No TIA orchestration behavior may reinterpret these shared Foundation contract gaps.

## 5. Gate

- This is a bounded internal delegated decision and implementation increment only.
- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN / BLOCKING W2.
- W2–W7 remain NOT ACCEPTED.
- No production readiness, independent Architecture/Security approval, W1 acceptance or W2 authorization is claimed.