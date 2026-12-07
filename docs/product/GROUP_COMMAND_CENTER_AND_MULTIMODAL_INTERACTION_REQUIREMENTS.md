# AI Group Command Center & Multimodal Interaction Requirements

**Status:** Owner-approved product requirement / architecture refinement  
**Date:** 7 December 2026  
**Applies to:** Group-level Owner Workspace, executive command center, AD-037 Digital Workplace, AD-038 Records, AD-058 external interaction boundary, AD-007/011 messaging and notification services  
**Decision:** DEC-GROUP-015  
**Scope:** Group-wide; reusable by all Companies/Businesses  
**Implementation status:** Design requirement only until source, tests, integration and operational evidence demonstrate otherwise.

## 1. Purpose

AI Group must provide one comprehensive, mobile-first **Group Command Center** through which the Owner/President and Vice President can oversee, manage and direct the Holding-level institution, while the CEO/Group Orchestrator and authorized leaders operate within their delegated responsibilities.

This is not merely a chat screen, KPI dashboard, Telegram bot, or collection of disconnected departmental pages. It is the unified management and operating experience over the Group's canonical systems. It must expose the Group's actual work, records, documents, people/agents, companies, departments, decisions, approvals, risks, finances, opportunities, workflows, integrations and operational health through coherent navigation and contextual views.

The command center is a presentation, orchestration and interaction surface. It does not replace canonical domain services or create duplicate systems of record.

## 2. Governing principles

1. **One Group command experience:** one coherent entry point for managing the Holding and navigating its Companies/Businesses and central departments.
2. **Full enterprise coverage:** the interface must be capable of exposing all relevant Group capabilities, not only TIA or a narrow first-release subset. Implementation remains phased under W0–W7 without shrinking the target capability universe.
3. **Role- and authority-aware:** Owner, Vice President, CEO, directors, employees and agents see actions and records appropriate to trusted identity, active assignment, scope and authority. Owner and VP views share common institutional context but do not erase their different reserved powers.
4. **Actionable, not decorative:** every displayed status, metric, alert, approval and task must resolve to an authoritative record or clearly identified derived view, with provenance and freshness.
5. **Documents are first-class:** authorized users can browse, search, preview, open, download, upload, submit, review and follow document versions and evidence through AD-038-backed services.
6. **Multimodal intake:** users can instruct the Group Core by typed text, voice/audio, and file/document upload. These are equivalent intake channels into the same governed Group workflow, not separate assistants or data stores.
7. **Telegram is a companion interface:** Telegram must be a first-class Group interaction and notification adapter, not a TIA-only alert bot. It shares the same backend command/intake, identity, authorization, task, document, event and audit services as the web/mobile command center.
8. **No shadow records:** dashboard messages, Telegram conversations, uploads and voice transcripts link to canonical records; they do not independently become the authoritative task, approval, decision, contract or document record.
9. **Safe by default:** submitting information can create an intake/draft; it does not automatically authorize external communication, publication, contracts, payments, legal formation, paid subscriptions or other protected actions.
10. **Responsive and resilient:** desktop and mobile browser experience, low-bandwidth behavior, accessible controls, and approved offline read/draft behavior with authorization revalidation on sync.
11. **Evidence and traceability:** every consequential action records actor/principal, channel, timestamp, scope, source, correlation ID, authorization decision, resulting record and outcome.
12. **Provider-neutral:** voice transcription, speech/audio processing, file extraction, notifications and Telegram connectivity are behind replaceable adapters with cost, privacy, data-location and capability policies.

## 3. Command Center information architecture

The Group Command Center provides a unified navigation shell with context switching and search across authorized scopes. At minimum it must expose these functional areas, reusing the canonical owners below:

- **Executive overview:** Group status, strategic objectives, portfolio and company health, key outcomes, material risks, exceptions, upcoming events and decisions requiring the current user's action. Metrics must show time range, source, freshness and drill-down.
- **Group structure:** Holding, Companies, Businesses, legal entities where applicable, company lifecycle, ownership/authority references and Company Factory status. Do not imply legal incorporation from a digital Company record.
- **Departments and workforce:** D01–D09 mandates, service status, employees/agents, competencies, assignments, availability, workload, performance and accountable owners. Workforce identity and authority remain owned by their canonical services.
- **Work and execution:** unified task/work-item inbox, projects, workflows, milestones, dependencies, handoffs, human-required jobs, dual-dashboard claim state for eligible Owner/VP work, exceptions, retries and completion evidence.
- **Decisions and approvals:** decision register, recommendations, options, evidence, impacts, approvals, reserved actions, pending requests, decision history and Owner overrides. Reading a request or acknowledging a notification is not approval.
- **Documents and records:** document library, records, evidence, versions, source material, reports, contracts, policies, submissions and review queues, with authorized preview/open/download/upload and links to owning workflows.
- **Commercial and portfolio operations:** opportunities, research, buyers, suppliers, offers, customers, products/services, market entry, tenders, partnerships, investments, Company Factory and commercial outcomes according to activated Company capabilities.
- **Finance and commitments:** budgets, cost, commitments, invoices/receivables/payables, funding pipeline, forecasts and reconciliation evidence. Financial display does not itself grant payment or transfer authority.
- **Tools, integrations and providers:** connected systems, API/provider registry, health, quotas, cost, permissions, failures, adapter versions and approval/activation status. Secrets are never displayed.
- **Risk, legal, compliance and assurance:** obligations, risks, controls, incidents, claims, reviews, legal matters, assurance findings, evidence and remediation status, with jurisdiction and applicability context.
- **Knowledge and intelligence:** Group knowledge, operational and strategic memory, research, lessons, source freshness, conflicting evidence, reassessment triggers and cross-company synergy findings.
- **System operations:** service health, queues, scheduler, model routing, usage, audit, backup/recovery status, incidents, deployments and environment status. Production claims must be evidence-backed.
- **Reports and analytics:** role-appropriate operational, financial, commercial, workforce, risk and strategic reporting, with export controls and provenance.

The Owner/VP can navigate from a Group-wide view into a specific Company/Business, department, project, workflow, task, counterparty or document and return to the Group view without losing context. A Company view must never silently mix records from another Company.

## 4. Unified command and intake surface

A persistent command/intake composer must be available from the main command center and relevant contextual pages. It supports:

### 4.1 Typed input
- Natural-language instructions, questions, corrections, follow-ups and structured command shortcuts.
- Context-aware references to the current Company/Business, project, task, document or decision.
- Preview of the interpreted intent, target scope and proposed resulting records/actions when ambiguity or consequence warrants confirmation.

### 4.2 Voice and audio input
- Record or attach voice/audio from supported web/mobile clients.
- Preserve the original audio object under AD-038 records/security/retention rules and link any transcript, language detection, timestamps or extracted facts to it.
- Display the transcript for review and correction where material; distinguish original speech from transcription and model interpretation.
- Support Arabic and English as required by the selected, tested provider capability; do not claim language/accuracy support before evaluation.
- Treat transcription as an input representation, not proof of the speaker's identity, authority, consent or approval.
- Do not execute high-impact actions solely because a voice recording contains an instruction; resolve trusted user identity and action-specific authorization separately.

### 4.3 File and document input
- Accept authorized files through the web/mobile interface and Telegram adapter, subject to supported type, size, malware scanning, quotas and provider policies.
- Initial file classes include common office documents, PDF, text/CSV, images/scans and supported audio; exact MIME/size limits are deployment configuration, not invented fixed promises.
- Preserve original bytes, filename, media type, size, hash, uploader, channel, received time, scope, classification, scan/extraction state and version.
- Extract text/metadata/OCR only through governed adapters; link extracted content to the original file and preserve page/sheet/region references where available.
- Present the system's understanding, detected entities, key fields, confidence/uncertainty and proposed next steps. Never silently replace the original document with extracted or normalized content.
- Allow multiple files in one intake and associate them with one request/workflow while retaining per-file provenance.
- Apply access control to previews, thumbnails, snippets, extracted text, downloads, exports and cached/offline copies.

### 4.4 Intake lifecycle
All channels enter the same backend lifecycle:
1. Authenticate the principal and resolve channel identity.
2. Capture input and preserve the original payload/file reference.
3. Resolve Group/Company/Business scope and contextual references.
4. Classify intent, sensitivity, file type, source and urgency.
5. Extract/transcribe where authorized and technically supported.
6. Present interpretation, missing information, confidence and proposed routing.
7. Create or update the appropriate canonical intake/task/project/opportunity/document/decision record under the owning service.
8. Route to Group Core/CEO and relevant department/company workflows.
9. Request clarification only when required; seek approval only at the applicable action gate.
10. Return status, resulting record references and follow-up through the originating channel and unified inbox.

Do not force the user to choose a department or system when Group Core can classify and route the request. Preserve the original input and correlation ID through every handoff.

## 5. Document Center and document display

The Command Center must provide an integrated Document Center, not merely file-upload controls.

Capabilities:
- Browse and search authorized documents by Company/Business, department, project, workflow, category, date, source, owner, status, classification and tags.
- Preview supported PDFs, office documents, images and text formats in a secure viewer where technically supported; otherwise provide a clearly labeled open/download action.
- Display metadata, source/provenance, uploader, version, status, review/approval state, retention and linked canonical records.
- Upload new files, attach files to tasks/requests, submit evidence, create controlled drafts, compare versions, request review and navigate to related records.
- Maintain immutable original versions and append-only version history; corrections create a new version or superseding record.
- Apply AD-038 retention, legal hold, disposition, export and access rules; AD-036 classification and AD-005 authorization.
- Prevent restricted document content from leaking through search results, thumbnails, previews, Telegram notifications, logs, analytics, caches or offline replicas.
- Support document references and secure deep links from Telegram; the link must re-check current authorization and must not expose a public bearer URL.

The dashboard must display the document itself where authorized, not only its filename or a notification saying that a file arrived.

## 6. Telegram Group interaction

Telegram is a companion interface to the Group Command Center and must support Group-wide interaction, not only TIA alerts.

Target capabilities:
- Receive typed text, commands, voice notes/audio and supported file/document/image attachments.
- Send concise alerts, task/approval notifications, workflow updates, reports, summaries and secure links to the relevant command-center view or document.
- Allow the user to ask questions, submit requests, provide clarifications, send evidence and follow the status of work.
- Support safe quick actions for low-risk operations and properly authenticated confirmation flows for protected actions.
- Provide commands/help and contextual actions, while natural-language messages remain supported.
- Route Owner/VP human-required task requests to both eligible dashboards and their linked Telegram channels where enabled; an atomic claim in the canonical task service updates all views and prevents duplicate execution.
- Respect per-user subscriptions, quiet hours, urgency, deduplication, rate limits and escalation rules; avoid notification flooding.
- Keep message/file size, file type and platform limitations explicit. If a file cannot be handled in Telegram, provide a secure command-center upload link or explain the limit.
- Preserve channel/message IDs, sender identity mapping, timestamps, attachment references, correlation IDs and delivery/acknowledgement evidence.

Telegram must not become the only place to view or manage the Group, nor the canonical repository for files, conversations, decisions, approvals or tasks. Full document browsing, rich dashboards, extensive reports and complex workflows remain in the web/mobile Command Center; Telegram provides rapid companion access and notification/interaction.

## 7. Identity, security and approval boundaries

- Bind each Telegram account to a verified Group user through an explicit enrollment and revocation process; chat ID alone is not sufficient identity proof.
- Enforce trusted principal, active role/assignment, exact scope, source-object authorization and classification on every request.
- Sensitive operations require action-specific authorization and, where policy demands, step-up authentication through a trusted channel. A Telegram message, voice note, button tap, read receipt or emoji is not automatically an approval.
- Approval displays bind to exact action, amount/currency, counterparty, Company/Business, document/version, terms, expiry and consequences as applicable; changes invalidate the prior approval.
- Do not expose secrets, credentials, full sensitive documents or restricted content in notifications or bot logs.
- Apply rate limiting, abuse protection, replay protection, idempotency, webhook verification, attachment scanning, audit and incident response.
- Revocation, account compromise or role changes must invalidate channel access promptly.
- Offline drafts and queued commands remain pending; reconnect revalidates identity, scope, current policy and approval before any external or protected action.

## 8. Shared backend and canonical ownership

The web/mobile Command Center and Telegram adapter must call the same platform-owned application services and canonical records. They must not implement independent business rules.

| Capability | Canonical owner / architecture |
|---|---|
| Group/Company/Business navigation and scope | AD-001/003 |
| User/Agent identity, roles, authorization | AD-004/005 |
| Task, workflow, shared human task and atomic claim | AD-009; DEC-GROUP-008 |
| Event delivery, queues and notification transport | AD-007/011 |
| Collaboration, workspace, command-center experience | AD-037 |
| Knowledge, strategic/operational memory and research | AD-018 |
| Document bytes, metadata, versions, evidence and retention | AD-038 |
| Classification, privacy and data governance | AD-036 |
| Analytics, reports and metric semantics | AD-041 |
| External stakeholder/customer/supplier interaction | AD-058 and relevant commercial workflows |
| Company-specific capabilities and activation | AD-066 |
| Provider adapters, model/voice/file extraction routing | AD-035 plus DEC-ARCH-002 and shared integration services |

No new department, employee, architecture ID, duplicate database, separate Telegram business engine or parallel task/document/approval system is created.

## 9. Operational quality and acceptance

Acceptance is evidence-driven within existing W0–W7 and dependency order. Required test families include:

1. Owner/VP/CEO/director/employee/agent views and exact authority differences.
2. Group-to-Company navigation and negative cross-company isolation.
3. Dashboard deep links to canonical records and no shadow-state divergence.
4. Text, voice and file intake through web/mobile and Telegram using the same application services.
5. Original audio/file preservation, transcript/extraction provenance, correction and version history.
6. PDF/office/image preview, download, attachment and permission-denied behavior.
7. Telegram account enrollment, revocation, webhook verification, message/file limits, retries, deduplication and delivery evidence.
8. Sensitive-action step-up authorization, replay protection, exact approval binding and stale-approval rejection.
9. Shared human task dual-dashboard delivery, atomic claim, simultaneous-claim race and status propagation to Telegram/web.
10. Offline draft, reconnect, conflict, authorization revocation and no automatic external-action replay.
11. Low-bandwidth/mobile accessibility, performance, availability, recovery and operational alerting.
12. Audit completeness, retention/legal hold, restricted-content leakage prevention and provider/cost/privacy controls.

Metrics include task completion and resolution time, intake-to-routing latency, transcription/extraction quality by language/file class, preview success, failed/duplicate delivery, notification noise, document retrieval time, user correction rate, unauthorized access, workflow resumption and business outcomes. Establish baselines before setting targets.

No UI mockup, passing unit test, configured bot, or uploaded file alone proves end-to-end operational acceptance. Record capability status independently as Implemented & Verified, Implemented Not Fully Verified, Partially Implemented, Designed Only, Missing or Not Applicable with reason.

## 10. Relationship to existing approved vision

This requirement elaborates the existing Group-level Owner Workspace and executive command center in AI_GROUP_UNIFIED_ENTERPRISE_VISION_AND_EXECUTION_MAP.md, AD-037, AD-038, AD-058, the Implementation Master Blueprint's mobile-first executive interface and Telegram adapter, and the TIA Master Project Specification's Telegram command/notification requirements. It does not replace those sources or narrow the broader Group vision.

The command center is a Group-wide management and operating environment. TIA is one business module within it. The Telegram Bot must therefore serve the Group interaction layer while preserving TIA-specific workflows as one routed capability.

## 11. Approval and implementation boundary

Owner-approved on 7 December 2026 as DEC-GROUP-015. This approves the product requirement, channel parity through shared backend services, Group-wide command-center coverage, document display/management, and typed/voice/file intake across web/mobile and Telegram within platform capabilities.

This approval does not select a Telegram hosting/provider configuration, speech/file extraction vendor, paid service, credential, data-transfer destination or production deployment. It does not close W0/W1, waive W1 blocking dependencies, authorize sensitive actions or alter W0–W7 sequencing. Implementation and production activation remain evidence- and approval-controlled.
