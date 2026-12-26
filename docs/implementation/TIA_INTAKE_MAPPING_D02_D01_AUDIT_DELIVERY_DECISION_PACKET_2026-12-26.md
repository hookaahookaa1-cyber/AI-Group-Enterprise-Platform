# TIA Intake Payload-Mapping — D02 / D01 Audit Delivery Decision Packet

**Date:** 2026-12-26  
**Status:** DISPOSITIONED WITH CONDITIONS FOR NON-PRODUCTION IMPLEMENTATION — see delegated decision record dated 2026-12-26  
**Related:** Issue #2170; PRs #2171–#2175; `TIA_INTAKE_PAYLOAD_MAPPING_WRITE_AUTHORITY_CONTRACT_2026-12-26.md`; `TIA_INTAKE_MAPPING_WRITER_CANONICAL_APPLICATION_BOUNDARY_CROSSWALK_2026-12-26.md`  
**Baseline:** `main` at `017bcebb5b168b2940e1c9e4e34b8d0c891bd034`

## 1. Purpose and decision boundary

This packet isolates the remaining producer-specific audit-delivery decisions for a future authenticated TIA Intake payload-mapping writer. It does not reopen the already selected generic D02 vocabulary, and it does not claim that generic D02 decisions automatically accept this Intake producer.

The intended business operation remains the proposed `tia.intake.payload_mapping.write` permission, distinct from the candidate successful business event `tia.intake.payload_mapping.create`. The candidate resource is `tia_intake_payload_mapping_set`; the scope is the exact Business scope and exact parent signal/request identity.

This packet authorizes no implementation, schema, migration, permission catalogue change, grant, producer event, persistent write, provider call, external transfer, deployment or production activation.

## 2. Current source-grounded facts

1. The existing `TIAApplication` in `src/tia/application.py` is the canonical authenticated TIA facade. The technical direction is to extend it; do not create a parallel Intake application service.
2. The Intake signal and payload-mapping repositories are caller-connection persistence adapters. The mapping repository currently accepts caller-supplied field classifications and does not authenticate the writer or independently prove classification provenance.
3. The Foundation typed `FoundationAuditAppendPort` and PostgreSQL implementation use the existing `audit_events` system of record. No parallel Foundation audit store is required.
4. TIA ToolBroker demonstrates a source-owned outbox followed by post-commit Foundation append and exact read-back, but its adapter is fixed to `tia.tool.invoke`, with ToolBroker-specific action/outcome/policy allowlists. It is not reusable as an Intake producer adapter.
5. The generic `PostgresRepositoryUnitOfWorkFactory` currently creates `postgres-uow:<uuid>`; `PostgreSQLFoundationAuditStore.current_transaction_ref()` derives `pg-uow:<connection-id>:<xid>`. A direct staged append through the generic TIA UoW is therefore not proven to participate in the same transaction.
6. The existing legacy `TIAApplication._audit` helper does not provide the typed append acknowledgement, stable producer identity and exact read-back required to claim accepted Foundation audit delivery.
7. D05's exact TIA action lists do not include `tia.intake.payload_mapping.create`. Its event-class disposition remains UNKNOWN / NOT_PROVABLE until D05 records an exact decision.
8. W1 / #521 remains OPEN / BLOCKING W2. DB2-L / #1358 and TIA Production / #455 remain OPEN / GATED. The PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

## 3. Proposed source-transaction and delivery shape — for D02 review only

The candidate design is a source-owned Intake outbox, not a second audit system and not a claim of cross-store atomicity.

### 3.1 Source transaction

One caller-owned TIA transaction would contain both:
- the new immutable mapping-set revision and its immutable field/provenance rows; and
- one immutable source-audit intent/outbox row describing the intended business transition.

Either both source records commit or neither commits. The mapping repository and outbox repository must use the exact same caller-owned connection/transaction and must not commit independently.

The source intent is not proof that Foundation accepted the event. A committed source intent must remain distinguishable from a delivered Foundation audit event.

### 3.2 Post-commit relay

After the source transaction commits, a dedicated Intake relay may call the existing typed Foundation append port and then perform exact primary read-back. The relay must:
- use the exact D05-approved Intake producer action/resource/envelope;
- preserve exact actor kind and authenticated principal/employee binding, full Group/Company/Business scope, parent identity/version, mapping revision, source intent identity and correlation;
- use a stable semantic event identity across retry/restart, with the identity preimage/algorithm explicitly selected by D02;
- compare the immutable event projection on read-back and distinguish match, conflict, complete absence and unavailable/incomplete lookup;
- never infer delivery from a source commit, a legacy `None` return, a filtered list, a stale replica or a successful network response alone;
- never generate a replacement event identity after an ambiguous append.

No parallel Foundation audit table is proposed. No direct staged append via the generic TIA UoW is proposed unless Foundation accepts a transaction-reference bridge proving the exact same connection/XID ownership.

### 3.3 Caller-visible status — D01 decision required

The following labels are candidate operational vocabulary, not accepted state transitions:

| Candidate state | Meaning to be confirmed |
|---|---|
| `PENDING` | Source mapping revision and source intent committed; Foundation delivery not yet confirmed |
| `DELIVERED` | Exact Foundation append receipt and exact primary read-back prove immutable content equality |
| `QUARANTINED` | A definite conflict, invalid envelope or policy/producer rejection requires controlled resolution; no automatic rewrite |
| `UNKNOWN` | Append or read-back outcome is ambiguous/incomplete; preserve ambiguity and reconcile the same identity |

D01 must determine whether these names and transitions are acceptable, what the caller may do while pending/unknown, how and when a mapping may be consumed by the Intake task host, who owns inspection/reconciliation, and what exact evidence authorizes resolution. No blind retry, replacement event ID, automatic release or silent promotion to delivered is allowed.

Until the accepted caller-visible contract exists, application code must not report a mapping write as fully Foundation-audited merely because the source transaction committed.

## 4. Exact decisions requested

### D02 — producer-specific immutable event and append mapping

D02 is asked to ACCEPT / ACCEPT-WITH-CONDITIONS / REJECT / DEFER each item:

1. **Producer/action/resource:** whether the exact source producer is the canonical `TIAApplication`, the candidate action is `tia.intake.payload_mapping.create`, and the resource is `tia_intake_payload_mapping_set`; preserve separation from the permission action `tia.intake.payload_mapping.write`.
2. **Immutable event identity:** select the source-owned transition identity, namespace/version and canonical preimage for a mapping-set revision. Explicitly state whether the mapping revision ID + version + source-intent ID participate; do not infer a final algorithm from this proposal.
3. **Immutable projection:** approve the minimized exact fields that define equality/conflict, including actor kind and principal/employee identity, exact organizational scope, parent signal/request versions, mapping-set revision, source/policy digest references, outcome and correlation. Do not copy payload contents or unrestricted free text into the audit event.
4. **Append receipt:** map Foundation `COMMITTED / REJECTED / UNKNOWN` outcomes to the exact typed Foundation API and receipt contract for this producer.
5. **Exact lookup:** map `FOUND_MATCH / FOUND_CONFLICT / NOT_FOUND_COMPLETE / UNKNOWN` to the authoritative primary-read API and completeness proof. Define what constitutes complete absence for the selected Foundation store.
6. **Transaction ownership:** confirm source transaction ownership for mapping + source intent, post-commit Foundation delivery, and whether any direct same-UoW append route is supported. The existing transaction-reference mismatch must be resolved, not assumed away.
7. **Retry/restart:** define same-identity retry, append-before-ack crash, read-back outage, duplicate, conflict and restart recovery. UNKNOWN remains unresolved until authoritative evidence exists.
8. **Producer isolation:** confirm that the Intake relay is a distinct producer adapter and does not reuse ToolBroker's fixed `tia.tool.invoke` action/outcome/policy implementation.

### D01 — operational UNKNOWN, quarantine and caller semantics

D01 is asked to ACCEPT / ACCEPT-WITH-CONDITIONS / REJECT / DEFER:

1. The exact owner and durable queue for Intake audit-delivery exceptions.
2. Severity, alert/escalation, service-level expectations and operator authority.
3. Authorized inspection and exact-scope access to source intent and Foundation read-back evidence.
4. Same-identity reconciliation procedure for UNKNOWN, including restart and repeated unavailable read-back.
5. Quarantine criteria and evidence required for release or closure.
6. Whether a mapping revision in PENDING or UNKNOWN may be read by any downstream task host; proposed safe default is **not consumable as verified mapping provenance until DELIVERED**.
7. Separation of source mapping outcome from audit-delivery outcome: an audit append failure must not silently rewrite the already committed mapping result, and a caller must be shown the exact pending/unknown state.
8. How this flow reuses existing governed incident/notification facilities, if accepted, rather than creating a parallel exception queue.

### Foundation + Architecture/Security — technical acceptance

Confirm:
- the authoritative PostgreSQL typed append and exact-primary-read implementation used by this producer;
- actor and full-scope trust provenance;
- source intent and Foundation event identity binding;
- transaction-reference ownership and connection/XID evidence;
- append-before-ack, read-back outage, complete-absence, conflict, concurrency and restart behavior;
- payload minimization, access control and no parallel audit store;
- whether the proposed source-outbox/post-commit-relay boundary is accepted for this cross-store workflow.

### D04 — retained metadata and lifecycle

Confirm the exact minimized Intake audit field allowlist, canonicalization/version and digest semantics, field bounds, retention, legal hold, deletion, historical read/export and stewardship. Do not infer acceptance from the ToolBroker-specific D04 decision.

## 5. Dependencies and ordering

The following gates are independent and must all be satisfied before the corresponding implementation step:

| Gate | Required evidence | What it does not imply |
|---|---|---|
| Owner | Existing approval to prepare this design; any later reserved decision | D05 disposition, permission activation or grant |
| D05 / EC-02 | Exact mapping-write permission semantics and authorization action | Catalogue definition or grant |
| D05 / EC-04 | Exact permission-definition lifecycle mapping | Owner activation or subject grant |
| D05 / EC-08 (or other exact class) | Exact business producer event/action/resource disposition | Producer implementation or successful audit delivery |
| D02 | Accepted Intake event identity, immutable projection, receipt, read-back and transaction mapping | D01 operational ownership or production acceptance |
| D01 | Accepted UNKNOWN/quarantine/reconciliation and caller-visible semantics | Foundation adapter correctness |
| D04 | Accepted field minimization and lifecycle | Authorization or delivery |
| Foundation + Architecture/Security | Accepted authoritative append/read-back and transaction boundary | DB2-L or TIA production gate closure |
| DB2-L / #1358 | Accepted persistence, schema, migration and operational controls | D05 or D01 approval |
| W1 / #521 and TIA Production / #455 | Their respective full gate acceptance | Implied by documentation or CI |

## 6. Implementation stop conditions

Do not implement the mapping writer, outbox schema, relay, audit producer or task-host verified-read enforcement until the relevant authorities have accepted the exact contracts above and the Owner has authorized the applicable implementation scope.

Even after design decisions:
- permission catalogue creation, activation, role mapping and individual grant remain separate governed operations;
- the proposed mapping-write permission does not authorize enqueue, model processing, evidence transfer, provider invocation, task execution, supplier communication or RFQ dispatch;
- concrete D03 `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` remain separate prerequisites;
- production migrations, persistent production writes, credentials, provider calls, paid usage, deployment, cutover and production release remain explicitly gated.

## 7. Current disposition

- **Prepared:** this D02/D01/Foundation/Architecture-Security decision packet.
- **Not decided:** producer-specific D02 event identity/projection/append/read-back/transaction contract; D01 UNKNOWN/quarantine/operational semantics; D04 Intake field lifecycle; Foundation/Architecture-Security implementation acceptance.
- **Not approved or performed:** permission catalogue registration/activation/grant, application code, outbox schema/relay, audit producer, migration, persistent write, provider invocation, external transfer, deployment or production activation.
- **Issue #2170:** remains OPEN/BLOCKED pending governance and independent production gates.
- **Runtime posture:** PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; D03 research remains manual-only.


## 8. Delegated D02/D01/D04 and technical disposition — 2026-12-26

The producer-specific D02 identity/projection/append/read-back/transaction decisions, D01 caller-visible state and operational ownership, and D04 minimization disposition are recorded in docs/implementation/TIA_INTAKE_MAPPING_DELEGATED_AUTHORITY_DECISIONS_2026-12-26.md. The accepted implementation shape is a source-owned TIA mapping+audit-intent transaction followed by post-commit Foundation typed append and exact primary read-back; it does not claim cross-store atomicity or reuse the ToolBroker-specific adapter. PENDING/DELIVERED/UNKNOWN/QUARANTINED remain separate delivery states, and only DELIVERED mappings may be consumed as verified provenance. D04 accepts the minimized metadata objective but selects no new retention period, numeric bounds, deletion or export rule. Foundation/Architecture-Security acceptance is an internal delegated technical disposition, not independent AD-040 assurance or production durability acceptance. Non-production implementation is authorized; production writes, migration application, cutover, credentials, provider use, external transfer, paid use and deployment remain gated.
