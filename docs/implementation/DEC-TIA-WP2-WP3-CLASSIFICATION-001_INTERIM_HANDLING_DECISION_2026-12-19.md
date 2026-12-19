# TIA WP-2 / WP-3 Interim Classification and Permitted-Use Decision

**Decision ID:** DEC-TIA-WP2-WP3-CLASSIFICATION-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — BOUNDED OPERATIONAL APPLICATION  
**Work:** Issue #1053; WP-2 Counterparty Capability; WP-3 TIAIntakeSignal  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-001/002; Owner-approved DEC-TIA-MVP-OPERATING-001; W1/#521.

## 1. Authority and scope

The assistant records this bounded decision from the D05 Legal & Governance policy-application perspective and EMP-001 TIA commercial Data Owner perspective under DEC-AUTH-004.

This applies the already Owner-approved source-based TIA MVP classification rules to the WP-2/WP-3 design. It does not create a new universal TIA taxonomy, legal basis, legal opinion, privacy determination, retention schedule, legal hold, deletion authority, source licence or external-transfer approval. This is one interim assistant decision-surrogate action, not separate D05/EMP-001 approvals or independent assurance.

## 2. Classification application

### 2.1 Source-originated material

- Information genuinely published for unrestricted public access may be treated as PUBLIC only when the source terms permit the intended collection, processing and transfer.
- Paid APIs, subscriptions, licensed/purchased datasets and contractual data sources remain BUSINESS_CONFIDENTIAL.
- Direct/private counterparty communications, quotes, offers, negotiation terms and non-public relationship context remain BUSINESS_CONFIDENTIAL.
- Mixed, unknown, unclear, unassessed or source-rights-uncertain material is BUSINESS_CONFIDENTIAL and fails closed pending assessment.

A public URL alone does not establish that every field in a payload is public or that provider transfer is permitted.

### 2.2 WP-2 capability assertions

The original source statement/reference may retain PUBLIC classification only where §2.1 conditions are satisfied. Paid/licensed/private inputs remain BUSINESS_CONFIDENTIAL.

The internal capability assessment, counterparty prioritization, commercial hypothesis, comparison, conflict analysis and non-public research notes are BUSINESS_CONFIDENTIAL. They are derived commercial context, not merely a copy of the public source.

### 2.3 WP-3 TIAIntakeSignal

**Default aggregate handling: BUSINESS_CONFIDENTIAL.**

Reason: the signal combines source material with internal triage, research, hypotheses, evidence appraisal, counterparty context and commercial prioritization. A public source does not make the derived internal commercial intelligence public.

Where the source fragment is independently reusable as PUBLIC, that does not downgrade the aggregate or its internal assessments. Derived summaries inherit the most restrictive input and any additional non-public commercial context. Mixed/unknown content remains BUSINESS_CONFIDENTIAL.

## 3. Permitted purpose and audience boundary

For this bounded design, the permitted internal business purpose is:
- commercial research and capability-led signal intake;
- counterparty and service discovery;
- evidence appraisal and internal triage;
- preparation of non-binding internal commercial analysis;
- potential evidence hand-off to D07 only under the accepted D07 linkage boundary.

The intended audience is authorized internal TIA/Group roles with a legitimate task and exact Group/Company/Business scope, on a need-to-know basis. This is a purpose/handling decision only; it grants no runtime access, cross-Business visibility or permission.

No external counterparty disclosure, public publication, provider transfer, onward sharing or cross-scope reuse is authorized by this decision. Any such action requires its own applicable source-right, provider, purpose, scope and Owner/Foundation approvals. DEC-GROUP-004's dedicated Group Intelligence exception remains subject to its exact purpose and accepted W1 controls.

## 4. Source rights and external processing

- Public accessibility is not a substitute for source terms or rights review.
- Preserve source identity, URL/reference, capture/observation time and applicable terms/limitations.
- Do not send BUSINESS_CONFIDENTIAL or mixed/unknown WP-2/WP-3 content to a provider lane authorized only for PUBLIC data.
- No new provider, subprocessor, external transfer, credential, paid usage or cross-border transfer is authorized.
- Where source rights or permitted use are unclear, hold the affected source/content outside persistent/runtime processing pending a proper decision.

This record does not determine the legality of collecting any particular source.

## 5. Retention, legal hold and deletion — expressly not decided

No retention duration, trigger, archive rule, legal-hold rule or destruction authority is selected. No automatic deletion or indefinite-retention default is authorized.

Those decisions remain open for the appropriate D05 policy and records/legal review and any Owner-reserved authority. D02 may implement only an approved, versioned policy under W1. Workflow closure or rejection does not authorize destruction.

## 6. Technical and acceptance boundary

- Classification must eventually be enforced at the service boundary, not inferred from UI labels or caller-supplied values.
- Exact scope, purpose, trusted principal, audit, durable persistence and recovery remain W1/D02 requirements.
- No runtime class/schema/table, migration, API, permission, provider routing or production change is authorized.
- W1/#521 remains OPEN/BLOCKING; DB2-L/#1358, W7 and production/#455 remain separate gates.
- GOV-01–GOV-12, CAP-001–CAP-024, INT-01–INT-09 and WP23-01–WP23-15 remain acceptance obligations, not passed tests.

## 7. Decision

**DEC-TIA-WP2-WP3-CLASSIFICATION-001: APPROVED UNDER OWNER-DELEGATED INTERIM DECISION-SURROGATE AUTHORITY — BOUNDED OPERATIONAL APPLICATION.**

This applies existing Owner-approved classification direction to the WP-2/WP-3 conceptual design. It does not create a universal TIA classification policy, decide retention/legal basis, authorize source collection beyond existing rights, grant access, approve external transfer or authorize runtime implementation.
