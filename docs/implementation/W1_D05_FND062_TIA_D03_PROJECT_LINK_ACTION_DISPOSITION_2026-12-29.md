# D05-W1-FND062-005 — Exact TIA D03 Project-Link Action Disposition

**Decision date:** 29 December 2026  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Authority:** D05 delegated decision-surrogate under DEC-AUTH-001/002, DEC-AUTH-004, DEC-AUTH-005 and DEC-W1-001  
**Event class:** W1-EC-08 TIA Commercial Process & Tool Activity  
**Exact action:** `tia.research.project.link`  
**Exact resource type:** `tia_d03_research_project_link`  
**Canonical producer:** `TIAApplication.link_d03_project_as`  
**Related:** D05-W1-EC08-001; FND-062; W1_D05_FND062_TIA_APPLICATION_HELPER_ACTION_DISPOSITION_2026-12-10.md; TIA D03 project-link repository and read adapter

## 1. Decision

Classify only the exact action `tia.research.project.link` as **FOUNDATION_ONLY** under W1-EC-08, for creation of one immutable TIA-owned reference binding an exact current TradeRequest version to one existing ACTIVE D03 project version.

This is an internal TIA reference write. It does not create, update, approve, or delete a D03 project or D03 evidence record. It does not retrieve target websites, transfer evidence, invoke an external provider, contact a supplier, submit an RFQ, accept an offer, spend money, create a contract, or activate production.

No wildcard `tia.research.*` or `tia.*` action is approved.

## 2. Exact event shape

| Field | Required value |
|---|---|
| action | `tia.research.project.link` |
| resource_type | `tia_d03_research_project_link` |
| resource_id | immutable TIA `link_id` |
| scope_key | `business:{business_id}` |
| actor_id | employee ID derived from the authenticated Foundation Owner context |
| outcome | `completed` |
| producer | `TIAApplication.link_d03_project_as` |
| permission | No new permission ID is created or granted; operation is restricted to the authenticated Owner context |
| D03 authorization | Existing D03 `research.read` authorization is independently required to read the exact active project |

The event records only the internal link operation. Do not add project title, source/evidence content, source URL, document reference, content hash, credentials, prompts, raw payloads or unnecessary personal/commercial data to the audit event.

## 3. Required execution boundary

The operation may create a link only when all of the following hold:

1. The request is performed by a live authenticated Owner context; no employee role, generic TIA permission, synthetic identity or second approver is inferred.
2. The TradeRequest exists in the supplied Business and its Group/Company/Business scope exactly equals the authoritative Foundation Business scope.
3. The D03 Research read port returns one COMPLETE active-project reference for the exact requested `project_id`, in the exact same scope, with status `active` and an immutable positive `project_version`.
4. The TIA request version is re-read inside the write transaction after the D03 read; if it changed, no link is written.
5. The immutable `ResearchProjectLink` binds request ID/version, D03 project ID/version, exact Group/Company/Business scope, authenticated employee actor and creation timestamp.
6. The TIA link repository and Foundation audit use the same physical database connection/transaction. Audit append failure rolls back the link.
7. An exact existing link is an idempotent success with no second link or duplicate creation event. A different project already bound to the request version, or the same D03 project version already bound to another request version in the same scope, is a conflict; no overwrite or rebinding is permitted.
8. D03 read denial, incomplete/unknown project read, inactive project, scope mismatch, missing repository, request-version drift, transaction mismatch or audit failure fails closed without a new link.

The operation never creates a D03 project. A changed TIA request version requires a new exact immutable link, and an already-bound D03 project version cannot be reused for another TIA request version; the new link must target a distinct eligible D03 project version under the repository's existing uniqueness constraints.

## 4. D02, D01, D04 and technical conditions

- **D02:** Foundation append acknowledgement, exact event read-back, transaction ownership, commit/acknowledgement-loss behavior and typed UNKNOWN handling remain OPEN. The link write and Foundation append must share one transaction; do not claim D02 producer acceptance from this disposition.
- **D01:** Preserve event identity and idempotency. A retry must resolve the exact immutable link; do not generate a replacement link or blindly replay after an ambiguous result.
- **D04:** Minimize the link record and audit event to the exact identifiers, versions, scope, actor and timestamps. No evidence content or provider payload.
- **Architecture/Security:** Preserve Owner-only authorization, exact Business isolation, D03 `research.read` as a separate gate, active project/version binding, same-connection transaction and fail-closed conflict handling.
- **Runtime:** The PostgreSQL TIA project-link repository remains optional in composition. Its migration is not applied by this decision. The route must report unavailable when the D03 read port or link repository is not configured.

## 5. Explicit non-authorization

This decision does not create or grant a permission definition, role mapping or employee entitlement. The implementation remains Owner-only. It does not authorize D03 project creation, evidence capture/update/deletion, automated target retrieval, model transfer, provider activation, credentials, paid usage, supplier communication, RFQ dispatch, offer acceptance, contracting, spending, migration application, deployment, production activation or phase acceptance.

It does not close W0/W1, #521, DB2-L/#1358, TIA Production/#455, D02/D01/D04 conditions, or any W1/W2/W7 gate.

## 6. Acceptance evidence required for implementation

- Owner context accepted; non-Owner rejected before D03 read.
- Exact Foundation Business scope enforced; mismatched request scope rejected before D03 read.
- Only one COMPLETE ACTIVE exact-scope D03 project version is linkable.
- Inactive/denied/unknown D03 project reads create no link.
- Request version is rechecked before write.
- Exact replay returns the same link with `created=false` and does not append a duplicate creation event.
- Different project for the same request version and same D03 project version for another request both conflict without overwrite.
- Link write and Foundation audit append share one connection; injected audit append failure rolls back the link.
- PostgreSQL conformance uses the existing migration contract but does not apply a production migration.
- W1 D05 AST Census recognizes the exact action/resource row; no wildcard action is introduced.

