# TIA-DEC-2026-12-21-05 — EC-08 D02 Owner Selection

**Date:** 21 December 2026  
**Authority:** TIA Owner  
**Status:** APPROVED — NINE D02 DISPOSITIONS SELECTED, SUBJECT TO INDEPENDENT CROSS-DOMAIN GATES  
**Scope:** EC-08 ToolBroker audit semantic contract, exact producer action `tia.tool.invoke`

## Decision

The Owner explicitly approves all nine dispositions in `docs/implementation/W1_D02_EC08_OWNER_DECISION_BRIEF_CANDIDATES_2026-12-21.md`. They are now selected D02 decisions rather than candidate recommendations.

1. **Source rows:** include the existing ToolBroker-emitted transitions listed in the approved brief. Defer generic pre-entry validation and claim-conflict/reconciliation branches.
2. **Event vs state:** selected semantic transitions are immutable events. Retry/read-back operate on the same event; invocation-ledger and reconciliation state are separate.
3. **Identity:** select the producer- and contract-version-namespaced hybrid identity abstraction. Concrete preimage/key, encoding, digest, event-ID algorithm and immutable field list are not selected.
4. **Append/read-back:** select typed receipt states and exact lookup outcomes specified in the brief. Concrete authoritative PostgreSQL API, primary lookup and completeness proof require Foundation / Architecture-Security acceptance.
5. **Start/terminal gates:** adapter entry requires authoritative start-event COMMITTED. REJECTED/UNKNOWN block entry. Once adapter entry occurs, terminal append ambiguity never authorizes repeating the tool effect.
6. **Transaction owner:** use a genuinely shared caller-owned UoW when available; otherwise a separately approved Foundation-owned append transaction. No presumed cross-store atomicity.
7. **D04 fields:** approve minimization direction only. Final field/provenance allowlist, bounds, retention and schema remain D04 decisions.
8. **D05 actor/effect/scope:** preserve the classifications and typed-evidence requirements in the approved brief. Final acceptance remains with D05 / Architecture-Security.
9. **D01 UNKNOWN:** select fail-closed UNKNOWN/quarantine/reconciliation semantics, with no automatic retry, replacement event ID or release on incomplete lookup. D01 retains authority over queue, ownership, alert/escalation and release operations.

## Cached READ_ONLY replay clarification

The cached READ_ONLY replay transition is included as a source row and a distinct semantic observation, provided its identity can be distinguished. It does not resolve a prior terminal append ambiguity. This decision does not authorize bypassing an unresolved audit condition or change current runtime behavior. D01/D02 operational handling of cached-result service while a prior terminal append remains UNKNOWN must be resolved within accepted UNKNOWN/release controls before activation.

## Independent gates and exclusions

This decision does not replace D04, D05, D01, Foundation, Architecture or Security approvals. It does not approve a concrete identity algorithm, schema/migration, API implementation, production runtime behavior, permission/grant, provider, credential, retention/export policy, paid usage, external transfer, deployment or production activation.

No PostgreSQL adapter or Agent Runtime composition-root implementation may assume the missing Foundation typed-audit API or transaction contract. Those must first be accepted by Foundation and Architecture/Security, followed by exact PostgreSQL conformance/recovery tests.

Issues #521, #1358 and #455 remain open and gated.

## Implementation status

**Decision approved; implementation not yet authorized beyond dependency-safe source mapping and documentation/traceability.** Keep Designed / Implemented / Tested / Merged / Operationally Accepted / Production Ready as separate states.
