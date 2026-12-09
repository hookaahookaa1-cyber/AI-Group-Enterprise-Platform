# W1 A9 / D04 — Provider Identifier Lifecycle Census

**Date:** 2026-12-09  
**Baseline:** `main` at `cf7481d9421b42d11e250ccff7da87a9762d5d43`  
**Scope:** Documentation/source review only. This packet does not accept a new identifier limit or authorize runtime, schema, API, export, retention, provider, credential, deployment or production changes.

## 1. Executive finding

The current source does not support treating `provider_request_id`, `provider_receipt_ref`, or `ProviderContract.contract_version` as isolated constructor fields. They participate in multiple persisted and derived identities:

- Provider request and receipt references are held in typed usage receipts, copied into the provider-usage audit outbox, and serialized into the Foundation `AuditEvent.reason` field by the TIA relay.
- The same two provider references are persisted in `tia_provider_usage_overruns`, then reconstructed by exact-scope `get` / `list_open` reads and compared as part of the immutable case during settlement.
- Contract version is embedded in the generated provider tool ID and copied into reconciliation/overrun records. It is also compared against Owner approval bindings.
- The Foundation Owner-approval artifact has a separate 256-character `_required` validation for identity/reference fields, including provider contract version, tool ID, tool contract version and tool contract reference. That is a bound on this approval-artifact path, not proof of a universal contract-version limit across every producer and consumer.

A limit added only to `ProviderUsageReceipt` would therefore fail to govern downstream audit serialization and overrun persistence; a limit added only to SQLite would not govern the derived tool identity or approval artifact. Conversely, imposing a new ceiling without migration/read-compatibility evidence could strand existing overrun cases, audit rows or approval artifacts.

**D04 disposition recommended:** do not adopt the previously proposed 256/512-character request/receipt ceilings or 128-character contract-version ceiling at this stage. Keep them as unaccepted candidates. First decide the data classification and disclosure policy for provider-originated identifiers in Foundation audit events, then complete a consumer/export/retention and historical-row census before selecting any limit or migration.

## 2. Source-backed lifecycle map

| Data / identity | Producer and validation | Persistence / derivation | Read, verification or downstream use |
|---|---|---|---|
| `provider_request_id` | `ProviderUsageReceipt` requires a non-empty string; no maximum length is enforced there. | `provider_usage_audit_outbox.provider_request_id` is SQLite `TEXT NOT NULL`; overrun path copies it to `tia_provider_usage_overruns.provider_request_id`. | Provider-usage relay includes it verbatim in Foundation `AuditEvent.reason`; overrun `_from_row` reconstructs it and scoped `get` / `list_open` return it as part of the case. |
| `provider_receipt_ref` | `ProviderUsageReceipt` requires a non-empty string; no maximum length is enforced there. | `provider_usage_audit_outbox.provider_receipt_ref` is SQLite `TEXT NOT NULL`; overrun path copies it to `tia_provider_usage_overruns.provider_receipt_ref`. | Provider-usage relay includes it verbatim in Foundation `AuditEvent.reason`; overrun `_from_row` reconstructs it and scoped `get` / `list_open` return it as part of the case. |
| `contract_version` / `provider_contract_version` | `ProviderContract` and registry constructors require identity/version strings but the inspected contract model does not establish a maximum length. | `provider_tool_id` derives `tia.provider.<kind>:<provider_id>@<contract_version>`; reconciliation and overrun case stores persist provider contract version and tool identity/reference. | Adapter registration checks exact equality between adapter and registered contract version. Overrun settlement checks provider contract version, tool contract version and tool contract reference against the live approval artifact. |
| `tool_contract_ref` | Derived from the registered provider tool identity and used as the invocation-ledger tool reference. | Persisted in reconciliation/overrun cases and invocation records. | Used to locate the exact `tia_tool_invocations` row and is part of the immutable Owner-approval binding. |
| Owner approval identity fields | `ProviderUsageOverrunApproval._required` validates non-empty strings of at most 256 characters for its listed identity/reference fields. | Canonical JSON payload is persisted in Foundation `provider_usage_overrun_approvals.payload_json`. | Live verifier re-reads the exact artifact; settlement compares provider/version/tool/reference/idempotency and financial bindings. The approval artifact binds a receipt digest, not the raw provider request/receipt references. |
| Reconciliation evidence | `ProviderResultEvidence` carries provider request/receipt references and a typed receipt; `VerifiedEvidence` carries a request-or-attempt reference and evidence digest. | Ordinary `tia_reconciliation_cases` stores attempt/provider/tool identity and financial reservation metadata; the inspected case schema does not store raw provider request/receipt references. | Verifier checks provider, contract version, service, request/receipt references, receipt identity and metering against the case; the audit event stores the evidence digest, not the raw evidence envelope. |

## 3. Audit propagation and disclosure boundary

The provider-usage outbox is written with the usage settlement transaction. Its relay:

1. Reads pending provider-usage audit rows.
2. Constructs a Foundation `AuditEvent` with deterministic event ID.
3. Copies task/provider/service/tool/idempotency/payload digest and both provider-originated references into the free-text `reason` field, together with usage and currency values.
4. Calls Foundation `append_audit`; after an append exception, it requires exactly one matching event ID and exact event equality through a resource-filtered `list_audit_events` read-back.
5. Acknowledges the source outbox only after append or exact confirmation.

This is useful append-or-confirm behavior, but it does not define a data-classification, masking, maximum-length, retention, export, or access policy for the values placed in `reason`. The Foundation audit model exposes `reason` as part of its event record and its repository read API returns matching events. The bounded source search did not establish a complete export/download consumer inventory or a policy that redacts these fields downstream. That remains **UNKNOWN / NOT PROVEN**, not evidence that no export exists.

The reconciliation outbox has a narrower event: it relays case/action/outcome and evidence digest, not raw provider request/receipt references. Do not conflate its payload with the provider-usage outbox.

## 4. Exact-scope and approval bindings

- Overrun `get` and `list_open` constrain reads by Group, Company and Business IDs. The returned object nevertheless contains provider-originated request and receipt references.
- Overrun settlement reloads the stored row, reconstructs the case and compares the immutable case content before applying approval and ledger checks.
- Settlement revalidates the exact live Foundation Owner approval, including provider ID, service ID, provider contract version, tool ID/version/reference, attempt key, payload digest, receipt digest, reservation and financial amounts.
- The approval artifact itself stores the receipt/evidence digest rather than the two raw provider references. The verifier requires the exact persisted artifact and approval workflow state.
- The approval model's 256-character rule is specific to its listed fields. It does not establish that the corresponding provider registry, receipt, tool-ID, outbox and historical rows all share the same maximum.

## 5. Historical compatibility and migration gaps

The inspected SQLite schemas use `TEXT` columns for the provider request/receipt references and contract-version fields without corresponding length `CHECK` constraints. The source review did not establish:

- A complete count/distribution of existing values, including non-ASCII values and legacy provider formats.
- Whether any external provider treats these values as opaque case-sensitive tokens whose length or encoding is contract-defined.
- A complete inventory of reports, exports, support tooling, audit consumers, backup/restore, retention/deletion, legal hold or data-subject workflows that read or copy Foundation `reason` or overrun rows.
- Whether a new limit would reject a historical row during reconstruction, verification, settlement, migration, replay-safe read-back or export.
- A migration and rollback strategy that preserves existing identifiers without truncation or identity collision.

No silent truncation, normalization, hashing replacement, or rewrite of historical identifiers is proposed. A hash/digest may support correlation, but must not silently replace the provider's authoritative reference where exact verification requires the original token.

## 6. D04 review decisions still required

1. **Classification:** decide whether provider request IDs and receipt references are confidential provider metadata, operational identifiers, or another governed class; determine whether they may appear in general Foundation audit `reason`.
2. **Audit minimization:** decide whether the audit event should retain raw references, stable digests, or an approved combination. This is a contract decision; this packet does not change the current relay.
3. **Retention/export:** identify every consumer of Foundation audit events, overrun cases and approval artifacts, including export/download, reporting, backup/restore, legal hold and deletion paths; define field-level access and redaction.
4. **Limits:** only after producer/consumer and historical census, select character or byte limits per field and per destination. Do not infer a UTF-8 byte ceiling from a character limit.
5. **Compatibility:** define how historical rows and already-issued approval artifacts remain readable and verifiable. Rejecting new values must happen before durable state changes; never truncate or rewrite an existing identity.
6. **Fault behavior:** if an identifier is rejected, preserve `outcome_unknown`, unresolved reservation and no-blind-replay semantics; do not mark a business result settled merely because audit delivery failed.
7. **Approval binding:** preserve exact provider/version/tool/reference/attempt/evidence/financial binding and fresh Foundation revalidation. Any representation change needs a versioned compatibility plan.

## 7. Required evidence before accepting limits

- Source-level callsite census for provider registration, receipt creation, usage outbox creation, TIA relay, Foundation audit reads, overrun case reads/settlement, approval creation/revalidation, reports and all exports.
- A controlled inventory of existing persisted value lengths and character sets, without exposing raw provider identifiers in review artifacts.
- Provider contract evidence for identifier semantics and allowed lengths, where available; otherwise classify the bound as an internal platform constraint rather than a provider guarantee.
- Migration/read-compatibility tests for old rows and approval artifacts, including non-ASCII values and values at/over any proposed boundary.
- Fault tests for append success/ack loss, append-then-error/exact read-back, conflicting same-ID events, unavailable audit read-back and failed overrun settlement, while retaining source outbox pending state and UNKNOWN business outcomes.
- Architecture/Security review of audit disclosure, data minimization, access, retention and export handling.

## 8. Scope and status

This packet is a documentation/source-characterization increment only. No application code, tests, schema, API, provider configuration, credential, permission, key, telemetry, retention, export, deployment or production setting changed. No application tests were run by this increment.

The findings do not accept a new identifier ceiling and do not close D04. D04, D02, D01 and Architecture/Security review remain open. A9 remains OPEN / NOT PROVEN; W1 / issue #521 remains OPEN / BLOCKING W2; W0 remains ACTIVE / NOT CLOSED; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
