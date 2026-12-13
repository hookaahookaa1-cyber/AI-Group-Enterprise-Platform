# W1 D02 — FND-074 transaction-bound typed append design decision

**Date:** 2026-12-13  
**Authority:** D02 delegated technical decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and the Owner's integrated execution delegation  
**Status:** ACCEPT-WITH-BOUNDS — source-specific reference design and implementation planning only  
**Related:** FND-074; D05-W1-FND074-001; D02-W1-FOUNDATION-APPEND-ACK; D04 records minimization; D01 UNKNOWN/reconciliation; Issue #521.

## 1. Decision and scope

Adopt the source-specific transaction-bound receipt design in this record as the target for the FND-074 Company Factory reference path, subject to the conditions below.

This decision is separate from PR #1432's standalone synchronous authorization append operation. FND-074's registry, provisioning record and audit event are one transaction-owned semantic operation. The standalone `append_audit_once` path must not be called from the active caller-owned Company Factory transaction and must not be treated as a substitute for a staged receipt.

This decision authorizes continued design and a bounded SQLite reference-adapter implementation proposal after the listed conditions are closed. It does not authorize a production migration/provider, a live witness bridge, a change to D05 eligibility, or phase acceptance.

## 2. Revalidated source facts

The inspected `CompanyProvisioningApplicationService.provision` path:
- requires the Foundation, Blueprint and provisioning repositories to share the exact same SQLite connection object;
- resolves prior committed intent by the existing unique key `(blueprint_id, blueprint_version)` and checks same `approval_request_id`;
- rechecks the exact Blueprint snapshot/latest/DRAFT and Owner approval inside `foundation.repository.transaction()`;
- writes Company/Business rows where applicable, the `CompanyProvisioningRecord`, then the Foundation `AuditEvent`;
- uses action `company_factory.provision`, resource type `company_provisioning`, resource ID equal to the provisioning record ID, exact Group/Company approval scope, actor equal to the authenticated Owner employee ID, outcome `registered_planned`, source timestamp and caller-supplied correlation ID;
- currently uses a random provisioning record ID and derives the event ID from that output ID; the event's `reason` includes Blueprint ID/version and approval request ID;
- has local SQLite tests for append rejection, append-then-error rollback, nested SAVEPOINT isolation, same-approval retry, fresh file-backed composition and successful COMMIT followed by lost acknowledgement. These are reference-adapter tests, not independent durability or process-kill evidence.

D05-W1-FND074-001 remains the exact policy disposition: the aggregate provisioning event is WITNESS_REQUIRED for future implementation. It remains distinct from EC-03 Owner approval and EC-06 Company/Business registry creation events. `registered_planned` is not legal formation, workforce assignment, permission grant, deployment, spend or launch.

## 3. Source-specific immutable event boundary

The target event remains exactly one aggregate `company_factory.provision` event, with the following source mapping:

| Field | Accepted source mapping for this design |
|---|---|
| source system | `group.foundation` |
| producer event name / action | fixed `company_factory.provision` |
| actor reference | authenticated Owner employee ID returned by `_require_owner_context`; not the Owner principal ID from the approval record |
| actor kind | `EMPLOYEE` |
| scope reference | exact approval scope: `group:<group_id>` or `company:<company_id>`; no inference or widening |
| resource type | fixed `company_provisioning` |
| resource ID | exact CompanyProvisioningRecord ID |
| outcome | fixed `registered_planned` |
| occurrence time | exact `created_at` persisted in the provisioning record |
| correlation | the exact caller-supplied provisioning correlation reference, subject to D04 bounds |
| policy class reference | exact D05 EC-07 / FND-074 reference |
| reason | empty; no free-form rationale or repeated Blueprint/approval identifiers |

The provisioning record remains the system of record for Blueprint ID/version and approval request ID. Those identifiers must not be copied into `reason` or other unrestricted audit text. No raw payload, evidence contents, approval rationale or secret enters the event.

The field map is specific to FND-074. It does not define a universal Foundation envelope or alter any other producer.

## 4. Stable semantic identity

The existing unique business-intent key `(blueprint_id, blueprint_version)` remains authoritative. A random provisioning ID generated only inside a transaction is not sufficient as the sole source of the event identity across a retry whose prior transaction definitely rolled back.

Before a runtime migration, D02/D04 must select and test one deterministic, versioned, domain-separated derivation from that exact intent key for the provisioning record ID and corresponding event ID. The derivation must:
- produce the same IDs for the same Blueprint ID/version across retries, adapter/process restart and code composition;
- produce different IDs for different Blueprint versions and source namespaces;
- avoid embedding raw Blueprint, approval or actor values in the persisted event ID;
- preserve existing committed record IDs on read-only retry; no existing record is rewritten;
- be collision-resistant under a documented canonical encoding and versioned namespace.

No hash/UUID algorithm, namespace, preimage encoding or collision parameter is selected by this decision. Those are D04/D02 implementation inputs and require explicit review. The approval request ID remains the authorization binding, not the idempotency key.

## 5. Transaction-bound receipt lifecycle

The typed append must write to the same authoritative Foundation `audit_events` table and the same database transaction as the Company/Business and provisioning rows. It must not write a parallel second audit system of record.

Required semantics:
1. Before append, construct the exact source identity and canonical immutable envelope for this one event.
2. When the Company Factory repository owns the active transaction, append returns a typed `STAGED` receipt bound to the exact source identity, immutable content and repository-issued transaction reference. It must not report `COMMITTED` from inside the transaction.
3. Only the outermost transaction owner resolves the receipt:
   - successful, acknowledged commit plus exact same-event confirmation → `COMMITTED`;
   - authoritative, definite rollback / complete absence → `REJECTED`;
   - commit/connection/process ambiguity, unavailable lookup or unclear ownership → `UNKNOWN`;
   - same identity with changed immutable content → distinct `CONFLICT`, never ordinary rejection.
4. A nested SAVEPOINT release is not an outer COMMIT and cannot resolve the receipt to `COMMITTED`.
5. If the transaction outcome is ambiguous, exact lookup occurs only after the original transaction has ended, using the authoritative source and the same stable identity. A fingerprint accelerates comparison but does not replace full immutable-field equality.
6. A retry may use only the same stable intent/event identity. It must not mint a new identity to escape UNKNOWN or conflict.
7. The append receipt and transaction reference must be bound to the actual repository/UoW owner and same connection. A caller-supplied arbitrary string is not, by itself, proof of ownership.

The existing `FoundationAuditAppendPort` SQLite adapter uses a separate contract table. It is not the FND-074 target adapter unless it is explicitly adapted to the same Foundation audit system of record and transaction owner. No duplicate audit table or parallel event is authorized.

## 6. Exact-event read-back and reconciliation

The exact read contract must query the authoritative Foundation audit table by exact event ID and compare all immutable event fields, including actor, action, resource type/ID, exact scope, outcome, reason representation, timestamp and correlation. The expected source identity must be bound to the same row.

- `FOUND_MATCH`: exactly one stored event exists and all immutable fields match.
- `FOUND_CONFLICT`: the event ID exists with any immutable mismatch or duplicate/ambiguous identity.
- `NOT_FOUND_COMPLETE`: authoritative exact-key absence is proven after the transaction has ended under the adapter's declared consistency boundary.
- `UNKNOWN`: connection unavailable, transaction still active, source authority/completeness unclear, or lookup result ambiguous.

A filtered history list or empty cached/read-model result is not exact-event proof. For local SQLite reference tests, the unique event ID key and authoritative same-database connection may support bounded exact absence. This does not transfer to a remote/replicated production adapter without its own primary/consistency/completeness evidence.

## 7. D01 operational UNKNOWN posture

If the transaction owner cannot establish COMMITTED or definite REJECTED:
- return/record the operation as UNKNOWN / NEEDS_RECONCILIATION; do not report provisioning success as committed;
- preserve the original `(blueprint_id, blueprint_version)`, approval request ID and deterministic event identity;
- do not automatically re-run provisioning, generate a new provisioning ID/event ID, or create additional Company/Business rows;
- reconcile the provisioning record and exact Foundation audit event by their same stable identity;
- exact matching provisioning + event records resolve to the original committed result;
- complete absence of both records after a definite rollback permits a same-intent retry under the existing approval/version checks;
- one-sided presence, identity/content conflict, or incomplete lookup remains held for Owner-authorized investigation; no automatic repair, delete, compensation, witness release or replay is inferred.

This is a fail-closed operational decision, not an implementation of a durable incident queue, alert delivery, independent witness or operator console. Those remain separate D01/W1 work.

## 8. Reference-adapter conformance gaps that must be corrected

The current `W1_D02_SQLITE_FOUNDATION_AUDIT_REFERENCE_ADAPTER_CONFORMANCE_REVIEW_2026-12-10.md` records gaps that remain binding for the generic reference adapter:
- transaction-begin failure cannot be labelled REJECTED without complete exact absence proof; use UNKNOWN;
- append failure inside a caller-owned transaction must preserve enough transaction-owner reference to resolve after the outer transaction;
- staged receipt recovery must not depend solely on process-local bookkeeping if restart recovery is claimed;
- FOUND_CONFLICT must remain distinct through staged resolution;
- transaction references must be tied to the actual UoW/connection composition;
- NOT_FOUND_COMPLETE must be justified by adapter-specific authoritative lookup evidence.

The SQLite adapter must remain explicitly reference-only. Fixing these gaps does not establish production durability or independent witness behavior.

## 9. Cross-domain conditions and implementation gate

| Domain | Required bounded disposition before runtime producer integration |
|---|---|
| D04 | **Bounded decision recorded:** D04-W1-FND074-001 approves the exact field treatment, empty reason and use of `blueprint_id` + `blueprint_version` as identity-derivation inputs. Correlation caller/size boundary and general records lifecycle remain open. |
| D05 | **Existing decision remains binding:** D05-W1-FND074-001 confirms EC-07, exact actor/resource/scope/outcome mapping and WITNESS_REQUIRED; no live witness mapping is implied. |
| D01 | **Bounded decision recorded:** D01-W1-FND074-001 adopts UNKNOWN/NEEDS_RECONCILIATION, same-identity exact reconciliation and no-blind-retry. Durable incident/reconciliation runtime remains open. |
| Architecture/Security | **Internal challenge recorded:** ARCHSEC-W1-FND074-001 accepts the design direction for continued reference planning and blocks producer runtime integration until the adapter, restart, exact-read and correlation conditions are proven. This is not independent assurance. |
| Owner / phase governance | Owner retains W1 acceptance and any production/witness/provider/deployment decision. This record is not Owner acceptance. |

## 10. Non-authorization and next work

This design decision does not:
- change runtime code, database schema or migration;
- implement the Foundation-to-witness bridge for this WITNESS_REQUIRED class;
- select a production database, provider, key custody or independent audit service;
- authorize production migration, external communication, paid usage, deployment or TIA activation;
- close FND-074, global D02, D05, W1/#521 or any phase gate.

**Next bounded work:** correct and test the generic SQLite reference-adapter gaps in a reference-only change. Then revalidate the same-system-of-record integration design and obtain a fresh internal Architecture/Security review of the tested adapter before FND-074 producer runtime integration.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.


## 11. Durable intent and outermost transaction amendment

The earlier deterministic-identity direction is superseded by D02-W1-FND074-002. A deterministic digest alone does not stabilize the event timestamp or other immutable content across a definite rollback/retry. FND-074 now requires a durable source-owned CompanyProvisioningIntent keyed by `(blueprint_id, blueprint_version)`, created and acknowledged before the provisioning transaction. It binds exact approval request, actor, scope, correlation reference, deterministic provisioning/event IDs and one immutable intent timestamp.

The provisioning service's synchronous public method must own the outermost transaction and reject invocation inside a caller-owned transaction before side effects. The main transaction atomically writes Company/Business rows, provisioning record, same-table Foundation event and intent state COMMITTED. Exact recovery compares the intent, provisioning record, all referenced Company/Business rows and exact event. See:
- `W1_D02_FND074_DURABLE_INTENT_AND_COMMIT_RECOVERY_DECISION_2026-12-13.md`
- `D04_W1_FND074_CORRELATION_AND_INTENT_TIMESTAMP_DECISION_2026-12-13.md`
- `D01_W1_FND074_DURABLE_INTENT_RECONCILIATION_DECISION_2026-12-13.md`
- `ARCHSEC_W1_FND074_DURABLE_INTENT_APPEND_REVIEW_2026-12-13.md`

These are design decisions only. They authorize no schema or runtime change. The outermost ownership and durable intent requirements are mandatory before implementation.
