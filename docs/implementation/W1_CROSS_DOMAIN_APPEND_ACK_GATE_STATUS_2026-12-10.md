# W1 — Cross-Domain Append/Acknowledgement Gate Status

**Date:** 2026-12-10  
**Baseline:** `main` at `73ab228fefd8474ca70484d6e77a5a59555f1a9a`  
**Purpose:** reconcile the current status of the D02 Foundation append/acknowledgement gate after the 10 December evidence increments.  
**Status:** evidence/status note only; no contract acceptance, implementation authorization, producer migration or phase change.

## 1. Executive finding

The project has moved beyond the earlier state in which D01 and D04 inputs were merely Draft/open. Their bounded decision records are now merged. That is real progress, but it does **not** mean the Group-wide D02 contract is accepted: the D01 and D04 dispositions are conditional and narrowly scoped; D05 producer/action/actor/scope coverage remains incomplete; the consolidated D02 proposal has no fresh Architecture/Security review submission; and the SQLite reference adapter gaps recorded in PR #1288 remain unresolved.

Accordingly, **D02 remains NOT CROSS-DOMAIN ACCEPTED; W1 / Issue #521 remains OPEN and BLOCKS W2.** No producer migration or runtime implementation is authorized by this status note.

## 2. Current evidence and exact scope

| Gate / evidence | Current disposition | What it covers | What remains open |
|---|---|---|---|
| D02 internal design — PR #1257 | Merged; ACCEPT-WITH-CONDITIONS for contract semantics and continued planning only | Source-specific hybrid stable identity; versioned canonical immutable equality; staged UoW receipt; COMMITTED / REJECTED / UNKNOWN; exact lookup outcomes; explicit transaction ownership | Not cross-domain acceptance or runtime authorization. The later consolidated proposal in PR #1286 still needs a fresh review against current evidence. |
| D04 — PR #1252 / D04-W1-EC08-002 | Merged; ACCEPT-WITH-CONDITIONS for the exact EC-08 `tia.tool.invoke` source-record minimization/provenance objective | Bounded field treatment for the one ToolBroker Foundation event | Not a Group-wide immutable-field allowlist, identifier grammar/length/byte bounds, generic canonicalization, retention/export/legal-hold policy, or approval for other event classes. |
| D01 — PR #1253 / D01-W1-A9-001 | Merged; ACCEPT-WITH-CONDITIONS for bounded ToolBroker failure sequencing | After exact invocation-ledger UNKNOWN transition proof, attempt reconciliation hook and terminal UNKNOWN audit independently; preserve separate outcomes; no blind replay | Does not accept the D02 ledger API, hook descriptor, caller-visible error contract, Foundation receipt/read-back, generic incident/recovery ownership or runtime behavior. |
| Architecture/Security — PR #1257 review | ACCEPT-WITH-CONDITIONS on the five D02 design semantics for planning | Internal Owner-led challenge of the D02 decision as it existed for that review | Not fresh acceptance of the consolidated PR #1286 proposal plus PR #1288 adapter findings. PR #1286 has no review threads or submitted review comments. No independent certification is claimed. |
| D05 producer mapping | Bounded, not complete | 77 direct Foundation AuditEvent constructor rows have been inventoried/revalidated; 22 exact TIAApplication helper actions are classified FOUNDATION_ONLY; 11 injected/alternate audit ports and several wrapper caller chains have separate inventories | Exhaustive AST/static census, dynamic/helper caller expansion, exact actor and scope provenance, all source-to-sink mappings, transaction owner and row-level policy disposition remain incomplete. UNKNOWN remains UNKNOWN. |
| D02 SQLite adapter — PR #1288 | Merged technical review; gaps remain | Identifies specific mismatches between the reference adapter and the proposed D02 semantics | Begin/lock failure can be classified REJECTED without exact absence proof; caller-UoW append errors can lose transaction reference/staged tracking; staged resolution is process-local and not restart-recoverable; FOUND_CONFLICT can be collapsed into REJECTED. Transaction-reference ownership and remote NOT_FOUND_COMPLETE proof are also unresolved. |

## 3. Producer inventory dimensions — do not combine counts

The current evidence contains several different inventory units. They must not be summed as if they were distinct event producers:

- **77 bounded direct constructor rows:** Foundation `AuditEvent` construction sites. Structural revalidation is recorded, but repository-wide exhaustive census and full row-level conformance are not established.
- **25 TIA application helper call expressions:** call sites feeding the TIA helper; the 22 exact finite action values classified FOUNDATION_ONLY are a policy-value set, not 22 additional constructors.
- **11 injected/alternate audit ports:** separate interfaces and event models. Group Tool witness, SecretAccessAuditEvent, Task Output audit and TIA source outboxes must remain distinct from Foundation AuditEvent.
- **Wrapper/helper fan-in:** authorization wrappers, API routes, TIA agent and other caller chains affect actor/scope and sequencing, but do not create a new event constructor each time.

The authoritative producer-to-sink conformance inventory still needs, per exact producer/call site: source event identity; event class/action; actor kind and identity namespace; exact scope provenance; resource/outcome; transaction owner; sink; receipt/acknowledgement; exact-event read-back; retry/recovery behavior; named tests; and exact-head CI evidence.

## 4. Dependency-ordered next work

1. **Fresh Architecture/Security review:** review the consolidated Group-wide proposal (PR #1286) together with the concrete adapter findings in PR #1288. The review must explicitly accept, conditionally accept or reject each unresolved semantic: identity source/preimage boundary, immutable field set/versioning, transaction ownership, begin/commit ambiguity, staged receipt restart recovery, conflict preservation, exact absence proof and source/stream isolation.
2. **D04/D01 synchronization:** carry the merged conditional decisions into the generic contract without widening their scope. D04 still needs the applicable Group-wide field/records decisions; D01 still needs operational ownership and recovery beyond the one ToolBroker sequence.
3. **D05 completion:** finish the exhaustive source/call-site census and exact row dispositions for action, actor, scope, source/stream and witness eligibility. Keep unclassified or unprovable rows UNKNOWN; do not infer a universal bridge.
4. **Only after those gates:** prepare a bounded reference-adapter correction and conformance plan for the PR #1288 gaps. Preserve the distinction between SQLite reference evidence and production adapter/durability evidence.
5. **Then:** propose producer migrations one source family at a time, only after its exact mapping and adapter conformance are accepted.

## 5. Non-authorization and phase status

This note does not authorize source/runtime changes, producer migration, schema/API/permission changes, provider selection, credentials, keys/KMS/HSM, retention/export, external contact, deployment, production activation or spending. It does not replace any Owner-reserved decision or formal phase acceptance.

**Phase status unchanged:** W0 ACTIVE / NOT CLOSED; W1 / Issue #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; TIA production integration remains behind the existing accepted phase gates.
