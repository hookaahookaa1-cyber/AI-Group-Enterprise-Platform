# W1 EC-01 Workload Exchange Audit Port — Current-Main Source Delta

**Review date:** 2026-12-17  
**Disposition:** BOUNDED SOURCE/TEST BLOB REVALIDATION — NOT POLICY EXPANSION OR W1 ACCEPTANCE  
**Related historical inventory:** PR #1067, `W1_D02_D05_CURRENT_MAIN_AUDIT_RECONCILIATION_2026-12-07.md`  
**Current source baseline:** `main` after PR #1679 merge, commit `8c8158729291e0901e70c806ffbdc1b5e988ea2f`  
**Authority:** Existing D05-W1-SOURCE-PORT-002 only; no new D05 decision is made here.

## 1. Bounded revalidation result

The 11-port inventory in PR #1067 recorded 20 focused source/test path-and-blob references (11 source modules and 9 focused test modules). All 20 paths still exist on current main.

- **18/20** blobs still match the 7 December inventory.
- **2/20** blobs changed: the WorkloadExchange source and its focused test module.
- **0/20** paths are missing.

The unchanged 18 references are not re-certified as production composition or durable audit proof by this hash comparison. This is a bounded content-identity comparison only.

| Path | 7 Dec blob | Current-main blob | Result |
|---|---|---|---|
| `src/group_foundation/cloud_run_workload_identity.py` | `0a5120bf9f726c5257b26eb48a3d0546d1c41aab` | `92ed9de35325c77d465102eb2a10577815f050ec` | Changed |
| `tests/test_cloud_run_workload_identity.py` | `4d37de7db461680f9d57c2dd9f9ad522c024ee04` | `416b6878577e18ea3fe50755d38eb03b5e9782e2` | Changed |

The remaining eight source modules and ten test references in the 11-port table match their recorded blobs. No application tests were run as part of this review.

## 2. Corrected WorkloadExchange source semantics

Current source: `src/group_foundation/cloud_run_workload_identity.py`.

The updated `CloudRunWorkloadCredentialExchange.exchange()` now separates pre-issuer validation from the issuer side effect:

1. Before calling the internal issuer, it verifies the bootstrap identity, requires a replay identifier, consumes the bootstrap replay marker, resolves the Owner-provisioned workload registration and validates active state plus exact issuer/subject binding.
2. If one of those pre-issuer checks fails, it attempts a `denied` audit append. If that append also fails, it preserves and re-raises the primary exchange error with a bounded diagnostic note.
3. After pre-issuer checks succeed, it calls `issuer.issue(...)` outside the denial-catching block.
4. Issuer exceptions, malformed/empty issuer results and post-issue `issued` audit failures are not converted into `denied`. The source comment explicitly preserves uncertainty because issuance may already have committed.

This corrects the 7 December inventory's older statement that a broad exception path attempts a `denied` append after an issuer-side failure. Current behavior avoids falsely asserting non-issuance after the side effect may have occurred.

The change does **not** add a production request ID, immutable claims fingerprint, issuer status lookup, authoritative NOT_FOUND result, safe re-delivery contract, durable denial record, or independent audit failure domain to `CloudRunWorkloadCredentialExchange`.

## 3. Focused test changes and their limit

Current tests in `tests/test_cloud_run_workload_identity.py` include explicit cases for:

- issuer exception is not misreported as denied;
- malformed issuer result is not misreported as denied;
- post-issue audit failure is not misreported as denied;
- denial-audit failure preserves the primary exchange error.

These tests use fake verifier, registration/replay stores, issuer and audit sink. They establish the tested reference behavior only.

The same test module also contains `FakeIdempotentWorkloadIssuer` and `TestOnlyIssuanceCoordinator` scenarios for stable request ID + claims fingerprint, authoritative status lookup, commit-then-lost-response reconciliation, UNKNOWN status, PENDING and terminal-state non-redelivery. Those are explicitly test-only choreography. They do not alter or wire the production `CloudRunWorkloadCredentialExchange` or its `InternalWorkloadCredentialIssuer` Protocol.

Accordingly:
- the test-only fake issuer contract must not be described as a production issuer protocol;
- no bearer credential is exposed by the fake status interface;
- the production exchange still cannot query issuer status or reconcile the outcome of an ambiguous issue call;
- a post-issue audit failure remains an unresolved operational evidence gap, not proof that issuance failed or was rolled back.

## 4. Policy and source-port disposition unchanged

D05-W1-SOURCE-PORT-002 in `W1_DELEGATED_DECISIONS_GAP06_GAP07_SOURCE_PORTS_2026-12-07.md` remains controlling:

**WorkloadExchangeAuditSink: DEFERRED — candidate EC-01 only.**

The EC-01 class approval does not include this exact source/action automatically. Exact producer/action/actor/principal/scope/outcome/acknowledgement mapping and concrete sink evidence remain required. This addendum makes no inclusion/exclusion decision, class expansion, witness approval or permission change.

The other 10 ports retain their existing bounded D05 dispositions. In particular, only the five exact Task Output actions already enumerated by D05 are included in EC-07; task creation/transition/handoff/operations-read/evaluation are not included by implication; four talent/workforce profile/matching ports remain unclassified.

## 5. Remaining evidence required

Before any WorkloadExchange source-port inclusion or technical acceptance, the owning review must establish:

1. A production issuer contract with stable request identity and immutable claims fingerprint.
2. An authoritative status operation that distinguishes NOT_FOUND_AUTHORITATIVE from PENDING, ISSUED, OUTCOME_UNKNOWN and terminal states.
3. Safe same-request re-delivery only under the issuer's idempotency contract; no fresh issuance on UNKNOWN.
4. Exact mapping of source identity, trusted actor/principal, scope, resource, outcomes and audit acknowledgement.
5. A concrete configured audit sink and durable append/readback/failure behavior.
6. Restart/replay/lost-response evidence at the real composition boundary, not only fake issuer choreography.
7. D01 operational UNKNOWN/quarantine/status-resolution treatment and D04 metadata minimization, with D05 preserving the exact policy-class boundary.

GAP-06/GAP-07 and W1/#521 remain open. No new API, schema, permission, sink, provider, credential, key, retention, replay, restore, deployment or production action is authorized.

**Conclusion:** the old 11-port inventory remains a useful historical map, and 18/20 of its focused source/test blobs are unchanged. The only observed source/test delta is WorkloadExchange. Its current implementation correctly avoids misreporting post-issuer uncertainty as denial, while production issuer idempotency/status reconciliation and durable audit composition remain unproven.