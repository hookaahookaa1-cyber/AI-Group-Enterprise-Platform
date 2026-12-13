# ARCHSEC-W1-FND074-001 — Internal challenge of the transaction-bound append design

**Date:** 2026-12-13  
**Authority:** Owner-delegated internal Architecture/Security decision-surrogate under DEC-GROUP-003 and DEC-W1-001  
**Reviewed artifacts:** D02 FND-074 transaction-bound append design; D04-W1-FND074-001; D01-W1-FND074-001; D05-W1-FND074-001  
**Status:** ACCEPT-WITH-CONDITIONS — design direction only; runtime integration NOT AUTHORIZED  
**Review type:** Internal adversarial review, not independent assurance or certification.

## 1. Findings accepted for design

1. **Source boundary:** FND-074 is one aggregate EC-07 provisioning event, distinct from EC-03 approval and EC-06 Company/Business registry events. No event-family collapse is accepted.
2. **Actor/scope:** The authenticated Owner employee ID and exact approval Group/Company scope are the source facts. The Owner principal ID, role label, or inferred scope must not substitute.
3. **Transaction ownership:** A typed append inside the active Company Factory transaction must be STAGED. Only the outermost owner can resolve COMMITTED/REJECTED/UNKNOWN. A nested SAVEPOINT release is not commit proof.
4. **Same system of record:** The typed receipt must bind the existing Foundation audit row in the same transaction as the registry/provisioning rows. A second contract table or parallel audit stream would create a false dual-system-of-record condition and is rejected.
5. **Identity:** The existing `(blueprint_id, blueprint_version)` intent key is the correct source identity basis. Random event identity generated independently on each attempt is rejected. D04 permits only those two inputs for a domain-separated deterministic derivation; D02 still must specify the exact algorithm/encoding and test it.
6. **Minimization:** Empty reason is accepted for this event. The provisioning record already stores Blueprint/approval references; repeating them in free-form audit reason is unnecessary. Correlation ID remains an opaque reference with its caller/size boundary still to be proven.
7. **Unknown handling:** D01's same-identity, both-record exact reconciliation and no-blind-retry rule is accepted. One-sided presence or mismatch is an integrity conflict and remains held.
8. **Witness boundary:** D05's WITNESS_REQUIRED classification remains separate from Foundation append completion. No live witness mapping is inferred.

## 2. Blocking implementation conditions

Runtime producer integration remains blocked until all of the following are demonstrated in the bounded SQLite reference path:

- Correct the known generic adapter gaps: begin/lock failure must not become REJECTED without absence proof; caller-transaction append failure must retain a resolvable owner reference; staged resolution must recover after adapter/process restart; FOUND_CONFLICT must remain distinct; transaction references must be bound to the actual UoW/connection; exact absence must be authoritative.
- Integrate with the existing `audit_events` table and transaction; do not write the standalone `foundation_audit_contract_events` table as a second system of record.
- Implement deterministic provisioning/event identity from the approved intent key while preserving read-only compatibility for already committed records.
- Compare the complete immutable event on exact read-back, not only the fingerprint.
- Prove append rejection, append-then-error, outer rollback, successful COMMIT/lost acknowledgement, process-kill/restart, exact match, exact absence, conflict and unavailable lookup.
- Prove nested savepoint success cannot be mistaken for outer COMMITTED and nested failure does not poison unrelated outer work.
- Verify correlation ID source and bounds; do not accept unbounded caller text into the typed envelope.
- Keep WITNESS_REQUIRED visibly incomplete until a separately governed witness bridge and independent failure-domain evidence exist.

## 3. Threats and failure modes challenged

- **New-ID replay:** a fresh UUID on retry can create a second semantic event. Rejected.
- **Staged-as-committed:** a savepoint release or successful insert before outer commit is not commit evidence. Rejected.
- **Lost commit acknowledgement:** must remain UNKNOWN until same-identity authoritative exact read-back. Rejected if converted to REJECTED based only on exception class.
- **Content substitution:** same ID with changed actor/scope/action/resource/outcome/time/correlation is CONFLICT, not duplicate success.
- **False absence:** a filtered history query, stale cache, active transaction snapshot or incomplete enumeration cannot establish NOT_FOUND_COMPLETE.
- **Common-mode recovery:** local SQLite file reopen does not prove independent witness durability, anti-rollback or production restore.
- **Witness conflation:** Foundation append receipt is not a witness receipt and does not close the WITNESS_REQUIRED policy.
- **Scope widening:** do not parse opaque Group/Company strings to infer ancestry; use the exact approval scope.
- **Data leakage:** no rationale, Blueprint names, evidence contents, secrets, raw exceptions or request payloads in audit fields.

## 4. Disposition

The source-specific design direction is accepted for continued bounded reference-adapter planning. The listed conditions are mandatory before runtime producer integration. This review does not certify the implementation, provide independent assurance, select a production database/provider, approve a witness bridge, or accept W1.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
