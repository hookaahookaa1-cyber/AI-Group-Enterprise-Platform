# W1 Foundation Audit, Outbox, Identity and Recovery Operations Runbook

**Status:** Draft provider-neutral operating procedure; not a production runbook or evidence of a completed restore drill  
**Owner gate:** Issue #521; operational/provider decisions remain with the Owner  
**Related contracts:** `PRODUCTION_INDEPENDENT_AUDIT_WITNESS_CONTRACT.md`, `INDEPENDENT_AUDIT_RECOVERY_SOURCE_CONTRACT.md`, `AUDIT_WITNESS_HISTORY_PROOF_CONTRACT.md`, `PRODUCTION_WORKLOAD_CREDENTIAL_ISSUER_VERIFIER_CONTRACT.md`, `AUDIT_ANCHOR_OPERATIONS_MONITORING_RECOVERY_CONTRACT.md`  
**Scope:** Group-wide reference procedures for audit/witness, outbox, workload identity, recovery and restore exceptions  
**Non-goals:** Selecting a production provider, defining numeric SLO/RTO/RPO/retention thresholds, authorizing live credentials, or enabling production operations

## 1. Current operating boundary

The current repository provides SQLite reference persistence, a local audit sink/outbox, an in-memory witness conformance double, local SQLite backup/restore utilities, Foundation identity/session primitives, and reference incident/recovery workflows.

These are engineering and test capabilities only. The internal inbox is a local reference capability; it does not change the following production gaps. The current environment does **not** establish:
- an independently durable production audit witness;
- an independent production recovery source;
- cryptographically authenticated production witness receipts or complete-history manifests;
- production anti-rollback checkpoint custody;
- a production credential signer/verifier or KMS/HSM custody;
- production alert delivery, on-call scheduling, or distributed replay/session durability;
- an approved production database, retention policy, RTO/RPO, or restore service.

The repository also includes a local Business-scoped SQLite internal notification inbox with personal/role-queue recipients and idempotent acknowledge/resolve actions. It can be composed with incident creation in a reference transaction, but it is not an external alert transport, pager, on-call rota, escalation service or delivery receipt. A local inbox status must not be reported as proof that an external responder was notified.



Accordingly, use this runbook for design review, reference exercises, and preparation only. Do not treat any procedure as authorization to operate production services.

## 2. Roles and separation of duties

Every incident or recovery action must identify distinct actors. A single person may not execute and independently approve the same high-impact remediation.

| Role | Responsibility | Prohibited combination |
|---|---|---|
| Incident coordinator | Opens/coordinates the incident, assigns owners, preserves timeline and status | Must not approve their own privileged remediation |
| Executor | Performs an explicitly authorized read, retry, quarantine, restore preparation or configuration action | Must not independently verify or approve their own evidence |
| Evidence custodian/submitter | Preserves bounded metadata, hashes, receipts and command results; submits the evidence package | Must not alter source records or certify their own evidence |
| Independent reviewer | Repeats verification, checks exact scope and compares evidence with independent sources | Must not be the executor for the same remediation |
| Owner decision-maker | Approves reserved decisions such as trust-root/key compromise response, restore cutover, epoch transition, destructive retention action or production reactivation | Must remain separate from preparation and evidence submission |

All actors require fresh Foundation authentication and the exact permission/scope for each operation. A prior incident assignment, Telegram pairing, workload credential, or task assignment does not itself grant permission. Authorization must be revalidated at the point of action.

## 3. Universal first-response checklist

When an audit, outbox, identity or recovery alarm is raised:

1. Open or link a platform incident in the correct Group/Company/Business scope. Record the affected service and the first observed time.
2. Classify the state as **healthy**, **degraded**, **integrity conflict**, **unknown outcome**, or **unavailable**. Do not collapse an unknown outcome into success or failure.
3. Stop or quarantine only the affected operation boundary. Operations requiring witnessed audit must fail closed when witness state is unavailable or unverifiable.
4. Preserve event/intent IDs, stream and sequence references, receipt/manifest/checkpoint identifiers, correlation IDs, bounded reason codes and timestamps.
5. Preserve relevant audit/outbox state before any retry, replay, restore or cleanup.
6. Do not copy raw task payloads, provider response bodies, credentials, tokens, private keys, secret aliases or confidential source documents into incident comments, logs or evidence packages.
7. Assign an executor and a different evidence reviewer. Obtain fresh authorization before every mutation.
8. Record all actions, results, approvals, rejected attempts and remaining uncertainty in the incident timeline.

**Never:** edit audit rows manually, delete a PREPARED intent to clear a queue, lower a trusted high-water mark, reuse a sequence, mint a new intent after a timeout, bypass replay protection, or switch to an in-memory test double as a fallback.

## 4. Witness outage or uncertain append outcome

### 4.1 Witness unavailable before prepare

- Mark witnessed-audit capability degraded/unavailable.
- Fail closed for operations that require witnessed audit; do not append locally and report a witnessed success.
- Capture the stable event/intent identity, expected stream head and bounded failure code.
- Retry only after service recovery, using the same event and intent identity and a fresh authorization check.
- If the witness remains unavailable, keep the operation pending/quarantined and escalate under the incident.

### 4.2 Prepare response lost or timed out

- Treat the result as **unknown**, not failed.
- Read the witness using the same stable intent ID.
- Compare the complete immutable envelope, stream, sequence, previous hash, event hash and scope.
- If the exact PREPARED intent exists, continue the existing recovery protocol only after the local state is independently checked.
- If no intent is verifiably found, do not allocate a new intent automatically. Follow the approved retry policy for the same identity.
- If the intent exists with different immutable content, quarantine the stream and open an integrity incident.

### 4.3 Finalize response lost or timed out

- Read the same intent ID and verify the exact state and receipt.
- If the witness confirms the same intent is COMMITTED, verify the receipt and reconcile the local outbox acknowledgement.
- If it remains PREPARED, use the existing recovery procedure with the same event identity after checking the local chain.
- If the witness cannot establish the state, keep the event unresolved and fail closed.
- Never create a second intent or mark the local event complete based only on a local hash.

## 5. Outbox pending, retry or dead-letter

1. Inspect the event using the exact authorized Business/stream scope and a bounded metadata-only view.
2. Confirm stable event ID, idempotency key, attempt/lease state, correlation ID and prior delivery result.
3. Determine whether the destination outcome is known, failed, or unknown. A timeout after a possible external effect is unknown.
4. For a known retryable failure, use the existing retry policy and same event/idempotency identity.
5. For a dead-letter event, preserve the original record and failure evidence. Do not edit its payload or reset attempts manually.
6. Require fresh authorization and the required independent reviewer/Owner approval before a governed replay or remediation.
7. After replay, verify one terminal outcome, no duplicate destination effect where destination evidence is available, and the resulting audit/outbox state.
8. Record the replay decision, reviewer, reason, original event ID and result in the incident evidence.

The current local outbox and reference relay do not establish production delivery guarantees or destination-side idempotency. If destination effect cannot be verified, keep the outcome unknown and do not blindly replay.

## 6. Recovery-source gap, manifest mismatch or history conflict

- Stop restore or chain-rebuild activity. Keep the affected stream isolated from append traffic.
- Preserve the local audit database, outbox, available backups, witness intents/heads, recovery-source exports and relevant manifests without overwriting them.
- Verify exact scope, stream, epoch, sequence range, counts, ordering, previous-hash links and terminal head using the approved independent verification material.
- Compare recovery-source records against witness history and the local chain. A digest or receipt alone is not a substitute for complete event metadata.
- Classify missing records, omitted pages, duplicate/reordered entries, stale manifests, invalid receipts, scope mismatches or lower checkpoints as integrity incidents.
- Do not truncate, skip, rewrite or synthesize missing events. Do not lower a previously trusted checkpoint.
- Require an independent reviewer to reproduce the verification and an Owner decision for any reserved recovery, epoch transition or restore-cutover action.
- If complete and authentic history cannot be proven, quarantine the stream and preserve evidence; do not resume append operations.

The proposed witness history-proof extension is not yet an approved runtime API. Until it is reviewed and implemented, do not claim that the current five-operation witness port proves committed-history completeness or cryptographic receipt authenticity.

## 7. Workload credential, replay or revocation incident

- Treat issuer, verifier, registration, replay-store, Foundation authorization or required audit-sink unavailability as authentication failure for affected protected operations.
- For a suspected compromised or revoked workload, use the authorized registration/session revocation workflow; verify that subsequent requests are denied.
- Do not disable replay checks, widen scope, fall back to a human Owner session, use a shared static key, or accept a test fake.
- Preserve only bounded principal, issuer/key identifier where safe, correlation ID, credential ID reference, timestamps and reason codes. Never log bearer tokens or key material.
- For an unknown credential-issuance outcome, do not blindly mint another credential. The current `InternalWorkloadCredentialIssuer.issue(...)` port lacks the stable request/reconciliation operation required by the production contract; keep the issuance unresolved and escalate until an approved issuer reconciliation interface exists.
- Key compromise, trust-root change, key retirement, or emergency revocation requires the separately authorized security/Owner procedure and independent evidence review.

## 8. Backup, restore and rollback procedure

The local `SQLiteBackupManager` is a reference utility only. The following sequence is a preparation checklist, not permission to restore a production database.

1. Obtain the approved restore authority and identify the exact Group, database, backup identity and recovery objective.
2. Preserve the source database and backup immutably; do not overwrite the only available copy.
3. Verify backup file identity, expected checksum and database integrity in an isolated environment.
4. Retrieve the independent witness history and recovery-source records from their separate trust domains, where implemented.
5. Verify manifest completeness, receipt authenticity, monotonic checkpoint, event ordering and full chain continuity.
6. Compare local restored state, outbox/inbox markers, witness state and recovery-source history. Classify any gap or rollback conflict.
7. Rebuild only from complete, verified recovery metadata; preserve original event IDs and canonical bytes.
8. Have an independent reviewer repeat the checks and attach the verification result to the incident.
9. Obtain the Owner's explicit restore/cutover decision before any restored service is allowed to accept writes.
10. After cutover, verify health, no duplicate/lost terminal events, audit continuity, replay protection and the approved monitoring/alert path.

A local SHA-256 checksum and SQLite `integrity_check` prove file integrity relative to the expected checksum; they do not prove freshness, independent retention, production durability or that the backup is the newest trusted state.

## 9. Closure criteria

An incident may be proposed for closure only when:

- the affected operation is in a known terminal state or explicitly remains quarantined with an accepted residual risk;
- all relevant event/intent/receipt/manifest/checkpoint identities are recorded;
- independent verification has been completed by a different authorized reviewer;
- no sequence gap, duplicate, scope mismatch, unverified receipt or rollback conflict is concealed;
- required replay/recovery/restore approvals and audit events are present;
- the incident record contains the evidence, actions, decision, residual limitations and follow-up owner;
- monitoring and escalation are restored or the degraded state is explicitly accepted by the authorized decision-maker.

No automatic healthy check, successful local commit, or successful test run closes an incident by itself.

## 10. Required operational exercises before W1/W6 acceptance

The runbook is not operationally accepted until the approved environment demonstrates and records:

1. Witness outage before prepare and recovery after service return.
2. Lost prepare and finalize responses resolved by the same intent identity.
3. Duplicate and conflicting append attempts.
4. Outbox lease expiry, retry and dead-letter review with independent approval.
5. Recovery-source omission, truncation, stale manifest and receipt-verification failure.
6. Local database rollback while independent witness/checkpoint/recovery evidence remains intact.
7. Workload replay-store outage, session revocation and unknown credential-issuance outcome.
8. Backup restore, complete-history verification, independent review and controlled cutover.
9. Alert delivery, escalation, evidence preservation and operator handoff.
10. Credential/key revocation and recovery under the approved trust policy.

For each exercise record exact code/adapter versions, environment, actor roles, test/run IDs, observed results, recovery duration, data loss/duplication outcome, residual risks and reviewer/Owner acceptance. Numeric thresholds such as RTO, RPO, retention, alert age and retry budgets remain TBD until risk-based policy and Owner approval; do not invent defaults.

## 11. Open decisions and explicit non-authorization

The following remain separate Owner decisions: production persistence and cross-database atomicity; witness and recovery-source failure domains; trust-root/signing algorithms and KMS/HSM custody; retention/legal hold/deletion; backup frequency and independent backup domain; RTO/RPO/SLO and alert thresholds; operator/on-call ownership; and production cutover.

This draft does not select or procure providers, grant permissions, create credentials, authorize paid services, transfer confidential data, enable production schedules/webhooks, or close Issue #521, W1, W6, W7 or Phase 6.



## 12. Current reference evidence boundary — 2026-12-04

PRs #814–#830 now provide reference-only History-Proof and recovery semantics: canonicalization/signature primitives; signed manifest/page/receipt verification; delegated key and epoch validation; recovery package/write-receipt verification; restore-state assessment; recovery-write outcome resolution; test-only crash/snapshot injection; and signed monotonic checkpoint lineage.

These changes do not change this runbook's operating restrictions:

- The History-Proof extension remains separate from the existing five-operation append-witness runtime port; no runtime bridge to Foundation audit_events or TIA relays is enabled.
- The recovery-source reference model currently uses PreparedGroupToolAuditEvent, not Foundation AuditEvent.
- No independent durable witness, recovery source or checkpoint service; separate administrative/failure domain; production trust-root/key custody; retention/restore service; external alert delivery; on-call ownership; or completed restore drill has been evidenced.
- A signed DURABLE receipt authenticates the recovery source's assertion, not physical durability or independent administration.
- Restore-state classification and signed checkpoint verification do not authorize restore, lower a trusted checkpoint, or release append. Preserve the existing append-blocked/fail-closed rule pending a separately authorized recovery decision.

The latest exact PR #830 reference evidence is 139 focused Audit Witness Conformance tests and 976 Final Enterprise Batch tests passed. This is not operational acceptance. W1/#521, Phase 6/#455 and Group W7 remain open/gated; no production cutover or TIA production integration is authorized.

