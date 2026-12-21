# EC-08 D02 — Owner-Approved Decision Record

**Date:** 21 December 2026  
**Baseline:** `main` at `086ad5a1ddbee0ef29dd082b7c2b9eedd6eb2344`  
**Status:** OWNER-APPROVED D02 SELECTION — 21 DECEMBER 2026 (BOUNDED; CROSS-DOMAIN GATES RETAINED)  
**Authority:** Owner-selected D02 dispositions; D04/D05/D01 and Foundation / Architecture-Security authorities retain their own independent decision scope.  
**Related:** `W1_D02_EC08_TOOLBROKER_SEMANTIC_TRANSITION_CONTRACT_PROPOSAL_2026-12-14.md`; `W1_D02_EC08_DECISION_DEPENDENCY_LEDGER_2026-12-18.md`; PR #1822; PR #1823.

## Purpose

The existing proposal already contains the source-row matrix and the dependency ledger already defines EC08-D02-01..09. This brief does not replace either. It translates those nine open items into a compact candidate disposition for Owner review, so implementation does not turn unresolved semantics into accidental defaults.

## Owner-approved bounded v1 scope

Limit EC-08 v1 to the existing exact producer action `tia.tool.invoke` and the semantic transitions already emitted by ToolBroker. Do not add new pre-entry denial events, conflict events, or inferred lifecycle events merely to improve coverage. For each included transition, keep execution state and Foundation append state independent.

| Existing decision item | Owner-selected D02 disposition | Why / safe stop |
|---|---|---|
| **EC08-D02-01 — source rows** | Include the existing emitted transitions: destination-fence unavailable, invocation-ledger fence unavailable, stale-lease denial, cached READ_ONLY replay, started, trusted pre-provider denial, outcome_unknown, completed. Defer generic pre-entry validation and claim-conflict/reconciliation branches unless separately selected. | This avoids silently expanding the producer surface. Deferred branches produce no new EC-08 event until selected. |
| **EC08-D02-02 — event vs state update** | Treat each selected, source-emitted semantic transition as an immutable event; treat append retry/read-back as operations on that same event, not new events. Treat invocation-ledger claim state and reconciliation-case state as separate systems, not Foundation audit events by inference. | A semantic transition is not the same as a mutable execution row. If a transition cannot be uniquely distinguished, defer it rather than invent an identity. |
| **EC08-D02-03 — identity and immutable projection** | Require the accepted generic D02 source-specific hybrid identity abstraction, namespaced by producer and contract version. Select no concrete key/preimage, encoding, digest, event ID algorithm, or immutable field list in this brief. | These require explicit Owner D02 selection plus D04 field approval. Task ID, attempt ID, idempotency key, correlation ID and payload digest are not individually sufficient by assumption. |
| **EC08-D02-04 — append / exact lookup** | Use the already selected generic outcomes COMMITTED / REJECTED / UNKNOWN and FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN, but require Foundation to name the actual accepted PostgreSQL API, receipt, primary lookup and completeness proof before adapter work. | Legacy `append_audit` returning `None`, a list query, stale replica, or unproven absence cannot satisfy this item. |
| **EC08-D02-05 — start and terminal gating** | Do not enter the adapter until the start event is authoritatively COMMITTED. Definite REJECTED blocks entry. UNKNOWN blocks entry and retains the claim for exact recovery. After adapter entry, never replay solely because terminal audit is unresolved. | This preserves the existing no-blind-replay behavior while adding typed proof only after Foundation acceptance. |
| **EC08-D02-06 — transaction owner** | Prefer joining the actual caller-owned UoW when the domain operation and audit share a transaction; otherwise use a separately approved short Foundation-owned append transaction. Never claim atomicity across the invocation ledger, provider, reconciliation case and audit store unless a real shared transaction proves it. | The actual EC-08 composition and connection identity must be reviewed by Foundation / Architecture-Security. Staged receipt is not final COMMITTED. |
| **EC08-D02-07 — D04 fields** | Preserve the D04 minimization direction: task ID once as resource ID; canonical tool ID; conditionally retain only fields with proven reconciliation need; prohibit payload, secrets, provider response, exception text and unrestricted free text. Remove the current free-form reason duplication only as part of an approved schema/API migration. | No field bounds, retention or schema change is selected here. |
| **EC08-D02-08 — D05 actor/effect/scope** | Preserve current D05: policy-bound READ_ONLY remains FOUNDATION_ONLY; INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT remain WITNESS_REQUIRED; role-only actor attribution remains UNKNOWN / NOT_PROVABLE. Require typed actor kind, effect class and exact authorized scope provenance before claiming conformance. | No role ID → human actor inference, no scope ancestry inferred from a single scope key, and no implied witness bridge. |
| **EC08-D02-09 — D01 UNKNOWN handling** | Preserve execution result/denial independently; unresolved append/read-back enters an explicit UNKNOWN/quarantine/reconciliation path with no automatic retry, no replacement event ID and no release based on incomplete lookup. Operator resolution requires authoritative evidence. | D01 must accept the actual queue, ownership, alert/escalation and release controls before runtime activation. |

## Required branch-specific guardrails

1. **Start event:** a call returning from a legacy `None` sink is not COMMITTED proof. Until the typed Foundation path exists, current behavior remains a non-production legacy boundary; do not represent it as conformant.
2. **Start append UNKNOWN:** no adapter entry; preserve the original claim and recover the same semantic event identity once selected.
3. **Adapter outcome UNKNOWN:** retain non-replayability. Reconciliation-case registration and Foundation append acknowledgement remain independent outcomes.
4. **Completed execution + terminal append UNKNOWN:** preserve the completed execution result; resolve only the same terminal audit event. Do not roll back or repeat the tool operation.
5. **Cached READ_ONLY replay:** candidate distinct observation event only if D02 accepts the source row and identity can distinguish each replay observation without using the task/idempotency key as a substitute.
6. **Trusted pre-provider signal:** retain the trusted proof boundary; do not classify generic adapter exceptions as proof of non-entry.
7. **Role-only execution:** no attributable-actor closure until the D05 path is separately resolved.

## Approval and implementation gates

The Owner approved all nine D02 dispositions in this brief on 21 December 2026. This is a D02 selection, not a blanket cross-domain implementation or production authorization. The following independent gates remain explicit before the affected code changes:

- D04 confirms the final field/provenance allowlist and bounds.
- D05 / Architecture-Security accept actor, effect, scope and witness evidence.
- D01 accepts UNKNOWN/quarantine/reconciliation ownership and release controls.
- Foundation + Architecture-Security accept the concrete same-system-of-record PostgreSQL API, receipt semantics, exact primary read-back, completeness and transaction ownership.
- Only then implement WP-B/WP-C/WP-D and run exact-head PostgreSQL and enterprise acceptance.

## Non-authorization

No event identity algorithm, schema, migration, API, runtime behavior, permission, credential, provider, retention, export, paid usage, external transfer, deployment or production activation is authorized by this brief. It does not close #521, #1358 or #455.

**Disposition: OWNER-APPROVED D02 SELECTION (ALL NINE ITEMS), SUBJECT TO THE INDEPENDENT GATES ABOVE.**


## Source clarification — cached READ_ONLY replay after terminal append ambiguity

**Evidence checked against the current ToolBroker source and existing tests; this section records observed behavior and the boundary of the selected D02 dispositions.**

- The ToolBroker records the invocation-ledger claim before attempting the `started` audit append. If that append call raises, the claim remains `started`; the adapter/secret gateway are not entered, and a same-identity retry is blocked pending reconciliation. This is consistent with the existing A3 claim-retention record.
- After an adapter returns successfully, the broker completes the invocation-ledger row before attempting the terminal `completed` audit append. The EC-12 integration probe models append-then-raise: the operation remains `completed`, the adapter was called once, and the caller sees the terminal audit failure.
- The same probe then invokes the same READ_ONLY identity again. Current behavior returns the cached result without a second adapter call, while attempting a separate `idempotent_replay` audit record. Thus "never replay after terminal append UNKNOWN" must not be read as "never serve an already-completed cached READ_ONLY result"; the source currently distinguishes cached-result reuse from repeating the adapter effect.
- This cached-result path does not resolve the earlier `completed` append ambiguity. Nor does the test prove that the later `idempotent_replay` append is durably committed: it uses a fake sink. The earlier terminal event still needs exact identity/read-back recovery.
- The current source order also means a successful return from the legacy sink is not authoritative COMMITTED proof: `ToolAuditSink.record_attempt` returns `None`. The proposed start gate therefore remains a future typed-contract requirement, not a property proven by the current implementation.

**Decision implication for Owner review:** keep three cases distinct: (a) start append ambiguity before adapter entry; (b) terminal append ambiguity after an operation has completed; and (c) later retrieval of a cached READ_ONLY result. D02/D01 must explicitly decide whether case (c) is permitted while the prior terminal append remains unresolved and how its own observation is identified. Until selected, do not change current runtime semantics or claim that cached replay resolves audit state.



## Owner approval record — 21 December 2026

The Owner explicitly approved all nine D02 dispositions in this brief. The selected baseline is:

1. **D02-01 — Source rows:** include only the listed existing ToolBroker-emitted semantic transitions for exact producer action `tia.tool.invoke`; keep generic pre-entry validation and claim-conflict/reconciliation branches deferred.
2. **D02-02 — Event vs state:** each selected semantic transition is an immutable event; retry/read-back operate on that same event. Invocation-ledger and reconciliation state are not inferred Foundation audit events.
3. **D02-03 — Identity:** adopt the producer- and contract-version-namespaced hybrid identity abstraction. No concrete preimage, key, encoding, digest, event-ID algorithm or immutable field list is selected.
4. **D02-04 — Append/read-back:** adopt the typed receipt and exact lookup outcome vocabulary in the brief. The concrete authoritative PostgreSQL API, primary lookup and completeness proof remain Foundation / Architecture-Security acceptance gates.
5. **D02-05 — Execution gates:** select authoritative start-event COMMITTED as the adapter-entry gate; REJECTED and UNKNOWN block entry. After adapter entry, terminal audit ambiguity never authorizes repeating the tool effect.
6. **D02-06 — Transaction owner:** select the shared caller-owned UoW when genuinely shared; otherwise use a separately approved Foundation-owned append transaction. No cross-store atomicity is presumed.
7. **D02-07 — D04 fields:** select the minimization direction only. The final field/provenance allowlist, bounds, retention and schema remain D04 decisions.
8. **D02-08 — D05 actor/effect/scope:** preserve the stated classification and typed-evidence requirements. D05 / Architecture-Security retain authority over final actor, effect, exact-scope and witness acceptance.
9. **D02-09 — UNKNOWN:** select fail-closed UNKNOWN/quarantine/reconciliation semantics, with no automatic retry, replacement event ID or release on incomplete lookup. D01 retains authority over operational queue, ownership, alerts, escalation and release controls.

**Cached READ_ONLY replay clarification:** the existing cached READ_ONLY replay transition is selected as an included source row and a distinct semantic observation, provided its identity can be distinguished. It does not resolve a prior terminal append ambiguity. This approval does not create a new permission to bypass an unresolved audit condition or change current runtime behavior; D01/D02 operational handling of cached-result service while a prior terminal append remains UNKNOWN must be resolved within the accepted UNKNOWN/release controls before activation.

**Scope exclusions:** this selection does not approve a concrete identity algorithm or field schema, migration, API implementation, production runtime behavior, permission/grant, provider, credential, retention/export policy, paid usage, external transfer, deployment or production activation. It does not replace D04, D05, D01, Foundation, Architecture or Security approvals and does not close #521, #1358 or #455.
