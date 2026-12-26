# W1 D05 AST census delta — EC-09 source-row mapping

**Date:** 2026-12-12  
**Authority:** Owner instruction in the TIA project conversation authorizing temporary department-function decision-surrogate operation, read with DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01.  
**Capacity:** temporary D05 functional surrogate for exact source-row mapping only; this is an internal decision, not independent assurance.  
**Evidence:** PR #1416 merged as `f650f8cbaf33b77e38939e578681c84de1cbbf02`; exact-head AST Census run `49023289248`, head `e9d153c95682af348c9d736fcd935950a277321e`; artifact `16637424086`.

## 1. Census result and count reconciliation

The repository-wide AST workflow scanned **411 Python files** under `src/`, reported **0 parse errors**, and found:

| Measure | Count |
|---|---:|
| Direct Foundation `AuditEvent` constructor expressions | 82 |
| Constructor-containing callables | 66 |
| Same-class/same-module caller candidates | 92 |
| Direct non-Foundation `*AuditEvent` constructor expressions | 1 |
| Audit-like method-call candidates | 560 |
| Audit/witness type declarations | 61 |
| Audit-like port declarations | 24 |

Three constructor expressions are read-model reconstruction, not producers, and are excluded from the producer schedule:

- `src/group_foundation/sqlite_repository.py:673` — `SQLiteRegistryRepository._load_records`.
- `src/group_foundation/sqlite_repository.py:1202` — `SQLiteRegistryRepository.list_audit_events`.
- `src/group_foundation/postgres_audit_store.py:169` — `PostgreSQLFoundationAuditStore.list_audit_events`.

This leaves **79 producer callsites**: the existing 77-row D05 schedule plus the two additional EC-09 callsites below. The 82 AST count must not be described as 82 producers. The 92 caller links and 560 audit-like calls are static candidates, not proven runtime bindings. The 24 port declarations are a separate inventory, not a D05 policy disposition.

## 2. Bounded D05 disposition

**D05-W1-ROW-002 — APPROVE-WITH-CONDITIONS, source-row mapping only.**

The two additional producer callsites are mapped to the existing D05-W1-EC09-001 event-class decision. No new event class, action value, resource family, permission, witness service or production capability is approved.

### FND-078 — provider usage v2 Foundation event builder

- **Source:** `src/tia/agents/reconciliation_outbox.py:220`, `ReconciliationOutboxRelay._provider_usage_event`.
- **Event identity:** `tia-provider-usage-outbox:{entry['event_id']}`.
- **Actor:** `entry["actor_id"]`.
- **Action:** finite `usage_actions` map only: `tia.provider_usage.settled`, `tia.provider_usage.reservation_recorded`, `tia.provider_usage.released_before_invocation`.
- **Resource/scope/outcome:** `tia_provider_usage`; reservation ID; exact `business:{entry['business_id']}`; source `entry["outcome"]`.
- **D05 disposition:** **WITNESS_REQUIRED** for `settled`; **FOUNDATION_ONLY** for `reservation_recorded` and `released_before_invocation`; **UNKNOWN** for every other value.
- **Reason boundary:** v2 JSON contains schema/version, source event ID, task/provider/service/tool/attempt references, payload digest, receipt-evidence digest, actual units/cost and currency. The exact bounded provider-usage v2 reason is covered by D04-W1-A9-003; this does not approve the separate PostgreSQL model-usage reason in FND-079.
- **Existing cross-domain decisions:** D04-W1-A9-003, D02-W1-EC09-002, D05-W1-EC09-002, D01-W1-EC09-002 and ARCHSEC-W1-EC09-002 are each ACCEPT-WITH-BOUNDS for the provider-usage v2 relay only. They do not close the A9 provider-failure descriptor/independent terminal UNKNOWN attempt or global D02 R1/R2/R3/R5.

This is the v2 builder used by the append-or-confirm path; the legacy builder remains a compatibility reconstruction and is not counted as a third producer row.

### FND-079 — PostgreSQL model-usage relay

- **Source:** `src/tia/agents/postgres_model_usage_audit.py:171`, `PostgreSQLModelUsageAuditOutboxRelay.relay_one`.
- **Event identity:** `item.outbox_id`.
- **Actor:** frozen `actor_id` resolved from the exact workload role/scope or worker/task-attempt binding.
- **Action/outcome:** exact runtime pairs only: `reservation_created` → `tia.model_usage.reservation_created` / `RESERVED`; `released_before_invocation` → `tia.model_usage.released_before_invocation` / `RELEASED`; `invocation_counted` → `tia.model_usage.invocation_counted` / `COUNTED`; `invocation_outcome_uncertain` → `tia.model_usage.invocation_outcome_uncertain` / `OUTCOME_UNCERTAIN`. Unmapped event types and mismatched lifecycle outcomes fail closed before actor resolution or Foundation append.
- **Resource/scope/outcome:** `tia_model_usage`; reservation ID; exact `business:{item.business_id}`; source `item.lifecycle_status`.
- **D05 disposition:** **WITNESS_REQUIRED** for `invocation_counted` and `invocation_outcome_uncertain`; **FOUNDATION_ONLY** for `reservation_created` and `released_before_invocation`; **UNKNOWN** for every other value. The typed Foundation-only relay handles only the two FOUNDATION_ONLY outcomes; the WITNESS_REQUIRED outcomes remain pending until an EC-10 witness path is implemented and accepted.
- **Reason boundary:** explicit allowlist of provider/model/target/contract/task/reservation/idempotency/actor-role/worker/task-attempt/lifecycle/failure references. The source-specific reason representation is now covered by D04-W1-EC09-003 (canonical JSON and existing-field allowlist only). D02 source identity/preimage/typed acknowledgement/read-back/recovery, D01 UNKNOWN/conflict/quarantine, and Architecture/Security source review remain required. D05 mapping and D04 reason approval do not prove append/confirmation/acknowledgement behavior.

## 3. Conditions that remain open

This decision adds only the two source-row mappings to existing EC-09 policy. It does not establish:

1. **D02:** global R1/R2/R3/R5 (stable identity/preimage, exact actor/scope, transaction-owner proof and restart recovery), typed append/read-back completeness and PostgreSQL production conformance remain open. FND-078 has the bounded D02-W1-EC09-002 provider-usage relay decision; FND-079 still needs source-specific D02 review and acknowledgement proof.
2. **D04:** FND-078 provider-usage v2 reason is covered by D04-W1-A9-003. FND-079 PostgreSQL model-usage reason fields/digests/bounds still need a source-specific D04 decision; global provider identifier lifecycle and records/retention/export questions remain open.
3. **D01:** FND-078 provider-usage ambiguity/pending/no-blind-replay behavior is covered by D01-W1-EC09-002. General Foundation CONFLICT/UNKNOWN quarantine and recovery, and FND-079 PostgreSQL relay exception handling, remain open.
4. **Architecture/Security and assurance:** FND-078 has ARCHSEC-W1-EC09-002 bounded review. FND-079 has an internal source-level challenge in ARCHSEC-W1-EC09-003; it is not independent certification and leaves the listed D02/D01 technical conditions open. Under DEC-GROUP-003, an external AD-040 reviewer/report is not an internal delivery prerequisite; Owner-led verification and formal W1 acceptance remain required. Technical independent witness/recovery failure domains remain open.
5. **D05:** reconciliation of any remaining UNKNOWN/NOT_PROVABLE rows and separate non-Foundation sources/ports, including Group Tool and SecretAccessAuditEvent. Static AST presence does not prove runtime reachability or production composition.

WITNESS_REQUIRED is a policy requirement, not evidence that a witness/anchor is live. FOUNDATION_ONLY is not production acceptance. The one direct non-Foundation `*AuditEvent` constructor and 24 audit-like port declarations remain separate from the Foundation producer schedule.

## 4. Phase and non-authorization

The 79-row producer mapping is now the bounded D05 source-row inventory for the scanned `src/` tree. It does **not** close D05 implementation coverage, D02, D01, D04, Architecture/Security cross-class coverage, W0 or W1. AD-040 external reviewer appointment is not an internal gate under DEC-GROUP-003. W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.

No producer migration, production witness/anchor activation, provider selection, paid use, spending, credentials, external outreach, dispatch, schema/API/permission expansion, deployment or phase transition is authorized or claimed.


### FND-079 typed relay boundary amendment — 2026-12-26

The runtime-composed typed relay is in src/tia/agents/postgres_model_usage_typed_audit.py. It handles only reservation_created and released_before_invocation, which D05-W1-EC09-001 classifies FOUNDATION_ONLY. The exact D05 WITNESS_REQUIRED outcomes invocation_counted and invocation_outcome_uncertain remain PENDING, are exposed through a read-only witness-required inventory and are not acknowledged by this Foundation-only relay. A future EC-10 witness adapter/commit-history proof is a separate requirement. The legacy filtered-list relay in postgres_model_usage_audit.py is retained only as a compatibility reference for existing tests and is not runtime-wired.


### SQLite reference relay enforcement — 2026-12-26

`SQLiteModelUsageAuditOutboxRelay` in `src/tia/agents/model_usage_audit.py` now applies the same D05 action boundary: its ordinary pending batch includes only reservation_created/released_before_invocation; invocation_counted/invocation_outcome_uncertain remain PENDING and are exposed through a minimal read-only witness_required inventory. Direct relay attempts for WITNESS_REQUIRED actions fail before actor resolution or Foundation append. This SQLite adapter remains a reference/local runtime path using the legacy Foundation list/append interface; it is not a substitute for the typed PostgreSQL FND-079 adapter or an EC-10 witness implementation.
