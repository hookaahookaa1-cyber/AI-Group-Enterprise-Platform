# W1 1B — Audit Witness History-Proof Contract First-Pass Review

**Status:** Assistant first-pass architecture/security review; not independent security approval  
**Review date:** 2026-12-03  
**Revalidation snapshot:** `main` at `79bd9e829151b945612dc07eb80aa3466ecc3d0a`  
**Reviewed proposal:** `docs/architecture/AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`  
**Related contracts:** Production Independent Audit-Witness Adapter Contract; Independent Audit Recovery-Source Contract; Audit Anchor Operations, Monitoring & Recovery Contract  
**Decision boundary:** Review only. No runtime API, cryptographic algorithm, trust root, key custody product, provider, or production service is selected or authorized.

## 1. Overall assessment

The proposal correctly identifies a real gap in the current five-operation `AuditAppendWitnessStore` reference port: point reads and unresolved-intent listing do not prove complete committed-history enumeration, cryptographic receipt authenticity, or independently retained anti-rollback state.

The proposal is directionally suitable for Architecture/Security review and correctly keeps the proposed extension separate from the current append port. It also correctly distinguishes witness ordering/authenticity evidence from the recovery source's retained event metadata.

The proposal should remain a review draft. The following design points should be made explicit before any API shape or runtime implementation is approved.

## 2. Findings and design questions

### 2.1 Manifest snapshot consistency under concurrent appends

The manifest binds a declared range and high-water mark, and pages are manifest-bound. The proposal should explicitly state that a manifest is an immutable snapshot of one exact committed-history view at a defined high-water mark. Later appends must not change the page set or cursor interpretation for that manifest.

**Review question:** What consistency guarantee prevents a page request from returning a mixture of records from before and after a manifest was issued? Define whether manifest creation is linearized at a committed head and how the backend proves that the declared range remains stable.

### 2.2 Genesis and checkpoint trust bootstrap

The proposal permits a full-history claim from an approved genesis point or a previously verified checkpoint. It also requires a trusted checkpoint in an independent trust/rollback domain.

**Review question:** Who provisions the initial genesis identity and trust anchor, how is it independently authenticated, and how is the first checkpoint accepted without circularly trusting the same witness being evaluated? Define the trust bootstrap and replacement/recovery procedure.

### 2.3 Checkpoint namespace and epoch binding

The proposed `read_trusted_checkpoint(stream_id)` and `advance_trusted_checkpoint(expected, candidate)` operations should make the checkpoint key explicit. The checkpoint identity should bind Group, stream, epoch, and any applicable Company/Business scope; otherwise a checkpoint may be accidentally reused across streams or epochs.

**Review question:** Is the checkpoint monotonic per (Group, stream, epoch), or does it also maintain a stream-level epoch high-water record? Specify both sequence monotonicity within an epoch and epoch monotonicity across transitions.

### 2.4 Historical verification after key revocation or rotation

The proposal requires key revocation and says the trust policy must define historical verification policy. That is essential because an emergency revocation may mean “reject all current use” but need not automatically erase the ability to verify a receipt that was validly signed before compromise was known.

**Review question:** Define the distinction between current authorization to accept new receipts and historical evidence verification. What evidence establishes signing-key status at receipt time (trusted time, key-state history, revocation effective time, transparency/audit record), and what happens when compromise time is unknown? This decision must be Security-owned.

### 2.5 Canonical bytes and domain separation

The proposal requires canonical manifest and receipt bytes, algorithm identifiers, and signatures. It should explicitly require domain separation between manifest, page, receipt, checkpoint, and epoch-transition signatures, and versioned canonicalization rules that prevent cross-type substitution.

**Review question:** What signed context/type prefix and protocol version are included in each signature input? Do not select the algorithm in this review; require an approved profile and test vectors.

### 2.6 Pagination completion and proof of non-omission

The proposal appropriately rejects “end-of-file” as proof of completeness and requires contiguous, non-overlapping ranges plus declared counts and ordered-history root. It should state that cursors are opaque and stable for the lifetime of a manifest, and that retrying the same cursor yields the same logical page or a verifiable equivalent.

**Review question:** How are page boundaries, empty ranges, terminal markers, cursor expiry, and server-side retention gaps represented? A page response must not be able to redefine the manifest range or silently shorten the result.

### 2.7 Receipt and history-manifest relationship

A final receipt authenticates one committed intent; a history manifest authenticates a range/high-water snapshot. They are complementary and neither substitutes for the other.

**Review question:** Does each committed-history entry carry a receipt digest/reference that is included in the authenticated manifest root, and does the verifier validate each receipt or an explicitly approved aggregate proof? State the minimum evidence needed to prove that the manifest covers exactly the committed receipts.

### 2.8 Independent checkpoint write unknown outcomes

The proposal correctly requires compare-and-set and reread of the same candidate after an unknown outcome.

**Review question:** Define a stable candidate/checkpoint ID and exact-content fingerprint. A retry with the same ID and same candidate must return the original result; same ID with changed content must conflict. Specify recovery when the checkpoint service is unavailable after a possible commit.

### 2.9 Trust-domain independence and shared-provider risk

The proposal requires independent authority and acknowledges a separate checkpoint authority may be necessary if the witness cannot prove its own anti-rollback history. The recovery-source contract separately warns about common-mode failure domains and administrators.

**Review question:** Require an explicit threat model for common provider, region, organization, identity plane, backup plane, and privileged administrator dependencies across witness, recovery source, and checkpoint authority. “Separate service” or “separate database” alone is insufficient.

### 2.10 Privacy and retention of history proofs

The proposal limits records to payload-free metadata and digests, but actor/principal references and scope identifiers can still be sensitive operational metadata.

**Review question:** Bind proof export to exact scope and least-privilege access; define retention, export, deletion/legal-hold and access logging for manifests/pages/checkpoint evidence, consistent with the recovery-source policy. Avoid placing unnecessary principal details in public or broadly accessible proofs.

## 3. Recommended contract refinements before approval

1. Add an explicit immutable manifest snapshot/linearization guarantee and stable pagination semantics.
2. Define checkpoint key namespace and the separate epoch high-water transition model.
3. Define genesis/trust bootstrap and recovery of the initial independent trust anchor.
4. Separate historical receipt verification from authorization to accept new receipts after key revocation.
5. Require signature domain separation and versioned canonical test vectors, without naming an algorithm yet.
6. Bind committed-history entries/receipt references to the authenticated manifest root and define exact receipt coverage.
7. Give checkpoint candidates stable IDs and exact-content fingerprints for unknown-outcome reconciliation.
8. Add a common-mode failure-domain threat-model checklist for witness, recovery source and checkpoint authority.
9. Define access, retention, export and legal-hold rules for proof artifacts.

## 4. Conformance test additions

In addition to the proposal's current test list, Architecture/Security should consider:
- concurrent append while a manifest is paginated; every page remains from the same immutable snapshot;
- same cursor retried after restart returns the same logical page and terminal condition;
- manifest issued at a declared head while a later append occurs; the later event is excluded from that manifest and included only in a newer manifest;
- cross-stream, cross-Group, cross-epoch and cross-scope checkpoint substitution;
- checkpoint same ID/same content retry and same ID/changed content conflict;
- genesis trust bootstrap, lost trust-root configuration and independently reviewed trust-root replacement;
- valid historical receipt after normal key rotation; emergency revocation with known and unknown compromise time;
- cross-type signature substitution between receipt, page, manifest and epoch-transition records;
- manifest root whose record count matches but whose receipt references omit or duplicate a committed receipt;
- witness/recovery/checkpoint services sharing a simulated identity or backup administrator, demonstrating the common-mode risk is detected.

These are proposed scenarios, not existing test results.

## 5. Relationship to current contracts

- The Production Independent Audit-Witness Adapter Contract remains the governing five-operation append/recovery boundary and explicitly says it cannot prove complete committed history or cryptographic receipt authenticity.
- The Independent Audit Recovery-Source Contract remains responsible for complete permitted payload-free event metadata and independently verifiable recovery packages.
- The Audit Anchor Operations, Monitoring & Recovery Contract describes required operational signals and anti-rollback/recovery procedures, but does not establish a production provider or runtime service.
- This proposal should extend those contracts only after Architecture/Security approves the versioned semantics. Do not introduce runtime APIs or select a crypto/provider design as part of this review.

## 6. Disposition

**Recommendation:** Keep the proposal in draft and route the listed questions to Architecture/Security review. It is a useful contract proposal, but the unresolved trust-bootstrap, snapshot-consistency, checkpoint namespace, historical key-revocation, and common-mode failure-domain decisions are material and should be settled before interface/API approval.

No runtime implementation, production signer/verifier, trust root, KMS/HSM, witness, recovery source, database (including Supabase), or monitoring provider is selected or authorized. W1 1B and W1 Phase 6 remain open; issue #521 remains open.


## 7. Current-main contract revalidation — 2026-12-03

Re-read the proposed History-Proof contract and the governing witness, recovery-source and anchor contracts against the current implementation and test boundaries:

- `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md` remains **Proposed** and deliberately separate from the existing five-operation `AuditAppendWitnessStore` port. It defines a logical complete-history proof boundary but does not authorize an API or runtime implementation.
- `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md` remains a provider-neutral engineering contract. `InMemoryAuditAppendWitnessStore` is explicitly a conformance test double with no durability or anti-rollback claim; no production witness adapter or independent administrative domain is established by the current source.
- `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md` remains a separate recovery-evidence boundary under Issue #455/Phase 6 governance. Witness history and recovery-source event metadata are complementary; neither substitutes for the other.
- `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md` remains Proposed. The current `AuditChainAnchorCoordinator` consumes an `AuditAnchorStore` port; tests use an in-memory anchor store and do not establish a production checkpoint authority.
- Existing witness and anchor tests cover strong reference-protocol cases—unknown prepare/finalize responses, same-intent retries, concurrent writers, stale heads, local-chain corruption, stale backup rollback and unknown anchor-write response—but these tests do not prove authenticated history manifests, signed receipts, independent trust bootstrap or production anti-rollback durability.
- The W1 matrix already records GAP-06 through GAP-10 design reviews. This first-pass contract review adds no new GAP namespace and does not change their disposition.

**Disposition:** retain the proposed extension as a design draft. The first-pass questions in §§2–4 remain Architecture/Security decisions. No provider, algorithm, trust root, checkpoint namespace implementation, KMS/HSM, key custody, production witness, recovery-source adapter, schema or runtime API is selected or authorized. W1 1B and Issue #521 remain open.
