# W1 EC-09 — Provider-usage Foundation audit minimization decision

**Decision date:** 2026-12-12  
**Evidence baseline:** main after PR #1405 merge, `10e5c9e9acb952d3bf9d946eece1381ebfa4ec57`  
**Decision authority:** DEC-AUTH-001 / DEC-AUTH-002 delegated departmental decision-surrogate authority  
**Implementation branch:** `tia/w1-ec09-audit-minimization-v2-20261212`  
**Scope:** new provider-usage source-outbox to Foundation AuditEvent relay copies only

## 1. Decision register

This bounded increment records the following internal decisions. It does not represent independent assurance or a human department sign-off; it is the delegated technical decision-surrogate record.

- **D04-W1-A9-003 — ACCEPT-WITH-BOUNDS:** select Option B for new EC-09 provider-usage Foundation audit copies. Keep exact raw provider request and receipt references in the existing source-specific provider-usage outbox and Business-scoped overrun evidence where exact verification requires them. Do not copy those raw tokens into the general Foundation AuditEvent reason. Use a deterministic receipt-evidence digest and the existing reservation/attempt/source-event linkage.
- **D02-W1-EC09-002 — ACCEPT-WITH-BOUNDS:** version the Foundation relay reason as `tia.provider_usage.audit.v2`, preserve the deterministic Foundation event ID and exact action/resource/scope/actor/outcome mapping, and accept an exact legacy v1 event on retry without rewriting it. Conflicting or ambiguous read-back leaves the source outbox pending.
- **D05-W1-EC09-002 — ACCEPT-WITH-BOUNDS:** retain the existing exact EC-09 action allowlist. The Foundation copy carries the source-event, reservation, attempt and receipt-evidence digest; the source-specific record remains authoritative for raw provider request/receipt tokens. No wildcard action family or new witness eligibility is approved.
- **D01-W1-EC09-002 — ACCEPT-WITH-BOUNDS:** preserve the source outbox pending state on append/read-back/ack ambiguity; no blind replay, duplicate event identity, reservation release or settlement inference.
- **ARCHSEC-W1-EC09-002 — ACCEPT-WITH-BOUNDS:** the v2 event removes direct raw provider request/receipt tokens from the general Foundation reason while preserving exact correlation. The digest is deterministic and unkeyed; it is not a confidentiality control, provider signature, attestation or proof of payment. No secret/key, new trust boundary, service or storage is introduced.

## 2. Field-level disposition

| Field | Source-specific EC-09 record | New Foundation audit copy |
|---|---|---|
| Provider request ID | Preserve exact raw value for provider reconciliation | Omit raw value; include only in receipt-evidence digest preimage |
| Provider receipt reference | Preserve exact raw value for receipt/overrun verification | Omit raw value; include only in receipt-evidence digest preimage |
| Provider / service / tool IDs | Preserve exact source identity | Retain existing values for action attribution and traceability |
| Task / attempt / idempotency | Preserve exact source identity | Retain task ID and attempt/idempotency key |
| Reservation ID | Preserve exact reservation identity | Retain as AuditEvent resource_id |
| Payload digest | Preserve exact source digest | Retain existing digest |
| Units / cost / currency / outcome | Preserve exact accounting facts | Retain existing values for the EC-09 accounting action; they are source-reported facts, not payment authorization |
| Actor / Business scope / correlation / time | Preserve exact source provenance | Retain in the corresponding AuditEvent fields |
| Receipt evidence digest | Derive from exact source values | Retain as a 64-character SHA-256 hex digest |

The v2 reason is deterministic JSON with sorted keys and compact separators. It contains `schema=tia.provider_usage.audit.v2`, source event ID, task ID, provider/service/tool IDs, attempt ID, payload digest, receipt-evidence digest, actual units, actual cost and currency. The digest preimage is canonical JSON with `schema=tia.provider_usage.receipt-evidence.v1` and the exact provider ID, service ID, attempt ID, raw provider request ID, raw provider receipt reference, actual units, actual cost and currency.

No new character/byte limit, identifier grammar, truncation, normalization, hashing replacement in source records, retention period, export rule, legal-hold rule, deletion rule, access policy or historical rewrite is selected. The prior candidate 256/512/128 ceilings remain unaccepted. Existing source-specific and Owner-approval bounds continue under their own contracts.

## 3. Historical and retry compatibility

- The Foundation event ID remains `tia-provider-usage-outbox:{source_event_id}`. The source outbox identity is not changed.
- A new source row with no existing Foundation event is appended using v2 reason content.
- If append reports a duplicate/ambiguous result, the relay reads the exact resource-scoped event set and accepts only one event with the exact deterministic event ID whose immutable content equals either the v2 event or the exact pre-v2 legacy event reconstructed from the same source row.
- An exact legacy event is acknowledged as already delivered and is never rewritten or duplicated as v2.
- A conflicting event, duplicate matches, unavailable read-back or non-exact content leaves the source row pending.
- Acknowledgement failure after append leaves the source row pending; retry confirms the same v2 or legacy event before acknowledging.

This is compatibility for the existing SQLite/reference relay path. It does not establish a complete Foundation snapshot/completeness token or production append receipt. It does not migrate other producer classes.

## 4. Why this is bounded and safe

1. Raw provider request/receipt values remain in the existing source-specific outbox and overrun record used for exact reconciliation; no source record is deleted or rewritten.
2. The general Foundation audit copy no longer duplicates those raw provider-originated tokens for newly appended v2 events.
3. The exact action allowlist, source event identity, Business scope, actor, reservation, attempt, payload digest and accounting outcome remain attributable.
4. The digest is an integrity/correlation aid only. Because it is unkeyed, it must not be described as anonymization or strong confidentiality; access controls for source records and historical Foundation rows remain separate work.
5. Existing v1 events are immutable. The relay accepts them only by exact identity/content read-back and does not create a second event.
6. No provider, credential, external transmission, payment, spend, deployment, production activation, schema migration or new durable store is introduced.

## 5. Required tests

- v2 event contains the schema marker and receipt-evidence digest, but not the raw provider request or receipt tokens.
- digest is deterministic for the same exact source values and changes when any source receipt/accounting input changes.
- exact legacy v1 event already committed is confirmed and acknowledged without rewrite or duplicate.
- v2 append followed by source-ack interruption is confirmed on retry with one Foundation event.
- same event ID with conflicting immutable content remains pending and is not acknowledged.
- existing batch isolation, append failure, read-back failure and source acknowledgement retry tests remain green.

## 6. Explicitly unresolved

- D04 provider identifier lifecycle: full consumer/export/backup/restore/retention/legal-hold/deletion inventory, historical value distribution and any future identifier limits remain OPEN / NOT PROVEN.
- A9 descriptor and independent hook/terminal UNKNOWN audit attempt: remain OPEN / NOT IMPLEMENTED. This decision does not authorize passing raw exceptions or receipts to a hook.
- Foundation typed append acknowledgement, exact read-back completeness and independent production durability remain OPEN.
- D05 EC-09 action policy is unchanged; no new producer rows are promoted to CONFORMANT.
- W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED.


## 7. Implementation and exact-head validation closeout — 2026-12-12

Implemented and merged by PR [#1406](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1406), squash commit `c92e6215ad33d8600b23e54120872354abb89b63`, from exact validated head `ab8aee39533a0bc271c727ec6450ad34fbc89dab`.

The exact-head Final Enterprise Batch, TIA Agent Runtime, TIA Reconciliation, Governed Provider Integration, Reconciliation Audit Outbox and Project Activity Ledger workflows all succeeded. The merge commit's Project Activity Ledger workflow also succeeded. The available workflow summary does not establish a single aggregate test count, so none is asserted here.

The implementation is limited to the provider-usage Foundation relay. It does not close the broader provider identifier lifecycle, A9 descriptor/independent hook-audit handling, Foundation typed append acknowledgement/read-back, production durability or W1/#521. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED.
