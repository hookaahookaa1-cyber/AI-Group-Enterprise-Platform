# TIA WP-2 Source Appraisal and Evidence Sufficiency Decision

**Decision ID:** DEC-TIA-WP2-EVIDENCE-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — INTERNAL EVIDENCE-METHOD DESIGN BASELINE  
**Work:** Issue #1053; WP-2 Counterparty Capability Network  
**Authority basis:** DEC-AUTH-004; DEC-TIA-DATA-002; DEC-TIA-WP2-CAPABILITY-001; Owner Choice 1 preliminary semantic approval.

## 1. Authority and scope

The assistant records this decision from the D03 Research/source-appraisal perspective under the Owner-approved interim role-substitution authority. The assistant is not claiming a separate D03 Agent or human reviewer acted, and this is not independent assurance.

This decision establishes internal source-appraisal defaults for the initial WP-2 design. It does not certify any real counterparty, source, facility, capability, licence, certificate or legal status. It does not establish numeric freshness TTLs or authorize external source collection, persistence, transfer or provider processing.

## 2. Core rule

**Evidence suitability is proposition-specific, not a universal source ranking.**

A source may be suitable for one narrow statement and unsuitable for another. Record:
- the exact proposition being assessed;
- source identity, issuer/author and source type;
- exact source wording or a faithful extract;
- the subject, scope, location and period the source actually covers;
- publication/effective/as-of date when supplied;
- TIA observation/collection time;
- assessment time and reviewer rationale;
- limitations, conflicts, inaccessible material and missing context.

A source's authority does not extend beyond the proposition, subject, jurisdiction, scope and period it actually addresses.

## 3. Source classes and permitted evidential meaning

| Source class | May support | Does not establish by itself |
|---|---|---|
| Search result, directory, aggregator or third-party listing | Discovery lead; that a listing was observed | Identity resolution, current capability, ownership, capacity, legal status or willingness to transact |
| Company website, brochure or marketing statement | That the company publicly states/offers a named service or product | Independent performance, current availability, live capacity, equipment ownership, licensing, certification validity or authority |
| Direct company/supplier declaration or email | What the identified counterparty declared at the stated time and scope | Independent corroboration, actual stock, future performance, legal authority or binding commitment |
| Official company/business registry | Registry-held identity/status/registered particulars within the registry's remit and date | Operational activity, capability, solvency, stock, capacity, site operation or commercial willingness |
| Government, port, customs or regulator publication | The specific official record, rule, notice or status within its jurisdiction and effective period | Facts outside its remit; a legal conclusion for another jurisdiction; current operational performance unless expressly recorded |
| Manufacturer datasheet, technical specification or certificate | The manufacturer's or issuer's stated technical parameters and scope | That a supplied batch conforms, that the counterparty manufactures the item, or that a certificate remains valid beyond issuer evidence |
| Accreditation/certification issuer register or direct issuer confirmation | Issued status, scope and validity period to the extent expressly confirmed by the issuer | Broader legal eligibility, conformity of a specific shipment or service quality outside the stated scope |
| Independent inspection, audit or site visit report | Observed conditions at the named place/time and within the inspection scope | Future availability, legal title, continuous capacity, uninspected assets or performance outside the observation period |
| Shipping, customs, terminal, warehouse or transaction record | Evidence that a specific historical event/handling movement/transaction was recorded | Current capacity, present stock, future willingness, general route coverage or unrestricted service |
| Contract, appointment or authorization document | The text and parties/rights stated in that document, subject to legal review | Enforceability, current validity, authority beyond its scope, or legal effect without applicable D05 review |

No class is automatically "strongest" for all propositions. A registry may be authoritative for registration but irrelevant to actual stock; an inspection may be strong for a site observation but not for legal title.

## 4. Claim-specific appraisal rules for the six initial families

### 4.1 Goods supply / manufacture
- Distinguish manufacturer, producer, supplier, trader, exporter and distributor wording.
- A website/product catalogue supports an advertised offering, not production capacity or stock.
- A manufacturer datasheet supports the issuer's stated specification, not conformity of a particular batch.
- Output/capacity claims require the source's unit, period, location, basis and whether nominal, historical, maximum, committed or available.
- Batch conformity requires batch-specific evidence; company-level product pages do not establish it.

### 4.2 Export / import / distribution
- Preserve the exact activity and party role; do not infer that a company performs every leg because it advertises international trade.
- Historical shipping/customs documents support only the evidenced shipment/transaction and named parties.
- A country statement does not establish port, route, site or whole-country coverage.
- Market access, licence, customs eligibility and regulatory permissions are not inferred; route legal questions to D05.

### 4.3 Transport / freight services
- Distinguish carrier, freight forwarder, broker/intermediary and subcontracted performer.
- A published route/schedule supports an advertised service at the source's stated date, not guaranteed current capacity.
- A bill of lading or movement record supports a historical movement, not current availability.
- Equipment and capacity are attributed only to the party the evidence actually identifies; preserve leased/subcontracted/partner status as a sourced relationship claim.

### 4.4 Port / terminal operations
- Preserve exact port, terminal, facility and service leg; a port name does not prove terminal operation.
- Port authority or terminal operator records support only their stated operator/service/throughput propositions and periods.
- Throughput history is not current spare capacity; capacity values retain method, unit, period and site.
- Access to a terminal is not ownership or control.

### 4.5 Warehousing / handling
- Distinguish owner, operator, tenant, custodian and service provider.
- A facility page supports an advertised facility/service; inspection supports observed conditions at the visit time.
- Storage capacity, throughput and handling capacity are different measures and must not be combined.
- A warehouse operator's service claim does not prove custody or ownership of goods stored there.

### 4.6 Inspection / testing services
- A service page supports an advertised service only.
- A test report supports the tested sample/item and method stated, not every batch or product.
- Accreditation must be checked against the issuer's scope and validity record; a logo or certificate image alone is not an accreditation conclusion.
- Legal/regulatory acceptance of an accreditation or certificate remains D05's domain.

## 5. Temporal and freshness rules

No universal numeric TTL is approved.

Keep separate:
1. source publication/update time;
2. source observation/as-of time;
3. TIA collection/capture time;
4. assessment/review time;
5. issuer expiry/effective period, if any;
6. later revalidation observation and assessment.

Rules:
- Missing, ambiguous or incomparable dates mean freshness UNKNOWN.
- A recent TIA crawl does not refresh an old source statement.
- A new assessment does not create a new observation.
- Volatile values (availability, stock, capacity, schedule, current service price) require a decision-specific recheck before use in a decision that depends on currentness.
- A recheck records what was observed at that time; it does not guarantee future availability.
- Historical evidence remains historical and must not be silently presented as current.
- Legal validity periods are assessed only within D05's remit and applicable issuer evidence.

## 6. Conflict and uncertainty handling

- Preserve materially conflicting claims side by side with source, time, scope and claimant attribution.
- Do not average, silently select the newest, or overwrite a prior claim.
- Distinguish NOT FOUND, INACCESSIBLE, NOT STATED, CONTRADICTED, STALE and NOT APPLICABLE where the evidence supports that distinction.
- If the available evidence cannot resolve the proposition, the result remains UNKNOWN or CONFLICTING.
- Do not infer a negative from absence of evidence.
- A source correction or withdrawal creates a new attributable observation/assessment; do not mutate the source record or erase prior history.

## 7. Handoff boundaries

- D03 source appraisal describes evidence fitness and limitations; EMP-001 determines commercial reliance within the approved business purpose.
- D05 determines legal/regulatory interpretation and classification/privacy/retention policy within its mandate.
- D06 reviews financial measures and calculations when evidence is consumed in financial analysis.
- D02 enforces accepted technical contracts only after W1.
- A D07 opportunity stage requires its own evidence and stage controls; WP-2 capability evidence is not automatically buyer-demand or stage evidence.

## 8. Acceptance obligations

Future WP-2 acceptance must test:
1. source class is never treated as a universal confidence rank;
2. each assessment identifies the exact proposition, subject, scope, period and limitations;
3. self-declaration is not relabelled independent corroboration;
4. registry evidence is confined to registry-held facts;
5. historical transaction evidence is not converted to current capacity;
6. certificate/accreditation claims do not become legal conclusions;
7. observation, collection, publication, assessment and expiry timestamps remain distinct;
8. stale/unknown/conflicting evidence cannot be presented as verified current capability;
9. source corrections and conflicts preserve attributable history;
10. capability evidence cannot satisfy buyer-demand or D07 stage evidence without a separate relevant assessment.

No CAP test is claimed passed by this decision.

## 9. Decision

**DEC-TIA-WP2-EVIDENCE-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — INTERNAL EVIDENCE-METHOD DESIGN BASELINE.**

This decision closes the initial D03-perspective source-appraisal design defaults for the six selected families. It does not claim independent D03 review, certify sources, approve external collection/transfer, establish numeric TTLs, make legal determinations or authorize runtime implementation.
