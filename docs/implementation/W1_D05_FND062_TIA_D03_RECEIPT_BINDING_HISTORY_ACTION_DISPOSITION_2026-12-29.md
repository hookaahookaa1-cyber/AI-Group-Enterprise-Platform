# D05-W1-FND062-007 — Exact TIA D03 Receipt-Binding History Read Disposition

**Decision date:** 29 December 2026  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Authority:** D05 delegated decision-surrogate under DEC-AUTH-001/002, DEC-AUTH-004/005 and DEC-W1-001  
**Event class:** W1-EC-08 TIA Commercial Process & Tool Activity  
**Exact action:** `tia.evidence.d03_receipt_binding.list`  
**Exact resource type:** `tia_d03_receipt_binding_collection`  
**Canonical producer:** `TIAApplication.list_counterparty_d03_receipt_bindings_as_owner`  
**Related:** D05-W1-EC08-001; D05-W1-FND062-001/005/006; TIA D03 Receipt Binding Acceptance Matrix

## 1. Decision

Classify only `tia.evidence.d03_receipt_binding.list` on `tia_d03_receipt_binding_collection` as **FOUNDATION_ONLY** under W1-EC-08.

The action records an authenticated Owner's read of immutable TIA-side D03 receipt-binding history for one exact TIA Counterparty, TradeRequest, request version history and Business scope. It exposes the typed receipt metadata already persisted by the existing D03 receipt-binding service.

The operation is Owner-only and read-only. It does not invoke D03, repeat a byte read, fetch a source, mutate D03, create or change a receipt binding, download/export evidence, or expose document bytes. D03 remains the evidence system of record; TIA stores only its existing immutable consumer-side binding.

No wildcard `tia.evidence.*`, new permission ID, role mapping, employee entitlement, external effect or production activation is approved.

## 2. Exact event shape

| Field | Required value |
|---|---|
| action | `tia.evidence.d03_receipt_binding.list` |
| resource_type | `tia_d03_receipt_binding_collection` |
| resource_id | Exact TIA request ID + counterparty ID collection identity |
| scope_key | `business:{business_id}` |
| actor_id | Employee ID returned by authenticated Foundation Owner context |
| outcome | `completed` |
| producer | `TIAApplication.list_counterparty_d03_receipt_bindings_as_owner` |
| permission | No new permission ID, role mapping or employee entitlement; authenticated Owner-only operation |

The event contains only exact request/counterparty identifiers and Business scope. Do not place document references, hashes, source URLs, rationale, evidence observations, receipt contents or provider payloads in the Foundation audit event.

## 3. Required execution boundary

1. Require a live authenticated Foundation Owner context before any TIA repository read.
2. Require exact Business authorization through the existing `tia.counterparty.read` permission and require the Owner actor returned by both checks to match.
3. Require the TIA request and counterparty to exist in the exact same Group/Company/Business scope.
4. Resolve only EvidenceItems belonging to that exact counterparty and Business; return only bindings whose TIA evidence ID maps to those records and whose immutable TIA request ID equals the requested TradeRequest.
5. Preserve every stored D03 evidence/project/source version, source URL, opaque document reference, content digest, byte size, storage verifier, verification/policy/transfer receipt references, purpose, destination class and verified timestamp exactly as stored. Do not infer or normalize.
6. Label a binding CURRENT only when its request version equals the current TradeRequest version and its immutable TIA project-link identity and D03 project identity match the repository link for that exact request version. Older exact bindings are HISTORICAL; missing or conflicting links remain explicit non-current states.
7. Read the append-only TIA binding repository and append the exact Foundation audit event in the same caller-owned transaction/connection. If the audit append fails, withhold the response. Do not claim this closes D02 read-after-access failure semantics.
8. Bound the result set and report truncation/incomplete history explicitly; never imply that a capped list is complete.
9. The Workspace may display the receipt metadata to the Owner, but no document-open/download/export action is added.

## 4. D02, D01, D04 and technical conditions

- **D02:** typed append acknowledgement, exact event read-back, restart durability and UNKNOWN handling remain OPEN. The same-transaction application callsite is not global audit producer conformance.
- **D01:** read-only listing is not idempotent mutation; no retry may create or alter a binding.
- **D04:** return only existing receipt metadata needed for Owner review. No document bytes, raw evidence body, content transfer or new retention policy is introduced.
- **Architecture/Security:** exact Business scope, Owner identity, shared UoW, immutable repository and no D03 write path remain mandatory.
- **Runtime:** PostgreSQL repository remains optional until approved composition and existing migration are separately accepted/applied. This disposition does not configure or activate runtime.

## 5. Explicit non-authorization

No D03 source/evidence mutation, source retrieval, byte read, document download/export, external model transfer, provider activation, credentials, paid usage, supplier communication, RFQ dispatch, offer acceptance, contract, spending, migration application, deployment, production activation or phase acceptance is authorized.

This decision does not close W0/W1, #521, DB2-L/#1358, TIA Production/#455, D02/D01/D04 or Architecture/Security gates.

## 6. Acceptance evidence required

- Non-Owner denied before TIA request/counterparty/evidence/binding lookup.
- Wrong Business, Company, Group, request, counterparty or evidence subject rejected.
- Current/historical/missing/conflicting project-link status distinguished without promotion.
- Every receipt field is read back exactly; document bytes are never returned.
- Same shared connection and audit append failure behavior tested.
- Bounded history exposes truncation rather than claiming completeness.
- API requires authenticated Owner session; no caller-supplied actor or timestamp.
- D05 census recognizes only this exact action/resource.

**Disposition:** APPROVE-WITH-CONDITIONS for this exact Owner-only, metadata-only read action. No production acceptance is implied.
