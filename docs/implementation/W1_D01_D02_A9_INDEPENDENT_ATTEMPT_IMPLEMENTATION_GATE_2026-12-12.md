# W1 D01/D02 — A9 independent UNKNOWN attempts implementation gate

**Date:** 2026-12-12  
**Status:** IMPLEMENTATION-READY DESIGN / CROSS-DOMAIN ACCEPTANCE BLOCKED  
**Authority:** TIA-DEC-2026-12-10-01, within the delegated technical mandate; no new policy or architecture approval is implied.  
**Related:** W1/#521; D01-W1-A9-001; D02 append/commit acknowledgement; D04 provider-reference lifecycle; D05 exact action/field policy; Architecture/Security review.

## 1. Purpose

Turn the existing A9 post-merge source review into a bounded implementation gate for the TIA provider-invocation failure path. The immediate defect is not the exact SQLite `started → outcome_unknown` transition (Increment A already proves that bounded reference-adapter transition). The remaining defect is the orchestration and delivery semantics after that transition.

This document is a source-backed execution plan, not an acceptance decision by D01, D02, D04, D05, Architecture/Security, or the Owner. It authorizes no production wiring, provider activation, credentials, paid use, deployment, or phase transition.

## 2. Exact current source behavior

The current `ToolBroker.invoke` path in `src/tia/agents/tool_broker.py`:

1. Calls `invocation_ledger.mark_unknown(...)` after an adapter has been entered and its outcome is ambiguous.
2. Proceeds only when the result is exactly `UnknownTransitionResult.TRANSITIONED`.
3. Calls the adapter's optional `record_reconciliation_case` hook and awaits it.
4. If that hook raises, raises `ToolBrokerError` immediately.
5. Only after hook success/no-op does it attempt `audit_sink.record_attempt(..., outcome="outcome_unknown")`.

Therefore hook failure suppresses the terminal UNKNOWN audit attempt. The terminal audit sink currently returns no typed receipt; the review also identifies random-per-call event identity in the legacy ToolBroker/Foundation path. The hook currently returns `None`, so successful creation, already-existing/no-op, not configured, unsupported failure, and ambiguous creation cannot be distinguished.

When `mark_unknown` returns `ALREADY_UNKNOWN`, the current code suppresses both effects. This is intentionally retained: a state read-back does not establish whether either downstream attempt previously committed.

The relevant existing tests prove the exact ledger transition and a successful hook followed by audit. They do not prove that audit is attempted after hook failure, nor independently observable outcomes when both attempts fail.

## 3. Non-negotiable safety invariants

- The exact invocation identity remains `(task_id, tool_ref, idempotency_key)`; no replacement identity is generated after ambiguity.
- The invocation remains non-replayable after provider entry. No automatic replay, reservation release, or second provider invocation.
- The terminal audit attempt is independent of hook success/failure once and only once a fresh exact `TRANSITIONED` result is proven.
- `ALREADY_UNKNOWN` never triggers automatic repetition of either downstream effect.
- Hook and audit outcomes are separate facts; failure of the first must not suppress the second.
- No raw provider exception, hook exception, audit exception, traceback, provider payload, or secret is copied into a general audit event or normalized public diagnostic.
- Ambiguous append/create outcomes remain UNKNOWN until exact same-identity, same-scope, full-immutable-content confirmation exists. A filtered empty result is not proof of absence unless completeness is proven.
- No D05 action allowlist, scope, actor, resource, or witness eligibility is widened.

## 4. Contract decisions required before runtime implementation

### D02 — closed hook result and typed append/commit receipt

D02 must accept a closed hook-result contract that distinguishes at least:

- `CASE_CREATED_OR_EXACT_EXISTING_CONFIRMED`
- `NOT_REQUIRED_FOR_EXACT_RESERVATION_STATE`
- `NOT_CONFIGURED_OR_NOT_ELIGIBLE`
- `NOT_ATTEMPTED_UNSUPPORTED_FAILURE_OR_INVALID_RECEIPT`
- `UNKNOWN_CREATE_OUTCOME`

A create exception is not proof that the case is absent. Resolution requires deterministic case identity and exact Business-scoped read-back of the complete immutable case. Same ID with different content, duplicate matches, unavailable read-back, or incomplete source evidence remains UNKNOWN.

D02 must separately define the Foundation append/commit acknowledgement result and its durability semantics. The ToolBroker terminal UNKNOWN audit requires a deterministic event identity derived from the exact invocation identity and a versioned terminal action/outcome rule. Retries must submit the same immutable event; no fresh random event ID may be minted after ambiguous acknowledgement.

The result model must distinguish proven rejection, proven commit, and unresolved outcome, with exact read-back/completeness rules. No producer should infer commit or absence from a generic exception or a `None` return.

### D01 — independent operational attempts

D01 must confirm the attempt ordering and operational handling for: hook missing/not eligible, unsupported exception type, invalid/unbounded receipt, case creation failure/ambiguity, audit rejection/ambiguity, and both attempts failing. The audit attempt must still occur after a hook failure. The invocation remains quarantined/non-replayable throughout.

### D04 — provider reference and receipt fields

D04 must close the source-backed field allowlist and disclosure/bounds decision for receipt-bearing failure descriptors and reconciliation cases. Do not adopt the withdrawn 256/512/128 candidate ceilings. Do not truncate or synthesize a receipt. If the receipt is outside the accepted representation, no case is created from incomplete evidence; reservation remains unresolved while terminal audit is still attempted.

### D05 — exact policy boundary

D05 must confirm the exact already-approved action/resource/actor/scope/outcome values used by this path. No wildcard, new action, new resource class, or witness eligibility is inferred from this implementation plan.

### Architecture/Security — failure and identity challenge

Architecture/Security must review actual hook reachability, exact adapter set, hostile/malformed hook behavior, stable event identity, exact read-back completeness, exception/context leakage, and common-mode failure assumptions. This is a required independent review, not a review performed by the programming lead.

## 5. Implementation package after the above dispositions

Once the required decisions are recorded, implement one integrated slice:

1. Introduce the closed hook result type and exact typed descriptor boundary.
2. Refactor ToolBroker UNKNOWN handling into two independently captured attempts. Never raise from the hook attempt before the terminal audit attempt is made.
3. Preserve both bounded outcome codes in a stable normalized result/error when needed; avoid retaining raw bookkeeping exceptions as public cause/context.
4. Introduce the source-stable terminal UNKNOWN audit event identity and immutable event builder.
5. Integrate the approved typed Foundation append/commit receipt and exact same-event read-back/completeness contract for this ToolBroker sink only.
6. Add exact Business-scoped case read-back for ambiguous case creation.
7. Keep `ALREADY_UNKNOWN` as operator-reconciliation-only; no automatic duplicate attempts.
8. Add focused fault-injection and restart tests, then run the consolidated TIA + Foundation enterprise batch once the slice is complete.

## 6. Integrated acceptance matrix

| Scenario | Required proof |
|---|---|
| Exact operation failure; hook and audit succeed | Hook gets only accepted descriptor; audit attempted; invocation remains UNKNOWN; original caller-visible failure preserved. |
| Hook fails; audit succeeds | Both attempts observed; hook outcome recorded separately; no replay. |
| Hook succeeds; audit append rejects | Case outcome retained; audit classified REJECTED only with typed proof; invocation remains UNKNOWN. |
| Hook succeeds; audit acknowledgement is ambiguous | Same event identity exact read-back; otherwise audit UNKNOWN; no new event ID. |
| Hook fails; audit append also fails | Both attempts occur; both outcome codes preserved; invocation remains UNKNOWN. |
| Case create commits but acknowledgement is lost | Exact case ID, Business scope and full immutable content read-back; else UNKNOWN. |
| Unsupported exception type/subclass | No provider hook; terminal audit still attempted; no generic descriptor. |
| Receipt wrong type or outside accepted bounds | No case from malformed evidence; reservation remains unresolved; terminal audit still attempted. |
| Hook missing/not eligible | Closed NOT_CONFIGURED/NOT_REQUIRED outcome; terminal audit still attempted. |
| Ledger returns ALREADY_UNKNOWN | Neither effect repeated automatically; operator reconciliation required. |
| Ledger transition missing/conflicting/unproven | No hook, no terminal event claim, no replay; remain quarantined. |
| Process restart after provider entry | Exact invocation and deterministic downstream identities survive; resume only through accepted reconciliation evidence. |

## 7. D02 reference-adapter gaps remain separate

The current W1 D02 reference-adapter review records four unresolved semantics that must not be silently treated as solved by this TIA orchestration work:

1. Standalone `BEGIN IMMEDIATE` failure returns REJECTED without proving exact identity absence.
2. Caller-owned append error returns UNKNOWN without retaining `transaction_ref` or staged identity registration.
3. Staged receipt resolution depends on process-local state and has no adapter-restart proof.
4. Staged `FOUND_CONFLICT` is collapsed into REJECTED.

Transaction-reference ownership and remote/replicated `NOT_FOUND_COMPLETE` evidence remain contract constraints. These adapter behaviors require their own D02/Architecture/Security disposition and conformance tests; this TIA slice must consume the accepted contract rather than redefine it.

## 8. Gate and authorization

- D01 independent hook/audit sequencing: current source is non-conformant; implementation is blocked pending the required bounded operational disposition.
- D02 hook result, typed append/commit receipt, deterministic identity and exact read-back: OPEN / NOT ACCEPTED.
- D04 provider-reference lifecycle: OPEN.
- D05 exact policy mapping: bounded EC-09 relay decision does not approve this A9 descriptor.
- Architecture/Security: independent disposition outstanding.
- W0 remains ACTIVE / NOT CLOSED.
- W1/#521 remains OPEN / BLOCKING W2.
- W2–W7 remain NOT ACCEPTED.

No application code or tests are changed by this gate document. This is not W1 acceptance, W2 authorization, production readiness, or production deployment approval.
