# D02-W1-EC02-005 — source identity, immutable event fields and bounded sink disposition

**Date:** 2026-12-13  
**Status:** ACCEPT-WITH-BOUNDS — EC-02 synchronous authorization evaluation only  
**Authority:** Temporary D02 technical decision-surrogate under DEC-AUTH-001/002, DEC-W1-001 and TIA-DEC-2026-12-10-01  
**Related:** D02-W1-EC02-001/003/004; D04-W1-EC02-002/003; D05 FND-003–011/FND-028–029; Issue #521

## 1. Source boundary

This decision covers only:
- `AccessController.require` — FND-003–011.
- `ScopedAccessMixin.require_scope` — FND-028–029.
- The direct FoundationApplication facade paths that bind those producers to the Foundation repository.
- The TIA existing-Business authorization subset that enters `FoundationApplication.check_scope_access_as`.
- Explicit SQLite and PostgreSQL Foundation audit adapters as separately evidenced below.

It does not cover mutating permission grant/revoke producers FND-030/031 or any other audit producer family.

## 2. R1 — per-evaluation identity and no-retry semantics

**ACCEPT-WITH-BOUNDS for this synchronous read-only source class:**

1. Each authorization evaluation constructs one branch-specific event ID from a fixed source/branch prefix plus one UUID generated at the event-construction point.
2. The event object is immutable and is passed once to the typed `append_audit_once` verifier; the receipt must echo that exact event ID and the SHA-256 fingerprint of the exact immutable preimage.
3. The source does not automatically retry, replay, generate a replacement ID or infer commit from an exception. An UNKNOWN/unconfirmed result remains unresolved. A later caller invocation is a new authorization evaluation and receives a new event ID.
4. This is a single-attempt identity contract, not durable same-event recovery across process restart. A future D01 gap record must reference the original event ID; it must not synthesize a replacement audit event.

**R1 remains OPEN** for durable denial-gap reconciliation, producers that retry/replay, and all other event families. No source preimage journal or cross-restart idempotency is claimed.

## 3. R2 — exact immutable fields and source validation

**ACCEPT-WITH-BOUNDS for this source class**, implementing D04-W1-EC02-003 before adapter append:

- exact ten-field immutable AuditEvent envelope;
- fixed branch/UUID event ID form;
- actor/resource/correlation identifier bounds;
- exact permission grammar from D04-W1-EC02-002;
- closed resource-type, scope-key, outcome and reason vocabularies;
- UTC timestamp validation;
- canonical fingerprint over the exact immutable fields.

Invalid envelopes are not passed to any adapter. An invalid allowed event remains fail-closed; an invalid denied event cannot replace the original denial. This is not a generic Foundation AuditEvent validator and must not be generalized to other producers.

## 4. R8 — source-to-sink mapping

**ACCEPT-WITH-BOUNDS for the direct Foundation-bound EC-02 path; OPEN for the broader caller population.**

- Both producer methods call the shared Foundation typed append verifier.
- Direct FoundationApplication facades bind the access controller to the Foundation repository.
- The bounded TIA existing-Business path delegates through FoundationApplication and retains `allow_staged=False`.
- SQLite reference behavior is transaction-owner append plus exact event-ID lookup after duplicate/exception; COMMITTED is returned only for exact confirmation. This is reference-adapter evidence.
- PostgreSQL standalone behavior performs exact primary lookup/append/read-back in its owned transaction; explicit STAGED is permitted only for the two recorded PostgreSQL Foundation UoW callsites with `allow_staged=True` and exact same-connection transaction reference. Ordinary calls, TIA and injected Protocol callers default to `allow_staged=False`.

The D05 matrix still records six injected AccessController callers and 38 injected `require_scope` authorizer bindings without proven Foundation composition. Those callsites, external ingress, live catalogue membership and production binding remain UNKNOWN. Therefore R8 is not closed for the 11 D05 rows or globally.

## 5. Adapter non-generalization

| Adapter / path | Accepted statement |
|---|---|
| In-memory | Deterministic test/reference behavior only; no durability claim. |
| SQLite | Exact bounded reference append/lookup semantics from its own implementation and tests; no PostgreSQL or production inference. |
| PostgreSQL | Exact primary transaction/lookup behavior and explicit STAGED opt-in only for named same-connection Foundation UoWs; no global PostgreSQL guarantee for arbitrary injected callers. |
| Other producers / adapters | Not covered. |

## 6. Required regression evidence

- exact event tuple tests remain green for all FND-003–011 and FND-028–029 branches;
- invalid actor/resource/scope/reason/time/correlation/event-ID metadata is rejected before adapter invocation;
- denied/not-found primary outcomes remain unchanged when metadata validation or append fails;
- allowed operations remain blocked when the event envelope or typed receipt is unconfirmed;
- SQLite and PostgreSQL focused suites run separately; no cross-adapter assertion is inferred;
- exact-head Final Enterprise Batch and Project Activity Ledger succeed before merge.

## 7. Non-claims

This decision does not close global R1/R2/R8, D05 caller completeness, active permission-catalogue membership, production composition, durable denial-gap visibility, cross-restart recovery, mutating producer semantics, production durability, independent witness custody or W1.

**Disposition:** R1 and R2 ACCEPT-WITH-BOUNDS for the EC-02 single-attempt synchronous authorization event source after the validator implementation; R8 ACCEPT-WITH-BOUNDS only for the direct Foundation-bound sink path and remains OPEN for injected callers and the 11-row D05 population.


## 8. Current-main correction — AuthorizedPlatformCommandService six-call source mapping (17 December 2026)

The older statement that six injected `AccessController.require` callers remain is superseded by PR #1514. Current `src/ai_group_platform/authorized_service.py` requires an actual `FoundationApplication` and routes six operations through `check_business_access_as` using a request-guard-bound `TrustedRequestContext`.

Exact source permissions and Business inputs:
- `publish_event`: `platform.event.publish`, `envelope.business_id`.
- `create_schedule`: `platform.schedule.manage`, `schedule.business_id`.
- `set_schedule_enabled`: `platform.schedule.manage`, explicit `business_id`.
- `get_schedule_status` and `list_schedule_control_history`: `platform.schedule.audit.read`, explicit `business_id`.
- `list_dead_letters`: `platform.dead_letter.read`, explicit `business_id`.

The six source expressions are no longer injected low-level AccessController calls. Bounded constructor/import searches find only test construction in `test_platform_authorized_service.py`, `test_sla_schedule_control_authorization.py`, and `test_foundation_sla_schedule_control_integration.py`; no non-test source constructor or application factory caller was found. External runtime invocation remains UNKNOWN / OWNER-GATED.

Current inventory is therefore three direct FoundationApplication-owned `AccessController.require` expressions, six Foundation-facade source callers with test-only in-repository construction found, and 38 separate injected `require_scope` bindings still unproven. The 38 must not be conflated with these six.

This narrows source-level R8 uncertainty but proves neither production reachability nor ACTIVE catalogue/grant state. All 11 D05 rows remain UNKNOWN / NOT_PROVABLE; D02 global R8 remains OPEN. See `W1_D02_R8_AUTHORIZED_PLATFORM_CALLER_RECONCILIATION_2026-12-17.md`.
