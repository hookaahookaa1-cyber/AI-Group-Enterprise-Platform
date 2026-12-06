# Group Intelligence Authority & Opportunity Intelligence Decision

**Decision ID:** DEC-GROUP-004  
**Status:** APPROVED — Owner direction  
**Approval basis:** Explicit Owner instruction in the TIA project conversation, 6 December 2026  
**Scope:** AI Group and all current/future Group operating businesses  
**Functional owner:** D07 Strategy & Business Development  
**Related functions:** AI Group CEO / Group Orchestrator; D02 Technology & AI Systems; D03 AI Research; D05 Legal & Governance; D06 Finance & Administration  
**Related architecture:** AD-003, AD-018, AD-019, AD-036, AD-041  
**Delivery:** Existing W0–W7 sequence only  
**Implementation status:** Approved architectural/operating requirement; runtime access grants and production behavior remain gated.

---

## 1. Owner decision

AI Group shall operate a central **Group Intelligence Authority** with the ability to inspect and analyze the underlying business data required to discover, validate, assess and develop opportunities across all Group companies and activities.

This authority must not be restricted to uploader-owned records, metadata-only views, aggregated indicators or partial datasets selected by individual companies when underlying detail is needed to reach a reliable commercial conclusion.

The business capability it supports is **Group-wide Opportunity Intelligence & Synergy**: systematically discovering commercial and operational opportunities by connecting counterparties, products, demand, supply, assets, capacity, locations, costs, logistics, customers and capabilities across the Group.

## 2. Central analytical access

A dedicated, stable and authenticated Group Intelligence principal shall be authorized for cross-company read and analysis within its assigned Group-wide purpose.

When relevant to an opportunity, access may include the underlying records and evidence for:

- Buyers, consumers, importers, manufacturers, customers and suppliers, including their identity, activity, relationships and transaction history.
- Products, services, specifications, intended uses, quality records and product-to-industry fit.
- Supplier quotes, prices, quantities, currencies, validity periods, Incoterms, offers and commercial terms.
- Contracts and relevant clauses/obligations needed to assess commercial fit and constraints.
- Inventory, production capacity, warehouse location/capacity, logistics, freight, lead times and service availability.
- Cost, margin, payment, delivery and performance records needed to evaluate commercial feasibility.
- Source documents, evidence, verification history, corrections, disputes and version lineage.

**Full-detail access means the underlying business facts and evidence needed for the analysis—not merely a sanitized summary.** If a conclusion depends on knowing who the buyer is, what it actually purchases, what a supplier quoted, or what a Group company can deliver, the authorized intelligence workflow must be able to inspect that detail.

The access is a central Group authority, not a general permission inherited by all Agents in each company.

## 3. Security, privacy and data boundaries

1. Every intelligence run must authenticate the dedicated principal and bind access to a recorded purpose, task/opportunity and Group scope.
2. Access is enforced by backend/service boundaries, not UI filtering or informal trust.
3. All access and derived findings retain actor, time, purpose, target scope, source record/evidence references and outcome in the governed audit stream.
4. Encryption at rest and in transit remains mandatory. Authorized decryption may occur inside the approved Group Intelligence service boundary so the analysis can use the actual content.
5. Decryption for analysis does not authorize plaintext export, uncontrolled copies, or transfer to another company, person, external provider or unapproved tool.
6. Authentication credentials, API keys, provider secrets, cryptographic keys and tokens are never exposed as analytical business data.
7. Legally restricted personal data, privileged legal material or other protected records may only be accessed where the relevant legal basis and authority explicitly permit that purpose. They must not be silently bypassed.
8. Ordinary company Agents remain confined to their own company/business scopes and explicitly shared resources. Group Intelligence is the named, narrow central exception.
9. Group Intelligence read authority does not grant mutation of source-of-record data, permanent deletion, external communications, RFQ dispatch, offer issuance, order acceptance, spending, contracting or other reserved actions.

This decision clarifies the existing company-isolation principle: source companies retain ownership and ordinary isolation; the Owner-authorized central intelligence principal receives the cross-company analytical access necessary for Group-level oversight and opportunity discovery.

## 4. Opportunity discovery and commercial development lifecycle

The capability shall support a complete evidence-led workflow:

1. **Discover:** identify potential buyers, consumers, importers, manufacturers, suppliers, demand patterns, underused assets and complementary capabilities.
2. **Understand:** establish the counterparty's real business activity, products purchased/used, industrial sector, locations and likely needs. Distinguish verified facts, claims, inference and unknowns.
3. **Connect:** match demand to products/services from any Group company and connect complementary Group resources such as warehousing, logistics, procurement, manufacturing or distribution.
4. **Validate:** confirm product suitability, specifications, quality, supplier credibility, availability, capacity, price basis, quote validity and commercial conditions.
5. **Evaluate:** calculate landed cost, logistics/storage alternatives, margin, risks and sensitivities from evidenced inputs. Missing prices or costs remain unknown; they are never invented.
6. **Propose:** create a traceable opportunity case and business proposal containing evidence, assumptions, expected value, costs, risks, clarifications, responsible owner and next action.
7. **Clarify:** request missing information from the responsible internal company/department; request new external commercial information only through the authorized business workflow.
8. **Handoff:** route the qualified opportunity to the responsible operating company (e.g. TIA) for its approved commercial process.
9. **Measure:** record whether the proposal advanced, converted, generated revenue or savings, and what actually happened to improve future discovery and evaluation.

## 5. Functional ownership and execution

- **D07 Strategy & Business Development:** accountable functional owner; manages the Group opportunity pipeline, portfolio fit, business-case synthesis and proposal recommendations.
- **AI Group CEO / Group Orchestrator:** coordinates cross-company work, resolves departmental handoffs within delegated authority and reports consolidated results to the Owner.
- **D03 AI Research:** market/sector research, source quality, evidence evaluation and intelligence methods.
- **D06 Finance & Administration:** validates cost, landed-cost, margin, cash-flow and economic assumptions.
- **D05 Legal & Governance:** identifies legal/regulatory constraints and required review; does not let an automated conclusion substitute for legal approval.
- **D02 Technology & AI Systems:** implements identity, data-access enforcement, service boundaries, audit, integrations and technical controls.
- **Relevant operating company (e.g. TIA):** owns its commercial execution and external communications under its existing permissions and approval rules.

This is a shared Group capability, not a tenth central department, additional employee, separate legal entity or mandatory standalone microservice.

## 6. Architecture placement

Reuse existing architecture; do not create a duplicate intelligence platform:

- **AD-003:** data domains, source-of-record, ownership, access and lineage.
- **AD-018:** enterprise knowledge, intelligence and strategic decision support.
- **AD-019:** portfolio, strategic execution and opportunity prioritization.
- **AD-036:** data governance, quality, conflict and provenance.
- **AD-041:** business intelligence, analytics and performance measurement.

The capability may use existing Group and company systems through governed APIs/services and reusable contracts. It must not create competing copies of customer, supplier, product, offer, contract, inventory or finance systems of record.

## 7. Delivery and dependencies

No new phase is created. The existing sequence remains:

- **W0:** re-baseline all source data domains, data owners/stewards/custodians, systems of record, code paths, access contracts, audit streams, tests and gaps for Group Intelligence.
- **W1:** establish the dedicated principal, purpose-bound cross-company read authorization, durable access/audit evidence and required data/evidence retrieval contracts. Reconcile EC-05 and D02 before runtime implementation.
- **W2:** integrate the intelligence workflow with canonical task, execution, handoff, review and evidence contracts after W1 acceptance.
- **W3:** deliver D03/D06/D07 P0 research, financial evaluation and opportunity-pipeline workflows.
- **W5:** prove cross-company scenarios, including a TIA buyer/product opportunity combined with another Group company's warehouse/logistics capability.
- **W6:** test security boundaries, audit completeness, continuity, failure handling and operational controls.
- **W7:** include Group Intelligence in Group enterprise acceptance.

## 8. Acceptance criteria

The capability is not accepted until evidence demonstrates:

1. The dedicated Group Intelligence principal can retrieve relevant underlying business records from multiple company scopes, including confidential commercial detail where authorized.
2. Its access is purpose-bound, attributable, auditable and enforced at service/API boundaries.
3. Ordinary company Agents cannot use the central exception to read another company's restricted data.
4. Analytical retrieval is not limited to aggregates when the decision requires source-level detail.
5. Source provenance, verification status, timestamps, conflicts and version history remain visible to the analysis.
6. Encrypted data can be used by the authorized service through controlled decryption without exposing keys or secrets to the Agent.
7. A buyer's real industrial activity can be verified and matched against products from another Group company.
8. A cross-company opportunity can combine product fit with inventory, warehouse, logistics or capacity data from another company.
9. Price, cost, landed cost, margin, risk and uncertainty are calculated from evidenced inputs; unknowns are explicit.
10. The system can create a documented opportunity proposal and route clarifications to the responsible function.
11. Read/analysis authority cannot dispatch external messages, issue binding offers, spend, mutate source records or make reserved commitments.
12. All cross-company retrieval, derived records and handoffs preserve lineage and have failure-safe audit behavior.

## 9. Relationship to existing decisions

- This decision is a narrow, explicit exception to ordinary company-to-company isolation for the dedicated central Group Intelligence principal only.
- It complements DEC-TIA-DATA-001 (Production-First Resource Data Governance & Versioned Record Lifecycle): records remain reusable resources, with provenance, version history, verified replacement and non-destructive retirement. The Group Intelligence authority extends the access boundary from within-company Agent reuse to a central Group-level analytical principal.
- PR #997, which records DEC-TIA-DATA-001, was open and unmerged at the W0 re-baseline. This decision does not claim that PR has merged.
- The decision does not waive D02, EC-05, identity, security, audit, persistence, retention or production acceptance requirements.

## 10. Explicit non-authorizations

This decision does not authorize:

- General cross-company access for every Agent or employee.
- Credential, key, token or secret disclosure.
- Unlawful or unrelated personal-data access.
- Plaintext export or transfer to an unapproved external provider.
- Mutation or deletion of source records merely through analytical access.
- External supplier/customer contact, RFQ dispatch, quotation issuance, offer acceptance, order placement, spending, contracting or binding commitments.
- Production deployment, cutover, launch, paid provider activation or external commercial action.

**Decision recorded:** Approved by Owner direction, 6 December 2026.  
**Implementation:** Incrementally within existing W0–W7, subject to technical contracts and evidence gates.
