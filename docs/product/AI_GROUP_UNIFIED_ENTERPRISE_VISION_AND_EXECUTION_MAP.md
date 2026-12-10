# AI Group Unified Enterprise Vision & Execution Map

**Status:** Owner-approved product direction and adopted design requirements under DEC-GROUP-003; implementation remains dependency- and evidence-controlled  
**Date:** 2026-12-06  
**Repository baseline:** refreshed on 2026-12-06 from current `main` during DEC-GROUP-003 reconciliation  
**Parent product direction:** `docs/product/GROUP_ENTERPRISE_WORKSPACE_PRODUCT_AND_ARCHITECTURE_VISION.md`  
**Canonical execution plan:** `docs/implementation/MASTER_EXECUTION_PLAN.md` (current documentation branch version 3.0; PR #1012 unmerged)  
**Scope:** Documentation and requirements traceability only

> This document consolidates Owner-approved product direction and adopted design requirements under DEC-GROUP-003, mapping them to the existing W0–W7 sequence. It does not replace source specifications, the Architecture Master Register, the Decision Register, the Master Execution Plan, Phase Tracker or active issue acceptance criteria. It creates no new phase. Runtime, database/schema, API, permission, provider, credential, deployment, production and external-business actions remain subject to dependency evidence and applicable explicit Owner authorization.

---

## 1. Purpose and governing product identity

AI Group is the Owner's private, owner-operated Group operating and management system for creating, managing and operating the Owner's projects, ventures and companies. It is built and validated for internal Group use first. It may remain permanently private.

The governing commercial principle is **Personal First — Commercial-Ready by Architecture — Commercialization Only if Financially Justified**, recorded as `DEC-GROUP-002`. A future external-customer edition is conditional on measured internal operating and financial results and a separate explicit Owner decision. Customer onboarding, SaaS control plane, subscriptions, billing, commercial metering, quotas, external support operations and customer launch are not current requirements or blockers.

The platform target combines:

- One Group-level Owner Workspace and executive command center.
- CEO / Group Orchestrator coordination.
- The existing nine central departments, with no tenth department.
- Independent Company workspaces, data, workflows, budgets, identities and outcomes.
- Reusable shared Group services.
- Reusable Specialist Capability Packs and Company-Specific Modules.
- Provider-neutral adapters and controlled external integrations.
- Unified work, artifact, evidence, decision, approval, audit, finance and reporting experiences.

**Company Workspace is an operating environment, not proof that a company is operational.** A Company record, a Blueprint, a prepared integration or a dashboard screen must not be described as an operating business without the corresponding end-to-end evidence and acceptance.

## 2. Authority, terminology and source hierarchy

### 2.1 Authority labels used in this document

- **Owner-confirmed / Approved:** explicitly established by an approved Owner decision or accepted product direction.
- **Existing plan requirement:** already present in the canonical Master Execution Plan or approved architecture/implementation source.
- **Adopted design requirement:** a recommendation explicitly accepted by the Owner under DEC-GROUP-003; implementation is staged within existing W0–W7 dependencies.
- **Proposal / recommendation:** a design refinement not yet explicitly accepted; not approved merely by appearing in this document.
- **Open decision:** requires an explicit Owner decision before the affected action.
- **Evidence status:** implemented, partially evidenced, not evidenced, or gated; must be checked against current source, tests, exact-head CI and operational evidence.

### 2.2 Governing sources

1. Latest explicit approved Owner decisions, including `DEC-GROUP-002`, `DEC-EXEC-001`, `DEC-VENTURE-001`, `DEC-ORG-001`, and the relevant entries in `docs/governance/DECISION_REGISTER.md`.
2. `docs/product/GROUP_ENTERPRISE_WORKSPACE_PRODUCT_AND_ARCHITECTURE_VISION.md`.
3. `Architecture_Master_Register.md` (Owner-supplied project reference; no matching tracked file was found at the repository root or under `docs/architecture` in the inspected main tree).
4. `AI Group – Organizational & Leadership Manual.md` (Owner-supplied project reference; no matching tracked file was found under `docs/organization` in the inspected main tree), together with the tracked department/organization specifications.
5. `Implementation_Master_Blueprint.md` (Owner-supplied project reference; no matching tracked file was found in the inspected repository tree) and the canonical tracked `docs/implementation/MASTER_EXECUTION_PLAN.md`.
6. `docs/implementation/AI_GROUP_ENGINE_COMPLETION_PROGRAM.md`, `docs/implementation/IMPLEMENTATION_DEPENDENCY_MAP.md`, `docs/implementation/PHASE_TRACKER.md`, active issues and exact implementation/test evidence.
7. Provider, capability, Company Factory, security, persistence, audit and operational specifications referenced by those sources.
8. Open PRs are proposals only until merged and reconciled; a green check does not grant approval.

### 2.3 Two distinct L0–L4 models

Do not conflate:

- **Capability placement:** L0 Shared Group Core; L1 Central Department Function; L2 Reusable Specialist Capability Pack; L3 Company-Specific Module; L4 External Provider/Tool.
- **Authority hierarchy:** the Owner/CEO/Director/Employee/Reviewer-Approver levels defined in the Organization Manual and Architecture Master Register.

They are orthogonal models. Every specification should name which model it uses.

## 3. Live repository and proposal reconciliation

### 3.1 Main baseline

At the time this document was prepared, GitHub reported `main` at:

`ebe6f04abe70418d89a45a842c84b046f555e80f`

The Master Execution Plan fetched from main is version 1.96. Its existing sequence is W0 baseline reconciliation, W1 shared Foundation, W2 canonical execution/shared services, W3 nine departmental P0 capabilities, W4 Company Factory under AD-066, W5 cross-department scenarios, W6 operations/security/continuity and W7 Group enterprise acceptance. TIA production integration remains after W7; Day-One launch remains a separate Owner decision.

### 3.2 Open proposals inspected

| PR | Live state | Exact head | Base at PR creation | Content and disposition |
|---|---|---|---|---|
| #985 Company Digital Identity | Open, not merged; mergeable reported true | `65975c17a4fdb157b7fefbd808ab200f49283d9c` | `37fa5c5b584f6d103c2e849157dc2bba629a8feb` | Adds §16 to the Group Workspace Vision: company-owned brand/domains/websites/social/mailboxes/channels, identity lifecycle, exact company resolution and publication controls. Proposal only until merged. |
| #988 Owner-operated Company Factory Appendix | Open, not merged; mergeable reported true | `722a7b3c23aa693c13d80e6ee2a23e323accec03` | `f4893ced3025477422e2f762c50ee8a29e12ca0d` | Adds `OWNER_OPERATED_GROUP_COMPANY_FACTORY_AND_DIGITAL_OPERATIONS_APPENDIX.md`: product identity, project/company classification, tailored Blueprint, digital operations, Deputy, protected actions and pause/shutdown safeguards. Proposal only until merged. |

Both PRs target `main`, but their recorded base SHAs predate the current main SHA above. GitHub reported each as mergeable at inspection time; that is not equivalent to current-base review, CI acceptance or approval. Before either is merged, refresh its diff against current main, preserve unique requirements, resolve overlaps, and verify required workflows against the exact final head. Do not merge stale branches wholesale.

The #985 and #988 descriptions explicitly limit their scope to documentation and do not authorize account creation, domain purchase, external publication, paid services, provider activation, production changes or legal formation.

## 4. Unified operating model

### 4.1 Idea intake and classification

An Owner idea or opportunity enters the existing Company Factory / venture-intake process. It is evaluated with evidence, assumptions, unknowns, confidence, rationale, risk, resource needs and financial/operational feasibility.

Preserve the more detailed existing classification vocabulary in W4:

- Idea.
- Bounded Project.
- Continuing Operating Business.
- Platform Company Record.
- Legal Entity.

These are distinct classifications and are not an automatic linear funnel. In particular, a Platform Company Record is not proof of legal incorporation. A bounded internal project has an objective, deliverable, owner, time boundary, budget/limits and closure criteria; a continuing operating business may justify a separate Company Blueprint and Company scope.

Use `DEC-VENTURE-001`: D07 coordinates; D03, D06, D05 and D01 participate as mandatory functions; D02, D08, D09 and D04 are conditional based on venture characteristics; independent review is outside the preparation team. This policy does not create another department or grant dispatch, spending, incorporation or external-commitment authority.

The Owner decision must bind the exact assessment and Blueprint version where relevant. A recommendation is not a formation or activation authorization.

### 4.2 Tailored Company Blueprint

The Blueprint is composed from reusable, versioned components; it is not a single generic company template and it is not a new platform core for each company.

Minimum Blueprint sections:

1. Business model, products/services, target markets and geography.
2. Company purpose, operating model, lifecycle and measurable outcomes.
3. Required Group services and accountable central departments.
4. Specialist Capability Packs and Company-Specific Modules.
5. Required workflows, task types, inputs, outputs and quality criteria.
6. Data domains, records, files, privacy classification and company boundaries.
7. Digital identity and channel requirements, if relevant.
8. Tool/provider requirements, alternatives, cost estimates and portability.
9. Roles, approval thresholds, budget controls and workforce/capacity needs.
10. Legal, regulatory, security, operational and continuity risks.
11. Readiness tests, acceptance evidence and activation prerequisites.

The Company Factory preflight and reference provisioning must remain non-activating. Planning or Registry provisioning must not silently create agents, grant permissions, activate integrations, spend money, form a legal entity or launch a business.

### 4.3 Shared department execution and independent company identity

The nine central departments are shared organizational services. Their implementation, tools and workflows may be reused across companies, while the consuming company's records, customers, suppliers, content, credentials, budgets, approvals and audit trail remain company-scoped.

Every external action must resolve the exact Company identity and authorized channel before execution. Reusing a shared Marketing or Technology engine must never permit one company's agent context, brand, account, mailbox, customer data or performance results to leak into another company.

### 4.4 Digital company operations

The target lifecycle, when relevant to a company's approved business model, includes:

- Digital presence: website, application, portal, domain and DNS.
- Brand and channels: social profiles, official mailboxes, sender identities and contact channels.
- Market discovery: market/competitor research, lawful lead sourcing, provenance, deduplication and qualification.
- Marketing: positioning, content, campaign planning, approval, publication, spend control and analytics.
- Sales/customer operations: inquiries, qualification, approved product information, quotations, follow-up and escalations.
- Bookings/orders: availability, booking request/confirmation, changes, cancellation, fulfillment and service completion.
- Continuous improvement: queue monitoring, missed follow-ups, exception detection, performance analysis and evidence-backed recommendations.

These are target requirements, not a statement that all workflows or external integrations are currently implemented. Personal-data collection, enrichment and outreach require lawful source/use controls, privacy review and platform compliance. Agents cannot make unapproved contractual promises, grant unauthorized discounts, spend, publish, or claim human approval.

### 4.5 Specialist capability model

Keep department ownership, capability execution and provider/tool implementation separate:

- Department owns the business function and service outcome.
- Capability defines a bounded professional ability and its contract.
- Workflow coordinates capabilities, approvals, agents/humans, tools and evidence.
- Provider/tool implements part of a capability behind a governed adapter.

Examples:
- Engineering company: CAD, 2D/3D modeling, BIM, structural analysis, simulation/CAE, design review, technical documentation and potentially CAM/PLM.
- Trading/procurement company: market intelligence, buyer/supplier discovery, RFQ, quote comparison, supplier management, logistics and shipment coordination.

Place reusable specialist disciplines in L2; company-specific processes/data in L3; generic trust, identity, workflow, audit and provider contracts in L0; departmental accountability in L1; actual tools/providers in L4. Do not move specialist domain logic into Shared Core and do not create new central departments merely to host a discipline.

Every Capability Pack should declare: stable ID/version, accountable department, placement, supported business outcomes, input/output schema, workflow, required scope/permissions, data classification, tools/providers, alternatives, failure modes, cost attribution, evidence/provenance, quality metrics, conformance tests, operational owner and lifecycle/deprecation policy.

### 4.6 Owner, CEO, Vice President and protected actions

The Owner/President retains ultimate authority and Owner-reserved institutional powers. The AI Group CEO/Group Orchestrator manages execution within its explicit mandate. The Vice President has broad executive and commercial authority substantially equivalent to the President for ordinary lawful business creation, company establishment and operations within binding Board decisions, approved Group strategy/policies, budgets/capital limits and applicable law, as recorded in DEC-GROUP-007. The Vice President does not hold institutional sovereignty and cannot alter the Presidency, Board composition, binding Board resolutions, Group existence, ownership/control or other expressly reserved powers.

The initial human execution pool consists of the Owner/President and Vice President. Both can perform suitable human-required work; either may accept a shared human task where eligible. This is separate from the AI employee/agent workforce and does not make the two humans interchangeable for Owner-reserved, statutory-signatory, qualification-specific or approval-only actions. DEC-GROUP-008 governs shared task distribution and execution tracking.

Protected actions must be enforced server-side at every applicable application/API/service boundary; UI hiding is insufficient. Preserve the distinction between Pause (reversible containment), Suspend (held pending review), Resume (separately authorized continuation), Cancel/Close (explicitly scoped termination), and permanent decommission/destruction (irreversible and Owner-reserved where specified). No emergency-stop control may silently become destructive deletion. Preserve audit, state, evidence and recovery paths. Role authority does not automatically create runtime permissions.

### 4.7 Future commercial option

Keep the DEC-GROUP-002 Personal First rule. Architecture should preserve clean Group/Company scopes, provider-neutral interfaces and reusable capabilities, but must not add speculative customer tenancy, customer onboarding, billing, subscriptions or SaaS control plane now. If commercialization is later approved, require a separate design and verified backend isolation of customer data, files, workflows, permissions, credentials, budgets and audit—not merely a separate login or URL.

## 5. Requirements traceability to W0–W7

The requirements below are mapped to existing stages. They do not add a stage, change a gate, or authorize implementation ahead of dependencies.

| ID | Requirement / outcome | Existing stage | Dependencies | Required verification | Acceptance evidence |
|---|---|---|---|---|---|
| UEV-001 | Maintain one source-backed vision/decision/PR/requirement inventory | W0 | Current main, source hierarchy, live PR/issue/CI state | Link and freshness audit; stale-base detection | Every P0 requirement has source, owner, stage, dependency, test and next action |
| UEV-002 | Preserve Group/Company/Business scope and cross-company isolation | W1; exercised W5/W7 | W1 identity, persistence, authorization and audit | Negative cross-company tests for records, files, search, tools, agents, analytics and audit | No cross-scope read/write/action via direct, CEO-routed or delegated paths |
| UEV-003 | Enforce Owner-reserved actions at backend/API boundary | W1; exercised W5/W7 | Canonical identity, authorization, audit, protected-action contract | Attempt each protected action as CEO, Deputy, director, employee, agent and alternate API path | All non-Owner attempts fail closed and are auditable; Owner action requires fresh scoped approval and recovery checks |
| UEV-004 | Implement separate Owner and Vice President human identities and DEC-GROUP-007 executive authority without conflating role authority with technical permissions | W1; W2; exercised W5/W7 | Approved authority model, stable human principals, identity/session lifecycle, exact-scope grants, audit | Role/scope matrix; Board/Owner-reserved action denials; revocation and session invalidation | No shared login; VP delegation is explicit, bounded and auditable; no institutional sovereignty or automatic permission grant |
| UEV-005 | Distinguish pause/suspend/resume/close/permanent destruction | W1 design; W2 lifecycle; W5/W6 tests | State-transition contract, task/operation lifecycle, audit/recovery | State-machine tests incl. retries, restart, partial failure and unauthorized transitions | Reversible pause preserves state; resume/close/destruction are distinct authorized transitions |
| UEV-006 | Company Factory classifies Idea/Project/Business/Platform Company/Legal Entity | W3 D07/D03/D06/D05/D01; W4 | W2 task/decision/evidence services; DEC-VENTURE-001 | Positive, negative, ambiguous and reclassification tests | Evidence-backed classification with rationale, unknowns, confidence and Owner override; no implicit legal status |
| UEV-007 | Generate versioned, activity-specific Company Blueprint | W4 | UEV-006, capability catalogue, department services, cost/risk inputs | Golden Blueprint cases across materially different business types | Blueprint covers all required sections; changes versioned; exact approved version bound to decision |
| UEV-008 | Select shared department services without cloning departments per company | W3/W4 | Nine departmental P0 contracts, service catalogue, company scopes | Multi-company service consumption tests | Shared implementation reused; records, budgets, credentials, approvals and outcomes remain company-scoped |
| UEV-009 | Resolve company-owned digital identity before external action | W1 design/identity; W3 D02/D08/D05; W4; W5/W6 | Identity, secrets, company scope, provider adapter and approval | Wrong-company page/mailbox/domain, revoked access, wrong content version, ambiguous provider result | Wrong identity is denied; successful actions preserve company/channel/content/approval/provider evidence |
| UEV-010 | Govern website/domain/portal lifecycle | W3 D02/D08/D05; W4/W5/W6 | Digital identity, provider lifecycle, release/change controls | Build/test/approval/deploy/rollback with deterministic fake or approved sandbox | Correct company ownership, version, approvals, deployment result and rollback evidence; no unauthorized purchase/publication |
| UEV-011 | Govern social profiles, mailboxes and communication channels | W3 D02/D08/D05; W4/W5/W6 | Company identity, secret lifecycle, account access, legal/platform review | Account-scope, role, recovery, revocation, publication and sender tests | No cross-company channel use; ownership/admin/recovery/renewal and outbound actions auditable |
| UEV-012 | Lead discovery, provenance, lawful-use metadata, qualification and follow-up | W3 D03/D05/D08; W5 | Research service, company CRM/record scope, privacy/legal policy | Source provenance, deduplication, consent/lawful-use, retention, wrong-company and outreach approval tests | Every lead has source/time/confidence/company scope/use restrictions and traceable disposition |
| UEV-013 | Marketing campaigns with approvals, budget ceilings and measurable outcomes | W3 D06/D08; W5/W6 | Company identity, finance budget controls, provider adapters, approval service | No-spend/no-publish denial; budget overrun; duplicate/ambiguous provider outcome | Exact company/account/content/audience/schedule/ceiling authorized; actual results distinguished from estimates |
| UEV-014 | Customer inquiry, sales and outbound communication workflows | W3 D01/D05/D08; W5 | Company records, identity/channel, approval and escalation | Unapproved promise/discount, wrong sender, missing consent, retry and handoff tests | Approved responses and communications traceable; sensitive/high-value matters escalate |
| UEV-015 | Booking/order lifecycle distinguishes requested, confirmed, fulfilled and completed | W3 D01/D02/D06; W5/W6 | Task/workflow state, capacity, finance/payment boundaries, notification adapters | Duplicate request, capacity conflict, cancellation, failed notification, ambiguous payment | Correct idempotent state; booking confirmation distinct from request; payment/fulfillment evidence separate |
| UEV-016 | Reusable Specialist Capability Packs and Company-Specific Modules | W3/W4; exercised W5/W7 | Placement model, capability contract, service catalogue, provider lifecycle | Pack conformance, version compatibility, cross-company reuse and replacement tests | Pack has owner, contract, tests, data/scope/cost rules; company modules do not contaminate Core |
| UEV-017 | Provider replacement without business-workflow rewrite where contracts permit | W1/W3 design; W6/W7 acceptance | Provider-neutral interface, conformance suite, secrets and operations | Contract conformance, outage, timeout, rate limit, switch/rollback and unknown-outcome tests | Business workflow remains stable; no silent paid fallback or unapproved data transfer |
| UEV-018 | Group and company financial/operational reporting with provenance | W2/W3 D01/D06; W5/W6 | Canonical records, finance controls, reporting read models | Scope, period, currency, source freshness, actual-vs-forecast, shared-cost and intercompany tests | Every metric traceable to source, scope, period, status and calculation; no unsupported consolidated claim |
| UEV-019 | Evidence and file artifacts usable across company workflows | W1/W2; W5/W6 | Durable persistence, exact-scope authorization, evidence and file lifecycle | Cross-scope access, versioning, content validation, backup/restore and incomplete-history tests | Metadata, bytes and extracted content are distinguished; access and recovery evidenced |
| UEV-020 | End-to-end company readiness and controlled activation | W4/W5/W6/W7 | UEV-002–019 as applicable; existing stage gates | Idea-to-company scenario, negative side-effect tests, operational readiness | Separate digital, operational, commercial and legal/regulatory readiness; activation only after applicable approvals |
| UEV-021 | Keep private-first architecture; no speculative SaaS work | W0 and all stages | DEC-GROUP-002 | Scope review of every proposal | No SaaS control plane/customer billing/onboarding introduced without a new explicit Owner decision |
| UEV-022 | Online-first, offline-capable operation with bidirectional synchronization | W1 contracts; W2 queue/outbox and conflict handling; W6/W7 recovery and acceptance | Offline read/work boundaries, canonical IDs, authorization revalidation, outbox, idempotency, conflict reconciliation, audit and recovery | Offline read; offline draft creation; reconnect with duplicate/reorder/conflict/outage tests; expired/revoked authorization; external-action gating | Offline work is preserved and reconciled; external communications, financial/legal actions and other controlled effects remain pending until fresh authorization after reconnect |
| UEV-023 | Shared human task request delivered to both eligible human dashboards with atomic claim and AI workflow resumption | W1 identity/authority; W2 canonical task and workforce orchestration; W3 D01/D09/D08; W5 end-to-end; W6/W7 operations/acceptance | DEC-GROUP-008; canonical WorkItem/TaskRecord, separate human identities, dashboard delivery, claim concurrency, evidence and workflow correlation | Social-page creation and physical-site-check scenarios; simultaneous claim race; restricted task routing; expiry/reassignment; evidence validation and workflow resume | One request appears to both eligible humans; exactly one claim wins; other inbox updates; no duplicate execution; AI workflow resumes only after validation |

### 5.1 Existing stage ownership (no new departments)

- **W1:** D05 owns policy/authority interpretation; D02 owns technical identity, authorization, secret and service enforcement; D01 owns operational/recovery procedure; D04 consults on records/knowledge lifecycle; Owner-led internal verification is performed by the assistant and accepted by the Owner under DEC-GROUP-003; no external independent reviewer is required for private internal delivery. No new assurance agent is created by this map.
- **W2:** canonical task/execution/result/event lifecycle, service catalogue, approval/handoff, artifact and reporting read models.
- **W3:** D01 operations; D02 technology; D03 research; D04 learning/knowledge; D05 legal/governance; D06 finance/admin; D07 strategy/business development; D08 marketing/communications; D09 HR/talent. Complete each existing P0 first; do not assume advanced SaaS/ERP/HRIS/marketing automation products are blockers absent a proven P0 need.
- **W4:** AD-066 Company Factory owns classification, Blueprint, non-activating preflight, company preparation and readiness orchestration.
- **W5:** proves cross-department and multi-company workflows, including adversarial, denied, duplicate, outage and recovery paths.
- **W6:** proves operation, monitoring, secrets, integration health, backup/restore, release/rollback, incident handling and continuity.
- **W7:** requires the existing Group engine acceptance evidence and explicit Owner acceptance. It is not satisfied by this document or by passing CI alone.

## 6. Gap classification and evidence discipline

Use the following classification when updating the Phase Tracker and Dependency Map:

- **Implemented and accepted:** current source and exact tests/workflows prove the stated behavior at the required acceptance boundary.
- **Implemented as reference:** code/tests exist, but production integration, durability, operational controls or Owner gate remain outstanding.
- **Partially evidenced:** some sub-capabilities are proven; end-to-end or failure/recovery coverage is incomplete.
- **Specified only:** requirement exists in approved design or an open proposal, with no accepted implementation evidence.
- **Not evidenced / unknown:** bounded source inspection did not prove implementation; do not infer absence beyond the inspected scope.
- **Deferred / gated:** deliberately waits for a dependency, approval or later stage.

Do not promote a requirement from “specified” to “implemented” because a PR merged documentation, a screen exists, a provider appears in a catalogue, or a test uses an in-memory/SQLite reference fixture.

### 6.1 Current high-level assessment

| Capability area | Current evidence-based assessment | Next appropriate stage |
|---|---|---|
| Owner Workspace and dual routing | Product direction specified; partial read/dashboard and routing references exist; complete operational workspace not accepted | W2/W3/W5/W6/W7 |
| Nine departments | Departmental reference modules and some tests exist; nine P0 execution capabilities not collectively accepted | W3 then W5/W7 |
| Company Factory | AD-066 and reference preflight/provisioning exist; full Idea-to-Operating-Company lifecycle not accepted | W3/W4/W5/W7 |
| Company digital identity | #985 is an open documentation proposal at this baseline; no live channel provisioning inferred | W1/W3/W4/W5/W6 |
| End-to-end digital business operations | Target specified in parent vision/#988 proposal; full real-world execution not proven | W3/W5/W6/W7 |
| Specialist capability packs | Placement model and provider lifecycle catalog exist; individual professional packs require domain contracts and tests | W3/W4/W5 |
| Owner/Deputy protected actions | Owner authority exists in source governance; consolidated #988 action list remains proposed; server-side enforcement must be evidenced | W1/W2/W5/W7 |
| Operational continuity | W1 and Phase 6 remain open; W6/W7 not accepted | W1 then W6/W7 |
| SaaS commercialization | Explicitly not current scope under DEC-GROUP-002 | Deferred; new Owner decision required |

This assessment is a planning baseline, not a new code audit. Each line must be refined against the relevant current-main implementation and tests before implementation status changes.

## 7. Acceptance scenario catalogue

The following are proposed scenario IDs to be added to the existing scenario inventory (not a new phase and not permission to dispatch external actions):

- **UEV-SCN-01 — Idea classification:** a finite internal project, a continuing operating business, an existing platform company and a legal-entity proposal produce distinct outcomes with evidence, rationale and no implicit legal formation.
- **UEV-SCN-02 — Tailored Blueprints:** engineering and trading examples generate materially different capability/workflow/provider requirements while reusing the same Group Core and central departments.
- **UEV-SCN-03 — Multi-company shared service:** one Marketing/Technology service serves Company A and Company B; each retains isolated brand, data, credentials, approvals, budgets, results and audit.
- **UEV-SCN-04 — Digital identity mismatch:** a Company A workflow attempts to publish or send using Company B's account/mailbox; backend authorization denies and records the attempt.
- **UEV-SCN-05 — Website lifecycle:** prepare, validate, approve, deploy through a test/approved path, detect failure and rollback; prove no unapproved domain purchase or public release.
- **UEV-SCN-06 — Lead provenance and lawful use:** source, collection time, confidence, company scope, permitted use, deduplication, retention and outreach approvals are traceable.
- **UEV-SCN-07 — Campaign authority and spend:** unapproved publication/spend and spend above the authorized ceiling fail closed; ambiguous provider response is not reported as success.
- **UEV-SCN-08 — Customer/order lifecycle:** inquiry to quotation to booking/order to confirmation to fulfillment/service completion, including duplicate, cancellation, capacity and notification failure.
- **UEV-SCN-09 — Deputy boundaries:** Deputy performs delegated operational work but cannot execute Owner-reserved actions through UI, API, alternate route or agent delegation.
- **UEV-SCN-10 — Pause and recovery:** scoped pause preserves state/evidence; resume requires authorization; close and irreversible destruction remain distinct actions.
- **UEV-SCN-11 — Provider replacement:** replace one adapter with a conformant alternative in a controlled test without changing business workflow semantics or silently incurring paid usage.
- **UEV-SCN-12 — Group acceptance:** consolidate exact-head evidence, operational runbooks, risk status and Owner acceptance without treating a passing test suite as launch authorization.

## 8. Decisions, assumptions and explicit approvals

### 8.1 Approved direction already recorded

- Personal First and conditional future commercialization: `DEC-GROUP-002`.
- Owner-led internal validation, no external assessment blocker, adoption of all twelve development recommendations and the production-feedback loop: `DEC-GROUP-003`.
- Complete Group engine W0–W7 before TIA production integration: `DEC-EXEC-001`.
- Venture evaluation participation and coordination: `DEC-VENTURE-001`.
- Existing nine departments/eight central AI employees and organizational constraints: applicable approved organization/decision records.
- Provider-agnostic, pluggable and replaceable architecture: `DEC-ARCH-002`.

### 8.2 Adopted design requirements under DEC-GROUP-003

- Make the versioned Company Blueprint a compositional manifest of services, capability packs, modules, tools, risks, costs, digital identity and acceptance criteria. **Adopted.**
- Maintain a Company Digital Asset Inventory linked to Company scope, with secret values held only in the secret-management boundary. **Adopted.**
- Maintain a versioned Protected Action Register and a separate reversible operation lifecycle/state machine. **Adopted.**
- Use a capability conformance suite and provider substitution tests for each reusable pack. **Adopted.**
- Add the UEV requirements and scenarios to the existing traceability/dependency/scenario artifacts, rather than creating parallel registries. **Adopted.**

### 8.3 Owner decisions still required before affected execution

- Whether and when to appoint a named Deputy, their identity/title, delegated scopes, spending limits and approval thresholds.
- Final approval of the canonical Owner-reserved protected-action list and exact critical-action confirmation/recovery procedure.
- Any provider selection, account/domain creation, paid usage, external data transfer, public publication, campaign, legal formation, binding commitment or production activation. These remain explicit Owner decisions.
- Any change to runtime, database/schema, APIs, permissions, credentials, deployment, security controls or production configuration.

## 9. Additional development recommendations

All twelve recommendations below are adopted design requirements under DEC-GROUP-003. They are not twelve new phases and do not justify speculative implementation. Deliver them incrementally inside existing W0–W7 work when their dependency and operating need is reached.

1. **Company Operating Maturity Levels:** define explicit states such as Proposed, Assessed, Blueprint Approved, Provisioned, Digitally Ready, Operationally Ready, Commercially Ready, Active, Paused, Closing and Closed. Keep legal status separate. Each state should have entry/exit evidence and must not imply activation.
2. **Capability Marketplace internal catalogue:** not a SaaS marketplace; a governed internal catalogue showing capability owner, placement, maturity, supported workflows, provider alternatives, cost, risk, version and consuming companies. This makes reuse visible and prevents duplicate specialist builds.
3. **Company Service Catalogue and Service Commitments:** define what each central department provides, intake criteria, service owner, expected inputs/outputs, priority, escalation, service-level measurement and cost attribution. Avoid promising an SLA until it is measured and approved.
4. **Business Process Templates:** reusable workflow templates for common patterns (lead-to-sale, quote-to-order, booking-to-service, procure-to-pay, incident-to-recovery) with company-specific configuration. Templates must be versioned and tested; company-specific process differences remain explicit.
5. **Digital Asset and Credential Separation:** store references/metadata for domains, channels and provider accounts in Company records, but keep secret material in the secret vault. Add ownership, renewal, recovery, rotation, offboarding and break-glass evidence.
6. **Human-in-the-loop risk tiers:** classify actions by impact/reversibility: low-risk internal drafting; bounded external action; material financial/legal action; irreversible critical action. Tie each tier to approval, spend ceiling, evidence and escalation. This should be aligned with existing authority contracts before implementation.
7. **Data governance and retention matrix:** classify company data (public, internal, confidential, personal, regulated, financial, credentials) and map access, retention, export, deletion, legal hold and cross-company aggregation. Do not choose legal retention periods without jurisdiction-specific review.
8. **Company economics and unit-cost model:** attribute shared-service consumption and provider/model/API cost to each Company and workflow. Distinguish actual, estimated and allocated costs; define an allocation method before presenting consolidated profitability.
9. **Operational observability per company:** provide company-scoped service health, integration status, queue aging, failure/exception rate, follow-up latency, campaign outcomes and cost, while retaining Group-level visibility and permission-aware aggregation.
10. **Reversible-by-default lifecycle and recovery:** design destructive operations as multi-step proposals with dependency impact, export/backup verification, cooling-off where appropriate, fresh Owner authorization and immutable audit. Do not implement a universal “delete company” operation.
11. **Company Blueprint drift detection:** compare approved Blueprint versions against current roles, integrations, providers, workflows, channels and cost assumptions; flag drift for review instead of silently changing production configuration.
12. **Portable company exit package:** define an authorized export package containing company-owned records, artifacts, evidence, workflow/configuration versions and audit references, excluding secrets and third-party data that cannot legally be exported. This supports continuity and future provider replacement without implying SaaS tenancy.

## 10. Immediate documentation-only work sequence

1. Reconcile PR #985 and #988 against current `main`; they are open proposals and their bases predate the current main SHA.
2. Decide whether to merge their unique content into the parent vision/appendix after current-base review, or keep one canonical document and close duplicates as superseded. Do not duplicate the same requirements across multiple competing specifications.
3. Add UEV-001–UEV-021 traceability references to the existing Implementation Dependency Map and relevant W0/W1/W3/W4 work packages, preserving the current stage order and gates.
4. Update the Master Execution Plan only where a requirement, dependency or next action materially changes; do not copy the entire traceability table into it.
5. Update the Phase Tracker only when evidence-backed status changes. Keep W1 open, W2 blocked until W1 exit acceptance, W7 not accepted, and TIA production integration after W7.
6. Refresh tests and source audits when each mapped work package becomes dependency-safe. No implementation change is authorized by this documentation plan.

## 11. Non-negotiable execution boundaries

- Preserve W0–W7 and the existing TIA-after-W7 order.
- Do not pause TIA's current safe work or expand its production integration ahead of the Group gate.
- Do not create a tenth department, additional central employee, parallel task system, duplicate audit store or generic Shared Core containing every specialist discipline.
- Do not create customer SaaS onboarding, billing, subscription or tenant control plane now.
- Do not equate reference code, a passing CI run, a Company record, a Blueprint, or an open PR with operational or production acceptance.
- Do not select providers, create credentials/accounts/domains, incur costs, send external communications, publish, form legal entities, deploy or activate production without the required explicit approvals.
- Preserve the distinction between product direction, architecture recommendation, implementation, test evidence, integration, operational acceptance and production launch.

---

**End state:** The Owner can submit an idea; the Group can classify it, build a tailored Blueprint, assign existing departments and specialist capabilities, prepare a company-scoped digital identity and operating workflows, and prove readiness through evidence. When separately authorized and accepted, those workflows can operate the company's digital business processes through shared Group engines while keeping company identity, data, budgets, credentials, decisions and audit isolated. The Owner retains ultimate authority, and the Group's internal value remains the primary product objective.


## 13. Group-wide Opportunity Intelligence & Synergy

Under Owner decision DEC-GROUP-004, AI Group includes a central Group Intelligence Authority and an Opportunity Intelligence & Synergy capability. This is a shared Group capability—not a tenth department, new legal entity or mandatory standalone microservice/Agent. D07 Strategy & Business Development owns the business outcome and opportunity pipeline; the CEO/Group Orchestrator coordinates cross-company work; D03 provides research methods; D06 validates economics; D05 reviews legal/regulatory constraints; D02 provides governed data-access and technical controls; the relevant operating company executes its approved commercial workflow.

### 13.1 Full-detail analytical access

The Group Intelligence principal is authorized to read and analyze the underlying business records and source evidence required for its assigned Group-wide purpose. It is not limited to aggregated indicators, metadata-only feeds or partial data selected by the source company. Relevant records may include buyer/customer identities and activity, supplier relationships, product specifications, prices, quote history, offers, contracts and terms, inventory, capacity, warehouse locations, freight/logistics, cost data and transaction history. Access is purpose-bound, authenticated, auditable and service-enforced. Ordinary company Agents do not inherit this cross-company authority.

Encryption at rest and in transit remains required. Authorized decryption may occur inside the approved Group Intelligence service boundary; this does not permit plaintext export to another company, a person, an external provider or an unapproved tool. Credentials, API keys, cryptographic keys, authentication tokens and unrelated protected personal/privileged material are not intelligence datasets. Legally restricted data must be excluded or handled under its governing authority, not silently bypassed.

### 13.2 Commercial opportunity lifecycle

1. Discover buyers, consumers, importers, manufacturers, suppliers, demand patterns, underused assets and complementary capabilities from approved evidence.
2. Establish counterparty activity and industrial use case; distinguish verified facts, claims, inference and unknowns.
3. Match demand to products/services held by any Group company and identify complementary Group resources such as warehousing, logistics, procurement, production or distribution.
4. Validate product suitability, specifications, quality, supplier credibility, availability/capacity, quote validity and commercial terms.
5. Calculate landed cost, logistics/storage alternatives, margin, risk and sensitivity using evidenced inputs; never invent missing prices or costs.
6. Create a traceable opportunity case and proposal with evidence, assumptions, expected benefit, owner, clarifications and next action.
7. Route clarification to the responsible company/department; request refreshed commercial data only when the field/source/decision requires it.
8. Hand off to the relevant operating company (for example TIA) for its approved RFQ, offer, outreach and negotiation workflow. External contact, RFQ dispatch, binding offers, spending and commitments remain separately authorized.
9. Record realized revenue/savings, conversion, margin and lessons to improve future discovery and evaluation.

### 13.3 Data and authority boundaries

Group Intelligence may inspect relevant cross-company business detail; it does not mutate source-of-record data merely by reading it. Derived insights and opportunity records retain source references, access provenance, timestamps, confidence, verification state and version history. Source records remain owned by their source company/data owner. Updates, correction, replacement and destruction follow DEC-TIA-DATA-001 and applicable retention/legal controls. Commercial execution remains with the responsible business and its approved permissions; Owner-reserved decisions remain with the Owner.

### 13.4 Initial W0 source inventory

The initial bounded data-domain inventory is maintained in [W0 Group Intelligence Data Domain & Source Register](../implementation/W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md). It confirms TIA counterparty and offer reference repositories, D06 finance-control reference records, and D07/D03 operating specifications. It does not yet prove a dedicated warehouse/storage-capacity source or a production cross-company read path. Those remain explicit W0 unknowns, not assumed capabilities.

### 13.5 Placement and acceptance

Reuse AD-003 (data), AD-018 (knowledge/intelligence), AD-019 (portfolio/planning), AD-036 (data governance/quality) and AD-041 (BI/analytics). Deliver incrementally within W0–W7: W0 source/data-domain mapping; W1 identity, cross-company read authorization, audit and persistence contracts; W2 task/execution handoffs; W3 D03/D06/D07 workflows; W5 cross-department scenarios; W6 security/operations/continuity; W7 Group acceptance. No new phase, architecture ID, department, parallel system of record or production activation is implied.

## 12. Owner-led internal validation and production feedback

Under DEC-GROUP-003, the private project is worked on by the Owner and the project assistant only. No external company, third-party assessor, independent human reviewer or separate assurance agent is a prerequisite for internal progress. The assistant performs documented source review, adversarial analysis, test design/execution, integration checks and evidence preparation; the Owner retains final acceptance and reserved authority. This is **Owner-led internal verification**, not independent certification.

The AD-040 external reviewer appointment is waived as an internal delivery gate. Historical AD-040 material remains a traceability reference; no independent-assurance claim is made. Technical controls remain mandatory: exact-scope authorization, fault testing, evidence completeness, durable recovery, technical failure-domain separation, backup/restore and operational evidence. A technically independent recovery store is not a third-party assessment and is not waived.

Acceptance is layered:
1. Software acceptance — source, contracts, tests, static checks and exact-commit CI.
2. Integration acceptance — actual adapters, configuration, credentials, service behavior and failure paths in an authorized environment.
3. Operational acceptance — real operation, monitoring, recovery, continuity, actual costs and workflow performance.
4. Commercial outcome — measured value, conversion, margin and unit economics.

Passing an earlier layer never implies passing a later one. Findings discovered during authorized operation are recorded with a unique ID, environment, reproduction evidence, affected scope, severity (Critical/High/Medium/Low), impact, containment, root cause, correction, regression test, exact commit and retest evidence. Critical security, data-loss, unauthorized-action or cross-company-isolation findings stop the affected operation; unrelated safe work may continue. Fix the smallest affected boundary and reopen only the acceptance claim invalidated by evidence. Do not restart the whole project.

Production variables, live credentials, provider activation, paid services, external communications, deployment and production cutover still require explicit Owner authorization. A future external assessment may be commissioned only if the Owner separately decides to explore commercialization.


## 14. Owner–CEO Strategic Dialogue, Professional Independence & Owner Override

This is an additional interaction and governance capability within the existing AI Group operating model. It does not redefine or reduce the Group's wider enterprise scope. AI Group remains the broad, multi-company, multi-department operating system described throughout this document: its reusable capabilities may cover research and intelligence, product and counterparty discovery, procurement and commerce, inventory and warehousing, logistics and distribution, marketing and digital channels, production and services, finance and investment analysis, legal and governance, technology and provider orchestration, Company Factory and the other approved Group capabilities. A capability's existence at Group level does not mean every company activates it; Company Factory and the applicable governance determine company-specific selection and activation.

### 14.1 Owner ideas are an input, not a new operating boundary

The Owner may bring the CEO an idea, observation, opportunity, resource, relationship, hypothesis or incomplete thought for discussion. The CEO should clarify the intended outcome and examine the idea in the context of the whole Group—not force it into a predetermined template or assume that it must become a new project or company. The appropriate response may be to use an existing company or capability, extend an existing activity, coordinate multiple departments, develop a reusable capability, run a bounded test, form a partnership, propose a new venture subject to approval, defer, redesign or recommend no action.

Submitting or discussing an idea is not, by itself, an instruction to execute, permission to spend, authority to contact third parties, or approval to create a legal entity or enter a commitment.

### 14.2 Independent professional evaluation; no flattery

The CEO coordinates relevant departments and Group capabilities for a proportionate multidisciplinary assessment. The assessment should use the Group's institutional knowledge, prior outcomes, operating companies, resources, tools and approved external providers as relevant. It must be candid, evidence-based and explicit about uncertainty. At minimum, where applicable, it addresses:
- verified facts and evidence provenance versus counterparty claims, inference, assumptions and estimates;
- market/customer demand, competition, product or service suitability and supplier/counterparty credibility;
- full cost, funding and cash-flow requirements, revenue assumptions, margins, unit economics and downside scenarios;
- operational capacity, people, technology, inventory, warehouse, logistics and delivery requirements;
- legal, regulatory, contractual, safety, security and governance constraints;
- dependencies, alternatives, reversibility, opportunity cost, confidence and information still needed.

The recommendation may be to proceed, proceed subject to conditions, test, redesign, use existing capabilities, partner, defer, or not proceed. A proposal may be non-applicable or commercially unattractive when its total cost, risk or resource burden exceeds its evidenced or reasonably expected benefit. The organization must not manufacture optimism, suppress contrary evidence or change its professional conclusion merely to please the Owner.

### 14.3 Owner decision sovereignty and recorded override

The Owner remains the ultimate strategic decision-maker and may choose a course different from the CEO's or departments' professional recommendation, including accepting a loss-making or otherwise non-recommended initiative as an Owner-directed choice. The organization must preserve the original recommendation and record the Owner's decision, rationale (if provided), scope, accepted risks, budget/authority boundary, conditions, required approvals and subsequent outcomes. This is an Owner Override / Owner-Directed Decision; it is not a reason to rewrite the assessment or present the initiative as professionally recommended.

Owner sovereignty operates within applicable law, existing contractual and other obligations, non-waivable security and governance controls, and Owner-reserved action boundaries. An Owner decision does not automatically satisfy the separate authorization required for a payment, contract, external communication, paid provider, legal-entity formation, production deployment or other controlled action.

### 14.4 Execution, monitoring and learning

When separately authorized, the CEO coordinates execution through the existing departments, companies, workflows and capability stack. The organization records actual costs, outcomes, incidents, deviations and lessons against the original case and assumptions. It reports material variance honestly and uses results to improve future evaluations. A decision to proceed does not guarantee commercial success; the system must distinguish a strategic choice from feasibility evidence, implementation completion, operational acceptance and realized commercial performance.

### 14.5 Architecture and delivery boundaries

This capability reuses existing Group authority, decision, workflow, evidence, audit, finance, portfolio, knowledge and Company Factory mechanisms. It creates no new department, company, architecture ID, phase, parallel workflow system or independent system of record. It is governed by DEC-GROUP-006 and delivered within the existing W0–W7 sequence and applicable acceptance gates. Recording this direction does not claim that the runtime workflow or controls are already implemented or production-ready.


## 15. Vice President Executive Authority & Institutional Sovereignty

Under DEC-GROUP-007, the Vice President holds broad executive and commercial authority substantially equivalent to the President's authority for ordinary lawful business creation, company establishment, market entry, commercial activity and management of the Group's approved businesses. The Vice President is empowered to act—not merely advise or relay routine matters—and may establish operating businesses and legal companies, including lawful incorporation, registration and licensing steps, when within Board-approved strategy, policies, budget/capital limits and applicable law.

This broad executive delegation does **not** confer institutional sovereignty. The Vice President cannot appoint, remove or replace the President/Owner; appoint a successor to the Presidency; appoint/remove Board members; alter Board composition; bypass or contradict binding Board decisions; dissolve or disable AI Group; permanently cancel core Group programs; destroy critical institutional records; or change ownership, ultimate control or the constitutional authority structure. The Owner/President may appoint or remove the Vice President. The Vice President has no reciprocal power to dismiss or replace the President.

Board-approved strategy, resolutions, budgets and policies bind the Vice President. Where a proposed action conflicts with a binding Board decision or exceeds approved limits, it must be referred to the authority designated by the Group's governance instruments; the Vice President cannot authorize the departure unilaterally. This document does not invent Board composition, quorum, voting rules or a unilateral Owner power to reverse Board resolutions.

The system must model separately: (1) executive/commercial decision authority, (2) Board authority, (3) Owner-reserved institutional powers, (4) appointment/removal authority, and (5) technical permissions and action-specific approvals. The Vice President may make ordinary commercial decisions within the delegated scope without routine Owner referral. Legal entity formation is included within this delegation when the Board-approved strategy, budget and applicable law permit it; this expressly supersedes earlier Owner-only wording only to that extent. Payments, banking mandates, statutory signatures, regulated licenses, material commitments and other controlled actions must still satisfy the applicable legal and action-specific approval requirements.

A temporary stop-work or containment action for a specific unsafe operation is distinct from permanent shutdown, dissolution or strategic cancellation of a Group company or core program. Recording this governance decision does not grant live runtime permissions or claim implementation/production readiness. Apply it within existing W0–W7 work and acceptance gates; create no new department, architecture ID or phase.


## 16. Two-Human Execution Capacity & Human-in-the-Loop Operations

Under DEC-GROUP-008, the initial human workforce includes the Owner/President and Vice President as two available human execution resources—not merely executives who approve AI work. Either person may be assigned suitable human-required tasks that benefit the Group, from brief one-time actions to substantial work, including physical location/site checks, visits, inspections, evidence collection, in-person meetings, document handoffs and other legitimate human interactions. Allocation is based on competence, legal authority, availability, proximity, workload, urgency, safety and business priority.

The Group orchestrator must recognize both humans in its workforce/task capability model, create actionable task briefs, route work to the suitable person, track acceptance and completion, and capture appropriate evidence. Neither person is presumed interchangeable for Owner-reserved decisions, statutory signatory acts, regulated qualifications or other authority-specific tasks. Performing a task does not itself authorize the performer to approve a related contract, payment, commitment or policy exception.

The system must accurately distinguish AI/automation-executed, human-assisted, human-executed and not-completed/awaiting-human-capacity work. AI preparation or task routing does not make the physical/human portion automated. This is a requirement to implement within existing architecture and W0–W7, not a claim that field dispatch, mobile task delivery, location awareness or human availability scheduling is already operational. No new department, architecture ID or phase is created.


## 12. W0 architecture catalogue evidence reconciliation — 2026-12-07

The AD-001–AD-073 catalogue-level crosswalk is maintained in the Owner-Directed Enterprise Capability Reconciliation & Rework-Prevention Register §7 and the implementation dependency map §12. This is a first source/evidence classification, not a declaration that all architectures are implemented. Per-AD source paths, tests, exact-head CI and operational evidence remain a W0 closure requirement. Unknown/source-limited architecture details remain unknown. The approved W0–W7 sequence, W1 blocker, Company Factory activation model and TIA-after-W7 gate are unchanged.


## 17. One Holding, Group Core & Funding Intelligence — DEC-GROUP-005 / DEC-GROUP-013

AI Group is one Holding-level institutional operating system with multiple subsidiary Companies and diverse Businesses. It is not a federation of separate Holding companies. One Group Core maintains reusable institutional intelligence, common semantics, governance and shared capabilities while preserving each Company’s legal identity (where applicable), workspace, data, permissions, budget, records and operational accountability.

The Group Core is extended by versioned Industry/Commodity Specialist Packs. Company Factory selects and configures capabilities and packs for each Company according to its approved operating model, market, resources, obligations, risk and stage. The Group understands the broad capability universe; a subsidiary activates only the capabilities it actually needs. This follows DEC-GROUP-005 and does not create new departments, architecture IDs or phases.

Funding & Capital Access Intelligence is a shared Group capability under DEC-GROUP-013. It discovers and evaluates grants, technical assistance, development/concessional finance, credit lines, guarantees, trade finance, venture debt, equity and other lawful support. It coordinates D07, D03, D06, D05 and the relevant subsidiary through existing AD-018/019/029/030/050/059/060/066/072. Discovery, preliminary match, validated eligibility, application, award, executed agreement and actual disbursement remain distinct evidence-backed states. No funding is presumed available and no application, borrowing, guarantee, signature, payment or external commitment is authorized merely by this capability design.

The canonical specification is `docs/architecture/FUNDING_AND_CAPITAL_ACCESS_INTELLIGENCE.md`. The design is approved and documented; implementation, integration, testing, production operation and funding outcomes are not claimed.


## 18. Online-First, Offline-Capable Group Operation — DEC-GROUP-014
AI Group is online-first but must remain offline-capable. Authorized users may read permitted cached information, prepare local drafts and queued work, and optionally use bounded local intelligence. On reconnect, changes synchronize bidirectionally with idempotency, provenance, conflict detection, authorization/policy revalidation and audit. Offline-created external communications, legal filings, contracts, payments, transfers and other controlled actions remain pending; reconnect must not execute them automatically. This direction reuses existing identity, scope, event, workflow, records, audit and shared-service architecture and does not create a parallel sync engine. See `docs/architecture/ONLINE_FIRST_OFFLINE_CAPABLE_BIDIRECTIONAL_SYNC.md`. Design approval is not implementation or production readiness.


## 19. Group-wide Commercial Knowledge, Institutional Learning & Synergy Intelligence

The Group Core must turn information discovered independently across Companies, Businesses, departments and Agents into reusable Group-wide commercial intelligence. The objective is not merely to centralize data; it is to connect otherwise fragmented facts and capabilities in commercial context, so the Group can identify opportunities that no single Company could reasonably see alone.

### 19.1 Share commercial knowledge by default

Reusable commercial knowledge and source/evidence references are Group-shared by default. Any authorized Agent working for a Group Company/Business may discover and reuse relevant knowledge according to its domain and task without uploader-company exclusivity, repeated research or routine per-record approval. The originating Company and Agent remain credited in provenance. Company-specific source records, contracts, budgets, transactions and obligations retain their ownership and accountability; knowledge sharing does not merge legal entities, workspaces, accounts or transaction authority.

### 19.2 Preserve source truth and full history

Every shared fact or commercial observation should retain, as applicable: original source/evidence reference, originating Company/Agent, discovery and observation timestamps, product/specification/quantity/context, jurisdiction/market, verification state, confidence, freshness/expiry or revalidation need, and effective dates. Every correction or update is versioned with actor, Company, timestamp, reason, evidence and before/after values. Do not overwrite historical offers, prices, commitments or findings. Distinguish source facts, derived analysis, assumptions and recommendations. A newer price does not erase an older offer; both remain contextualized by date, specification, quantity, delivery terms and validity.

### 19.3 Connect capabilities and needs across Companies

Group Core proactively connects demand, supply, assets, capacity, relationships, specialist skills, logistics, warehouse access, customer channels, market intelligence, costs and operating commitments across the Group. For example, a Commodity Company's transport requirement may be matched against a transport provider already serving another Group Company, including its rates, fleet suitability, available capacity, delivery record and existing commitments. The system compares internal and external options on equivalent terms, checks feasibility and total cost, and recommends the best evidenced commercial outcome. Internal sourcing is not automatically preferred: the external alternative may be better, or internal capacity may be fully committed.

### 19.4 Learn from actual outcomes

The institutional memory must learn from observed execution, not merely from generated conclusions. Capture quote validity, supplier responsiveness, price changes, delivery reliability, quality/inspection outcomes, actual costs, delays, claims, negotiation results, customer outcomes, payment/settlement evidence where authorized, and reasons for success or failure. Use these outcomes to update evidence-backed supplier/customer/provider performance and future recommendations, while preserving sample size, date, context, uncertainty and contrary evidence. A single transaction must not be generalized into an unsupported universal rating.

### 19.5 Avoid duplicated research and operational friction

Before starting a new search, an Agent should query reusable Group knowledge and prior research. It should reuse valid results, then refresh only stale, incomplete or contextually different fields. Group Core should detect equivalent or overlapping research requests and coordinate reuse rather than sending multiple Agents to repeat the same work. Reading, comparing, synthesizing and preparing internal recommendations should not trigger routine approval gates where the task and data are already authorized.

### 19.6 Confidentiality is a narrow, justified exception

Commercial sharing is the default. Restrict only the specific record, field, source portion or action that is justified by a documented government/security classification, contractual confidentiality, legal privilege, personal-data obligation or other applicable restriction. Apply the narrowest effective restriction and review it when the basis changes. Where raw-source access is restricted, expose the maximum lawful and useful permitted facts, provenance and redacted/derived evidence; do not suppress an otherwise useful commercial record wholesale merely because one portion is restricted. Classification and access decisions must be auditable without turning ordinary commercial use into an approval queue.

### 19.7 Cross-company commercial friction test

For any proposed restriction, isolation boundary or approval gate affecting knowledge discovery, reuse, analysis or internal coordination, assess: (a) the concrete risk being controlled; (b) the commercial value or opportunity it could block; (c) whether a narrower field-, source- or action-level control provides equivalent protection; (d) whether it causes duplicate research or prevents cross-company synergy; and (e) whether enforcement can be automatic without interrupting permitted work. Remove or redesign controls that add friction without protecting a real obligation or risk. Keep distinct approval gates for external commitments, contracts, payments, regulated/legal actions, production changes and Owner-reserved powers.

This capability reuses DEC-GROUP-004/005 and AD-003/018/019/025/027/036/038/041/066, with existing identity, records, evidence, workflow, audit and Company Factory services. It creates no new department, architecture ID, phase or parallel system of record. This is an approved design direction recorded in the project conversation; it is not evidence that the runtime capability is implemented or operational.


### 19.8 Automatic Group-wide learning from outcomes

Institutional learning is Group-wide and automatic by default: when a Company/Agent produces a source-grounded finding or records an actual commercial/operational outcome, the resulting reusable lesson is incorporated into shared Group intelligence without a separate meeting or routine administrative approval. All relevant Companies/Agents may benefit according to their task/domain. Capture the evidence, originating Company/Agent, event and observation dates, context, sample size, confidence, contrary evidence and limitations. Distinguish observed/verified facts from inferences, predictions and recommendations. Update future recommendations from actual quote validity, supplier responsiveness, negotiated outcomes, delivery reliability, quality, costs, delays, claims and customer/operational results. Do not generalize beyond the evidence or convert one transaction into an absolute supplier/provider rating. Automated learning must not silently rewrite source records, Company transactions, contracts or financial/legal obligations; it updates derived institutional knowledge and recommendations with provenance and version history. Corrected or disputed outcomes append new evidence and preserve prior history. Learning and knowledge reuse do not themselves authorize external communications, commitments, payments, legal actions or other reserved execution.

## Group Command Center, Document Center and multimodal access — DEC-GROUP-015

The Group-level Owner Workspace is to be delivered as a comprehensive Holding management and operating Command Center. It is the unified entry point for the Owner/President and Vice President and role-appropriate workplace for the CEO, departments, employees and agents. It must provide drill-down across the Group, Companies/Businesses, departments/workforce, work and workflows, decisions/approvals, documents/records, commercial operations, finance, integrations/providers, risk/compliance, knowledge/intelligence, system operations and reporting. It is not a chat-only interface or a KPI-only dashboard, and it must not create duplicate domain records.

The Group Core must accept instructions and information through typed text, voice/audio and file/document uploads from the web/mobile Command Center and Telegram. All channels use the same governed backend intake, identity, authorization, routing, task, document, event and audit services. Original files/audio are preserved; transcripts, OCR and extracted facts are linked derived artifacts with source provenance and correction/version history.

Telegram is a Group-wide companion interaction and notification interface, not a TIA-only alert bot. It supports text, voice/audio, supported files/images, clarifications, status requests and secure deep links. The full Document Center and rich management experience remain available in the web/mobile Command Center, including authorized document preview/open/download, metadata, versions, reviews and linked records.

This requirement is specified canonically in `docs/product/GROUP_COMMAND_CENTER_AND_MULTIMODAL_INTERACTION_REQUIREMENTS.md` and elaborates AD-037/038/058 and existing platform services. It is part of the full enterprise target; W0–W7 sequencing and acceptance gates remain unchanged. Owner approval does not assert that the UI, Telegram adapter, transcription, document preview or integrations are already implemented.


## 20. Owner-confirmed AI Group / Company Factory / TIA / Group Intelligence reconciliation — 10 December 2026

This current-main reconciliation consolidates the already approved decisions DEC-GROUP-004, DEC-VENTURE-003 and DEC-VENTURE-004 with the Owner's clarified operating model. It does not create a new department, architecture ID, legal entity, phase or production authority.

### 20.1 Institutional and business roles

- **AI Group** is the parent enterprise and shared operating platform for a portfolio of specialized operating businesses. The CEO / Group Orchestrator is the primary intake and coordination point for Owner ideas and instructions; direct routing to an existing department or Company remains available under the same governance.
- **Enterprise Company Factory (AD-066)** evaluates whether an idea should remain an idea, become a bounded project, continue inside an existing business, or justify a separately scoped platform Company. For an approved continuing business it prepares a tailored Company Blueprint and coordinates staged provisioning of its operating model, capabilities, workforce/agents, systems, workflows, shared services, identity and digital presence.
- **Company digital operations** are tailored to the business model and may include brand, website, landing pages, social and official communication channels, lead capture/CRM, permitted lead generation, marketing/content workflows, customer/supplier journeys, bookings/orders, analytics, task/agent monitoring and KPIs. These are target capabilities; purchases, paid accounts/providers, publication, live outreach, legal formation, production activation and launch remain separately gated.
- **TIA** is the first specialized operating business, focused on trade facilitation and commercial intelligence. It handles trade discovery, buyer/supplier/service-provider research and verification, product/capability/offer analysis, commercial feasibility, controlled correspondence preparation and outcome tracking. It is not the parent Group or owner of the entire Group opportunity portfolio.

### 20.2 Group Intelligence and shared commercial knowledge

DEC-GROUP-004 establishes the Group-wide commercial knowledge-sharing default. Reusable discoveries, knowledge and source/evidence references are Group resources unless a specific restriction is justified and documented. Originating Companies retain ownership and accountability for source records, contracts, transactions, budgets and legal obligations; provenance and complete version history remain mandatory.

The dedicated Group Intelligence Authority is the purpose-bound cross-company analytical principal. Ordinary Company Agents remain Company/Business-scoped. Runtime full-detail reads are not claimed until W1 identity, authorization, audit and read-completeness controls are implemented and accepted. This model is shared Group intelligence with governed analytical access—not isolated knowledge silos and not unrestricted pooling of all operational records.

### 20.3 Opportunity lifecycle and routing

Group Intelligence connects demand-led, capability-led and hybrid signals across Companies. D07 coordinates Group opportunity qualification and portfolio routing with D03 research, D04 knowledge, D02 technical access/security, D01 operational feasibility, D06 economics, D05 legal/classification guidance and relevant Company owners. Qualified opportunities route to the suitable existing business or TIA; when no current business is suitable, D07 may refer the opportunity to Company Factory for idea/project/operating-business evaluation.

### 20.4 Documentation and delivery disposition

The consolidated target is recorded in:
- docs/vision/AI_GROUP_TIA_VISION_BASELINE.md (Vision Baseline 1.1).
- docs/vision/APPENDIX_B_GROUP_INTELLIGENCE_AND_OPPORTUNITY_CREATION.md.
- docs/product/GROUP_ENTERPRISE_WORKSPACE_PRODUCT_AND_ARCHITECTURE_VISION.md (§§16–17).
- docs/strategy/ENTERPRISE_COMPANY_FACTORY_CAPABILITY.md (§§18–19).
- docs/organization/departments/D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md (§12).
- docs/architecture/ARCHITECTURE_BASELINE.md.
- docs/implementation/W0_GROUP_INTELLIGENCE_SHARING_ALIGNMENT_ADDENDUM_2026-12-10.md.

The previous company digital identity and Company Factory proposals (#985 and #988) were closed without merge; their relevant target requirements are now consolidated into the canonical product and Company Factory documents. The earlier standalone Group Intelligence Appendix B proposal (#1080) is superseded by the integrated Appendix B and cross-document alignment increment.

This is documentation alignment only. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; the W0 source register, Master Execution Plan and Phase Tracker remain controlling for actual implementation and acceptance. No runtime, schema, permissions, credentials, provider, external communication, legal, financial, production or launch action is authorized by this reconciliation.
