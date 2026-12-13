# W1 EC-02 permission identifier and audit minimization implementation reconciliation

**Date:** 2026-12-13  
**PR:** #1427 — merged to main as `e903f2af1c4bd67b1a1a1e3ba2bc2cbb3755f883`  
**Exact tested head:** `017b44a3f692cf01c945417312149b78b0fd421c`  
**Decisions:** D04-W1-EC02-002; D02-W1-EC02-001; ARCHSEC-W1-EC02-001.

## 1. Delivered

- Added one shared validator in `src/group_foundation/permission_ids.py`.
- Exact grammar: case-preserving ASCII alphanumeric segments; hyphen and underscore allowed within segments; dot and colon separate non-empty segments; 128 UTF-8-byte maximum; no Unicode, whitespace, normalization or truncation.
- Preserved the existing provider approval action `provider_usage:AI-01:classification`. The provider-usage action builder validates provider/service values as individual segments before composing the action, preventing ambiguous separator collisions.
- Enforced validation before `AccessController.require` and `ScopedAccessMixin.require_scope` authorization audit construction.
- Enforced the same validation on permission-catalogue create/transition, role-permission mapping, individual/scoped grants, and InMemory/SQLite repository write boundaries.
- Invalid input returns a fixed `InvalidRecordError`; no authorization AuditEvent is constructed or appended.
- Replaced FND-005–011 authorization event IDs that interpolated actor, permission or Business identifiers with opaque UUID-based references. The exact validated permission remains in the action field.

## 2. Exact-head validation

At `017b44a3f692cf01c945417312149b78b0fd421c`, all checks passed:
- Foundation Audit Contract — `49045542125`.
- Final Enterprise Batch — `49045542115`.
- D05 AST Census — `49045542150`.
- PostgreSQL Persistence Conformance — `49045542157`.
- Append Event — `49045542153` and `49045535998`.

The enterprise batch initially exposed a compatibility case: the existing `provider_usage:AI-01:classification` action contains uppercase and hyphenated provider identifiers. The accepted grammar was corrected to preserve this exact form, and positive/negative compatibility tests were added before the final all-green head.

## 3. Deliberate exclusions

- No permission catalogue SQL migration or DDL constraint was added. The existing exact-baseline migration/preflight remains unchanged; no authoritative production catalogue inventory was available for a safe data migration.
- The nine fixture permissions remain test fixtures, not a production inventory.
- This is syntactic validation, not permission approval, activation, grant, role assignment or owner-reserved classification.
- Opaque UUID event IDs are per constructed authorization event only. They do not establish durable retry identity across separate requests/restarts, typed append acknowledgement, read-back completeness, transaction recovery or independent witness durability.
- Dynamic caller completeness, exact active catalogue membership and concrete runtime composition remain unproven.

## 4. Remaining phase gaps

FND-003–011 and FND-028–029 remain D05 UNKNOWN / NOT_PROVABLE until exact callers, caller-to-composition binding, active catalogue membership, actor/scope provenance and runtime reachability are demonstrated. Global D02 R1/R2/R3/R5 and remaining D05 UNKNOWN/non-Foundation producer rows remain open.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. No production permission inventory, production activation, provider/paid usage, external outreach, deployment or phase acceptance is granted.
