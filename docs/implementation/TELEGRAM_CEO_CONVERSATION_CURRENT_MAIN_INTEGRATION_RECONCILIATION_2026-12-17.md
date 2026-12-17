# Telegram as the CEO Conversation Channel — Current-Main Integration Reconciliation

**Date:** 2026-12-17  
**Status:** CURRENT-MAIN INTEGRATION RECONCILIATION — DOCUMENTATION ONLY; NOT RUNTIME ACCEPTANCE OR PRODUCTION AUTHORIZATION  
**Supersedes:** Historical implementation/UX and CEO handoff content in PRs #1246 and #1254 (2026-12-09).  
**Architecture authority:** Owner-approved DEC-GROUP-009 / AD-037; DEC-GROUP-015; AD-007/AD-011 transport and monitoring boundaries; AD-038 records; existing Foundation identity and Task domain.  
**Execution boundary:** No runtime, API composition, schema, permission, credential, provider activation, deployment, production, paid usage or external communication change is authorized by this document.

## 1. Executive disposition

Telegram is a Group-wide companion interaction and notification adapter. It is not the system of record, a separate task/approval/conversation store, a fixed-command-only bot, or a TIA-only alert channel.

The two historical PRs are complementary:
- **#1246** provides the broad AD-037/Command Center/Telegram integration and UI crosswalk.
- **#1254** defines the specific distinction between ordinary Owner conversation messages and explicit command shortcuts, and the intended handoff to the canonical CEO conversation flow.

Their 9 December implementation status is stale. The following PRs have since merged:
- **#1248** — secure Owner text/voice message ingress and event contract.
- **#1251** — isolated Telegram Bot API outbound `sendMessage` adapter.
- **#1241** — test-only command gateway → reference outbox delivery test.
- **#1239** — Owner Dashboard Playwright E2E tests.

The correct current status is therefore **two transport adapters and bounded reference tests exist; the CEO conversation consumer, canonical Conversation/Message runtime, outbound notification policy/routing, concrete pairing/media composition, and production route composition remain unproven**. Do not reimplement the merged adapters or describe Telegram-to-CEO end-to-end integration as complete.

## 2. Canonical product and architecture boundaries

AD-037 is the Owner-approved collaboration experience and coordination layer over canonical Group services. It owns the conversation/message collaboration domain and user-facing interaction intent. It does not replace:
- Foundation identity, authentication, authorization or workforce lifecycle;
- canonical task, project, meeting, decision or approval services;
- AD-038 document/records/evidence lifecycle;
- AD-007 event/transport integration and AD-011 monitoring/notification operations;
- D05 legal/authority decisions or external communication approval.

DEC-GROUP-015 requires one Group Command Center and multimodal intake through the same governed Group workflow. Telegram must share the same identity, authorization, task, document, event and audit services as the web/mobile Command Center. It must not become a parallel assistant or shadow system of record.

Core semantics:
1. A message is not a task, decision, approval, contract or proof of completion.
2. Workspace membership, Telegram pairing, a read receipt or a button click does not itself grant business authorization.
3. A Telegram send accepted by the provider does not prove display, reading, acknowledgement, agreement or approval.
4. A voice transcript is untrusted input, not identity or authority.
5. External customer/supplier communication remains governed by AD-022/AD-032 and the relevant commercial workflow; an internal Owner companion bot is not an external CRM or dispatch channel.

## 3. Current-main implementation inventory

| Capability | Current-main source / merged PR | What is actually present | What remains unproven |
|---|---|---|---|
| Existing command intake | `src/group_operating_systems/mobile/telegram_gateway.py`; #1241 | `TelegramOwnerCommandGateway`, webhook-secret check, pre-enrolled sender/chat pairing port, command authorization port, update dedupe, command event publication | Concrete pairing store/production authorizer and production composition; this is a command shortcut path, not free-form CEO conversation |
| Ordinary Owner text/voice intake | `src/group_operating_systems/mobile/telegram_owner_messages.py`; #1248 | `TelegramOwnerMessageGateway`, v1 `mobile.telegram.owner_message.accepted` contract, webhook-secret validation, pairing/authorization ports, bounded text/voice metadata, update dedupe and transactional SQLite reference inbox/outbox publication | Canonical event consumer, AD-037 conversation intake, CEO orchestration, production pairing/authorizer composition and registration in shared runtime |
| HTTP webhook adapter | `src/ai_group_api/telegram_webhook.py`; #1248 | Opt-in FastAPI route registrar; bounded request body, Telegram secret header, supported text/voice update parsing; route tests | `create_app` currently has no Telegram gateway parameter/registration; no production route is shown as composed or deployed |
| Voice media staging seam | `TelegramVoiceNoteIntakePort` in `telegram_owner_messages.py` | Protocol requires bounded secure staging and opaque internal reference; gateway refuses a raw Telegram file ID or URL as the returned reference | No concrete Telegram media downloader, scanner/quarantine, private object-store adapter, retention/deletion policy or transcription provider |
| Outbound Bot API wire adapter | `src/group_operating_systems/mobile/telegram_bot_api.py`; #1251 | Injected HTTPS transport, official Telegram API host validation, redirect rejection, bounded response, secret-safe errors/repr, `send_message` and parsed provider response | No recipient resolver, notification policy, durable delivery worker, retries/dead-letter, canonical outbound message persistence or delivery-state service |
| Event/outbox primitives | `EventContractRegistry`, `ContractAwarePublisher`, `SQLiteEventOutbox`, shared worker/inbox/UoW primitives | Reusable reference event infrastructure; #1241 covers command event claim/ack path | No proven consumer for `mobile.telegram.owner_message.accepted` that delegates to AD-037; SQLite reference outbox is not a production broker decision |
| CEO conversation/message runtime | AD-037 architecture | Owner-approved canonical domain boundary and requirements | Bounded current-main search did not locate a canonical Conversation/Message application service, repository, persistent context store, or CEO conversation handler |
| Task creation | `TaskCreationApplicationService` in `src/group_operating_systems/tasks/application.py` | Governed draft task creation with trusted context, exact scope, permission, package binding, shared transaction and audit | Does not interpret messages, run the CEO conversation, execute tasks or assign agents |
| Internal notifications | `src/ai_group_platform/internal_notifications.py` | Bounded incident-notification inbox/lifecycle | Not a general CEO reply store, notification router, external Telegram sender or delivery receipt |
| Dashboard tests | #1239 merged | Playwright E2E for the current web Dashboard using test API fixtures | Does not establish a complete Group Command Center, live backend aggregation or Telegram integration |

### 3.1 Exact merged test evidence

The following workflow runs were found on the exact merged PR heads:

| PR | Exact head | Relevant successful checks |
|---|---|---|
| #1241 | `75af425c6305167a4dd50fceecabeb1d37d8032f` | Group Mobile Telegram Gateway Transaction Tests `48400625101`; Final Enterprise Batch Acceptance Tests `48400623845`; Project Activity Ledger `48400623553` |
| #1248 | `ae87af487d3bca8c16226a3ff052a75630987c75` | Telegram Owner Message Intake Tests `48390024718`; Final Enterprise Batch Acceptance Tests `48390024685`; Project Activity Ledger `48390024891` |
| #1251 | `09d25116b851767600b9991c377b1c715c4f9ed6` | Telegram Bot API Outbound Transport Tests `48392664507`; Project Activity Ledger `48392664447` |
| #1239 | `57e7db1a5f02a9f674a10cc9c9dde5319f11e248` | Owner Dashboard Web Build `48380216166`; Owner Dashboard Playwright E2E `48380215919`; Project Activity Ledger `48380216034` |

These are historical exact-head CI results for the merged PRs. They prove only the named test scope; they do not prove runtime composition, live Telegram access, CEO end-to-end behavior or production readiness.

## 4. Inbound event semantics and CEO handoff

Two event meanings must remain separate:

- `mobile.telegram.owner_message.accepted` — ordinary paired Owner text or voice-note intake for the CEO conversation.
- `mobile.telegram.owner_command.accepted` — an explicitly parsed, supported command shortcut.

Do not translate every free-form message into `new_request`, `route_task` or another command. Do not create a task merely because a message arrived.

The current Owner-message v1 event contains bounded metadata including `actor_ref`, `message_id`, `message_kind`, `source`, `source_update_id`, `received_at`, and either text or an opaque `internal_content_ref`. It carries the Business scope in the event envelope. The raw Telegram file ID/provider URL must not be placed in the event.

### Required target handoff

```text
Telegram webhook
  → opt-in Telegram webhook route
  → TelegramOwnerMessageGateway
  → registered owner_message.accepted contract
  → shared event outbox / worker / consumer inbox / UoW
  → canonical AD-037 Conversation/Message intake
  → CEO / Group Orchestrator
  → canonical ConversationMessage response
  → AD-007 / AD-011 routing and delivery policy
  → Telegram Bot API adapter
```

This is the target architecture, not an implemented runtime flow.

Before a consumer acts, it must revalidate the paired principal, active identity/assignment, permission and exact Business scope. Event payload identity fields alone are not fresh proof of authorization. Conversation persistence and event acknowledgement must follow the canonical transaction/idempotency/recovery contract; unknown outcomes must not create duplicate messages.

### Task creation is conditional

Only the CEO conversation workflow decides whether an incoming message warrants a task. If it does, it may call the existing `TaskCreationApplicationService` with a verified trusted context and approved task envelope. The service creates a Draft task; it does not assign or execute it. Greetings, questions, discussion and clarification create no task.

No Telegram consumer may write TaskRecord or task tables directly. A message, voice transcription, delivery receipt or callback is never an approval or a binding commitment.

## 5. Pairing, identity and authorization

Telegram is not an identity provider. Telegram sender ID, chat ID, username, phone number and display name are not internal identity credentials.

The current gateway accepts a `TelegramPairingPort` and `TelegramOwnerMessageAuthorizationPort`/`TelegramCommandAuthorizationPort`; tests use fakes. The bounded source review did not establish a production pairing store or complete Foundation-backed composition.

Any future pairing lifecycle must:
- begin from an already authenticated internal Owner/authorized-user session;
- bind the exact Telegram sender + chat context to an existing internal principal and allowed Business scope;
- use a short-lived, single-use challenge with expiry and replay resistance;
- support unlink/revocation and revalidate active identity/assignment/permission on every inbound action and protected outbound disclosure;
- never accept actor, employee, Owner, CEO, role or scope identity from message text/callback data;
- avoid treating a Telegram sender ID as an OIDC issuer/subject or overloading verified OIDC claims.

Do not create a second identity master. Reconcile a suitable channel-binding record/port with Foundation identity and W1 requirements before any implementation.

## 6. Outbound delivery and notification lifecycle

AD-037 §4.8 requires routing by trusted identity, role, assignment, scope, subscription, priority, urgency and escalation policy. It requires distinct delivery states where evidenced: queued, dispatched, delivered, displayed, read, acknowledged, actioned and failed/unknown. Acknowledgement is not agreement, approval, task acceptance or legal notice.

The merged Telegram Bot API client is a wire adapter only:
- accepts a bot token at construction (no token is committed by this design);
- posts `sendMessage` through an injected transport to the official HTTPS API host;
- rejects redirects and bounds response size;
- redacts token-bearing transport failures;
- supports text only and intentionally does not expose arbitrary reply_markup/buttons.

It does not own recipient resolution, authorization, notification policy, scheduling, retry orchestration or canonical delivery evidence. The shared AD-007/AD-011 contract must own those concerns. Do not create a Telegram-specific notification inbox, retry framework or event schema.

A successful Bot API response is evidence that Telegram accepted the send request. It is not evidence the message was displayed or read. Delivery timeout/unknown must preserve the canonical response and use the shared retry/reconciliation contract when accepted.

## 7. Voice and document intake

The current Owner-message gateway has a voice staging protocol and accepts only a bounded opaque internal reference. It does not itself download, scan, quarantine, store or transcribe voice media. The approved Owner Voice design requires:
1. validate pairing and Business scope before accepting media;
2. download via a trusted adapter, enforce file type/size/duration and scan/quarantine;
3. store in approved private storage and expose only an opaque internal reference;
4. transcribe through a replaceable provider and preserve original audio/provenance;
5. interpret to a reviewable draft, resolve intended recipients only against the authorized internal directory, and require clarification/review when confidence or identity is ambiguous.

Voice text is untrusted input. It cannot independently execute tools, approve offers, send outreach or create binding commitments. No transcription provider, production media storage or live voice-note pipeline is selected/configured by the merged ingress adapter.

Document/file intake is also separate. The existing command gateway's document intake port is not a completed secure Telegram download/scanning/storage pipeline. AD-038 owns canonical document/records lifecycle. Do not invent a Telegram document store.

## 8. Dashboard and user experience

DEC-GROUP-015 defines the Group Command Center as the unified presentation/orchestration surface. The existing React Dashboard E2E test PR #1239 is merged, but it does not establish a complete Owner Command Center.

Telegram should provide concise quick access and notification interaction, with secure links to canonical Dashboard records for full reports, documents, approvals and complex workflows. The Dashboard remains the full operating surface; do not build a second dashboard or make Telegram chat history canonical.

The main web API currently exposes injected route-registration patterns, but the bounded inspection of `src/ai_group_api/app.py` did not find a Telegram webhook dependency/registration. The separate webhook registrar's tests use a test FastAPI app. Therefore a tested route registrar is not evidence of production route composition or deployment.

## 9. Bounded gap list and dependency order

The next safe implementation planning should resolve these in order, without bypassing W0/W1 or owner-reserved decisions:

1. **Canonical AD-037 Conversation/Message contract:** confirm or implement the canonical application service, repository, persistence lifecycle, message identity, thread/conversation resolution, context retention and idempotent intake semantics.
2. **CEO orchestration entry point:** define the trusted context, scope and handoff contract. CEO intent handling must distinguish conversation, clarification, task proposal and protected action.
3. **Shared event composition:** register the existing v1 owner-message contract in the accepted AD-007 composition and bind a consumer using the existing worker/inbox/UoW primitives. No new event framework.
4. **Identity/pairing composition:** provide a Foundation-backed channel binding and per-message authorization/revocation check; do not use test fakes in production.
5. **Canonical outbound message and notification routing:** persist the CEO response as an AD-037 ConversationMessage and route through the accepted AD-007/AD-011 service. Bind the existing Bot API client only as the replaceable final transport.
6. **Delivery evidence and recovery:** test dedupe, bounded retries, timeout/unknown, dead-letter/quarantine, revocation, delivery-state distinctions and canonical response preservation.
7. **Voice/document path:** only after approved private storage, scanning, retention, transcription and D05/D02 handling boundaries exist.
8. **Command Center integration:** expose conversations, inbox, notifications and linked records through the existing Dashboard architecture and trusted API composition.

The first meaningful end-to-end acceptance slice is text-only: authenticated paired Owner message → exact-scope authorization → event consumer → canonical Conversation/Message persistence → CEO response persistence → mocked Telegram outbound delivery. It must not auto-create a task. Voice and documents follow separately.

## 10. Explicit non-claims and gates

This document does not claim:
- a production Telegram pairing/enrollment workflow;
- a production Telegram webhook route or app composition;
- a real event consumer for `mobile.telegram.owner_message.accepted`;
- a canonical Conversation/Message runtime or CEO conversation handler;
- a complete notification routing/delivery service;
- secure Telegram file/audio downloader, scanner, quarantine or object storage;
- a transcription provider or live voice-note operation;
- a complete Group Command Center;
- a live Bot API call, token, deployment, production activation or Owner operational acceptance.

No new provider, bot token, webhook secret, paid service, production credential, data transfer, external communication or deployment is authorized. W0/W1, DB2-L, W2–W7 and TIA production gates remain unchanged.

## 11. Current-main source basis

Reviewed current-main sources include:
- `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md`
- `docs/product/GROUP_COMMAND_CENTER_AND_MULTIMODAL_INTERACTION_REQUIREMENTS.md`
- `docs/communication/OWNER_VOICE_AND_IN_APP_CALLS_DESIGN.md`
- `docs/security/IDENTITY_AUTHENTICATION_INTEGRATION_DESIGN.md`
- `src/group_operating_systems/mobile/telegram_gateway.py`
- `src/group_operating_systems/mobile/telegram_owner_messages.py`
- `src/group_operating_systems/mobile/telegram_bot_api.py`
- `src/ai_group_api/telegram_webhook.py`
- `src/ai_group_api/app.py`
- `src/group_operating_systems/tasks/application.py`
- `src/ai_group_platform/internal_notifications.py`
- `tests/test_group_mobile_telegram_gateway.py`
- `tests/test_group_mobile_telegram_owner_messages.py`
- `tests/test_telegram_webhook_route.py`
- `tests/test_telegram_bot_api_outbound.py`

**Conclusion:** retain the useful architecture and conversational semantics from #1246/#1254, but do not merge their 9 December branch snapshots. The current implementation already has distinct secure Owner-message ingress and outbound Telegram wire adapters. The next missing capability is not another Telegram adapter: it is the canonical AD-037 Conversation/Message and CEO handoff, plus accepted AD-007/AD-011 composition and delivery evidence. Build that through the owning shared services without duplicate records or bypassing identity, audit and phase gates.
