# W1 A7 — Historical audit read and access-history reconciliation

**Date:** 2026-12-07  
**Status:** DESIGN BASELINE PRESENT / POLICY AND PROOF OPEN  
**Scope:** Bounded current-branch inspection of FoundationApplication audit-history facade, AuditEvent/repository contract, SQLite implementation, access tests, D05 EC-05 decision, D02 EC-05 review/test plan, and existing GAP-07/history-proof reviews.  
**Authority boundary:** Documentation/source reconciliation only. No runtime implementation, permission/grant, schema/API, provider, trust root/key, retention/legal, export, restore, deployment or production action is authorized.

## 1. Executive disposition

The current application has an Owner-gated audit-history entry point:
- `FoundationApplication.audit_history_as_owner(context, ...)` validates a trusted employee context.
- It checks whether the authenticated principal is the enrolled Owner.
- It appends a Foundation `AuditEvent` with action `audit_history.read`, resource type `audit_history`, fixed scope key `governance:audit`, actor employee ID, and allowed/denied outcome.
- A non-Owner receives `AccessDeniedError`; an Owner receives the result of the repository query.
- The audit event is appended before the query is executed.

This is useful request/access-attempt evidence, but it is not a complete historical-read authorization or proof contract. The current entry point records neither a declared purpose nor the actual filter set. Its audit resource ID is the requested `resource_id` or `*`; it does not bind `correlation_id` or `resource_type`. The fixed scope key is not an exact Group/Company/Business scope binding. The application query delegates to the Foundation repository's filtered listing, which has no bounded pagination, cursor, snapshot token, high-water mark, expected count, or terminal completeness proof.

The direct `audit_history(...)` method is also present on the application object without the Owner/trusted-context wrapper. The inspected code does not establish whether that internal method is reachable through an externally exposed service/API boundary. Do not treat its presence as proof of an external bypass; do require an exhaustive reachable-call-site review before any security conclusion or implementation change.

No general audit-history export/download API was found in the inspected application facade. D05 EC-05 expressly says the `audit_history.read` family does not imply every storage read, export or download is exposed or audited. Do not invent an export producer or permission.

**A7 disposition: DESIGN BASELINE PRESENT / POLICY AND PROOF OPEN.** Owner-only access and a read-attempt event exist, but least-privilege purpose/scope/filter attribution, complete snapshot enumeration, export governance, and records/retention decisions remain unproven.

## 2. Exact source findings

### 2.1 Owner-gated application method

Source: `src/group_foundation/application.py`, `audit_history_as_owner`.

Observed sequence:
1. `_trusted_employee_id(context)` validates/derives the trusted employee identity.
2. Principal identity is compared with `self.access.owner_id`.
3. A new `AuditEvent` is appended:
   - action: `audit_history.read`
   - resource type: `audit_history`
   - resource ID: supplied `resource_id`, otherwise `*`
   - scope key: fixed `governance:audit`
   - actor: trusted employee ID
   - outcome: `allowed` or `denied`
   - reason: fixed denial explanation for non-Owner; empty for allowed.
4. A non-Owner is denied.
5. An Owner receives `audit_history(correlation_id, resource_type, resource_id)`.

Implications:
- Existing Owner-only gating is a coarse current implementation rule, not a final least-privilege policy decision.
- The audit event does not include declared purpose, correlation filter, resource-type filter, snapshot identity, cursor/page, result count, export identity or output digest.
- The fixed `governance:audit` scope string does not prove exact Group/Company/Business scope. Foundation `scope_key` is opaque and must not be parsed or reinterpreted.
- The access attempt is appended before query execution. If the query fails, an allowed access-attempt record may exist without a successful complete result. It must not be read as proof that results were delivered or complete.
- Because the query may filter by resource type/resource ID/correlation, the read-attempt event may not appear in the returned filtered result even though it was appended to the underlying audit store.

### 2.2 Direct query method and repository contract

Source: `FoundationApplication.audit_history`, `RegistryRepository.list_audit_events`.

The direct query method accepts only optional `correlation_id`, `resource_type` and `resource_id`, then delegates to `repository.list_audit_events`.

The repository protocol exposes only those three optional filters. It has no:
- event-ID or exact scope filter;
- bounded page size or limit;
- opaque cursor;
- immutable snapshot token;
- high-water mark or stable sequence;
- declared expected count/page count;
- terminal completeness assertion;
- explicit PARTIAL/UNKNOWN/CONFLICT result.

The in-memory implementation sorts by `occurred_at`. SQLite uses `ORDER BY occurred_at, rowid`. Neither is an approved stable cross-store pagination boundary; SQLite rowid is an implementation detail, not an event sequence. The current list operation is a filtered query convenience, not a complete-history enumeration contract.

### 2.3 Current access test evidence

Inspected `tests/test_trusted_identity.py`:
- non-Owner audit-history access is denied and a `audit_history.read` denied event is recorded;
- Owner audit-history access is allowed and an allowed event is recorded;
- a focused append-failure test replaces the non-Owner denial with the sink's RuntimeError when recording `audit_history.read` fails.

Inspected `tests/test_audit_history.py`:
- correlation/resource filters compose;
- a correlation query reconstructs several records;
- filtered history survives SQLite database reopen;
- an unknown correlation returns an empty tuple.

These tests show the current behavior of the reference adapters. They do not establish complete enumeration, stable pagination, purpose attribution, export governance, exact-scope authorization, independent history durability, or production behavior. Tests were inspected, not run in this increment.

## 3. Access event versus history proof

D05-W1-EC05-001 approves `audit_history.read` as a bounded policy event family, including allowed and denied outcomes. The decision explicitly states:
- these event families do not prove every internal read/export/download is exposed or audited;
- `audit_history.read` is a request/access event, not proof the returned history is complete, independently durable or fully enumerated;
- partial/unavailable history remains UNKNOWN / NOT_PROVABLE;
- no historical-read permission, download/export permission, schema/API, witness requirement, provider/topology, retention period, legal hold or deletion rule is approved by that decision.

Keep these records and proofs distinct:
1. the access-attempt event (`audit_history.read`);
2. the Foundation AuditEvent records being queried;
3. any future immutable history manifest/page/cursor/terminal proof;
4. any future export job, artifact, receipt or download event;
5. separate Group Tool witness records and independent recovery-source records.

Do not conflate a successful access check with complete-history proof, or a witness receipt with a full event inventory. GAP-07/history-proof work remains a separate completeness layer.

## 4. Existing design requirements and unresolved policy

The existing D02 EC-05/EC-12 review/test plan specifies that history reads must be:
- snapshot-pinned;
- bounded;
- bound to exact scope, filter and cursor;
- strictly ordered;
- terminally complete.

Missing inventory/count/high-water, cursor or terminal proof must be UNKNOWN / NOT_PROVABLE. It also lists exact-scope mismatch/untrusted filter/snapshot fields as denied without record/count leakage, page gaps/duplicates/out-of-order/repeated cursor as UNKNOWN, and concurrent append after a pinned high-water as excluded from that immutable snapshot.

The existing history-proof first-pass review requires an immutable manifest snapshot at a defined committed high-water; later appends must not change the manifest's page set or cursor interpretation. Cursors should be opaque and stable for the manifest lifetime; retries of a cursor should return the same logical page or a verifiable equivalent. It also calls out trust bootstrap, key-revocation semantics, exact scope binding, proof export access, retention, deletion/legal hold and access logging as unresolved design questions.

These are review requirements/proposals, not an approved runtime API or provider selection.

### 4.1 Proposed A7 policy/evidence dimensions (not approved)

| Dimension | Required question/evidence | Current status |
|---|---|---|
| Principal | Which trusted human/workload roles may inspect which historical event classes and scopes? Is Owner-only temporary, or the final rule? | Current Owner-only method exists; final least-privilege policy OPEN |
| Purpose | Which bounded purposes justify history inspection, and how is purpose attributed without free-text overcollection? | Not represented by current method/event; OPEN |
| Exact scope | How is Group/Company/Business ancestry resolved from authoritative source records, without parsing opaque scope_key? | Current fixed governance:audit value is not exact scope; OPEN |
| Filters | Which event-class/action/resource/time/correlation filters are allowed and bound to the access event/manifest? | Only correlation/resource_type/resource_id filters exist; not logged as a complete request |
| Completeness | How are manifest snapshot, high-water, counts, pages, stable cursor, gaps/duplicates and terminal proof established? | Not implemented by Foundation list contract; GAP-07 OPEN |
| Export | Is export required; who may create/retrieve it; how are purpose, exact scope, fields, destination, expiry, receipt and access logged? | No general export API observed; policy/producer not approved |
| Records lifecycle | What classification, retention, legal hold, deletion and disposal rules apply to events and proof/export artifacts? | OPEN; no numeric value inferred |
| Failure semantics | What does caller receive if access is denied but denial audit append fails, or an allowed read is logged but query/proof fails? | Denial replacement is characterized; complete result-state contract OPEN |
| Operational evidence | Who reviews suspicious/bulk history access and incomplete/unknown history, and how is acknowledgement distinguished from delivery? | Ownership/runbook evidence OPEN |

Purpose attribution should be bounded and structured only after D05/Owner policy direction; do not add arbitrary free text or expose commercially sensitive search terms unnecessarily. Export is a distinct operation from read and must not be silently treated as already available.

## 5. Required A7 conformance evidence before closure

1. **Reachable call-site census:** enumerate all application/service/API routes that can invoke `audit_history` or `audit_history_as_owner`; prove no unauthenticated or weaker path is externally reachable. Keep internal query helpers distinct from trusted application access boundaries.
2. **Authorization matrix:** exact actor/principal class, event-class coverage, exact Group/Company/Business scope, permitted purpose, allowed filters, denied filters and cross-scope negative cases. Reconcile with group-wide commercial knowledge sharing: this policy governs historical audit records, not routine commercial knowledge reads.
3. **Attribution:** verify the read-attempt evidence binds actor, purpose code, exact scope, event classes/filters, request/correlation ID and decision. Minimize values; do not duplicate returned event content into the access event.
4. **Denial preservation:** inject audit append rejection, append-committed/lost-ack and unavailable exception handling for non-Owner denial. Caller-facing denial must remain denial; append failure must be separately observable and never fail open. Resolve A10/D01 failure-channel dependency without creating a parallel queue.
5. **Allowed-read failures:** append succeeds but query fails; query succeeds but proof verification fails; permission revoked during pagination; underlying store unavailable; retention gap. Caller must not receive a false complete/success result.
6. **Snapshot/pagination:** immutable committed high-water; bounded page size; cursor bound to exact manifest/scope/filter; stable order independent of occurred_at/rowid; exact count/page count; no gaps/duplicates; terminal proof; same-cursor retry stability; later appends excluded.
7. **Adversarial cases:** tampered scope/filter/cursor/manifest, cross-scope substitution, stale/replayed cursor, duplicate IDs, missing pages, changed filters, expired snapshot, unavailable history source, partial retention and inconsistent source watermarks. All incomplete states remain UNKNOWN / NOT_PROVABLE; immutable proof conflicts become CONFLICT/QUARANTINE.
8. **Export (only if separately approved):** define a distinct producer and authorization boundary, exact scope/purpose/filters, field allowlist/redaction, export artifact identity/digest, expiry/destination, requester and downloader attribution, delivery/read receipt, and legal hold/retention/deletion policy. Until then, do not claim export support or permission.
9. **History-of-history:** show how access attempts themselves are preserved and later reviewed without claiming that a filtered query necessarily returns its own access event. Avoid recursive unbounded logging.
10. **Failure-domain proof:** map the Foundation audit store, history proof/manifest service, recovery source, key/checkpoint custody, monitoring and export storage. A separate table/process is not proof of independent custody or failure domain.

## 6. Commercial throughput and privacy guardrails

- Historical audit access is a distinct governance activity; it must not be used to gate ordinary authorized commercial data discovery, reading, comparison, verification, analysis or Group-wide knowledge reuse.
- Avoid per-record approval for routine internal commercial collaboration. Use role/purpose/scope policy at the history-query boundary once approved, rather than adding friction to ordinary business reads.
- Keep history access metadata minimal; do not copy full event reasons, confidential payloads, evidence bytes, secret material or raw provider responses into access records or proof manifests.
- Do not use audit-history completeness/witness eligibility as an access-control rule. A missing proof means UNKNOWN/NOT_PROVABLE, not that an otherwise authorized internal commercial record must be hidden.
- Owner-reserved legal retention, export, destructive disposal, trust-root/key and production decisions remain reserved.

## 7. Current gate status

- A7: **DESIGN BASELINE PRESENT / POLICY AND PROOF OPEN**.
- A1–A6 and A8–A10: unchanged; this document does not close adjacent controls.
- D05 EC-05-001 remains APPROVE-WITH-CONDITIONS at policy-class boundary only; it does not grant access or approve export/history permission.
- D02 EC-05/EC-12 review/test plan remains a proposed test/contract direction, not runtime acceptance.
- GAP-07 and complete-history proof remain OPEN.
- W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- Three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.

Documentation/source inspection only. No tests were run. No runtime, permission, API/schema, provider, trust-root/key, retention/legal, export, restore, deployment or production change was made or authorized.
