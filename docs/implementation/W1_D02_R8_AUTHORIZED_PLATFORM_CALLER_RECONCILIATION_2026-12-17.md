# W1 D02 R8 — AuthorizedPlatformCommandService current-main caller reconciliation

**Review date:** 17 December 2026  
**Baseline:** main `b9c9ef7ffcd1e27f56b3416105c82397c78a476f`  
**Disposition:** SOURCE-LEVEL CALLER HARDENING CONFIRMED; PRODUCTION REACHABILITY UNKNOWN

## 1. Why this reconciliation is needed

Older W1 notes described six `AuthorizedPlatformCommandService` expressions as injected low-level `AccessController.require` calls. That description was superseded by PR #1514 (`75066d9af251ff1f390fd04d73e9379b2d6e0181`). Current source has no `self.access.require` calls in this service. Its constructor requires an actual `FoundationApplication`, and its six authorization operations call the trusted Foundation business facade.

This removes the former low-level injected-controller ambiguity for these six source expressions. It does **not** establish that the service is constructed or invoked by a production application.

## 2. Exact current source mapping

Source: `src/ai_group_platform/authorized_service.py`.

| Operation | Foundation permission input | Business ID source | Trusted actor/context |
|---|---|---|---|
| `publish_event` | `platform.event.publish` | `envelope.business_id` | `request_guard.bind(request)` context passed to `check_business_access_as` |
| `create_schedule` | `platform.schedule.manage` | `schedule.business_id` | Same |
| `set_schedule_enabled` | `platform.schedule.manage` | explicit `business_id` argument | Same; actor is also read from `context.principal.employee_id` for the scheduler record |
| `get_schedule_status` | `platform.schedule.audit.read` | explicit `business_id` argument | Same |
| `list_schedule_control_history` | `platform.schedule.audit.read` | explicit `business_id` argument | Same; actor is also read from `context.principal.employee_id` |
| `list_dead_letters` | `platform.dead_letter.read` | explicit `business_id` argument | Same |

Constructor requirements:
- `runtime` and `request_guard` must be non-null.
- `foundation_application` must satisfy `isinstance(..., FoundationApplication)`; arbitrary access-controller objects are rejected.
- Every operation enters the request guard and passes its returned context to `FoundationApplication.check_business_access_as`.
- The Foundation facade validates the trusted context and resolves the exact Business scope before the low-level AccessController evaluation.

## 3. Construction and reachability evidence

Bounded repository searches for `AuthorizedPlatformCommandService(` and imports found only:
- `tests/test_platform_authorized_service.py`
- `tests/test_sla_schedule_control_authorization.py`
- `tests/test_foundation_sla_schedule_control_integration.py`

No non-test source constructor or application factory caller was found in the bounded repository search. This is not proof that an external package, deployment loader, reflection path or unindexed runtime composition does not exist. External invocation remains UNKNOWN / OWNER-GATED.

## 4. Corrected current caller inventory

- Three direct `AccessController.require` expressions remain in `FoundationApplication`: `check_business_access_as`, `get_business_as`, and `transition_incident_as`; each derives the employee through the Foundation-owned trusted-context validator.
- The six former `AuthorizedPlatformCommandService` low-level injected calls are now six callers of the trusted Foundation Business facade, with source-visible exact permission literals and Business ID inputs as listed above.
- The separate 38 injected `require_scope` authorizer bindings remain unproven. Do not combine them with the six facade callers.
- No active production catalogue snapshot, role mapping, employee assignment, individual Business grant, deployed ingress or runtime factory binding was inspected.

## 5. D02 / D05 impact

This update narrows source uncertainty for the six platform-command operations: their source class now requires the Foundation application boundary and supplies exact permission/Business inputs. It does not establish production reachability or authoritative ACTIVE catalogue/grant state, and it does not prove the external runtime path or transaction-owner composition.

Accordingly:
- Retire the stale phrase “six injected AccessController.require callers” for current main.
- Track these six as **Foundation-facade source callers; test-only in-repository construction found; production reachability UNKNOWN**.
- Keep the 38 injected `require_scope` bindings separately OPEN.
- Keep all 11 D05 EC-02 rows UNKNOWN / NOT_PROVABLE and D02 global R8 OPEN. No row is promoted by this source correction.

No production code, permissions, grants, credentials, identity, schema, migration, provider, runtime composition, cloud resource or deployment changed. No new composition root is authorized or proposed.
