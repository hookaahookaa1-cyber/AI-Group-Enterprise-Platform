# TIA Intake Mapping Writer — Canonical Application Boundary Crosswalk

**Date:** 2026-12-26  
**Status:** DESIGN CROSSWALK — APPROVED UNDER TECHNICAL DELEGATION; IMPLEMENTATION BLOCKED BY AUTHORITY / W1 / DB2-L GATES  
**Related:** Issue #2170; PRs #2171 and #2172  
**Scope:** Current-main source reconciliation for the authenticated Intake payload-mapping writer.

## 1. Executive disposition

The bounded source review identifies **`TIAApplication` in `src/tia/application.py` as the existing canonical authenticated TIA application facade** for trade requests, counterparties, TIA evidence, discovery, verification, RFQ, offer, analysis and reporting operations. It already owns Foundation authorization calls, caller-owned transaction coordination and TIA audit emission.

The capability-led `TIAIntakeSignal` domain and its PostgreSQL repositories currently sit outside that facade:
- `PostgreSQLIntakeSignalRepository` in `src/tia/intake/postgres_repository.py` is a caller-connection persistence adapter.
- `PostgreSQLIntakePayloadMappingRepository` in `src/tia/agents/postgres_intake_payload_mapping.py` is a caller-connection persistence adapter.
- The mapping repository's `save_for_request` accepts caller-provided typed mappings, including classification, and checks only parent signal Business identity plus immutable/idempotent row content. It accepts no `TrustedRequestContext`, permission decision, trusted evidence receipt or classification-policy receipt.
- The bounded search found test call sites for `save_for_request`; no production application-service writer was identified.

**Technical direction under delegated authority:** do not introduce a second parallel TIA application service. Extend the existing `TIAApplication` boundary with narrowly scoped Intake operations and inject the existing Intake repositories/read ports into its composition. Keep the repositories authorization-neutral and caller-transaction-owned. This is a design decision only; it does not authorize code, schema or production writes.

## 2. Current source facts

### 2.1 Existing application facade

`src/tia/application.py` defines `TIAApplication` and already provides:
- Foundation `TrustedRequestContext`-based authorization through `_authorize` / `_authorize_business`;
- a shared-UoW identity guard, `_require_shared_uow`, that rejects repositories not using the exact Foundation repository connection;
- transaction-wrapped TIA business operations;
- TIA action audit via `_audit`, using the trusted employee identity and Business scope;
- existing authorized TIA evidence addition through `add_evidence_as`.

The facade's current constructor does **not** inject `PostgreSQLIntakeSignalRepository` or `PostgreSQLIntakePayloadMappingRepository`, and the bounded source search did not find `create_intake_signal`, `IntakeSignalService`, or an equivalent production writer. The current TIA API composition therefore must not be assumed to expose authenticated Intake Signal or mapping creation.

### 2.2 Intake persistence boundary

`PostgreSQLIntakeSignalRepository.create` writes a signal snapshot using the caller's connection. `save_transition` performs version-checked signal update plus append-only transition-intent insert, also on that caller connection. Neither method accepts trusted context or authorizes a caller.

`PostgreSQLIntakePayloadMappingRepository.save_for_request`:
- validates identifiers, typed tuple and unique payload paths;
- reads the parent signal's Business ID and checks exact Business equality;
- inserts immutable rows and accepts only exact idempotent replay;
- stores `item.classification.value` as supplied by the caller;
- does not bind signal/request version, payload digest, source rights, policy receipt, writer identity, permission decision, mapping-set revision, or Foundation audit event.

Its read method requires a `TrustedRequestContext` as a type check, but does not itself perform Foundation authorization. The authenticated host separately checks enqueue authority and reads mappings; that does not authenticate the original writer.

### 2.3 Audit and transaction caveat

The existing `TIAApplication` helper is a useful integration seam, **not a ready-made acceptance proof**:
- `_audit` currently generates a random UUID event ID and emits a legacy Foundation `AuditEvent`;
- the helper does not return a typed append acknowledgement/read-back receipt or caller correlation identity;
- W1/D02 append acknowledgement, stable identity, recovery and same-UoW proof remain open;
- current TIA shared-UoW identity checks establish connection object identity only; they do not close W1 transaction-reference binding or prove the typed audit path is production-accepted.

Therefore, adding Intake persistence calls to the current legacy `_audit` helper and declaring the operation atomic/accepted would be incorrect. The implementation must use only the subsequently accepted Foundation/D02 typed audit and transaction contract. If the audit sink cannot participate in the same caller-owned transaction, stop and obtain an approved transactional/outbox contract; do not weaken the atomicity requirement.

## 3. Proposed canonical composition (after gates)

Extend `TIAApplication` with optional, explicitly composed dependencies:
- `intake_signals: PostgreSQLIntakeSignalRepository`;
- `intake_payload_mappings: PostgreSQLIntakePayloadMappingRepository`;
- authorized TIA evidence / D03 evidence read ports already owned by their canonical domains;
- the accepted Foundation permission evaluator and typed audit/transaction boundary.

The application facade—not a repository or API route—will own the operation:

1. Require a fresh Foundation `TrustedRequestContext`.
2. Resolve and validate the exact authoritative Group/Company/Business scope.
3. Evaluate the separately approved `tia.intake.payload_mapping.write` action for resource `tia_intake_payload_mapping_set` and exact signal/request version.
4. Re-read the exact parent `TIAIntakeSignal`, its hypotheses, TIA EvidenceItems and D03 source/project/evidence facts through their authorized domain interfaces. Do not create a second evidence/source master or directly query D03 storage.
5. Verify source rights / policy evidence through the concrete approved D03 source-policy authority. A public URL or caller-supplied evidence ID is not proof of permitted use.
6. Derive each payload-leaf classification from trusted source and derivation facts using the existing approved `DEC-TIA-MVP-OPERATING-001` and `DEC-TIA-WP2-WP3-CLASSIFICATION-001` rules. Caller-supplied classifications are ignored or rejected on mismatch.
7. Bind the complete mapping set to exact parent versions, complete canonical payload leaf coverage/digest, evidence IDs + versions + hashes, source-rights disposition, policy version, actor, scope and idempotency digest.
8. Insert a new immutable mapping-set revision (correction creates a new revision; it never overwrites the prior mapping set).
9. Append the accepted Foundation audit event in the same caller-owned transaction.
10. Return the committed mapping revision and audit correlation/receipt only after commit.

The existing authenticated Intake task host then consumes only a mapping revision with verifiable write provenance and exact request/signal/payload/evidence/policy binding. Its existing enqueue permission remains independently required.

## 4. Authority/event classification — explicit unresolved decisions

The merged #2171 contract proposes `tia.intake.payload_mapping.write`; the merged #2172 packet requests D05 disposition. Current evidence does not establish a D05 decision for this action.

Keep these distinct:
- **EC-02:** Foundation authorization evaluation for the proposed permission, and later role/subject grants/revocations, subject to exact D05 and Foundation authority.
- **EC-04:** Permission Catalogue definition create/transition lifecycle, subject to exact D05 disposition and Owner-controlled lifecycle.
- **EC-03:** Owner approval request/record remains separate from catalogue lifecycle.
- **EC-08:** the mapping-set business producer event is not currently listed among the exact actions in the existing TIA EC-08 decision. Its classification, action/resource envelope and producer mapping require explicit D05 disposition. Do not infer approval from the fact that other TIA commercial events are EC-08.
- **D02/W1:** stable event identity, append acknowledgement/read-back, transaction binding, denial preservation and recovery remain separate technical closure requirements.

No catalogue registration, activation, role mapping, individual grant or producer activation is authorized by this crosswalk.

## 5. Preconditions before implementation

Implementation remains blocked until all relevant prerequisites are evidenced:
1. D05 formally dispositions the exact permission semantics, EC-02 authorization action, EC-04 catalogue mapping, EC-08 producer event classification and Owner-reserved status.
2. The approved Foundation catalogue lifecycle creates the exact definition as DRAFT; Owner-only activation is a separate explicit step; role mapping and individual grant remain separately governed.
3. W1/#521 accepts the relevant Foundation identity, authorization, audit acknowledgement, transaction and recovery contracts.
4. DB2-L/#1358 accepts the applicable schema/migration, role and persistence controls.
5. TIA Production/#455 and W0/W2 gates are independently resolved before production activation or persistent production writes.
6. Concrete D03 `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` exist and are composed from authoritative Group/D05/D03 decisions; neither is replaced by a TIA-local permissive adapter.
7. An exact canonical API/application composition and rollback/recovery contract are reviewed.

## 6. Consolidated acceptance matrix (future implementation)

| Area | Required positive case | Required negative / fault cases |
|---|---|---|
| Identity & scope | Fresh trusted actor, exact Business and parent signal/request | Missing/stale/revoked context; wrong actor; cross-Business/Company; stale parent version |
| Permission | Exact approved action/resource and scoped allow | Enqueue-only permission; wrong action/resource; denied/not-found; revoked grant |
| Parent/evidence | Exact signal, hypothesis, TIA evidence and D03 evidence versions/hashes | Missing/changed evidence; stale source rights; unknown policy; source hash/version drift |
| Classification | Public source with permitted terms; confidential commercial data; mixed-derived field uses highest class | Caller PUBLIC downgrade; public accessibility but disallowed terms; mixed/unknown rights; incomplete leaf coverage |
| Mapping history | New immutable revision, exact replay returns original | Same key/different digest; concurrent CAS; attempted update/delete; legacy mapping without verified writer |
| Transaction/audit | Mapping and accepted audit event commit in one caller-owned UoW | Audit rejection, lost acknowledgement, connection/XID mismatch, rollback and recovery/read-back |
| Host/runtime | Host reads exact verified mapping revision and same-task manifest/resolver | Unverified/legacy/stale/mismatched mapping; changed payload digest; resolver identity mismatch |
| Non-authority | Mapping-write does not grant other actions | No model processing, evidence transfer, provider invocation, task execution, supplier communication or RFQ dispatch |

No tests are claimed by this document. The matrix is a future acceptance specification, not passing evidence.

## 7. Current disposition

- **Approved under technical delegation:** use the existing `TIAApplication` as the single canonical authenticated TIA facade; extend it for Intake rather than creating a parallel service.
- **Proposed / awaiting D05:** `tia.intake.payload_mapping.write` and exact EC-02/EC-04/EC-08 mapping.
- **Blocked:** application writer code, permission registration/activation/grant, mapping-set revision schema, production writes and host trust enforcement changes.
- **Separate blockers:** D03 production source-policy verifier and model-processing transfer authorizer; W0/W1/#521; DB2-L/#1358; W2; TIA Production/#455.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

Related records: Issue #2170; PR #2171; PR #2172.


## 8. Typed Foundation audit and source-outbox composition reconciliation

A second bounded source review corrects an important implementation detail: the typed Foundation audit port and a TIA source-outbox relay pattern already exist. The legacy `TIAApplication._audit` helper is not the only audit primitive in the repository.

### 8.1 Existing reusable Group/Foundation primitive

- `FoundationAuditAppendPort` is defined in `src/group_foundation/audit_contract.py`.
- `PostgreSQLFoundationAuditStore` in `src/group_foundation/postgres_audit_store.py` implements the typed append and exact read-back contract on the existing authoritative `audit_events` table; do not create a parallel Foundation audit table.
- Caller-owned typed append returns a staged receipt where applicable; final outcome is resolved by the outer transaction owner. Exact read-back distinguishes match, conflict, complete absence and unknown.

### 8.2 Existing TIA source-outbox pattern — reusable pattern, not drop-in code

`PostgreSQLTIAToolAuditOutbox` and `PostgreSQLTIAFoundationAuditOutboxRelay` demonstrate a source-owned pattern:
- persist immutable source intent in the same caller-owned transaction as the source business transition;
- commit source state and its audit intent together;
- deliver to Foundation through the typed append port after the source transaction, without holding a database transaction across Foundation I/O;
- resolve via exact Foundation read-back and immutable content equality;
- preserve `PENDING`, `DELIVERED` and `QUARANTINED` outcomes, stable semantic transition identity and safe UNKNOWN/retry behavior.

This implementation is intentionally specific to TIA ToolBroker: source system `tia.tool_broker`, producer action `tia.tool.invoke`, its fixed outcome set, policy-class references and transition-ID derivation are validated in code. It must **not** be reused directly or broadened for Intake mapping events. Only the architectural pattern is a candidate for a separately specified Intake producer.

### 8.3 Transaction-reference mismatch remains real for direct staged append

`PostgresRepositoryUnitOfWorkFactory` currently creates `postgres-uow:<uuid>`, while `PostgreSQLFoundationAuditStore.current_transaction_ref()` derives a connection/XID-bound `pg-uow:<connection-id>:<xid>` reference. Both are source-grounded in current code. Exact connection identity alone does not bridge those transaction-reference contracts. A direct same-UoW typed append therefore cannot be assumed to work through the generic UoW reference.

A source-outbox relay avoids holding the source transaction open across Foundation I/O, but it introduces an explicit eventual-delivery state and reconciliation contract. D02/W1 must accept the exact source intent identity, outbox lifecycle, relay/ack/read-back, lost-ack/UNKNOWN, quarantine, recovery and caller-visible semantics before the pattern is adopted for Intake.

### 8.4 Candidate Intake composition after all gates

Subject to D05 exact event disposition and D02/W1/DB2-L acceptance, the candidate design is:

1. In one caller-owned TIA transaction, persist the immutable mapping-set revision and an immutable TIA Intake source-audit intent bound to the same actor, exact Business scope, parent signal/request versions, mapping revision, payload digest, evidence/policy references and stable semantic transition key.
2. Commit both or neither. The mapping repository and source-outbox repository use the exact same connection; neither commits independently.
3. Relay the intent to the existing Foundation typed append port using a separately bounded Intake producer adapter and exact approved envelope/action.
4. Confirm delivery only through the typed append receipt plus exact Foundation read-back/content equality. Keep unavailable/lost-ack results PENDING/UNKNOWN; quarantine immutable conflicts or rejected/mismatched receipts. Never blind-retry on UNKNOWN.
5. Expose mapping creation as persisted-with-audit-pending versus audit-confirmed only if D01/D02 approve that caller-visible distinction. Do not claim Foundation audit completion while the source intent remains pending.

This is a candidate architecture, not an accepted implementation contract. It does not claim cross-store atomicity. No source outbox table, schema, migration, producer, relay, permission, code or persistent data was added by this crosswalk.

## 9. Updated technical disposition

- Canonical application owner remains existing `TIAApplication`; no parallel application service.
- Typed Foundation audit port and TIA ToolBroker source-outbox/relay are existing reusable primitives/patterns; the ToolBroker implementation is not an Intake adapter.
- Direct same-UoW typed append through the generic PostgreSQL UoW remains blocked by transaction-reference mismatch unless a separately accepted bridge is supplied.
- A TIA Intake source outbox is the preferred candidate for D02 review if mapping state and audit intent cannot participate in one Foundation transaction; its delivery and caller-visible states require explicit acceptance.
- D05 action/event disposition, W1/#521, DB2-L/#1358, D03 source-policy/transfer authorities and TIA Production/#455 remain separate blockers. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
