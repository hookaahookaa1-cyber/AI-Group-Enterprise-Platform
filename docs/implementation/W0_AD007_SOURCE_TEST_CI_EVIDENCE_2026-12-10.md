# W0 AD-007 — Unified Integration & Communication Architecture
## Bounded source, test and CI evidence

**Date:** 10 December 2026  
**Source baseline:** `main` at `102098cbea49d5de221d1b7fc96add448fb41506`  
**Evidence branch:** `docs/w0-ad001-ad003-evidence-reconciliation-20261209`  
**Architecture catalogue disposition:** Partial reference evidence. API, event, queue, outbox/inbox and adapter contracts exist; provider receipts, complete event bridge and operational delivery remain W1/W2/W6.

## 1. Shared event integration boundary

| Source | Current-main blob SHA | Bounded responsibility |
|---|---|---|
| `src/ai_group_platform/contracts.py` | `4f60caa8bfaa5f7ea32cecb5af56e90efdd2e683` | Versioned event contract registry and payload validation. |
| `src/ai_group_platform/ports.py` | `09dbc65a7c325331221e753f4406ab6042b573b4` | Provider-neutral event outbox port boundary. |
| `src/ai_group_platform/publisher.py` | `e01d60b8307e60c6b220058c4556fc023a888254` | Contract-aware publication facade validates before persistence. |
| `src/ai_group_platform/events.py` | `8e97daa82f8b77ff200586ca84570a22493bbe27` | SQLite reference outbox, idempotency, lease/retry and dead-letter behavior. |
| `src/ai_group_platform/inbox.py` | `906763782d152d5843aa034449346a3cf5be89e9` | Transactional consumer inbox; deduplicates delivery in the same transaction as repository writes. |

## 2. Telegram interaction adapter slice

| Source | Current-main blob SHA | Bounded responsibility |
|---|---|---|
| `src/group_operating_systems/mobile/contracts.py` | `004e3773c24433e483bea46cc20e3c3c53ebe7d5` | Transport-neutral mobile command contract. |
| `src/group_operating_systems/mobile/telegram_adapter.py` | `73389e95e517801edf4acc787cd4d441ba349213` | Telegram update/message normalization adapter. |
| `src/group_operating_systems/mobile/telegram_gateway.py` | `a730b5d9b4f7eba90ea8870c66a7b1f3a21dd2c9` | Secure, provider-neutral Owner command ingress; consumes already-decoded updates and enforces pairing, authorization, idempotency and outbox publication. No network calls or bot credentials. |
| `src/group_operating_systems/mobile/telegram_owner_messages.py` | `124a1f7822d41a2874fe12698afd55e6d0067576` | Stages transport content and publishes a versioned, scoped event; does not interpret requests, create tasks, execute tools or contact Telegram. |
| `src/ai_group_api/telegram_webhook.py` | `dd5b2c0cf52828ec77b268ee46b96566197e1915` | Opt-in FastAPI webhook route; a fully composed gateway must be injected/registered before the route becomes reachable. |

The repository's own D01/D02 capability notes characterize the Telegram/mobile components as reference contracts/gateway only: no live bot token, webhook, production pairing/downloader or deployed Owner UI is evidenced. Telegram is a transport/interaction adapter, not a system of record.

## 3. Test mapping and exact-head CI qualification

Test source blobs below were fetched from the stated main baseline. Method counts are source inventory counts, not separate pass counts.

| Test module | Current-main blob SHA | Test methods | Exact PR #1265 head CI status |
|---|---|---:|---|
| `tests/test_platform_events.py` | `1179205dc6db73ea75131715114026f2b1051d38` | 18 | Included in the one-shot enterprise acceptance runner; exact-head run #3035 succeeded. |
| `tests/test_platform_inbox.py` | `6d7a3f212312f51a8ce5336927f106c1d86ce55a` | 13 | Explicitly invoked in grouped platform/incident regression step; exact-head run #3035 succeeded. |
| `tests/test_platform_outbox_crash_recovery.py` | `559072175e967058907d81170b38e1f7abe65db6` | 10 | Explicitly invoked in grouped platform/incident regression step; exact-head run #3035 succeeded. |
| `tests/test_platform_event_ports.py` | `70b3dd4574210257bef7fd1697689849cc708f80` | 3 | **Not included in the exact-head run #3035 executed-module list; excluded from the pass claim.** |
| `tests/test_group_mobile_telegram_gateway.py` | `a5827a8446de2a5e3586b6c3b67cd618ab27bc77` | 13 | Dedicated workflow exists; not invoked by the documentation-only PR #1265 exact-head run. |
| `tests/test_group_mobile_telegram_owner_messages.py` | `e73946ea4c9d99b5911f26911099cc0722a0ec3d` | 11 | Dedicated workflow exists; not invoked by the documentation-only PR #1265 exact-head run. |
| `tests/test_telegram_webhook_route.py` | `fae1823515c9c7b9a1e48504e6cfcba85cf72d4b` | 9 | Dedicated workflow exists; not invoked by the documentation-only PR #1265 exact-head run. |
| `tests/test_group_mobile_dashboard.py` | `fe17c20e9731236bafca9577c10ce3d8eafc94a0` | 2 | Source/test inventory only; no exact-head execution claim. |

Dedicated workflow definitions:
- `.github/workflows/group-mobile-telegram-gateway-tests.yml` — blob `c33c54ff992804ba79b444e360bdbb448a762861`; runs `tests.test_group_mobile_telegram_gateway`.
- `.github/workflows/telegram-owner-message-intake-tests.yml` — blob `3fbc0e4391029b35feb03ef6b740abd91de57b87`; runs `tests.test_group_mobile_telegram_owner_messages` and `tests.test_telegram_webhook_route`.

These workflows are evidence of configured test entrypoints, not proof that they ran on the current documentation-only PR head. The exact PR #1265 Final Enterprise Batch run #3035 (`49bae5404c24399a2427207c2cbd9b2cbdfc2d05`) completed successfully for the D01–D09/shared enterprise suite, 1,017 passed, 0 failures, 0 errors, 0 skipped. It does not replace the separate Telegram adapter workflow runs.

## 4. Remaining gaps and disposition

- **Provider receipts:** a local outbox acknowledgement is not a provider delivery receipt or proof that a remote recipient received/read a message.
- **Complete event bridge:** the full producer/consumer census, source/action/actor/scope mapping and durable Foundation acknowledgement are not complete; these remain W1/W2 work.
- **Operational delivery:** no live Telegram Bot API, token, webhook registration, production network, external notification delivery, retries against a real provider or operational monitoring is activated.
- **Canonical records:** Telegram conversations/messages remain transport content; they must link to canonical internal task/approval/decision/record domains and do not become shadow systems of record.
- **External communication controls:** outbound RFQs, offers, supplier/customer communications and other external side effects remain separately approval-gated; this reference ingress does not authorize outbound communication.

**Disposition:** AD-007 remains PARTIALLY IMPLEMENTED — shared event/outbox/inbox and Telegram adapter reference components exist. Provider delivery receipts, complete event bridge, all producer/consumer conformance, external integration and operational delivery remain OPEN across W1/W2/W6. No credentials, provider, webhook, permissions, external communication, runtime, schema or production behavior changed.

W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted.
