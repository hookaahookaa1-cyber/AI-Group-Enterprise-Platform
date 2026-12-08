# W1 GAP-06 / GAP-07 — D02 Source-Specific Contract Proposal

**Version:** 0.1  
**Date:** 2026-12-07  
**Status:** D02 DESIGN PROPOSAL — REVIEWED WITH CONDITIONS FOR CONTINUED CONTRACT DRAFTING ONLY; NOT AN APPROVED RUNTIME API  
**Authority:** Prepared under the Owner-confirmed interim decision-surrogate delegation; bounded by D05-W1-SOURCE-PORT-002, DEC-W1-GAP06-001, DEC-W1-SEC06-001 and DEC-W1-GAP07-001  
**Baseline:** current `main` = `cf765cd3479bf30eaafc577067758344761cb1f1`; source references below were re-read on current main  
**Related:** Issue #521; Draft PR #1067; `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`; `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`; `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`; `W1_AUDIT_RELAY_WITNESS_CONFORMANCE_GAP_MATRIX.md`; `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md`

## 1. Executive disposition

This proposal defines the next source-specific design boundary without adding runtime code, schema, API, permissions or provider choices.

- **GAP-06:** Treat Foundation AuditEvent, Group Tool PreparedGroupToolAuditEvent / witness, TIA source outboxes and SecretAccessAuditEvent as distinct source/evidence models. If D05 explicitly requires witnessing for a particular Foundation producer/action, represent it through a separately versioned Foundation-source mapping and source-specific witness stream. Do not coerce Foundation records into the Group Tool event schema and do not infer coverage from a TIA relay's Foundation append.
- **GAP-07:** A Foundation history result is complete only when the source adapter pins one immutable read snapshot and proves the exact result set for that snapshot with a stable deterministic order, count, terminal marker and integrity root. The current filtered list API does not meet this contract. A timestamp/rowid cursor or end-of-list alone is insufficient.
- **Sequencing:** D05 must approve exact Foundation producer/action coverage and the permitted fingerprint metadata before any Foundation event is considered in-scope for witnessing. Architecture/Security must review the source stream namespace, snapshot semantics, trust bootstrap, key lifecycle and failure-domain model before a versioned API or runtime work is proposed.

This is a proposal for review, not acceptance of either gap. No code/runtime work is authorized.

## 2. Revalidated source facts and constraints

### 2.1 Foundation source model

Current `src/group_foundation/repository.py` defines `AuditEvent` with exactly these fields:

- `event_id`
- `actor_id`
- `action`
- `resource_type`
- `resource_id`
- `scope_key`
- `outcome`
- `reason`
- `occurred_at`
- `correlation_id`

The inspected model has no explicit event-class ID, event-schema version, source-outbox identity, stream/epoch, sequence, witness intent or receipt. The repository exposes `append_audit` and `list_audit_events(correlation_id, resource_type, resource_id)`; it does not expose an event-ID filter, scope filter, limit, cursor, snapshot token, high-water mark or completeness assertion.

The current SQLite adapter stores the Foundation fields in `audit_events`, enforces `event_id` as the primary key, and lists by `occurred_at, rowid`. The in-memory adapter sorts by `occurred_at`. Neither ordering is a stable cross-store pagination boundary. The SQLite `rowid` is a local implementation detail and is not an approved stream sequence. The project register records SQLite as reference/development, not a production persistence selection.

The `scope_key` is one opaque string in the inspected event model. This proposal does not parse it into Group/Company/Business identifiers or infer a hierarchy. Any scope translation requires a separately authoritative mapping contract.

### 2.2 Group Tool witness model

Current `src/group_operating_systems/tools/audit.py` defines `PreparedGroupToolAuditEvent` with a Group Tool-specific schema, including principal/employee/task/correlation, Group/Company/Business scope, tool reference, idempotency key, payload digest, outcome, approval reference, occurrence time, previous/event hashes, schema version and stream ID.

Current `src/group_operating_systems/tools/audit_witness.py` defines the five-operation `AuditAppendWitnessStore` append/recovery port: `read_intent`, `read_head`, `prepare_intent`, `finalize_intent`, `list_prepared`. The in-memory implementation is a test double. The existing port does not provide authenticated committed-history enumeration or cryptographic receipt verification.

The Group Tool recovery factory consumes Group Tool-shaped events. The existing History-Proof contract and Recovery-Source contract are separate proposed/engineering boundaries; neither supplies a Foundation bridge today.

### 2.3 TIA and Secret evidence boundaries

The inspected TIA reconciliation/model-usage relays append or confirm Foundation AuditEvent records and acknowledge their own source outboxes under their respective contracts. That is not a Group Tool witness receipt and does not prove complete Foundation enumeration.

`SecretAccessAuditEvent` is a separate model and `SecretAuditPort`; it is not silently included in this Foundation mapping. D05 classification for the four talent/workforce ports and all other source/action questions remains governed by the recorded D05 decisions.

### 2.4 Binding policy boundaries

- D05-W1-SOURCE-PORT-002 governs the exact 11 injected Protocol ports only. It does **not** classify the whole Foundation AuditEvent catalogue.
- Only the five exact Task Output actions recorded in EC-07 remain included there. No Foundation event coverage is inferred from that fact.
- No universal “all Foundation events are witnessed” policy exists.
- No Group Tool witness receipt, source outbox DELIVERED state, Foundation append, local hash anchor or recovery manifest substitutes for another boundary's proof.

## 3. GAP-06 — proposed Foundation-to-witness mapping contract

### 3.1 Coverage eligibility

A Foundation AuditEvent is eligible for a witness mapping only when a versioned D05 schedule names the exact:

1. policy-class reference and control objective;
2. producer family and concrete source call site(s);
3. exact `action` value/template and `resource_type` boundary;
4. allowed outcomes and any denial/failure/replay variants;
5. applicable scope semantics and authoritative scope resolver, if needed;
6. whether Foundation persistence, witness evidence and recovery-source retention are each required;
7. approved metadata/fingerprint fields and prohibited payload fields.

An unlisted action, producer, outcome or scope is OUT-OF-SCOPE / UNCLASSIFIED, not automatically inherited from a neighboring class. A D05 class approval without the exact producer/action mapping is insufficient.

### 3.2 Source identity and immutable reference

The proposed logical source identity is the tuple:

`(source_system_id, source_record_id)`

For the current Foundation model:

- `source_system_id` is a stable, versioned identifier assigned by the future adapter contract (candidate label only: `foundation.registry.audit`);
- `source_record_id` is the existing immutable `AuditEvent.event_id`;
- the original Foundation event remains authoritative and is never rewritten to add witness fields;
- the mapping record binds the exact `scope_key` string and original `correlation_id` without interpreting either;
- any mapping version, stream identity, sequence, intent or receipt is evidence about the mapping, not a replacement Foundation event identity.

The same source identity with changed immutable source content is a hard CONFLICT and quarantine condition. It must not be “fixed” by generating a new source ID or intent ID.

### 3.3 Proposed privacy-minimized witness mapping

A future Foundation-specific witness envelope should be a separately versioned type, not a fabricated `PreparedGroupToolAuditEvent`. Its logical mapping fields for Architecture/Security review are:

| Mapping element | Proposed treatment |
|---|---|
| Mapping schema/version | Explicit version, independent of the current Foundation event model |
| Source identity | Stable source-system ID + original Foundation event ID |
| Policy identity | Exact D05-approved policy-class ID and mapping-schedule version; absent means not eligible |
| Producer identity | Approved producer/call-site ID and exact action/resource-type values |
| Actor reference | Existing actor ID only where D05/D04 approve the metadata use |
| Resource reference | Existing resource type/ID only where approved; no resource payload |
| Scope | Exact opaque Foundation `scope_key`; no inferred split or scope widening |
| Outcome/time | Existing outcome and occurred-at values with source semantics preserved |
| Correlation | Existing correlation ID as a reference only; it does not establish identity by itself |
| Integrity binding | A versioned digest/fingerprint of the immutable source record, subject to D05/D04 approval of the exact preimage fields |
| Reason | Excluded from the witness envelope by default; whether its digest may be included is an explicit D05/D04 privacy decision |
| Payload/secrets | Never included |

The exact immutable fingerprint preimage must be approved before implementation. If it excludes `reason`, it cannot prove that the reason field was unchanged; if it includes `reason`, the resulting digest may still be sensitive metadata. This is a deliberate policy blocker, not a field for D02 to decide unilaterally.

The mapping must preserve the original Foundation event schema/version as “legacy/unversioned” until an approved migration or schema-version mechanism exists. It must not backfill or rewrite historical events as part of this proposal.

### 3.4 Stream and append boundary

**Candidate design for review:** use a Foundation-source-specific witness stream namespace, keyed by the exact governed Group/source/scope partition and an explicit epoch. Do not reuse `group-tool-audit/global-v1` or treat its sequence as a Foundation sequence. The exact namespace and whether partitioning is per Group, per source, or per scope require Architecture/Security review because the current Foundation model has only opaque `scope_key`, while the current witness port's head lookup is keyed only by `stream_id`.

The conceptual lifecycle remains separate and explicit:

1. Foundation source record committed under its own repository transaction;
2. policy schedule resolved against the exact source/action/scope;
3. stable mapping intent prepared with the same source identity and immutable fingerprint;
4. witness append/commit under the future Foundation-specific stream contract;
5. authenticated receipt/history reference verified;
6. recovery-source record durably retained and cross-checked where policy requires it;
7. source-specific terminal state recorded.

No stage is implied by another. In particular, a Foundation append cannot be reported as “witnessed”; a witness PREPARED/COMMITTED record cannot be reported as “recovery retained”; and an outbox acknowledgement cannot cross a required later boundary.

The sequence above is a conceptual dependency model only. It does not choose whether the bridge is synchronous, asynchronous, outbox-driven or transactionally coupled. That topology requires Architecture/Security review and explicit failure-window analysis.

### 3.5 Unknown, retry and conflict rules

- Timeout, lost response, unavailable read-back, incomplete history or unresolved commit: `UNKNOWN`; retain the same source identity, mapping intent and exact fingerprint.
- Retry resolution: query the same identity/intent under fresh exact-scope authorization; accept only an exact immutable match and authenticated evidence.
- Same source ID with different fingerprint, same intent ID with different envelope, wrong scope/stream/epoch, invalid receipt or stale head: `CONFLICT / QUARANTINE`.
- No new identity to escape ambiguity; no blind retry; no source acknowledgement or append-gate release based on an unknown result.
- Authorization is independently revalidated at the Foundation, witness and recovery-source boundaries. Permissions do not transitively cross stores.

### 3.6 Required Architecture/Security dispositions before API design

1. Is a dedicated Foundation witness stream acceptable, and what is its exact namespace/partition key?
2. What trusted mapping binds opaque Foundation `scope_key` to exact Group/Company/Business authority without inference?
3. What exact source fields form the immutable fingerprint, especially the treatment of `reason`?
4. Which source/action schedule and producer call sites are in scope under D05?
5. How does a Foundation mapping obtain authenticated receipts and complete committed-history proof without changing the existing Group Tool event contract?
6. What is the source acknowledgement boundary if Foundation append commits but witness/recovery is unknown?
7. What are the genesis, epoch transition, key rotation/revocation and trust-bootstrap rules?
8. What are the common-mode failure domains and independent administrator boundaries for Foundation, witness, recovery and checkpoint authority?

The existing History-Proof proposal's open review findings remain applicable: immutable manifest snapshot consistency, checkpoint namespace, genesis/trust bootstrap, historical verification after key revocation, receipt-to-manifest coverage, stable checkpoint candidate identity and common-mode failure-domain threat model.

## 4. GAP-07 — proposed Foundation complete-enumeration contract

### 4.1 Request identity and authorization

Every enumeration request is bound to:

- exact source-system identifier and source adapter version;
- exact Foundation repository/store identity;
- exact opaque `scope_key` or an explicitly approved scope set;
- optional approved producer/action/resource filters (filters may narrow but never broaden authorization);
- requested retained range and source schema/mapping versions;
- caller principal, purpose, authorization decision and request correlation;
- a stable enumeration request ID.

The source adapter revalidates read permission on every page/read operation. The current `RegistryRepository.list_audit_events` does not accept scope or pagination arguments; this is a contract gap, not permission to bypass authorization.

### 4.2 Snapshot pinning

A snapshot is an immutable view of one exact source dataset at a defined read boundary. The snapshot must be established before the first page is returned and remain logically unchanged for every retry/page under that snapshot ID.

- Later appends are excluded from the pinned snapshot and appear only in a later snapshot.
- An append with an older `occurred_at` value must not be able to enter an already issued snapshot.
- The snapshot cannot be inferred from a timestamp, maximum event ID, `rowid`, last page or caller wall-clock time.
- A backend that cannot retain or prove the same snapshot across page requests returns `PARTIAL / UNKNOWN / NOT_PROVABLE`.
- Cross-store snapshots are not atomic by implication; each source supplies its own snapshot proof.

**Reference-adapter candidate:** for SQLite conformance only, a read transaction held on one connection can pin a database read view for the lifetime of an enumeration session. The adapter would use a deterministic unique ordering by the bytewise `event_id` value within that pinned view, not `rowid` or a timestamp-derived cursor. The adapter must expire/reject the session if the connection/transaction is lost; it must not resume against a new snapshot under the old snapshot ID. This is a reference design candidate, not a production database choice or implementation authorization.

For adapters that cannot hold a stable read view across calls, an immutable materialized snapshot/manifest may be proposed, but its storage, access, retention and failure-domain consequences require separate review.

### 4.3 Deterministic pagination and completeness proof

Each page is bound to the exact snapshot ID, source identity, scope, filter set, schema/mapping version and enumeration request ID. The cursor is opaque, authenticated or otherwise tamper-evident, and bound to that snapshot and caller scope.

A successful complete enumeration must provide:

- deterministic unique ordering and stable retry behavior for each cursor;
- page number/identity, first/last source record identity and record count;
- prior-page digest or equivalent ordered-page chaining;
- declared total record count and page count for the pinned snapshot;
- terminal marker bound to the same snapshot and final page;
- an ordered result root/digest over the exact canonical metadata records;
- explicit completeness status and any retention/query limitation;
- observation time and adapter/version identity.

The verifier checks page continuity, no overlap, no duplicate event IDs, no missing page, exact declared counts, stable cursor replay, terminal marker, scope/filter consistency and recomputed ordered root. “No next page” without these checks is not completeness proof.

An empty result is complete only when the authenticated snapshot manifest explicitly declares zero matching records for the exact authorized scope/filter/range and the terminal proof verifies.

### 4.4 Legacy ordering and timestamps

The existing SQLite query orders by `occurred_at, rowid`; the in-memory implementation orders by `occurred_at`. Neither is reused as the new cursor contract. This proposal uses `event_id` bytewise order only as a deterministic enumeration order inside a pinned snapshot; it does not claim chronological ordering.

Existing timestamps, including legacy blank/backfilled values and producer-supplied offsets, are preserved as stored. The enumerator must not normalize or rewrite historical timestamps during read. If a future consumer needs chronological analysis, it must treat time parsing/normalization as a separate derived view and retain the source ordering/proof.

### 4.5 Result vocabulary

| Result | Required evidence | Consumer behavior |
|---|---|---|
| `COMPLETE` | Authenticated/pinned snapshot; all pages; exact count/page/root/terminal proof; scope and filters verified | May be compared within the exact declared source/scope/range |
| `PARTIAL` | Some pages/records observed but declared range/count/root/terminal proof is incomplete | Do not infer missing records |
| `UNKNOWN / NOT_PROVABLE` | Snapshot unavailable, cursor expired, permission denied, source unavailable, retention/query limitation, inconsistent watermark, or ambiguous read | Preserve uncertainty; quarantine if integrity conflict exists |
| `CONFLICT` | Duplicate identity, same ID/different content, cursor/snapshot substitution, scope mismatch, ordering/root mismatch or contradictory terminal proof | Quarantine and open integrity/security incident |

Cross-source reconciliation retains the already approved vocabulary:

- `CONFIRMED_MATCH` only when both source enumerations are COMPLETE for the same declared identity/scope/range and immutable references agree;
- `CONFIRMED_GAP` only when both relevant enumerations are COMPLETE for the same declared scope/range and one exact identity is absent;
- `CONFLICT` for immutable identity/content/scope/proof disagreement;
- `UNKNOWN / NOT_PROVABLE` for any incomplete or unprovable side.

The reconciler is observational only. It cannot acknowledge, mutate, repair, synthesize, delete, advance a checkpoint, replay, restore, release append or alter retention.

### 4.6 Retention boundary

“Complete” means complete only for the source's authenticated declared retained range and exact query filters. It does not imply all-time completeness, records retained outside policy, legal-hold coverage, or permission to export. Retention expiry and historical access restrictions must be surfaced explicitly and result in `UNKNOWN / NOT_PROVABLE` for comparisons that require the unavailable range.

D04/D05 lifecycle decisions and Owner-reserved retention/legal-hold/deletion/export permissions remain separate. No retention duration or historical export permission is selected here.

## 5. Proposed contract-level state model

The following states are intentionally source/boundary-specific; they must not be collapsed into one `DELIVERED` flag:

| Boundary | States |
|---|---|
| Foundation source record | `SOURCE_COMMITTED`, `SOURCE_NOT_COMMITTED`, `SOURCE_UNKNOWN` |
| Foundation-to-witness mapping | `NOT_REQUIRED_BY_POLICY`, `MAPPING_PENDING`, `MAPPING_PREPARED`, `MAPPING_COMMITTED`, `MAPPING_REJECTED`, `MAPPING_UNKNOWN`, `MAPPING_QUARANTINED` |
| Witness history | `RECEIPT_UNVERIFIED`, `RECEIPT_VERIFIED`, `HISTORY_COMPLETE`, `HISTORY_UNKNOWN`, `HISTORY_CONFLICT` |
| Recovery source | `RECOVERY_PENDING`, `RECOVERY_DURABLE_RECEIPT_VERIFIED`, `RECOVERY_UNKNOWN`, `RECOVERY_QUARANTINED` |
| Enumeration | `COMPLETE`, `PARTIAL`, `UNKNOWN/NOT_PROVABLE`, `CONFLICT` |

These are proposed conceptual states, not current runtime enums. D01 must map accepted states into incident, alert, escalation and operator procedures. A state transition is accepted only on evidence from the same boundary and stable identity.

## 6. Minimum conformance scenarios for future reference implementation

### GAP-06 mapping and witness

1. D05-included Foundation action maps to exactly one stable source identity and mapping schedule version.
2. Unlisted action, producer, outcome or scope is rejected as out-of-scope without witness side effects.
3. Same source ID/same immutable content retry resolves to the original mapping intent.
4. Same source ID/changed content is quarantined.
5. Foundation append commits and witness prepare response is lost; same intent read-back resolves the original state.
6. Witness finalize commits and response is lost; authenticated receipt is reread for the same intent.
7. Foundation append succeeds while witness is unavailable; the two states remain distinct and no false witnessed acknowledgement occurs.
8. Wrong Group/Company/Business scope, stream, epoch, schema version or policy schedule is rejected.
9. Foundation event with reason field containing disallowed/private content is not copied to witness; fingerprint policy is enforced.
10. Group Tool events continue to use their existing schema and stream; no Foundation record is coerced into that type.

### GAP-07 enumeration

1. Concurrent append after snapshot creation is excluded from the existing snapshot and included only in a later one.
2. An append with an older occurred-at timestamp after snapshot creation remains excluded.
3. Same cursor retried returns the same logical page under the same snapshot.
4. Snapshot/connection loss invalidates the session; a new snapshot cannot continue under the old ID.
5. Duplicate, missing, reordered, overlapping, altered or truncated pages fail completeness.
6. Empty result verifies only with an authenticated zero-count manifest and terminal proof.
7. Event IDs with equal timestamps remain uniquely and deterministically ordered.
8. Legacy blank or non-normalized timestamps are preserved and do not break cursor progression.
9. Cross-scope, cross-filter, cross-source or cross-snapshot cursor reuse is rejected.
10. Permission denial, retention expiry, source outage and incomplete page set produce UNKNOWN/PARTIAL, never COMPLETE.
11. Same event ID/different source fingerprint is CONFLICT.
12. Reconciliation never mutates either source or advances any checkpoint.

These are proposed tests, not existing test results. Existing reference conformance suites remain the baseline; do not duplicate prior tests without a new failure hypothesis.

## 7. Architecture/Security review checklist and unresolved decisions

| Review item | D02 proposal | Required disposition |
|---|---|---|
| Foundation witness stream | Dedicated source-specific namespace; no reuse of Group Tool stream | Architecture to accept/reject exact namespace and partitioning |
| Scope binding | Preserve opaque `scope_key`; no parser/inference | Security/Architecture to approve authoritative scope resolution |
| Immutable fingerprint | Versioned digest; exact preimage pending policy | D05/D04 approve field-level privacy and reason handling |
| D05 coverage | Exact producer/action schedule required | D05 to provide schedule; existing 11-port decision is not a Foundation taxonomy |
| Snapshot | Immutable pinned source view; SQLite read-transaction candidate | Architecture/Security to approve consistency and session-expiry semantics |
| Ordering | Bytewise event ID within snapshot; not chronological | Architecture to accept deterministic ordering contract |
| Manifest and cursor | Snapshot-bound counts/root/terminal proof; opaque stable cursor | Security to review authenticity, replay and cross-scope substitution |
| Trust bootstrap | Not selected | Security/Owner review under existing trust-root and key-custody gate |
| Receipt authenticity | Reuse History-Proof contract boundary only after its open questions are resolved | Architecture/Security to resolve manifest/receipt and key-lifecycle questions |
| Recovery metadata | Reuse independent Recovery-Source contract; no witness substitution | D01/D04/D05 review operations and records implications |
| Retention/export | No values or permissions selected | D04/D05 and reserved Owner process |
| Production topology/provider | Not selected | Owner-reserved decision |

## 8. Exit gates and non-authorization

Before a runtime proposal may be prepared:

- D05 must approve exact Foundation producer/action/policy coverage and metadata/fingerprint treatment.
- Architecture/Security must disposition §7, including trust bootstrap, scope binding, stream namespace, snapshot guarantee, receipt/manifest coverage and common-mode failure domains.
- D01 must define operational states, escalation, quarantine and same-identity resolution for the accepted source boundaries.
- D04/D05 must complete applicable provenance, minimization and lifecycle review.
- The concrete source adapter and conformance plan must identify exactly which retained ranges can be proven complete.

Before implementation/production acceptance, separate approved increments must provide durable adapter evidence, independent administration, authenticated read/write acknowledgements, restart/lost-response tests, complete-history proof, recovery-source verification, restore evidence and Owner-reserved approvals.

**Non-authorization:** This proposal does not create or modify runtime APIs, schemas, migrations, tables, event classes, source adapters, witness/recovery services, permissions, credentials, providers, keys, retention rules, legal holds, export rights, replay/restore authority, deployment or production activation. It does not close GAP-06, GAP-07, W1/#521, Phase 6/#455 or Group W7. TIA production integration remains after accepted W7.


## 9. Current-main source revalidation addendum — 2026-12-08

Revalidated against `main` at `2d406c78032d767da5d4e6457fb3d0b23a384996` after PRs #1073 and #1075:

- Foundation `AuditEvent` remains a distinct source model with its existing event ID, actor, action, resource, opaque `scope_key`, outcome, reason, occurrence time and correlation fields; no witness/stream/epoch/sequence fields were added.
- `RegistryRepository.list_audit_events` remains limited to correlation/resource filters. It has no event-ID/scope filter, limit, cursor, pinned snapshot, high-water mark, declared count or completeness assertion. In-memory ordering remains `occurred_at`; SQLite uses `occurred_at, rowid`; neither establishes a cross-store complete-history proof.
- Foundation `scope_key` remains a string at the repository boundary. The source contract does not infer Group/Company/Business hierarchy from it or authorize a parser/translator.
- Group Tool `PreparedGroupToolAuditEvent` and `AuditAppendWitnessStore` remain distinct; the current five-operation witness port does not provide authenticated committed-history enumeration for Foundation.
- PR #1073 fixes the specific Foundation scoped-denial append masking path by preserving the caller-facing denial and emitting only a payload-free best-effort diagnostic. The diagnostic explicitly does not guarantee alert delivery; this does not change the event model or solve GAP-06/GAP-07.
- PR #1075 hardens local SQLite backup restore only; it does not add a Foundation history snapshot/cursor or witness bridge.

**Revalidation disposition:** the proposal remains a valid source-specific design direction for continued contract drafting, but the review conditions remain open. No runtime API, schema, stream identifier, scope resolver, bridge, reconciler, provider, trust root, key custody, permission, retention rule, restore authority, deployment or production activation is approved.
