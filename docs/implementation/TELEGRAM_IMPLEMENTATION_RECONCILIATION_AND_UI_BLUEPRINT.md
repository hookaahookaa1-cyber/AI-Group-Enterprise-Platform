# Telegram Implementation Reconciliation & UI Blueprint

**Date:** 9 December 2026  
**Status:** Implementation reconciliation and bounded execution blueprint — documentation proposal  
**Scope:** Group-wide Telegram companion interaction and notification adapter; Owner Quick Access is the primary personal use case  
**Related decisions/designs:** DEC-GROUP-009 / AD-037; DEC-GROUP-015; DEC-BASE-005; AD-007 / AD-011; AD-038; AD-058; Owner Voice & In-App Calls Design  
**Execution sequence:** Existing W0–W7 only. This document creates no new phase, department, employee, architecture ID, canonical store, provider choice or production authorization.

> This blueprint records what was found in the repository and defines how to complete it without creating parallel systems. A path, Protocol, test, or approved design is not evidence of a composed runtime, production activation, or end-to-end acceptance.

## 1. Executive decision

Telegram must be completed as a **Group-wide companion interaction and notification adapter** over the existing AI Group Core. For the Owner, it provides fast access to the CEO, concise group-performance summaries, proactive important notifications, voice-note intake, request tracking, clarification and links to the full Command Center.

Telegram is not:
- a replacement for the web/mobile Command Center or full Dashboard;
- a separate task, approval, document, identity, conversation or decision system;
- a fixed command-only bot or a direct tool-execution interface;
- a TIA-only alert bot;
- a system of record.

The CEO remains the Owner's primary executive interface. The CEO interprets the Owner's natural-language request, asks for clarification when needed, coordinates the relevant company/department/agent, uses canonical application services, and reports outcomes. Telegram transports the interaction; the platform retains the canonical conversation/context and resulting records.

**Implementation rule:** reuse existing contracts and services; complete missing composition and adapters; do not rebuild existing Gateway, task lifecycle, internal notification inbox, evidence registry, or Foundation identity.

## 2. Source-of-truth hierarchy

The following existing documents own the requirements. This blueprint is a crosswalk, not a replacement:

1. `docs/product/GROUP_COMMAND_CENTER_AND_MULTIMODAL_INTERACTION_REQUIREMENTS.md` — DEC-GROUP-015; Group-wide Command Center and multimodal/Telegram requirements.
2. `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md` — DEC-GROUP-009; collaboration and messaging domain, notification routing, shared backend and no-shadow-record boundaries.
3. `docs/communication/OWNER_VOICE_AND_IN_APP_CALLS_DESIGN.md` — Owner voice-note intake, safe transcription and review; separates voice notes from future in-app live calls.
4. `docs/product/OWNER_OPERATING_EXPERIENCE_PARTNER_ACCESS_REVENUE_REQUIREMENTS.md` — Owner ↔ CEO operating relationship, proactive updates and traceable outcomes.
5. `docs/security/IDENTITY_AUTHENTICATION_INTEGRATION_DESIGN.md` — trusted identity, external binding, session and authorization boundary; explicitly says Telegram pairing/provider deployment is not implemented.
6. `docs/implementation/IMPLEMENTATION_DEPENDENCY_MAP.md` and `docs/implementation/OWNER_DIRECTED_ENTERPRISE_CAPABILITY_RECONCILIATION_AND_REWORK_PREVENTION.md` — W0–W7 dependencies and rework prevention.
7. `docs/security/EVIDENCE_REGISTRY_DESIGN.md` and `docs/implementation/FOUNDATION_CROSS_STORE_PERSISTENCE_REGISTER.md` — evidence metadata/content separation and current storage limitations.
8. `docs/governance/EMPLOYEE_IDENTITY_ROLE_ASSIGNMENT_AND_EXECUTIVE_SUCCESSION.md` — stable employee/principal identity, CEO role assignment and authority.
9. `docs/requirements/TRACEABILITY_MATRIX.md` — Telegram interaction-only, idempotency and delivery expectations.

AD-007 and AD-011 are referenced as the owning integration/event-transport and monitoring/notification architecture areas. This review did not locate standalone canonical AD-007 or AD-011 specification files in the repository paths searched. Do not invent their detailed contracts here: the implementation must reconcile with their authoritative Architecture Master Register specifications when available. AD-037 explicitly assigns transport/event delivery to AD-007/AD-011 and workplace routing/presentation to AD-037.

## 3. Current repository evidence

### 3.1 Existing code and tests

| Capability | Canonical owner / existing source | Evidence found | Current classification |
|---|---|---|---|
| Telegram update normalization | Mobile transport adapter: `src/group_operating_systems/mobile/telegram_adapter.py` | `TelegramUpdateAdapter` converts a normalized paired text command to `MobileCommand`; removes raw Telegram IDs from the command | Implemented reference adapter; text-command shaped, not conversational CEO runtime |
| Telegram ingress security | Mobile gateway: `src/group_operating_systems/mobile/telegram_gateway.py` | `TelegramWebhookAuthenticator`, `TelegramPairingPort`, `TelegramCommandAuthorizationPort`, `TelegramOwnerCommandGateway`; webhook secret validation, exact pre-enrolled pair resolution, authorization, duplicate handling and outbox publication | Partial reference implementation; no HTTP route, concrete pairing, production authorizer or runtime composition proven |
| Telegram file intake seam | Same gateway | `TelegramDocumentIntakePort` describes safe, idempotent staging and returns internal document ref | Protocol only; no concrete Telegram media downloader/scanner/intake composition proven |
| Event outbox | `src/ai_group_platform/events.py` | `SQLiteEventOutbox` supports claim, lease, retry, acknowledgement and dead-letter states | Development/reference adapter; production broker/worker topology remains open |
| Telegram gateway tests | `tests/test_group_mobile_telegram_gateway.py` | Tests webhook secret, pairing denial, authorization, deduplication, normalized event and file intake seam | Focused gateway tests; not live Telegram tests |
| Event delivery test proposal | PR #1241, `test/telegram-gateway-outbox-delivery` | One test proves gateway event can be claimed and acknowledged by reference outbox | Open PR, not merged; no consumer, CEO, Dashboard or outbound Telegram path |
| Mobile snapshot contract | `src/group_operating_systems/mobile/contracts.py` | `MobileDashboardSnapshot` carries group/task/approval/incident summary fields | Contract only |
| Mobile snapshot builder | `src/group_operating_systems/mobile/dashboard.py` | `MobileDashboardBuilder.build` projects already-authorized input snapshots and checks exact scope | Builder only; not a multi-domain reader, API endpoint or live aggregation service |
| Voice-note draft | `src/group_operating_systems/mobile/voice_and_calls.py` | Provider-neutral transcription/interpreter/directory ports and `VoiceCommandDraftService` produce reviewable drafts | Reference contracts/service; no Telegram media download, audio store, transcription provider or live composition |
| Foundation external identity | `src/group_foundation/trusted_identity.py`, `src/group_foundation/sqlite_repository.py` | `ExternalIdentityBinding`, `IdentityBindingStore`, `SQLiteIdentityBindingStore`, sessions and trusted principal boundary | Existing Foundation identity primitives; not a Telegram pairing workflow |
| Workforce identity lifecycle | `src/group_foundation/workforce_identity.py` | Owner-controlled identity lifecycle and grant revocation on suspension/revocation | Existing workforce identity lifecycle; not proof of Telegram account ownership or a complete CEO resolver |
| Canonical task creation | `src/group_operating_systems/tasks/application.py` | `TaskCreationApplicationService` verifies trusted context, exact scope authorization, task/envelope consistency, persistence and audit; creates draft only | Reuse when CEO workflow determines a real task is needed; it does not interpret conversation or execute/assign task |
| Task lifecycle | `src/group_operating_systems/tasks/lifecycle_application.py` | Canonical task state transitions | Reuse; no Telegram-specific task lifecycle |
| Approval example | `src/group_operating_systems/catalog/approval_application.py` | Catalog-specific approval application service and injected authority resolvers | Domain-specific example only; no generic CEO/Owner approval service established |
| Internal notification inbox | `src/ai_group_platform/internal_notifications.py` | Business-scoped SQLite inbox, role-queue/personal recipients, acknowledge/resolve, idempotent action records | Internal inbox only; no Telegram sender, notification transport, general preference router or external delivery receipt |
| Evidence registry/content | `src/group_foundation/evidence.py`, `src/group_foundation/filesystem_evidence_store.py` | Evidence metadata and injected content store; filesystem reference adapter | Reusable evidence foundation, not a complete Document Center or secure Telegram upload pipeline |
| API application factory | `src/ai_group_api/app.py` | FastAPI `create_app`, dependency-injected application services and `app.add_api_route` registration pattern | Reusable HTTP composition pattern; no Telegram webhook route found |
| Browser identity dependencies | `src/ai_group_api/dependencies.py` | Foundation session resolution and CSRF dependency | Browser-session boundary; Telegram webhook must use webhook-secret + pairing + Telegram-specific authorization, not browser cookies |
| Current frontend | `web/src/App.tsx`, `web/src/api.ts` | React/TypeScript read-only Model Intelligence view; same-origin API calls | Not a complete Group Command Center, Owner messaging UI, notification center or Telegram companion UI |
| Dashboard E2E | PR #1239 | Playwright tests use the real React Dashboard with API fixtures/mocks | Open PR; frontend behavior only, not live backend/database/Telegram E2E |

### 3.2 Important open PRs and overlap controls

| PR | Current purpose/status | Relevance / handling |
|---|---|---|
| [#1241](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1241) | Open, non-draft, test-only; one test in `tests/test_group_mobile_telegram_gateway.py` | Reuse its intended coverage. Do not create a duplicate gateway-to-outbox test or edit its file from this workstream. It does not implement an event consumer or Telegram delivery. |
| [#1239](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1239) | Open Draft; Playwright Dashboard E2E | Keep separate. It tests the current browser UI using API fixtures, not Telegram or live backend. |
| [#1067](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1067) | Open Draft; broad W1 D02/D05 documentation reconciliation | Avoid editing its W1 files or Master Execution Plan. Telegram documentation must remain a standalone, bounded product/integration blueprint. |

The repository's default branch is `main`. The reviewed Telegram-related PR #1241 changes only the gateway test file; this blueprint is documentation-only and must not modify that file, API runtime, Dashboard source, W1 persistence contracts, or shared task/identity services.

## 4. Explicit gaps — do not treat as implemented

The bounded source review did not establish:

- A concrete Telegram sender/chat pairing store and one-time pairing lifecycle.
- A Telegram webhook HTTP route and production runtime composition.
- A Telegram update parser/SDK adapter connected to the FastAPI application.
- A consumer for `mobile.telegram.owner_command.accepted` that hands work to the CEO conversation/orchestration flow.
- A canonical executive conversation/message service and persistent conversation context integrated with CEO orchestration.
- A CEO-to-Owner reply path and outbound Telegram `sendMessage` adapter.
- Notification routing/preferences/subscriptions/quiet-hours/escalation and Telegram delivery evidence.
- A multi-domain, exact-scope Owner summary read orchestrator/API endpoint.
- A complete Group Command Center/Owner Dashboard or a Telegram-specific frontend surface.
- Secure Telegram document/audio download, quarantine, malware/content scanning, storage composition and retention policy.
- A live transcription provider or concrete voice-note pipeline.
- A generic approval service. The catalog approval service is limited to catalog approvals.
- A production event broker, worker topology, durable delivery operations or production readiness.

Searches for `NotificationDeliveryPort`, `NotificationTransportAdapter`, `ExecutiveConversationService`, `ConversationIntakeService`, `DocumentIntakeService`, `DocumentCenter`, Telegram `sendMessage`, Telegram FastAPI route and a Telegram event consumer did not establish these implementations. This is a bounded search result, not a claim that no similarly purposed code can exist under a different name; re-run exact source census before implementing each gap.

## 5. Canonical boundaries and reuse rules

### 5.1 Identity and pairing

- Telegram is not an Identity Provider. Do not treat Telegram username, display name, phone number, sender ID or chat ID as an authenticated internal principal.
- Pairing must begin from an already authenticated AI Group Owner/authorized-user session and use a short-lived, single-use challenge. The Telegram user proves possession by returning the challenge through the intended bot conversation.
- Bind the exact Telegram sender + chat context to the already resolved internal principal and permitted Group/Company/Business scope. Revalidate lifecycle and authorization on every inbound interaction and before protected outbound disclosure.
- Support expiry, single-use consumption, replay resistance, unlink/revocation, audit and safe re-pairing.
- Do not overload OIDC `VerifiedIdentityClaims` or silently equate a Telegram sender ID with an OIDC issuer/subject. Reuse Foundation trusted-principal and scope authorization; design a Telegram channel-binding store/port and decide whether/how it can safely reuse Foundation persistence before implementation.
- Never accept actor, employee, Owner, CEO, role, or scope identity from message text or callback data.

### 5.2 CEO conversation and canonical tasks

- A normal text or voice note is a communication/intake event addressed to the CEO, not automatically a task command.
- The CEO conversation flow must preserve context, ask clarification, distinguish request/question/information/approval response, and route only after interpretation.
- If a real task is required, create it through the canonical task application service and link it to the conversation/intake record. Do not create a Telegram task table or parallel task lifecycle.
- Existing `TaskCreationApplicationService` is a governed task-creation seam, not the CEO conversation engine, task executor or agent assignment engine.
- Approval requests and decisions must use the canonical approval/decision authority for the relevant domain. Do not treat a Telegram reply, read receipt, button click, or voice transcription as approval. No generic approval application service was established in this review.
- The CEO identity/authority must resolve from the authoritative active Group-scope CEO assignment and Foundation grants at action time. Do not hard-code an employee or infer CEO authority from a name/title string.

### 5.3 Events, notifications and outbound delivery

- Keep AD-007/AD-011 responsible for approved event/transport/monitoring boundaries; AD-037 owns interaction, routing intent and workplace presentation.
- Reuse the existing platform event envelope/outbox where its transaction, idempotency, recovery and durability contracts are accepted. The SQLite reference outbox is not a production broker decision.
- Implement a consumer/worker with stable event identity, claim/lease fencing, bounded retry, deduplication, dead-letter/quarantine and operational evidence. Acknowledgement must not be reported as Telegram delivery.
- Reuse `SQLiteInternalNotificationInbox` for canonical internal notification records only where its scope and lifecycle fit. Add no parallel notification inbox.
- Separate notification lifecycle states: queued, dispatched, delivered, displayed, read, acknowledged, actioned, failed/unknown. Report only states supported by transport evidence.
- Notification routing must consider trusted recipient, role/assignment, scope, subscription, urgency, priority, quiet hours, deduplication, escalation and revocation.
- The Telegram adapter is replaceable. It must not own canonical notification content, task/approval state or audit records.

### 5.4 Documents and voice

- Foundation Evidence Registry owns evidence metadata and content references; AD-038 owns the Document/Records domain and its lifecycle. Evidence registry is not a complete Document Center.
- Existing filesystem evidence adapter declares no encryption-at-rest, retention enforcement or signed download URLs. It is not a production Telegram attachment store.
- Before accepting a Telegram file/audio payload: verify paired identity/scope; enforce file size/type/container/duration; download only through trusted Telegram adapter; scan/quarantine; store in approved private storage; record provenance; expose only internal opaque references.
- Never pass Telegram file IDs or arbitrary URLs to downstream AI/services. Never expose private evidence bytes in bot replies; use authorization-bound secure links into the Command Center.
- Voice notes follow `OWNER_VOICE_AND_IN_APP_CALLS_DESIGN.md`: transcription + intent/addressing draft + internal directory resolution + confidence threshold + Owner review/clarification. No direct tool execution, external outreach, approval or binding commitment from transcription alone.
- Telegram voice notes remain asynchronous messages; future in-app live calling is a separate capability and is not part of this Telegram implementation.

### 5.5 API and Dashboard

- Extend the existing FastAPI `create_app` injection and `app.add_api_route` registration pattern. Do not create a second API application or bypass Foundation service composition.
- The Telegram webhook route must be a narrowly scoped transport boundary: validate Telegram webhook secret, parse/size-limit update, call gateway, return safe response. It must not expose business services or perform orchestration in the HTTP handler.
- Browser Owner APIs must use Foundation session/CSRF dependencies and exact-scope authorization. Telegram webhook authentication is separate from browser authentication.
- The existing React application is currently a read-only Model Intelligence view. Add Owner Command Center, conversations, inbox, summaries and notification views only through the main Dashboard architecture and shared API contracts; do not build a second Dashboard inside Telegram.
- Telegram quick-access replies should be concise and link to canonical Dashboard records for full documents, reports, approvals and complex workflows.

## 6. Reconciled capability matrix and ownership

| Capability / requirement | Canonical owner | Existing source / tests | Integration point | Gap / dependency | Execution owner | PR overlap risk |
|---|---|---|---|---|---|---|
| Inbound Telegram normalization | Mobile transport adapter / AD-007 | `telegram_adapter.py`; mobile contract tests | Telegram SDK/update adapter → normalized update | Expand beyond slash-only command syntax to message, callback, voice and attachment envelopes without making the bot command-only | This workstream, coordinated with main | Medium: shared mobile contracts |
| Webhook authentication | Gateway / AD-007 security boundary | `TelegramWebhookAuthenticator`; gateway tests | FastAPI route → gateway | HTTP route, secret header handling, request limits, replay/update handling and composition | This workstream after W1/API alignment | Medium: API app shared |
| Pairing / unlink / revocation | Foundation identity + channel binding | `trusted_identity.py`; identity binding tests; Telegram pairing Protocol | Authenticated Owner session → one-time challenge → Telegram sender/chat binding | Concrete binding lifecycle, storage, revocation and audit; do not treat Telegram as IdP | Main chat owns Foundation/W1; this workstream supplies Telegram contract | High: identity/W1 |
| Fresh scope authorization | Foundation / AD-005 | Foundation application/access control and Telegram authorizer Protocol | Pairing resolution → Foundation authorization | Concrete authorizer composed with exact scope, active assignment and current grants | Main chat | High: W1/security |
| Telegram ingress gateway | Mobile integration | `telegram_gateway.py`; `test_group_mobile_telegram_gateway.py`; PR #1241 | Webhook route → existing gateway → event outbox | Keep current implementation; extend only after event consumer contract and PR #1241 review | This workstream coordinates; do not duplicate tests | High: PR #1241 |
| Event consumer / CEO handoff | AD-007 event integration + CEO/Group Core | Event envelope/outbox; no Telegram consumer established | Outbox worker → conversation intake → CEO orchestrator | Define event contract, consumer inbox/idempotency, retry/unknown outcome and CEO composition | Main chat for shared core; integration design here | High: event/W1 |
| CEO conversation context | AD-037 communication domain / CEO orchestration | Requirements/design only; no named runtime service found | Inbound text/voice → canonical conversation intake → CEO | Persistent conversation/message model, context retrieval, clarification and reply generation | Main chat owns core; this workstream defines Telegram adapter | High: W2/AD-037 |
| Task creation and tracking | AD-009 / Tasks domain | `TaskCreationApplicationService`, lifecycle service and tests | CEO intent decision → canonical task service → status query | Link task to conversation; no auto-task for every message; shared human claim is W2 dependency | Main chat | High: task lifecycle/W2 |
| Approval and decisions | Domain approval authority / AD-010 | Catalog approval application; decision/governance records | CEO presents canonical pending decision → authenticated action-specific endpoint | No generic approval service proven; domain-specific approval and Owner reserved authority must be resolved | Main chat | High: W1/W2 and approval domain |
| Owner group summary | AD-037 presentation + each canonical domain | Snapshot contract/builder only | Authorized read orchestrator → snapshot API → Telegram formatter | Multi-domain source readers, freshness/provenance and exact-scope read orchestration | Main chat for shared read APIs; Telegram formatter here | High: Dashboard/API |
| Internal notification inbox | D01 / platform internal notifications | `internal_notifications.py` and tests | Canonical event → internal inbox | Reuse; do not clone inbox | Main chat for shared service | Medium |
| Notification routing/preferences | AD-007/AD-011 transport; AD-037 routing intent | Requirements only; no generic router found | Internal notification → recipient policy → Telegram delivery adapter | Subscriptions, quiet hours, priority, dedup, escalation and revocation | Main chat for shared routing contract; adapter here | High: W1/AD-011 |
| Outbound Telegram delivery | AD-007 provider adapter | No sender/sendMessage implementation found | Notification/reply worker → Telegram Bot API adapter | Provider adapter, stable delivery IDs, retry/unknown and delivery receipts | This workstream after shared contracts | Low–medium: new adapter |
| Document intake | AD-038 + Foundation Evidence | Evidence registry, content store and Telegram intake Protocol | Telegram attachment → secure intake → evidence/document record | Concrete scanner, quarantine, approved durable store, retention, malware checks and authorized link | Main chat owns AD-038/W1; Telegram adapter here | High: evidence/W1 |
| Voice-note intake | Voice design + AD-038 | Voice draft service/ports and tests | Telegram audio → secure media store → transcription → review draft | Telegram media adapter, provider, quarantine and Owner review UI | Main chat for voice/core contracts; adapter coordination here | High: voice/records |
| Telegram UX | AD-037 presentation | Gateway command vocabulary; product design docs | Bot messages, buttons, callbacks, summaries and deep links | Conversational-first UX, CEO persona, concise status and safe callback handling | This workstream | Low, unless shared API contracts modified |
| Dashboard quick access | AD-037 web/mobile Command Center | Current React Model Intelligence app; PR #1239 | Shared Owner API → React Command Center | Full Owner workspace, conversation and notification UI not yet proven | Main chat owns Dashboard; this workstream provides UI contract | High: PR #1239 / main Dashboard |
| Observability / operations | AD-011 / D01 | Health, incidents, event outbox and internal inbox references | Worker/webhook metrics, incidents, delivery evidence | Production monitoring, secrets, rate limits, runbook, recovery and retention | Main chat / W1 | High: W1 and operations |

## 7. Target interaction and UI blueprint

### 7.1 Owner's Telegram home

The first screen/message should feel like a direct channel to the AI Group CEO, not a technical bot console:

- Greeting and CEO identity.
- Latest concise Group status, with an explicit data timestamp/freshness note.
- Priority items requiring the Owner's attention.
- Recent requests and their current states.
- Important notifications not yet acknowledged.
- Main quick-access actions:
  - Group summary
  - Companies and business status
  - My requests
  - Pending decisions (view/continue only; action uses protected canonical workflow)
  - Reports
  - Notifications
  - Open Owner Dashboard

The UI must not display invented sample metrics as real data. Until source APIs exist, show an explicit unavailable/not-yet-connected state.

### 7.2 Conversational interaction

- Free-form text is the primary input; slash commands may remain optional shortcuts/help, not the required user experience.
- The CEO acknowledges receipt, asks clarification, and reports progress/results.
- Every conversation is linked to canonical platform conversation/message records once the shared AD-037 messaging service is available.
- A request may remain a question or discussion; task creation happens only when the CEO/workflow determines a task is appropriate.
- The user can ask for a request's status and receive a short answer with a deep link to the authoritative task/report.
- Do not claim completion based only on message delivery or event acknowledgement.

### 7.3 Notification message design

Each important notification should include:
- clear source and urgency/priority;
- concise summary and why it matters;
- affected company/business and canonical record reference;
- requested next action, if any;
- safe deep link to the Dashboard;
- timestamps and explicit delivery/acknowledgement semantics.

Buttons such as “Open”, “View details”, “Acknowledge receipt” and “Reply” must not imply approval. Approval/decision buttons, if later permitted, must call the relevant protected API with fresh authorization, action-specific confirmation, idempotency and audit.

### 7.4 Voice and file interaction

Voice note:
1. “Received” acknowledgement only after secure intake is accepted.
2. Processing state, then transcript and interpreted intent.
3. Show who the message is addressed to (CEO), detected scope and confidence.
4. Ask for correction/confirmation when confidence or recipient resolution is insufficient.
5. Never execute a consequential action solely because it was spoken.

File:
1. Confirm receipt only after file staging has succeeded.
2. Return an internal document reference and safe status.
3. Link to the Command Center for preview/review.
4. If the file cannot be handled within Telegram constraints, direct the user to secure Dashboard upload.

## 8. Runtime architecture and event flow

### Inbound text
`Telegram Bot API webhook → FastAPI Telegram transport route → webhook secret verification → update normalization → exact sender/chat pairing → Foundation authorization for scope/action → TelegramOwnerCommandGateway → durable accepted-event publication → consumer inbox/idempotency → canonical AD-037 conversation intake → CEO orchestration → response event → outbound delivery worker → Telegram reply`

The current implementation proves only a bounded portion through gateway/outbox publication. The remaining arrows are target integration work and must be tested individually.

### Inbound voice/file
`Telegram webhook → pairing and scope authorization → trusted media download → limits/type/duration checks → quarantine and malware/content scan → approved private content store → internal opaque media/document ref → voice/document domain service → reviewable result → CEO conversation`

No Telegram file ID or arbitrary URL may cross the trusted intake boundary.

### Outbound notifications
`Canonical domain event → existing internal notification record (where appropriate) → AD-037 routing intent/preferences → AD-007/AD-011 delivery worker → Telegram adapter → delivery evidence/status → retry/dead-letter/incident handling`

Use the same canonical notification and audit identities across web and Telegram. Do not duplicate the notification record for each channel.

## 9. Delivery and acceptance gates

### Gate A — Source and contract reconciliation
- Confirm current main and all related open PRs before each shared-file change.
- Reconcile the exact AD-007/AD-011 canonical specifications from the Architecture Master Register.
- Approve event schema, channel binding contract, CEO conversation handoff and notification lifecycle ownership.
- No code changes to shared W1 identity, persistence, event, task or approval services in this Telegram workstream.

### Gate B — Pairing and webhook
- One-time challenge expires, is single-use and cannot be replayed.
- Wrong sender/chat, revoked binding, inactive principal, wrong scope and unauthorized action fail closed.
- Webhook secret missing/invalid is rejected.
- Telegram update replay creates no duplicate canonical event.
- Raw Telegram IDs and secrets do not leak into logs/events/audit payloads.
- Webhook rate and payload-size limits are enforced.

### Gate C — CEO conversation
- Free-form text reaches the correct canonical conversation and CEO context.
- CEO can ask clarification and respond without automatically creating a task.
- When a task is warranted, exactly one canonical task is created and linked.
- Replayed events do not create duplicate messages/tasks.
- Unauthorized users cannot read or continue another principal's conversation.
- CEO role is resolved from the active Group-scope assignment and current authority, not hard-coded.

### Gate D — Outbound and notifications
- A single canonical notification can be delivered to approved web and Telegram channels without duplicate business records.
- Retry, timeout, ambiguous delivery and dead-letter behavior preserve stable identities.
- The UI distinguishes queued, dispatched, delivered, displayed, read, acknowledged and actioned only when supported by evidence.
- Quiet hours, urgency, subscription, deduplication and escalation are tested.
- A failed Telegram send does not lose the canonical notification or business record.

### Gate E — Voice and documents
- Media limits, content-type validation, quarantine, scanning and private storage are tested.
- Raw Telegram file IDs are never passed to downstream services.
- Arabic/Egyptian Arabic and English transcription capability is evaluated using actual samples before provider selection.
- Low confidence or ambiguous recipient requires clarification.
- Voice transcription cannot execute tools, approve, send external outreach or create binding commitments.
- Document access links are scoped, short-lived where appropriate, and re-authorized.

### Gate F — End-to-end
Test the real chain with a non-production bot and controlled test account:
1. Telegram text → webhook → pairing/auth → outbox → consumer → CEO conversation.
2. CEO reply → outbound worker → Telegram delivery.
3. Telegram notification → canonical notification → Telegram and Dashboard visibility.
4. Owner request → canonical task creation only when warranted → task status update → Telegram response.
5. Voice note → secure media intake → transcription → review/clarification.
6. File → secure intake → evidence/document reference → authorized Dashboard link.
7. Revocation during an active conversation blocks subsequent access/actions.

Playwright covers browser UI only. Use dedicated webhook/worker integration tests for Telegram and service tests for backend. Claim full E2E acceptance only after all relevant boundaries are exercised against the composed test runtime.

## 10. Execution ownership and PR isolation

**This workstream (Telegram-focused):**
- Maintain this reconciliation/UX blueprint.
- Design Telegram message/callback UX and the replaceable Telegram transport adapter.
- Implement Telegram-only adapter code after the shared contracts and W1 gates are confirmed.
- Add tests that do not duplicate PR #1241 or change shared main-chat files.

**Main implementation workstream:**
- Own W1 identity/persistence/security prerequisites.
- Own canonical AD-037 conversation/message domain and CEO orchestration.
- Own task/approval service changes and exact-scope authorization.
- Own shared notification routing, event runtime/consumer and monitoring contracts.
- Own Document Center/AD-038 and shared voice-review capabilities.
- Own the full React Command Center and its shared API contracts.

**Coordination rule:** Before touching a shared file, compare current `main`, all open PR heads and changed-file lists. If a required change belongs to the main workstream, produce a concise integration handoff instead of editing the same file here. Keep Telegram-specific changes in a separate branch/PR. Do not merge any PR without explicit Owner approval.

## 11. Secrets, provider and deployment policy

- Do not create a BotFather bot or issue a bot token until the webhook route, deployment host, secret store and acceptance plan are ready.
- No token belongs in source code, GitHub commits, issue/PR comments, logs, browser bundles, screenshots or ordinary chat messages.
- When ready, the Owner creates the bot and enters the token directly into the approved deployment secret manager. The exact secret names and host-specific instructions must be documented only after the runtime and hosting decision are approved.
- The webhook secret is separate from the bot token and must be generated as a high-entropy value.
- No Railway deployment, paid service, production database, external provider subscription or credential activation is authorized by this blueprint.
- Follow Free-First, Evidence-Based Upgrade: test free/open-source and free tiers first; do not consume limited trials before the application is ready.

## 12. Current decision and next step

This document is a reconciliation and implementation blueprint only. It does not activate Telegram, select a Bot API library, choose a transcription vendor, authorize a production database or deployment, or change the W0–W7 sequence.

The first executable Telegram slice after the shared contracts are cleared should be **Owner text-message webhook → secure pairing/authorization → existing Gateway/outbox → test consumer that hands off to the canonical CEO conversation service → outbound reply adapter**, with no automatic task creation. Voice, documents and notification subscriptions follow their own prerequisites.

**Owner review required before any shared runtime implementation:** confirm the exact CEO conversation intake contract and the AD-007/AD-011 authoritative service contracts with the main implementation workstream. Until those are reconciled, keep implementation to isolated Telegram adapter work and tests only.
