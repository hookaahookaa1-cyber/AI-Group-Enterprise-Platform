# TIA DB2-L current-main reconciliation — 15 December 2026

**Parent:** Issue #1358 (TIA DB2-L); persistence rollout #1329  
**Baseline:** `main` at `0daadb4b05042c979bd232acef85f48298f3b791`  
**Disposition:** Current-main evidence reconciliation. No runtime activation, production cutover, new database migration, or W1 waiver.

## 1. Executive result

The 14 December reconciliation is superseded for the governed PostgreSQL task/Discovery path. The bounded PostgreSQL implementation now includes task claims, invocation fencing, Discovery Candidate writes, real Foundation workforce/capability integration tests, and deterministic lease-clock handling.

The accepted TIA business repositories have also been applied and verified on the explicitly approved `AI-Group-W1-Test` database. That migration plan intentionally excludes Agent/Runtime persistence while #1358 and the Foundation cross-store transaction/audit boundary remain open.

**Issue #1358 remains OPEN.** The successful business migration is not Agent/Runtime migration acceptance and does not establish production runtime composition.

## 2. Current PostgreSQL Agent/Runtime implementation evidence

| Increment | Merged result | Verified scope |
|---|---|---|
| PR #1487 | `d03facf6685c5075023aae81d6e1c477e0c697f7` | PostgreSQL task claims, live worker/attempt/fencing validation, capability reservation and release in one caller-owned transaction; exact connection required across task store, Foundation workforce and capability ports. |
| PR #1488 | `351ee45297701fa3f629031b25e0eb7e4db9c180` | PostgreSQL Discovery Candidate INTERNAL_WRITE adapter; exact connection required across task store, invocation ledger, TradeRequest repository and Discovery repository; task/policy/fence/invocation digest/request lifecycle revalidated before candidate insertion. |
| PR #1490 | `41e5620fe51081f3ae11f501735332ee5d18cf2f` | Standalone lease validation owns a short read transaction only when idle; caller-owned transaction participation remains intact; ToolBroker preflight no longer leaves an implicit transaction open. |
| PR #1491 | `55680c7870c045abe3a3fc0d714d7231e3b25f73` | Test-only integration using real PostgreSQL Foundation workforce repository/read port and Group capability repository with PostgreSQL task store and fenced invocation ledger on one connection. |
| PR #1521 | `ac9b49ae93ab10543b55b6c111dccb4d93c7badf` | Injectable timezone-aware task-store clock; runtime default remains real UTC. Deterministic fixtures use the same clock for task lease creation and fenced validation; lease expiry checks are not weakened. |

### Exact-head evidence

- PR #1487: PostgreSQL 17 conformance, TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1488: PostgreSQL 17 conformance **488 passed**; Discovery Provider Tests, TIA Operational Acceptance, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1490: PostgreSQL 17 conformance **490 passed**; TIA Agent Runtime, Final Enterprise Batch, Census and Project Activity Ledger succeeded.
- PR #1491: PostgreSQL 17 conformance **492 passed**; Final Enterprise Batch and Project Activity Ledger succeeded.
- PR #1521: PostgreSQL 17 conformance **492 passed**; TIA Agent Runtime, Final Enterprise Batch **1,055 passed**, W1 D05 AST Census and Project Activity Ledger succeeded.

These are exact-head CI/test results for bounded adapters and test compositions. They do not prove a production ToolRegistry/runtime composition or end-to-end Foundation audit/authorization acceptance.

## 3. W1-Test business migration execution

The ordered business migration plan was introduced by PR #1531 and explicitly excludes Agent/Runtime tables while #1358 and the Foundation cross-store boundary remain open.

The manual-only W1 workflow was added by PR #1532 and hardened by PRs #1533–#1536:
- exact target project ref `vbecvsoguniwydhselvt`;
- project-scoped direct/session-pooler endpoint validation;
- PostgreSQL 17 and `public` schema preflight;
- shared checksummed migration ledger and guarded repeat execution;
- psycopg autocommit before preflight reads, leaving component transaction ownership with the migration runner.

**Observed execution:** GitHub Actions run [#49590142340](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/49590142340) completed the `apply-business-migrations` job successfully on `AI-Group-W1-Test`. The job logs verified the ordered TIA business migration plan's 13 components, including the final business-security/RLS component. This is the business-schema execution record only.

PR #1537 merged as `0daadb4b05042c979bd232acef85f48298f3b791`, upgrading `actions/checkout` to v7 and `actions/setup-python` to v7. Exact-head workflow validation and Final Enterprise Batch Acceptance succeeded; the migration job was correctly skipped on the PR event. This removes the Node.js 20 deprecation warning without triggering another migration.

## 4. Remaining #1358 acceptance work

The following remain open and must not be inferred complete from the evidence above:

1. Complete the direct and indirect TIA Agent/Runtime persistence consumer census. Classify every store/callsite as PostgreSQL-ready, migrated, intentionally SQLite-bound/reference-only, or blocked by Foundation composition. Include connection identity, schema owner, transaction owner, commit/rollback behavior, audit event class, retry/idempotency and UNKNOWN outcome.
2. Review the exact transaction participants for Foundation identity/session, authorization, workforce/capability, approval, audit, task leases, tool/model invocation and usage/reconciliation state machines.
3. Prove the cross-store audit/outbox contract, including append-before-ack, stable event identity, idempotent read-back, commit acknowledgement loss, restart recovery and no-blind-replay. Do not assume two physical databases share atomicity.
4. Keep `src/tia/agents/runtime.py` as the SQLite reference composition until the complete Foundation transaction and W1 authorization/audit gate is accepted. Do not create a production PostgreSQL runtime composition as a substitute for that gate.
5. Only after the above are accepted, define any remaining bounded adapters/migrations and run the complete PostgreSQL 17 plus SQLite conformance matrix.

## 5. Unchanged gates and safety boundaries

- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN and blocks W2.
- TIA production integration / Issue #455 remains OPEN and gated.
- Issue #1358 remains OPEN; this document does not close its inventory, cross-store or runtime acceptance criteria.
- The `AI-Group-W1-Test` database is a non-production test target. No production Supabase project, Neon project, production schema, live runtime, paid provider, external data transfer, supplier outreach or deployment is authorized by these changes.
- The 13-component business migration does not include Agent/Runtime tables. No Agent/Runtime migration was run in Run #49590142340.

## 6. Next dependency-safe sequence

1. Refresh the full source-to-test direct/indirect SQLite consumer inventory against this exact main baseline.
2. Build a participant/connection/transaction/audit-event matrix for the remaining runtime stores, using existing Foundation and TIA contracts; do not create a second journal or generic CRUD abstraction for distinct state machines.
3. Close only evidence gaps that can be resolved without changing the W1 authority, audit, independent assurance or production-provider decisions.
4. Keep runtime migration and activation blocked until #521/W1 and the TIA #455 gate are accepted through their required governance process.
