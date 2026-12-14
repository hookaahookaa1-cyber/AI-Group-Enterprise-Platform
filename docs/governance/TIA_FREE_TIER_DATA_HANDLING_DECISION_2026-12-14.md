# TIA Free-Tier Data Handling Decision — 14 December 2026

**Status:** Delegated internal operating decision; proposed classification policy and implementation contract. Not a D05 independent approval, legal opinion, provider-transfer approval, or production activation.
**Authority:** TIA-DEC-2026-12-10-01; DEC-AUTH-004; ADR-004; DEC-TIA-WPA-001.
**Repository baseline:** 77802f8173fd9fd69825107955527da231324e03.
**Scope:** TIA model prompt/task data handling for potential PUBLIC/INTERNAL-only Gemini Free routing.

## 1. Departmental role challenge (internal decision-surrogate)

### D05 — Legal & Governance perspective
- The current TIA-wide data matrix is a working draft and explicitly assigns no approved classification to any record family or field. The D04 knowledge taxonomy is not a universal TIA taxonomy.
- A provider's Free tier is not a legal or privacy classification. It does not itself authorize external transfer, onward processing, retention, or use of personal, confidential, privileged, regulated, or source-restricted information.
- Public availability of a source does not automatically make TIA's annotations, compiled datasets, negotiation context, derived conclusions, or linked identifiers public.
- Pseudonymization, masking, summarization, or redaction does not automatically downgrade the source record. A transformed derivative needs a documented purpose, transformation, residual-risk check, and its own handling decision.
- Legal privilege, personal/contact data, credentials, contracts, supplier/buyer quotes and negotiation terms must not be routed to Free targets under this decision.

### D02 — Technology & AI Systems perspective
- The current router already rejects FREE targets for BUSINESS_CONFIDENTIAL and RESTRICTED. Preserve this hard control.
- The current ModelRequest has no explicit task-data classification field. The AgentPromptSpec classification is a prompt-level default and cannot represent the actual payload's sensitivity.
- A prompt labelled INTERNAL must never be sufficient to authorize an INTERNAL/Free route when the actual payload is more sensitive or unassessed.
- Add a typed, task-bound classification contract and compute the effective request class as the most restrictive of prompt, task payload, attached/source material, and included derived data. Missing, malformed, conflicting, or unassessed inputs fail closed to BUSINESS_CONFIDENTIAL (or a dedicated UNASSESSED state that is ineligible for Free).
- Do not infer lower classification from a role name, task type, public source URL, user-provided label, or model-generated claim.

### D03 — Research & source-quality perspective
- Public facts may be used in a Free-eligible task only when source terms permit the intended processing and the request contains no sensitive annotations, private contact data, confidential source excerpts, or customer-specific context.
- A public company website plus a private TIA qualification note is not a wholly PUBLIC payload.
- Preserve source URLs, collection timestamps, provenance and uncertainty in the internal evidence store; send only the minimum required content to a provider.

### CEO synthesis
Approve a narrow Free-eligible processing lane, not a blanket downgrade of TIA. The goal is to make genuinely low-sensitivity work eligible while keeping commercial records protected. The matrix remains UNASSESSED until field-level review by the relevant Data Owner and D05 policy owner. This delegated decision does not claim separate departmental signatures or independent assurance.

## 2. Operating classes for model routing

The existing runtime enum remains:
- PUBLIC
- INTERNAL
- BUSINESS_CONFIDENTIAL
- RESTRICTED

Do not introduce a new global taxonomy by silently borrowing D04's knowledge labels. Until D05 completes the universal TIA policy decision, these values are routing-control labels only; the source matrix's field-level classifications remain UNASSESSED.

### Free-eligible only after task-level evidence
**PUBLIC candidate:** content intentionally published for unrestricted public use, with source terms permitting this processing, and without sensitive TIA annotations or linked private context.

**INTERNAL candidate:** AI Group/TIA operational instructions, generic templates, synthetic test fixtures, generic workflow metadata, or internal methods that do not contain confidential commercial context, personal data, credentials, privileged material, source-restricted content, or restricted information.

### Not Free-eligible
**BUSINESS_CONFIDENTIAL:** buyer/supplier requests not publicly disclosed; non-public counterparty identity/contact data; quotes, prices, negotiation, payment/delivery terms; deal pipeline; landed-cost, margin, budget and commercial forecasts; private verification notes; confidential specifications; internal deal assessments; and any payload combining public facts with such material.

**RESTRICTED:** privileged legal advice/material, secrets/credentials, highly sensitive personal or regulated data, and any item explicitly assigned restricted handling.

The examples above are conservative handling rules for the Free lane, not final field-level classification assignments. The actual source matrix remains UNASSESSED pending its required review.

## 3. Task-level effective classification contract

For every model invocation, derive the effective class from all included content:
1. active system prompt and prompt metadata;
2. task payload and task context;
3. attached documents, evidence excerpts, source notes and retrieved records;
4. derived summaries, embeddings, labels, calculations or model outputs included in the request;
5. constraints and metadata where they reveal sensitive business context.

The effective class is the most restrictive class among these inputs. If any component is UNASSESSED, unknown, missing required provenance, or cannot be evaluated, the request is not eligible for a Free target and must be treated as BUSINESS_CONFIDENTIAL for routing until resolved.

A caller may raise sensitivity but may not lower it. The task submitter, agent, or model cannot self-certify a lower class. Only an authorized data-classification workflow can assign or approve a lower class to a transformed derivative.

## 4. Minimization and de-identification

A transformation pipeline may produce a separate provider-bound derivative:
- remove names, emails, phone numbers, account identifiers, direct URLs containing tokens, and unnecessary exact locations;
- replace buyer/supplier identities with task-local aliases;
- remove quote amounts, price formulae, margins, payment terms, negotiation history, and unique deal combinations unless demonstrably unnecessary;
- generalize quantities, dates, geographies and product specifications where exact values could identify a deal or counterparty;
- remove source text not required for the bounded task;
- preserve a private mapping and original evidence only inside the TIA/AI Group trust boundary.

A transformation does **not** itself reclassify the source. The derivative is Free-eligible only after automated checks plus an accountable human/policy review establish that re-identification risk and residual commercial sensitivity are acceptably low for the exact purpose and provider destination. If that evidence is absent, route as BUSINESS_CONFIDENTIAL and do not use Free.

## 5. Prompt and workload disposition

- Do not change the AgentPromptSpec default from BUSINESS_CONFIDENTIAL to INTERNAL.
- Do not blanket-relabel DEFAULT_PROMPTS.
- Review each shipped prompt's instruction text, input contracts, role purpose and actual task payload separately.
- Generic prompt instructions may be assigned INTERNAL only through an explicit reviewed prompt record; this alone does not lower the task payload classification.
- The task envelope and ModelRequest now carry a typed classification field, but a caller-provided label is not authoritative evidence. `LLMRoleExecutor` therefore requires a `TaskClassificationResolver`; its default `FailClosedTaskClassificationResolver` always returns BUSINESS_CONFIDENTIAL. A future production resolver must read trusted intake/classification records and source/attachment evidence bound to the exact task, and must fail closed on missing or conflicting evidence. Until such a resolver is implemented and composed through an approved intake boundary, no real TIA record is eligible for Free routing. Synthetic tests may inject a test-only resolver; that is not production readiness.
- Preserve the existing FREE-tier prohibition for BUSINESS_CONFIDENTIAL and RESTRICTED. No paid fallback is implied.

## 6. Required implementation work (not implemented by this document)

1. Add a typed classification value to the task/request contract, including explicit UNASSESSED handling or equivalent fail-closed representation.
2. Carry the classification through task-to-model request construction; do not accept an untrusted caller-supplied downgrade.
3. Add a policy resolver that combines prompt, task, attachments, retrieved evidence and derived content using the most restrictive result.
4. Add provider-bound minimization as an explicit transformation with provenance and review metadata; do not mutate the source record.
5. Enforce Free target eligibility against the effective classification immediately before provider adapter entry.
6. Add negative tests for confidential content hidden inside an INTERNAL prompt, mixed public/private context, missing classification, unreviewed redaction, personal data, privileged material, and cross-Business content.
7. Add positive tests for generic INTERNAL instructions and synthetic/public-only payloads.
8. Update the working matrix only after actual schema/source inventory and accountable Data Owner/D05 review. Do not mark the matrix approved merely because these routing controls exist.

## 7. Provider and production gates

This decision does not authorize live data transfer. Gemini remains inactive until all applicable gates are satisfied:
- D05-approved classification, privacy, source-terms and provider-transfer policy for the exact data and destination;
- accountable Data Owner approval for the purpose and content;
- Google project/model Free-tier eligibility and non-zero quota verified for the exact project;
- Owner-authorized, Business-scoped Foundation secret grant;
- accepted task classification/minimization enforcement and regression evidence;
- W0/W1/TIA production controls, audit/reconciliation and operational acceptance;
- explicit Owner authorization for provider activation and any production cutover.

No key provisioning, live provider call, real-data transfer, deployment, paid fallback or external outreach is included.

## 8. Decision record

**Disposition:** APPROVE the narrow PUBLIC/INTERNAL-only Free processing lane as a design direction under delegated internal authority; KEEP all TIA source-record field classifications UNASSESSED pending the formal matrix workflow; KEEP provider activation and real-data transfer BLOCKED.

**Internal challenge limitation:** D05/D02/D03 perspectives were performed by the delegated decision surrogate under DEC-AUTH-004. They are not independent reviews, signatures, or assurance. The Owner retains reserved authority, and any legal/privacy interpretation requiring qualified independent counsel remains open.

**Next programming increment:** implement the typed task-level classification and fail-closed resolver in the existing TIA model/task contracts, with no provider activation.
