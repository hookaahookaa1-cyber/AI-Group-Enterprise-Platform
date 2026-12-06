# Owner-Operated AI Group, Company Factory & Digital Business Execution — Product Appendix

**Status:** Owner-confirmed product direction and governance requirements; detailed implementation design to be validated against repository specifications  
**Date:** 2026-12-06  
**Parent document:** `docs/product/GROUP_ENTERPRISE_WORKSPACE_PRODUCT_AND_ARCHITECTURE_VISION.md`  
**Applies to:** The privately operated AI Group and all projects, ventures and companies governed within it  
**Change class:** Product, architecture and governance requirements only  
**Implementation boundary:** This appendix does not authorize runtime changes, legal incorporation, account creation, domain purchases, provider activation, paid campaigns, external communications, production deployment or destructive operations.

## 1. Purpose and product identity

AI Group is being built as the Owner's own Group operating system: a private, owner-operated enterprise environment for creating, managing and operating the Owner's projects and companies. It is not being designed primarily as a SaaS product to sell to unrelated customers.

The platform may support one Owner and a very small number of trusted human executives or collaborators. It must not assume a large human workforce. AI agents, central departments, specialist capability packs, company-specific modules and external tools perform governed work on behalf of the Group and its companies.

The product target is one unified Group Workspace through which the Owner can:
- Submit ideas and decide whether they should become internal projects or independent companies.
- Establish a company blueprint and prepare its digital operating presence.
- Directly operate or delegate work to the CEO/Group Orchestrator and central departments.
- Inspect work, evidence, deliverables, leads, customers, campaigns, bookings, costs and outcomes.
- Retain final authority over ownership, irreversible actions and Group continuity.

This appendix expands the parent product vision. It does not replace the Master Execution Plan, phase gates, TIA scope or existing governance specifications.

## 2. Company Factory — idea-to-project or idea-to-company decision

Company Factory is the Group's venture-intake, assessment, classification and formation capability. It must not treat every new idea as a company by default.

### 2.1 Intake and assessment

When the Owner submits an idea to the CEO or Company Factory, the system should capture and assess, as applicable:
- The intended problem, customer, product/service and outcome.
- Whether the work is finite or represents an ongoing commercial activity.
- Market demand, competitors, differentiation and routes to market.
- Revenue model, cost structure, funding needs and expected operating commitments.
- Legal, regulatory, technical, operational and reputational constraints.
- Required departments, specialist capabilities, tools, providers and human expertise.
- Whether existing Group companies or shared services can own the work.
- Dependencies, uncertainty, assumptions and evidence quality.

The system should produce a reasoned recommendation, not an unexplained automatic classification. It must show alternatives, risks, cost ranges, assumptions, confidence and what evidence is still missing.

### 2.2 Two primary outcomes

**A. Internal Group Project / Venture**

Choose this when the idea has a defined deliverable, experiment, implementation or finite objective and does not yet require an independently operated company.

Create a governed Project or Venture workspace under the appropriate Group/company scope, with an accountable owner, participating departments, work packages, milestones, budget envelope, evidence, deliverables and closure/continuation criteria. It may later be proposed for conversion into a company if evidence supports an ongoing business.

**B. New Group Company**

Choose this when the idea represents a continuing business activity that benefits from its own company identity, customers, operations, records, financial view, risk ownership or market presence.

Prepare a Company Blueprint before activation. The blueprint should define:
- Business purpose, model, products/services, target markets and customer journeys.
- Company-specific operating model, processes, responsibilities and KPIs.
- Shared central services to be consumed from the Group.
- Company-specific departments, modules and specialist capability packs.
- Required tools, software, APIs, integrations and provider alternatives.
- Data, file, credential, security and company-isolation requirements.
- Financial model, budget proposal, costs and commercial assumptions.
- Legal, regulatory, licensing and human-review requirements.
- Digital identity, brand, domains, website, communication channels and launch plan.
- Readiness tests, dependencies, risks and staged activation criteria.

Company Factory may recommend a third disposition such as reject, defer, request more evidence, run a limited pilot, or incubate as a project before deciding. The Owner approves the classification and any consequential establishment or spending.

### 2.3 Lifecycle transitions

A project may be proposed for company formation; a company may be paused, restructured, sold, merged or closed only through its applicable governance and approval process. Conversion must preserve provenance, relevant records, artifacts, decisions, financial history and audit links. A project-to-company conversion must not silently duplicate or orphan work.

A Company record or approved blueprint is not proof of legal incorporation, licensing, domain ownership, account creation or commercial launch.

## 3. Company-specific operating design and specialist capabilities

Company Factory must generate a fit-for-purpose blueprint rather than clone a fixed company template. It should compose:
1. Shared Group Core services and controls.
2. The existing approved central departments as reusable shared services.
3. Reusable specialist capability packs where appropriate.
4. Company-specific modules and workflows.
5. External providers and software behind governed adapters.

For example, an engineering company may require CAD drafting, 2D/3D modeling, structural analysis, simulation, design review, technical documentation and manufacturing interfaces. A trading company may need sourcing, RFQ, supplier qualification, logistics and booking workflows. A product business may need product development, quality, procurement, production coordination, sales and after-sales service.

The blueprint must identify for each capability its business owner, inputs/outputs, required expertise, tools/APIs, execution environment, data sensitivity, quality criteria, validation requirements, cost and approval boundaries. Engineering outputs that affect safety or regulated structures require appropriately qualified human review; AI-generated calculations or drawings must not be represented as certified professional approval.

Do not add every specialist discipline to the Shared Group Core. Reuse shared contracts and services, while keeping domain-specific logic in capability packs or company modules.

## 4. Digital Company Factory — from blueprint to an operating digital presence

The target is not merely to create a company record or recommend a website. Once the Owner approves a Company Blueprint and the relevant activation steps, the responsible central departments should be able to prepare, create, connect and operate the company's digital business presence through approved tools and APIs.

The company retains its own identity and assets while using shared Group execution engines.

### 4.1 Digital identity and asset inventory

For each company, maintain a company-scoped profile covering, where relevant:
- Legal name, trading name, display name, brand, positioning and approved brand assets.
- Domain names, DNS, website, landing pages, web applications and customer/supplier portals.
- Social profiles and pages, such as Facebook, Instagram, LinkedIn and other relevant channels.
- Official mailboxes, messaging accounts, telephone/contact channels and support endpoints.
- Provider/platform accounts, account ownership, authorized administrators, delegated access, verification and recovery arrangements.
- Credential/secret references stored in an approved secrets mechanism, never exposed in ordinary prompts, logs or documentation.
- Ownership evidence, terms, renewal dates, billing responsibility, lifecycle state and audit trail.

Not every company needs every channel. Company Factory selects channels based on the business model and approved blueprint. Accounts, audiences, content, credentials, analytics and reputation must remain scoped to the correct company. A shared Marketing department must never accidentally publish or communicate as another company.

### 4.2 Website and digital asset creation

The relevant departments should be able to:
- Define site architecture, pages, navigation, content and conversion goals.
- Generate and review copy, images, video, graphics and other approved assets.
- Build websites, landing pages, product pages, forms and portals using approved platforms or deployment pipelines.
- Configure company-owned domains and DNS through approved providers.
- Test accessibility, responsive behavior, performance, security, links, forms, privacy notices and analytics.
- Connect approved CRM, lead routing, customer support, booking, payment or other business systems where required.
- Maintain versions, backups, ownership records, deployment history and rollback capability.

A generated preview or local prototype is not a live public website. Domain registration, DNS changes, paid hosting, production deployment, public launch and collection of personal data each require the appropriate approval and operational checks.

### 4.3 Social and communication channels

The responsible departments should be able to prepare and, when approved integrations and permissions exist:
- Create or configure company pages/profiles.
- Prepare profile descriptions, branding, contact information and channel settings.
- Plan content calendars and campaigns.
- Generate channel-specific text, images, video and other creative assets.
- Schedule and publish approved posts.
- Monitor comments, messages, mentions and engagement.
- Route inquiries to the correct company workflow and responsible function.
- Report channel performance and preserve relevant evidence.

Creating a profile, obtaining verification, accepting platform terms, granting administrator access, publishing public content or sending messages externally must use the platform's authorized mechanisms and required human approval. The system must not bypass platform restrictions or misrepresent identity.

## 5. Digital business operations — leads, marketing, sales and bookings

The goal is end-to-end business execution, not simply content generation. Depending on the company's approved business model, central departments and company modules should support the following lifecycle.

### 5.1 Market discovery and lead generation

- Research target markets, segments, competitors and potential customers.
- Discover leads from permitted and appropriately licensed/public sources or approved providers.
- Capture source, collection time, confidence, company scope and lawful-use restrictions.
- Deduplicate, enrich and qualify leads using approved criteria.
- Store leads in the correct company's CRM or lead workspace.
- Score and prioritize opportunities with explainable factors.
- Assign follow-up tasks and track conversion outcomes.

Personal data collection, enrichment, retention and outreach must follow applicable law, platform terms, consent/legitimate-basis requirements and the Group's privacy policy. No indiscriminate scraping, unauthorized account access or purchase of lead lists without review.

### 5.2 Marketing and promotion

- Develop company-specific positioning, offers, campaign strategy and budgets.
- Produce and validate promotional materials.
- Prepare organic and paid campaign plans across approved channels.
- Route paid spend, claims, discounts and public campaigns through approval thresholds.
- Execute only through authorized company accounts and approved integrations.
- Track spend, impressions, reach, leads, conversion and attributable revenue where measurable.
- Compare results with objectives and recommend evidence-based optimization.

A campaign proposal is not authorization to spend or publish. The approval record must identify the company, account, channel, audience, content/version, budget ceiling, schedule and action being authorized.

### 5.3 Customer communication and sales workflows

- Receive and classify inquiries from company-owned channels.
- Provide approved product/service information and answer routine questions within defined policy.
- Qualify prospects and route complex, sensitive or high-value cases to the appropriate human.
- Prepare quotations, proposals, order information and follow-ups.
- Track customer status and handoffs in the company's records.
- Keep a traceable history of external communications and commitments.

Agents must not make unapproved contractual promises, grant unauthorized discounts, alter binding terms or represent that a human has approved something when they have not.

### 5.4 Booking, appointments, orders and service delivery

Where relevant, a company should be able to configure and operate:
- Product/service availability, schedules, capacity and booking rules.
- Customer booking forms, appointment calendars and confirmation flows.
- Reservation changes, cancellations, waitlists and reminders.
- Order intake, status updates, fulfillment handoffs and after-sales service.
- Notifications through approved email, messaging or platform integrations.
- Deposits, payments, refunds or other financial actions only through separately authorized payment workflows.
- Reconciliation of booking/order records with actual service delivery and financial records.

The workflow must handle duplicate requests, unavailable capacity, failed notifications, cancellations and ambiguous payment/provider outcomes safely. It must distinguish a requested booking from a confirmed booking and a confirmed booking from a completed service.

### 5.5 Continuous operation and improvement

Each company should receive a measurable operating loop:
- Monitor channel, lead, sales, booking and service queues.
- Detect missed follow-ups, failed integrations, bottlenecks and service exceptions.
- Produce periodic operational and commercial reports.
- Compare actual results with approved targets and budgets.
- Recommend changes to offers, channels, workflows, tools or staffing.
- Preserve source evidence and decision history.

These capabilities are target requirements. They become operational only after the relevant workflow, provider adapter, permissions, testing, privacy/security review and activation gate are implemented and accepted.

## 6. Owner and trusted human executive governance

The platform must support a small human leadership model without assuming that all authority is concentrated in multiple departments or a large board.

### 6.1 Owner / Principal Owner

The Owner is the ultimate authority for the Group. The Owner retains exclusive control over:
- Ownership and transfer of Group control.
- Appointment/removal of the highest trusted executive and changes to that executive's authority.
- Changes to the Owner's own account, recovery methods and ultimate control credentials.
- Permanent deletion or irreversible destruction of Group-wide or company-critical records, systems, backups or evidence.
- Total shutdown, dissolution or irreversible decommissioning of the Group or any company.
- Cancellation, termination or irreversible shutdown of a phase, program or critical workstream where this would destroy or abandon approved work.
- Any other action explicitly reserved to the Owner in the authority register.

The system must make these reserved actions unavailable to delegated executives and agents, not merely hide them in the user interface.

### 6.2 Deputy Chair / Trusted Executive

The Owner may appoint one additional trusted human as Deputy Chair, Vice Chair or Executive Assistant to the CEO (the exact title is configurable and does not itself determine permissions).

The intended default is broad operational authority:
- View Group and company status, reports, evidence and dashboards within granted scope.
- Review, comment on, challenge and recommend decisions.
- Create and manage projects, tasks, plans and work packages.
- Coordinate and assign departments and company operations.
- Approve routine operational work and spending within explicitly configured limits.
- Operate approved workflows and integrations within delegated scope.
- Monitor performance, risks, incidents and deadlines.
- Request reviews, pause unsafe individual executions where authorized, and escalate matters to the Owner.
- Prepare proposals for company formation, restructuring, launch, suspension or closure for Owner decision.

The Deputy must not have authority to:
- Shut down or dissolve the Group.
- Shut down, dissolve or irreversibly deactivate a company.
- Permanently delete Group/company data, source artifacts, audit evidence, backups or critical infrastructure.
- Cancel or irreversibly terminate an approved phase, program or critical workstream.
- Remove, replace, lock out or weaken the Owner's ultimate control, recovery or reserved authority.
- Transfer ownership or grant equivalent ultimate control to another person.
- Override an Owner-reserved decision or convert a recommendation into approval.

The Deputy's broad permissions are still bounded by company scope, role, budget, risk class, legal requirements and explicit approval thresholds. The role is not an unrestricted superuser.

### 6.3 Agents and automated departments

AI agents, including the CEO/Group Orchestrator, are delegated execution identities, not owners. They may plan, recommend, assign and execute only within explicit machine-readable permissions and approved workflows.

No agent may grant itself permissions, elevate a human's role, change the Owner's reserved authority, disable audit/security controls, or perform a reserved destructive action. Agent permissions must be attributable to an accountable human authority and revocable without destroying records.

## 7. Protected actions, shutdown safeguards and continuity

The platform must distinguish routine reversible operations from high-impact or irreversible actions.

### 7.1 Action classes

- **Class A — Routine/reversible:** ordinary task updates, drafts, research, internal assignments and other low-impact actions within mandate.
- **Class B — Material but bounded:** external communications, publication, lead outreach, campaign activation, budget commitments, account configuration and other actions requiring policy-based approval or limits.
- **Class C — Critical/irreversible:** permanent deletion, ownership/control changes, company dissolution, Group shutdown, irreversible phase/program cancellation, destruction of critical data or backups, and disabling essential security/audit/recovery controls.

Exact classifications and thresholds must be maintained in a versioned authority and action register. The same action may require a higher class depending on scope, amount, legal effect or reversibility.

### 7.2 Non-delegable protections

Class C actions are Owner-reserved by default. A Deputy or agent may prepare a proposal and supporting impact analysis, but cannot execute it. The interface and backend authorization layer must both enforce this restriction.

For any approved critical action, require:
- A clear description of the exact target and consequences.
- Impact analysis, dependencies, affected companies/projects/phases and recovery implications.
- A fresh, explicit Owner authorization tied to the exact proposal/version.
- Strong authentication/step-up verification where supported.
- A deliberate confirmation step and recorded audit event.
- A tested backup/recovery or continuity plan where technically applicable.
- A cooling-off or second confirmation mechanism for particularly destructive actions, if adopted in the detailed security design.

Do not treat a general instruction, silence, prior approval or Deputy recommendation as authorization for a destructive action.

### 7.3 Safe pause versus destructive shutdown

The system should provide narrowly scoped, reversible safety controls. An authorized executive may be allowed to pause a specific external execution, campaign, integration or unsafe job to prevent immediate harm, subject to scope and audit. A temporary safety pause must not delete work, cancel a whole phase, destroy state or silently become permanent shutdown.

Resumption, cancellation and permanent decommissioning must be separate actions with distinct permissions. A broad emergency stop, if implemented, should default to containment/pause rather than deletion and must preserve logs, state and recovery capability.

### 7.4 Continuity and recovery

The design should protect against accidental or malicious disruption through:
- Separate Owner and Deputy identities; no shared login.
- Least-privilege roles and scoped delegated permissions.
- Strong authentication and secure recovery.
- Immutable or tamper-evident audit records where feasible.
- Versioned plans, artifacts, configuration and decision history.
- Backups and tested restoration for critical records and infrastructure.
- Revocation of delegated access without deleting the delegate's audit history.
- Alerts to the Owner for attempted reserved actions, privilege changes and critical control failures.

These are requirements for the detailed security and operations designs; they do not claim that current infrastructure already provides them.

## 8. Unified command and operating experience

The Owner Workspace should make it easy to:
- Submit an idea to Company Factory or route a request directly to an existing department/company.
- See whether an idea is being assessed as a project, pilot or company.
- Review and approve a Company Blueprint and its activation plan.
- Track website, social, marketing, CRM, lead, booking and customer-operation readiness.
- Inspect work queues, deliverables, evidence, spend, risks and outcomes by company.
- Delegate work to the Deputy within explicit limits.
- Receive escalations and protected-action requests in an Owner decision inbox.

The CEO-mediated and direct-routing models in the parent vision remain valid. Both must apply the same permissions, audit, company scoping, approval and cost controls.

## 9. Required records and traceability

The conceptual model should support, or explicitly link to, records for:
- Idea, assessment, evidence and classification decision.
- Project/Venture and Company Blueprint.
- Company formation/readiness checklist and lifecycle events.
- Company digital identity, asset inventory and channel connection status.
- Website/app deployment, content version and rollback record.
- Social profile, campaign, publication approval and analytics snapshot.
- Lead, source, qualification, consent/lawful-use metadata and follow-up.
- Customer, inquiry, quotation, order, booking, cancellation and service outcome.
- Provider account reference, credential reference, permission grant and integration health.
- Human role, delegated authority, approval limit and reserved-action policy.
- Critical-action proposal, Owner authorization, execution result and recovery evidence.

Each record must carry stable identity, company/group scope, ownership, timestamps, lifecycle, provenance and access policy as appropriate. Personal data and secrets must be protected according to their sensitivity.

## 10. Acceptance criteria

The eventual product must not be declared complete merely because a blueprint or dashboard screen exists. Evidence should demonstrate that:

1. A submitted idea is assessed and can be routed to an internal project, pilot, new company, deferment or rejection with a reasoned, evidence-linked recommendation.
2. A Company Blueprint can be generated with business model, shared services, specialist capabilities, tools, risks, costs, digital identity and readiness requirements.
3. Company-specific capabilities can be added without duplicating or contaminating the Shared Group Core.
4. A company website can be prepared, tested, approved, deployed through an authorized path and rolled back with traceability.
5. Company-owned social channels can be connected and operated without cross-company identity leakage.
6. Leads can be sourced lawfully, qualified, stored under the correct company and tracked through follow-up and conversion.
7. Marketing campaigns can be planned, approved, executed within a budget ceiling and measured against evidence.
8. Customer inquiries, bookings/orders, changes, cancellations and service outcomes are traceable and correctly distinguished by lifecycle state.
9. Provider failures, duplicate events, rate limits, ambiguous outcomes and credential revocation are handled safely.
10. The Owner can appoint a Deputy with broad but explicitly bounded authority.
11. The Deputy can perform authorized operations but cannot execute Group/company shutdown, irreversible phase cancellation, permanent destructive deletion or Owner-control changes.
12. Reserved-action restrictions are enforced server-side/API-side, not only through UI visibility.
13. The Owner receives alerts and auditable evidence for attempted protected actions and critical authority changes.
14. Backup, restore, access revocation and continuity procedures are tested for the critical services in scope.
15. All external publication, outreach, paid spend, legal commitments, account ownership changes and production activations respect the applicable approvals.

## 11. Relationship to existing plans and implementation sequencing

This appendix is an extension of the parent product vision, not a new execution phase and not a reason to pause active work.

- Preserve the canonical W0–W7 sequence, current blockers and acceptance gates.
- Do not interrupt TIA implementation or silently broaden TIA's scope.
- Map requirements to existing departments, workflows, company isolation, provider adapters, Company Factory, identity and governance specifications before creating new implementation work.
- Prioritize security, authority enforcement, company scoping and requirements directly affecting active components.
- Add other requirements to the appropriate backlog and phase only after dependency and readiness review.
- Separate documentation, prototype, tested integration, production activation and launch authorization.
- No legal incorporation, account creation, domain purchase, paid subscription, public publication, personal-data processing at scale or destructive operation is authorized by this appendix alone.

## 12. Decision register

### Owner-confirmed direction captured here
- AI Group is the Owner's own private Group operating system, not primarily a product intended for resale as SaaS.
- Company Factory must distinguish finite internal projects from continuing businesses that warrant independent companies.
- A company should receive a tailored operating blueprint and digital identity rather than a generic cloned template.
- Central departments should ultimately perform real digital business operations for each company, including websites, social channels, lead generation, promotion, customer communication and booking/order workflows where relevant.
- The Owner may work with a second trusted human executive who has broad operational authority but cannot shut down the Group, shut down companies, irreversibly cancel phases or perform other Owner-reserved destructive actions.
- The Owner retains ultimate authority over ownership, reserved actions and Group continuity.

### Architecture recommendations requiring detailed design
- Use a versioned authority/action register with server-side enforcement.
- Use separate human identities, scoped delegated roles, explicit limits and tamper-evident audit.
- Make protected shutdown/deletion controls Owner-only and require strong confirmation.
- Treat temporary safety pause as distinct from permanent cancellation or shutdown.
- Build Company Factory as a governed workflow composed of assessment, blueprint, project/company routing, capability planning, digital provisioning and lifecycle management.
- Build company digital operations as reusable departmental services with strict company-scoped identity, accounts, data and credentials.

### Explicit approvals still required
- Appointment of a named Deputy and the exact role/title.
- Exact delegated permission matrix, spending limits and approval thresholds.
- Any legal formation, account ownership, domain registration, paid provider, external publication, paid campaign or production integration.
- Detailed classification of protected actions and emergency procedures.
- Any runtime, schema, API, security, deployment or production change.

---

**Implementation boundary:** This appendix records the target operating model and safeguards. It does not claim that the described workflows, integrations, security controls or digital assets are already implemented. It does not alter the canonical execution order or authorize production actions.
