# W1 Workload Identity — Current-Main Trust and Composition Revalidation

**Review date:** 17 December 2026  
**Baseline:** `main` at `ffec687d9b6b42ef3329cf265bb5b6aa7b7fa701` (PR #1659 merge)  
**Status:** BOUNDED SOURCE REVALIDATION — NOT PRODUCTION IDENTITY ACCEPTANCE  
**Related:** Issue #521; ADR-002; `PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md`; `W1_WORKLOAD_CREDENTIAL_ISSUANCE_RECONCILIATION_DEEP_REVIEW.md`; `W1_D05_EC02_API_RUNTIME_ENTRYPOINT_REVALIDATION_2026-12-16.md`

## 1. Purpose and boundary

This record reconciles the current source-level workload trust chain after PRs #1656, #1658 and #1659. It distinguishes the hosting-provider bootstrap proof from the internal AI Group workload credential, and distinguishes implemented reference boundaries from production-reachable composition.

This is a bounded repository review. It does not inspect external Cloud Run configuration, deployment repositories, live IAM, private environment variables, running services, or key custody. External deployment wiring therefore remains UNKNOWN rather than presumed absent.

## 2. Governing requirements

- ADR-002 approves a provider-neutral workload identity boundary: a runtime proves its hosting identity, Foundation resolves that proof to an Owner-provisioned workload principal, and Foundation independently re-authorizes each protected operation against current role, exact scope and permission grants.
- The production issuer/verifier contract requires an integrity-protected, versioned credential profile with exact issuer, subject and audience; bounded time claims; unique credential ID; trusted key ID; replay protection; revocation and key lifecycle controls. A credential does not itself grant business permissions.
- Contract §6 requires fail-closed handling of unknown issuance outcomes and a stable request/idempotency correlation strategy. It prohibits assuming that a timeout means no credential was issued or blindly minting a second identity.
- The existing deep review's candidate issuance state model and questions remain conceptual. They do not authorize a new API, issuance ledger, token escrow, idempotency format, cryptographic profile, signer, database, KMS/HSM or provider.

## 3. Current source map

| Boundary | Current source evidence | What it proves | What it does not prove |
|---|---|---|---|
| Cloud Run bootstrap verifier | `src/group_foundation/cloud_run_identity.py::CloudRunIdentityTokenVerifier` | Uses google-auth's `google.oauth2.id_token.verify_token` by default; checks the exact configured audience, accepted Google issuer, service-account subject and time claims; derives a SHA-256 digest identifier for one-time bootstrap replay handling. | It verifies the external Cloud Run bootstrap proof only. It is not the internal AI Group signer or internal workload-credential verifier, and it does not prove a deployed Cloud Run service or IAM binding. |
| Bootstrap-to-internal exchange | `src/group_foundation/cloud_run_workload_identity.py::CloudRunWorkloadCredentialExchange` | Resolves an active registration matching the verified external issuer/subject, then invokes an injected issuer and records a bounded outcome. | `InternalWorkloadCredentialIssuer` remains a Protocol whose `issue` method accepts issuer, subject, audience and lifetime only. No concrete production issuer, stable issuance request ID, claims fingerprint, idempotency guarantee, status query or reconciliation method was found. |
| Internal credential verification boundary | `src/group_foundation/trusted_identity.py::CredentialVerifier` and `WorkloadIdentityBoundary` | The boundary validates injected verified claims, exact issuer/audience, time bounds, maximum lifetime, unique credential ID, one-time replay consumption and active identity binding before returning trusted context. | The verifier is injected. This module does not implement cryptographic signature verification, a production trust root, a signer, or a governed key lifecycle. |
| Google human sign-in verifier | `src/group_foundation/google_identity.py::GoogleCredentialVerifier` | Verifies Google OAuth/OIDC ID tokens for a configured human-login client ID. | It is not the internal virtual-agent credential verifier and must not be substituted for it. |
| Replay and registration storage | `src/group_foundation/trusted_identity.py` and `src/group_foundation/cloud_run_workload_identity.py` | In-memory and SQLite reference replay stores and a SQLite reference Cloud Run registration store exist. The SQLite replay store owns an independent consume transaction. | No production distributed replay store, production registration store, independent failure domain or issuance ledger is established. |
| Runtime invocation | `src/ai_group_api/runner.py`, `src/tia/agents/worker_runner.py`, `src/tia/postgres_runtime.py` | Portable API/worker launchers and a reusable TIA PostgreSQL HTTP composition helper exist. | The launchers require `AI_GROUP_API_FACTORY` / `AI_GROUP_TIA_WORKER_FACTORY`; no concrete in-repository production factory definition/caller was established. The TIA HTTP helper has test callers only; it does not compose a PostgreSQL Agent Runtime. |

### 3.1 Bounded caller searches

- Exact-name search for `CloudRunWorkloadCredentialExchange(` found the class definition, documentation and test callers; no non-test composition caller was established.
- Exact-name search for `InternalWorkloadCredentialIssuer` found the Protocol and documentation, not a concrete production implementation.
- Exact-name searches for `AI_GROUP_API_FACTORY` and `AI_GROUP_TIA_WORKER_FACTORY` found the runner consumers and test configuration, not concrete production factory definitions/callers.
- The TIA Agent Runtime remains a SQLite reference composition. PostgreSQL Agent/Runtime composition remains DB2-L / Issue #1358 OPEN.
- These are bounded source searches, not proof that external deployment wiring does not exist.

## 4. Post-issuer failure boundary after PRs #1656 and #1658

PR #1656 separates pre-issuer validation from the issuer side effect. Once the issuer is invoked, issuer exceptions, malformed results and post-issue audit failures are no longer misreported as a confirmed `denied` outcome. PR #1658 additionally preserves the primary pre-issuer exchange failure if the denial-audit append also fails.

The fixes correct audit classification and exception precedence. They do not establish whether an issuer committed a credential when its response was lost, nor provide a way to reconcile or safely recover the bearer result. The replay marker is still consumed before registration lookup and issuer invocation, and the issuer Protocol still has no stable intent or authoritative status interface.

## 5. Remaining design and evidence gaps

Before any runtime change to issuance reconciliation, the existing contract and deep-review questions must be resolved without inferring semantics from the SQLite reference adapters:

1. Trusted creation and persistence of one stable issuance intent across process retries/restarts, bound to the verified workload registration.
2. Canonical, versioned fingerprinting of every security-relevant claim; reuse of an intent with different claims must fail.
3. Issuer-side idempotent creation and an authoritative status result with defined consistency/linearization guarantees.
4. Safe response recovery after confirmed issuance but lost bearer response. The alternatives have materially different confidentiality, key-custody, revocation and records-lifecycle implications; no bearer escrow or re-delivery method is approved.
5. Safe interaction between a consumed one-time bootstrap proof and reconciliation of the same already-recorded intent, without creating a replay bypass or permitting a second intent.
6. Durable transaction/failure-domain ownership across replay consumption, intent state, issuer effect and truthful audit outcomes.
7. Current registration, principal, audience, expiry and key-revocation checks before any credential delivery or recovery.
8. Restart, concurrency, lost-ack, issuer-status outage, audit failure and redaction conformance evidence.

## 6. Disposition and next action

**Disposition: SOURCE-REVALIDATED; RUNTIME DESIGN/IMPLEMENTATION REMAINS BLOCKED ON CONTRACT SEMANTICS.**

- Do not add automatic retries, a new issuer API, local issuance table, generic coordinator, bearer escrow, token persistence, production signer/verifier, cryptographic profile, KMS/HSM adapter, permission, credential, secret or deployment from this source review.
- Keep unknown issuance unresolved and fail closed. A new bootstrap token is not evidence that a previous issuance did not occur.
- Continue the dependency-safe W1 source mapping of the remaining Foundation authorizer/AccessController bindings and the concrete API/worker composition boundary. In parallel, conduct the required internal Architecture/Security decision-surrogate review of the existing contract's unresolved issuance/recovery questions. That review is not independent assurance and cannot approve Owner-reserved provider, key-custody, secret, retention, deployment or production decisions.
- W1 / #521 remains OPEN. This review does not close W0, DB2-L / #1358, TIA Production / #455, or any W1 acceptance criterion.

## 7. Repository evidence at review time

- PR #1658 merged as `d3af58d9466e713a2d2bf4faf6e14ec2eda25e20`; its five exact-head workflows passed. Post-merge Project Activity Ledger `49972542421` and W1 D05 AST Census `49972542498` passed.
- PR #1659 merged as `ffec687d9b6b42ef3329cf265bb5b6aa7b7fa701`, recording the #1658 evidence. Exact-head Final Enterprise Batch `49972680634` and Project Activity Ledger `49972680653` passed. A duplicate ledger attempt `49972804705` failed in its append-event step; the available job metadata does not expose the underlying log detail. Post-merge Project Activity Ledger `49972804916` passed.
- This document is a source revalidation only. No application code, schema, permissions, credentials, secrets, provider, cloud resource, database, deployment or production behavior changed.
