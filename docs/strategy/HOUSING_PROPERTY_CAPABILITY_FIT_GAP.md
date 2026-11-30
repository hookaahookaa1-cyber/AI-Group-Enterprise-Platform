# Housing & Property — Capability Fit/Gap Profile

**Status:** Owner-directed future-business requirements baseline; design only. Not an activation, incorporation, procurement or launch authorization.  
**Parent capability:** Enterprise Company Factory / AD-066.  
**Sequence:** After AI Group Foundation and TIA operational acceptance, and separate Owner authorization.  
**Source basis:** Owner's Housing & Property concept discussions, compared against the uploaded AI Group Organizational & Leadership Manual, Implementation Master Blueprint, Architecture Master Register and current Company Factory specification. The source architecture documents define reusable enterprise capability families; they do not contain the full vertical-specific requirements below.

## 1. Business concept and service lines

Treat Housing & Property initially as one operating-business candidate with multiple service lines/brands. The Company Factory must decide whether each is a brand, service line, business scope or separately scoped Company based on evidence; never create four Companies automatically.

- **Everyshly — Interior design and furnishing:** receive client needs, room photographs and floor plans; prepare design concepts/visualizations, specifications and BOQ; curate furniture, lighting and décor from approved vendor catalogues; let clients revise selections and see price/availability/implications before approval.
- **Shatabli — Finishing coordination:** coordinate apartment finishing through qualified external contractors and trades using standard materials available in the local market. No assumed owned construction crews, material imports or materials-trading business.
- **Sana'li — Custom product development and outsourced manufacturing:** receive sketches, reference images or ideas; prepare technical drawings/specifications and manufacturability analysis; request comparable quotations from typically 3–4 suitable factories; propose a customer price; after required approvals/payment controls, coordinate outsourced production, quality review and delivery. No owned factory assumed. Standard catalogue products are not custom-manufacturing jobs.
- **Property Asset Management — Brokerage and ongoing management:** market third-party properties for rent/sale under appropriate mandates; qualify tenants/buyers, coordinate viewings/offers and, where separately agreed, provide ongoing property management.

Potential revenue hypotheses: design/BOQ fees; finishing coordination/management fees; vendor commissions/referral fees; custom development/manufacturing margin; brokerage commissions; recurring property-management fees. These are hypotheses, not approved prices, rates or contract terms.

## 2. Executive fit/gap conclusion

The existing AD-001..AD-073 catalogue already covers most broad enterprise capability families needed. Company Factory already requires tailored blueprints, workflows, workforce, internal/external interfaces and separate readiness gates.

**The primary gap is domain elaboration and implementation, not a missing architecture number.** Housing-specific workflows, records, controls, interfaces, integrations and acceptance tests are not yet fully specified or built. Do not add AD-074 or a new central department for this profile. Elaborate existing ADs first; reconsider architecture only after detailed design proves a true uncovered capability.

## 3. Capability fit/gap matrix

| Capability | Existing architecture to reuse | Housing-specific requirements still to define/build |
|---|---|---|
| Client intake, leads, property/room data | AD-021, AD-022, AD-023, AD-038, AD-058 | Structured needs/budget/preferences; room dimensions and constraints; photo/floor-plan consent, purpose and access; lead qualification and service-line routing |
| Everyshly design/visualization | AD-022, AD-023, AD-038, AD-041, AD-054 | Versioned design briefs, room/space model, drawings/visual assets, alternatives, material/finish specs, client review/approval and revision history |
| BOQ and design-to-order | AD-023, AD-024, AD-029, AD-050, AD-054 | BOQ line/unit/quantity/wastage assumptions; specification-to-vendor mapping; quote/price validity; estimate vs binding quote; change-order and approval impact |
| Shatabli finishing coordination | AD-009, AD-021, AD-024, AD-030, AD-046, AD-047, AD-051, AD-054, AD-055, AD-058 | Project/site, scope baseline, work breakdown/schedule, contractor/trade qualification, work orders, site evidence, inspection/defects/snags, variations, milestones, safety, handover |
| Sana'li custom development | AD-023, AD-024, AD-026, AD-030, AD-038, AD-050, AD-054, AD-055, AD-056, AD-057, AD-058 | Technical drawing/spec versioning, IP rights, manufacturability, factory capability/capacity, RFQ package, comparable quotes, prototype/sample approval, outsourced production milestones, QA/nonconformance and delivery |
| Vendor catalogue/furnishing | AD-021, AD-022, AD-023, AD-024, AD-032, AD-050, AD-054, AD-055, AD-058, AD-069 | Vendor onboarding/agreements, product variants, current prices/availability, stock freshness, catalogue curation, substitution, order status, returns/warranty |
| Commission/referral/discount | AD-021, AD-022, AD-029, AD-030, AD-050, AD-058, AD-060 | Contracted commission basis and trigger, referral-code attribution, discount split, settlement/reconciliation, refunds/clawbacks, tax and disclosure |
| Property brokerage/listings | AD-021, AD-022, AD-023, AD-030, AD-032, AD-038, AD-050, AD-052, AD-058, AD-069 | Property/owner/mandate records, authority evidence before listing, status/availability, leads, viewings, offers, negotiation, commission and jurisdiction-specific checks |
| Ongoing property management | AD-009, AD-021, AD-022, AD-029, AD-030, AD-046, AD-048, AD-051, AD-054, AD-055, AD-058, AD-064 | Management mandate, tenant/asset records, maintenance, inspections, vendor dispatch, expenses/statements, renewals/arrears, incidents and owner reporting |
| Company roles/interfaces | AD-001, AD-002, AD-004, AD-005, AD-009, AD-031, AD-033, AD-034, AD-035, AD-045, AD-058, AD-066, AD-073 | Service-line-aware roles/capacity, least-privilege permissions, internal workspaces and customer/contractor/factory/vendor/property-owner experiences |
| Finance/legal/risk/readiness | AD-016, AD-017, AD-029, AD-030, AD-033, AD-039, AD-040, AD-048, AD-050, AD-059, AD-060, AD-061, AD-064 | Service-line unit economics, client-money/payment controls, tax/commission, contracts, licensing, insurance/liability, safety, partner due diligence and evidence-backed readiness |

This mapping is not evidence that any mapped system is implemented.

## 4. Domain rules and guardrails

1. **Company structure:** one umbrella business may contain multiple brands/service lines. The Factory evaluates whether independent management, risk, legal, data or financial boundaries justify separate Company/business scopes.
2. **Standard vs custom:** standard furniture/lighting/decor belongs in vendor catalogue and selection/order. Sana'li handles genuinely non-standard development requiring technical definition and factory sourcing. Ambiguous requests get human review.
3. **Outsourced model:** Shatabli coordinates external contractors/trades; Sana'li coordinates independent factories. Do not assume owned factory, inventory, permanent contractor workforce, import activity or materials trading. Any shift to those models requires new feasibility and Owner approval.
4. **Client experience:** customer interface is distinct from Owner/management interface. Client can select an element, view valid alternatives, specification, current price/availability, delivery implications and dependencies, then submit a revision for approval. Label prices as indicative, estimated, vendor-confirmed or committed, with timestamp, validity and exclusions.
5. **Vendor identity and disclosures:** identity may be withheld in an early curated proposal only where law and contract permit. Required information must be disclosed before the customer becomes bound or pays. No deceptive concealment of material facts.
6. **Commission and discounts:** referral codes and discounts must be attributable and reconciled. Any previously discussed percentage split is illustrative only, not a default rate; actual terms require vendor agreements, modelling and approval.
7. **IP and personal/property data:** photos, floor plans, sketches, designs, addresses, access details and ownership documents require purpose limitation, authority/consent, retention and access controls. Define rights to generated designs, technical drawings, custom designs and portfolio publication. External parties receive only data needed for their approved scope.

## 5. Domain records to add to the Company Blueprint

Proposed records, not yet separate Systems of Record:
- Client, Lead, Service Request, Consent/Authority Evidence.
- Property Asset, Unit, Room/Space, Owner/Principal, Marketing/Management Mandate.
- Design Brief, Design Version, Visualization Asset, Material/Finish Specification, Design Approval.
- BOQ/BOQ Line, Estimate, Vendor Quote, Price Snapshot, Change Order.
- Finishing Project, Site, Work Package, Schedule Milestone, Contractor/Trade, Site Visit, Inspection, Defect/Snag, Safety Incident, Handover.
- Catalogue Product/Variant, Vendor, Availability Snapshot, Commission Agreement, Referral Code, Customer Selection/Order, Fulfilment, Return, Warranty.
- Custom Development Brief, Technical Drawing/Specification Version, Factory/Capability Profile, RFQ, Manufacturing Quote, Prototype Approval, Production Milestone, Quality Inspection, Nonconformance, Delivery.
- Property Listing, Viewing, Offer, Brokerage Case, Lease/Sale Transaction, Property Management Mandate.
- Maintenance Request, Work Order, Expense/Statement, Tenant/Owner Communication, Service Review.

Each record needs Company/Business scope, owner, source/provenance, status, timestamps, version, permissions, audit history and approval/contract links.

## 6. Required interface blueprint

- **Internal management workspace:** executive/business dashboard; client/lead intake; design/BOQ/change management; finishing/site operations; vendor/catalogue/commission; custom factory sourcing/production QA; property listings/mandates/management; finance/legal/evidence; workforce/tasks/capacity.
- **Client portal/app:** intake, project/property progress, designs, BOQ, product selections, alternatives, price/impact, approvals, separately approved payment integration, messages, delivery/handover and support.
- **Contractor/trade workflow:** assigned scope, BOQ/work packages, schedule, site instructions, evidence uploads, inspections, variations and completion acceptance.
- **Factory workflow:** controlled RFQ/drawings/specifications, clarifications, quotations, sample approval, production milestones, quality evidence and delivery.
- **Vendor workflow:** catalogue, variants, prices/availability, order status, returns/warranty, commission and reconciliation.
- **Property-owner portal/workflow:** mandate, listing approval, leads/viewings/offers, occupancy/maintenance and statements where contracted.

These may be modules in one workspace; separate portals are justified only when they materially improve a defined workflow.

## 7. Acceptance scenarios

- **SCN-HOUS-001:** classify umbrella and service lines; do not create four Companies automatically.
- **SCN-HOUS-002:** client submits room photos/floor plan with consent, access and retention controls.
- **SCN-HOUS-003:** client changes a finish/furniture element; only valid alternatives appear with current price/availability/dependencies/impact; change is not committed before approval.
- **SCN-HOUS-004:** design version maps to traceable BOQ; changes recalculate affected quantities/cost and preserve prior approvals.
- **SCN-HOUS-005:** finishing delivery traces scope, contractor, milestones, site evidence, inspection, defects, variations, safety and handover.
- **SCN-HOUS-006:** standard catalogue goods route to vendor catalogue; custom products route to Sana'li development.
- **SCN-HOUS-007:** approved factory RFQ compares specification, lead time, MOQ, tooling, payment, quality and delivery; no factory commitment without approval.
- **SCN-HOUS-008:** prototype/sample, outsourced production, QA, nonconformance, delivery and IP controls are evidenced.
- **SCN-HOUS-009:** catalogue price/stock freshness, vendor agreement, customer order, commission/referral attribution, returns and reconciliation pass.
- **SCN-HOUS-010:** property listing is blocked without mandate/authority evidence; lead, viewing, offer and closing are auditable and jurisdiction-aware.
- **SCN-HOUS-011:** property management mandate, maintenance, vendor dispatch, incident, expense/statement and owner reporting respect permissions.
- **SCN-HOUS-012:** price state and vendor disclosures meet applicable law/terms; commission/discount is not misrepresented.
- **SCN-HOUS-013:** customer/property/floor-plan/design data is inaccessible to unrelated clients, vendors or service lines.
- **SCN-HOUS-014:** digital, operational, commercial and legal readiness pass separately per service line; one line's readiness cannot hide another's blockers.

## 8. Delivery sequence

1. **Now:** specification/traceability only; no Housing system activation.
2. **After TIA acceptance and explicit Owner go-ahead:** validate geography, segments, service-line priority, partner model, licensing, unit economics, insurance, data handling and pilot scope.
3. **Controlled pilot:** select one service line or bounded combination; build minimum workflows/interfaces.
4. **Evidence-led expansion:** add service lines after demand, quality, partner performance, economics and legal readiness are demonstrated.
5. **Separate launch gates:** readiness is reported per service line and umbrella business.

## 9. Explicit non-goals and open items

No launch country/jurisdiction, legal form, brokerage/contractor licensing, tax treatment, payment provider, insurance limit, commission percentage, contract wording, construction standard, design software, factory selection, inventory ownership or staffing commitment is decided here. These need evidence, qualified review and/or later Owner approval.

This profile authorizes no incorporation, hiring, paid subscription, partner contract, customer-money collection, public property listing, construction work, manufacturing commitment or launch.
