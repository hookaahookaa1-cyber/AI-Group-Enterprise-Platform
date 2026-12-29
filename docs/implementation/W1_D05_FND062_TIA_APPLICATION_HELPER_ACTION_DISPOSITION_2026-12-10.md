# D05-W1-FND062-001 — Supplemental TIAApplication Helper Action Disposition (2026-12-10)

**Decision date:** 2026-12-10  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001/002 delegated D05 decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — exact producer/action policy disposition only  
**Source baseline:** `main` at `1dc263021813cb12f70e31bb5748001eb2e81a1a`  
**Related:** D05-W1-EC08-001; FND-062 in `W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`; `W1_FOUNDATION_HELPER_FANIN_CURRENT_MAIN_REVALIDATION_2026-12-10.md`; Issue #521

## 1. Decision

Classify the following five exact action values emitted by `TIAApplication._audit` under **W1-EC-08 TIA Commercial Process & Tool Activity** and assign **FOUNDATION_ONLY** row-level policy disposition:

| Exact action | Source caller | Resource type | Observed operation |
|---|---|---|---|
| `tia.request.list` | `list_trade_requests_as` | `trade_request_collection` | Business-scoped request listing |
| `tia.discovery.candidates.list` | `list_discovery_candidates_as` | `discovery_candidate_collection` | Business/request-scoped candidate listing |
| `tia.request.transition` | `transition_trade_request_as` | `trade_request` | Internal request lifecycle transition |
| `tia.evidence.list` | `list_counterparty_evidence_as` | `evidence_collection` | Business/counterparty-scoped evidence listing |
| `tia.verification.list` | `list_verification_checks_as` | `verification_check_collection` | Business/counterparty-scoped verification listing |

**FOUNDATION_ONLY** means the exact action remains part of the Foundation audit record path and does not require a separate witness event under this D05 disposition. It does not mean that audit may be omitted, that the append is durably acknowledged, or that the read/transition is exempt from ordinary authorization and source-specific evidence requirements.

## 2. Source evidence and rationale

The current-main helper fan-in revalidation identifies 25 `TIAApplication._audit` call expressions and 22 unique exact action values. Seventeen application action values were already listed in D05-W1-EC08-001. This decision adds only the five exact values above; it does not approve a blanket `tia.*` family or every TIA API operation.

The four list actions are internal, Business-scoped read/list observations. They do not dispatch an RFQ, contact a buyer or supplier, accept an offer, authorize spending, create a contract, or cause an external commitment.

`tia.request.transition` records an internal TradeRequest lifecycle state change. The inspected state model is bounded to:
- DRAFT → INCOMPLETE / READY_FOR_DISCOVERY / CLOSED
- INCOMPLETE → DRAFT / READY_FOR_DISCOVERY / CLOSED
- READY_FOR_DISCOVERY → IN_DISCOVERY / ON_HOLD / CLOSED
- IN_DISCOVERY → ON_HOLD / CLOSED
- ON_HOLD → DRAFT / READY_FOR_DISCOVERY / IN_DISCOVERY / CLOSED
- CLOSED → no further transition

The transition requires the exact expected version and the lifecycle validator. It does not itself perform external RFQ dispatch, offer acceptance, payment, contracting or supplier instruction. A future external action must have its own exact producer/action and separate D05 decision.

## 3. Exact source attribution and scope

The inspected `TIAApplication._audit` helper records these events with:
- actor ID derived from the authenticated Foundation-authorized employee context;
- action equal to the exact value in §1;
- resource type as shown in the table;
- source resource ID supplied by the corresponding call site;
- `scope_key=business:{business_id}`;
- outcome `completed`;
- random source event ID `tia-audit:{uuid4().hex}`;
- no reason text supplied by this helper.

The five call sites retain their actual source resource references:
- `tia.request.list`: Business ID as collection resource ID;
- `tia.discovery.candidates.list`: Trade Request ID;
- `tia.request.transition`: Trade Request ID;
- `tia.evidence.list`: Counterparty ID;
- `tia.verification.list`: Counterparty ID.

The action and resource mapping are source-specific. Do not replace them with a generic list/read action or infer record-level access from a collection event.

## 4. Required boundaries and conditions

1. **D02 read-after-access behavior:** four list events are appended after the corresponding records have been read/assembled. A failure or lost acknowledgement can occur after data access. D02 must specify caller-result behavior, stable event identity, typed append acknowledgement, same-event read-back and UNKNOWN handling. This decision does not decide whether a read result is withheld after append failure.
2. **D02 transition atomicity:** `tia.request.transition` persists the version-checked transition and appends its event inside the Foundation repository transaction. D02 must verify the exact connection and append failure/rollback behavior; the legacy append contract still has no typed acknowledgement.
3. **Actor/scope:** preserve the authenticated employee actor and exact Business scope. No actor equivalence, scope ancestry or cross-Business access is inferred.
4. **D04 minimization:** retain only the source fields already present in the helper; do not add record payload, evidence bytes, verification rationale, credentials, secrets or unnecessary personal/commercial data.
5. **D01 operations:** an ambiguous append/read-back remains UNKNOWN / NOT_PROVABLE; no blind retry, replacement event identity or replay is authorized.
6. **Architecture/Security:** verify exact Business scoping, collection/resource references, transaction ownership and failure boundaries before any future source bridge or runtime contract.

## 5. Explicit exclusions and cross-class boundaries

- `tia.rfq.dispatch` remains the action on the Foundation EC-03 ApprovalRequest; it is not emitted by the five TIAApplication helper call sites and is not proof of external dispatch.
- The 17 application action values already listed in D05-W1-EC08-001 remain unchanged.
- `tia.tool.invoke` remains the separate FND-061 / ToolBroker actor-effect row; it is not a `TIAApplication._audit` action.
- Provider reconciliation, provider usage and model usage remain EC-09.
- Evidence registry and audit-history access remain EC-05; the exact `tia.evidence.list` commercial-process observation does not replace an EC-05 evidence registry event.
- SecretAccessAuditEvent remains EC-12; Group Tool witnessed events remain EC-10.
- Any action value not enumerated in D05-W1-EC08-001 or this decision remains UNKNOWN / NOT_PROVABLE pending an exact disposition. No wildcard is approved.

## 6. Effect on FND-062

For the shared `TIAApplication._audit` constructor row FND-062:
- FOUNDATION_ONLY now covers the 22 exact `TIAApplication._audit` action values enumerated across D05-W1-EC08-001 and this decision.
- `tia.rfq.dispatch` remains EC-03 ApprovalRequest data, not a Foundation AuditEvent action from this helper.
- Any other unlisted helper action remains UNKNOWN / NOT_PROVABLE.
- The D05 policy disposition for the exact bounded action set is closed; D02 producer/call-site completeness, actor/scope, transaction, append acknowledgement and read-after-access fault handling remain OPEN.

## 7. Non-authorization and status

This decision approves only the exact policy classification above. It does not authorize a witness mapping, Foundation-to-Group-Tool bridge, schema, API, permission, provider, credential, key, retention, export, external outreach, RFQ dispatch, offer acceptance, payment, contract, deployment, production activation or phase acceptance.

W1/#521 remains OPEN / BLOCKING W2. W0 remains ACTIVE / NOT CLOSED. D02 and D04 technical/records conditions remain open.


## 8. Delegated exact-action amendment — TIA D03 project link (2026-12-29)

Under D05 delegated decision-surrogate authority (DEC-AUTH-001/002, DEC-AUTH-004, DEC-AUTH-005 and DEC-W1-001), approve one additional exact EC-08 Foundation audit action only: **`tia.research.project.link`**, resource type **`tia_d03_research_project_link`**, produced by `TIAApplication.link_d03_project_as`. It records creation of one immutable TIA-owned reference from the exact current TradeRequest version to one existing ACTIVE D03 project version in the same authoritative Foundation Group/Company/Business scope. The actor is the authenticated Owner employee; the event resource ID is the immutable TIA link ID; the event scope is `business:{business_id}`; outcome is `completed`.

The operation requires the existing D03 `research.read` gate and the exact active project/version. It rechecks the TIA request version before write, enforces same-connection Foundation audit/link transaction, is idempotent for an exact existing binding, and rejects conflicting or stale bindings. It creates no D03 project/evidence and performs no target retrieval or external side effect. No new permission ID, catalogue definition, role mapping or grant is created; the route is Owner-only. No wildcard action is approved. Exact decision and conditions: `W1_D05_FND062_TIA_D03_PROJECT_LINK_ACTION_DISPOSITION_2026-12-29.md`.

The FND-062 exact action set is now 23 values (17 from D05-W1-EC08-001, five from this file's original §1, and this one delegated amendment). FOUNDATION_ONLY is a policy class only: it does not close D02 typed append acknowledgement/read-back/UNKNOWN handling, D01 idempotency, D04 minimization, Architecture/Security review, DB2-L or production acceptance. The PostgreSQL link repository remains optional; no migration is applied by this decision.
