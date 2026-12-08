# W1 GAP-06 / GAP-07 — Internal Architecture & Security Review Disposition

**Date:** 2026-12-07  
**Reviewed proposal:** `W1_GAP06_GAP07_D02_SOURCE_SPECIFIC_CONTRACT_PROPOSAL_2026-12-07.md` v0.1  
**Authority:** Owner-confirmed interim decision-surrogate delegation; DEC-W1-001; DEC-GROUP-003  
**Status:** BOUNDED INTERNAL DESIGN REVIEW — ACCEPTED WITH CONDITIONS; NOT API APPROVAL, IMPLEMENTATION ACCEPTANCE OR PRODUCTION AUTHORIZATION

## 1. Decision summary

The internal Architecture and Security functions complete this bounded review of D02's source-specific GAP-06/GAP-07 proposal.

**Disposition: ACCEPT WITH CONDITIONS for continued contract drafting.** The design direction is approved as the working baseline for the next documentation increment. The exact runtime API, schema, stream identifier format, cryptographic trust bootstrap, source mapping schedule and provider topology remain unapproved.

The review is internal and Owner-led. Under DEC-GROUP-003, an external independent assessor is not an internal delivery prerequisite; no independent certification is claimed.

## 2. Architecture disposition

### A-01 — Separate source models

**APPROVED.** Foundation `AuditEvent`, Group Tool `PreparedGroupToolAuditEvent`, TIA source outboxes, and Secret `SecretAccessAuditEvent` remain distinct source/evidence models. No implicit conversion, shared sequence, identity equivalence or witness coverage is allowed.

**Reason:** Their current fields, persistence owners, transaction boundaries and recovery paths differ. The Group Tool recovery factory accepts Group Tool-shaped events only.

### A-02 — Foundation witness mapping is source-specific

**APPROVED WITH CONDITIONS.** A future Foundation mapping must be a separately versioned source mapping and must not fabricate a `PreparedGroupToolAuditEvent`. Eligibility is determined by an exact D05-approved producer/action/scope schedule. D05-W1-SOURCE-PORT-002 does not constitute a Foundation-wide event catalogue.

**Condition:** D05 must explicitly approve each Foundation producer/action/control objective and the permitted fingerprint preimage before any event is marked witness-required.

### A-03 — Stream namespace

**APPROVED AS A DESIGN REQUIREMENT; CONCRETE FORMAT DEFERRED.** Any future Foundation witness stream must be distinct from `group-tool-audit/global-v1` and bind source-system identity, exact governed scope, and epoch. It must not reuse Group Tool sequence or head state.

**Deferred:** The exact partition key and serialized stream-ID format are a material architecture choice and require Owner approval if they change system scope or trust boundaries. The current Foundation event's opaque `scope_key` must not be parsed or translated without an authoritative scope resolver. If the resolver cannot prove the exact requested Group/Company/Business scope, access fails closed.

### A-04 — Source identity

**APPROVED.** Preserve the existing Foundation `event_id` as the source record identity. Pair it with a stable source-system identifier. A mapping intent/receipt is a linked evidence identity, not a replacement event identity. Same identity with different immutable content is CONFLICT / QUARANTINE.

### A-05 — Snapshot and enumeration

**APPROVED WITH CONDITIONS.** GAP-07 requires a pinned immutable source snapshot, deterministic unique ordering, stable snapshot-bound cursors, declared counts, page continuity, terminal proof and an ordered integrity root. A timestamp/rowid cursor, caller wall clock, maximum event ID or end-of-list alone is not a completeness proof.

The SQLite read-transaction approach and bytewise event-ID ordering are acceptable only as a reference-adapter design candidate. Connection loss invalidates the snapshot; the old snapshot ID cannot resume against a new read view. This is not a production persistence selection.

### A-06 — Cross-source reconciliation

**APPROVED.** Reconciliation is read-only and source-specific. `CONFIRMED_GAP` requires both relevant enumerations to be COMPLETE for the same declared scope/range. Partial, expired, unavailable or unprovable history remains UNKNOWN / NOT_PROVABLE. No acknowledgement, mutation, repair, synthetic evidence, checkpoint advancement, replay, restore or append release is permitted.

## 3. Security disposition

### S-01 — Authorization at every boundary

**APPROVED.** Revalidate the exact principal, action, purpose and scope at Foundation enumeration, witness access, recovery-source access and checkpoint access. Authorization does not transitively transfer between stores. Revalidate on each page request and on read-after-unknown.

### S-02 — Cursor and snapshot binding

**APPROVED.** Snapshot IDs and cursors must be opaque, tamper-evident, caller/scope-bound, source-bound and immutable for their lifetime. Cross-source, cross-scope, cross-filter, cross-snapshot or cross-caller reuse is rejected. A cursor retry under the same snapshot must return the same logical page or a verifiable equivalent.

### S-03 — Unknown outcomes and conflict handling

**APPROVED.** Timeout, lost response, unavailable read-back, cursor expiry or incomplete enumeration is UNKNOWN/PARTIAL, never inferred success or confirmed absence. Same-identity resolution only; no new identity and no blind retry. Identity/content/scope/root/receipt conflict is quarantined and treated as an integrity/security incident.

### S-04 — Data minimization and fingerprint

**APPROVED AS A HOLD.** Do not include raw `reason`, raw payload, credentials, secrets or confidential content in a witness envelope. Do not calculate or export a digest over `reason` until D05/D04 explicitly approve the exact preimage and its privacy treatment. A fingerprint that excludes `reason` cannot claim to prove that the `reason` field remained unchanged. Therefore the bridge cannot claim full immutable-source equivalence until the preimage decision is resolved.

### S-05 — Cryptographic and trust boundary

**APPROVED AS A REQUIREMENT; NOT SELECTED FOR PRODUCTION.** Reuse the existing History-Proof contract's reference profile only within its documented reference-conformance boundary. Do not introduce algorithm negotiation or treat a typed receipt as authenticated. Trust bootstrap, historical verification after key revocation, key custody, signer/verifier separation and independent checkpoint administration remain open. No production trust root, key, KMS/HSM or provider is selected.

### S-06 — Common-mode failure domains

**APPROVED AS A REQUIRED REVIEW ARTIFACT.** Before a production design, enumerate shared administrators, identity plane, provider/region, backup/restore plane, network, credentials and recovery authority across Foundation, witness, recovery source and checkpoint. “Separate service” or “separate database” alone is insufficient. No actual topology is selected here.

## 4. Conditions and owners

| Condition | Accountable function | Required evidence |
|---|---|---|
| Exact Foundation producer/action/policy schedule | D05 | Versioned schedule with call sites, outcomes, scope and witness/recovery obligations |
| Immutable fingerprint preimage and `reason` treatment | D05, with D04 consultation | Approved field-level minimization decision |
| Authoritative mapping from opaque `scope_key` to requested scope | D02, Security review; Owner if scope boundary changes | Resolver contract and positive/negative scope-isolation evidence |
| Exact Foundation stream namespace/partition and epoch transition | D02 + Architecture/Security; Owner for material scope/trust change | Versioned source-specific design and threat model |
| Snapshot and cursor proof semantics | D02 + Architecture/Security | Source adapter contract and adversarial pagination test plan |
| Trust bootstrap, key lifecycle and independent checkpoint authority | Security + Owner-reserved process | Trust model, historical verification policy and common-mode analysis |
| Operational UNKNOWN/quarantine/incident workflow | D01 | Draft runbook tied to accepted source contracts |
| Records provenance/minimization/lifecycle | D04 + D05 | Source-specific records review; no inferred retention values |

## 5. Required test hypotheses before any implementation proposal

The D02 proposal's §6 test scenarios are accepted as the minimum new-hypothesis set, with these review emphases:

- same Foundation event ID with changed `reason` must not be reported as exact match while the fingerprint preimage remains unresolved;
- same snapshot ID after connection loss must be rejected, not silently rebound;
- concurrent append with an older `occurred_at` must not alter an issued snapshot;
- cross-scope/cross-source cursor and stream substitution must fail closed;
- valid Foundation append with unavailable witness must preserve separate state and must not report “witnessed”;
- valid receipt with incomplete history manifest, or complete manifest with missing recovery metadata, must not be reported as end-to-end recoverable.

These are required future tests, not existing test results.

## 6. Exit and non-authorization

This review allows D02 to refine the documentation contracts and prepare a bounded source-specific implementation proposal only after the D05/D04 conditions above are resolved.

It does **not** approve a runtime API, schema, migration, stream ID implementation, bridge, reconciler, permission, provider, database, signer/verifier, trust root, key custody, retention/export rule, replay/restore, deployment, production activation or phase acceptance.

- GAP-06 remains OPEN pending exact D05 schedule, fingerprint decision, source-scope resolver and approved technical contract.
- GAP-07 remains OPEN pending source adapter contract and complete-enumeration evidence.
- W1/#521 remains OPEN / BLOCKING W2.
- W0 remains ACTIVE / NOT CLOSED; W2–W7 remain unaccepted.
- TIA production integration remains after accepted W7; the three mandatory production gates remain NOT PROVEN.


## 7. Current-main revalidation note — 2026-12-08

The review was performed against proposal v0.1 and remains an Owner-led internal Architecture/Security disposition. Revalidation at main `2d406c78032d767da5d4e6457fb3d0b23a384996` confirms the Foundation AuditEvent and Group Tool witness source models remain separate and the Foundation history API still lacks snapshot-pinned complete enumeration. PR #1073's denial-preservation correction and PR #1075's local backup restore correction do not resolve the GAP-06/GAP-07 conditions in §§4–5.

DEC-GROUP-003 means an external independent assessor is not an internal delivery prerequisite for this private project. This review does not claim independent certification or replace any later AD-040 assurance scope. The disposition remains **ACCEPT WITH CONDITIONS for continued contract drafting only**; GAP-06/GAP-07 and W1 remain OPEN, with no runtime or production authorization.
