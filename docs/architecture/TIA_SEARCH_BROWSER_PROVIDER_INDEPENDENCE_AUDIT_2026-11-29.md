# TIA Search & Browser Provider Independence Audit

- **Audit date:** 2026-11-29
- **Decision baseline:** DEC-ARCH-002 — Provider-Agnostic, Pluggable & Replaceable Architecture
- **Tracking issue:** #421
- **Status:** Source inspection completed for the current `main` tree; no tests executed and no live provider exercised.
- **Scope:** TIA discovery/search port, website inspection/browser port, TIA ToolBroker, JIT secret gateway, shared Group ToolBroker, and the adjacent official-source research fetcher.
- **Not in scope:** Exhaustive audit of all infrastructure, databases, storage, hosting, queues, messaging, identity, or observability providers.

## Executive result

The domain layer is directionally provider-neutral: TIA discovery and website inspection are expressed as injected protocols, and candidate/evidence records preserve source references. However, the inspected `main` tree does not provide a concrete production search adapter or browser/website-inspection adapter. Consequently, actual provider substitution, health/readiness, network safety, timeouts, rate limits, provenance quality, and adapter conformance cannot yet be demonstrated.

The TIA ToolBroker is a useful security boundary for task capabilities, per-call Foundation authorization, exact Business scope propagation, approval checks, audit events, and JIT secret delivery. It does not itself provide provider selection, provider health, usage metering/reservation, or a durable invocation/idempotency ledger. The current interface should not be interpreted as evidence that search/browser provider independence is complete.

## Inventory and findings

| Capability | Current abstraction / implementation | Status |
|---|---|---|
| Trade discovery/search | `tia.discovery.ports.DiscoveryAdapter` protocol; `DiscoveryIngestionService` accepts an injected adapter. No concrete production adapter was found in the inspected source tree. | Partial |
| Website inspection/browser | `tia.website_intelligence.ports.WebsiteInspectionAdapter` protocol; `WebsiteInspectionService` accepts an injected adapter. No concrete production adapter was found in the inspected source tree. | Partial |
| TIA tool dispatch | `ToolRegistry` + injected mapping of adapters in `tia.agents.tool_broker.ToolBroker`. Keyed by logical `tool_id`, not a provider/adapter ID plus contract version. | Partial |
| JIT provider credentials | `TIAFoundationSecretGateway` maps fixed aliases to Business-scoped secret references and re-authorizes through Foundation before retrieval. | Compliant at inspected reference boundary |
| Group internal tools | `GroupToolBroker` uses exact `tool_id@version` adapters, task-package binding, identity verification, Foundation authorization, contract validation, invocation ledger, audit, and approval ports. It is an internal-tools pattern, not a search/browser provider implementation. | Compliant pattern; not a provider adapter |
| Official model-research source fetch | `OfficialModelSourceFetcher` uses HTTPS host allowlists, allowlisted redirects, bounded timeout/body size, content-type checks, conditional requests, and content hashes. It is limited to public official model-research sources; it is not the TIA trade-discovery or website-inspection adapter. | Partial reusable reference |

## Evidence-based detail

### 1. Trade discovery

Files inspected:
- `src/tia/discovery/ports.py`
- `src/tia/discovery/ingestion.py`
- `src/tia/discovery/models.py`
- `tests/test_tia_discovery.py`

The protocol exposes synchronous `discover(request) -> Iterable[CandidateSeed]`. The ingestion service receives the adapter as a runtime argument and validates the request state and returned record type. Candidate records retain a source URL/name and discovery timestamp; the repository suppresses duplicate candidates.

Limitations:
- No concrete search engine, business-data, registry, directory, or crawler adapter was found in the inspected `main` source tree.
- The protocol does not express adapter ID, contract version, capabilities, health/readiness, deadline/timeout, cancellation, rate-limit state, retry policy, or usage receipt.
- The current CandidateSeed validates non-empty source fields and HTTP(S) prefixes, but does not parse/normalize the URL, require HTTPS, validate timestamp format, or carry a source-content digest/revision.
- The synchronous iterable contract does not define bounded result count, streaming cancellation, or how provider errors and partial results are represented.
- Existing tests use only a fake adapter and verify ingestion, duplicate suppression, request-state guard, Business-scoped listing, and required source fields. They do not test provider substitution or network controls.

**Classification: Partial.** The domain ingestion seam is replaceable in principle, but there is no registered provider adapter contract or conformance suite to prove operational interchangeability.

### 2. Website inspection / browser

Files inspected:
- `src/tia/website_intelligence/ports.py`
- `src/tia/website_intelligence/inspection.py`
- `src/tia/website_intelligence/models.py`
- `tests/test_tia_website_intelligence.py`

The port documents important requirements: respect site terms/access controls, reject SSRF/private/loopback/link-local destinations, enforce time/size limits, and do not bypass CAPTCHA, authentication, or technical restrictions. The service delegates inspection to an injected adapter and persists extracted facts as evidence. The result includes requested/final URLs, page title, timestamp, and extracted facts.

Limitations:
- No concrete browser, HTTP, headless-browser, or website-inspection adapter was found in the inspected `main` source tree.
- The service does not enforce the port's network-safety requirements; those are obligations on an implementation that is not present in the inspected tree.
- The result model checks only HTTP(S) prefixes. It does not establish that the final URL is safe, that redirects stayed within policy, or that DNS/IP resolution avoided private, loopback, link-local, and rebinding targets.
- The contract has no adapter identity/version, readiness, timeout/size metadata, response digest, redirect chain, robots/terms decision, or usage receipt.
- The service verifies requested URL equality, but not canonical URL equivalence or final URL policy.
- Existing tests use a fake adapter and validate evidence persistence, requested URL matching, absence of website guard bypass, and neutral evidence classification. They do not exercise an actual network/browser adapter or SSRF adversarial cases.

**Classification: Partial, with a security-critical implementation gap.** The port's documented requirements are not proof that a concrete adapter enforces them.

### 3. TIA ToolBroker and adapter registry

Files inspected:
- `src/tia/agents/tool_broker.py`
- `src/tia/agents/secret_gateway.py`
- `tests/test_tia_tool_broker.py`

Positive controls:
- A task must carry the tool capability.
- Foundation authorization is required and rechecked per call.
- Exact task Business scope, correlation ID, and idempotency key are passed to the adapter.
- External side effects require a verified approval bound to task, action, scope, and payload digest.
- Write-capable calls require payload-free start/completion/unknown audit events.
- Secret aliases are fixed in trusted tool specifications; the JIT gateway restricts references to exact Business scope and re-authorizes through Foundation.
- Secret-aware tools use a dedicated adapter method, and the broker checks that raw secret bytes are not echoed in the returned result.

Gaps for provider independence and operational resilience:
- `ToolRegistry` maps logical tool IDs to tool specifications; the adapter mapping is keyed by tool ID, without provider ID, adapter contract version, capability negotiation, readiness, health, or controlled replacement metadata.
- No provider usage reservation/settlement or trusted provider metering receipt is wired into this broker path.
- No rate-limit/concurrency budget or circuit-breaker interface is visible at this boundary.
- The broker accepts an idempotency key but does not itself persist or enforce it with a durable invocation ledger. The inspected Group ToolBroker has such a ledger pattern, but it is a separate component and is not wired into TIA ToolBroker here.
- The audit sink records start/completed/unknown for writes, but read-only calls have no audit event in this implementation.
- There is no provider-level conformance suite covering timeout, cancellation, partial results, structured extraction, retry safety, metering, or response identity.

**Classification: Partial.** Strong authorization/secret/audit boundaries exist, but provider lifecycle and usage governance are not part of this broker's adapter contract.

### 4. Adjacent official-source fetcher

Files inspected:
- `src/ai_group_platform/model_research_fetcher.py`
- `src/ai_group_platform/model_research_sources.py`
- related model-research tests.

This fetcher is not a TIA trade-search/browser adapter. It is a useful bounded HTTP reference: explicit HTTPS host allowlists, allowlisted redirects, timeout and response-size limits, content-type allowlisting, conditional requests, and SHA-256 provenance. It stores observation metadata rather than raw source bodies. It does not provide a pluggable multi-provider registry, browser automation, generic company search, or Foundation usage settlement.

**Classification: Partial reusable pattern; not evidence of TIA search/browser provider independence.**

## Prioritized remediation

### P0 — define a governed provider adapter contract

Create platform-owned, versioned contracts for:
- `TradeDiscoveryProviderAdapter`
- `WebsiteInspectionProviderAdapter`

Each registration should declare provider/adapter ID, contract version, supported capabilities, data classifications, supported operations, readiness/health probe, and conformance status. Runtime routing must be config/policy-driven and must fail closed if no compatible, ready adapter is available. Provider SDKs and credentials must remain inside adapter implementations.

### P0 — network and browser safety enforcement

Before any concrete website adapter is enabled, implement and adversarially test:
- HTTPS-only by default, explicit per-source exceptions if separately approved;
- URL parsing/canonicalization and rejection of credentials, unsafe ports, malformed hosts, IP literals where disallowed;
- DNS resolution and connection-time IP validation for private, loopback, link-local, multicast, reserved and metadata-service ranges;
- redirect revalidation at every hop and DNS rebinding protections;
- bounded connect/read/overall deadlines, response size, content types, decompression limits, page depth and result count;
- no authentication/CAPTCHA bypass, no browser downloads or script execution beyond an explicitly approved sandbox policy;
- clear robots/terms policy and audit evidence.

### P0 — preserve governance across adapter switching

Wire provider selection behind the existing TIA ToolBroker and Foundation boundary. Revalidate task identity, capability, Business scope, secret alias and any Owner approval for every call. A route change must not widen data classification, scope, permissions, or secret access.

### P1 — usage, retries and reconciliation

Introduce a provider usage port with Business-scoped reservation before billable calls and settlement only from a trusted adapter receipt. Ambiguous timeout/meter outcomes must retain reservations for reconciliation. Define per-adapter rate limits, concurrency, retry/backoff, idempotency and circuit-breaker semantics. Never automatically fall back to a paid provider.

### P1 — provenance and evidence quality

Standardize source URL, canonical/final URL, publisher/provider, retrieval timestamp, content digest/revision, extraction method/version, adapter version, and confidence/limitations. Preserve source references and distinguish observed facts from verified claims.

### P1 — conformance and substitution tests

Build reusable contract suites for at least two deterministic fake adapters per capability. Prove:
- route-only configuration switches the adapter without changing task contracts;
- incompatible/unready adapters fail before invocation;
- identity/scope/classification and approval are unchanged;
- timeout, cancellation, rate-limit, malformed response and partial-result cases are safe;
- provenance and usage receipts are validated;
- ambiguous outcomes are not blindly replayed.

No real second provider is required to build the conformance harness. Do not select or activate a live provider as part of this audit.

## Conclusion

TIA's discovery and website-inspection domain seams are provider-neutral but not yet operationally pluggable. The current repository provides protocols and fake-adapter tests, not production search/browser integrations or a governed provider registry for those capabilities. The ToolBroker and JIT secret gateway provide valuable governance controls that must remain in the execution path during future adapter replacement. Search/browser independence should remain **open / partial** until concrete adapters, safety enforcement, provider usage governance, readiness routing, and conformance tests are implemented and verified.

## Validation and limitations

- Source inspection only; no unit tests or live HTTP/browser requests were executed for this audit.
- Findings describe the inspected `main` tree at the audit date. They do not infer the absence of adapters in untracked external deployments or configuration not represented in this repository.
- No provider was selected, no credential accessed, no paid call made, and no production activation performed.
