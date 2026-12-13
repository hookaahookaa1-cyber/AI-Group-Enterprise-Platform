# D04-W1-FND074-001 — Company Factory provisioning event field minimization

**Date:** 2026-12-13  
**Authority:** D04 delegated records/data-minimization decision-surrogate under DEC-AUTH-001/002 and DEC-W1-001  
**Status:** ACCEPT-WITH-BOUNDS — exact FND-074 event field treatment only  
**Related:** D05-W1-FND074-001; D02 FND-074 transaction-bound typed append design; Issue #521.

## 1. Decision

Approve the following bounded data-minimization treatment for the exact Foundation event `company_factory.provision`. This decision does not define a universal Foundation audit schema or close general D04 records lifecycle, retention, legal-hold, export or access-policy work.

## 2. Exact field treatment

| Field | D04 disposition |
|---|---|
| action | Retain fixed `company_factory.provision`. |
| actor_id | Retain the authenticated Owner employee ID returned by `_require_owner_context`. Do not substitute the Owner principal ID or include credentials. |
| scope_key | Retain the exact approval scope (`group:<group_id>` or `company:<company_id>`) without inference or widening. |
| resource_type | Retain fixed `company_provisioning`. |
| resource_id | Retain the exact CompanyProvisioningRecord ID. |
| outcome | Retain fixed `registered_planned`; it means registry/planning completion only. |
| occurred_at | Retain the record's exact `created_at`. |
| correlation_id | Retain only as an opaque caller-supplied correlation reference. Do not parse it, treat it as authority, or copy its contents into other fields. Its byte/character bound and caller grammar remain an implementation precondition; no unbounded value may be introduced into a new typed envelope. |
| reason | Set to the empty string. Do not include Blueprint ID/version, approval request ID, human rationale or other free-form text. |
| event_id | May be derived from the approved stable business-intent identity inputs below; do not embed raw Blueprint, approval or actor identifiers in the stored event ID. |

The authoritative CompanyProvisioningRecord already stores Blueprint ID/version and approval request ID. Repeating them in free-form `reason` creates no necessary audit value because the event's resource reference identifies the provisioning record. The provisioning record remains the source of those structured references.

## 3. Permitted identity derivation inputs

For FND-074 only, D04 permits `blueprint_id` and positive integer `blueprint_version` as inputs to a versioned, domain-separated deterministic event/provisioning identity derivation. They are stable source-intent references, not event payload. The derivation output must not disclose the raw values.

This is permission to use those inputs, not selection of a hash/UUID algorithm, namespace, canonical encoding, collision parameter or output format. D02 must specify those and obtain Architecture/Security review before implementation. The approval request ID, actor ID, correlation ID and customer-provided names are not permitted identity preimage inputs for this source event.

## 4. Exclusions and conditions

- Do not include Blueprint names, Business names, approval evidence contents, rationale, secrets, credentials, raw request bodies or exception text in the audit event.
- Do not copy the evidence URI `company-blueprint://...` into the audit event; it remains in the approval request/evidence record.
- Correlation ID remains an opaque reference only. The exact caller and bounded grammar/length must be verified before runtime migration.
- Retention, legal hold, export, historical access and production records-system authority remain governed by the broader D04/W1 decisions; this record sets no retention period and authorizes no export.
- WITNESS_REQUIRED under D05 is a policy classification, not proof of witness delivery or independent durability.

## 5. Non-authorization

This decision changes no runtime code, schema, API, database, retention policy, export permission, provider, witness bridge or deployment. It does not close FND-074, global D04, W1/#521 or any phase gate.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.


## 6. Durable intent addendum

D04-W1-FND074-002 adds the durable intent timestamp and correlation bound: `correlation_id` is 1–128 UTF-8 bytes, contains no C0 controls/DEL/NUL/line breaks, remains opaque, and is bound unchanged across retries. The one `intent_created_at` value is reused for the intent, provisioning record and aggregate event; it represents the start of the approved provisioning intent. See `D04_W1_FND074_CORRELATION_AND_INTENT_TIMESTAMP_DECISION_2026-12-13.md`.
