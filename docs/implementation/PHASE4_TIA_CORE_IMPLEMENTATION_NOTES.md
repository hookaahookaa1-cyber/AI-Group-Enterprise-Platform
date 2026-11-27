# Phase 4 — TIA Core Commercial Systems: Implementation Notes

**Status:** In progress.  
**Business model:** Trade Facilitator & Commercial Intelligence System.  
**Implementation mode:** Provider-neutral reference implementation; no production deployment or external provider activation.

## 1. Scope derived from the approved Implementation Master Blueprint

Phase 4 builds the TIA core commercial capabilities:
- Trade Request Management.
- Discovery and external Counterparty Registry.
- Website Intelligence and source Evidence.
- Criterion-level Verification and Risk/Eligibility review records.

The TIA logical responsibilities are Request Manager, Discovery, Website Intelligence, Verification, and the shared orchestration/application boundary. These are cohesive modules within the modular monolith, not mandatory separate deployable services or separate AI agents.

## 2. Implemented reference modules

| Capability | Package | Current reference behavior |
|---|---|---|
| Trade Request | `tia.requests` | Business-scoped immutable request records, product requirements, completeness checks, lifecycle transitions, SQLite adapter, optimistic concurrency |
| Counterparty Registry | `tia.companies` | External buyers/suppliers/manufacturers/etc. kept distinct from Group-owned Company/Business records; exact deterministic duplicate prevention by normalized name and country within Business |
| Discovery ingestion | `tia.discovery` | Provider-neutral adapter contract, sourced candidate ingestion, idempotent retry duplicate suppression |
| Source Evidence | `tia.evidence` | URL/source/time/context/observation provenance, support/contradict/neutral polarity, explicit evidence classifications and assessment rationale |
| Website Intelligence | `tia.website_intelligence` | Provider-neutral inspection contract and evidence persistence; safe adapter requirements documented |
| Verification | `tia.verification` | Criterion-level review linked to same-Business, same-counterparty evidence; outcome/polarity consistency checks |
| Trusted application boundary | `tia.application` | Foundation-issued context, Owner-governed exact Business permissions, actor derivation, protected operations and audit events |

## 3. Security and data boundaries

- Every TIA business record is tied to an exact Group/Company/Business scope; TIA request, counterparty and evidence repositories filter by Business.
- External counterparties are not confused with the Group's own registered businesses or legal entities.
- TIA application operations must use the Foundation trusted request context and active Owner-governed permission catalogue, role mapping and individual scoped grant.
- Permission names are not automatically seeded or granted. A production permission rollout requires explicit Owner-governed catalogue activation and grants.
- Discovery and website adapters must respect source terms, avoid authentication/CAPTCHA circumvention, and implement redirect/SSRF protections and bounded retrieval.
- Evidence classification and verification outcomes are recorded with rationale and evidence links; newly ingested sources do not automatically promote or downgrade a prior assessment.
- A website statement does not by itself establish legal identity, factory capability, export eligibility, certification validity, sanctions status or destination-market access.

## 4. REQ-0001 reference profile

The test profile follows the approved Blueprint:
- Crude Fish Oil — Food-Grade Raw Material.
- Buyer First.
- Target countries: Peru, Morocco and Mauritania.
- Annual target quantity: approximately 30,000 tonnes.
- Trial lot: 500–1,000 tonnes.
- Destination ports: Shenzhen and Shanghai.
- Quality fields: EPA+DHA minimum 25%; FFA maximum 10%; volatile moisture maximum 0.2%; insoluble impurities maximum 0.2%.
- TOTOX remains an explicit buyer clarification; no value is invented.
- The permanently removed condition is not represented in the model or tests.

The reference profile is test data, not a live buyer-confirmed specification or verified market opportunity.

## 5. Integrated verification evidence

The Phase 4 integration scenario uses deterministic fake adapters to exercise:
1. Trusted, scoped request creation.
2. Request completeness and transition to In Discovery.
3. Discovery candidate ingestion with source provenance and duplicate suppression.
4. Counterparty registration in the exact Business scope.
5. Website inspection result persistence as source evidence.
6. Criterion-level verification tied to the same counterparty and Business.
7. Audit evidence for the major business operations.

This validates internal contracts and the end-to-end software path. It is not evidence that a real supplier was discovered or verified.

## 6. Deferred items and production exclusions

- No live Search provider, external registry API, browser runtime or crawling provider has been selected or connected.
- No production identity provider, Owner enrollment, MFA, production HTTP middleware or live Telegram integration.
- No production database, object storage, malware scanning, encrypted remote backup, monitoring service or deployment.
- No automated legal, sanctions, export-control, GACC, customs or certification determination.
- No RFQ dispatch, commercial outreach, offer intake, offer comparison, landed-cost/margin workflow or binding commercial activity; these belong to Phase 5 and later.
- No provider billing, paid services or external commitments.

## 7. Acceptance boundary

Phase 4's provider-neutral software core can be accepted when the integrated request-to-sourced-candidate-to-evidence-to-verification contract passes CI and the remaining live-source limitations are explicitly retained as launch prerequisites. A real discovery demonstration requires an approved source/provider and a lawful, terms-compliant retrieval path. A fake adapter test must never be presented as live research.

---
**End of Phase 4 implementation notes**
