# W1 Architecture/Security internal challenge — FND-079 PostgreSQL model-usage relay

**Review:** ARCHSEC-W1-EC09-003  
**Date:** 2026-12-12  
**Authority:** DEC-AUTH-001/002, DEC-W1-001 and Owner-approved DEC-GROUP-003.  
**Capacity:** internal Architecture/Security decision-surrogate challenge performed by the project assistant; not third-party certification or an independent assurance report.  
**Scope:** `PostgreSQLModelUsageAuditOutboxRelay` FND-079 finite action/outcome mapping and minimized Foundation reason only.

## Disposition

**REVIEWED-WITH-CONDITIONS — bounded source-level controls only.**

The reviewed increment:
- maps only the four D05 EC-09 event types to exact Foundation actions and enforces the matching lifecycle outcome (RESERVED, RELEASED, COUNTED or OUTCOME_UNCERTAIN);
- enforces the matching lifecycle outcome for each event type before actor resolution or Foundation append;
- freezes the authenticated actor ID in the source outbox before external append, using exact Group/Company/Business scope and, for worker-bound records, exact worker/role/task-attempt binding;
- emits a deterministic compact JSON reason under `tia.model_usage.audit.v1` with the D04-approved existing-field allowlist;
- confirms immutable event content before source acknowledgement and leaves the source pending when append/confirmation is unresolved.

## Threat and failure challenge

| Threat / failure | Observed control | Remaining condition |
|---|---|---|
| Unmapped or corrupted event type | Exact four action/outcome pairs; unsupported values and mismatches fail closed before actor resolution/append | D05 mapping remains source-row-specific; other producers and non-Foundation ports are not covered |
| Action/outcome mismatch | Exact event-type-to-lifecycle-state pair validation | Source row mutation/preimage protection is not proven |
| Wrong or role-only actor | Actor resolver uses exact scope; worker rows require worker resolver and task attempt; actor is frozen before append | D02 R2 actor/source binding and full producer provenance remain open |
| Cross-Business attribution | Audit scope key is derived from Business ID; resolver receives exact Group/Company/Business scope | D02 R1/R2 and cross-domain negative-scope proof are not closed by this increment |
| Payload/content leakage | JSON allowlist excludes prompts, model inputs/outputs, tokens, costs, provider payload, details_json and exception text | Broader source-record classification, consumer/export and lifecycle rules remain outside this review |
| Duplicate/lost append acknowledgement | Stable outbox ID is reused; exact immutable event comparison precedes source ACK | No typed append receipt or completeness/high-water token; list API exactness is not a group-wide D02 guarantee |
| Conflicting event ID | Mismatch is surfaced as relay error; source is not acknowledged | D01 durable quarantine/incident ownership and stop-retry state are not implemented; repeated scheduler attempts may revisit the pending row |
| Source ACK failure | Source ACK uses PENDING compare-and-set and is retried only after Foundation confirmation | Durable transaction-owner proof and restart-safe staged receipt recovery remain open |
| Production/common-mode failure | Source PostgreSQL transaction and Foundation append are separate | No independent witness/anchor or recovery source is established for this relay; no production durability is claimed |

## Conditions and non-claims

1. Keep the exact four action/outcome pairs fail-closed. Any future event type or outcome requires a separate D05 decision and tests.
2. Keep the current reason allowlist; do not add free text, provider payload, prompts, generated content, cost or token data without a separate D04 decision.
3. Do not treat a normal append return or resource-filtered list as typed durable proof. D02 R1/R2/R3/R5 and PostgreSQL production conformance remain open.
4. Do not retry or overwrite a conflicting immutable event. D01 durable quarantine/incident/recovery semantics remain open.
5. Keep source outbox and Foundation event systems separate; no witness coverage is inferred.

Under DEC-GROUP-003, an external AD-040 reviewer appointment or third-party assurance report is not an internal delivery prerequisite for this private Owner-operated project. Owner-led source review, adversarial analysis, test execution and formal Owner W1 acceptance remain required. This internal challenge is not independent certification. Technical failure-domain separation, durable recovery, exact-scope authorization and evidence requirements are not waived.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED. No production activation, provider use, paid usage, external outreach, deployment or phase transition is approved.
