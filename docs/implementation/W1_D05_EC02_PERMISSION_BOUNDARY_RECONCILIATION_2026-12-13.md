# W1 D05 EC-02 permission boundary reconciliation — 2026-12-13

**Status:** BOUNDED INPUT/MINIMIZATION SUB-GAP CLOSED; 11 D05 ROWS REMAIN UNKNOWN / NOT_PROVABLE  
**Related:** FND-003–011; FND-028–029; D04-W1-EC02-002; D02-W1-EC02-001; ARCHSEC-W1-EC02-001; PR #1427.

## 1. Implemented sub-gap

PR #1427 merged to main as `e903f2af1c4bd67b1a1a1e3ba2bc2cbb3755f883`, exact tested head `017b44a3f692cf01c945417312149b78b0fd421c`.

The following are now implemented:
- One shared case-preserving ASCII permission identifier validator: alphanumeric segment starts; hyphen/underscore inside segments; dot/colon separators; maximum 128 UTF-8 bytes; no Unicode/whitespace/normalization/truncation.
- Enforcement before `AccessController.require` and `ScopedAccessMixin.require_scope` authorization AuditEvent construction.
- Enforcement at permission-catalogue create/transition, role-permission mapping, individual/scoped grant, and InMemory/SQLite repository write boundaries.
- Invalid permission input returns fixed `InvalidRecordError` and creates no authorization AuditEvent.
- FND-005–011 event IDs no longer interpolate actor, permission or Business identifiers.
- Existing provider action `provider_usage:AI-01:classification` remains valid; provider/service components are checked as individual segments.

Exact-head checks passed: Foundation Audit Contract #49045542125; Enterprise Batch #49045542115; D05 Census #49045542150; PostgreSQL Conformance #49045542157; Append Event #49045542153 and #49045535998.

## 2. Known TIA caller subset

The existing source-characterization records identify:
- FND-003: the earlier 16-call TIA attribution is stale. Current `TIAApplication._authorize_business` raises `TIAAuthorizationError` immediately when the Business is absent; it does not call `FoundationApplication.check_business_access_as` and emits no Foundation FND-003 event. A new regression test pins this branch.
- FND-028/029: the 23 TIA source-level `_authorize` / `_authorize_business` expressions across 17 exact permission IDs reach the typed-scope Foundation producer only on the existing-Business path. The 16 helper callsites first resolve the registered Business and fail closed locally when absent.
- FND-004–011: no complete external/public caller set or all exact values is established by the bounded source review.
- FND-028/029 also have 43 injected Protocol call expressions in the broader source schedule; concrete Foundation bindings for all injected authorizers are not proven. The builder's existence is not proof of deployed production composition.

The TIA values are a known in-repository subset, not a finite global permission catalogue.

## 3. Why the 11 D05 rows remain UNKNOWN

Syntax validation and event-ID minimization do not prove:
1. Complete reachable caller set, including public API and external/runtime callers.
2. Exact ACTIVE permission catalogue membership from the authoritative runtime repository.
3. Concrete production binding of the injected `AuthorizedPlatformCommandService` and scoped authorizer Protocols.
4. Exact actor identity and scope provenance for every call path.
5. D02 typed append/commit acknowledgement, same-event read-back, lost-ack and restart/recovery semantics for these producers.
6. Branch-specific event tuple and append-failure tests for all FND-003–011 and FND-028–029 branches.

Accordingly, no D05 disposition is promoted and the queue remains **11 rows**: FND-003–011 and FND-028–029.

## 4. Required next evidence

- Read-only authoritative permission-catalogue snapshot and exact match against every proven caller value.
- Complete caller-to-composition graph for all public/injected access paths.
- Branch-specific event tuple tests and fault matrix for denied and allowed append paths.
- Source-specific D02 append outcome and same-event retry/read-back/recovery contract; no blind retry of a new UUID.
- Exact actor/resource/scope tuple comparison and no-audit-on-invalid-input regressions.

## 5. Phase status

This reconciliation is documentation/source evidence only; it does not create production catalogue data, bind runtime authorizers, grant permissions, add SQL constraints, or authorize deployment.

W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.


## 6. Follow-up guard after PostgreSQL STAGED UoW implementation

PR #1445 introduced a bounded STAGED capability for two PostgreSQL Foundation wrappers. The follow-up implementation requires explicit call-site opt-in (`allow_staged=True`); the default remains false and the ordinary append port returns UNKNOWN inside a caller-owned transaction. TIAApplication's injected authorization calls do not opt in, so the 16 FND-003 and 23 FND-028/029 TIA source expressions remain subject to the existing D05 UNKNOWN / NOT_PROVABLE status until exact caller, actor, scope, catalogue and same-UoW composition evidence is complete. No TIA producer is promoted by the PostgreSQL Foundation capability.


## 7. Current-main TIA missing-Business branch correction — 2026-12-13

Current `src/tia/application.py::TIAApplication._authorize_business` checks `foundation.repository.businesses.get(business_id)`. If absent, it raises the fixed `TIAAuthorizationError("Business scope is not available")` before calling `_authorize`; it does not invoke `FoundationApplication.check_business_access_as` or `AccessController.require`. If present, it constructs `Scope(business.group_id, business.company_id, business.business_id)` and calls `_authorize`, which delegates to `FoundationApplication.check_scope_access_as` and the Foundation scoped authorization path.

PR #1450 adds a regression test that replaces `check_business_access_as` with a failing sentinel, invokes the missing-Business helper branch, asserts the TIA authorization error, and proves the Foundation audit-event list is unchanged. Therefore the previously recorded 16 TIA helper callsites are not FND-003 producers on the missing-Business branch. The 23 TIA authorization expressions remain a bounded caller subset for FND-028/029 only when the Business exists. This correction does not close FND-003 or FND-028/029 globally: other callers, exact ACTIVE catalogue state, public/runtime composition and typed append/recovery evidence remain open.


## 8. Bounded TIA existing-Business event tuple tests — 2026-12-13

PR #1452 merged as `700c07de7c2a6d6da49c44ccf86ecfcaa36c3663`. The TIA application test fixture now registers the 17 exact permission IDs from the bounded current-main caller census and invokes the existing-Business `_authorize_business` path for each. It asserts the FND-029 event's exact actor, action, resource type, resource ID, Business scope key and allowed outcome. Exact-head Enterprise Batch and Append Event checks succeeded.

This is bounded source/test evidence only. It does not prove that the 17 IDs exhaust all public/runtime callers, that they are present in an authoritative production ACTIVE catalogue, that the 43 injected Protocol calls bind to Foundation, or that FND-028 denial and D02 append/lost-ack/restart paths are closed. The 11 D05 rows remain UNKNOWN / NOT_PROVABLE.


## 9. FND-003–011 branch tuple matrix — 2026-12-13

PR #1454 merged as `8193d3f693f95d9a90388299d3881d6618edac46`. A single regression matrix now exercises all nine `AccessController.require` event branches and asserts event-ID family, actor, exact permission action, Business resource type/ID, Business scope key, outcome and fixed reason. It covers target-not-found, missing/inactive permission, unknown employee, no assignment, no role mapping, inactive identity, no active grant, missing Owner approval for Owner-reserved permission, and successful authorization. The test resets the identity to ACTIVE after the inactive-identity branch so the no-grant branch is independently reached.

This closes the bounded source-branch event-tuple test gap only. It does not establish all callers, exact active production catalogue membership, production composition, typed append acknowledgement, stable retry identity, exact-event read-back, lost-ack or restart recovery. FND-003–011 remain D05 UNKNOWN / NOT_PROVABLE.


## 10. FND-028/029 exact scoped branch tuple matrix — 2026-12-13

PR #1456 merged as `4c07fa56b1952a3b9f5299de62fddfc4d747d877`. The regression matrix exercises all eight `ScopedAccessMixin.require_scope` denial conditions plus the allowed path and asserts event-ID family, actor, exact permission action, Business resource type/ID, exact Business scope key, outcome and fixed reason. It includes nonexistent/inconsistent scope, missing/inactive permission, unknown employee, missing assignment, missing role-permission mapping, inactive workforce identity, missing scoped grant and missing exact-scope Owner approval.

This closes the bounded shared-producer branch tuple test gap only. Denial append remains best-effort and D01 durable denial visibility is not established. Complete callers, active production catalogue, typed same-event read-back/lost-ack/restart and all D05 row dispositions remain open.


## 11. Canonical reconciliation of FND-028/029 branch matrix — 2026-12-13

PR #1457 records the PR #1456 branch tuple matrix in the canonical Master Execution Plan and Phase Tracker. All eight scoped denial conditions plus allowed FND-029 have exact branch-level event tuple assertions. This remains bounded source/test evidence, not complete producer population, production composition, D02 recovery acceptance or D01 durable denial visibility. The 11 D05 rows remain UNKNOWN / NOT_PROVABLE.
