# D05-W1-FND062-006 — Exact TIA Claim-Assessment Action Disposition

**Decision date:** 29 December 2026  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Authority:** D05 delegated decision-surrogate under DEC-AUTH-001/002, DEC-AUTH-004/005 and DEC-W1-001  
**Event class:** W1-EC-08 TIA Commercial Process & Tool Activity  
**Exact action:** `tia.evidence.assess`  
**Exact resource type:** `claim_assessment`  
**Canonical producer:** `TIAApplication.assess_claim_as_owner`  
**Related:** D05-W1-EC08-001; D05-W1-FND062-001; D05-W1-FND062-005; TIA WP-5 Evidence/ClaimAssessment Field Catalogue

## 1. Decision

Classify only `tia.evidence.assess` on `claim_assessment` as **FOUNDATION_ONLY** under W1-EC-08. The action records an explicit, attributable Owner-authored assessment over already-persisted TIA EvidenceItems for one exact Business-scoped subject and claim.

This is an internal assessment record. It does not fetch sources, verify a website, establish source independence, compute freshness, certify a supplier, create a counterparty capability, approve an offer, or promote an AI inference or D03 evidence status to commercial truth.

No wildcard `tia.evidence.*`, `tia.*`, automated assessment action or employee permission is approved.

## 2. Exact event shape

| Field | Required value |
|---|---|
| action | `tia.evidence.assess` |
| resource_type | `claim_assessment` |
| resource_id | deterministic immutable TIA assessment ID derived from authenticated Owner, Business and Idempotency-Key digest |
| scope_key | `business:{business_id}` |
| actor_id | employee ID returned by authenticated Foundation Owner context |
| outcome | `completed` |
| producer | `TIAApplication.assess_claim_as_owner` |
| permission | no new permission ID, role mapping or employee entitlement; authenticated Owner-only operation |

The event contains identifiers and exact Business scope only. Do not add rationale, source URLs, evidence observations, document content, credentials, prompts or provider payloads to the Foundation audit event.

## 3. Required execution boundary

1. Require a live authenticated Foundation Owner context before subject/evidence lookup.
2. Require one exact Group/Company/Business scope and a registered TIA Counterparty or TradeRequest whose stored scope exactly equals it.
3. Every evidence ID must resolve inside the same Business and match exact Group/Company/Business scope, subject type, subject ID and claim key.
4. Persist the immutable ClaimAssessment with the authenticated employee as `assessed_by`; callers cannot choose the actor or timestamp.
5. Bind the assessment ID to the authenticated actor, Business and Idempotency-Key. Exact same-key/same-payload replay returns the original record without a second audit event; same-key/different-payload is a conflict.
6. Assessment persistence and Foundation audit must share the caller-owned transaction; audit append failure rolls back the assessment.
7. All six existing EvidenceClassification values remain explicit Owner-entered labels. No automatic transition, source hierarchy, corroboration rule, independent-source count, qualification rule, or universal freshness TTL is inferred.
8. The operation records a reviewer's assessment, not an objective guarantee. In particular, `confirmed` and `corroborated` must be displayed as Owner-attributed assessment labels with their evidence references and timestamp, not as live stock, supplier confirmation, current capability, regulatory compliance or binding offer.

## 4. D02, D01, D04 and technical conditions

- **D02:** typed append acknowledgement, exact event read-back, restart durability and UNKNOWN handling remain OPEN. The same-transaction implementation does not prove global Foundation audit producer conformance.
- **D01:** preserve the deterministic idempotency identity; never create a second assessment after ambiguous response.
- **D04:** assessment rationale remains in the TIA evidence repository, not the Foundation event. Keep exact evidence references and actor/time attribution; no raw provider payload or source content is copied into audit.
- **Architecture/Security:** enforce Owner-only identity, exact Business scope, immutable assessment association, same-connection transaction and no source retrieval/transfer.
- **Runtime:** this disposition does not apply a migration, configure a database, or activate production.

## 5. Explicit non-authorization

No source hierarchy/freshness policy, automated classification, D03 mutation, target-site retrieval, external model transfer, provider activation, credentials, paid usage, supplier communication, RFQ dispatch, offer acceptance, contracting, spending, migration application, deployment, production activation or phase acceptance is authorized.

This decision does not close W0/W1, #521, DB2-L/#1358, TIA Production/#455, D02/D01/D04, Architecture/Security or W1/W2/W7 gates.

## 6. Acceptance evidence required

- Owner accepted; non-Owner denied before subject/evidence lookup.
- Wrong Business, Company, Group, subject, claim or evidence reference rejected.
- Same idempotency key and same payload returns the original assessment without duplicate audit.
- Same key with changed classification, evidence or rationale conflicts.
- Audit append failure rolls back assessment persistence.
- Exact action/resource/actor/scope event is emitted once.
- SQLite and PostgreSQL repository adapters support exact assessment read-back.
- API requires CSRF and Idempotency-Key; no caller-supplied actor or timestamp.
- W1 D05 census recognizes only the exact action and resource.

**Disposition:** APPROVE-WITH-CONDITIONS for this exact Owner-only internal assessment action only. No production acceptance is implied.
