# Appendix B — Group Intelligence, Opportunity Creation & Evidence-Led Commercial Value

**Document type:** Strategic and architectural alignment appendix  
**Status:** Owner-confirmed strategic and architectural direction; documentation alignment increment dated 10 December 2026  
**Date:** 10 December 2026  
**Applies to:** AI Group Core, all Group Companies/Businesses, and TIA as the first operating business  
**Primary existing authority:** DEC-GROUP-004 — Group Intelligence Authority & Opportunity Intelligence  
**Related authorities:** DEC-GROUP-005; DEC-TIA-DATA-001; AD-003, AD-018, AD-019, AD-021, AD-023, AD-024, AD-025, AD-027, AD-030, AD-036, AD-038, AD-041, AD-066 and AD-073  
**Execution rule:** Preserve the existing W0–W7 sequence and the TIA-after-W7 gate. This appendix creates no new department, employee, architecture ID, standalone engine, implementation phase, production permission or external-action authority.

---

## 1. Purpose and governing principle

AI Group is intended to use large and diverse bodies of information not merely to answer questions or find opportunities already advertised by the market, but to build a reliable, continuously improving understanding of commercial reality and use that understanding to **discover, combine, formulate and help create new commercial opportunities**.

The Group must therefore be treated as an evidence-led commercial intelligence and opportunity-development system.

Its value is not the volume of collected data by itself. Its value comes from the ability to:

1. Acquire relevant information from lawful, permitted and appropriately governed sources.
2. Normalize, classify, organize, deduplicate and connect that information across domains and Group businesses.
3. Preserve source provenance, ownership, context, timestamps, versions, verification state, uncertainty and contradictions.
4. Understand entities, products, services, demand, supply, capabilities, relationships, locations, constraints, capacity, costs and outcomes as connected commercial facts.
5. Identify existing opportunities and infer previously unrecognized needs, complementarities, inefficiencies and potential exchanges.
6. Test those hypotheses against evidence, feasibility, economics, legal constraints and operational capability.
7. Turn qualified findings into traceable opportunity cases and route them to the appropriate Group company, department or TIA workflow.
8. Learn from actual outcomes so future research, matching, risk assessment and recommendations improve without rewriting source records or overgeneralizing from isolated events.

**Core principle:** AI Group must not only search for opportunities in the market; it must use verified and appropriately qualified knowledge to discover combinations of needs and capabilities from which new opportunities can be developed.

“Create an opportunity” means identify and validate a plausible value-creating arrangement between parties, resources, needs or capabilities. It does not mean fabricate demand, claim that an unverified inference is fact, contact parties without authorization, or commit the Group to a transaction.

## 2. Two complementary opportunity modes

The platform must support both modes through shared capabilities and governed workflows.

### 2.1 Demand-led opportunity discovery

Start from an expressed or observed need, such as a buyer request, procurement requirement, tender, service request, production shortage, distribution requirement or logistics need.

The system structures the need, identifies suitable products/services and capable counterparties, verifies relevant claims, compares alternatives and assesses commercial feasibility.

This remains the default discipline for TIA demand-driven work: buyer/request requirements are clarified before matching and commercial analysis.

### 2.2 Capability-led opportunity creation

Start from a discovered capability, resource, market gap, regional advantage, underused capacity, supplier offer, service-provider capability or other evidence-backed signal.

The system asks:
- Who may need this capability or resource?
- Which industries, products, locations or business activities could use it?
- Is there evidence of unmet or underserved demand?
- Can multiple capabilities be combined into a more useful offer?
- What constraints, costs, timing, permissions and commercial terms would determine feasibility?

Capability-led discovery complements demand-led commerce. It does not bypass evidence, buyer clarification, provider verification, legal review or commercial feasibility.

### 2.3 Hybrid opportunity construction

The strongest opportunities may emerge by combining both modes: an existing demand signal may be matched with a capability that was not originally marketed for that use, or several separate resources may be combined into a new service proposition.

The system must preserve the distinction between:
- a directly observed market request;
- an existing supplier/provider offer;
- an inferred unmet need;
- a proposed match;
- a validated commercial opportunity;
- an approved transaction or commitment.

## 3. The Group Intelligence information foundation

The Group Intelligence capability must build on existing Group and business records. It must not create parallel masters or duplicate departmental systems of record.

### 3.1 Information domains to connect

As relevant to the authorized purpose, the intelligence layer should be able to relate:

- Companies, legal entities, counterparties, buyers, suppliers, manufacturers, importers, exporters, distributors, brokers and service providers.
- Products, services, specifications, grades, intended uses, industries and relevant classifications.
- Demand, requests, tenders, recurring needs, buying patterns and market signals.
- Offers, quotes, prices, quantities, currency, Incoterms, validity, payment, delivery and contractual terms.
- Provider capabilities, service categories, geographic coverage, operational limits, capacity, equipment and service performance.
- Inventory and third-party stock observations, with explicit separation of stock owner, physical custodian, location and any allocation/sale authority.
- Transport, freight, shipping, handling, customs clearance, inspection, insurance, storage, warehousing, distribution and other logistics services.
- Facilities, routes, ports, locations, lead times, schedules and operational constraints.
- Costs, landed cost, taxes/duties where verified, margins, cash requirements, transaction economics and realized financial outcomes.
- Relationships, introductions, contractual rights, agency/brokerage roles, commissions and other remuneration arrangements.
- Research, source documents, claim assessments, verification history, corrections, disputes and institutional lessons.
- Group/company capabilities, workforce competencies and operational availability where relevant and lawfully accessible.

This is a domain coverage target, not a claim that every data source, record type or live integration is already implemented.

### 3.2 Canonical ownership and reuse

- The originating Company or Business remains accountable for its source records and transactions.
- Existing Group systems remain the systems of record for their respective domains.
- TIA remains responsible for trade-specific commercial records and workflows.
- D07 owns the Group opportunity pipeline and coordinates cross-company opportunity synthesis.
- D03 supports research methods, external-source appraisal and evidence quality.
- D04 curates institutional knowledge, reusable findings and lessons.
- D02 owns technical data access, integration, search and security enforcement.
- D06 evaluates costs, margins, unit economics and realized financial impact.
- D05 governs legal, regulatory, privacy, contractual and classification constraints.
- D01 and relevant operating businesses validate operational capacity and execution feasibility.
- Other departments contribute their domain-specific intelligence when relevant.

Group Intelligence is a governed analytical capability, not a new department or an independent parallel database of commercial truth.

### 3.3 Provenance and version history

Every material fact or derived assertion must retain, where applicable:

- Original source and source record/evidence reference.
- Originating Company, Business, Agent or provider.
- Collection, observation, publication and verification timestamps as distinct fields where available.
- Exact subject, claim and relevant context.
- Verification state and the evidence supporting or contradicting the claim.
- Confidence/rationale and known limitations.
- Version, correction, supersession and dispute history.
- Applicable scope, classification and permitted-use restrictions.

Corrections must append or version the record; they must not silently erase the prior history. A source's publication date must not be confused with the date the system observed or verified it.

### 3.4 Facts, claims, inferences and hypotheses

The platform must explicitly distinguish:

1. **Verified fact:** supported to the required standard by the recorded evidence.
2. **Corroborated claim:** supported by multiple relevant sources, while retaining source limitations.
3. **Unverified claim:** asserted by a source but not adequately checked.
4. **Conflicting evidence:** relevant sources disagree or the evidence is materially inconsistent.
5. **Inference:** a reasoned conclusion derived from facts, with its reasoning and assumptions recorded.
6. **Hypothesis:** a possible market need, match or opportunity requiring further validation.
7. **Prediction or estimate:** a forward-looking value with methodology, assumptions and uncertainty.
8. **Recommendation:** a proposed action based on the above, not itself proof or authorization.

A numerical confidence score must not create false precision. Confidence should be explainable and, where useful, separated by dimension: identity, capability, availability, price, timing, legal eligibility, source freshness and commercial feasibility.

## 4. From information to opportunity

The shared capability should support the following logical lifecycle. These are functional stages, not a proposal to create one microservice per stage.

### Stage 1 — Acquire and reuse

Search existing Group knowledge and records before repeating external research. Retrieve only the additional information that is missing, stale, conflicting or contextually different. Use approved sources and provider adapters; preserve access terms, collection limits and data-classification constraints.

### Stage 2 — Normalize and resolve

Normalize names, identifiers, products, service categories, units, currencies, locations, dates and commercial terminology. Resolve duplicate or related entities cautiously. Preserve aliases and original source wording. Do not merge two parties merely because their names are similar.

### Stage 3 — Build the relationship context

Connect relevant entities and records through evidenced relationships such as:
- buys/sells/manufactures/distributes;
- offers/requests/provides/uses;
- owns/custodies/operates/leases;
- serves/covers/transports/stores/handles;
- located in/ships through/serves;
- contracted with/introduced by/represented by;
- has capacity/has demand/has availability;
- performed/delayed/fulfilled/failed/was disputed.

Each relationship must have a source, scope, time context and verification state. A graph or relationship index may be a useful implementation technique, but it must not become an ungoverned duplicate system of record.

### Stage 4 — Detect signals and gaps

Identify signals such as:
- recurring or unmet demand;
- demand without a verified capable provider;
- capable providers without known customers or adequate utilization;
- product/service availability in a market with evidence of potential demand;
- geographic, timing, quality, volume or regulatory gaps;
- excessive cost, long lead time, poor reliability or limited service coverage;
- complementary capabilities held by different Group companies or external partners;
- repeated transaction friction that suggests a new service or bundled offer;
- changes in prices, capacity, regulation or market conditions that may create a temporary window.

A signal is not yet an opportunity. The system must state what was observed, what was inferred and what remains unknown.

### Stage 5 — Generate candidate combinations

The system may propose combinations of:
- one demand source with one or more suppliers/providers;
- one capability with one or more possible demand segments;
- several providers or transport modes across a multi-leg service;
- Group and external capabilities in one coordinated offer;
- a recurring need aggregated across multiple lawful, compatible requests;
- a service bundle combining transport, storage, handling, clearance, inspection or distribution;
- a commercial relationship that reduces cost, time, risk or unused capacity.

Candidates should be explainable: why these parties/resources were matched, which evidence supports the fit, what assumptions remain, and which alternative combinations were considered.

### Stage 6 — Validate feasibility and economics

Before a candidate becomes a qualified opportunity, evaluate as applicable:
- product/service suitability and specification fit;
- verified demand and customer/buyer identity where required;
- provider identity, capability, service coverage and operational limits;
- real availability/capacity and the date/time to which it applies;
- total cost, not only headline price;
- route, mode, schedule and handoff compatibility;
- delivery time, reliability, quality and service history;
- taxes, duties, customs, licensing and regulatory requirements using authoritative evidence;
- insurance, contractual terms, payment risk and counterparty risk;
- margin, commission/remuneration basis, cash-flow exposure and downside cases;
- data freshness, missing information and contradictory evidence.

Do not infer that a vehicle, vessel, warehouse or production line is empty or available merely from its movement, location, schedule or apparent inactivity. Such a conclusion requires direct operational evidence or must remain explicitly labeled as an uncertain hypothesis.

### Stage 7 — Create an opportunity case

A candidate that passes the applicable qualification criteria should become a traceable opportunity record in the existing D07 opportunity pipeline or the appropriate existing TIA commercial workflow.

The case should include:
- opportunity statement and proposed value;
- demand/capability origin and opportunity mode;
- parties, products/services, locations and relevant relationships;
- evidence and source lineage;
- verified facts, claims, assumptions, hypotheses and unknowns;
- feasibility, cost, margin and scenario analysis;
- legal/operational/security risks and required reviews;
- alternatives and reasons for ranking;
- accountable business owner and responsible departments;
- next validation action, deadline/urgency and decision gate;
- potential transaction/relationship type, TIA role and proposed remuneration basis where applicable, without implying an earned or approved fee.

### Stage 8 — Route, negotiate and execute under authority

Route qualified opportunities to the correct operating business and existing workflows. TIA may facilitate sourcing, provider selection, RFQs, offer comparison, negotiation support, brokerage or other approved commercial coordination according to its approved role.

Research, drafting and analysis do not themselves authorize external contact, RFQ dispatch, offer issuance, contract signature, order acceptance, spending, payment or any binding commitment. Each action remains subject to its own authority and approval gate.

### Stage 9 — Capture outcomes and learn

Where an opportunity is pursued, record the actual result: response, quote, negotiated price, validity, service fulfillment, delivery, quality, delay, claim, cost, revenue, commission and customer outcome as applicable.

Feed verified outcomes into versioned institutional knowledge and future recommendations. Preserve sample size, context, counter-evidence and limitations. Do not convert a single transaction into a universal provider rating or silently modify source transactions.

## 5. Illustrative opportunity-creation example

A logistics example demonstrates the principle but does not limit it to logistics.

Suppose the Group has evidence that:
- a transport provider serves a particular corridor;
- another party has a shipment requiring movement on a compatible return leg;
- a warehouse or handling provider has suitable capacity near the destination;
- a distributor has a time-bound requirement in the same area.

The system can propose a coordinated service combining transport, storage/handling and distribution. It should then verify actual vehicle availability, cargo suitability, route permissions, timing, capacity, prices, insurance and the commercial parties' authority. If the evidence is incomplete, it should identify the exact missing confirmations rather than claim that the provider is empty or available.

The opportunity may create value by improving utilization, reducing total cost or serving demand that no single party had previously assembled into one offer. The same method applies to sourcing, manufacturing, distribution, trade, procurement, inspection, insurance, customs services, market entry and other lawful commercial activities.

## 6. Continuous intelligence and freshness

The intelligence layer must be adaptive rather than a static directory.

- Reuse valid existing evidence and avoid unnecessary repeat research.
- Refresh evidence according to source type, field, volatility, decision impact and source-specific validity—not a single invented universal time-to-live.
- Distinguish a source that has become old from a claim that has been disproven.
- Expire or suspend reliance on quotes/offers when their recorded validity has elapsed, according to an approved policy.
- Track source/provider health, retrieval failures, access restrictions and coverage gaps.
- Preserve historical snapshots so the system can explain what was known when a decision was made.
- Record why a refresh was triggered and whether it changed the conclusion.
- Do not automatically contact a supplier or counterparty merely because information is stale; external re-verification follows the applicable communication workflow and approval.

## 7. Learning and opportunity quality

Learning must be based on recorded evidence and actual outcomes, not on unreviewed model-generated conclusions.

Examples of useful learning include:
- which source types were reliable for a particular fact;
- how often quotes remained valid until decision time;
- provider response and fulfillment patterns by service, route and period;
- actual versus quoted cost and delivery time;
- recurring demand patterns and seasonality;
- reasons opportunities failed or were rejected;
- which combinations produced measurable value.

Learning records must retain context, time window, number of observations, confidence, contrary evidence and known limitations. Recommendations may evolve as evidence accumulates; original facts, contracts, offers and transactions must not be rewritten by the learning process.

## 8. Governance and safety boundaries

1. Cross-company analytical access is available only through the dedicated, authenticated, purpose-bound Group Intelligence Authority defined by DEC-GROUP-004 and only after its W1 authorization, audit and evidence controls are implemented and accepted.
2. Ordinary Company Agents remain subject to their own exact Company/Business scope. The Group Intelligence exception must not become general cross-company access.
3. Source ownership, confidentiality, privacy, legal privilege, government/security restrictions and provider terms remain binding. Where raw content cannot be accessed or shared, use the maximum lawful permitted facts, provenance and appropriately redacted/derived evidence.
4. Analytical read access does not grant source-record mutation, deletion, external communication, procurement, RFQ dispatch, offer issuance, order acceptance, contracting, payment or spending authority.
5. Commercial opportunity creation must remain lawful and civilian. Restricted parties, prohibited goods/services, sanctions, export controls, licensing and jurisdictional requirements require appropriate checks and human/legal review.
6. Any material uncertainty, conflicting evidence, unusual urgency, regulated product, sensitive destination or high-impact transaction must be escalated to the responsible human authority and qualified reviewer.
7. No external provider may receive confidential Group information unless the applicable data classification, transfer authority, provider approval and security controls permit it.
8. A model-generated match or opportunity is a candidate for review, not a factual claim, legal opinion, approved business case or binding offer.

## 9. Existing architecture ownership — no duplicate engine

This appendix is implemented through existing architecture and ownership boundaries:

| Existing owner / capability | Responsibility in this vision |
|---|---|
| Group Core / AD-003, AD-018, AD-036, AD-038, AD-041 | Shared records, knowledge/evidence, provenance, access/audit and governed operational context |
| Group Intelligence Authority / DEC-GROUP-004 | Purpose-bound cross-company analytical read and relationship/opportunity intelligence |
| D07 Strategy & Business Development / AD-019 | Group opportunity lifecycle, strategic fit, cross-company synergy synthesis and portfolio oversight |
| D03 AI Research | External research, market signals, source appraisal and research methods |
| D04 Learning & Knowledge | Institutional memory, knowledge curation, freshness and lessons learned |
| D02 Technology & AI Systems | Data integration, search, identity enforcement, provider adapters, technical audit and security |
| D06 Finance & Administration | Landed cost, unit economics, margin, sensitivity and realized benefit |
| D05 Legal & Governance | Classification, privacy, legal/regulatory, contractual and compliance constraints |
| D01 Operations & Organizational Management | Operational capacity, process feasibility, execution handoffs and performance |
| Relevant operating businesses, including TIA | Domain-specific records, provider/customer relationships and approved commercial execution |

No new “Opportunity Engine”, “Logistics Demand Radar”, “Contract & Entity Intelligence Agent”, department, employee, parallel opportunity register or duplicate product/counterparty master is proposed. New data sources and use cases should feed the existing governed intelligence, evidence, relationship and opportunity workflows.

## 10. Repository alignment review — 8 December 2026

This is a bounded review of the live repository state and source paths inspected for this appendix. It is not a full code audit, production-readiness certification or proof that all repository paths and runtime compositions were exhaustively inspected.

### 10.1 Existing foundations that already align

- **DEC-GROUP-004 is already approved.** It establishes the dedicated Group Intelligence Authority and Group-wide Opportunity Intelligence & Synergy capability, including cross-company underlying business-data access for a recorded analytical purpose, provenance, version history and learning from actual outcomes.
- **D07 already has a typed opportunity lifecycle.** The inspected Strategy models/service and W0 source register show a Discovered → Research → Qualified → Business Case → Owner Review → Approved/Active/Won/Lost/Rejected lifecycle, source/evidence references, versioning and authorization/evidence checks. This is the existing Group opportunity pipeline; do not create another one.
- **D03 and D04 already have defined complementary roles** for research/source appraisal and institutional knowledge/learning.
- **TIA already has demand-led commercial foundations**, including trade requests, discovery candidate ingestion, counterparty records, evidence/claim assessment, verification, RFQ/offer analysis and commercial facilitation reference workflows.
- **TIA's business vision already includes demand-led and capability-led commerce.** The approved Group/TIA Vision Baseline expressly treats capability-led discovery as a complement to Buyer First demand-led work.
- **Provider-neutral integration, Company scopes, audit and approval boundaries** are established architectural principles. They should be reused rather than replaced.

### 10.2 Material gaps already recorded in repository evidence

1. **Group Intelligence runtime is not implemented.** W0's source register and exit checklist state that the dedicated cross-company Group Intelligence principal, discovery index and cross-company TIA-to-D07 feed are not yet implemented. Existing Knowledge/Strategy reads remain scoped; W1 must establish purpose binding, exact source access, classification, provenance, complete enumeration and durable audit.
2. **Opportunity pipeline is not yet fed end-to-end by Group Intelligence.** D07's opportunity record/service exists, but the inspected evidence does not prove a complete flow that discovers and connects relevant source records across companies and creates evidence-backed opportunity candidates in the D07 pipeline.
3. **TIA capability-led intake and commercial domain coverage remain incomplete.** Open Issue #1053 identifies missing canonical Product/Service identity and taxonomy, typed counterparty capabilities/service coverage, capability-led intake that does not require a fabricated buyer request, and explicit opportunity-level transaction/relationship/TIA-role/rights/remuneration modeling.
4. **Freshness and offer-expiry enforcement remain open.** Repository working matrices state that timestamps and manually assigned OUTDATED states exist, but no common field/source/decision-aware freshness evaluator or offer-expiry enforcement was found in the inspected services.
5. **Third-party inventory/capacity evidence is incomplete.** The W0 register states that a complete third-party stock observation model and live feed are not proven. Logistics-provider identity must not be mistaken for verified fleet, warehouse, stock or capacity availability.
6. **External market intelligence is not live/accepted merely because adapters or provider contracts exist.** Current discovery ingestion accepts governed provider results; it does not search the market by itself. Live source access, data coverage, commercial pricing and operational reliability require separate approved integration and acceptance evidence.
7. **The complete learning feedback loop is not yet demonstrated end-to-end.** The approved design calls for outcome-derived shared learning; the reviewed evidence does not establish that every relevant commercial outcome is captured, validated, versioned and fed back into future opportunity ranking.

These are not all new gaps introduced by this appendix. Several are already recorded in W0, the approved decisions, the TIA vision and Issue #1053. This appendix consolidates them against the opportunity-creation principle.

### 10.3 Required design corrections and extensions

The following should be handled as a source-to-code crosswalk and bounded work packages, not as a redesign:

- Map each relevant domain's source-of-record, Data Owner, steward, technical custodian, access path, classification, evidence lineage, read completeness, freshness policy and tests.
- Complete DEC-GROUP-004's dedicated Group Intelligence principal and cross-company analytical access through W1; do not bypass W1 or widen ordinary Agent permissions.
- Define the governed feed/contract from Group Intelligence signals and evidence to the existing D07 opportunity lifecycle. Preserve D07 as the sole Group opportunity owner and avoid a parallel register.
- Reconcile existing relationship/entity records and capability data across TIA and Group domains; resolve identities and relationships with evidence and ambiguity handling.
- Deliver the TIA Product/Service, capability-profile, capability-led intake and opportunity commercial-structure work already tracked by Issue #1053, in dependency-safe slices.
- Define field/source/decision-specific freshness and offer-validity policies with D03/D05/D06 and the TIA business owner before D02 implements enforcement. Do not invent universal TTLs or confidence thresholds.
- Complete third-party stock, provider capacity and service-availability modeling only against a confirmed business need, named owner, lawful source and verified data contract.
- Define outcome capture and learning links to actual quote, negotiation, fulfillment, quality, cost, delay, claim and revenue/commission outcomes.
- Add end-to-end tests for both demand-led and capability-led opportunity paths, including cross-company matches, conflicting evidence, stale quotes, unavailable capacity, wrong-scope denial, incomplete data, duplicate entities, human approval and outcome feedback.

### 10.4 Priority and sequencing recommendation

**Do not interrupt the current W0/W1 Foundation work to build a new opportunity engine.** The opportunity-creation vision is primarily an alignment and completion of already approved capabilities, not a reason to restart the architecture.

Recommended order:

1. **Now, documentation/reconciliation only:** adopt this appendix as the strategic review baseline; map its requirements to existing DEC/AD/TR/code/tests and keep existing phase gates unchanged.
2. **W0/W1:** finish the source/data-domain inventory and the dedicated Group Intelligence identity, purpose, access, audit, provenance and completeness controls. W1 remains the gate before W2.
3. **W2–W7:** complete the approved Group shared services, departmental P0 capabilities, Company Factory, cross-department workflows, operations/security/recovery and Group acceptance. D07/D03/D04/D02/D05/D06 ownership remains as defined.
4. **After W7, within TIA integration and operational acceptance:** complete TIA's production integrations and the commercial-domain slices in Issue #1053, including capability-led discovery and transaction/remuneration structure.
5. **After the relevant foundations are accepted and actual business need is demonstrated:** expand advanced opportunity synthesis, multi-party/multi-leg optimization, deeper market signal analysis and automated outcome learning in bounded, measured increments.
6. **Only after operational evidence and separate approvals:** activate external providers, live outreach, commercial execution or production operation as applicable.

Documentation, traceability and test design can proceed without delaying W0/W1. Runtime access, new external data transfers, provider activation, new permissions or production behavior must wait for their existing approvals and acceptance gates.

## 11. Acceptance criteria for this vision

The vision should be considered implemented only when evidence demonstrates all applicable criteria below:

- [ ] Relevant Group and business data domains have named owners/stewards/custodians and source-of-record mappings.
- [ ] The Group Intelligence principal is authenticated, purpose-bound, exact-scope, auditable and accepted under W1.
- [ ] Authorized Group Intelligence can retrieve the underlying relevant cross-company business facts and evidence needed for its approved purpose, with complete-enumeration and access-denial tests.
- [ ] Facts, claims, inferences, hypotheses, estimates and recommendations are distinguishable and traceable to evidence.
- [ ] Entity, product/service and relationship matching preserves ambiguity, provenance, scope and version history.
- [ ] Existing Group knowledge is reused before unnecessary external research; freshness and source limitations are visible.
- [ ] Demand-led and capability-led discovery both feed the existing governed opportunity lifecycle without parallel engines or registers.
- [ ] Candidate opportunity generation explains the combination, evidence, assumptions, alternatives, unknowns and validation steps.
- [ ] Qualified opportunities include feasibility, total-cost, risk, legal/operational constraints, responsible owner and next action.
- [ ] Commercial role, transaction type, contractual rights and remuneration are modeled separately and are not inferred as approved.
- [ ] Human approvals and action-specific controls remain enforced for external communication and commercial commitments.
- [ ] Actual outcomes feed versioned institutional learning with sample size, context, confidence and contrary evidence.
- [ ] End-to-end tests prove both opportunity paths, cross-company boundaries, stale/conflicting data behavior, safe failure and outcome traceability.
- [ ] Operational acceptance demonstrates source/provider coverage, reliability, cost, recovery, monitoring and limitations; source code or unit tests alone are insufficient.

## 12. AI Group, Company Factory and TIA — distinct but connected roles

### 12.1 AI Group is the parent enterprise and business-building platform

AI Group is the Group-level parent organization and operating platform. It is designed to receive the Owner's ideas, objectives and opportunities through the CEO / Group Orchestrator, coordinate the existing central departments, and build the appropriate project or operating-business structure. AI Group is not synonymous with TIA, and TIA is not the Group's only intended business.

The Enterprise Company Factory is the existing Group capability under AD-066 and DEC-VENTURE-004. It evaluates what an idea should become, classifies it as an idea, bounded project, continuing operating business or separately scoped platform Company where justified, and prepares a tailored Company Blueprint. A platform Company record is not proof of legal incorporation.

Where a new operating business is approved, the target Company Blueprint and staged provisioning process cover the business model, operating processes, accountable roles, workforce/agent capability packages, required central shared services, systems and integrations, company-scoped data and controls, financial and risk model, and a fit-for-purpose digital presence. Depending on the business model, this digital operating presence may include brand identity, domain and website, landing pages, product/service pages, social profiles, official communication channels, lead capture and CRM, marketing/content workflows, customer/supplier operations, bookings or orders, analytics, monitoring and performance reporting.

The Group's shared departments and platform engines create and operate these capabilities; each Company retains its own approved identity, customers, channels, operational records, budget, approvals and accountability. Company creation, account/domain purchase, provider activation, publication, hiring, legal formation, production cutover and public launch remain separate approval-gated actions. A prepared Blueprint or digital preview is not a live company or launched business.

### 12.2 TIA is the first specialized operating business

TIA is AI Group's first operating business. It specializes in trade facilitation and commercial intelligence: discovering trade opportunities, finding and evaluating buyers, suppliers and service providers, researching and verifying companies and claims, analyzing products, capabilities, offers and commercial feasibility, preparing controlled commercial correspondence, and tracking outcomes.

TIA supports demand-led commerce (starting from a buyer/request/tender/observed need) and capability-led commerce (starting from a supplier capability, service, resource or market gap and investigating potential demand, buyers or partners). It is not the Group-wide parent, the owner of all Group opportunities, or a replacement for the central Group Intelligence Authority.

TIA contributes its appropriately shareable trade discoveries, counterparty/capability knowledge and evidence to Group Intelligence, and can reuse relevant intelligence contributed by other Group Companies through the dedicated, authorized Group Intelligence path. When an opportunity is outside TIA's approved commercial scope, the Group opportunity lifecycle routes it to the suitable existing business or to Company Factory for evaluation as a potential new business.

### 12.3 Group opportunity discovery and execution flow

The intended flow is:

1. The Group Intelligence capability searches and connects permitted Group knowledge with fresh external market evidence where needed.
2. It detects demand, capability, resource, relationship and market-gap signals, then proposes explainable opportunity hypotheses.
3. D07 coordinates Group opportunity qualification and portfolio routing, with D03 research, D04 knowledge, D06 financial analysis, D05 legal/classification guidance, D01 operational feasibility, D02 technical access/security and relevant Company owners contributing.
4. A qualified opportunity is routed to the existing Company whose approved capabilities and scope fit it, or to TIA when it is a trade/commercial-intelligence case.
5. If no existing business is the appropriate owner, Company Factory evaluates whether the opportunity should remain an idea/project, be incubated within an existing Company, or become a separately scoped operating business.
6. Execution, external contact, commitments and launch proceed only through the applicable business workflow and approval gates.

This flow reuses DEC-GROUP-004, DEC-VENTURE-003/004, AD-019 and AD-066. It creates no duplicate opportunity engine, new department, employee, architecture ID or automatic company activation.

## 13. Final direction

AI Group builds and governs the enterprise and its portfolio of businesses; Company Factory turns approved ideas into tailored, digitally enabled operating structures; Group Intelligence discovers value across the Group's shared commercial knowledge and capabilities; and TIA is the first specialized business that executes trade-intelligence and trade-facilitation work while contributing to and benefiting from the Group's collective intelligence.

The target is one coherent Group with multiple specialized businesses: shared intelligence and reusable central capabilities, distinct Company identities and accountable operations, and evidence-led opportunities routed to the right business. The vision is not a claim that all these capabilities or integrations are already implemented or production-ready. W0–W7, W1 authorization, Company Factory acceptance, TIA sequencing and all Owner-reserved approvals remain controlling.

AI Group should evolve into a system that turns organized, verified and connected information into commercial understanding, then turns that understanding into qualified opportunities and measurable outcomes.

The target is not a larger search engine, a collection of isolated agents, or a new standalone opportunity product. It is a shared intelligence capability integrated with the Group's existing Core, departmental responsibilities, Company records and TIA commercial workflows.

**Build the trusted information foundation once. Connect knowledge across the Group under explicit authority. Discover both existing and latent opportunities. Validate before proposing. Execute only through the proper business and approval paths. Learn from outcomes.**

This appendix does not change the approved execution order. It is a final strategic alignment lens for reviewing the completed project and identifying the bounded additions required to realize the Owner's opportunity-creation vision.
