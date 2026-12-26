# TIA PostgreSQL Worker Runtime Composition — 21 December 2026

## Purpose

Provide the missing PostgreSQL composition seam for the TIA task worker without prematurely composing the ToolBroker path or claiming production readiness.

## Composition boundary

`build_postgres_tia_agent_runtime` accepts caller-created PostgreSQL participants and composes:

- `PostgreSQLAgentTaskStore`
- `PostgreSQLFoundationWorkforcePort`
- `PostgreSQLAgentCapabilityRepository`
- `PostgreSQLModelInvocationLedger`
- `PostgreSQLModelUsageGuard`
- Existing Foundation workload authorization and credential-provider ports
- Existing routed model executor
- `TIAAgentTaskWorker`

The composition configures mandatory governed workforce candidate resolution. The Foundation workforce port verifies exact Group/Company/Business assignment and the capability repository remains Group-scoped, consistent with the existing workforce contract.

## Atomicity and ownership

All persistence participants must share the exact same caller-owned psycopg connection. The routed executor must share the exact model invocation ledger and model usage guard supplied to the composition. This is an identity check on the Python connection object, not an assertion of global atomicity across separate Foundation sessions, provider effects or audit delivery.

The factory does not create connections, run migrations, commit caller transactions, start a process, or close caller-owned resources. Capability repository migrations remain owned by the established migration runner and must be applied/verified before composition.

## Explicit exclusions

- No ToolBroker, tool registry, adapters, secret gateway, or ToolAuditSink.
- No Foundation typed ToolBroker audit adapter or parallel audit table.
- No live provider account, credentials, paid tier, external transfer, external correspondence or side-effecting action.
- Model-usage outbox delivery is opt-in. When a separate Foundation typed audit store is injected on a distinct authoritative connection, the typed FND-079 `PostgreSQLModelUsageAuditOutboxRelay` from `postgres_model_usage_typed_audit.py` is composed. Without that port, the outbox remains durable/pending. Typed append receipt, exact primary read-back, frozen actor, source ACK recovery and D01 quarantine behavior are covered in `tests/test_tia_postgres_model_usage_typed_audit.py` for reservation_created/released_before_invocation only. invocation_counted/invocation_outcome_uncertain remain pending under D05 WITNESS_REQUIRED and are exposed through the read-only witness_required inventory. No hidden relay worker or scheduler is started.
- No worker loop, deployment, activation or production release.

EC-08 cross-domain acceptance remains a hard gate for the ToolBroker path. This worker-only composition does not resolve D01 UNKNOWN operations, D04 field/provenance policy, D05 actor/effect/witness conditions, or Foundation/Architecture-Security acceptance.

## Fail-closed behavior

The composition rejects missing/wrong PostgreSQL participant types, split source connection objects, a Foundation audit repository that reuses the source connection, split executor/ledger/guard instances, incomplete Foundation workforce ports, missing Foundation authorization/credential ports, and invalid alternate-claim flags. Credentials are not requested at composition time; authorization remains per-task in the existing worker/authorizer flow.

## Validation

Focused tests cover successful dependency wiring without SQL or credential access, opt-in relay construction only with a separate Foundation connection, rejection of a Foundation audit repository on the source connection, rejection of split model-ledger connections, and rejection of a split Foundation workforce connection. These tests establish composition boundaries only; PostgreSQL behavioral integration, failure/recovery conformance, audit-outbox delivery, operational acceptance and production readiness remain separate gates.


## Companion ToolBroker typed-audit composition — 22 December 2026

This worker-runtime composition remains intentionally separate and does not itself include ToolBroker. However, the statement above that no typed ToolBroker path exists is superseded by the separate merged builder `build_postgres_tia_tool_broker` in `src/tia/agents/postgres_tool_broker.py` (PR #1953). That companion builder composes the PostgreSQL invocation ledger, source audit outbox, typed Foundation relay, optional TIA witness coordinator and ToolBroker over one exact caller-owned connection; PR #1958 exercises its start/completion journey against the real Foundation PostgreSQL audit-store adapter in disposable schemas.

The separation is intentional: the companion builder is not automatically wired into `build_postgres_tia_agent_runtime` or a production worker factory. It does not resolve #521 workload identity, full #1358 transaction ownership/consumer inventory, independent production witness custody, cross-domain acceptance or #455 operational controls. The full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
