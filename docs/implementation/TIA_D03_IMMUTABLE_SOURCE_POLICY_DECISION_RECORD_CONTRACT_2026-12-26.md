# D03 Immutable Source-Policy Decision Record Contract — 2026-12-26

**Status:** Implemented contract and adapter seam; not a production authority implementation.
**Scope:** D03 source-policy evidence and receipt composition only.
**Non-authorization:** This change does not approve any source, policy, reviewer, retrieval grant, fetch, model transfer, provider, or production workload.

## Why this increment exists

The existing `SourcePolicyVerificationReceipt` binds a typed result to source/version/scope/locator/permitted-use/retrieval-mode/purpose, four policy references, four outcomes, evidence references and expiry. The repository still has no concrete production `SourcePolicyVerifier`. A synthetic receipt producer cannot establish that a policy was reviewed by a qualified person or that its evidence is authentic and current.

The new `source_policy_decisions.py` adds the missing typed seam between a human-governed D03 decision record and the existing receipt contract.

## Contract added

- `SourcePolicyDimensionDecision`: one of TERMS, LICENSE, ACCESS or ROBOTS, with APPROVED/REJECTED/UNKNOWN, exact policy reference and (for APPROVED) an evidence reference plus SHA-256 digest.
- `SourcePolicyDecisionRecord`: immutable record binding exact D03 source ID/version, Foundation scope, locator, permitted use, retrieval mode, purpose, all four dimension decisions, overall disposition, reviewer identity, reviewer-authority reference, review/expiry timestamps, record digest and signature reference.
- `SourcePolicyDecisionReader`: authoritative lookup port for the exact current decision.
- `SourcePolicyDecisionAuthorityVerifier`: authority port that must validate record digest/signature and reviewer qualification.
- `D03SourcePolicyDecisionReceiptAdapter`: exact-binding, freshness and authority checks, then maps the four human decisions into the existing receipt contract.

## Trust boundary and remaining work

The adapter is deliberately not described as a production verifier. It does not authenticate signatures, establish the trust root, qualify reviewers, store immutable records, inspect legal terms, or decide whether a source's use is lawful. Those responsibilities remain with the injected authoritative ports and the human decision process.

A production implementation still requires:
1. An append-only, scope-authorized D03 decision-record repository with immutable read-back and anti-replacement/version semantics.
2. A cryptographic integrity/signature verifier with a governed trust root, key lifecycle, revocation and rotation.
3. A reviewer-authority resolver that checks the exact reviewer, qualification, decision type, scope, effective interval and revocation state.
4. Evidence-object read-back that checks each evidence reference against its recorded SHA-256 digest and the exact policy reference/version.
5. Adversarial acceptance for altered digest/signature, unqualified or revoked reviewer, scope/source/version/purpose mismatch, stale/superseded/revoked decision, missing evidence, hash mismatch, rejected robots/access policy and unavailable authority services.
6. A separately authorized Owner decision for any real source-specific policy outcome or retrieval grant.

No cryptographic algorithm, key, reviewer, policy conclusion, source approval or legal conclusion is invented by this increment. Hash fields are validated structurally here; their authenticity is only established by the required authority verifier.

## Tests

`tests/test_d03_source_policy_decision_records.py` covers exact receipt mapping, authority-verifier rejection, source-version mismatch, policy-reference mismatch, expiry, missing decision and rejected-dimension fail-closed behavior. These are synthetic contract tests, not production authority evidence.

## Unchanged gates

D03 remains manual-only until authoritative ports and exact source approvals exist. Automated retrieval, public page fetch, external model transfer, provider activation, supplier communication, production migration/deployment and PostgreSQL Agent Runtime activation remain outside this change.
