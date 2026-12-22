# EC-08 — Foundation Audit Events Compatibility Migration Design

**Date:** 22 December 2026  
**Scope:** shared Foundation PostgreSQL audit system of record used by TIA and other Group producers  
**Status:** INTERNAL TECHNICAL DESIGN DIRECTION / FOUNDATION + ARCHITECTURE-SECURITY ACCEPTANCE REQUIRED / NO SCHEMA AUTHORIZATION  
**Related:** `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`; `D02_EC08_TIA_IMMUTABLE_ENVELOPE_PROJECTION_2026-12-22.md`; `W1_FOUNDATION_GROUP_WIDE_APPEND_ACK_CONTRACT_2026-12-10.md`; `src/group_foundation/postgres_audit_store.py`; `src/ai_group_platform/postgres_schema_migrations.py`.

## 1. Executive finding

The typed EC-08 envelope must be persisted in the existing authoritative Foundation `audit_events` system of record. A second Foundation audit journal is not acceptable.

A direct additive-column migration to the existing table is technically compatible with legacy row readers, but the current migration verification design introduces a non-obvious blocker:

- The existing `group_foundation.audit_events` migration v1 verifies an exact ten-column table (`COUNT(*)=10`).
- `PostgresSchemaMigrationRunner.apply()` re-verifies every already-applied migration on subsequent runs; `verify()` also verifies every migration in the supplied plan.
- Applied migration checksums are immutable and checked against the stored history.

Therefore, simply adding v2 columns to the table while continuing to run the old v1 migration plan will cause future verification to fail. Editing the old v1 migration query is not a safe fix because its checksum is already recorded in deployed/test databases.

## 2. Recommended compatibility strategy

Use a **new migration component identity** for the expanded shape of the same `audit_events` table, while preserving all existing legacy columns and methods.

Recommended component name: `group_foundation.audit_events.typed_contract`.

Its v1 migration should:

1. On a fresh database, create the existing legacy columns plus the typed-contract columns in the same `audit_events` table.
2. On an existing database, verify the ten-column legacy baseline and add only the new nullable typed-contract columns and indexes.
3. Leave the old `group_foundation.audit_events` migration history untouched and never rewrite its v1 checksum.
4. Update the Foundation PostgreSQL store constructor to use the new component identity for schema bootstrap/verification. It must not continue to invoke the old exact-ten-column verifier after the additive expansion.
5. Preserve all existing legacy repository methods and projections. The new typed append methods are additive and use the same table and connection.

This is one Foundation audit system of record, not a parallel event table. It requires a coordinated code transition: an old application binary that still invokes the legacy exact-ten-column migration verifier cannot be mixed with the expanded schema. There is no production rollout authorization in this design.

## 3. Proposed additive columns and constraints

Keep the current ten legacy columns unchanged. Add the following nullable columns for typed-envelope records:

| Column | Proposed type | Purpose |
|---|---|---|
| `source_system` | TEXT NULL | First half of the source-namespaced identity pair. |
| `source_event_id` | TEXT NULL | Durable source-transition identity, e.g. `tia.tool.invoke:v1:<intent_uuid>`. |
| `schema_version` | SMALLINT NULL | Version of the canonical immutable envelope. |
| `immutable_content` | BYTEA NULL | Exact UTF-8 canonical immutable envelope bytes; full equality source, not only a digest. |

Constraints/indexes:

- A CHECK requires all four typed columns to be either NULL (legacy row) or non-NULL (typed-contract row).
- A partial unique index on `(source_system, source_event_id)` where both are non-NULL enforces exact source identity uniqueness.
- Preserve the existing global unique index on legacy `event_id`.
- Preserve the existing legacy columns and their nullability/default semantics; do not backfill synthetic typed identity into historical rows.
- Typed rows must be append-only. Any immutability trigger/privilege enforcement must be reviewed against all existing Foundation writer roles before it is added; this design does not silently add a trigger that could break other producers.

The exact PostgreSQL types, index names, migration preconditions and trigger/privilege policy require Foundation/Architecture-Security acceptance and implementation-time catalog verification.

## 4. Mapping source identity to the legacy global event_id

The typed identity remains the authoritative pair `(source_system, source_event_id)`. The legacy `event_id` is globally unique and may be read by legacy consumers.

Recommended compatibility mapping:

`event_id = "fnd-audit:v1:" + hex(SHA256(domain_separator || length_prefixed(source_system) || length_prefixed(source_event_id)))`

- Use a fixed domain separator, UTF-8 encoding and unambiguous length-prefix framing; do not concatenate with an unescaped delimiter.
- The source identity pair is stored in its own columns and remains authoritative for typed lookup.
- The digest-derived `event_id` is a stable legacy compatibility key, not the source event ID and not a content-integrity proof.
- If the global `event_id` unique index reports a collision for a different source pair, fail as CONFLICT; never overwrite or silently remap the source event.
- Full immutable content remains stored and compared separately. A content digest may be an optimization only.

The exact framing version and digest implementation must have cross-language test vectors before implementation.

## 5. Legacy AuditEvent projection

For typed events, retain a documented projection into the legacy columns so existing `AuditEvent` readers continue to operate:

| Legacy column | Typed envelope projection |
|---|---|
| `event_id` | Stable compatibility ID derived from the source identity pair as in §4. |
| `actor_id` | Exact `actor_ref`; actor kind remains in the typed immutable envelope. |
| `action` | `producer_event_name` (fixed `tia.tool.invoke` for this source). |
| `resource_type` / `resource_id` | Exact typed resource fields. |
| `scope_key` | Exact opaque `scope_ref`; no inferred ancestry. |
| `outcome` | Exact source-native execution outcome, never append status. |
| `occurred_at` | Frozen source occurrence time. |
| `correlation_id` | Exact trusted source correlation, if supplied. |
| `reason` | No free-form metadata. Candidate is empty text for typed rows, but only after a consumer/read/export census proves that legacy readers tolerate it. |

Do not serialize the new envelope into `reason`. Do not change the meaning of legacy rows or backfill them into the new schema.

The complete canonical envelope is stored in `immutable_content`; it is the authoritative immutable equality value for typed records. Legacy projection fields are compatibility views, not a substitute for full envelope comparison.

## 6. Append, transaction and exact-read behavior

Implement `FoundationAuditAppendPort` on the same PostgreSQL store and connection:

- **Standalone append:** when the connection is idle, the adapter may own a short transaction. It inserts one base `audit_events` row with typed columns and returns COMMITTED only after the owning transaction commits and the exact identity/content is confirmed.
- **Caller-owned transaction:** the adapter must receive the exact caller transaction reference, join that connection, and return STAGED. It never commits or rolls back the caller's transaction. Only the outer owner resolves the receipt after transaction completion.
- **Duplicate same identity/content:** compare full `immutable_content`; return the accepted idempotent COMMITTED result only after exact identity/content confirmation.
- **Same identity/different content:** return CONFLICT; do not update the original row.
- **Lost commit acknowledgement / append-then-error:** return UNKNOWN until exact primary lookup of the same source identity establishes match, conflict or complete absence.
- **Exact read:** query the authoritative primary by `(source_system, source_event_id)`, compare the full stored canonical bytes, and return FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN.
- **Absence:** NOT_FOUND_COMPLETE is allowed only after a successful exact lookup against the authoritative primary with the unique index and accepted consistency semantics. Replica, cache, filtered list, timeout, unavailable DB or incomplete read remains UNKNOWN.

The typed store must not silently reinterpret an active psycopg transaction, commit an outer transaction, or use a stale replica for exact recovery.

## 7. Migration-runner implications

The new component identity is required because the existing v1 checksum/verification contract is immutable. The migration implementation must prove:

1. Existing DB with old migration v1 and ten-column `audit_events`: new typed component applies additive columns and verifies them.
2. Fresh DB with no audit table: new typed component creates the complete table shape and verifies it.
3. Repeated `apply()` and read-only `verify()` after migration succeed without invoking the old exact-ten-column verifier.
4. Existing legacy append, list and exact legacy lookup continue to pass unchanged against the expanded table.
5. Migration history remains contiguous within each component; no checksum rewrite, manual history edit or untracked DDL is used.
6. Concurrent bootstrap from independent connections is serialized by the existing migration runner.
7. A failed/ambiguous migration COMMIT is reconciled from migration history and catalog state before retry.

A new component name is a schema-version boundary, not a second audit store. It must be owned by the same Foundation store and same authoritative database.

## 8. Rejected alternatives

- **Add columns and keep running the old v1 migration plan:** rejected because its exact ten-column verification will fail on the next `apply()`/`verify()`.
- **Edit old v1 migration verification/checksum:** rejected because applied migration checksums are immutable and stored.
- **Create `foundation_audit_contract_events` as a second event table:** rejected as a parallel Foundation audit system of record.
- **Store canonical envelope JSON in `reason`:** rejected by D04 minimization and legacy field semantics.
- **Use only a digest instead of complete immutable content:** rejected because digest equality is not the contract's full-content equality proof.

## 9. Compatibility and acceptance conditions

Before implementation:
- D04 accepts the typed-vs-legacy projection, empty/absent reason behavior, source fields, bounds, canonicalization, access/export and lifecycle.
- D05 accepts actor kind, effect/policy reference, scope proof and witness boundaries for the eight EC-08 rows.
- Foundation + Architecture/Security accept the new migration component, same-table column additions, identity index, event_id compatibility mapping, exact primary read, transaction reference, immutability controls and restore/failover behavior.
- The complete legacy reader/writer/export inventory confirms the projection does not break existing consumers.
- AD-040 independent assurance remains separate; this internal design is not a certificate or reviewer sign-off.

## 10. Non-authorization

This document changes no code, schema, migration, API, permission, credential, retention, external delivery, provider behavior, deployment or production state. It does not authorize a schema migration, new Foundation component, adapter activation, TIA sink migration or phase/gate closure.

**Result:** the same-table additive migration remains viable, but only through a new migration-component identity that avoids mutating the immutable old v1 verifier. This is the preferred internal technical direction; cross-domain acceptance is still required before code.
