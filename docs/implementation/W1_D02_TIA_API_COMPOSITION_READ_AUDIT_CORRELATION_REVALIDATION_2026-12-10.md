# W1 D02 — TIA API Composition, Read-Audit and Correlation Revalidation (2026-12-10)

**Evidence baseline:** `main` at `a35b224357936ffeb83e032226bf7f49b44c79d6`  
**Related decisions:** D05-W1-EC08-001; D05-W1-FND062-001; D04 EC-08 commercial application provenance proposal and correlation addenda; D02 EC-08 producer mapping  
**Status:** BOUNDED CURRENT-MAIN SOURCE REVALIDATION — D02 CONTRACT OPEN; D04 PROPOSAL NOT ACCEPTED  
**Purpose:** join the exact TIA API composition, read-after-access audit behavior and ambient correlation semantics without claiming production route activation or append acknowledgement.

## 1. Current-main source inventory

| Source | Current-main blob SHA | Evidence |
|---|---|---|
| `src/tia/application.py` | `43a071f2f7494d21af27d99ef92778a885ef45e9` | TIAApplication helper, all 25 audit callsites, operation ordering |
| `src/ai_group_api/app.py` | `87a9c4745f31a88dee76e5039c49e6423226cc4c` | Optional TIA injection, Foundation identity check, route registration, default app |
| `src/ai_group_api/middleware.py` | `e24c6a35499f6af76ade27a14cac648e53fb3e74` | Correlation header validation and ContextVar binding |
| `src/ai_group_api/tia_requests.py` | `8345789b2cb417012beeb416b4b193a39cfc3ab9` | Request/list/read/transition/discovery-candidate API route adapters |
| `src/group_foundation/repository.py` | `af4ec7413a4a4f634fe77f022322256adea49528` | AuditEvent correlation default and legacy append contract |
| `src/group_foundation/correlation.py` | `17aaa6cef64d73148d955b04da6d65f569590f77` | Ambient ContextVar and fallback generation |
| `tests/test_api_tia_requests.py` | `e0ade3dbd97b7cea56468f7a41c515b8219a7c4c` | API request, read/list and transition tests |
| `tests/test_api_app.py` | `bdb1c00aea41aec1d15c996527472a0d8d40bd7b` | Middleware-only correlation tests |

## 2. TIA API composition — capability exists; production composition not proven

`create_app()` accepts an optional `tia_application`. When supplied, it:
1. requires a Foundation application;
2. verifies `tia_application.foundation is foundation_application`;
3. registers TIA request, commercial, outreach, analysis and reporting routes.

The module-level ASGI object is created by `app = create_app()` with no `tia_application` argument, so this default app does not register the TIA routes.

A bounded exact-constructor search for `TIAApplication(` returned test construction sites only. The API tests construct a TIAApplication and pass it to `create_app(tia_application=...)`. No non-test in-repository TIAApplication composition root was identified in this search.

**Disposition:** the API has a source-level injection capability and test composition, but a production TIAApplication/API composition is **NOT IDENTIFIED / UNKNOWN**. This is not proof that no external deployment wiring exists. Do not claim the default ASGI app exposes TIA routes or that TIA is production-active.

## 3. Correlation propagation — conditional, not producer-supplied

Current source behavior:
- `CorrelationIdMiddleware` accepts a bounded `x-correlation-id` header or replaces malformed/untrusted input with a generated UUID.
- It stores the selected value in ASGI request state and binds it through `correlation_context(correlation_id)` around the downstream ASGI application call.
- `create_app` installs this middleware for the app.
- `TIAApplication._audit` does not pass `correlation_id` explicitly.
- Foundation `AuditEvent.correlation_id` uses `current_correlation_id()` as its default factory. It receives the ambient ContextVar value when one is bound; otherwise it receives a new UUID-hex fallback at event construction.

Therefore, if a TIA route is invoked through an app with `tia_application` injected and the middleware is active, the event can inherit the request correlation. Direct TIA facade calls outside that context receive Foundation-generated fallback correlation values. The value's presence is not proof of trusted request provenance.

The existing `tests/test_api_app.py` tests the middleware's own valid-header propagation and malformed-header replacement. The inspected `tests/test_api_tia_requests.py` constructs the TIA app and checks audit action presence, but does not assert the exact correlation ID on the persisted TIA Foundation event. Middleware tests alone do not prove TIA route-to-persisted-event correlation.

**D04 status:** the correlation addendum and default-semantics correction remain source proposals, NOT ACCEPTED. D02 has not selected explicit correlation injection, required ambient context, or a versioned correlation contract.

## 4. Exact read-after-access event paths

The following eight exact TIA application read/list actions are observed in current `TIAApplication._audit` callsites:

| Action | Source operation | Data read before audit | Event resource type / ID |
|---|---|---|---|
| `tia.request.list` | `list_trade_requests_as` | `list_for_business` | `trade_request_collection` / Business ID |
| `tia.request.read` | `get_trade_request_as` | `get_for_business` | `trade_request` / request ID |
| `tia.discovery.candidates.list` | `list_discovery_candidates_as` | request read, candidate list, exact request-scope filtering | `discovery_candidate_collection` / request ID |
| `tia.counterparty.read` | `get_counterparty_as` | counterparty get | `counterparty` / counterparty ID |
| `tia.evidence.list` | `list_counterparty_evidence_as` | counterparty read, evidence list and exact scope filtering | `evidence_collection` / counterparty ID |
| `tia.verification.list` | `list_verification_checks_as` | counterparty read and verification list | `verification_check_collection` / counterparty ID |
| `tia.rfq.read` | `get_rfq_as` | RFQ get | `rfq_draft` / RFQ ID |
| `tia.offer.read` | `list_offers_as` | offer list for request | `trade_request` / request ID |

All eight are Foundation application audit events with the authenticated employee actor, `scope_key=business:{business_id}`, fixed `outcome=completed`, fresh random `tia-audit:{uuid4().hex}` event ID and no explicit source correlation argument. The exact action policy disposition is FOUNDATION_ONLY under the FND-062 row-level disposition, as supplemented by D05-W1-FND062-001.

### Failure behavior established by source ordering

For these read/list methods, repository data is fetched and scoped before `_audit` is called. The helper calls legacy `foundation.repository.append_audit(event)` directly; the read and append are not enclosed in one explicit Foundation transaction in the inspected methods.

If append raises:
- the application method does not return its normal record/list result;
- the API route's error translator re-raises unrecognized exceptions;
- the records have nevertheless already been read inside the service before the append failure;
- the source has no typed COMMITTED / REJECTED / UNKNOWN receipt, deterministic event identity or exact same-event read-back.

Thus “no response payload returned” is not equivalent to “no data access occurred,” and a failed/ambiguous append is not proof that the read was not audited. D01/D02 must keep access occurrence and audit-delivery outcome separate.

## 5. Transition path is different from read-after-access

`tia.request.transition`:
1. authorizes the exact Business scope;
2. reads the current request and checks the expected version;
3. validates the finite TradeRequest transition graph;
4. opens `foundation.repository.transaction()`;
5. saves the updated request and appends the audit event before leaving the transaction.

This is a local transaction-wrapped mutation/audit path, unlike the eight read/list paths. The source does not prove typed append acknowledgement, deterministic event identity, transaction-owner receipt or recovery after ambiguous commit acknowledgement. Do not assume that the transaction context proves independent durability or a complete end-to-end transaction across any external service.

The D05 policy classification is FOUNDATION_ONLY; the exact transition and append-failure behavior remain D02 technical conditions.

## 6. Existing tests and limits

| Test evidence | What it supports | What it does not establish |
|---|---|---|
| `test_api_tia_requests.py` request create/list/read/transition test | Exercises API list/read/transition and asserts presence of create/list/read/transition action names | Exact event tuple/order/count, persisted correlation value, append rejection/append-then-error/lost-ack behavior |
| `test_api_tia_requests.py` evidence-list route test | Exercises evidence list response after evidence creation | The assertion checks create/read/add actions, not `tia.evidence.list` event presence or append failure |
| `test_api_tia_requests.py` broader commercial flow test | Checks presence of RFQ/offer/analysis/risk/report actions | Exact read-event deltas, complete correlation chain, read-after-access fault semantics |
| `test_api_app.py` middleware tests | Valid header propagation, malformed header replacement and response header | No TIAApplication composition or persisted TIA event assertion |

The test Foundation repository in the API fixture implements `append_audit` by appending to an in-memory list. It does not inject a pre-commit rejection, append-then-error, lost commit acknowledgement or exact event read-back.

No new tests were run as part of this documentation review.

## 7. D02 closure requirements

1. Verify that the production deployment actually invokes `build_postgres_tia_composition` with the approved Foundation/authentication configuration and registers the TIA routes before claiming deployed TIA API reachability.
2. Decide whether TIA application calls must execute under an authenticated request correlation context or receive an explicit source correlation value; retain provenance and never equate correlation with event identity.
3. Define stable event identity for each semantic read/transition attempt, separate from request correlation and resource ID.
4. Define typed append acknowledgement and exact same-event read-back with UNKNOWN for incomplete/unavailable lookup; do not blindly append a new random event after an ambiguous acknowledgement.
5. Fault-test each read/list family after data access: append rejected before commit, append committed then raised, lost acknowledgement, caller result withheld, repeated request and process restart.
6. Fault-test the transition transaction: append failure before commit, commit acknowledgement loss, exact read-back and version-conflict behavior.
7. Preserve D05 FOUNDATION_ONLY classification; no witness event is added by this note.
8. Keep D01 operational reporting honest: data accessed, caller response withheld and audit delivery UNKNOWN are distinct facts.

## 8. Status and non-authorization

- D05 classification for the five additional list/transition actions: recorded in D05-W1-FND062-001; FOUNDATION_ONLY.
- D05 classification for the exact TIAApplication helper action set: FOUNDATION_ONLY for the 22 enumerated actions under the updated FND-062 row-level disposition.
- TIA business HTTP source composition: reusable PostgreSQL factory exists; production deployment invocation NOT IDENTIFIED; external wiring UNKNOWN.
- Ambient correlation inheritance: source capability proven; TIA persisted-event integration NOT PROVEN.
- Read-after-access append/ack/read-back behavior: OPEN.
- Stable source event identity and typed append receipt: OPEN.
- D04 correlation/provenance proposal: NOT ACCEPTED.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2.

Documentation/source revalidation only. No runtime, API, schema, tests, permissions, provider, credentials, keys, retention, export, deployment, production behavior or external action is changed or authorized.

## 9. PostgreSQL business HTTP composition revalidation — 16 December 2026

The earlier bounded negative constructor search is superseded for the **TIA business HTTP application** by the merged source factory `src/tia/postgres_runtime.py`.

`build_postgres_tia_composition`:
- requires a caller-managed PostgreSQL connection;
- requires `foundation_application.repository.connection` to be the exact same object;
- composes eleven PostgreSQL TIA business repositories on that connection and verifies their identity;
- wires the TIA services and injects the resulting `TIAApplication` into `create_app` with the same Foundation application;
- accepts the existing PostgreSQL D03 project-link repository only when it shares that connection;
- does not apply migrations, own the connection lifecycle, start workers, activate providers or perform outbound commercial actions.

PR #1644 also removed direct TIA business/approval lookups against concrete in-memory mappings, added the shared-connection guard for TradeRequest create/transition, and proved a PostgreSQL request-write/ Foundation-action-audit vertical slice. The integration tests cover success, missing-Business denial and rollback when Foundation action-audit append fails.

Exact-head CI:
- PR #1644: PostgreSQL Persistence Conformance 522 passed; Final Enterprise Batch 1,055 passed with zero failures/errors/skips.
- PR #1645: PostgreSQL Persistence Conformance 533 passed; Final Enterprise Batch 1,055 passed with zero failures/errors/skips; TIA Operational Acceptance 61 passed; D03, Discovery Provider, Governed Provider, census and ledger checks succeeded.

### Updated status

- Non-test source composition: **EXISTS** for the TIA business HTTP application through `src/tia/postgres_runtime.py`.
- Route registration: **PROVEN at factory/test level**; the factory uses the existing `create_app` route-registration path.
- Default ASGI application: **UNCHANGED**; module-level `app = create_app()` still supplies no TIA application.
- Production deployment invocation / API reachability: **NOT IDENTIFIED / UNKNOWN**. No source deployment caller was found.
- Persisted HTTP correlation and read-after-access audit acknowledgement/read-back: **OPEN**. The new request write vertical slice does not close the eight read/list event paths or the full D02 event-identity/correlation contract.
- D05 classification remains FOUNDATION_ONLY. No witness event or new policy class is introduced.
- W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; DB2-L/#1358 OPEN; TIA Production/#455 BLOCKED.

The new factory is a reusable delegated engineering capability, not a production activation. No Supabase database was inspected, migrated or written during these merges. Supabase verification remains deferred until the database integration step.
