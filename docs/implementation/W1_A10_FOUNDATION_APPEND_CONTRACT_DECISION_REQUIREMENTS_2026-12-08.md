# W1 A10 — Foundation append contract decision requirements

**Date:** 2026-12-08  
**Status:** DECISION-REQUIREMENTS REGISTER / REVIEW INPUT ONLY / NOT ACCEPTANCE.  
**Scope:** Translate the existing D02 GAP-06/GAP-07 proposal and the bounded Foundation append/read-back source review into explicit decision questions and acceptance evidence. This document does not select an API, schema, adapter, topology, policy mapping or production provider.

## 1. Purpose and source hierarchy

This register is grounded in:

- `docs/architecture/W1_GAP06_GAP07_D02_SOURCE_SPECIFIC_CONTRACT_PROPOSAL_2026-12-07.md`, especially §§2–7;
- `docs/implementation/W1_A10_FOUNDATION_APPEND_ACKNOWLEDGEMENT_AND_READBACK_GAP_REVIEW_2026-12-08.md`;
- `docs/implementation/W1_A10_FOUNDATION_DENIAL_PRESERVATION_RECONCILIATION_2026-12-08.md`;
- `docs/implementation/W1_A10_FOUNDATION_DENIAL_PRESERVATION_TEST_CONTRACT_DRAFT_2026-12-08.md`;
- the inspected Foundation Protocol/reference adapters and TIA-specific relay sources/tests identified in the append/read-back review.

D02 is a proposal containing conceptual states and future conformance scenarios, not an accepted Foundation runtime contract. The A10 source reviews characterize existing code, not acceptance. Where the sources leave a choice unresolved, this register preserves it as a decision question.

## 2. Current facts that decisions must preserve

1. Foundation `RegistryRepository.append_audit(event) -> None` has no typed COMMITTED / REJECTED / UNKNOWN acknowledgement and no generic transaction-ownership result.
2. `AuditEvent` includes a caller-supplied `event_id`, but the generic Protocol does not establish stable identity derivation/reuse across retries, exact same-event lookup, or read-after-unknown guarantees.
3. The current `list_audit_events` filters by correlation ID, resource type and resource ID; it has no event-ID filter, pinned snapshot, stable pagination or completeness proof.
4. SQLite and in-memory adapters are reference implementations with different transaction/read characteristics. SQLite is not a production persistence selection.
5. Selected TIA relays implement producer-specific deterministic IDs, append-or-confirm and immutable-field comparison. This cannot be generalized to every Foundation producer.
6. D02's source, mapping, witness, recovery and enumeration states are separate conceptual boundaries. No state at one boundary proves another boundary.
7. An empty filtered read does not prove non-commit absent an accepted consistency/snapshot contract. Duplicate identity does not prove equal immutable content.
8. A10 denial preservation remains a separate caller-visible semantic requirement: evidence-write failure must not turn a denial/not-found into an allow or replace its intended result; the evidence-write outcome is separately observable under an accepted contract.
9. Routine authorized reads, research, analysis, coordination and Group-wide commercial knowledge sharing must not be blocked by audit-witness eligibility or completeness. Audit-witness eligibility/completeness is not access control.

## 3. Decision register

| ID | Decision domain | Required question / disposition | Decision authority indicated by existing sources | Evidence required before acceptance |
|---|---|---|---|---|
| FND-ACK-01 | Append outcome semantics | Define what evidence distinguishes definite pre-commit rejection, acknowledged commit, and commit/acknowledgement UNKNOWN. Do not assume exception == NOT_COMMITTED. | Foundation contract owner / Architecture; Security review for evidence trust | Accepted semantic contract; adapter conformance cases for each outcome |
| FND-ACK-02 | Transaction ownership | Define whether append owns a transaction, joins a caller-owned transaction, or leaves commit to a caller; define when an append can be called COMMITTED. | Foundation contract owner / Architecture | Transaction lifecycle and commit-boundary semantics for each supported adapter |
| FND-ACK-03 | Stable event identity | Define who creates the event ID, when it becomes immutable, how retries retain it, and how same-ID/different-content is classified. | Foundation contract owner / Architecture; producer-specific mapping by owning domain | Accepted identity and immutability rules; retry/conflict conformance cases |
| FND-ACK-04 | Same-event resolution | Define the exact lookup/read-back contract, exact immutable fields compared, scope binding, consistency guarantee, and meaning of positive, negative, duplicate or ambiguous results. | Foundation contract owner / Architecture; Security for authorization and integrity | Exact identity-resolution contract; tests for exact match, absence, conflict, duplicate and unavailable/incomplete read |
| FND-ACK-05 | Caller result preservation | Define how denial/not-found and other caller-visible results remain stable while append evidence has its own REJECTED/UNKNOWN result. Keep allowed-evaluation failures distinct from denial semantics. | Foundation contract owner / Architecture; D02 policy requirements | Conformance matrix preserving AccessDeniedError / RecordNotFoundError; no protected operation or false allow |
| FND-ACK-06 | Producer and policy coverage | Identify exact producer/call site, action, resource type, outcome variants, scope and evidence requirements; no universal Foundation event inclusion by default. | D05 for exact policy-class coverage; owning producer domains | Versioned producer/action schedule; unlisted events remain OUT-OF-SCOPE / UNCLASSIFIED |
| FND-ACK-07 | Scope authority | Preserve opaque `scope_key`; decide whether a trusted exact resolver is needed and how it binds to Group/Company/Business authority without parsing, inference, stale fallback or widening. | Architecture/Security; reserved authority where trust roots or material scope policy are implicated | Approved resolver contract and negative tests for wrong/missing/stale scope |
| FND-ACK-08 | Witness mapping and stream | Decide whether a dedicated Foundation-source witness stream is acceptable, its exact namespace/partition/epoch, and how it remains separate from Group Tool event schema/stream. | Architecture/Security; Owner-reserved where trust roots/topology are implicated | Accepted stream and namespace decision; source-specific mapping contract; no coercion to Group Tool event type |
| FND-ACK-09 | Privacy and fingerprint | Decide exact immutable fingerprint preimage and approved metadata; specifically decide whether `reason` is excluded or digest-bound, recognizing that digesting sensitive content may itself be sensitive metadata. Payloads/secrets remain excluded. | D05/D04; Security review | Approved field-level allowlist/prohibited-content matrix and versioned fingerprint definition |
| FND-ACK-10 | Receipt/history proof | Decide how authenticated receipts and complete committed-history proof are obtained without treating append, local hash, outbox delivery or Group Tool witness receipt as substitutes. | Architecture/Security | Resolved History-Proof questions; authenticated receipt verification and manifest-to-source coverage evidence |
| FND-ACK-11 | Recovery boundary | Define whether recovery-source retention is required for each producer/action and how recovery state is independently verified. | D01/D04/D05 per their respective scopes | Recovery-source contract and independently verified durable receipt; no inference from witness state |
| FND-ACK-12 | Enumeration and completeness | Define pinned snapshot, deterministic ordering, stable cursor, page counts, terminal proof, root, scope/filter binding and retention limitations. | Architecture/Security; D04/D05 lifecycle review | GAP-07 conformance evidence; PARTIAL/UNKNOWN/CONFLICT outcomes; empty result only complete with verified zero-count proof |
| FND-ACK-13 | Failure domains and trust | Resolve genesis/bootstrap, epoch, key lifecycle, independent administrators, common-mode dependencies and recovery/checkpoint authority. | Security/Architecture; Owner-reserved trust-root/key-custody/topology decisions | Threat model and independently administered failure-domain evidence |
| FND-ACK-14 | Operational handling | Map accepted source-specific states to incident, alert, escalation, quarantine and same-identity resolution. Do not claim external delivery or human acknowledgement without evidence. | D01 | Accepted operational state/response procedures and evidence at the relevant boundary |
| FND-ACK-15 | Retention/export | Define retained range and lifecycle boundaries without assuming that completeness grants all-time history, legal-hold coverage or export permission. | D04/D05 and reserved Owner process | Explicit retention/legal-hold/deletion/export decisions; scope-limited completeness claims |
| FND-ACK-16 | Production adapter/topology | Select production provider, topology and operational deployment only through the reserved decision process; SQLite remains reference-only. | Owner-reserved | Explicit approved production decision and later independent runtime evidence |

## 4. Required semantic invariants

The following invariants are already present in the D02 proposal and must not be weakened by implementation convenience:

- Timeout, lost response, unavailable read-back, incomplete history or unresolved commit remains UNKNOWN.
- Retries retain the same source identity, mapping intent and exact immutable fingerprint.
- Same identity with changed immutable content is CONFLICT / QUARANTINE, not a reason to mint a new identity.
- No blind retry, false source acknowledgement or append-gate release follows UNKNOWN.
- A positive resolution requires an exact immutable match and the required authenticated evidence for that boundary.
- An empty or incomplete filtered read is not proof of non-commit.
- Foundation append, witness mapping, witness history, recovery-source retention and enumeration are distinct states and are not collapsed into one DELIVERED flag.
- Authorization is independently revalidated at each relevant Foundation, witness and recovery boundary; permissions do not transitively cross stores.
- Reconciliation remains observational; it does not mutate sources, repair records, advance checkpoints, replay, restore or alter retention.
- Routine authorized internal business activity is not blocked by whether a record is eligible for witnessing or whether an audit-history enumeration is complete.

## 5. Required future conformance coverage — not current test claims

Once the applicable contracts are accepted, the conformance plan should include, as relevant to each approved adapter and producer:

1. Definite append rejection before persistence.
2. Successful append under repository-owned and caller-owned transaction boundaries.
3. Commit followed by lost response.
4. Read-back unavailable, incomplete, ambiguous, empty, exact-match and conflicting-content outcomes.
5. Duplicate event ID with same content versus changed content.
6. Stable identity retained across retry, restart and adapter reopen.
7. Caller-owned transaction rollback and commit boundary behavior.
8. Exact-scope authorization revalidation on resolution/read operations.
9. Preservation of original denial/not-found result while evidence append fails or is UNKNOWN.
10. No protected operation, false allow, blind replay, new identity or false source acknowledgement.
11. Producer/action allowlist and prohibited-content/fingerprint conformance.
12. Snapshot pinning, page continuity, declared count/root/terminal proof and UNKNOWN/PARTIAL behavior for GAP-07.

These are proposed acceptance scenarios. They are not evidence that tests currently exist or pass. Existing TIA relay tests must be reused only where the same producer contract and failure hypothesis apply; avoid duplicating tests without a new failure hypothesis.

## 6. Sequencing and exit criteria

Do not proceed to API/schema/runtime design merely because this register exists.

1. D05 resolves exact Foundation producer/action/policy coverage and metadata/fingerprint treatment.
2. Architecture/Security dispositions the GAP-06/GAP-07 decisions, including source identity, append acknowledgement, transaction ownership, same-event resolution, scope binding, stream namespace, snapshot semantics, receipt/history proof and failure-domain independence.
3. D01 defines operational states, escalation, quarantine and same-identity resolution for accepted source boundaries.
4. D04/D05 complete applicable provenance, minimization, lifecycle and retention/export review.
5. The concrete adapter and conformance plan identify exactly which source ranges and failure outcomes can be proven.
6. Any production provider/topology, trust-root/key custody, legal retention/export, deployment or other reserved decision remains with the Owner.
7. Only after applicable contracts/decisions are accepted may a separately authorized implementation proposal be prepared. This document does not grant that authorization.

## 7. Non-authorization and current status

- This is a documentation-only decision-requirements register.
- No API, schema, migration, event identity rule, permission, provider, credential, key, retention, notification, export, replay, restore, deployment or production behavior is changed or approved.
- No test was run and no test pass is claimed.
- No new queue, parallel incident path, second effect journal or low-level inbox substitute is proposed.
- No independent reviewer appointment is made a prerequisite; Owner-led internal verification remains the project baseline.
- W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED. The three mandatory production gates remain NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft and unmerged.

**Disposition:** DECISION QUESTIONS AND REQUIRED EVIDENCE ARE NOW EXPLICITLY REGISTERED. NO DECISION IS DEEMED ACCEPTED BY THIS DOCUMENT. FOUNDATION APPEND ACKNOWLEDGEMENT, SAME-EVENT RESOLUTION, GAP-06 MAPPING AND GAP-07 COMPLETE ENUMERATION REMAIN OPEN UNTIL THEIR RESPECTIVE AUTHORITIES ACCEPT THE CONTRACTS.
