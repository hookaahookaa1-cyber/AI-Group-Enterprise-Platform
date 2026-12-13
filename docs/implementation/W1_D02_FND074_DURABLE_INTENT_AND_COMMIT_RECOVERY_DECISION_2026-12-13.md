# D02-W1-FND074-002 — Durable intent identity and commit recovery

**Date:** 2026-12-13  
**Authority:** D02 delegated technical decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Status:** ACCEPT-WITH-BOUNDS — design only; no schema/runtime authorization  
**Related:** D02 FND-074 transaction-bound typed append design; D04-W1-FND074-001; D01-W1-FND074-001; ARCHSEC-W1-FND074-001; D05-W1-FND074-001; Issue #521.

## 1. Problem found during re-review

A deterministic event ID derived only at the time of a provisioning attempt is insufficient if the immutable event content changes on a retry. The current service creates a random provisioning ID and uses a fresh `clock()` value for `created_at`. If a transaction definitely rolls back, a retry can generate a new provisioning ID and timestamp. If the event ID is kept stable but the resource ID or timestamp changes, the same event identity would refer to different immutable content. If the event ID changes, the same semantic intent can be duplicated.

The source currently has a unique `(blueprint_id, blueprint_version)` key, but the provisioning record and event are written only inside the main provisioning transaction. There is no durable pre-transaction source intent carrying stable identity and timestamp across rollback/restart.

## 2. Decision: durable source-owned intent record

Before the Company Factory provisioning transaction, create or exact-read one durable `CompanyProvisioningIntent` record keyed by `(blueprint_id, blueprint_version)`. This is an intent/identity record only; it is not a provisioning result, Company/Business registry record, approval decision or audit event.

The intent record must bind:
- Blueprint ID and exact positive version;
- exact approval request ID;
- authenticated Owner employee ID;
- exact Group/Company approval scope;
- opaque bounded correlation reference;
- deterministic provisioning ID and deterministic event ID;
- one immutable `intent_created_at` timestamp;
- finite state `PENDING` or `COMMITTED`.

The intent row is created in its own short, acknowledged source transaction before registry/provisioning writes. A lost acknowledgement during intent creation is resolved by exact unique-key read-back; no provisioning begins while intent creation is UNKNOWN.

A retry of the same intent key must match the existing approval request, actor, scope and correlation reference exactly and reuse the existing IDs and timestamp. A mismatch is CONFLICT/HOLD, not a new intent. A different approval request cannot silently take over a PENDING intent.

## 3. Stable identity derivation

Select a deterministic, versioned, domain-separated SHA-256 derivation over the canonical ordered tuple:

`["group.foundation", "company_factory.provision", 1, blueprint_id, blueprint_version]`

Canonical encoding is UTF-8 JSON array with `ensure_ascii=False`, no insignificant whitespace, fixed element order, integer version and no additional caller fields. The full 64-character lowercase SHA-256 hex digest is used with distinct prefixes:
- intent ID: `CFI-<digest>`;
- provisioning ID: `PRV-<digest>`;
- event ID: `audit:company-provisioning:v1:<digest>`.

The namespace and action provide domain separation. The raw Blueprint ID/version are not copied into the event ID or audit reason. The digest is a stable identifier, not an anonymization or secrecy guarantee.

For already committed legacy provisioning records, preserve their existing random IDs and event IDs. A read-only retry must never rewrite them or mint a second event. New intent records use the deterministic v1 derivation.

## 4. Timestamp and immutable-content stability

`intent_created_at` is assigned once when the durable intent row is first created and never regenerated on retry. The provisioning record's `created_at` and the aggregate `company_factory.provision` event's `occurred_at` use that exact persisted value. This timestamp represents the start of the approved provisioning intent, not a claim about legal formation or external launch.

The actor, approval scope, approval request, correlation reference, provisioning ID, event ID and timestamp are all bound by the durable intent record. The provisioning transaction must revalidate the exact Blueprint version and approval as still eligible; if that fails, no provisioning or audit row is written and the intent remains PENDING for Owner-led resolution. The implementation must not silently replace the approval or actor.

## 5. Provisioning transaction and staged receipt

The provisioning service's public synchronous `provision` operation must own the outermost Foundation SQLite transaction. If the connection is already inside a caller-owned transaction, the service fails closed before side effects with a fixed `CompanyProvisioningTransactionOwnershipError`. This is required because the current API returns a bare `CompanyProvisioningRecord`; it cannot safely represent an unresolved STAGED result to a caller whose outer transaction may later roll back.

The generic repository may continue supporting nested SAVEPOINT operations for other bounded uses. This FND-074 application service may not return a successful provisioning record from inside a caller-owned outer transaction.

Within the owned transaction:
1. Recheck the exact intent record, Blueprint snapshot/latest/DRAFT, Owner approval, actor and scope.
2. Create Company/Business rows where applicable, the provisioning record using the intent's stable ID/timestamp, and the one aggregate Foundation event with empty reason.
3. Append to the existing Foundation `audit_events` table in this same transaction and receive a typed STAGED receipt bound to the exact event ID/content and repository-issued transaction reference.
4. Update the intent row to COMMITTED in the same transaction only after all exact records and the staged audit append are present.
5. After the outer transaction exits, resolve the receipt by authoritative exact event-ID lookup and full immutable-field equality. A successful return requires COMMITTED.

The typed path must not write to `foundation_audit_contract_events` or any parallel table. It must not use standalone `append_audit_once` from inside the transaction.

## 6. Exact reconciliation tuple

The same-identity read-back after commit ambiguity must inspect:
- the durable CompanyProvisioningIntent row;
- the CompanyProvisioningRecord;
- every Company/Business registry row referenced by that record, distinguishing newly created rows from pre-existing Company rows;
- the exact Foundation audit event by event ID and full immutable-field equality.

Only all-record exact agreement can resolve to COMMITTED. Complete absence of all records after definite rollback resolves the provisioning transaction as REJECTED while retaining the PENDING intent for a same-identity retry. Any one-sided presence, mismatched row, event conflict or incomplete lookup remains UNKNOWN/CONFLICT/HOLD.

A cached in-memory repository model, filtered history list, fingerprint alone or empty read from an unverified connection is not exact proof.

## 7. D01 recovery alignment

- PENDING intent + all provisioning/registry/event rows completely absent after definite rollback: same-intent retry may proceed only with the exact same actor, approval, scope, correlation and IDs.
- COMMITTED intent + all referenced records and exact event found: return the original record; do not append again.
- PENDING intent with any partial provisioning/registry/event row: CONFLICT/HOLD.
- COMMITTED intent with missing/mismatched dependent records or event: CONFLICT/HOLD.
- Any lookup unavailable or transaction outcome ambiguous: UNKNOWN/NEEDS_RECONCILIATION; no retry or new identity.
- No automatic deletion, compensation, replay, intent takeover or approval replacement is introduced.

The D01 operational decision is updated by D01-W1-FND074-002. A durable incident queue and operator resolution interface remain separate work.

## 8. Conditions and non-authorization

Before implementation:
- D04 must validate the exact correlation-reference bound and confirm the timestamp/identity purpose.
- D05 must retain WITNESS_REQUIRED; the Foundation event does not satisfy witness proof.
- Architecture/Security must review the durable intent table, pre-transaction commit, same-transaction state transition, outermost ownership, all-record reconciliation and legacy compatibility.
- Owner approval is required for any actual production schema migration or production rollout.

This record authorizes no runtime code, schema migration, database migration, provider, witness bridge, production deployment, external outreach, paid usage or TIA activation. It is not W1 acceptance.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
