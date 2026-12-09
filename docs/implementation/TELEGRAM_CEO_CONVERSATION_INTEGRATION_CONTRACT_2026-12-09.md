# Telegram → CEO Conversation Integration Contract
**Date:** 2026-12-09  
**Status:** Integration handoff / implementation boundary; not an Architecture or Security acceptance  
**Scope:** Close the architectural dependency for Telegram conversational integration without changing W0/W1 status or creating parallel platform services.

## 1. Executive resolution

Telegram is a Group-wide conversational companion channel to the AI Group CEO / Group Orchestrator. Free-form text is the primary interaction. Slash commands may remain optional shortcuts, but they are not the default interaction model and must not turn Telegram into a fixed-command bot.

The inbound event for ordinary Owner text/voice messages is:

`mobile.telegram.owner_message.accepted`

The existing event:

`mobile.telegram.owner_command.accepted`

remains a separate compatibility/shortcut path for explicitly parsed commands. It is not the canonical representation of ordinary conversation messages.

This resolves the semantic distinction at the integration boundary. It does **not** claim that the CEO conversation service, consumer, response routing, or full end-to-end integration already exists.

## 2. Current repository evidence

### 2.1 Inbound message contract — available on PR #1248 branch

PR #1248 (`feat/telegram-owner-message-ingress`) adds:

- `TelegramOwnerMessageGateway` for authenticated, paired, Business-scoped text and voice-note intake.
- Contract factory `telegram_owner_message_event_contract()`, event type `mobile.telegram.owner_message.accepted`, schema version 1.
- Contract-aware publication through the existing `ContractAwarePublisher` and shared SQLite reference outbox.
- An opt-in FastAPI route registrar; it is not yet wired into the shared `create_app` composition.
- Update-level deduplication and opaque internal voice-content references; Telegram file IDs/provider URLs are not placed in the event.
- Tests for text/voice intake, authorization, duplicate updates, webhook authentication and HTTP route behavior.

The v1 payload fields are:

| Field | Contract | Meaning |
|---|---|---|
| `actor_ref` | required string | Paired Owner principal reference |
| `message_id` | required string | Stable Telegram-origin message reference |
| `message_kind` | required string | `text` or `voice_note` |
| `source` | required string | `telegram` |
| `source_update_id` | required integer | Telegram update sequence used for intake deduplication |
| `received_at` | required string | Source receipt timestamp |
| `text` | optional string | Text content when message_kind is text |
| `internal_content_ref` | optional string | Opaque internal media reference for voice |

The EventEnvelope additionally carries event ID, event type, schema version, Business ID, correlation ID and occurrence timestamp.

**Important readiness qualifier:** this contract and gateway are on PR #1248, not yet on `main`. The PR says explicitly that its contract factory is exposed for later registration in the shared AD-007 composition. A shared production/test runtime composition still needs to register this same contract; do not create another contract definition.

### 2.2 Existing command event

The existing command gateway in `src/group_operating_systems/mobile/telegram_gateway.py` parses a restricted command vocabulary and publishes `mobile.telegram.owner_command.accepted`. Its payload includes command-oriented fields such as `command_name`, `arguments`, `target_department` and `requires_confirmation`.

That event means: *a supported command was parsed and accepted by the command gateway*. It does not mean: *an ordinary message was received for an ongoing CEO conversation*.

Do not translate every free-form message into a `new_request`, `route_task` or other command. Do not create a task merely because a message arrived.

### 2.3 Existing shared event runtime

The repository already has reusable platform components:

- `EventContractRegistry` and `ContractAwarePublisher`.
- `SQLiteEventOutbox` as a reference delivery queue.
- `EventWorker`, `SQLiteConsumerInbox` and consumer Unit of Work interfaces.
- Worker handlers use the established `EventHandler(UoW, EventEnvelope)` shape.

These are the consumer/delivery primitives to reuse. No Telegram-specific outbox, inbox, worker or event framework should be created.

### 2.4 CEO conversation service — not found as a runtime capability

The approved AD-037/product requirements and the Telegram reconciliation blueprint define the CEO-mediated conversation experience. However, the current source search did not identify a canonical runtime Conversation/Message application service, persistent conversation history/context service, or CEO conversation handler to inject.

PR #1248 explicitly leaves the CEO consumer, conversation history/context and outbound Telegram replies for later integration. The Telegram reconciliation blueprint likewise assigns the canonical AD-037 conversation domain and CEO orchestration to the shared implementation workstream and says the exact intake contract must be reconciled before shared runtime implementation.

Therefore, a handler that merely acknowledges an event, invents a conversation table, or calls an LLM directly would not be a valid completion. The missing canonical AD-037 service is a real integration dependency.

### 2.5 Central task creation service — exists and remains authoritative

The canonical task creation entry point is:

`group_operating_systems.tasks.application.TaskCreationApplicationService.create_task(...)`

It verifies trusted request context, exact requester/creator and scope consistency, approved task envelope/package binding, Foundation permission, and writes the Draft task, immutable execution contract and audit event through its configured transaction context.

The Telegram consumer/CEO layer must not write TaskRecord or task tables directly. The CEO conversation workflow decides whether a message warrants a task; only then may it call the existing TaskCreationApplicationService with the required trusted context and approved task envelope. Ordinary discussion, questions and clarifications create no task.

### 2.6 Notifications and outbound transport — distinct boundaries

The existing `InternalNotificationService` and `SQLiteInternalNotificationInbox` are a bounded internal inbox for the current incident-notification lifecycle. The low-level creation method is specifically `create_incident_notification` and writes the fixed `SLA_INCIDENT_OPENED` type. The service provides trusted inbox reads and acknowledge/resolve transitions; it is not a general-purpose CEO reply or notification-routing API.

The repository's architecture review also records that this internal inbox does not itself provide external delivery, paging or a delivery receipt.

PR #1251 adds a provider-specific Telegram Bot API `sendMessage` transport/client only. Its stated boundary excludes notification policy, recipient resolution, identity/pairing, routing, scheduling, retries and CEO conversation behavior.

Consequently:
- Do not repurpose the incident inbox as a generic conversation-reply service.
- Do not create a parallel notification service or a Telegram-only canonical notification store.
- CEO replies must first be persisted as canonical conversation messages by AD-037.
- Domain notifications/replies must flow through the authoritative AD-007/AD-011 routing and delivery contract once that service is available.
- The Telegram Bot API client is only the replaceable final channel adapter behind that shared delivery boundary.

## 3. Target runtime flow

### 3.1 Inbound conversational message

```text
Telegram webhook
  → existing opt-in FastAPI transport route
  → TelegramOwnerMessageGateway
  → existing shared EventContractRegistry / ContractAwarePublisher
  → existing EventOutbox
  → existing EventWorker + ConsumerInbox + Unit of Work
  → canonical AD-037 Conversation/Message intake
  → CEO / Group Orchestrator
```

The consumer must:

1. Accept only the registered `mobile.telegram.owner_message.accepted` schema/version.
2. Validate the envelope Business ID and resolve/revalidate the paired principal against current Foundation identity, assignment, authorization and exact scope. The consumer must not treat event payload fields alone as proof of current authorization.
3. Resolve or create the canonical conversation through AD-037; associate the inbound message with the canonical conversation and source event/correlation IDs.
4. Persist the inbound message and processing state in the canonical conversation domain using its transaction/idempotency contract.
5. Pass the message to the CEO orchestration service with the authorized conversation context.
6. Let CEO decide whether to answer, ask for clarification, continue discussion, or propose/submit a task through the central task service.
7. Rely on the existing consumer inbox/event identity for replay suppression; preserve retry/unknown behavior if the canonical conversation operation has an ambiguous outcome.

The Telegram adapter must not own conversation history, CEO prompts/context, task state or canonical notification records.

### 3.2 Task creation

```text
Owner message
  → canonical conversation
  → CEO intent/decision
  → (only if a task is warranted)
  → TaskCreationApplicationService.create_task(...)
  → canonical TaskRecord + execution contract + audit
  → conversation links to task ID
```

No task is created for every incoming message. No direct task-table write is allowed. Task assignment/dispatch remains separate from task creation.

### 3.3 CEO response and execution result

```text
CEO response / canonical task result
  → AD-037 canonical outbound ConversationMessage
  → canonical response/domain event
  → AD-007 / AD-011 notification routing and delivery policy
  → delivery worker
  → Telegram Bot API adapter (PR #1251)
  → delivery attempt/status evidence linked to the canonical message/notification
```

The canonical response/domain event and its schema must be owned/registered by the shared event/notification architecture. This document intentionally does not mint a second Telegram reply event or prescribe a new notification schema.

A Telegram send success means only that the provider accepted the send request. It must not be represented as proof that the Owner read, acknowledged, accepted or acted on the message. Preserve the canonical response even if Telegram delivery fails; delivery retry/dead-letter/unknown handling belongs to the shared delivery system.

## 4. Test contract — no Telegram token or live Bot required

The consumer and CEO integration tests should be service-level tests against the existing in-memory/SQLite reference event runtime. They must not require a Telegram Bot token, BotFather account, real webhook, network request or production database.

Required test cases:

| Test | Required assertion |
|---|---|
| Free-form text ingress | Existing gateway publishes exactly one `owner_message.accepted` event; no command fields or task are created |
| Contract validation | Unknown event version, missing required field, wrong type and unregistered event are rejected |
| Consumer happy path | Worker claims event and invokes the injected canonical AD-037 conversation intake with actor, Business scope, message ID and correlation |
| Canonical persistence | Conversation and inbound message are persisted by the canonical conversation service; event acknowledgement follows its successful transaction |
| Replay | Replaying the same source event does not create a second canonical message or task |
| Scope isolation | Wrong Business, mismatched Company/Group ancestry, revoked pairing or inactive assignment is denied without conversation disclosure |
| Conversation only | Question, greeting, clarification and ordinary discussion produce no TaskRecord |
| Task decision | A CEO decision that explicitly warrants a task calls TaskCreationApplicationService once; direct repository writes are absent |
| Task failure | Task creation denial/failure is returned to the conversation flow without bypassing the central task service |
| CEO response | Response is stored as a canonical outbound ConversationMessage and linked to the inbound conversation/correlation |
| Notification routing | The canonical response/notification is passed to the existing shared AD-007/AD-011 router; no duplicate Telegram-only notification is created |
| Delivery retry | Simulated Telegram adapter timeout/retry does not lose the canonical response or create duplicate conversation messages |
| No live Telegram | All provider calls are mocked/injected; no token, webhook or network dependency is present |

The existing PR #1248 gateway/HTTP tests and PR #1241 command-outbox test remain separate adapter tests. They do not prove the consumer-to-CEO path. A fake CEO port can prove handler delegation once the handler contract is implemented, but it must not be reported as proof that the real AD-037 conversation service is integrated.

## 5. Ownership and non-overlap

| Area | Canonical owner / current PR | This integration work must do |
|---|---|---|
| Telegram text/voice ingress and its event contract | Mobile adapter / PR #1248 | Reuse; do not modify its files without coordination |
| Existing command gateway and outbox delivery test | Mobile adapter / PR #1241 | Preserve as optional command path; do not duplicate its test |
| Telegram Bot API outbound wire client | Provider adapter / PR #1251 | Reuse only behind shared delivery policy |
| Telegram reconciliation/UI blueprint | PR #1246 | Treat as current integration map; do not fork its architecture |
| Event contracts, worker, inbox, UoW | AD-007 / shared platform | Reuse; no parallel event or consumer framework |
| Conversation/message store and CEO orchestration | AD-037 / shared implementation | Implement/confirm canonical service and its transaction/idempotency contract |
| Task creation/lifecycle | AD-009 / Tasks domain | Reuse TaskCreationApplicationService only |
| Notification routing/delivery policy | AD-007 / AD-011 | Confirm authoritative service and event contract; no parallel notification service |
| Telegram transport route registration | Shared API composition | Wire only after approved gateway/service composition; do not create a second FastAPI app |

No Telegram-owned file from PRs #1241, #1248, #1251 or #1246 is modified by this handoff. No shared event, task, notification, identity, W1 or API-composition source is modified.

## 6. What is ready to bind, and what is not

### Ready as existing contracts/primitives

- Existing command event `mobile.telegram.owner_command.accepted` for explicit supported commands only.
- PR #1248's v1 `mobile.telegram.owner_message.accepted` contract and secure ingress implementation, pending its review/merge and registration in the shared AD-007 composition.
- Existing EventEnvelope, EventContractRegistry, ContractAwarePublisher, outbox, EventWorker, consumer inbox and Unit of Work primitives.
- Existing TaskCreationApplicationService for CEO-authorized task creation.
- PR #1251's Telegram `sendMessage` provider adapter, pending its own review and use behind the shared delivery contract.

### Still required before claiming CEO end-to-end integration

1. Canonical AD-037 Conversation/Message application service, persistence and exact intake method/transaction/idempotency contract.
2. CEO orchestration entry point and the trusted context/scope handoff it requires.
3. Shared runtime composition that registers the existing PR #1248 contract and binds a consumer handler to the canonical AD-037 service.
4. Authoritative AD-007/AD-011 response/notification event and routing/delivery contract, including delivery-state semantics and retry/unknown handling.
5. A consumer-to-real-CEO integration test and a response-to-mocked-Telegram delivery test using the composed reference runtime.

These are specific implementation dependencies, not a requirement to wait for all W1 work to finish. Any W1 identity/audit/authorization behavior required by the concrete call path must still honor its existing gates; this workstream does not waive them.

## 7. Explicit non-claims

- No CEO consumer/handler is currently installed by PR #1248.
- No canonical conversation history/context service was found in the current source baseline.
- No generic notification creation/routing or external delivery receipt is established by the current internal incident inbox.
- PR #1251 is not a notification service and does not complete outbound CEO replies.
- No real Telegram token, Bot API call, deployment, provider activation, production integration or Owner operational acceptance is claimed.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2. This handoff changes neither phase status nor acceptance.

## 8. Next implementation slice

The next code increment should be a shared AD-037/AD-007 implementation, coordinated with the canonical service owners:

1. Confirm or implement the canonical Conversation/Message service and CEO entry point.
2. Register the already-defined PR #1248 event contract in the shared runtime composition.
3. Add the `EventHandler(UoW, EventEnvelope)` consumer for `mobile.telegram.owner_message.accepted`, delegating to AD-037 without creating tasks directly.
4. Use the existing TaskCreationApplicationService only when the CEO workflow explicitly determines a task is warranted.
5. Connect canonical CEO response messages to the existing AD-007/AD-011 routing contract and the PR #1251 transport adapter.
6. Run the no-token consumer, replay, scope-isolation and mocked-delivery tests listed above.

This is the shortest safe route to Telegram-as-CEO-conversation. It avoids a command-bot design, avoids parallel services and preserves the existing W0/W1 governance boundaries.
