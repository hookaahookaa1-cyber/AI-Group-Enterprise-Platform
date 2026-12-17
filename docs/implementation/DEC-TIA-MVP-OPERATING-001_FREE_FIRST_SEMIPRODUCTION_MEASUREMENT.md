# DEC-TIA-MVP-OPERATING-001 — Free-First Semi-Production MVP and Commercial Measurement

**Date:** 17 December 2026  
**Status:** Owner-approved operating direction  
**Authority:** Explicit Owner confirmation in the TIA project conversation, 17 December 2026  
**Scope:** TIA MVP operating model, provider evaluation, human-in-the-loop measurement, source-based data classification and ROI assessment.

## 1. Owner decision

TIA's MVP is a **controlled, production-relevant, semi-production operating pilot**, not a throwaway technical demo and not an isolated synthetic benchmark. The project will use eligible free services, free tiers and trials for as long as their terms, quotas and availability permit, while operating real workflows with appropriate human interaction.

The objective is to determine whether TIA can produce useful commercial outcomes and whether its operating economics justify paid models/services. The project should not pay merely to obtain a benchmark. Paid usage, billing activation, subscriptions, paid fallback or other spend still require separate explicit Owner approval.

## 2. Human-in-the-loop is an operating feature and a measured variable

Human interaction is intentionally part of the MVP operating model. It must be recorded and analyzed rather than treated as a test failure or hidden from performance reporting.

For each relevant task/workflow, capture:
- human intervention type/reason (review, correction, research continuation, source verification, judgment, approval, exception handling);
- active human minutes and elapsed wait time, separately;
- number of handoffs, rework cycles and repeated model calls;
- whether the intervention was necessary, avoidable, or caused by model/provider limits;
- final quality/usefulness and downstream commercial outcome.

Do not record unnecessary confidential conversation contents in telemetry. Use minimized metadata and approved audit/data stores.

## 3. Free-first and paid comparison

- Prefer eligible free services/free tiers/trials for the semi-production MVP, within exact provider terms, quotas, geographic/account eligibility and authorized data scope.
- Use versioned, provider-neutral, replaceable adapters. Record provider, model, model/API version, configuration, quota identity, failures, latency, reliability and usage evidence.
- No automatic paid fallback, billing activation, paid invocation or subscription is permitted without separate Owner approval.
- Paid-model comparisons may be designed and evaluated on equivalent task cohorts to test whether paid capability reduces human effort, rework or elapsed time and improves result quality, verification, conversion or other business outcomes. **Actual paid calls remain gated** until separately approved.
- A free tier's availability or nominal zero price is not guaranteed capacity. Re-check exact project/account quota, rate limits, terms and availability at the time of operation. Never evade provider limits by multiplying accounts/projects or keys.
- Do not treat provider diagnostic token metadata as a billing receipt or financial settlement proof.

## 4. Source-based data classification for TIA MVP

Classification is based on the source, access/rights and relationship context. It is not a blanket reclassification of all TIA data.

| Data origin / context | TIA MVP classification |
|---|---|
| Information genuinely published for unrestricted public access and collected from public websites, public search, geographic search or specialist public portals | PUBLIC, only where source terms permit the intended collection, processing and transfer |
| Data obtained from a paid API, subscription, licensed database, purchased dataset or other paid/contractual data source | BUSINESS_CONFIDENTIAL, even if similar facts may also appear elsewhere online |
| Data purchased directly or licensed for TIA | BUSINESS_CONFIDENTIAL |
| Direct/private conversations and relationship-channel information with CFOs, CEOs, employees, buyers, suppliers or other counterparties | BUSINESS_CONFIDENTIAL |
| Non-public quotes, offers, prices, negotiation, payment/delivery terms, deal strategy, private verification notes and relationship-derived commercial context | BUSINESS_CONFIDENTIAL |
| Mixed, unknown, unclear, unassessed or source-rights-uncertain content | BUSINESS_CONFIDENTIAL; fail closed pending assessment |

Additional rules:
1. A public URL alone does not establish that every field in a payload is public or that provider transfer is permitted.
2. Publicly visible information must still respect source terms, access restrictions, privacy obligations, and purpose limitations.
3. Data from paid/licensed sources remains confidential under this TIA policy; do not downgrade it because the endpoint is online or API-based.
4. Direct relationship conversations and non-public context are confidential even when the counterparty's basic company information is public.
5. Derived summaries inherit the most restrictive classification of information they reveal.
6. Unknown and mixed payloads fail closed; callers cannot self-assert a lower classification without trusted source/intake evidence.

## 5. Gemini and provider-specific authorization boundaries

This policy does not amend or broaden DEC-TIA-WPA-002. Gemini Free remains limited to its explicitly authorized PUBLIC-only, minimized, source-terms-permitted lane and its exact project/model/quota, trusted classification, Foundation secret and smoke-test prerequisites. It does not authorize sending paid-source, purchased, confidential, personal, private-conversation or mixed content to Gemini Free.

This policy is not a blanket activation approval for other providers. Provider selection/engagement, live data transfer and production use remain subject to the applicable Owner approval, source terms, provider-specific data controls and W0/W1/Foundation gates.

## 6. Operating scorecard and ROI

Measure the complete cost and value of useful work, not API price alone. The operating scorecard should include:

- research coverage and source quality/provenance;
- buyer/supplier relevance and verification rate;
- qualified opportunities and conversion through the commercial workflow;
- result correctness/usefulness and human acceptance/correction rate;
- active human minutes, elapsed time, handoffs and rework;
- model/provider latency, availability, error/rate-limit/quota exhaustion and recovery behavior;
- cost per completed task and cost per useful/qualified opportunity;
- realized revenue/contribution where available, and clearly labeled expected value where not yet realized.

Compare free and paid alternatives on equivalent or carefully matched task cohorts. Calculate full operating economics, including provider cost, human effort, rework and downstream value. Do not claim ROI from activity counts, model output volume or unverified pipeline value alone.

## 7. Boundaries and non-claims

This decision:
- does not authorize spending, paid model calls, billing activation, paid fallback, subscriptions or provider contracts;
- does not waive provider terms, privacy/data obligations, Foundation identity/scope/authorization/audit, W0/W1, DB2-L, W7 or TIA production gates;
- does not authorize outbound commercial messages, binding offers, purchases/sales or commitments;
- does not make every internet-collected item automatically PUBLIC;
- does not claim that the live MVP pilot, human measurement instrumentation, paid comparison or ROI has already been implemented or accepted.

## 8. Implementation follow-up

Update the TIA operating/measurement plan, source-intake classification rules, provider routing policy and agent continuity instructions to implement this decision without duplicating systems of record. Preserve the exact provider-specific constraints and record evidence as each capability is implemented.
