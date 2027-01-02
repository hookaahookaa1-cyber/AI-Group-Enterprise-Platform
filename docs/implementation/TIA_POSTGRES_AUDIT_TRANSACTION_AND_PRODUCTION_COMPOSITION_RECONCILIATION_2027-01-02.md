# TIA PostgreSQL Audit Transaction and Production Composition — 2 January 2027

## Purpose

Record the current-main source findings after the Evidence/D03 project-link audit. This is a bounded technical reconciliation, not a production deployment assertion or a change to W0/W1, DB2-L or TIA Production gates.

## Confirmed source findings

1. **The generic PostgreSQL UoW reference is not the Foundation transaction reference.** `PostgresRepositoryUnitOfWorkFactory.transaction()` creates `postgres-uow:<uuid>`. `PostgreSQLFoundationAuditStore.current_transaction_ref()` derives and validates a connection/XID-bound `pg-uow:<connection-id>:<xid>`. The generic reference must not be passed to the Foundation audit participant as if it proved participation in the same transaction.
2. **Exact shared connection composition is necessary but insufficient.** `build_postgres_tia_composition` composes the inspected TIA repositories with the supplied Foundation repository on the exact caller-owned connection. That proves a source-level composition invariant when this factory is used; it does not bridge the transaction-reference formats, prove every caller uses this factory, or establish deployed production reachability.
3. **Legacy TIA application audit remains distinct from typed Foundation acknowledgement.** `TIAApplication._audit` calls the legacy `append_audit` interface. It does not itself expose the typed append receipt, stable source event identity, exact primary read-back, or UNKNOWN reconciliation required to claim the stronger typed delivery contract.
4. **The Intake mapping relay is deliberately cross-store.** Its source-owned outbox is committed with the immutable mapping revision on the TIA connection; the relay requires a separate Foundation connection, performs typed append and exact read-back, and has no hidden scheduler. This is not cross-store atomicity. Missing D05 reader/configuration leaves source intent PENDING; ambiguous append/read-back remains UNKNOWN; conflict/rejection is held or quarantined.
5. **D05 approval-with-conditions is not a catalogue activation or grant.** The delegated decision record approves the exact mapping permission/event and the non-production implementation scope with conditions. It explicitly does not create a Foundation catalogue record, activate the permission, grant a role/principal, authorize production writes or activate a relay. The relay's authoritative runtime disposition reader and operational scheduling remain separate dependencies.
6. **The production composition caller remains unidentified in the inspected repository.** The PostgreSQL HTTP composition factory is reusable and caller-managed; its documentation/source contract says it does not apply migrations, own connection lifecycle, start workers or activate providers. Bounded repository searches have not established a non-test production deployment invocation. This means deployed API reachability and actual DB role/connection lifecycle remain UNKNOWN, not proven absent.
7. **The Intake Signal repository adapters are not an exposed workflow.** Bounded current-main search found no non-test caller for `PostgreSQLIntakeSignalRepository.create` or `save_transition`, and no TIAApplication create/transition facade. Do not infer a live Intake Signal lifecycle from repository methods alone.
8. **Legacy mapping relation disposition remains conservative.** `tia_intake_payload_field_mappings` remains in the RLS inventory, but no active non-test reader/writer was found beyond migration/initialization references. The legacy write method rejects unauthenticated use; the canonical path is immutable mapping-set revisions and verified loading. No table drop or lifecycle API is proposed.

## Decision and implementation boundary

- Do not invent a transaction-reference bridge or widen the generic staged-append capability. A future bridge must be explicitly owned by the transaction owner, bound to the exact live connection/XID, and resolve STAGED receipts only after the outer owner reports its final outcome.
- Keep the existing Intake source-outbox/post-commit-relay design for this cross-store producer; do not hold the TIA transaction open across Foundation I/O.
- Do not migrate all legacy `TIAApplication._audit` call sites to typed append by a broad mechanical change. Each producer needs exact D05 action/resource, actor/scope, stable identity, transaction, receipt/read-back, retry and D01 UNKNOWN mapping.
- Do not activate the Intake relay until the exact D05 catalogue/read authority, permission lifecycle, operational scheduler/identity, append/read-back composition and required governance gates are evidenced.
- Do not infer production deployment, database role, migrations applied, worker scheduling or provider activation from test composition or source-level factories.

## Next integrated work

1. Complete a per-operation TIA producer matrix: legacy helper action, source mutation/read ordering, exact transaction owner, physical repository connection, actor/scope provenance, D05 disposition, typed receipt/read-back status, and failure/UNKNOWN behavior.
2. Trace the deployment entrypoint and runtime configuration from deployment artifacts when available; until then retain UNKNOWN for production invocation, database role and connection lifecycle.
3. Resolve the transaction-reference owner contract as a narrowly scoped D02/Foundation design before any typed append is allowed to join a TIA caller-owned PostgreSQL transaction.
4. Continue the Intake relay only within its already accepted non-production boundary; keep production activation and worker scheduling gated.

## Evidence references

- PR #2375 merged: exact EvidenceItem parent Scope validation before insert.
- PR #2376 merged: Evidence/D03 project-link boundaries, legacy Intake relation census and next production-composition/worker-trust audit.
- `src/ai_group_platform/unit_of_work.py`: PostgreSQL UoW identity and final outcome owner.
- `src/tia/postgres_runtime.py`: caller-managed PostgreSQL TIA composition and connection constraints.
- `src/tia/agents/postgres_intake_mapping_audit.py`: distinct source-outbox/typed Foundation relay boundary.
- `docs/implementation/TIA_INTAKE_MAPPING_DELEGATED_AUTHORITY_DECISIONS_2026-12-26.md`: exact delegated non-production scope and remaining activation exclusions.

No schema, migration, API, permission, RLS, role/grant, credential, provider, worker schedule, deployment or production behavior is changed by this record.
