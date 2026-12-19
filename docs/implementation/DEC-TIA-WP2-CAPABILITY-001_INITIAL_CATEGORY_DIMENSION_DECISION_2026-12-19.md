# TIA WP-2 Initial Capability Vocabulary and Minimum Dimension Decision

**Decision ID:** DEC-TIA-WP2-CAPABILITY-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — PRELIMINARY COMMERCIAL DESIGN BASELINE ONLY  
**Work:** Issue #1053; WP-2 Counterparty Capability Network  
**Related:** DEC-TIA-WP3-INTAKE-001; Owner Choice 1 preliminary WP-2 semantic approval; DEC-TIA-DATA-002; DEC-AUTH-004; W1/#521.

## 1. Authority and scope

The assistant makes this bounded internal commercial-domain decision as the Owner-delegated interim decision surrogate, considering the EMP-001 commercial Data Owner, D03 source/evidence, D05 legal/governance, D06 financial and D02 technical-custody perspectives under DEC-AUTH-004.

This is one attributable assistant decision-surrogate action, not separate departmental approvals or independent assurance. It does not claim legal/professional sign-off. The Owner's reserved authority remains unchanged.

The decision establishes a preliminary category/dimension baseline for WP-2 pilot design. It is not a final enterprise taxonomy, controlled runtime vocabulary, data schema, field catalogue, API, permission, migration, persistence or production authorization.

## 2. Initial capability families selected

Select the following six families for the initial TIA pilot design:

1. **Goods supply / manufacture**
2. **Export / import / distribution**
3. **Transport modes / freight services**
4. **Port / terminal operations**
5. **Warehousing / handling**
6. **Inspection / testing services**

These families cover the commercial capability questions arising from the approved pilot archetypes (crude fish oil cross-trade, Egyptian coal export and Polish apples import) without implying that a named counterparty has any capability.

### Deferred from the initial slice

- Insurance, brokerage, agency and other intermediary/specialist services.
- Legal representation, authorized signatory, exclusive partner, beneficial ownership, custody and other rights-bearing relationship assertions.
- Any category whose primary meaning is a regulated legal status, market-access conclusion, licence or certification validity.

These may be considered later through a separately bounded design decision. The initial list is not exhaustive and does not create a new legal or regulatory taxonomy.

## 3. Category-specific minimum dimensions

The following are conceptual information requirements only. A dimension is recorded only when the source/evidence supports it; otherwise it remains UNKNOWN, unresolved or not applicable. These are not mandatory database columns.

| Family | Minimum dimensions to preserve when stated |
|---|---|
| Goods supply / manufacture | Exact activity (manufactures, supplies, trades or exports); product/service reference only if resolved; original product wording; grade/form/specification; named site if stated; stated output/capacity value with original unit, period and basis; limitations and operating conditions; source and relevant times. |
| Export / import / distribution | Exact activity and party performing it; goods/product wording or resolved reference; source-stated origin/destination precision; named port/site/route only if explicit; market/territory statement as a claim, not legal market access; restrictions, conditions and period. |
| Transport / freight services | Transport mode; exact service leg/activity; source-stated route, ports and sites; cargo/material restrictions; equipment/resource claim and actual attributed party; schedule/lead-time statement; capacity value, unit, time basis and location if stated; conditions and source times. |
| Port / terminal operations | Exact named port/terminal/site; exact service performed; cargo restrictions; equipment/facility claim and attributed operator; throughput/capacity value, unit, period and method if stated; observation/effective times and conditions. |
| Warehousing / handling | Named facility/site; exact service type (storage, handling, loading, packing or throughput); cargo compatibility/constraints; capacity distinguished as storage vs throughput with unit and period; operator vs owner/custodian attribution kept separate; source times and conditions. |
| Inspection / testing services | Exact service scope; test/inspection method or standard exactly as stated; named facility/location; service provider identity; certificate/accreditation statement and issuing source as a claim only; stated scope and validity period; evidence/review status. No legal/accreditation validity conclusion is inferred. |

## 4. Common assertion envelope

For every category, the future capability assertion must preserve, where available and supported:
- existing CounterpartyProfile reference and exact Group/Company/Business scope;
- capability family and activity, separate from CounterpartyRole;
- exact original source wording and unresolved classification;
- optional Product/Service reference only where identity is resolved;
- evidence/source references and source identity;
- publication/update, observation/as-of, collection, assessment/review and explicit expiry times as distinct meanings;
- geography at source precision; no inferred country/port/route/site coverage;
- independent dimension values with original units, periods, basis, location and attribution;
- conditions, exclusions, conflicts, unknowns, version and supersession history.

No universal numeric freshness TTL, confidence score, capacity conversion, aggregation or profile-wide VERIFIED status is selected.

## 5. Source and assessment rules from the D03 perspective

For design purposes, evidence is evaluated against the exact claim:
- A company website or directory may evidence that a statement was published by that source; it does not independently prove operational performance, equipment ownership, live capacity, current availability, licensing or authority.
- An issuer/registry is authoritative only for the specific proposition, subject, scope and period it actually records.
- A supplier statement may support what the supplier declares, but remains self-declared unless independently corroborated.
- A certificate/logo/badge is not proof of validity, scope or accreditation without the relevant issuer evidence and applicable review.
- A subcontractor, carrier, warehouse operator or other third party's resource is not attributed to the counterparty unless the relationship and resource attribution are evidenced.
- Conflicting, inaccessible, stale, ambiguous or incomparable sources remain CONFLICTING / UNKNOWN / RECHECK REQUIRED as appropriate; no positive or negative inference is manufactured.

These are internal evidence-design defaults, not a claim that D03 independently reviewed or certified the source methodology. No numeric source threshold or universal ranking is set.

## 6. D05 and D06 boundaries

**D05 / Legal & Governance**
- Licence, certification validity, legal agency, authority to bind, regulated activity, legal eligibility, customs/legal market access, rights and obligations are not concluded by this capability model.
- The model may preserve a source claim and mark legal review required.
- Field-level classification, legal basis, privacy, permitted purpose, retention, legal hold, deletion, source rights and transfer policy remain subject to D05 policy authority and any Owner-reserved decision.
- No legal or professional opinion is created by this record.

**D06 / Finance & Administration**
- Capacity/throughput values may be used in commercial research only with original units, period, location and basis preserved.
- Financial calculations must not aggregate incomparable measures or treat stated capacity as available, committed, stock, offer quantity, revenue or actual cost.
- Financial measurement and actual ledger/commitment records remain separate. No fee, commission, payable, invoice or revenue is inferred.

## 7. Technical and implementation boundary

- Attach future capability assertions to the existing CounterpartyProfile identity; do not create a second counterparty master.
- Reuse EvidenceItem, ClaimAssessment and VerificationCheck only where their subject/claim semantics fit; do not create a parallel evidence repository.
- Keep capability assertion, availability, stock, Offer, legal authority and D07 opportunity as separate concepts.
- D02 remains technical Data Custodian. No schema, table, repository, API, permission, migration, matcher, ranking or runtime write is authorized.
- W1/#521 remains OPEN / BLOCKING. No persistence or activation until accepted W1 controls and relevant policy decisions exist.
- CAP-001–CAP-024 remain acceptance inputs; none is passed by this decision.

## 8. Acceptance obligations

Future integrated WP-2 acceptance must prove:
1. only the six selected initial families are treated as in-scope for the first pilot design; deferred families are not silently mapped into them;
2. source wording and unresolved category remain preserved;
3. category-specific dimensions are optional when unsupported and never fabricated;
4. role, capability, availability, stock, Offer and legal authority remain separate;
5. capacity values retain unit, period, basis, location, source and attribution; incompatible values are not aggregated;
6. site/port/route geography is not generalized beyond evidence;
7. source claims and assessments remain claim/dimension/scope/time-specific;
8. conflicting/stale/unknown evidence is retained without false promotion;
9. legal/certification assertions remain claims pending applicable D05 review;
10. exact-scope access, audit, persistence, idempotency and recovery pass the W1 integrated controls before runtime acceptance.

No test was run and no CAP case is marked passed by this decision.

## 9. Decision

**DEC-TIA-WP2-CAPABILITY-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — PRELIMINARY COMMERCIAL DESIGN BASELINE ONLY.**

This decision closes the initial category-family and conceptual minimum-dimension selection for design work. It does not close specialist policy, source-right, legal, technical-custody, W1, W7, production or integrated acceptance gates.

The Owner may accept, reject or override this internal decision under the existing delegation record. No Owner response is required for routine continuation within the stated scope.


## 10. Pure domain implementation follow-through — 2026-12-19

The six selected capability families are represented by the pure immutable model in `src/tia/capabilities/models.py` under `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`. This does not create a taxonomy registry, database schema, repository, API, permission, matcher or ranking system. The model preserves original source wording/dimension values and defaults assessment to UNASSESSED. The focused tests passed in TIA Operational Acceptance run 50401037348 at head `f82d6771e40bc4095afcbd97d0cc8be6cf132467`; CAP-001–CAP-024 remain NOT PASSED as integrated acceptance.
