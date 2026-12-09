# W0 AD-004 / AD-005 — Bounded Source, Test and CI Evidence

**Date:** 10 December 2026  
**Source baseline:** `main` at `102098cbea49d5de221d1b7fc96add448fb41506`  
**Evidence branch:** `docs/w0-ad001-ad003-evidence-reconciliation-20261209`  
**Scope:** A bounded Foundation identity/workforce slice for AD-004 and AD-005. This is not a complete architecture audit or acceptance decision.

## 1. AD-004 — Unified Agent & Workforce Architecture

### Source-backed slice

| Source | Current-main blob SHA | Bounded responsibility evidenced |
|---|---|---|
| `src/group_foundation/workforce_identity.py` | `4306af3d61bf63481cf826f168f5021c01300ab4` | Registered virtual-workforce identity lifecycle use cases. The module explicitly does not act as an authentication provider or provision credentials/deployed agents. |

### Test mapping and exact-head execution

| Test module | Current-main blob SHA | Test methods in source | PR #1265 head execution |
|---|---|---:|---|
| `tests/test_human_talent_registry.py` | `7c972529df1d7bbc6e8214a193c76c4f440ea908` | 20 | Included in the exact-head Final Enterprise Batch run #3031. |
| `tests/test_hr_lifecycle_workflows.py` | `c5ec13aa2988e7148bcaab854154a2d0de253809` | 6 | Included in the exact-head Final Enterprise Batch run #3031. |

### Disposition and limits

- **Bounded evidence:** reference tests cover registered workforce identity/talent records and selected HR lifecycle workflows.
- **Not established:** complete workforce orchestration, agent staffing/deployment, full assignment and capacity lifecycle, shared human inbox, two-human collaboration/atomic claim, live HR source integration, production identity, or operational workforce management.
- **AD-004 disposition:** **PARTIALLY IMPLEMENTED — bounded identity/talent and HR reference slice only.** The evidence does not justify full AD-004 acceptance.

## 2. AD-005 — Unified Security, Identity & Access Architecture

### Source-backed slice

| Source | Current-main blob SHA | Bounded responsibility evidenced |
|---|---|---|
| `src/group_foundation/trusted_identity.py` | `210ff17ac6f6ad1b32b09bd0565c390cd8dbbb47` | Trusted-principal boundary and external identity binding primitives. The module states that provider JWT/OIDC cryptographic verification is outside this boundary and must be performed by a provider adapter before verified claims are resolved. |
| `src/group_foundation/cloud_run_workload_identity.py` | `0a5120bf9f726c5257b26eb48a3d0546d1c41aab` | Provider-neutral exchange of bootstrap proof for internal workload credentials; consumes a bootstrap-token digest once and resolves an Owner-provisioned workload binding. |

### Test mapping and exact-head execution

| Test module | Current-main blob SHA | Test methods in source | PR #1265 head execution |
|---|---|---:|---|
| `tests/test_trusted_identity.py` | `fca3d7502fdec1f690d6fe4a7cb049b223c6bb7c` | 43 | Explicitly included in the exact-head enterprise-batch unittest invocation in run #3031. |
| `tests/test_cloud_run_workload_credential_contract.py` | `f4cf7d16120140264dd53fb2abb30d0827e41bbc` | 5 | All five named test cases are visible in run #3031 logs. |
| `tests/test_workload_credential_key_lifecycle_contract.py` | `33e415f35014274994a74c06b9a3cbb960c1d06e` | 10 | All ten named test cases are visible in run #3031 logs. |
| `tests/test_cloud_run_workload_identity.py` | `4d37de7db461680f9d57c2dd9f9ad522c024ee04` | 7 | **Not present in the run #3031 executed-module list; no exact-head execution claim is made for this module.** |

### Disposition and limits

- **Bounded evidence:** trusted identity binding/session/access reference behavior and the internal workload credential exchange/key-lifecycle contract tests are present.
- The key-lifecycle contract test module explicitly uses deterministic test fakes. It does not implement or validate a production signer, KMS/HSM custody, provider key service, or deployed key rotation.
- The workload identity module separates provider cryptographic verification from the internal exchange boundary. The reference tests do not prove a live Cloud Run identity provider, production issuer/verifier composition, workload deployment, key custody, or operational revocation/rotation.
- Exact-scope authorization policy, complete producer/action/actor/scope mapping, production identity/key lifecycle and operational controls remain W1 gates.
- **AD-005 disposition:** **STRONG REFERENCE EVIDENCE — W1 OPEN.** This is not production security acceptance or permission to select/configure a provider, create credentials, change key custody, or deploy.

## 3. Exact-head CI evidence

PR #1265 head: `ef1f1cfd9b364a21eb559297b079c2be830bf736`.

- Final Enterprise Batch run **#3031** (`48421520362`): **1,017 tests passed; 0 failures, 0 errors, 0 skipped**.
- The run's enterprise-batch job explicitly invoked `tests.test_trusted_identity`, `tests.test_human_talent_registry` and `tests.test_hr_lifecycle_workflows`; the workload credential contract and key-lifecycle modules' named cases are visible in the same run logs.
- The separate `tests/test_cloud_run_workload_identity.py` module was not in the executed-module list and is deliberately excluded from the pass claim.
- Project Activity Ledger run #8821 (`48421520312`): SUCCESS.
- The batch states that TIA tests are excluded; it validates D01–D09 and shared enterprise foundations.

This run is on the exact PR #1265 head, not on `main`. The listed source/test blobs were independently fetched from the stated main baseline. The run is regression evidence for the named reference tests, not production or full-AD acceptance.

## 4. Governance boundary

No runtime, schema, API, permission, credential, provider, key, retention, deployment, external communication or production behavior changed. No producer migration or new audit/witness mapping is authorized by this evidence.

**Disposition:** AD-004 remains PARTIALLY IMPLEMENTED at the bounded identity/talent/HR reference layer. AD-005 has strong reference evidence while W1 identity, authorization, key-lifecycle and operational gates remain open. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted.
