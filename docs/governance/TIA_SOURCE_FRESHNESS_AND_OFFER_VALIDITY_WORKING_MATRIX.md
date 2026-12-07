# TIA Source Freshness and Offer Validity — Working Review Matrix

**Status:** SOURCE-MAPPED WORKING REVIEW — NO AGE THRESHOLDS APPROVED  
**Date:** 7 December 2026  
**Decision basis:** DEC-TIA-DATA-001; W0 freshness gap review  
**Scope:** TIA evidence, verification, supplier offers and commercial analysis  
**Boundary:** This document does not approve TTL values, recheck intervals, quote extensions, stale-state automation, commercial validity changes or production enforcement.

## 1. Governing rule

Freshness is evaluated by **field, source, and decision**, not by one universal age limit. Keep source publication time, observation/as-of time, collection time, assessment/review time, quote time, offer validity, and analysis time distinct. Missing or incomparable timestamps produce UNKNOWN; do not substitute a later timestamp or assume currentness. Offer expiry is separate from source staleness.

## 2. Source-backed timestamp inventory

| Record / model | Fields present in inspected source | What each timestamp means | Current enforcement observed |
|---|---|---|---|
| TIA EvidenceItem — `src/tia/evidence/models.py` | `source_published_at` (optional), `collected_at` | Publisher's stated publication time versus TIA collection time | No common age evaluator observed. |
| TIA ClaimAssessment — same file | `assessed_at` | Time a reviewer assessed the claim against linked evidence | Assessment time is stored; no automatic re-assessment trigger observed. |
| VerificationCheck — `src/tia/verification/models.py` | `reviewed_at` | Time the criterion-level verification was reviewed | `OUTDATED` is a caller-supplied outcome; service checks evidence/claim alignment and polarity, not source age. |
| Offer — `src/tia/offers/models.py` | `quoted_at`, `valid_until` (optional), `created_at`, `updated_at` | Supplier quote time; supplier-stated offer expiry; TIA record creation/update | Offer intake validates request/counterparty/evidence scope and persists the offer; no expiry rejection/enforcement observed in `OfferIntakeService.receive`. |
| CommercialAnalysisRecord — `src/tia/analysis/records.py` | `analyzed_at`; snapshot preserves offer price/currency/FX, cost components, assumptions and exclusions | Time the calculation was performed; snapshot preserves analytical inputs | Analysis validates that supplied offer equals stored offer; no `valid_until` check or source-freshness gate observed in `CommercialAnalysisService.analyze`. |
| TradeRequest — `src/tia/requests/models.py` | `created_at`, `updated_at` | Request record lifecycle timestamps | Not a source-freshness timestamp for product or buyer facts. |

The TIA evidence repository stores `collected_at`, optional `source_published_at`, and claim `assessed_at`; it is a local SQLite reference repository. It does not fetch or validate websites. The offer repository stores `valid_until` as supplied; storage is not enforcement.

## 3. Decision-specific review dimensions (no values assigned)

| Data / decision | Minimum evidence to evaluate freshness | Current disposition |
|---|---|---|
| Legal identity / registration / licence | Issuing authority, jurisdiction, registry record, effective/expiry date, retrieval time, verification reviewer and legal entity/activity context | POLICY AND RECHECK RULE OPEN — D05 |
| Counterparty operating capability / website claims | Source authority, publication/update time if available, observation/collection time, claim volatility, corroboration and decision being made | RULE OPEN — D03 proposes evidence; EMP-001 owns commercial reliance; D05 reviews legal implications |
| Product quality / certificate / technical specification | Issuer, document/version, lot/product scope, issue/expiry/effective dates, test/inspection date, source terms and target decision | RULE OPEN — D03 source quality; D05 regulatory fields; EMP-001 commercial use |
| Supplier offer / price / quantity / terms | Supplier quote time, explicit `valid_until`, source communication, price/currency/unit/quantity basis, Incoterm/version, delivery/payment terms and decision time | Offer validity policy OPEN — EMP-001 commercial owner; D06 financial interpretation |
| Source evidence / claim assessment | Source publication time, observation/as-of time where stated, collected time, assessment time, conflicting sources and source access/licence terms | RULE OPEN — D03 methodology; domain owner decides use |
| Landed-cost / margin comparison | Underlying offer validity and freshness, dated FX source/rate, cost-component observation dates, assumptions and analysis time | RULE OPEN — D06; analysis timestamp alone does not refresh inputs |

No duration, age band, expiry extension or default threshold is supplied by this matrix.

## 4. Required state and decision behavior to specify

Before implementation, the policy/contract must define:
- **FRESH / ACCEPTABLE FOR DECISION:** only where the applicable source/field/decision rule is known and satisfied.
- **STALE:** an approved threshold or explicit issuer expiry has been exceeded for the relevant decision; preserve historical value and reason.
- **UNKNOWN:** required timestamp, source, policy or comparability is missing; do not present as current.
- **CONFLICTING:** materially inconsistent sources or validity assertions exist; retain both and require resolution.
- **EXPIRED OFFER:** supplier's explicit offer validity has elapsed; this is not interchangeable with STALE evidence.
- **RECHECK REQUIRED:** policy trigger reached, source changed, material decision changed, or reviewer identified a conflict.

These are review terms, not an approved enum migration or state-machine change. Existing `OUTDATED` values remain caller-supplied until an approved evaluator exists.

## 5. Acceptance scenarios required before production use

1. Missing publication/observation time yields UNKNOWN, not a fabricated date or automatic fresh state.
2. Publication time and collection time remain distinct; a recently collected old source is not treated as newly published.
3. A new claim assessment does not refresh the underlying source timestamp.
4. An expired offer is excluded from current offer selection even if its source evidence is otherwise recent, after an approved expiry policy is implemented.
5. A non-expired offer can still be unusable for a decision if its source/price/specification evidence is stale or conflicting under the approved rule.
6. A new analysis timestamp does not refresh the offer, FX or cost-component inputs.
7. Revalidation creates an attributable assessment/version; it does not silently overwrite the prior observation or quote.
8. Boundary-time, timezone, date-only, missing-expiry and malformed timestamp behavior is explicit and tested.
9. A policy change is versioned; historical decisions retain the rule/version and source evidence used.
10. Read/analysis paths fail closed or return explicit UNKNOWN/STALE/EXPIRED/CONFLICTING states when required freshness evidence cannot be established.

## 6. Approval and implementation sequence

- D03 proposes source hierarchy and evidence quality/recheck triggers by source family.
- D06 proposes the financial input dependencies for FX, cost components, offers and margin decisions.
- D05 reviews legal/regulatory source validity, jurisdiction, privacy/retention and any statutory effective/expiry implications.
- EMP-001, as temporary TIA commercial Data Owner, decides business reliance, offer-validity handling and decision-specific commercial risk within the Owner's reserved-authority boundary.
- D02 specifies a provider-neutral evaluator and integration points only after policy approval; tests cover boundaries and audit behavior.
- D04 advises on lifecycle/versioning only for published knowledge derivatives.
- Any policy thresholds, quote extension, supplier contact or commercial commitment remains subject to the applicable authority and Owner approval.

**Disposition:** Source fields and current enforcement gaps are mapped; freshness thresholds, expiry policy and automatic enforcement remain OPEN. No TTL, validity extension, commercial authority, permission or production behavior is approved.
