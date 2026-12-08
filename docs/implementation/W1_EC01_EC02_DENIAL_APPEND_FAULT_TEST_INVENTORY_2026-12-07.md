# W1 EC-01 / EC-02 Denial-Append Fault-Test Inventory and Requirements

**Date:** 2026-12-07  
**Status:** Bounded current-main test inventory and proposed test requirements — NOT test execution or runtime acceptance  
**Inspected source baseline:** `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** D02 v0.2 draft; EC-01 and EC-02 exact source maps; D01/D04 operational and records review.

## 1. Purpose and evidence rule

This inventory separates tests that exercise ordinary denial/authentication behavior from tests that inject an audit append failure after a denial has already been determined. Only the latter establish denial-append fault behavior.

A test that asserts an audit event exists on a normal failure path does not prove behavior when `append_audit` itself raises. A test that proves rollback for a successful mutation/session path does not prove denial preservation. No tests were executed for this inventory.

## 2. EC-01 — observed existing tests

| Test | What it establishes | What it does not establish |
|---|---|---|
| `tests/test_trusted_identity.py::test_authentication_success_and_failure_are_audited_without_credentials` | Normal successful authentication and ordinary verifier failure are audited; credential values are not included in the inspected event representation | Does not inject append failure during the failed-authentication path or prove AuthenticationError preservation when append fails |
| `tests/test_request_boundary.py::test_missing_credential_is_audited_with_request_correlation` | Missing credential raises AccessDeniedError and normally appends the expected SYSTEM/denied event with correlation | Does not inject request-boundary append failure |
| `tests/test_request_boundary.py::test_malformed_provider_claims_are_audited_as_authentication_failure` | Malformed provider claims raise AuthenticationError and normally append the failure event without credential disclosure | Does not inject append failure |
| `tests/test_request_boundary.py::test_immediate_context_validation_failure_revokes_new_session` | A post-authentication context validation failure revokes the newly issued session and normally records the boundary denial | Does not inject denial-event append failure; does not establish a trusted exception-channel acknowledgement |
| `tests/test_request_boundary.py::test_revoked_session_cannot_reenter_protected_request_boundary` | A revoked session cannot re-enter protected work; ordinary denial event is recorded | Does not inject denial-event append failure |
| `tests/test_session_administration_atomicity.py` session/revocation/inventory append-failure cases | Selected successful session mutation/inventory operations roll back or leave the connection idle when their audit append fails | These are different source paths and do not establish failed-authentication or request-denial preservation |

### EC-01 inventory result

The inspected tests provide normal-path denial/authentication evidence, credential-minimization evidence and selected success-path transaction rollback evidence. Bounded code/test search did not locate a dedicated append-failure injection test for:
- human authentication failure in `FoundationApplication.authenticate`;
- post-verification workforce/identity denial;
- workload authentication failure or workload identity/assignment denial;
- `RequestAuthenticationGuard` missing-credential, immediate-context-validation or `require_context` denial.

Disposition: **DENIAL-APPEND-FAILURE COVERAGE NOT FOUND IN BOUNDED SEARCH / NOT PROVEN.** This is not a repository-wide proof that no such test exists.

## 3. EC-02 — observed existing tests

| Test | What it establishes | What it does not establish |
|---|---|---|
| `tests/test_scoped_access_control.py::test_denial_audit_append_failure_replaces_scoped_access_denial` | Explicitly injects a failing `append_audit` and characterizes the current defect: RuntimeError replaces the expected AccessDeniedError | It is not a passing denial-preservation regression; it documents the failure behavior |
| Other allow/deny/scope tests in `tests/test_scoped_access_control.py` | Exercise normal authorization outcomes and selected scope behavior | Do not establish append-failure handling except for the explicit characterization test above |
| `tests/test_foundation.py` AccessController authorization tests | Exercise ordinary Business authorization decisions and resulting audit outcomes | Bounded search did not identify an injected append-failure case for legacy `AccessController.require` |

### EC-02 inventory result

- Scoped authorization has an explicit failing fault-characterization test.
- Legacy Business `AccessController.require` has the same append-before-raise structural risk, but an equivalent injected-append test was not located in the bounded search.
- Normal denial tests must not be counted as denial-append-failure coverage.
- Allowed-path append failure remains a separate availability/evidence case and must not be classified as DENIED.
- Missing/inconsistent target paths must preserve `RecordNotFoundError`, even where the source audit outcome is encoded as `denied`.

Disposition: **SCOPED PATH DEFECT CHARACTERIZED; LEGACY PATH FAULT COVERAGE NOT FOUND IN BOUNDED SEARCH / NOT PROVEN.** No fix is authorized by this inventory.

## 4. Required fault-test matrix before runtime acceptance

| Class / path | Injected condition | Required caller-visible result | Required side-effect assertions |
|---|---|---|---|
| EC-01 human credential verification | Failure append raises | Original AuthenticationError remains | No authenticated context/session; no credential disclosure; append failure separately classified |
| EC-01 workforce identity denial | Denial append raises | Original AccessDeniedError remains | No session or protected operation; exact SYSTEM/employee/principal provenance retained where source supports it |
| EC-01 workload credential failure | Failure append raises after verifier/replay decision | Original authentication/denial result remains | Replay-marker consumption remains its own earlier boundary; no business permission granted |
| EC-01 workload principal/assignment denial | Denial append raises | Original AccessDeniedError remains | No authenticated workload session or protected operation; exact requested role/scope remains bound |
| EC-01 request missing credential | Direct request-boundary append raises | Original AccessDeniedError remains | No context created; no credential persisted; request correlation handling remains explicit |
| EC-01 request context denial | Boundary-denial append raises | Original AccessDeniedError remains | Newly issued session revocation result remains distinct; protected request is not entered |
| EC-02 legacy Business denial | Denial append raises | AccessDeniedError remains for authorization denial | No protected operation; no false allow; source identity/scope/actor preserved |
| EC-02 legacy missing Business | Denial append raises | RecordNotFoundError remains | Not relabelled as authorization denial; no protected operation |
| EC-02 scoped denial | Denial append raises | AccessDeniedError remains | Exact Group/Company/Business scope preserved; no protected operation |
| EC-02 scoped missing/inconsistent scope | Denial append raises | RecordNotFoundError remains | No scope widening; no protected operation |
| EC-02 allowed evaluation | Allowed-event append raises | Source-specific failure behavior explicitly specified | Must not be relabelled DENIED; no accidental assumption that an allowed result was durably evidenced |
| EC-02 scoped grant/revoke | Mutation commits or may commit before append rejection/lost acknowledgement | Boundary-specific UNKNOWN where commit cannot be disproven | Same-identity read-only resolution; no blind duplicate grant/revoke; exact scope checked |
| EC-02 role-permission revoke | Narrow Company/Business mapping revoked | Result and event scope preserve exact stored mapping scope | No Group-scope broadening in the evidence record |

These are proposed test cases and assertions, not completed tests. The exact test owner, fixture, adapter and command must be selected against the implementation contract after D02 acceptance. The test design must not presume that an operational exception channel exists.

## 5. Operational failure channel constraint

D01 review does not establish a trusted exact-scope incident-creation API, stable idempotent incident identity, trusted internal-notification creation/acknowledgement API or external delivery receipt for this exception path. Therefore:
- do not call low-level incident/inbox persistence directly as a substitute;
- do not create a parallel exception queue;
- do not claim alert delivery or human acknowledgement;
- preserve the original denial and record the evidence-channel failure as UNKNOWN / NOT_PROVABLE until an already governed channel and its acknowledgement are proven.

## 6. Status and non-authorization

No tests were run. No runtime fix, API, schema, permission, provider, credential, key, exception queue, incident/notification API, retention rule, replay/restore action, deployment or production behavior is approved.

D02 v0.2 remains DRAFT / NOT ACCEPTED. W0 ACTIVE / NOT CLOSED. W1/#521 OPEN / BLOCKING W2. W2–W7 unaccepted. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7.
