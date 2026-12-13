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
- FND-003: 16 TIA `_authorize_business` expressions across 11 exact permission IDs. This reaches FND-003 only when the Business is absent; with an existing Business the same helper takes the scoped FND-028/029 path.
- FND-028/029: 23 TIA source-level `_authorize` / `_authorize_business` expressions across 17 exact permission IDs. The TIA helper uses typed Group/Company/Business Scope on these paths.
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
