# W1 A9 / D04 — Provider Identifier Disclosure & Lifecycle Decision Review (2026-12-10)

**Evidence baseline:** `main` at `d5d37873a41fca9ac6c58dbecb235563cb705cbc`  
**Related source census:** `W1_A9_D04_PROVIDER_IDENTIFIER_LIFECYCLE_CENSUS_2026-12-09.md`  
**Status:** D04 decision review packet — recommendation only; no new D04 acceptance or runtime authorization  
**Scope:** `provider_request_id`, `provider_receipt_ref`, `provider_contract_version`, provider-usage outbox and Foundation audit relay  
**Purpose:** resolve the specific D04 field-minimization questions blocking the bounded A9 descriptor contract, without inventing limits or retention policy

## 1. Decision context already on record

The existing D04-W1-EC05-EC11-001 review accepts records/provenance and minimization objectives for EC-05 through EC-11 with conditions. For EC-09 it already characterizes provider receipt references, actual units/cost/currency and service metadata as sensitive commercial/financial metadata, to be retained only when justified and with exact reservation/attempt linkage.

The existing D04 provider-identifier lifecycle census establishes that:
- `ProviderUsageReceipt` requires non-empty provider/request/receipt identifiers but does not impose maximum lengths on `provider_request_id` or `provider_receipt_ref`.
- Those two values are persisted in the provider-usage audit outbox and copied into `tia_provider_usage_overruns`.
- The provider-usage relay currently copies both raw values into the free-text Foundation `AuditEvent.reason`.
- The overrun case is reconstructed and compared during exact-scope reads and settlement; its verification uses the provider/request/receipt values and receipt digest.
- `provider_contract_version` is propagated into provider tool identity and overrun/approval bindings, but the inspected provider contract does not establish a universal maximum.
- A 256-character rule in the Owner-approval artifact applies only to the specific artifact fields validated there; it is not a platform-wide bound for provider receipts, contract versions, outbox rows or historical data.

This packet does not supersede that census. It narrows the unresolved D04 disclosure question for the A9 descriptor and the EC-09 audit relay.

## 2. Separate the three identifier purposes

| Value | Source purpose | Why it exists | Current lifecycle concern |
|---|---|---|---|
| `provider_request_id` | Provider-originated request identity | Exact provider-side attempt/reference correlation and reconciliation | Opaque provider token; no local max; copied into general Foundation audit reason |
| `provider_receipt_ref` | Provider-originated receipt identity | Receipt verification and exact overrun evidence binding | Opaque provider token; no local max; copied into general Foundation audit reason |
| `provider_contract_version` | Registered provider contract identity/version | Tool identity, adapter registration equality and Owner-approval binding | Derived into `tool_id` / `tool_contract_ref`; no universal local max established |

These values are not interchangeable. A receipt reference is not a contract version; a digest is not the provider's authoritative identifier; a correlation key does not replace source identity.

## 3. Current propagation and exposure boundary

The current provider-usage settlement path writes a transactional source outbox row with the raw provider request and receipt references. The relay creates a Foundation `AuditEvent` and serializes the references, together with task/provider/service/tool/idempotency/payload-digest and metering fields, into `reason`.

The overrun case separately retains the raw references and exact evidence digest. Its `get` and `list_open` paths are Business-scoped; settlement reloads the persisted case, compares its immutable contents and revalidates the exact live Owner approval.

The current source review does **not** establish:
- a complete inventory of Foundation audit readers, exports, reports, support tooling or downstream log consumers;
- a field-level access/redaction policy for `AuditEvent.reason`;
- a complete historical distribution of identifier lengths/character sets;
- provider-published length/encoding guarantees for all registered provider contracts;
- retention, legal-hold, deletion, backup or export policy for the outbox, overrun cases or Foundation audit records.

Absence of this evidence is UNKNOWN / NOT PROVEN. It is not evidence that no consumer or export exists.

## 4. D04 decision options

### Option A — Retain raw references in general Foundation audit metadata

Keep both provider-originated identifiers in `AuditEvent.reason`, with access and export controls supplied by a separately approved records-access policy.

**Advantages:** retains the raw source tokens at the audit relay boundary and supports direct inspection without a second lookup.

**Risks / unresolved prerequisites:** no field-level audit-read/export policy is currently established; the bounded consumer inventory is incomplete; general Foundation `reason` is not shown to be a restricted provider-record vault. This option cannot be treated as approved merely because the relay is append-or-confirm.

### Option B — Keep raw references in source-specific EC-09 records; minimize the Foundation audit copy

Retain raw references only in the source records whose current verification requires them (provider-usage source record / overrun case), with exact Business-scope binding and existing approval checks. The general Foundation audit event carries the exact source event/reservation/case/attempt linkage and a stable evidence digest, but not the raw provider request/receipt tokens.

**Advantages:** separates authoritative source evidence from its general audit relay; reduces duplication of provider-originated identifiers in a broadly reusable audit metadata field; preserves exact source verification where current code requires raw values.

**Risks / conditions:** requires a versioned relay-contract decision and current/history compatibility evidence; the digest must not be represented as a substitute for the provider token; source-record access, retention and export remain unresolved. Existing audit rows must not be rewritten or truncated.

### Option C — Introduce a separate restricted provider-reference evidence object

Move raw references to a new separately governed object/store and place only its reference and digest in Foundation audit metadata.

**Advantages:** could create a dedicated access boundary.

**Risks / conditions:** introduces a new records object, storage/access policy, lifecycle, migration and recovery path not currently established or authorized. It is not the least-complex option and is outside this bounded A9 increment.

## 5. Technical recommendation for D04 consideration

**Recommend Option B for new records**, subject to D04 confirmation and D02/D05/Architecture review:

1. Treat provider request and receipt references as sensitive commercial/financial metadata, consistent with the existing EC-09 D04 review.
2. Keep raw tokens only where exact provider reconciliation, overrun verification or approval-binding evidence requires them; do not duplicate them into general Foundation `AuditEvent.reason` by default.
3. Keep the source event/outbox identity, exact Group/Company/Business scope, actor provenance, reservation/case/attempt/idempotency linkage, action/outcome, occurrence time, units/cost/currency where justified, and a digest that supports integrity/correlation.
4. Do not claim the digest independently proves provider issuance, provider-side status, payment, or a successful business effect.
5. Preserve all existing historical raw values and issued approval bindings. No truncation, destructive rewrite, silent hashing replacement, or retroactive deletion.
6. Keep `provider_contract_version` as a distinct technical identity needed by tool/approval binding; do not apply request/receipt rules to it without its own consumer and compatibility review.

This is a technical recommendation, not an accepted D04 decision. The existing D04 EC-09 records review remains ACCEPT-WITH-CONDITIONS only.

## 6. Identifier limits — explicitly not decided

No new maximum is selected for `provider_request_id`, `provider_receipt_ref`, `provider_contract_version`, `tool_id` or `tool_contract_ref`.

In particular:
- Do not adopt the previously floated 256/512-character request/receipt limits or 128-character contract-version limit.
- Do not infer byte limits from character limits.
- Do not treat the Owner-approval artifact's 256-character validation as a universal bound.
- Do not add a descriptor-level bound that differs from the authoritative source contract or silently rejects historical values.
- Before selecting any bound, complete provider contract evidence, source/consumer/export census, non-ASCII historical distribution and read/settlement/approval compatibility tests.

The existing reservation identifier bound and other independently validated fields remain governed by their own source contracts; they do not create a bound for provider receipt identifiers.

## 7. Required D04 / D02 / D05 / Architecture closure evidence

| Owner | Required output |
|---|---|
| D04 | Choose or amend the disclosure option; confirm the field-level records purpose and whether raw provider tokens may appear in general Foundation audit metadata. Retention/export/legal-hold/deletion values remain separate decisions. |
| D02 | Define the versioned source-to-Foundation mapping, exact identity/correlation fields, append/confirmation semantics and compatibility for historical rows. |
| D05 | Confirm the EC-09 policy-class treatment and whether the minimized Foundation event retains sufficient accountability evidence; no witness eligibility is inferred. |
| Architecture/Security | Review audit-read exposure, exact-scope source access, digest handling, hostile descriptor input, common-mode and failure boundaries. |
| D01 | Preserve UNKNOWN, unresolved reservation and no-blind-replay behavior when receipt validation or audit delivery is ambiguous. |

A9 implementation remains blocked until the applicable field allowlist and descriptor bounds are accepted. This packet does not grant production authority or close any gate.

## 8. Status and non-authorization

- D04 EC-09 records/provenance objectives: **ACCEPT-WITH-CONDITIONS** under the existing review.
- Provider identifier disclosure choice for general Foundation audit metadata: **OPEN**.
- New identifier length limits: **NOT DECIDED**.
- Historical compatibility / export consumer census: **OPEN / NOT PROVEN**.
- D02 descriptor contract: **OPEN / NOT ACCEPTED**.
- D01 independent hook/audit ordering: accepted as a decision; current ToolBroker implementation remains non-conformant pending the bounded runtime increment.
- A9 / GAP-06 / GAP-07 / W1 Issue #521: **OPEN**.
- W0: **ACTIVE / NOT CLOSED**; W1 remains **OPEN / BLOCKING W2**.

Documentation/recommendation only. No runtime, tests, schema, API, permissions, credentials, provider configuration, spending, retention, export, deployment, production behavior or external action is changed or authorized.


## 9. Delegated D04 decision addendum — 2026-12-12

The recommendation in this review is now dispositioned for the bounded **new EC-09 provider-usage Foundation audit copy only** by delegated decision **D04-W1-A9-003 — ACCEPT-WITH-BOUNDS**. Option B is selected: retain exact raw provider request/receipt references in the existing source-specific provider-usage outbox and Business-scoped overrun evidence where exact verification requires them; omit those raw tokens from new general Foundation AuditEvent reason content and carry a deterministic receipt-evidence digest plus the existing source/reservation/attempt linkage. The v2 mapping and exact legacy-v1 retry compatibility are recorded in `W1_EC09_PROVIDER_USAGE_AUDIT_MINIMIZATION_DECISION_2026-12-12.md`.

This decision does **not** select any new identifier limit or grammar; the proposed 256/512/128 ceilings remain unaccepted. It does not decide retention, export, backup/restore, legal hold, deletion, historical-row rewrite or access policy. Existing v1 events remain immutable; exact legacy read-back may acknowledge them without rewriting. The digest is unkeyed and is not a confidentiality or provider-attestation control. D04's broader provider identifier lifecycle remains OPEN / NOT PROVEN.
