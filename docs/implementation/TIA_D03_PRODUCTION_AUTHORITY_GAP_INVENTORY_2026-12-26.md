# D03 Production Authority Gap Inventory — 2026-12-26

**Status:** Documentation-only current-main inventory; no production authority or provider activation.
**Baseline:** `main` after PR #2167 merge `3afd87b3d1bb2c58079fbd76891aa2bed7425731`.
**Purpose:** Identify whether existing AI Group / Foundation services can truthfully supply the trusted decisions required by D03 before implementing adapters.

## Executive finding

The D03 contracts and fail-closed service composition exist. The current repository search found no concrete production implementation of either `SourcePolicyVerifier` or `ModelProcessingSourceAuthorizer`. Concrete test doubles exist in tests only. No Group-wide service was identified that can be reused as an authoritative substitute without adding legal/source-policy semantics it does not own.

Therefore no safe production adapter can be composed from the currently evidenced services alone. Keep D03 manual-only and the PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

## Current capability inventory

| Concern | Current source of truth / implementation | What it proves | What it does not prove / gap |
|---|---|---|---|
| D03 source identity and policy references | D03 `ResearchSource`, source lifecycle and versioned repository | Exact source ID/version, locator, permitted-use basis, policy-reference fields, Foundation scope, independent review and Owner approval lifecycle | A policy-reference string or source approval is not a verified legal/technical policy assessment |
| Retrieval policy verification | D03 `SourcePolicyVerifier` protocol and `SourcePolicyVerificationReceipt`; service calls injected verifier and validates exact source/version/scope/purpose, four policy outcomes, evidence refs and expiry | Typed, exact, fresh receipt contract; missing/mismatched/stale/non-VERIFIED receipt fails closed | No concrete production verifier was found; test fakes are synthetic and cannot be promoted as authority |
| Retrieval grant lifecycle | D03 service and repository | Versioned source-specific grant, exact scope/source binding, explicit create/read/revoke permissions, grant expiry/revocation and audit | Grant lifecycle cannot authorize automated retrieval without a trusted current policy receipt; current effective posture remains manual-only |
| Model-processing transfer | D03 `ModelProcessingSourceAuthorizer` protocol, `ModelProcessingSourceAuthorization`, service composition | Dedicated transfer permission, exact current approved source, active project, exact verified evidence IDs/versions/hashes, purpose/destination, fresh policy receipt, typed ALLOW/DENY and immutable attestation | No concrete production authorizer was found; no independent transfer-policy authority or production adapter is established |
| Foundation identity and authorization | Foundation trusted request context and scoped authorization ports | Authenticated principal and exact Group/Company/Business permission checks when correctly composed | Does not determine source terms, licenses, robots policy, privacy/legal basis or consent to send data to an external model |
| Evidence metadata/integrity | Foundation Evidence Registry and `EvidenceContentStore` | Resource-scoped metadata, uploader identity, size and SHA-256 integrity checks against configured content store | Integrity is not truth, legal permission or source ownership; in-memory store is test-only and filesystem adapter lacks encryption-at-rest/retention guarantees |
| D03 evidence read-back | D03 application-service byte reader contract and TIA read-back adapter | Exact byte read-back can bind evidence ID/version/hash/source/project/scope and return a receipt | A production storage provider, key custody, immutability, retention, malware controls and independent failure-domain evidence remain unaccepted |
| Audit and attestation | D03 research audit sink and immutable model-processing transfer attestation | Records the typed decision/actor/correlation snapshot through the configured repository/audit boundary | Does not establish that the injected policy/transfer decision was independently authoritative, nor production audit durability by itself |

## Required trust boundaries before implementation

### A. SourcePolicyVerifier

A future implementation must obtain its inputs from authoritative, independently controlled sources—not caller-supplied status flags or bare evidence references—and must:

1. Resolve the exact current D03 source record and version, exact locator, scope, retrieval mode, permitted-use basis and intended purpose.
2. Resolve current terms, license, access/robots policy and the actual evidence bytes/records supporting each outcome.
3. Distinguish VERIFIED, UNKNOWN and REJECTED independently for each policy; absence, ambiguity, inaccessible evidence or unsupported jurisdiction must not become VERIFIED.
4. Record verifier identity, evidence references, verification timestamp, bounded expiry, policy/document version and source snapshot.
5. Recheck freshness/revocation at point of use; a previously issued receipt must not survive a changed source version, changed policy document or revocation.
6. Preserve D05/qualified human review for legal interpretation. A technical adapter must not claim to be legal counsel or infer legal permission from robots/accessibility.
7. Emit an auditable decision through the existing approved D03/Group audit boundary without copying raw source content into audit events.

### B. ModelProcessingSourceAuthorizer

A future implementation must independently:

1. Authenticate the trusted caller and validate the dedicated, narrowly scoped transfer permission.
2. Re-read exact current D03 source, project and evidence records; verify evidence ownership/linkage and byte-level hashes at point of use.
3. Obtain a fresh source-policy receipt specifically for `model_processing`, not reuse a retrieval-purpose receipt.
4. Evaluate data classification, confidentiality, personal/sensitive data restrictions, purpose limitation, destination/provider class, retention/training terms, jurisdiction and cross-border restrictions using authoritative Group policy.
5. Return a typed DENY for missing, conflicting, expired, revoked or unsupported policy; never default to ALLOW.
6. Bind the authorization to exact source/project/evidence IDs, versions, hashes, Foundation scope, purpose, destination, correlation ID and short validity.
7. Revalidate immediately before transfer and ensure the transfer executor consumes the exact authorization/attestation, not a caller-constructed equivalent.
8. Record a payload-minimized decision audit and immutable attestation. Provider activation and data transfer remain separate Owner gates.

## Reuse assessment

- **Foundation identity/permission service:** reusable only for authenticated principal and exact-scope permission. It is not a source-policy or data-transfer policy engine.
- **D03 source registry/repository:** canonical source metadata and lifecycle authority. It is an input to verification, not itself proof that the referenced policies are current or lawful.
- **Foundation Evidence Registry:** reusable for evidence identity/integrity if a production-grade content store and exact authorized read path are accepted. It does not decide truth, copyright/license, privacy or model-transfer permission.
- **Group D05 / Legal & Governance:** required authority for legal interpretation and policy ownership. No code-level verifier integration was found in this inventory; an explicit approved decision/service contract is needed before adapter implementation.
- **TIA MVP classification policy:** already Owner-approved in `DEC-TIA-MVP-OPERATING-001`; the bounded WP-2/WP-3 application is recorded in `DEC-TIA-WP2-WP3-CLASSIFICATION-001`. Do not invent a second taxonomy or reinterpret the approved source-based rules. The remaining gap is trusted runtime enforcement and binding the exact classified payload/derived context to transfer authorization.
- **Current D03 transfer-authorizer interface:** it binds source/project/evidence IDs, versions, hashes and destination, but has no explicit payload manifest or classification input. It therefore cannot, by itself, prove that an entire prompt containing derived TIA commercial context is PUBLIC merely because its source evidence is public. A caller-supplied classification would not close this gap.
- **Audit:** reuse the existing approved Group/D03 audit boundary; do not introduce a parallel TIA audit ledger.

## Consolidated acceptance matrix

| Gate | Minimum proof | Current disposition |
|---|---|---|
| Exact D03 source and project read | Current record/version/scope and source-project linkage | Contract and service path exist; production persistence/authority gate remains |
| Source policy receipt | Four independently evidenced policy outcomes; exact source/version/purpose; fresh and revocable | Contract exists; production verifier absent |
| Evidence bytes | Authorized read-back with exact ID/version/hash and storage guarantees | Synthetic/reference path exists; production storage guarantees absent |
| Data classification | Apply Owner-approved DEC-TIA-MVP-OPERATING-001 source-based rules; restrictive merge across source, prompt, task and derived commercial context; trusted enforcement at service boundary | Policy semantics exist and WP-2/WP-3 application is recorded in DEC-TIA-WP2-WP3-CLASSIFICATION-001; current D03 authorizer port does not accept a classification or payload-manifest input, so production enforcement is not established |
| Model transfer authorization | Typed exact-snapshot ALLOW/DENY; current policy; destination-specific permission | Contract/service path exists; production authorizer absent |
| Transfer executor binding | Same authorization/attestation consumed immediately before outbound bytes | Composition groundwork exists; end-to-end production transfer intentionally absent |
| Audit/revocation | Durable decision record, correlation, expiry/revocation and denial evidence | Reference contracts exist; production gate not accepted |
| Provider lane | Owner-approved provider, credentials, data class, destination and spend limits | Not authorized; no live Gemini invocation |

## Recommended next execution

1. Preserve the existing Owner-approved TIA source-based classification semantics. Identify the authoritative trusted runtime enforcement boundary that can classify source, prompt, task and derived context, and the Group-owned external-destination policy; D05 remains the owner for legal/source-policy interpretation. If no enforcement service exists, raise a bounded Group capability/governance gap rather than inventing policy.
2. Define the source-policy verifier adapter contract against the exact D03 source/evidence records and approved D05 evidence semantics.
3. Define the model-processing transfer authorizer contract against Group classification, destination policy, Foundation identity/permission and D03 point-of-use evidence read-back.
4. Build a single synthetic acceptance matrix covering stale/revoked source, each policy UNKNOWN/REJECTED, changed evidence bytes/hash/version, changed project/scope, mismatched destination, expired authorization, caller-supplied PUBLIC, mixed/public-source plus confidential-derived prompt, restrictive source/prompt/task merge, and transfer-after-revocation.
5. Keep live retrieval, external byte transfer, Gemini invocation, credentials, paid use, deployment and production activation disabled until all applicable gates and separate Owner approval are recorded.

## Explicit non-authorization

This inventory is not a legal determination, policy approval, provider approval, data-transfer consent, permission grant, schema/migration authorization, deployment authorization or production acceptance. It changes no runtime behavior and introduces no new authority.
