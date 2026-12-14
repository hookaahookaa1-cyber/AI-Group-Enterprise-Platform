# W1 D02 EC-08 — TIA Audit Integration Test Execution Plan

**Document ID:** D02-W1-EC08-TIA-AUDIT-TEST-PLAN-001  
**Date:** 2026-12-14  
**Status:** TEST PLAN / DEPENDENCY-GATED — NOT ACCEPTED  
**Companion:** `W1_D02_EC08_TOOLBROKER_SEMANTIC_TRANSITION_CONTRACT_PROPOSAL_2026-12-14.md`  
**Issue:** #1358; W1 gate #521; TIA production integration #455

> This plan converts observed implementation gaps into an ordered verification backlog. It does not approve a schema, event-ID algorithm, digest preimage, immutable event envelope, transaction owner, role-only actor policy, runtime migration, or production activation. Tests that require unresolved D02/D04/D05/Foundation decisions must remain specification tests or blocked acceptance cases until those decisions are recorded by their owners.

## 1. Objective and test boundary

Verify that TIA ToolBroker semantic transitions can be represented by the Foundation-owned audit authority without confusing tool execution outcomes with append outcomes, duplicating audit journals, weakening replay/fencing controls, or exposing payloads/secrets.

The target integration under eventual approved design is:

`ToolBroker → TIA audit adapter → Foundation typed append / exact lookup → authoritative audit store`

This plan does not assume the current `FoundationRegistryToolAuditSink` is suitable for that target. Current implementation facts:
- `src/tia/agents/audit_sink.py` requires legacy `append_audit`, creates `tia-audit:{uuid4()}` for every call, returns no typed receipt, and offers no exact lookup through its interface.
- `tests/test_tia_foundation_audit_sink.py` now covers normal payload-free mapping, attempt metadata, SQLite persistence across reopen, blank/non-string required and optional metadata rejection, and invalid Group/Company/Business scope identifier rejection before append (PRs #1502–#1504). It still does not test retry identity or append ambiguity.
- `tests/test_foundation_postgres_audit_store.py` covers typed Foundation store receipts, exact lookup, duplicate/conflict, caller-owned transaction refusal and UoW commit/rollback. Its tests are guarded by `TIA_POSTGRES_DSN` and psycopg; test presence is not proof that a particular CI run exercised them.
- ToolBroker fake-sink tests cover execution sequencing and some append failure behavior, but do not prove the TIA sink ↔ PostgreSQL Foundation path.

## 2. Dependency gates before implementation-grade tests

| Gate | Required owner evidence | Permitted test work before closure |
|---|---|---|
| D02 EC-08 semantic contract | Selected transition rows; event vs state-update classification; immutable envelope/version; stable identity and retry/recovery rules; transaction-owner binding; exact lookup semantics | Characterization tests of current behavior; pure contract/spec tests clearly labelled provisional |
| D04 record minimization | Final field set, conditional fields, identifier bounds/grammars, prohibited fields and canonical source semantics | Sentinel tests against current payload-free boundary; no final schema assertions |
| D05 + Architecture/Security | Actor kind/provenance, role-only treatment, effect-class witness requirements, exact scope evidence and authorization ancestry | Existing worker/role characterization; no assertion that role-only closes attribution |
| Foundation acceptance | Typed append result, exact authoritative lookup, complete history/witness semantics, outer-UoW receipt semantics and fault recovery | Store-level Foundation tests already present; new TIA integration remains blocked until adapter contract is accepted |
| W1 / #521 and TIA / #455 | Explicit gate decision by accountable owners | No runtime migration, activation or production acceptance |

A passing test cannot substitute for an unresolved owner decision.

## 3. Ordered verification work packages

### WP-A — Preserve current behavior and prevent regression (can proceed now)

| Test ID | Current source coverage | Additional work / required assertion | Dependency |
|---|---|---|---|
| A01 — start append failure | Covered by `test_start_audit_lost_ack_retains_claim_and_blocks_same_identity_replay` and `test_start_audit_definite_rejection_also_retains_claim_without_typed_ack_contract` | Retain claim; do not enter adapter; no blind replay. Existing tests use the current untyped sink contract. | Current behavior characterization |
| A02 — terminal append failure after effect | Covered by `test_final_audit_failure_after_tool_execution_requires_reconciliation` | Execution remains completed; reconciliation required; no second adapter call. Existing fake sink is not Foundation durability proof. | Current behavior characterization |
| A03 — ambiguous execution outcome | Covered by `test_adapter_timeout_is_recorded_as_unknown_side_effect_outcome`, `test_mark_unknown_requires_exact_single_transition_and_confirms_same_unknown_row`, and related lost-ack/conflicting-terminal tests | UNKNOWN remains non-replayable absent authoritative resolution; hook and terminal audit failure paths remain independently characterized. | Current behavior characterization |
| A04 — denial audit failure | Covered by `test_destination_fence_denial_audit_failure_keeps_adapter_unentered`, `test_stale_lease_denial_audit_failure_keeps_adapter_unentered`, `test_missing_atomic_lease_claim_denial_audit_failure_keeps_adapter_unentered`, and `test_post_claim_stale_lease_audit_failure_preserves_nonreplayable_denial` (PRs #1497–#1500). | Retain the denial/non-entry/non-replayable assertions. These remain current untyped-sink characterization, not proof of Foundation append durability or event identity. | Current behavior characterization |
| A05 — READ_ONLY replay | Covered by `test_read_only_call_is_audited_and_completed_result_replays_without_second_call` | Adapter call count remains unchanged; preserve explicit uncertainty about whether repeated replay is a new event or state update until D02 decides. | D02 needed for final event identity semantics |
| A06 — Foundation sink input validation | Covered by PRs #1502–#1504: blank required/optional metadata, non-string metadata, and invalid Group/Company/Business scope identifiers are rejected before append; tests assert no event is added. | Preserve validation-before-append behavior. This does not establish scope ancestry/authorization, bounded identifier grammars, stable event identity or typed append acknowledgement. | Current behavior characterization; D04/D05 still govern final semantics |

WP-A's currently identified characterization rows A01–A06 are covered in source/tests. The denial-append failure gap was closed by PRs #1497–#1500; READ_ONLY replay append-failure behavior was added in #1501; sink input validation was added in #1502–#1504. This is code/test coverage, not a claim that every test was executed in one unified run. None proves the TIA sink ↔ Foundation typed append durability, stable identity or exact-event recovery.

### WP-B — TIA adapter contract tests (blocked on D02 + D04 + Foundation API acceptance)

| Test ID | Proposed test | Fault / scenario | Required assertion |
|---|---|---|---|
| B01 | `test_tia_sink_returns_typed_append_receipt` | Exact immutable event append | Caller receives typed result with exact event identity and status; no `None` success ambiguity |
| B02 | `test_tia_sink_retries_same_semantic_event_with_same_identity` | Retry after lost acknowledgement | Same logical transition resolves using the selected identity contract; no new event identity |
| B03 | `test_tia_sink_exact_duplicate_is_idempotent` | Same identity and byte-for-byte/canonical exact content | Exact duplicate is confirmed without a second logical event |
| B04 | `test_tia_sink_same_identity_changed_content_conflicts` | Same identity with changed immutable content | Conflict is explicit; existing evidence is not overwritten |
| B05 | `test_tia_sink_preserves_execution_outcome_separately_from_append_status` | e.g. execution completed while append is UNKNOWN | Both dimensions remain represented independently; neither overwrites the other |
| B06 | `test_tia_sink_persists_only_approved_minimized_fields` | Include sentinel values in payload, secret, provider response and exception | No prohibited sentinel appears in stored event, reason, logs or exported representation |
| B07 | `test_tia_sink_records_trusted_actor_kind_and_effect_evidence` | Worker/principal and ToolSpec/task effect evidence | Typed actor/effect fields reflect trusted sources; no inferred identity |
| B08 | `test_tia_sink_preserves_exact_scope_authorization_evidence` | Business, Company and Group scope cases | Exact authorized scope/ancestry is provable according to accepted contract; no fallback inference |

No B-series test should be merged as an acceptance test with invented expected schema/API names. Test names are planning identifiers only.

### WP-C — PostgreSQL fault recovery and transaction ownership (blocked on Foundation contract)

| Test ID | Proposed test | Fault / scenario | Required assertion |
|---|---|---|---|
| C01 | `test_tia_pg_append_definite_rejection_is_distinct_from_unknown` | Authoritative validation rejection before commit | REJECTED only when non-commit is proven; adapter entry follows the approved start gate |
| C02 | `test_tia_pg_append_commit_ack_loss_resolves_by_exact_primary_lookup` | Commit succeeds; acknowledgement is dropped | Reconcile the same event ID/content to exact committed result; no new ID |
| C03 | `test_tia_pg_append_then_error_without_commit_remains_unknown_until_proven` | Error before commit / connection interruption | Do not infer absence until authoritative complete lookup proves it |
| C04 | `test_tia_pg_primary_readback_unavailable_returns_unknown` | Primary lookup unavailable | UNKNOWN; no stale replica or filtered list used as proof |
| C05 | `test_tia_pg_primary_readback_incomplete_returns_unknown` | Lookup cannot establish completeness | UNKNOWN; no negative inference |
| C06 | `test_tia_pg_recovery_survives_process_restart` | Stop/restart after ambiguous append | Original identity is reconciled; no second semantic event or adapter execution |
| C07 | `test_tia_pg_sink_joins_outer_uow_without_owning_commit` | Append staged in caller UoW | Sink does not commit/rollback caller transaction; staged receipt is not final COMMITTED proof |
| C08 | `test_tia_pg_outer_uow_rollback_removes_domain_and_audit_changes` | Raise after both participants stage changes | Both participants roll back together |
| C09 | `test_tia_pg_outer_uow_commit_ack_loss_preserves_unknown_boundary` | Owner commit acknowledgement lost | Receipt/recovery contract distinguishes staged, committed and unknown states |

Existing Foundation tests are useful lower-level evidence but do not replace C-series TIA adapter integration.

### WP-D — ToolBroker-to-Foundation end-to-end transition coverage (blocked on WP-B/WP-C and D02)

| Test ID | Transition | Required proof |
|---|---|---|
| D01 | `started` | Approved typed append state is established before adapter entry; unresolved append blocks entry |
| D02 | `completed` | Execution completion and terminal audit append result remain distinct; no blind adapter replay |
| D03 | `outcome_unknown` | UNKNOWN transition is durably linked/reconciled under accepted identity rules and remains non-replayable |
| D04 | `not_executed_before_provider` | Trusted pre-provider evidence is preserved and not conflated with generic adapter failure |
| D05 | `not_executed_stale_lease` | Fenced denial and audit result are separately evidenced |
| D06 | `not_executed_fence_unavailable` | No adapter entry; denial audit semantics follow D02 classification |
| D07 | `not_executed_destination_fence_unavailable` | No effectful adapter entry; denial semantics follow D02 classification |
| D08 | `idempotent_replay` | Cached READ_ONLY response is returned without a second adapter call; repeated replay audit identity follows D02 decision |
| D09 | Role-only actor path | Role actor is not misrepresented as an employee/principal; closure status follows D05 |
| D10 | Policy-bound worker path | Authenticated worker/attempt, exact Business scope, policy effect and Foundation evidence are linked without crossing scope |

## 4. Test fixtures and safety requirements

- PostgreSQL tests must use a disposable isolated schema and the repository's existing DSN guard pattern; no production or shared business database.
- Fault injection must be deterministic and must identify whether failure occurs before commit, after commit, during acknowledgement, or during exact read-back.
- Use unique, non-sensitive sentinel strings for raw payload, secret material, provider response and exception text. Assert absence from the full persisted event representation and any captured diagnostics.
- Do not call live external providers. Use deterministic fake adapters and controlled PostgreSQL fault boundaries.
- Never include actual credentials, provider tokens, customer/supplier records or confidential business payloads in fixtures.
- Preserve exact task, attempt, worker, policy and Scope fixture provenance; do not manufacture authenticated identities by assigning a role ID.
- All tests that need the accepted D02 event identity must consume a single contract fixture/helper once selected; do not duplicate preimage or canonicalization logic in test code.

## 5. Acceptance evidence package

Before proposing EC-08 closure, assemble:
1. The accepted D02/D04/D05/Architecture-Security decisions and Foundation API/UoW acceptance references.
2. Exact-head test report identifying PostgreSQL version, schema isolation, DSN guard activation and test counts; skipped tests must be disclosed.
3. End-to-end evidence for each accepted producer transition, including definite rejection, lost acknowledgement, exact primary read-back, incomplete/unavailable lookup and restart.
4. Proof of no blind replay and no new event identity under UNKNOWN.
5. Payload/secret/provider-response/exception sentinel scan results.
6. Trusted actor-kind, effect-class and exact scope evidence, including explicit role-only disposition.
7. Complete history/witness evidence, not only point lookups.
8. CI results and accountable W1/#521 and TIA/#455 gate decisions.

## 6. Execution order and stop conditions

1. WP-A current-behavior characterization is implemented for rows A01–A06; retain and re-run the focused tests in the relevant exact-head acceptance batch. Do not reopen covered cases without new source evidence.
2. Obtain D02/D04/D05 and Foundation decisions; resolve conflicting or unselected points before writing final B/C assertions.
3. Implement the approved TIA adapter contract only after the relevant decisions and Foundation API are accepted.
4. Implement WP-B and WP-C against the accepted API, including deterministic failure injection.
5. Implement WP-D end-to-end coverage only after B/C are stable.
6. Run exact-head PostgreSQL conformance and the full relevant acceptance batch; disclose every skipped PostgreSQL test.
7. Submit evidence to the accountable gate owners; do not self-declare W1/#521 or TIA/#455 closure.

Stop if any implementation would require inventing an event identity, actor identity, effect classification, scope ancestry, authoritative read-back behavior or transaction owner. Stop if a test can only pass by weakening UNKNOWN, replay, fencing, payload-minimization or caller-owned transaction guarantees.

## 7. Non-authorization

This plan creates no schema, API, code, permission, credential, provider connection, production runtime, external communication, paid usage, data transfer or deployment. It is not acceptance evidence and does not authorize TIA sink migration.

**Status: PLAN ONLY / DEPENDENCY-GATED / NOT ACCEPTED.**
