# TIA ↔ D03 Production Authority Gap and Owner Decision Packet — 2026-12-25

## Executive status

The consumer-side TIA↔D03 receipt-binding contract is implemented and covered by synthetic PostgreSQL acceptance. The concrete D03 application-service/read-back path, typed receipt, immutable TIA binding, calculator/report provenance, TOCTOU rejection, audit rollback, report scope rejection, project-link renewal and exact-receipt retry have passed the CI evidence indexed in `TIA_D03_RECEIPT_BINDING_ACCEPTANCE_MATRIX_2026-12-25.md`.

This does **not** establish production authorization. Repository inspection confirms:

- `src/group_operating_systems/research/retrieval_policy.py` defines the `SourcePolicyVerifier` protocol. The implementation contract requires a verifier to inspect exact terms, license, access policy and robots policy for the exact source locator, source ID/version, scope, permitted use, retrieval mode, purpose and current time.
- `src/group_operating_systems/research/model_processing_policy.py` defines the `ModelProcessingSourceAuthorizer` protocol. PR #2139 strengthens its typed decision to echo the exact source ID/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 content hashes, purpose, destination, policy receipt and validity interval. The service rechecks the same project/evidence snapshot before each byte read. This is a contract guard only; the injected production authorizer is still absent.
- The source-policy contract documentation explicitly states that the repository has the protocol and synthetic test doubles but no concrete production `SourcePolicyVerifier`. The composed PostgreSQL journey also uses test-only D03 permission, policy and transfer authorizers. No production implementation of `ModelProcessingSourceAuthorizer` was found in the repository search.
- Foundation production identity/session/permission wiring, production object storage/key custody/retention, independent recovery/witness and production deployment remain separate open gates.
- D03 PostgreSQL migration enables row-level security on research records and retrieval grants but defines no row policies. PR #2136 proves an ephemeral non-owner role with ordinary SELECT/INSERT grants sees no rows and cannot insert. This is a default-deny characterization only; no production runtime role or tenant policy is configured.

The typed protocols fail closed when required trusted ports are missing. Do not replace these dependencies with URL presence, role IDs, synthetic receipts, caller-supplied refs or test-only allow decisions.

## Owner decisions required

| Decision | Owner must explicitly determine/provide | Technical evidence required before activation | Current state |
|---|---|---|---|
| 1. Foundation identity and exact scope | Which production identity/session authority supplies authenticated principal, employee, role and exact Group/Company/Business scope; approved least-privilege permission set and session/CSRF controls | Concrete trusted-context provider; positive and cross-Business negative tests against production Foundation stores; revocation/expiry and audit read-back | NOT AUTHORIZED / NOT WIRED |
| 2. D03 source-policy verifier | Which source classes are in scope; exact permitted purposes and retrieval modes; authoritative terms/license/access/robots evidence and qualified review where required; freshness and expiry policy; authorized approver | Concrete `SourcePolicyVerifier` resolving each exact evidence reference and returning source/version/scope/purpose-bound typed receipts; negative tests for missing, stale, ambiguous, revoked and mismatched policy | PROTOCOL + SYNTHETIC TESTS ONLY |
| 2A. D03 PostgreSQL RLS runtime policy | Which non-owner service roles may access which Group/Company/Business rows; exact read/write operations, lifecycle, revocation and migration/rollback controls | Explicit least-privilege roles and policies with exact scope predicates; positive same-scope and negative cross-Group/Company/Business tests; default-deny retained for absent/ambiguous scope; no role-ID or scope-ancestry inference | DEFAULT DENY TESTED; PRODUCTION POLICIES NOT CONFIGURED |
| 3. D03 model-processing transfer authorizer | Whether any model/provider destination is allowed; exact destination class/provider, purpose, evidence set, data classification, transfer conditions and expiry | Concrete `ModelProcessingSourceAuthorizer` authenticating caller and revalidating source/project/evidence at point of use; typed DENY by default; exact source/project/evidence IDs, versions and content digests bound to the authorization; no implicit provider permission | CONTRACT + SYNTHETIC TESTS ONLY |
| 4. Evidence storage and key custody | Production storage provider/region, encryption and KMS/key owner, access controls, retention, deletion, legal hold and audit requirements | Concrete durable object store; byte integrity/read-back; key rotation/revocation; retention/deletion tests; cross-process and multi-host reads; no secrets or bytes in TIA audit metadata | NOT PROVEN |
| 5. Durability, recovery and independent witness | Owner-approved RPO/RTO targets, backup frequency/retention, restore/failover design, failure-domain independence and witness ownership | Real provider backup/restore/failover drill; monotonic independent witness; recovery evidence and exact RPO/RTO measurement; no synthetic test substituted for provider proof | NOT PROVEN |
| 6. External model/provider and spend | Provider/account, model, purpose, payload classes, geography, retention/no-training terms, credentials/key custody, spend cap and approval for any live transfer | Explicit transfer authorization, credential custody and rotation, provider contract/settings evidence, spend guardrails, payload-class tests and audit trail | NOT AUTHORIZED |
| 7. Deployment/cutover/release | Target environment, deployment window, rollback owner, release criteria and explicit acceptance of remaining residual risks | Environment-specific configuration, secrets and permissions, migration/recovery rehearsal, operational runbook and Owner-approved release evidence | NOT AUTHORIZED |

No tariff, legal interpretation, source permission, provider policy, spend amount, retention period, RPO/RTO value, region or credential is inferred by this packet.

## Dependency order

1. **Identity and scope first:** without concrete Foundation identity and exact Business authorization, the D03 trusted context cannot be activated.
2. **Source-policy and transfer decisions next:** source read/retrieval and model-processing transfer are separate permissions. Approval to read does not imply approval to transfer bytes to a model/provider.
3. **Storage and durability before production evidence:** local filesystem/in-memory test stores do not prove production object storage, key custody, multi-host durability or independent recovery.
4. **Provider activation only after explicit transfer approval:** no provider account, credentials, live external bytes or paid model call is used before Owner authorization.
5. **Deployment last:** no production deployment/cutover/release while W0/W1/DB2-L/TIA Production/Group shared-engine gates remain open.

## What can continue without production authorization

The following bounded work remains safe to execute against local/synthetic fixtures:

- Provider-neutral adapter interfaces and contract validation.
- Negative tests proving missing/ambiguous/revoked/stale authorization fails closed.
- Persistence codecs, immutable history and transaction rollback tests.
- Operational readiness, calculation fingerprint and report provenance tests.
- Documentation, traceability matrices, migration rehearsal on disposable databases and runbook preparation.

No live external retrieval, byte transfer, model/provider invocation, credential/permission change, deployment or production activation is included.

## Current project gate state

- W0: ACTIVE / NOT CLOSED.
- W1: OPEN / BLOCKING.
- DB2-L #1358: OPEN / GATED.
- TIA Production #455: OPEN / GATED.
- Group shared engine #521: OPEN.
- PostgreSQL Agent Runtime: `NON_ACTIVATABLE`.

PR #2136 adds a disposable non-owner role test proving that D03 PostgreSQL RLS returns no rows and rejects INSERT when no scope policy exists. This proves the safe default only; it does not define or authorize production tenant policies.

PR #2139 adds exact model-processing transfer snapshot binding: the typed authorizer must echo project ID/version and the ordered evidence ID/version/SHA-256 tuple; each read-back rechecks that tuple before accessing document storage. Exact-head D03 contract, PostgreSQL conformance, Final Enterprise Batch, DB2-L and W1 D05 tests passed. The authorizer remains a synthetic port in acceptance tests; no production authorizer or external transfer was activated.

The provider-neutral design is documented in `TIA_D03_POSTGRES_RLS_RUNTIME_POLICY_DESIGN_2026-12-25.md`. It deliberately leaves the trusted scope-context mechanism and Group/Company/Business/project policy level unresolved. A caller-set custom GUC alone is explicitly not accepted as a security boundary. No production policy or role is implemented by that design.

The D03 receipt-binding acceptance matrix records consumer-side implementation/test evidence only. This decision packet makes the production authority gaps explicit; it does not request blanket approval or close any gate.
