# Owner Operating Experience, Partner Access & Revenue-First Delivery

**Status:** Owner-directed product requirements for Phase 6 planning and implementation.
**Decision date:** 2026-11-27
**Scope:** AI Group shared platform and the first operating business, TIA.

This record translates the Owner's explicit direction into delivery requirements. It does not claim that the user interface, identity provider, messaging integrations, or live commercial operations are implemented or deployed.

## 1. Product priority

The first usable experience is a practical, interactive Owner workspace, not a 3D headquarters.

The initial release must prioritize:
1. Creating and assigning work through the CEO Agent.
2. Receiving proactive CEO updates and responding to approval requests.
3. Seeing business opportunities, counterparties, outreach status, offers, pipeline stages and revenue evidence.
4. Managing human users and scoped access.
5. Operating TIA through real, authorized discovery and communication integrations.

Defer 3D offices, spatial navigation, animated avatars and expensive visual simulation until the commercial operating loop is proven and producing measurable value. A simple visual identity or text/voice representation may be used only where it materially improves usability and does not delay the commercial core.

## 2. Owner ↔ CEO interaction

The CEO is the primary executive interface for the Owner.

- Owner-initiated: the Owner can submit a goal, task, question or approval response from the dashboard and supported messaging channels.
- CEO-initiated: the CEO can proactively notify the Owner about material opportunities, completed work, blockers, exceptions, approvals and scheduled executive summaries.
- Every interaction is persisted in the platform as a traceable conversation/event/task record; Telegram, email or other channels are interfaces, never the system of record.
- The CEO converts requests into scoped tasks, selects an eligible business/unit/department/agent, tracks progress and reports outcomes.
- If no specialist business exists, the CEO may route a small, suitable task to the relevant central Group function. Creating a new company/business or making a binding commitment remains subject to Owner approval.
- Notifications must support priority, quiet hours, deduplication, delivery status and escalation controls.

Telegram remains the first messaging channel identified by the Master Project Specification. Dashboard interaction is a core product surface. Email and other channels are adapters to be enabled only after their provider, identity, privacy, cost and operational requirements are approved. WhatsApp is not assumed active.

## 3. Human user and partner access

The platform must support more than one human user even when the initial workforce has only one human Owner.

### 3.1 Invitation and enrollment
- Owner-authorized administrators can invite a person using an email address or phone number.
- The invitee receives a time-bounded invitation and establishes their own individual account; shared accounts are prohibited.
- Email/phone is a contact and enrollment route, not by itself proof of identity. Authentication and verification must be performed by the selected trusted identity provider.
- Enrollment, acceptance, suspension, revocation and recovery are auditable.
- Owner account recovery and anti-lockout protections must be preserved.

### 3.2 Scoped authorization
- Access is granted by explicit permission, role, assignment and Group/Company/Business scope; job title alone grants no access.
- A partner may be limited to one business (for example, Real Estate) and must not automatically see TIA or Group-wide confidential records.
- Permissions distinguish at least view, create, edit, assign, review, approve, export and administer actions where applicable.
- Financial, legal, commercial commitment, security, identity administration and Owner-reserved actions remain explicitly protected.
- A delegated user cannot approve their own prepared work where separation of duties applies.
- Access is rechecked at operation time and can be suspended or revoked promptly; revocation is audited.
- Audit records identify the authenticated human actor, scope, action, timestamp, result and correlation/reference ID.

### 3.3 Initial role patterns
These are role templates to be configured through the governed permission catalogue, not automatic grants:
- Owner: full Group authority, subject to protected audit and safety controls.
- Business Partner: only expressly delegated business scopes and permissions.
- Business/Department Manager: assigned operating scope, workforce and task supervision.
- Commercial Operator: assigned opportunity, customer/supplier and follow-up operations.
- Read-only Reviewer: explicitly granted records and review actions only.

No invitation may silently create a new Owner, grant Group-wide access, or bypass the existing Foundation approval and role-permission controls.

## 4. Revenue-first operating dashboard

The dashboard must expose operational and commercial outcomes, not only agent activity.

Minimum TIA views:
- Requests and buying/selling requirements.
- Discovered buyers, suppliers and counterparties, with source/evidence and verification state.
- RFQ drafts, approval state, dispatch state and follow-up history.
- Responses and normalized offers, including missing fields and source references.
- Commercial opportunity pipeline and next action/owner.
- Indicative landed cost, margin and risk with explicit assumptions and unknowns.
- Won/lost/on-hold outcomes, commission/revenue status and supporting evidence.
- Agent/task performance, exceptions, operating costs and quota consumption.

A discovered company, generated message or indicative price is not revenue. Revenue reporting must distinguish forecast, quoted, negotiated, contracted, invoiced and collected amounts where those states are supported by evidence. No financial state may be fabricated or inferred from an unverified conversation.

## 5. Real external execution requirements

Agents may perform external research and business communication only through approved, lawful and configured adapters.

Required capability chain:
1. Discover prospects and opportunities from permitted sources.
2. Inspect websites and collect traceable evidence.
3. Verify company and counterparty claims to the extent supported by reliable sources.
4. Prepare personalized, compliant RFQs and outreach drafts.
5. Obtain required approval before dispatch.
6. Dispatch through an approved provider with idempotency and delivery records.
7. Receive and associate replies/attachments with the correct business, company and request.
8. Extract offer fields while preserving original evidence and uncertainty.
9. Compare offers and calculate commercial scenarios from explicit inputs.
10. Maintain a human-visible pipeline and report outcomes.

Live external responses are not guaranteed. CAPTCHA, access restrictions, source terms, anti-spam rules, privacy requirements and provider limits must be respected. No scraping/login circumvention, unsolicited bulk messaging, fabricated contact identities, automatic acceptance of offers or binding commercial commitment is permitted.

## 6. Business extensibility

TIA is the first operating business, not the boundary of AI Group.

A future business such as Real Estate Brokerage should be onboarded through a controlled Business Setup process: business identity and scope, service catalogue, workflow, roles, data boundaries, specialist agent capabilities, permitted data sources, communication adapters, risk/compliance checks, revenue model and acceptance tests.

The shared Group Foundation, CEO interaction, user identity, permissions, audit, task orchestration, notifications and dashboard patterns should be reused. Business-specific records and permissions remain isolated. A new business is not considered operational merely because its configuration or agent personas exist.

## 7. Release boundary and acceptance evidence

The first commercial release should be accepted only when evidence demonstrates:
- Owner can securely sign in and use the mobile-friendly dashboard.
- Owner can submit work to the CEO and receive proactive, prioritized updates.
- Owner can invite a second human user, and that user can authenticate independently.
- A partner's access is limited to explicitly granted business scopes; cross-business access is denied.
- Permission revocation takes effect and is auditable.
- Task assignment, progress, completion, blockers and approval requests are traceable.
- TIA can execute a complete real-data workflow using approved providers: discovery → evidence/verification → approved outreach → response/offer intake → analysis → report.
- No outbound commercial message is sent without the required approval; duplicate dispatch is prevented.
- Revenue and pipeline states are evidence-backed and clearly distinguish forecasts from realized amounts.
- Costs, quotas, provider failures, pause/resume and recovery are observable and tested.
- Production identity, storage, hosting, backups, monitoring, security and operational runbooks are accepted.
- Owner separately approves any provider, paid service, production deployment, outbound activation and launch.

Until these conditions are met, the platform remains a reference implementation or controlled test environment, not a production-ready revenue operation.

## 8. Explicitly deferred

- 3D/VR headquarters and navigable virtual offices.
- High-cost animated avatars and real-time character simulation.
- Native mobile app if a secure responsive web dashboard and messaging adapters meet the initial need.
- Additional businesses before the TIA commercial loop and shared controls are operationally proven.

---
**Owner direction recorded:** prioritize interactive work and communication, real commercial execution and revenue evidence, and secure partner access; defer costly visual simulation.
