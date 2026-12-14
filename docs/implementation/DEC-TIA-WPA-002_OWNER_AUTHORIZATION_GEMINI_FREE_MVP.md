# DEC-TIA-WPA-002 — Owner authorization for Gemini Free in the TIA MVP

**Date:** 14 December 2026  
**Status:** Owner-authorized, bounded MVP activation  
**Authority:** Explicit Owner instruction in the TIA project conversation, 14 December 2026; TIA-DEC-2026-12-10-01  
**Scope:** Gemini API Free tier for the TIA MVP, using the existing provider-neutral adapter, routing, Foundation JIT secret and usage-governance boundaries.

## 1. Owner decision

The Owner expressly directs the TIA Technical & Programming Lead to activate Gemini Free as an MVP model capability and authorizes the bounded provider activation work described here. The assistant may perform the internal departmental analysis and routine technical implementation under the existing delegation; this is not represented as separate departmental signatures or independent assurance.

This decision supersedes the earlier project-level deferral of Gemini Free provider activation **only within the bounded scope below**. It does not authorize paid-tier usage, paid fallback, billing activation, production deployment, or unrestricted transfer of TIA business records.

## 2. Permitted Free-tier workload

Live Free-tier requests are limited to content that is:
- already intentionally published for unrestricted public use;
- permitted by the source's terms for this processing purpose;
- necessary for a bounded public-research or public-page extraction task;
- free of non-public buyer/supplier identity, private contact details, deal strategy, quotations, prices, negotiation/payment/delivery terms, confidential specifications, private verification notes, credentials, privileged content, sensitive personal information, and any other confidential or restricted material.

Do not infer eligibility merely from a public URL or the fact that one part of a payload is public. Mixed public/private payloads are ineligible. Source annotations, TIA conclusions, linked identifiers and derived commercial context do not become public merely because their source page is public.

The shipped TIA prompts and task records remain BUSINESS_CONFIDENTIAL by default. No blanket prompt/task downgrade is authorized. The existing FREE-tier prohibition on BUSINESS_CONFIDENTIAL and RESTRICTED remains unchanged.

Synthetic fixtures may be used in automated tests. Generic internal instructions may be used only where they disclose no confidential or sensitive information; they are not a route to send internal deal context.

## 3. Provider and runtime requirements

Reuse:
- the existing Gemini Interactions adapter for `gemini-3.5-flash-lite`;
- `ModelProviderAdapterRegistry` and `ConfiguredModelRouter`;
- `FoundationJITModelAdapter` and exact Business-scoped secret resolution;
- the existing invocation ledger, quota guard and model pool contracts.

The selected model target must be explicitly FREE-tier, allow only PUBLIC classification for live MVP traffic, use the exact configured provider account/project/quota scope/API surface/secret reference, and have a positive readiness check based on the exact project/model's current Free quota. No implicit fallback to another Gemini model or paid provider is permitted.

Provider requests remain stateless (`store=false`). This is a retention minimization control, not a substitute for eligibility or minimization.

## 4. Required controls and acceptance

Before the first live request:
1. Persist and rehydrate task classification without losing non-default values; legacy tasks default to BUSINESS_CONFIDENTIAL.
2. Compose an authoritative task classification resolver into the routed runtime. Missing resolver, missing evidence, mixed or unknown content remains BUSINESS_CONFIDENTIAL and is rejected by the Free target.
3. Preserve prompt/task/evidence most-restrictive classification; caller labels may raise sensitivity but cannot authorize a downgrade.
4. Enforce PUBLIC-only eligibility immediately before provider entry.
5. Configure the exact Google project/model/quota identity and confirm positive non-billable Free quota for `gemini-3.5-flash-lite`.
6. Provision the API key only as a Foundation-managed, Business-scoped secret; no key in source, browser, task payload, logs or conversation.
7. Verify the source terms and exact provider-bound payload for the first public-research workload.
8. Keep paid targets disabled and test quota exhaustion, 429, 403/404, provider outage, timeout/unknown outcome and no-replay behavior.

## 5. Explicit non-authorizations

This decision does not authorize:
- sending confidential, personal, privileged, restricted, or unassessed mixed TIA data to Gemini Free;
- paid quota, paid fallback, attaching/enabling a billing account, spending or subscription;
- changing the source-record classification matrix to mark entire record families PUBLIC;
- outreach, commercial commitments, deployment or production cutover;
- bypassing Foundation identity, Business scope, JIT secret access, invocation audit, quota controls or applicable production gates.

## 6. Current execution status

The adapter and synthetic routed invocation already exist. The implementation follow-up adds task-classification persistence and explicit resolver composition to the routed runtime while retaining fail-closed defaults.

**Not yet evidenced / still required for live activation:** trusted production resolver backed by authoritative intake/source records; exact Google project/account and model-specific Free quota; Foundation secret reference and active Business-scoped grant; exact source-terms and payload review; successful live non-sensitive smoke test. No claim is made that a live Google request has occurred.

**Decision status:** Owner-authorized for bounded Gemini Free MVP activation. Code/configuration and live provider readiness are tracked separately; this decision does not fabricate credentials or quota evidence.


## 7. Vendor evidence snapshot — 14 December 2026

The following is a dated evidence snapshot, not a promise that Google will preserve model availability, quota, terms or account eligibility. Recheck the official pages and the exact project immediately before enabling live traffic.

- **Model price eligibility:** Google's current Gemini API pricing page lists `gemini-3.5-flash-lite` and shows Standard input and output as "Free of charge" in the Free Tier column. The same page marks Google Search and Maps grounding as unavailable on the Free Tier for this model. A zero token price does not prove that a particular Google account/project is eligible or has remaining quota.
  - https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite
- **Project-specific quota:** Google's rate-limit documentation says limits depend on factors including usage tier, are viewed in Google AI Studio, are applied per project rather than per API key, and are not guaranteed. Therefore, do not hardcode RPM/TPM/RPD figures from third-party reports; capture the actual target project's current dashboard evidence during readiness setup.
  - https://ai.google.dev/gemini-api/docs/rate-limits
- **Unpaid data handling:** Google's Additional Terms say unpaid Gemini API quota is an Unpaid Service; submitted content and generated responses may be used to improve/develop Google products and services, and human reviewers may read, annotate and process API inputs and outputs. The terms explicitly say not to submit sensitive, confidential or personal information to Unpaid Services.
  - https://ai.google.dev/gemini-api/terms#data-use-unpaid
- **Regional restriction:** Google's Additional Terms require Paid Services when making API Clients available to users in the European Economic Area, Switzerland or the United Kingdom. Any future TIA API Client audience or user access in those regions must therefore be checked before relying on the Free tier; the present bounded internal/public-research MVP decision does not override that restriction.
  - https://ai.google.dev/gemini-api/terms#use-restrictions
- **Age and business-use conditions:** The Additional Terms require API users to be at least 18 and describe the services as intended for developers building professional/business-purpose applications, not consumer use. Any future distribution or access model must remain within these terms.
  - https://ai.google.dev/gemini-api/terms

**Operational consequence:** Gemini Free remains suitable only for the explicitly approved, source-terms-compliant PUBLIC-only research lane after the trusted classification and payload checks. Do not use it for buyer/supplier confidential records, contact details, offers, quotes, negotiation context, or mixed/unassessed content. No billing link, paid fallback, grounding tool, live credential, or production deployment is authorized by this evidence snapshot.
