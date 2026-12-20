# TIA-DEC-2026-12-20-04 — D03 Delegated Source Retrieval Policy

**Status:** DECIDED FOR TIA / D03 OPERATIONAL SCOPE  
**Decision date:** 2026-12-20  
**Decision authority:** TIA delegated cross-functional execution lead, acting under explicit Owner delegation to temporarily assume D03 operational administration and decision-making because no D03 agent/administrator is assigned.  
**Owner authorization:** Explicitly granted in the project conversation on 2026-12-20.  
**Scope:** TIA consumption of D03-approved public-source retrieval metadata and the future automated retrieval contract.  
**Does not claim:** authority over external website owners, regulators, licensors, third-party platforms, or any separate organization outside the Owner's delegated TIA/D03 scope.

## 1. Decision

The delegated D03 operational authority adopts the following deny-by-default policy and directs implementation of a D03-owned, versioned retrieval contract consumed by TIA. This supersedes the unresolved policy questions in the proposal PR #1793 for decisions within the delegated scope.

This decision authorizes **contract and control-plane implementation**, synthetic conformance testing, and preparation of a bounded pilot design. It does **not** authorize live external HTTP retrieval, any particular source/domain/URL, external data transfer, credentials, paid services, or production release. Those remain disabled until the source-specific pilot conditions in section 8 are satisfied and separately recorded.

## 2. D01 — Retrieval mode vocabulary

D03's future versioned contract shall define a closed vocabulary:

- `manual`: human-mediated reference capture only; never invokes an automated fetcher.
- `automated_http_v1`: candidate automated HTTPS GET retrieval mode. This value describes the transport class only; it is not by itself a permission grant.
- Any absent, malformed, unknown, deprecated, or unsupported value: deny automated retrieval.

No consumer may infer automated permission from `APPROVED`, a populated locator, a rate limit, a policy reference, or a trust tier.

## 3. D02 — Source-specific authorization

Automated retrieval requires a distinct affirmative authorization record, separate from ordinary source approval, bound to all of:

- immutable D03 source ID and source version;
- exact Foundation Group, Company, and Business scope;
- exact approved HTTPS origin and path boundary (no wildcard hosts);
- named purpose and permitted-use basis;
- approval authority/reference, reviewer, and review timestamp;
- effective time, expiry/review deadline, and revocation state;
- terms, license, access, and robots policy references with verified outcomes.

Missing, stale, mismatched, expired, revoked, ambiguous, or unavailable authorization is a deny. Source version or scope drift invalidates the grant. TIA must re-check the exact grant at the point of use.

## 4. D03 — Technical retrieval envelope

The first automated profile, if later enabled, is deliberately narrow:

- HTTPS only; GET only; no form submission, POST, authenticated session, cookies, credentials, or paywall circumvention.
- Public HTML pages only in the first profile; other media/document types remain unsupported until separately specified.
- Exact origin/path allowlist from the source-specific grant; no wildcard or inferred host expansion.
- Resolve and pin destination addresses at connection time; reject loopback, private, link-local, multicast, reserved, and otherwise non-public destinations.
- Revalidate DNS and destination policy for every redirect; redirects are bounded and may not escape the approved origin/path boundary.
- Enforce finite connect/read timeouts, response-byte ceilings, redirect ceilings, concurrency, and per-source rate limits. Exact numeric ceilings must be specified in the versioned contract and tested before any live pilot; absence means deny, not an implementation default.
- Enforce the existing pinned-fetcher protections and verify they match the contract before composition.
- Robots/access-policy uncertainty, unavailable policy checks, unsupported content, parser ambiguity, or any technical bound violation means no content is accepted.

## 5. D04 — Terms, license, and permitted use

A policy reference is not proof of permission. Before a source can receive an automated grant, its current terms, license, access restrictions, and robots policy must be reviewed and recorded for the exact intended retrieval and use.

If interpretation is uncertain, conflicting, unavailable, or requires legal judgment beyond the delegated operational remit, the source remains manual-only. No legal conclusion is inferred from HTTP accessibility or robots directives alone.

## 6. D05 — Data classification and purpose

The initial automated profile is limited to publicly accessible, non-confidential, non-sensitive information that is necessary for the approved commercial-research purpose.

Prohibited in the initial profile:
- secrets, credentials, tokens, or private keys;
- personal or sensitive personal data;
- confidential, restricted, customer-private, or authenticated content;
- private portals, paywalled content, access-control circumvention, or content obtained through deception;
- transmitting such content to free-tier model providers.

Only minimized request metadata may be sent to a retrieval component. Classification uncertainty means deny. Every downstream model call must independently enforce TIA's task/source classification policy.

## 7. D06 and D07 — Evidence, retention, failure, and revocation

Every future successful retrieval must have immutable provenance sufficient to identify the exact source/version/grant, scope, purpose, requested and final URL, redirect chain, timestamp, response status/type, byte count, content hash, adapter/extractor versions, actor/service identity, and correlation ID.

Raw page retention is not authorized by this decision. Raw content may only be persisted after a separate retention/access/deletion/backup policy is defined and approved. Evidence capture does not establish the truth of supplier claims, buyer demand, orders, certifications, or commercial qualification.

Missing/expired/revoked grants, policy verifier UNKNOWN, scope/version drift, DNS/redirect violations, response-limit violations, partial or ambiguous content, timeout, rate limiting, or parser failure must produce a typed non-success outcome. No blind retry outside the same grant, no fallback to a broader URL, and no UNKNOWN-to-success conversion. Revocation must prevent subsequent requests; in-flight handling must fail closed at the next enforceable checkpoint.

## 8. D08 — Pilot boundary

No live pilot is approved by this decision. A future pilot request must identify exactly one source ID/version, Business scope, purpose, origin/path, terms/license/robots review, classification, request/byte/rate ceilings, operator identity, evidence/retention treatment, monitoring, stop conditions, expiry, and rollback. It must pass synthetic conformance and security review first.

This is a separate operational activation gate, not a request for another general D03 administrator. The delegated authority may decide a bounded pilot within the Owner's explicit delegation, but may not incur spend, bind external parties, accept contracts, use credentials, or release to production without the Owner-reserved authorization.

## 9. Implementation directives

1. D03 remains the single source of truth for source records and the versioned retrieval authorization contract; TIA must not create a parallel source registry.
2. Implement the closed mode vocabulary and separate source-specific grant in D03-owned contracts, with exact-scope/version validation.
3. Update the TIA adapter and fail-closed guard to consume the authoritative contract.
4. Add synthetic allow/deny conformance tests; CI must not make external network calls.
5. Keep `PinnedWebsiteHTTPFetcher` uncomposed until all contract fields, numeric bounds, policy checks, and security tests are demonstrably enforced.
6. Preserve current `manual` behavior and current denial of unknown modes throughout the transition.
7. Record operational acceptance evidence separately; do not label design or tests as live retrieval or production readiness.

## 10. Explicit non-authorizations

No live network retrieval, source approval, external data transfer, provider account, credentials, paid usage, external correspondence, contract, financial commitment, production deployment, or production release is authorized here.

## 11. Decision log

| Item | Decision |
|---|---|
| D01 Retrieval vocabulary | DECIDED: `manual`, `automated_http_v1` candidate; unknown denied |
| D02 Source-specific grant | DECIDED: distinct exact source/version/scope/purpose grant required |
| D03 Technical envelope | DECIDED: HTTPS GET, public HTML, pinned public IP, bounded and allowlisted; numeric limits must be explicit before activation |
| D04 Terms/license/access | DECIDED: exact-source review; uncertainty denies |
| D05 Classification | DECIDED: public non-sensitive only; restricted/confidential/personal/credential data denied |
| D06 Evidence/retention | DECIDED: immutable provenance required; raw-content retention not authorized |
| D07 Failure/revocation | DECIDED: typed fail-closed outcomes; UNKNOWN never succeeds |
| D08 Live pilot | NOT APPROVED; separate bounded activation record required |

**Effective implementation posture:** manual-only. This policy decision authorizes building the contract and tests, not turning on network retrieval.
