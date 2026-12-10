# W1 — Group-Wide Foundation Audit Append/Acknowledgement Contract (Current-Main Consolidation)

**Date:** 2026-12-10  
**Evidence baseline:** `main` at `419982d480dda509ff1ec269378f0ffdd82978f0`  
**Status:** PROPOSED D02 TECHNICAL BASELINE — NOT CROSS-DOMAIN ACCEPTANCE; NOT PRODUCTION ACCEPTANCE  
**Scope:** One shared, provider-neutral Foundation audit append/acknowledgement contract for Group systems, including TIA  
**Related:** Issue #521; D02-W1-A9-001; D02 append/ack planning disposition; D05 event-class decisions; PR #1264 contract core; PRs #1277–#1285 current-main evidence

## 1. Proposed decision direction

The proposed implementation direction is **one shared Group-wide Foundation contract**, not a TIA-only append API. TIA is one producer/consumer family on the same Foundation contract used by other Group systems.

The contract is additive and versioned. It must not silently change the meaning or serialization of legacy `AuditEvent`, and it must not force all legacy producers to migrate in one release. Legacy append remains available during a bounded, evidence-backed migration period. New and migrated producers use the typed contract only after their exact source/action, actor, scope, transaction and policy mappings are accepted.

The contract covers Foundation persistence acknowledgement only. It does not merge Foundation audit events with Group Tool witness records, SecretAccessAuditEvent, TIA source outboxes, provider/model usage records or operational exception records. Correlation references may relate these evidence layers; they remain distinct records and systems of record.

**Acceptance boundary:** D02 append/ack direction is ACCEPT-WITH-CONDITIONS for continued planning only. This proposal is not cross-domain acceptance and authorizes no producer migration or production operation.

## 2. Current-main implementation status

PR #1264 merged the additive Foundation audit contract core. Current `src/group_foundation/audit_contract.py` defines:
- `FoundationAuditEnvelopeV1`;
- source-namespaced identity `(source_system, source_event_id)`;
- canonical immutable content serialization;
- `FoundationAuditAppendReceipt`;
- append dispositions `STAGED`, `COMMITTED`, `REJECTED`, `UNKNOWN`;
- exact lookup dispositions `FOUND_MATCH`, `FOUND_CONFLICT`, `NOT_FOUND_COMPLETE`, `UNKNOWN`;
- `FoundationAuditAppendPort` with append, exact read and staged-resolution methods.

This is a contract-type/core increment. It does **not** mean that all adapters implement the port, that all legacy producers are migrated, that the exact lookup has authoritative completeness in a production store, or that any producer is conformant merely because the type exists.

The in-memory adapter remains a conformance/test double. The SQLite adapter remains a local/reference adapter, not a production durability selection. No production provider or independent witness store is selected.

## 3. Canonical envelope boundary

The shared envelope is provider-neutral and versioned. Its immutable identity/content comprises:
- contract/schema version;
- source system and stable source-event identity;
- producer event name and approved policy-class reference when one exists;
- exact actor reference and actor kind as supplied by the source contract;
- exact Group/Company/Business scope reference, without parsing or inferring hierarchy from opaque scope strings;
- resource type and resource identity;
- outcome;
- source occurrence time and correlation identity;
- only minimum approved provenance/metadata references required by the event class.

The envelope must not contain raw tool payloads, prompts, customer commercial content, credentials, secrets, raw exception text or free-form rationale by default. D04-approved field allowlists and per-event-class policy remain authoritative. A technical schema cannot invent or broaden D05 policy classes.

The existing Foundation `AuditEvent` remains readable and serializable as-is during migration. An adapter maps an approved source event to the versioned envelope explicitly; it must not silently reinterpret legacy fields.

**Current implementation limitation:** the core value object enforces non-empty required strings and schema version 1, but does not yet establish D04-approved maximum lengths, byte limits, identifier grammars, timestamp grammar, field classification, retention or export. The canonical JSON serialization in the core is a technical representation, not a completed D04 records decision.

## 4. Stable identity and immutable equality

Identity is source-specific and stable across retry, process restart and lost acknowledgement:
- Prefer a deterministic identity derived from a documented source namespace plus a durable source transition identifier.
- Where deterministic derivation is not appropriate, the source must durably persist an opaque event identity before first append and reuse it on every retry.
- A new random identity per retry is prohibited.
- Identity derivation algorithms and preimages are versioned and documented; this baseline does not mandate one universal hash algorithm.

For an existing identity, the repository compares the complete canonical immutable representation, not only a digest. A digest may be used as an index/optimization but cannot replace equality. Same identity plus identical immutable content is an idempotent duplicate. Same identity plus different immutable content is a conflict and must fail closed/quarantine; it must never overwrite the first event.

Event identity is not correlation ID, invocation ID, resource ID, request ID or a display label. A producer may emit multiple semantic events from one business operation; each needs its own stable transition identity.

## 5. Append receipt and transaction ownership

The typed receipt has four dispositions with different meanings:

| Disposition | Meaning | Authority |
|---|---|---|
| `STAGED` | Event is staged inside an identified caller-owned transaction; it is not yet committed | Inner append adapter may return it with the exact transaction reference |
| `COMMITTED` | The owning transaction has confirmed commit of this exact identity and immutable content | Only the outer transaction owner or standalone transaction owner |
| `REJECTED` | The source proves the exact event was not committed, such as definitive validation rejection or confirmed rollback | Adapter/transaction owner with definitive source evidence |
| `UNKNOWN` | Commit/acknowledgement is ambiguous or source evidence is insufficient | Remains unresolved until exact-event reconciliation |

An inner append performed inside a caller-owned transaction may report only `STAGED`; it must not claim `COMMITTED`. The owner of the outermost unit of work resolves the final receipt after commit/rollback. A repository-owned standalone convenience operation may own its transaction and return the resolved receipt.

If commit acknowledgement is lost, the result is `UNKNOWN` until exact-event read-back establishes the immutable event state. An exception does not automatically prove rejection; a normal inner return does not prove commit.

## 6. Exact-event read-back

The repository exposes a direct exact-identity lookup, scoped to source namespace and event identity, with outcomes:
- `FOUND_MATCH`: exact identity exists and complete immutable content matches;
- `FOUND_CONFLICT`: identity exists but immutable content differs;
- `NOT_FOUND_COMPLETE`: authoritative exact lookup completed and found no record;
- `UNKNOWN`: lookup unavailable, incomplete, stale or otherwise unable to prove presence/absence.

Filtered history listing is not a substitute for exact-event read-back. The API must not claim a broad list is complete unless its own snapshot/completeness contract proves that claim. Absence is not `NOT_FOUND_COMPLETE` merely because a filtered list returned no rows.

The exact-lookup adapter must bind the result to the same source identity and compare the complete immutable event. A fingerprint alone is not a match proof.

## 7. Compatibility and migration

1. Keep the versioned contract additive; preserve legacy `AuditEvent` serialization and legacy `append_audit` callers during a bounded migration period.
2. Complete in-memory and SQLite reference-adapter conformance for identity, equality, transaction staging, commit/rollback resolution and exact lookup.
3. Do not treat the reference adapters as proof of production durability, cross-process atomicity, independent witness or hosted deployment.
4. Migrate only producer families whose exact source/action, actor, scope, transaction and policy mappings are accepted.
5. Keep legacy callers operational until the source census, conformance evidence and explicit migration acceptance prove no required caller remains.
6. TIA adopts the same Group contract; it does not receive a separate Foundation append API.
7. Do not automatically classify or witness unmapped legacy events. Unknown or unlisted values fail closed for any additional witness treatment.

The current census contains 77 bounded direct Foundation `AuditEvent` constructor rows, 25 TIA application audit-helper call expressions, 11 injected non-Foundation/alternate audit ports, and additional wrapper/helper caller chains. These are different inventory dimensions; they must not be added together as if each were a distinct event constructor. None is a claim of exhaustive Group producer coverage.

## 8. Producer eligibility and policy boundaries

D05's exact source/action schedule determines whether a source event is `FOUNDATION_ONLY`, `WITNESS_REQUIRED`, `EXCLUDED_WITH_REASON` or `UNKNOWN / NOT_PROVABLE`. Mixed rows require exact finite-value validation. A shared technical API does not grant event eligibility.

Current bounded policy dispositions include:
- EC-08 TIA helper: 22 exact `TIAApplication._audit` action values are FOUNDATION_ONLY after D05-W1-FND062-001; any unlisted helper value remains UNKNOWN.
- `tia.rfq.dispatch` remains EC-03 ApprovalRequest data; it is not proof of external RFQ dispatch.
- TaskOutputAuditSink remains included only for the five exact EC-07 actions already approved; production sink/acknowledgement remains unknown.
- WorkloadExchangeAuditSink remains deferred; five other task/operations/evaluation ports remain excluded from EC-07; four workforce/talent ports remain unclassified.
- EC-02 authorization evaluations remain a distinct class from downstream EC-03/07/08/09 business events. Current source maps wrapper callers, but active permission-catalogue membership and production composition remain unproven.

Do not infer that all Foundation events must be witnessed. Do not merge Foundation and Group Tool witness streams. Do not treat an internal status transition, authorization decision, TIA request, approval request or source outbox row as proof of an external business effect.

## 9. D01 recovery and acknowledgement sequencing

The source event, Foundation append, invocation ledger, reconciliation hook and any terminal audit/witness receipt are distinct facts.

After an exact source-specific transition is proven, required reconciliation-hook and terminal-audit attempts are independent: failure of one must not suppress the other. Their outcomes are recorded separately. Ambiguous acknowledgement remains `UNKNOWN`; no blind replay or duplicate side effect is allowed. A previously observed `ALREADY_UNKNOWN` ledger state alone does not prove that later hook/audit effects completed; an explicit operator/reconciliation workflow is required before any retry decision.

Current A9 evidence confirms the ToolBroker implementation still short-circuits the terminal audit attempt if the provider reconciliation hook raises. The merged D01 sequencing decision does not itself make the current runtime conformant. The descriptor, typed hook result, stable event identity and Foundation append receipt remain gated by the applicable D02/D04/D05/D01 decisions.

The API contract does not itself grant replay, restore, release, provider retry, credential rotation, or external-action authority.

## 10. Required conformance tests

- same source identity + same immutable content is idempotent;
- same identity + changed actor, scope, action, resource, outcome, source time or correlation is a conflict;
- stable identity survives retry and restart;
- a fresh random identity on retry is rejected by producer contract tests;
- inner append in caller-owned transaction cannot report `COMMITTED`;
- `STAGED` receipt binds the exact transaction reference and immutable content;
- outer owner resolves `COMMITTED` only after commit;
- rollback resolves `REJECTED` only when rollback is definite;
- simulated lost commit acknowledgement resolves `UNKNOWN` until exact read-back;
- exact read-back distinguishes match, conflict, complete absence and unavailable/incomplete lookup;
- concurrent duplicate append does not create two records;
- scope mismatch and unknown source/policy mapping fail closed;
- sensitive payload, prompt, secret and raw exception text do not enter the envelope;
- legacy `append_audit` behavior and serialized records remain compatible;
- in-memory and SQLite reference adapters pass the same contract suite;
- no test infers witness completion from Foundation append completion;
- producer fault tests preserve business denial/result semantics while separately reporting audit-delivery UNKNOWN.

## 11. Open cross-domain dependencies

Before this proposal is considered accepted:
- **D02:** accept the exact envelope/identity/receipt/read-back/transaction contract and source-specific producer conformance rules.
- **D04:** approve field allowlists, canonicalization inputs, identifier grammar/length/byte bounds, metadata minimization, records purpose, retention, export and legal-hold basis.
- **D05:** complete exact producer/action/control-objective schedule, including indirect/helper callers, distinct ports, actor/scope and exact-value policy dispositions.
- **D01:** accept operational UNKNOWN, quarantine, incident, reconciliation and retry procedures.
- **Architecture/Security:** review concrete adapter transaction semantics, common-mode failure, scope preservation, exact read-back completeness and any future witness bridge.
- **Owner / phase governance:** any production database, independent witness, KMS/HSM, key custody, provider activation, deployment, external communication, production migration or phase acceptance remains separately reserved.

No cross-domain acceptance is inferred from an internal technical review. This review is not an independent assurance certificate.

## 12. Delivery plan and non-authorization

**Increment 1 — shared contract core:** additive value types and reference-adapter conformance. The contract core types are merged; complete adapter conformance and production integration are not thereby accepted.

**Increment 2 — bounded producer migrations:** migrate only source families with complete policy/actor/scope mappings and accepted source identity/transaction semantics; preserve legacy compatibility for all others.

**Increment 3 — Group/TIA integration:** adopt the same shared API in Group and TIA call sites; reconcile D01 sequencing; demonstrate exact-head end-to-end and failure-path evidence.

**Increment 4 — operational and phase acceptance:** complete evidence, runbooks, reviews and Owner acceptance. No production activation is implied by code merge.

This proposal does not select or authorize a production database, independent witness provider, KMS/HSM, key custody, credentials, retention period, legal hold, export, deployment, external notification, production migration or launch. It does not close W1/#521, W0 or any phase gate.

**Current status:** W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2. The proposal remains NOT ACCEPTED pending the cross-domain dependencies above.
