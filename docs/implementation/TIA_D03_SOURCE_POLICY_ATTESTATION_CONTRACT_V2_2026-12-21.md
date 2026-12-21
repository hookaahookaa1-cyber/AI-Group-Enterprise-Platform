# TIA / D03 Source Policy Attestation Contract v2

**Status:** Implemented as a domain/service contract; production verifier implementation and activation remain gated.  
**Authority:** TIA-DEC-2026-12-20-04, within delegated D03 operational scope.  
**Scope:** D03 source creation and source-specific automated retrieval grants consumed by TIA.

## Why v2

A boolean `verify_source_policy(...)` result did not carry enough typed information to prove which exact source version, scope, purpose, policy references and evidence were checked. A policy reference is not itself proof. D03 must not accept caller-supplied `VERIFIED` enum values as a substitute for a trusted verification result.

## Contract

`SourcePolicyVerifier` is an injected D03 port. It must return an immutable `SourcePolicyVerificationReceipt`, not a boolean. The receipt binds:
- D03 source ID and exact source version;
- exact Foundation Group / Company / Business scope;
- exact source locator, retrieval mode and permitted-use basis;
- exact intended purpose;
- terms, license, access-policy and robots-policy references;
- a separate outcome for each policy, plus a distinct evidence reference for each VERIFIED outcome;
- verifier identity, immutable verification reference, verification time and expiry.

D03 validates the receipt against the current source and intended purpose, requires all four policy outcomes to be VERIFIED, requires all four evidence references, and checks that the receipt is current at point of use. Missing, legacy boolean, mismatched, stale, incomplete or non-verified receipts fail closed.

The same receipt contract is required when creating a source draft and when creating an automated retrieval grant. Grant creation derives the persisted policy outcomes from the trusted receipt and stamps its `policy_verification_ref`; caller-provided outcome enums are not authoritative. The point-of-use evaluator returns UNKNOWN for a grant without that receipt reference.

The source-specific retrieval grant contract is now version 2. Legacy v1 grants are rejected as unsupported and cannot authorize automated retrieval. No active source or live grant is migrated or activated by this change.

## Trust and implementation boundary

The receipt is trusted only because it is returned by the explicitly injected D03 verifier port. The port implementation must actually inspect/resolve the evidence references and establish current terms, license, access and robots policy for the exact intended use. It must not infer permission from HTTP accessibility, URL presence or reference strings.

The repository currently contains the protocol and synthetic test doubles, but no concrete production `SourcePolicyVerifier`. Therefore:
- this change closes the ambiguous boolean contract and makes missing production wiring fail closed;
- synthetic receipt tests prove service-contract behavior only;
- it does not prove that any real terms/license/robots documents have been reviewed;
- it does not provide legal interpretation or replace D05/qualified human judgment where required;
- a production verifier must be separately integrated and independently accepted before a source can be activated.

## Validation and non-authorization

Tests use synthetic source IDs, scopes, policy references and evidence references. No live external HTTP, policy-document retrieval, paid provider, credential, production migration, deployment or source activation is included.

D03 remains SQLite-backed in the current reference implementation. The TIA shared PostgreSQL retrieval limiter is a separate transport-budget control; no cross-domain atomicity is claimed. Runtime-role RLS, PostgreSQL authoritative D03 persistence, production worker composition and source-specific pilot approval remain separate gates.
