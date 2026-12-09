# W1 — Group-Wide Foundation Audit Append/Acknowledgement Contract

**Status:** D02 implementation baseline — proposed for cross-domain review; not production acceptance  
**Date:** 2026-12-09  
**Scope:** One shared, provider-neutral Foundation audit append/acknowledgement contract for Group systems, including TIA  
**Related:** Issue #521; PRs #1250, #1252, #1253, #1257; W1 audit event classification and responsibility contract; D05 bounded producer/action dispositions

## 1. Decision direction

The implementation direction is a **single Group-wide Foundation contract**, not a TIA-only contract. TIA is one consumer/producer family on the same Foundation contract used by the rest of the Group.

The contract is additive and versioned. It must not silently change the meaning or serialization of the existing `AuditEvent` model, and it must not force every existing producer to migrate in one release. Legacy append remains compatible during a bounded migration period. New and migrated producers use the typed contract. No producer is treated as conformant merely because it calls the shared API.

The contract covers Foundation persistence acknowledgement only. It does not merge Foundation audit events with Group Tool witness records, SecretAccessAuditEvent, TIA source outboxes, provider/model usage records, or operational exception records. Correlation references may relate these evidence layers; they remain distinct records and systems of record.

## 2. Canonical envelope boundary

The shared envelope is provider-neutral and versioned. Its immutable identity/content comprises:

- contract/schema version;
- source system and stable source-event identity;
- producer event name and approved policy-class reference (when a policy mapping exists);
- exact actor reference and actor kind as supplied by the source contract;
- exact Group/Company/Business scope reference, without parsing or inferring hierarchy from opaque scope strings;
- resource type and resource identity;
- outcome;
- source occurrence time and correlation identity;
- only the minimum approved provenance/metadata references required by the event class.

The envelope must not contain raw tool payloads, prompts, customer commercial content, credentials, secrets, raw exception text, or free-form rationale by default. D04-approved field allowlists and per-event-class policy remain authoritative. A technical schema cannot invent or broaden D05 policy classes.

The existing Foundation `AuditEvent` remains readable and serializable as-is during migration. An adapter maps an approved source event to the versioned envelope explicitly; it must not silently reinterpret legacy fields.

## 3. Stable identity and immutable equality

Identity is source-specific and stable across retry, process restart and lost acknowledgement:

- Prefer a deterministic identity derived from a documented source namespace plus a durable source transition identifier.
- Where deterministic derivation is not appropriate, the source must durably persist an opaque event identity before first append and reuse it on every retry.
- A new random identity per retry is prohibited.
- Identity derivation algorithms and preimages are versioned and documented; this baseline does not mandate a universal hash algorithm.

For an existing identity, the repository compares the complete canonical immutable representation, not only a digest. A digest may be used as an index/optimization but cannot replace equality. Same identity plus identical immutable content is an idempotent duplicate. Same identity plus different immutable content is a conflict and must fail closed/quarantine; it must never overwrite the first event.

## 4. Append receipt and transaction ownership

The shared append API returns a typed staged receipt, not a bare success boolean:

- `COMMITTED`: the transaction owner has confirmed the commit.
- `REJECTED`: the append was definitively rejected before commit.
- `UNKNOWN`: commit/acknowledgement is ambiguous and requires exact-event reconciliation.

An inner append performed inside a caller-owned transaction may report only that the event is staged; it must not claim `COMMITTED`. The owner of the outermost unit-of-work resolves the final receipt after commit/rollback. A repository-owned standalone convenience operation may own its transaction and return the resolved receipt.

If commit acknowledgement is lost, the result is `UNKNOWN` until exact-event read-back establishes the immutable event state. A read-back match may confirm persistence; absence is only `NOT_FOUND_COMPLETE` when the read path can prove the exact lookup was complete. Otherwise the result remains `UNKNOWN`.

## 5. Exact-event read-back

The repository exposes a direct exact-identity lookup, scoped to the source namespace and event identity, with outcomes:

- `FOUND_MATCH`: exact identity exists and complete immutable content matches.
- `FOUND_CONFLICT`: identity exists but immutable content differs.
- `NOT_FOUND_COMPLETE`: exact lookup completed against the authoritative repository and found no record.
- `UNKNOWN`: lookup unavailable, incomplete, stale or otherwise unable to prove presence/absence.

Filtered history listing is not a substitute for exact-event read-back. The API must not claim that a broad list is complete unless its own snapshot/completeness contract proves that claim.

## 6. Compatibility and migration

1. Introduce the versioned contract and reference-adapter conformance tests without changing legacy event meaning.
2. Implement the contract in the in-memory adapter for deterministic unit tests.
3. Implement the contract in the SQLite development/reference adapter, preserving its explicitly non-production status.
4. Keep existing `append_audit` callers working through a compatibility path; do not automatically classify or witness unmapped legacy events.
5. Migrate producer families in dependency order only after their exact source/action, actor, scope, transaction and policy mappings are approved.
6. TIA adopts the same Group contract; it does not receive a separate Foundation append API.
7. Remove or deprecate the legacy path only after source census, conformance evidence and explicit migration acceptance prove no required caller remains.

The 77 direct Foundation `AuditEvent` constructor rows are a bounded census, not an exhaustive producer inventory. Helper callers, indirect constructors, dynamic values and distinct audit ports remain open. No claim of group-wide producer conformance is permitted until the census is completed.

## 7. Producer eligibility and policy boundaries

A shared technical API is available to Group producers, but it does not grant event eligibility. D05's exact source/action policy schedule determines whether an event is FOUNDATION_ONLY, WITNESS_REQUIRED, EXCLUDED_WITH_REASON or UNKNOWN/NOT_PROVABLE. Mixed rows require exact finite-value validation. Unknown or unlisted values fail closed for any additional witness treatment.

Do not infer that all Foundation events must be witnessed. Do not merge Foundation and Group Tool witness streams. Do not treat a TIA dispatch request or internal status as proof of external delivery. Source-native evidence remains authoritative for the business transition.

## 8. D01 recovery and acknowledgement sequencing

The source event, Foundation append, invocation ledger, reconciliation hook and any terminal audit/witness receipt are distinct facts.

After an exact source-specific transition is proven, required reconciliation-hook and terminal-audit attempts are independent: failure of one must not suppress the other. Their outcomes are recorded separately. Ambiguous acknowledgement remains `UNKNOWN`; no blind replay or duplicate side effect is allowed. A previously observed `ALREADY_UNKNOWN` ledger state alone does not prove that later hook/audit effects completed; an explicit operator/reconciliation workflow is required before any retry decision.

The API contract does not itself grant replay, restore, release, or external-action authority.

## 9. Required conformance tests

- same source identity + same immutable content is idempotent;
- same identity + changed actor, scope, action, resource, outcome, source time or correlation is a conflict;
- stable identity survives retry and restart;
- a fresh random identity on retry is rejected by producer contract tests;
- inner append in caller-owned transaction cannot report COMMITTED;
- outer owner resolves COMMITTED only after commit;
- rollback resolves REJECTED only when rollback is definite;
- simulated lost commit acknowledgement resolves UNKNOWN until exact read-back;
- exact read-back distinguishes match, conflict, complete absence and unavailable/incomplete lookup;
- concurrent duplicate append does not create two records;
- scope mismatch and unknown source/policy mapping fail closed;
- sensitive payload, prompt, secret and raw exception text do not enter the envelope;
- legacy `append_audit` behavior and serialized records remain compatible;
- in-memory and SQLite adapters pass the same contract suite;
- no test infers witness completion from Foundation append completion.

## 10. Explicit non-authorization and open dependencies

This group-wide contract direction does not select or authorize a production database, independent witness provider, KMS/HSM, key custody, credentials, retention period, legal hold, export, deployment, external notification, production migration or launch. It does not close W1/#521, W0 or any phase gate.

Before implementation is considered accepted, the following evidence remains required:
- complete D05 producer/action/control-objective schedule, including indirect/helper callers and distinct audit ports;
- D04-approved envelope field allowlists, canonicalization grammar and metadata minimization;
- D05 exact actor/scope/policy mappings and exact-value rules;
- D01 operational UNKNOWN, quarantine, incident and retry procedures;
- Architecture/Security review of the concrete contract and adapter transaction semantics;
- test evidence on exact commit head and explicit Owner acceptance where reserved.

## 11. Delivery plan

**Increment 1 — shared contract core:** versioned immutable envelope, identity/equality rules, typed receipts, exact lookup outcomes, in-memory and SQLite reference adapters, focused conformance tests.

**Increment 2 — bounded producer migrations:** migrate only source families with complete policy/actor/scope mappings; preserve legacy compatibility for all others.

**Increment 3 — Group/TIA integration:** adopt the same shared API in Group and TIA call sites; reconcile D01 sequencing; demonstrate exact-head end-to-end and failure-path evidence.

**Increment 4 — operational and phase acceptance:** complete evidence, runbooks, review and Owner acceptance. No production activation is implied by code merge.
