# W1 A4 — Secret denial preservation and separate exception-channel reconciliation

**Date:** 2026-12-07  
**Status:** DEFECT CONFIRMED / FIX AND EXCEPTION CHANNEL OPEN  
**Scope:** Current PR branch source and test inspection for SecretAccessService F-02, with D01/D02/Architecture-Security operational boundary reconciliation.  
**Authority:** Documentation/source reconciliation only. No runtime implementation, new exception API, queue, schema, permission, provider, credential, key, deployment or production action is authorized.

## 1. Executive disposition

The current `src/group_foundation/secrets.py` confirms the F-02 defect. `SecretAccessService._authorize` calls `self.audit.record(SecretAccessAuditEvent(... outcome="denied"...))` before raising `AccessDeniedError`. If `record` raises, the sink exception escapes and replaces the intended denial. The provider is not called after this denial path, but the caller-facing result is no longer the authorization denial.

The focused test `tests/test_secret_provider.py::test_denial_audit_append_failure_replaces_access_denied` deliberately asserts this behavior: it expects the sink `RuntimeError`, verifies one attempted `denied` event, and verifies the SecretStore read count remains zero. This is defect characterization, not a passing regression or a fix.

The required invariant is clear and already present in the approved D05/D01 direction and D02 technical contract: **authorization denial remains denial even when denial-evidence append fails**. Audit failure must not turn denial into allow, trigger protected work, or replace the denial returned to the caller. The append failure is a separate operational fact.

The separate operational exception/alert channel is not currently established for this EC-12 use case. D01 requires reuse of existing incident/outbox/internal-notification systems where an authorized trusted boundary exists, but the inspected evidence does not prove a trusted exact-scope creation API, cross-record acknowledgement, independent failure domain, or external delivery. Do not call low-level SQLite incident/inbox writes directly and do not create a parallel queue.

**A4 disposition: DEFECT CONFIRMED / FIX AND EXCEPTION CHANNEL OPEN.**

## 2. Exact source behavior

### 2.1 SecretAccessService denial path

Source: `src/group_foundation/secrets.py`.

Current sequence:
1. Compare `SecretAccessContext.scope_key` with `SecretReference.scope_key` and call the explicit SecretAccessPolicy.
2. If either condition denies, construct a metadata-only SecretAccessAuditEvent with action, exact opaque scope, secret reference, actor reference, timestamp and outcome `denied`.
3. Call `SecretAuditPort.record(event)`.
4. Raise `AccessDeniedError`.

The audit port has a `record(...) -> None` contract; it does not return a typed COMMITTED/REJECTED/UNKNOWN receipt or a stable event identity/read-back handle. There is no separate exception-channel dependency in SecretAccessService.

If step 3 raises:
- the original denial is replaced by the append exception;
- no SecretStore operation follows this denial branch;
- no SecretAccessAuditEvent is known to have committed merely because the sink was called;
- the source-level caller cannot distinguish definite non-commit from committed-but-unacknowledged append failure.

The event is metadata-only in the inspected source. Do not add raw exception text, secret bytes, credentials, tokens, retrieved material or provider response bodies to a future exception record.

### 2.2 Existing focused test

`tests/test_secret_provider.py::SecretProviderBoundaryTests::test_denial_audit_append_failure_replaces_access_denied` uses an `UnavailableSecretAudit` test double whose `record` method stores the attempted event then raises RuntimeError. It asserts:
- the RuntimeError escapes instead of AccessDeniedError;
- exactly one attempted event has outcome `denied`;
- SecretStore read count remains zero.

This test is a negative characterization of current behavior. It must not be described as proof that denial preservation is implemented.

Historical evidence: PR #961 merged at `1611a9692920d03217e25ce9b323fcd00dd39860`; its exact test head was `f467820ea2e0aa2bc5a9c9f376b3afe37682ba72`. The focused Enterprise workflows were reported successful on that historical head (runs 47672668778, 47672668759 and 47672668721). Those results establish that the characterization test passed on that historical head, not that the defect is fixed. They were not rerun in this review increment and do not prove production behavior.

## 3. Required denial-preservation invariant

For a Secret policy/scope denial:
- caller-facing authorization result remains `AccessDeniedError` (or the exact source-specific denial contract accepted by D02);
- protected SecretStore operation is not entered;
- denial audit append is attempted using the source's own event model;
- append failure is separately observable without replacing the denial;
- no fail-open behavior, fallback allow, protected retry, or fabricated SecretAccessAuditEvent is permitted;
- if exception-channel acknowledgement is unavailable/unknown, retain denial and track the channel failure separately as UNKNOWN operational state.

The implementation contract must preserve both facts: **authorization decision = DENIED** and **denial-evidence append = REJECTED or UNKNOWN**. They are not one outcome and must not be collapsed into one generic exception.

Do not prescribe a concrete catch/raise pattern, event schema, common enum or API in this reconciliation. Those are implementation details for a later accepted contract and exact-head test review.

## 4. Separate exception channel: what is and is not established

### 4.1 D01 accepted operational direction

`docs/implementation/D01_W1_EC12_OPERATIONAL_REVIEW.md` records ACCEPT-WITH-CONDITIONS for D01 operational handling only. It requires:
- preserve the original denial;
- report bounded metadata about the source boundary, principal reference, exact scope, action, stable identity where available, timestamp and normalized append-failure code;
- do not include secret material, credentials, tokens, request bodies, provider response bodies or raw exception text;
- if exception/alert channel is unavailable or its acknowledgement is unknown, retain denial and escalate the channel failure as a separate UNKNOWN operational condition;
- do not claim delivery merely because a local incident/notification row was written;
- do not fabricate SecretAccessAuditEvent for a denial made before SecretAccessService;
- reuse existing incident/outbox/internal-notification systems where their authorized application boundary supports the use case; no parallel queue.

### 4.2 Current evidence gaps

The bounded D01/D04 review records and EC-12 source reconciliation identify:
- trusted exact-scope incident creation for this exception use case is NOT PROVEN;
- trusted internal-notification creation and cross-record acknowledgement are NOT PROVEN;
- low-level `SQLiteIncidentRegistry.open_or_get` and `SQLiteInternalNotificationInbox.create_incident_notification` are persistence methods, not trusted creation/authorization APIs for this callsite;
- existing incident/notification/outbox local records do not prove external alert delivery, human acknowledgement or independent durability;
- the actual exception channel's write/ack failure domains relative to the Secret audit sink have not been established;
- no production paging provider, on-call rota, severity mapping, response-time target or alert activation is approved.

Therefore, the exception path is a required design/operational condition, not an available runtime capability that may be assumed or called from SecretAccessService today.

### 4.3 Failure-domain independence

A different class, table, process or service name is not evidence of an independent failure domain. Architecture/Security must identify actual storage, infrastructure/provider, account/admin plane, identity, backup/restore, credentials/key custody, monitoring and delivery dependencies for the Secret audit and exception path. If the channel shares an unexamined dependency with the failed audit sink, independence is not proven.

DEC-GROUP-003 applies: external independent reviewer appointment is not an internal W1 delivery prerequisite. Owner-led internal verification remains required; no independent certification is claimed.

## 5. Required exact-head conformance matrix (not executed)

| Test ID | Injected condition | Required result |
|---|---|---|
| A4-DENY-01 | Secret policy denies; audit append succeeds | AccessDeniedError remains caller result; one source-native denied event; SecretStore untouched |
| A4-DENY-02 | Secret policy denies; audit append definitely rejects before commit | AccessDeniedError remains caller result; append failure is separately observable; SecretStore untouched |
| A4-DENY-03 | Secret policy denies; audit append commits but acknowledgement is lost | AccessDeniedError remains caller result; append state is UNKNOWN until same-identity source resolution; no duplicate fabricated event |
| A4-EXC-01 | Exception channel commits and acknowledges | Denial remains; bounded exception record is attributable to original source/operation; no secret material |
| A4-EXC-02 | Exception channel definitely rejects | Denial remains; exception-channel failure separately observable as REJECTED/UNKNOWN per accepted contract; no retry of protected operation |
| A4-EXC-03 | Exception channel commits but acknowledgement is lost | Denial remains; no claim of delivery; same-identity operational resolution only |
| A4-EXC-04 | Secret audit and exception channel share a simulated common dependency failure | Denial remains; common-mode dependency is detected and not represented as independent evidence |
| A4-RED-01 | Sentinel secret/token/raw provider exception appears in source exception inputs | None appears in audit event, exception metadata, logs, traces, caller error or test output |
| A4-SIDE-01 | All denial-append and exception-channel failures | Assert no SecretStore read/write/activate/retire/list and no adapter/provider action |

These are required tests, not evidence that they exist or passed. Run on the exact proposed implementation head only after the contract and exception boundary are accepted. Record command, environment, head SHA, workflow/run IDs and results. No tests were executed for this reconciliation.

## 6. Cross-source boundary and adjacent A10

A4 covers SecretAccessService policy denial and its SecretAuditPort. Foundation pre-Service denials are a separate source boundary and are also subject to denial-preservation requirements under A10. A fix in `src/group_foundation/secrets.py` must not be claimed to fix Foundation `ScopedAccessControl.require_scope`, authentication, or TIA gateway-local rejections.

No pre-Service denial should be fabricated as SecretAccessAuditEvent. The authoritative source remains the component that made the decision. A10 requires its own Foundation source-specific fault tests and exception-path evidence.

## 7. Required closure evidence and ownership

1. D02: accept a source-specific denial/append result contract preserving DENIED independently from REJECTED/UNKNOWN evidence append; retain exact Secret event semantics.
2. D01: identify a trusted, exact-scope operational exception boundary using existing incident/notification systems only where their trusted APIs support this use case; specify acknowledgement and channel-unavailable behavior.
3. Architecture/Security: verify the actual exception-channel failure domain and ensure no fail-open, denial replacement or common-mode assumption.
4. D04/D05: retain bounded metadata/provenance and lifecycle constraints; do not invent retention, historical-read or export permissions.
5. Internal verification: add and execute the exact-head fault matrix above, including committed-but-lost-ack and exception-channel failure.
6. Owner: reserve any material provider/topology, trust-root/key custody, production alerting/activation, retention/legal or deployment decision.

## 8. Current gate status

- A4: **DEFECT CONFIRMED / FIX AND EXCEPTION CHANNEL OPEN**.
- A10: remains separately OPEN; this document does not close Foundation denial preservation.
- A1–A3 and A5–A9: unchanged and OPEN/partially evidenced as their crosswalk records state.
- D02 v0.2: DRAFT / NOT ACCEPTED.
- GAP-06 / GAP-07: OPEN.
- W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED.
- Three mandatory production gates NOT PROVEN; TIA production integration remains after accepted W7.

Documentation/source reconciliation only. No tests were run. No runtime/API/schema/permission/provider/credential/key/retention/incident API/notification API/queue/replay/restore/deployment/production change was made or authorized.
