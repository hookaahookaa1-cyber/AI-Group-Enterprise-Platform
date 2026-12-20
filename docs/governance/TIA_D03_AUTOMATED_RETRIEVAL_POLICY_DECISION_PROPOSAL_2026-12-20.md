# TIA / D03 Automated Source Retrieval Policy — Decision Proposal

**Status:** PROPOSED — NOT APPROVED  
**Decision authority:** Owner / designated D03 policy owner, with Architecture and Security review  
**Scope:** Whether, and under what source-specific conditions, D03 may authorize TIA to retrieve public web content automatically.

## 1. Executive summary

TIA can read exact, versioned approved-source retrieval metadata from D03 and now fails closed when the retrieval mode is not the exact recognized value `manual`. The existing D03 source model stores `retrieval_mode` as an unconstrained string. The currently evidenced source-policy test fixture accepts `manual`, and capture fixtures use `manual_reference_capture`. No authoritative automated retrieval mode or permission semantics have been established.

This proposal asks the relevant decision authority to define a D03-owned contract before any automated fetcher is composed. It does **not** grant retrieval permission, approve any source, authorize a live pilot, or change runtime behavior.

## 2. Current baseline (verified in repository)

- D03 `ResearchSource.retrieval_mode` is currently a string field, not a closed enum.
- D03 source draft creation calls a source-policy verifier with locator, terms, license, access policy, robots policy, permitted use, and retrieval mode.
- The repository's test verifier accepts `manual`; capture fixtures use `manual_reference_capture`.
- TIA's `ApprovedSourceRetrievalMetadata` exposes exact source identity/version/scope, locator, retrieval mode, rate limit, policy references, trust tier, review provenance, and owner-approval reference.
- TIA classifies exact `manual` as manual-only and rejects all other/unknown modes for automated fetch.
- `PinnedWebsiteHTTPFetcher` exists, but is not authorized or composed by this proposal.

## 3. Decisions required

The authority should explicitly decide each item below. An unanswered item remains deny-by-default.

### D01 — Retrieval mode vocabulary and semantics

Choose whether D03 will define a closed, versioned enum. If yes, specify the exact allowed values and the normative meaning of each.

Questions:
- Is manual reference capture the only currently permitted mode?
- Is there a distinct future mode for automated HTTP retrieval?
- Does a mode describe a technical transport, a permission grant, or both? Recommended separation: mode describes the permitted retrieval mechanism; a separate source-specific approval record grants permission.
- What happens to unknown, deprecated, or future values? Recommended: reject for automated retrieval until explicitly supported.

**Proposed safe default:** retain manual-only behavior; no automated mode is recognized.

### D02 — Source-specific authorization

Specify the exact affirmative authorization evidence required before automated retrieval:
- exact D03 source ID and immutable version;
- exact Foundation Group / Company / Business scope;
- source owner and independent reviewer;
- explicit approving authority and approval reference;
- approved locator/host/path scope;
- permitted purpose and use;
- effective time, expiry/review date, and revocation semantics;
- source status and policy-verification state.

Clarify whether `APPROVED` alone is insufficient (recommended: yes; source approval and automated-retrieval permission must be distinct).

### D03 — Technical retrieval envelope

If automation is approved, define permitted:
- HTTP methods (recommend GET only initially);
- URL schemes and host/path restrictions;
- DNS resolution and private/reserved IP protections;
- redirect count and per-hop destination revalidation;
- content types, maximum response bytes, timeouts, and decompression limits;
- user-agent identity and contact;
- rate limits and concurrency, including how `rate_limit_per_minute` is enforced;
- robots policy interpretation and behavior on unavailable/ambiguous policy;
- retry, cache, conditional request, and backoff behavior.

**Proposed safe default:** no network retrieval until the complete envelope is defined and tested.

### D04 — Legal, terms, and permitted-use conditions

Define how the verifier establishes and refreshes:
- terms-of-service acceptance and relevant restrictions;
- license/copyright and permitted extraction/storage/use;
- robots/access policy;
- geographic or contractual restrictions;
- attribution and deletion obligations.

A policy reference being present must not be treated as proof that its content permits automated retrieval.

### D05 — Data classification and purpose limitation

Define the allowed classification of:
- outbound request metadata;
- fetched page content;
- extracted text and derived facts;
- stored raw artifacts and evidence metadata.

Specify whether only public, non-confidential content is eligible for an initial pilot. Prohibit secrets, credentials, personal/sensitive data, confidential/restricted data, authenticated pages, and paywall circumvention unless separately authorized under an approved policy.

### D06 — Evidence and provenance

Define the minimum immutable evidence record:
- exact source ID/version and approved locator;
- requested URL, final URL, redirect chain, and retrieval timestamp;
- response status and content type;
- content hash and byte count;
- retrieval adapter/version and extraction method/version;
- policy/authorization reference used at retrieval time;
- scope, purpose, actor/service identity, and correlation ID;
- completeness and failure state.

Clarify raw-content storage, access controls, retention, deletion, legal hold, and backup/restore requirements. D03 capture evidence must not be interpreted as verification of a supplier claim, buyer demand, order, certificate, or commercial qualification.

### D07 — Failure and revocation semantics

Define fail-closed outcomes for:
- missing/expired/revoked approval;
- source version or scope drift;
- policy verifier unavailable or indeterminate;
- robots/terms/access policy unavailable or conflicting;
- redirect/DNS/content-type/size violation;
- partial response, timeout, rate limiting, or parser failure.

Recommended: no fetch on UNKNOWN; preserve a typed failure record; never downgrade to a broader locator or silently switch to manual/automated mode.

### D08 — Pilot authorization and release boundary

If a pilot is desired, approve it separately with:
- one named source and exact source version;
- one exact Business scope and purpose;
- public/non-sensitive content only;
- bounded request/byte/rate budget;
- named operator/service identity;
- test plan, observability, stop conditions, and rollback;
- explicit expiry and post-pilot review.

This proposal does not approve any pilot, spend, provider account, credentials, production deployment, or production release.

## 4. Proposed phased decision path

1. **Policy definition:** approve D01–D07, or explicitly defer any item while retaining deny-by-default behavior.
2. **Contract implementation:** D03 owns the closed retrieval vocabulary and authorization semantics; TIA consumes the exact versioned contract. No duplicated source registry.
3. **Security and legal review:** validate SSRF/DNS/redirect protections, terms/robots interpretation, data classification, provenance, retention, and abuse controls.
4. **Synthetic conformance:** tests prove permitted and denied cases without external network calls.
5. **Separate pilot approval:** approve one source/scope/purpose and bounded limits before any live request.
6. **Operational acceptance:** review evidence completeness, errors, latency, rate-limit behavior, revocation, restart behavior, and stop controls. Production release remains a separate Owner gate.

## 5. Acceptance criteria for any future implementation

- Unknown, absent, malformed, expired, or revoked modes/permissions are rejected.
- Exact source ID, version, scope, purpose, and approval reference are checked at the point of use.
- No wildcard or inferred authorization.
- Redirect destinations are revalidated on every hop; DNS/IP protections are enforced at connection time.
- All request and response bounds are enforced.
- Every retrieved artifact has complete provenance and a content hash.
- Policy uncertainty produces a typed deny/UNKNOWN result, not a fetch.
- Synthetic tests cover all allow/deny branches; no external network is used in CI.
- No secrets or restricted/confidential data are sent to free-tier model providers.
- Live pilot and production release require separate explicit approvals.

## 6. Explicit non-decisions

This proposal does not:
- add an automated retrieval mode;
- change D03 source records or current D03 policy;
- approve any source, domain, URL, or retrieval request;
- connect or invoke `PinnedWebsiteHTTPFetcher`;
- authorize external network calls, live provider use, paid services, credentials, or real data;
- change TIA production gates.

## 7. Decision record

| Item | Decision |
|---|---|
| D01 Retrieval mode vocabulary | PENDING |
| D02 Source-specific authorization | PENDING |
| D03 Technical retrieval envelope | PENDING |
| D04 Terms / license / permitted use | PENDING |
| D05 Data classification / purpose | PENDING |
| D06 Evidence / retention | PENDING |
| D07 Failure / revocation | PENDING |
| D08 Bounded pilot | NOT REQUESTED / NOT APPROVED |

**Until the decision authority records explicit approvals, the existing manual-only, fail-closed behavior remains in force.**
