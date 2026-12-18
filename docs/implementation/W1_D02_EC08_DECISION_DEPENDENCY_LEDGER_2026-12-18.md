# W1 D02 EC-08 — Decision Dependency Ledger

**Document ID:** D02-W1-EC08-DECISION-DEPENDENCY-LEDGER-001  
**Date:** 2026-12-18  
**Evidence baseline:** restored `main` at `36c72f04ecc13e15b2d22696cc8cd2566838da3b`  
**Status:** INTERNAL RECONCILIATION — NO NEW DECISION / NOT ACCEPTED  
**Related:** #521, #1358, #455; EC-08 ToolBroker transition proposal (2026-12-14); EC-08 audit integration test plan (2026-12-14)

> This ledger reconciles the current decision boundary. It does not select any open option, amend an existing decision, authorize implementation, or establish W1/DB2-L/TIA production acceptance.

## 1. Why this ledger exists

The repository already contains a detailed EC-08 semantic-transition proposal and a dependency-gated test execution plan. Repeating either as a new proposal would add little value. This ledger records which generic append/ack semantics D02 has already selected for fresh cross-domain review, which EC-08 producer-specific questions remain open, and why existing Foundation receipt primitives do not by themselves make the current TIA ToolBroker sink conformant.

## 2. Current bounded decisions — preserve their exact limits

| Decision | Current disposition | What it establishes | What it does not establish |
|---|---|---|---|
| D05-W1-FND061-001 | APPROVE-WITH-CONDITIONS | For the exact `tia.tool.invoke` row: policy-bound READ_ONLY is FOUNDATION_ONLY; policy-bound INTERNAL_WRITE and EXTERNAL_SIDE_EFFECT are WITNESS_REQUIRED; role-only events whose actor is role_id remain UNKNOWN / NOT_PROVABLE for attributable-actor closure. | It does not add typed actor/effect fields, implement a witness bridge, disable role-only execution globally, or prove production provenance. |
| D04-W1-EC08-002 | ACCEPT-WITH-CONDITIONS | Defines a minimization objective: task ID once as resource_id; canonical tool ID; conditional retention of idempotency_key, payload_digest, verified approval_ref and governed attempt_id; preserve opaque scope_key and source-native outcome/correlation/time; prohibit raw payload, secrets, provider responses, exceptions and unrestricted free text. | It does not select event identity, fingerprint preimage, schema, numeric bounds, retention, or final immutable envelope. |
| D02 generic append/ack decision (PR #1257, 2026-12-09) | ACCEPTED FOR FRESH ARCHITECTURE/SECURITY REVIEW ONLY | Selects source-specific hybrid stable identity as the required abstraction; versioned canonical immutable equality; staged UoW receipt; COMMITTED / REJECTED / UNKNOWN semantics; exact-event lookup outcomes; explicit transaction ownership. | It does not approve a producer-specific EC-08 identity preimage/algorithm, final field allowlist, exact ToolBroker row/event-vs-state-update mapping, adapter API, cross-domain conformance, or runtime migration. |\n| D02-W1-EC08 ToolBroker proposal (2026-12-14) | SOURCE-ROW PROPOSAL — NOT SELECTED / NOT ACCEPTED | Maps ToolBroker execution transitions separately from Foundation append state and enumerates required questions/tests. | It does not select which mapped ToolBroker branches are immutable events vs state updates/linked observations, nor the EC-08-specific identity/envelope/ordering and producer-to-receipt behavior. It is subordinate to, and must be reconciled with, the already selected generic D02 semantics. |
| D02-W1-EC02-006 | ACCEPT-WITH-BOUNDS for the denial-gap record | Defines exact source_event_id/fingerprint/scope identity and a typed Operations gap receipt for a distinct EC-02 denial-gap workflow. | It is not an EC-08 ToolBroker decision and must not be silently generalized to ToolBroker event identity or sink semantics. |

These dispositions are recorded in `docs/governance/DECISION_REGISTER.md`; the full source decisions remain authoritative.

## 3. Current source facts on restored main

### 3.1 TIA producer boundary

- `ToolAuditSink.record_attempt` returns `None`; its protocol exposes no typed append result or exact-event lookup.
- `FoundationRegistryToolAuditSink` requires legacy `append_audit`, generates a fresh `tia-audit:{uuid}` event ID on every call, and does not expose an exact lookup operation.
- The sink collapses the supplied Scope into one opaque `scope_key` (Business, else Company, else Group). That stored key is not proof of exact ancestry or authorization provenance.
- In the role-only path, the caller can supply a role ID as actor; D05 already marks that path UNKNOWN / NOT_PROVABLE for EC-08 attributable-actor closure.
- The current `reason` string duplicates task identity and carries tool/idempotency/digest/approval/attempt metadata as free text. This remains a mismatch to reconcile against the D04 minimization objective; this ledger does not change the record.

### 3.2 Foundation receipt primitives

The Foundation repository contains typed audit append/lookup concepts, including `append_audit_once` and exact event lookup in the inspected reference implementation. The PostgreSQL Foundation audit store also has a typed receipt path used by other bounded workflows.

That is not equivalent to a conformant ToolBroker path. The TIA adapter still calls legacy `append_audit`; no evidence in this bounded review connects ToolBroker to an accepted EC-08 stable identity, typed receipt, authoritative exact read-back, complete-history proof, or approved production failure domain. Store-level primitives and tests must not be represented as end-to-end TIA acceptance.

### 3.3 Existing test-plan boundary

The 2026-12-14 execution plan separates:
- WP-A: current-behavior regression characterization (A01–A06), already covered in source/test inventory;
- WP-B: TIA adapter typed receipt/identity/minimization/actor/scope tests, blocked on D02 + D04 + Foundation API acceptance;
- WP-C: PostgreSQL ambiguity/recovery/UoW tests, blocked on Foundation contract;
- WP-D: ToolBroker-to-Foundation end-to-end transition tests, blocked on WP-B/WP-C and D02.

A test's presence in the plan or repository is not evidence that it ran in one exact-head acceptance batch.

## 4. Remaining EC-08 producer decisions — apply, do not reopen, the generic D02 semantics

| ID | Required selection | Stop condition if unresolved |
|---|---|---|
| EC08-D02-01 | Select the exact ToolBroker branches in scope, including pre-entry denials, fence failures, cached READ_ONLY replay, started, completed, outcome_unknown and trusted pre-provider signals. | Do not create additional audit events or silently classify state updates as events. |
| EC08-D02-02 | For each selected branch, decide immutable event versus state update/linked observation and define transition ordering, consistently with D02's accepted versioned immutable-equality model. | Do not infer identity from task ID, attempt ID, idempotency key, correlation ID or current UUID behavior. |
| EC08-D02-03 | Apply D02's source-specific hybrid identity abstraction to EC-08: select the producer transition key or durable intent source, namespace/version and canonical preimage; finalize the EC-08 immutable projection with D04-approved fields. | Generic D02 semantics are selected, but EC-08's concrete identity inputs, encoding/version, preimage and field projection remain unapproved. |
| EC08-D02-04 | Map the already selected D02 append outcomes (COMMITTED / REJECTED / UNKNOWN) and exact lookup outcomes (FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN) to the accepted Foundation-owned API/receipt and authoritative primary-read contract for EC-08. | The generic vocabulary is selected; the actual Foundation API, adapter integration, completeness proof and cross-domain acceptance remain open. A legacy `None` return, filtered list, stale replica or unverified absence is not an acknowledgement. |
| EC08-D02-05 | Define start/terminal gating: when adapter entry is permitted, what happens after a definite rejection versus ambiguous append, and how execution state remains distinct from append state. | UNKNOWN must not become REJECTED/COMMITTED without authoritative evidence; no blind adapter replay or replacement event ID. |
| EC08-D02-06 | Apply D02's explicit transaction-owner rule to the actual EC-08 call path: identify caller-owned UoW versus standalone append, staged versus final commit, rollback and commit-ack loss; prove which component resolves the terminal receipt. | The generic ownership semantics are selected; EC-08's concrete transaction composition, cross-store boundary and adapter proof remain open. A staged receipt cannot be presented as final durable COMMITTED proof. |
| EC08-D02-07 | Reconcile D04's conditional fields and prohibit free-text duplication; preserve exact source-native semantics. | Do not finalize schema, field bounds or retention by inference. |
| EC08-D02-08 | Carry D05 actor/effect requirements and exact scope authorization/ancestry evidence into the accepted envelope; preserve role-only UNKNOWN status unless separately decided by the accountable authority. | Do not label role_id as a human actor, infer ancestry from scope_key, or claim witness coverage. |
| EC08-D02-09 | Assign D01 handling for unresolved append/lookup outcomes, quarantine/reconciliation and operator resolution without changing the original execution denial/result. | No automatic retry, silent drop, or rewrite of the original execution outcome. |

## 5. Required cross-functional closure sequence

1. **D02:** preserve the accepted generic semantics from PR #1257; select EC-08 source rows, event-vs-state-update treatment, producer identity inputs and exact transition mapping, or explicitly defer individual rows with a safe stop rule.
2. **D04:** confirm the final EC-08 event field/provenance/minimization contract against D04-W1-EC08-002.
3. **D05:** preserve the existing exact actor/effect classification; any new actor/effect policy requires the proper decision, not an implementation shortcut.
4. **D01:** accept the UNKNOWN/quarantine/reconciliation/operator path for ToolBroker append ambiguity.
5. **Foundation + Architecture/Security:** perform the fresh cross-domain review required by PR #1257 / #1286 and accept the concrete API/receipt integration, authoritative exact read-back, complete-history/witness, UoW ownership and failure-domain evidence. This is not a request to re-decide the generic D02 semantic choices.
6. **Only after those dependencies:** implement the TIA adapter and WP-B/WP-C/WP-D tests, then submit exact-head evidence to W1/#521 and TIA/#455 gate owners.

The EC-02 denial-gap typed receipt decision may inform design vocabulary, but its scope, transaction and failure-domain rules are not an EC-08 approval.

## 6. Current disposition and guardrails

- W1 / #521 remains OPEN / BLOCKING W2.
- TIA DB2-L / #1358 remains OPEN.
- TIA production integration / #455 remains gated.
- PR #1710 remains a separate Draft documentation reconciliation and is not acceptance evidence.
- This ledger makes no runtime, API, schema, migration, permission, credential, provider, transaction, retention, deployment or production change.
- No tests were executed for this documentation-only ledger.
- No external communication, provider use, paid usage, data transfer, replay, production activation or gate waiver is authorized.

**Status: INTERNAL RECONCILIATION ONLY — GENERIC D02 APPEND/ACK SEMANTICS ARE SELECTED FOR FRESH REVIEW; EC-08 PRODUCER MAPPING, CROSS-DOMAIN ACCEPTANCE AND ALL DEPENDENT GATES REMAIN OPEN.**
