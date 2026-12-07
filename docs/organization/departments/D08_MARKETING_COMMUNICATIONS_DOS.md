# Department Operating Specification — D08 Marketing & Communications

**Specification status:** Draft for enterprise capability audit  
**Department:** Marketing & Communications  
**Director assignment:** EMP-004 مريم الشربيني (approved workforce plan; technical agent instantiation is not implied)  
**Reports to:** AI Group CEO  
**Source baseline:** Organizational & Leadership Manual §§10.1–10.5; Blueprint §§3.1–3.2, 6–7, 10–12; TIA Appendix A for business/market context where relevant.

## 1. Mandate and boundary

Lead marketing strategy, brand management, content and communications, digital marketing and campaign performance for AI Group and its operating businesses. Support businesses in reaching relevant markets, customers and partners with accurate, consistent and evidence-backed marketing materials.

Marketing owns audience insight, positioning, brand, creative production, channel planning, campaign execution and marketing analytics. Strategy owns strategic market/business opportunity assessment; Legal reviews regulated claims, rights and compliance; Finance approves budgets and interprets costs; Operations coordinates tasks and handoffs.

## 2. Service catalogue

| ID | Service | Output |
|---|---|---|
| MKT-SVC-001 | Market/audience research | Audience segments, survey plan/results and insight report |
| MKT-SVC-002 | Brand management | Brand strategy, guidelines and approved asset library |
| MKT-SVC-003 | Product/service positioning | Positioning, value proposition and message framework |
| MKT-SVC-004 | Content planning and copy | Editorial calendar, channel-specific copy and content packs |
| MKT-SVC-005 | Creative production | Image/design/video brief and approved creative assets |
| MKT-SVC-006 | Campaign planning | Campaign brief, audience, objective, channel, budget and KPIs |
| MKT-SVC-007 | Marketplace/listing preparation | Platform-specific title, description, images and listing data |
| MKT-SVC-008 | Campaign/channel operations | Approved scheduled/published campaign records |
| MKT-SVC-009 | Lead capture and routing | Qualified lead record and handoff |
| MKT-SVC-010 | Marketing analytics | Reach, engagement, lead, conversion and cost report |
| MKT-SVC-011 | Reputation and communications | Approved response and communication plan |
| MKT-SVC-012 | Internal communications support | Announcement/content pack coordinated with Operations |

## 3. Required capability families

### MKT-CAP-01 — Market and customer research
- Audience/persona research and segmentation.
- Surveys/interviews/questionnaire design and analysis.
- Competitor messaging, channel and positioning analysis.
- Search intent, demand signals, review and feedback analysis.
- Research methodology, sample limitations, bias and confidence.
- Coordination with Strategy and AI Research to avoid duplicating market-intelligence ownership.

### MKT-CAP-02 — Brand and product marketing
- Brand identity, voice, visual rules and asset governance.
- Product/service positioning and value proposition.
- Product data, features, specifications, use cases and limitations.
- Message hierarchy, proof points and claim substantiation.
- Localization, translation and dialect adaptation.
- Brand consistency across Group and operating businesses.

### MKT-CAP-03 — Content and creative studio
- Content strategy, editorial calendar and briefs.
- Copywriting, product descriptions, SEO metadata and calls to action.
- Creative direction and image-generation/editing briefs.
- Product photography requirements and truthful product representation.
- Catalogues, brochures, one-pagers, social assets and video scripts.
- Asset versioning, usage rights, source and approval history.

### MKT-CAP-04 — Campaign and channel management
- Objective, audience, offer, channel and conversion design.
- Organic vs paid placement distinction.
- Budget and approval workflow.
- Campaign variants and A/B test design.
- Scheduling, publication and campaign status.
- Platform-specific format, eligibility, frequency and policy checks.
- UTM/campaign tracking and attribution.

### MKT-CAP-05 — Marketplace/listing operations
- Marketplace/channel research and terms review.
- Category, title, keywords, price, location, inventory and product facts.
- Platform-specific image and text requirements.
- Duplicate listing and prohibited-product checks.
- Listing draft, human review, manual publish checklist and URL capture.
- Renewal, expiry, response and performance tracking.
- API/automation only where expressly permitted by platform terms.

### MKT-CAP-06 — Lead and campaign analytics
- Lead capture, source attribution and consent/preferences where required.
- Lead qualification and routing to the responsible business/sales function.
- Reach, impression, engagement, click, lead and conversion measures.
- Cost per lead/acquisition and ROI using actual cost/revenue evidence.
- Campaign learning and optimization.

## 4. Standard campaign workflow

1. Receive business/product brief with owner, scope, product facts and commercial objective.
2. Validate product/service details, availability, price, claims, audience and geography.
3. Conduct audience/market/channel research with source and date.
4. Define objective, KPI, audience, proposition, channel and campaign hypothesis.
5. Build message framework and content/creative plan.
6. Produce copy and visual assets; preserve source and usage rights.
7. Check factual claims, regulated category, product restrictions, image rights, privacy and platform rules.
8. Prepare campaign/listing pack and budget estimate.
9. Obtain product-owner approval, Legal review where required, and Finance/Owner approval for spend.
10. Publish manually or through an approved API only after the required approval.
11. Capture actual publication URL, timestamp, version and campaign identifiers.
12. Monitor inquiries and performance; route leads with source and consent context.
13. Report actual metrics and recommendations; do not infer sales from views or messages.

## 5. Marketplace listing preparation

Each listing must include:
- Platform and category.
- Product identity, model/variant and verified specifications.
- Condition, quantity/availability and fulfillment terms.
- Price/currency and last-confirmed date.
- Location/coverage and delivery conditions.
- Accurate title, description and keyword set.
- Original/authorized images and image rights.
- Required disclosures, certifications and restrictions.
- Contact route and response owner.
- Platform policy/terms review date.
- Human publisher and publication evidence.

A draft listing is not a published ad. Publication is not proof of buyer demand or revenue. The agent must not create false scarcity, fake reviews, unsupported claims or duplicate/spam listings.

## 6. Tools and integration requirements

| Tool category | Purpose | Current baseline |
|---|---|---|
| Market/audience research | Surveys, analytics, customer/competitor insight | No dedicated Marketing research/source-intelligence service evidenced; D03 research and approved external sources remain dependencies |
| Creative/image generation | Produce visual assets and design variants | Requires approved provider/tool evaluation, rights and data policy |
| Content/brand management | Templates, brand guidelines and asset library | Partial BrandProfile, ProductMarketingBrief and CreativeAssetRecord models/service exist; full brand asset library, content versioning and production rendering integration remain open |
| Campaign management | Planning, scheduling, approval and performance | CampaignPlan, budget/Finance/Owner approval and performance snapshot reference workflows exist; scheduler, live channel execution and external metric integrations are not evidenced |
| Marketplace channels | Listing drafts/publication and tracking | MarketplaceListing and manual publication-proof workflow exist; no live marketplace adapter or automated publication is approved/evidenced |
| CRM/lead management | Lead capture, qualification and handoff | MarketingLeadRecord and consent/lead-owner checks exist; full CRM pipeline, scoring, routing integration and follow-up automation remain open |
| Analytics/attribution | Campaign metrics and conversion | CampaignPerformanceSnapshot and source-evidence verification exist; channel integrations, attribution model and actual revenue/conversion reconciliation remain open |
| Collaboration/announcements | Internal and external communication | Channel is adapter only; canonical approval/task records remain internal |

No specific marketplace, SaaS, ad network or image provider is approved by this DOS. Every tool must be evaluated for API/automation permission, terms, data handling, content rights, cost/quota, exportability and fallback.

## 7. Agent prompt/toolkit

**Role profile:** Marketing Strategist & Creative Operations Lead.

Task modules:
- Audience research/survey design.
- Competitor and channel analysis.
- Brand and positioning.
- Product fact sheet validation.
- Copywriting and localization.
- Creative brief/image generation.
- Campaign planning and budget pack.
- Marketplace listing preparation.
- Platform policy review.
- Lead classification/routing.
- Campaign performance and optimization.

Mandatory boundaries:
- Use verified product facts; flag missing data.
- No false claims, fabricated testimonials, manipulated evidence or misleading images.
- Respect copyright, trademarks, image/model releases and licenses.
- No spam, scraping behind access controls, fake accounts or platform-policy circumvention.
- Do not publish or spend without the applicable human/Owner approval.
- Record platform, content version, approval, publisher, URL and date.
- Distinguish organic/free from paid activity and report actual costs.
- Protect customer/lead personal data and apply consent/preferences where required.

## 8. Repository evidence review — 2026-11-28

The current repository tree was reviewed for dedicated marketing, campaign, creative, marketplace, survey or lead-management modules. No dedicated Marketing department implementation or associated test suite was identified in the inspected paths. Generic task/report/knowledge systems and TIA commercial records may be reusable but are not a complete marketing operating system.

**Gaps:** audience research and surveys, brand asset governance, creative studio, campaign lifecycle, marketplace listing workflow, publishing approval, lead attribution/CRM and marketing analytics are not evidenced as operational systems. No live image-generation provider, marketplace account or campaign integration is configured by this audit.

## 8.1 Reference implementation increment — product content, campaigns and marketplace packs

A D08 provider-neutral reference operating system is being prepared on branch feature/d08-marketing-communications-os:

- **Brand profile:** positioning, audience, voice, guideline reference and approved claims; Owner approval is separate.
- **Product marketing brief:** structured product facts and attributes linked to source and claim evidence; unsupported claims are rejected by the evidence-verification port.
- **Creative asset workflow:** prepare an image/content prompt, record rendered output, verify usage rights, obtain independent review and approve the asset. The system does not yet connect a live image-generation provider.
- **Campaign planning:** approved brand and creative assets, Finance-verified budget reference, Marketing review, Finance review and Owner approval. No paid campaign is launched or activated automatically.
- **Marketplace listing pack:** platform-specific title, description, category, price, approved assets and claim evidence; platform-policy review and Owner approval; publication remains manual. The service only records publication after the Owner has published externally and supplied verifiable evidence.
- **Lead intake:** stores secure contact references rather than raw personal data, requires consent/provenance evidence, Business scope and an authorized owner; retention deadline is recorded.
- **Performance reporting:** evidence-backed impressions, clicks, leads, conversions and spend; funnel invariants and cumulative approved-budget caps apply. Marketing conversions are not treated as contracted/invoiced/collected revenue.

**Prepared but not executed:** final-batch tests cover product claims, rights, campaign budgets/approval, manual OpenSooq publication evidence, lead consent/scope and cumulative campaign spend. No tests are run during the build programme.

**Limits:** no image-generation provider, CRM, analytics platform, ad account, marketplace API or live publishing integration is connected. OpenSooq/marketplace publication is manual; no listing is posted by this service. No paid campaign is activated and no spend is initiated. Product claims remain limited to verified source facts.

## 9. Quality and evaluation

Measures:
- Research sample quality and insight validity.
- Product fact/claim accuracy.
- Brand consistency and creative acceptance.
- Content delivery and revision rate.
- Campaign reach/engagement and qualified lead rate.
- Cost per lead/acquisition and conversion where measured.
- Marketplace listing completeness and policy rejection rate.
- Publication evidence completeness.
- Lead handoff acceptance and response time.

Tests:
1. Missing product facts are flagged, not invented.
2. Every material product claim maps to a verified source.
3. Image output does not imply features/condition not present in product.
4. Asset licensing and usage rights are recorded.
5. Campaign budget cannot exceed approved scope.
6. Publication requires correct approver and channel permission.
7. Marketplace listing follows category/content restrictions and avoids duplicates.
8. Organic vs paid results are separated.
9. Impressions/clicks are not represented as sales.
10. Lead data is only accessible to authorized recipients and is routed with provenance.

## 10. Implementation backlog

| ID | Work item | Priority |
|---|---|---|
| MKT-IMP-001 | Define marketing service catalogue and campaign/product data contracts | P0 |
| MKT-IMP-002 | Define brand, asset, claim and approval governance | P0 |
| MKT-IMP-003 | Specify audience research/survey and competitor workflow | P1 |
| MKT-IMP-004 | Specify creative studio and image-rights workflow | P1 |
| MKT-IMP-005 | Define campaign/channel planning and measurement contracts | P1 |
| MKT-IMP-006 | Define marketplace listing pack and manual publication workflow | P1 |
| MKT-IMP-007 | Define lead/CRM handoff and consent model | P1 |
| MKT-IMP-008 | Evaluate permitted image, campaign and marketplace tools | P2 |

## 11. Completion gate and open questions

Complete when market research, brand/content/creative, campaign and listing processes are specified; all claims and assets have evidence/rights; approval and publication are controlled; lead routing and analytics are measurable; and representative workflows pass acceptance.

Open: Which Group/business brand is first; which products/services will be marketed; which countries and languages are initial targets; which marketplaces are permitted; what free/paid budget is approved; and what product/customer data may be shared with creative and campaign providers.


## 12. Current repository implementation evidence reconciliation — 2026-12-07

**Specification remains Draft.** The current repository contains a bounded Marketing reference workflow that should be reused rather than rebuilt:

- `src/group_operating_systems/marketing/models.py`: BrandProfile, ProductMarketingBrief, CreativeAssetRecord, CampaignPlan, MarketplaceListing, MarketingLeadRecord and CampaignPerformanceSnapshot, with version/scope/jurisdiction/evidence fields.
- `src/group_operating_systems/marketing/repository.py`: scoped SQLite reference persistence and version-checked record updates.
- `src/group_operating_systems/marketing/service.py`: trusted-context and scoped permission enforcement; independent review and Owner approval; product claim evidence; creative asset rights/rendered-output verification; Finance/budget review; cross-border jurisdiction determination; platform policy; manual publication proof; lead consent; performance evidence; audit.
- `tests/test_marketing_communications_workflows.py`: synthetic-fixture tests for campaign, creative, listing, jurisdiction, lead and performance workflows.

**Boundaries:** the implementation docstring states creative generation and marketplace publication are manual/port steps. The service does not activate paid campaigns or publish listings externally. The focused tests use synthetic identity, authorizer, verifier and audit fixtures. No live social platform, marketplace, ad network, creative renderer, automated page creation or production identity/provider integration is established.

**Owner-directed human handoff requirement:** when the AI has prepared the brand/page pack but the platform requires a human to create the initial social page/account, the Marketing workflow must create one canonical Group human task visible to both Owner and VP. Either eligible person may claim it atomically, perform the external page creation, return the URL plus required evidence, and let the Marketing workflow validate and resume. The Group TaskRecord/WorkItem and HumanTalent matching components must be extended; do not create a separate Marketing human-task engine. This requirement is documented under DEC-GROUP-008 but is not implemented yet.

The DOS service catalogue, tool/provider decisions, prompt packages, evaluation suites, external integrations, KPIs and operational acceptance still require completion through the existing W0–W7 sequence.