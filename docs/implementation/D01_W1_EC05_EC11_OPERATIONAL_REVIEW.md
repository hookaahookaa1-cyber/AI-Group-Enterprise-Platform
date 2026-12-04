# D01-W1-EC05-EC11-001 — Bounded Operational Review

**Date:** 2026-12-04  
**Department:** D01 Operations & Organizational Management  
**Authority:** DEC-AUTH-001 delegated D01 decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** ACCEPT-WITH-CONDITIONS — operational handling objectives only

## 1. Scope

This review covers operational handling requirements for the bounded D05 EC-05 through EC-11 policy-class decisions. It does not review or accept their technical contracts, event schemas, providers, permissions, retention, legal hold, deletion, restore execution or production activation. EC-12 F-01/F-02 remains governed by D01-W1-EC12-001. EC-01 through EC-04 operational review remains open.

## 2. Cross-class operating principles

1. Preserve DENIED when authorization fails, even if denial evidence append fails. Do not turn a denial into allow.
2. Preserve UNKNOWN whenever an operation may have taken effect but terminal audit/outbox/witness/recovery acknowledgement is missing or ambiguous.
3. Prohibit blind retries for mutations, provider effects, provisioning, settlement, witnessed append and recovery writes. Resolve the same stable identity using read-only status/receipt evidence where the source contract supports it.
4. Quarantine unresolved/conflicting states; do not silently delete or rewrite evidence, reuse a new identity, skip a stream sequence or bypass a failed witness/recovery boundary.
5. Reuse existing Platform Incident Registry, existing outbox state and existing internal notification/work assignment mechanisms. Do not create a parallel exception queue. A local incident/outbox row is not proof of external notification receipt or independent durability.
6. Keep coordinator, authorized executor, evidence custodian/submitter, independent reviewer and Owner decision-maker separate. No new permissions or staffing appointments are created.
7. Do not invent severity thresholds, paging commitments, response-time limits, retry counts, retention durations, RTO or RPO values.

## 3. Class-specific operational handling

### EC-05 — Evidence, Records & Audit-History Access
- If content storage succeeds but metadata/audit transaction fails, preserve the original evidence identity and classify the state UNKNOWN until exact metadata and object status is established.
- If compensation delete fails, quarantine the scoped orphan for read-only discovery and operator review. No automatic orphan deletion.
- If integrity verification result or its audit append is ambiguous, preserve UNKNOWN; do not report verified/failed as final without persisted evidence.
- If history enumeration is partial or unavailable, report UNKNOWN / NOT_PROVABLE, not an empty or complete history.
- Access denial remains denial even if access-audit append fails; separately record the operational exception without fabricating a source event.

### EC-06 — Registry Record Creation & Owner-Authorized Structural Writes
- Preserve the SYSTEM creation event and separate Owner-attributed write event. Do not merge them to simplify incident records.
- If registry mutation or paired audit commit is ambiguous, quarantine the exact resource identity and resolve by read-only exact-ID status checks. No blind recreation with a new ID.
- Nested Company+Business provisioning ambiguity remains one unresolved operation; do not retry one side independently without source guarantees.
- A registry record does not establish legal incorporation or ownership transfer.

### EC-07 — Workflow, Task & Operational Output
- A task binding proposal/review is not task execution. Do not dispatch work based only on a proposal or an audit event.
- Until the concrete TaskOutputAuditSink is identified and its durability/acknowledgement behavior proven, output audit completeness remains NOT_PROVABLE for operational acceptance.
- If output submission/review or Company Factory operation may have taken effect while audit acknowledgement is missing, preserve UNKNOWN and quarantine the same task/output/provisioning identity.
- Replay is permitted only under an exact same-identity idempotency guarantee; no blind resubmission.
- Company Factory REGISTERED_PLANNED or draft workforce-preparation status does not mean workforce assignment, system deployment or launch.

### EC-08 — TIA Commercial Process & Tool Activity
- TIA read access followed by audit append failure must be tracked as access-with-unknown-audit outcome; do not claim full read history.
- Discovery/website/provider adapter effects may not share the local database transaction. Preserve UNKNOWN where an external effect may have occurred.
- ToolBroker outcome_unknown or terminal audit append ambiguity must block unsafe replay until exact attempt/idempotency status is resolved.
- `tia.rfq.submit_for_approval` and EC-03 approval action `tia.rfq.dispatch` do not mean an RFQ was externally sent. No buyer/supplier outreach or delivery is authorized by these events.

### EC-09 — Provider, Model & Usage Accounting
- Keep source outbox pending until exact Foundation append/confirmation is established; do not mark delivered from a local relay attempt alone.
- Reconcile the same reservation, invocation, case and event identity. If provider effect or settlement may have occurred, preserve UNKNOWN / RECONCILIATION_REQUIRED and do not blindly settle, release or repeat.
- Provider usage-overrun approval is not settlement. Verify exact Owner approval linkage before operationally treating an overrun as approved.
- If a relay response is lost after append, read/confirm the exact immutable event; do not create a new logical usage event.

### EC-10 — Group Tool Execution & Witness Proof
- If a witness intent is PREPARED and local append/finalization is unresolved, quarantine/block the stream from the next sequence until same-event reconciliation is complete.
- Witness outage, missing/mismatched receipt, chain corruption or stale local backup must fail closed. No fallback to legacy unwitnessed `record_attempt`.
- Reconcile the same intent/event ID; never create a new intent to bypass an unknown prepare/finalize outcome.
- A test witness or local hash chain is not a production independent witness. Do not mark the stream production healthy from test-only evidence.

### EC-11 — Recovery, Reconciliation & Evidence-Completeness Proof
- Recovery write OUTCOME_UNKNOWN remains unresolved until same-identity lookup/receipt verification; conflicting content or invalid receipt is quarantined.
- A signed DURABLE receipt is not, by itself, operational proof of independent storage durability.
- Recovery/witness mismatch, local gap, local backup behind/ahead of trusted high-water or source unavailability must block append and trigger governed incident handling.
- Even VERIFIED_MATCH does not authorize restore or append. Keep append blocked until a separate authorized restore decision and evidence record exist.
- Foundation and Secret recovery coverage remains UNKNOWN / NOT_PROVABLE; do not infer absence or completeness.

## 4. Operational acceptance conditions

Before any operational acceptance for EC-05–EC-11:
1. D02 must identify each concrete producer, sink, source outbox, acknowledgement and same-identity resolution path.
2. Architecture/Security must validate independent failure domains, authorization and the actual alert/exception channel.
3. D04 must advise on records, evidence preservation and historical access.
4. Exact fault-injection evidence must show quarantine, UNKNOWN, denial preservation and no-blind-retry behavior.
5. AD-040 must independently challenge the evidence. This review is not AD-040.

## 5. Non-authorization

This D01 disposition does not authorize production operations, external notifications, paid services, task dispatch, buyer/supplier outreach, RFQ delivery, workforce assignment, provider settlement, permissions, credentials, retention, legal hold/deletion, restore execution, replay authorization, deployment or launch. No operational thresholds or on-call staffing commitments are approved.

## 6. Conclusion

D01 accepts the operational handling objectives above with conditions only. Concrete runbooks, sink/provider behavior, alert delivery, recovery authority and fault evidence remain to be demonstrated. This is not operational acceptance of W1, not production readiness and not independent assurance.
