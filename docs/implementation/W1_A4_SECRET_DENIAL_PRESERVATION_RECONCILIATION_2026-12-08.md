# W1 EC-12 A4 — SecretAccessService Denial-Preservation Reconciliation

**Date:** 2026-12-08  
**Status:** SOURCE AND TEST CHARACTERIZATION COMPLETE FOR BOUNDED A4 PATHS; FIX / EXCEPTION-CHANNEL PROOF OPEN  
**Baseline:** branch `docs/w1-d02-d05-current-main-reconciliation-20261207`; reviewed source at PR #1067 baseline and current branch files  
**Policy:** D05-W1-EC12-001 (standalone Secret Access & Credential Material Lifecycle Audit class; conditional policy boundary)  
**Related:** D02 EC-12 technical contract r1.1 (reconciliation draft); ARCHSEC-W1-EC12-001 (REVIEWED-WITH-BLOCKERS); A10 Foundation denial-preservation; EC-01 Architecture/Security source review

## 1. Purpose and boundary

This increment examines A4 only: whether a SecretAccessService authorization denial remains the caller-visible denial when the SecretAccessAuditEvent append fails, whether the protected store operation is prevented, and what the existing code/tests prove about the separate operational exception requirement.

This is a SecretAccessService source boundary. It is not the TIA gateway's local pre-service denial boundary and not Foundation's pre-service authorization boundary. Those sources must remain distinct. No pre-service rejection is converted into a fabricated SecretAccessAuditEvent.

## 2. Exact source findings

### 2.1 SecretAccessService denial path

In `src/group_foundation/secrets.py`:
- `SecretAccessService._authorize(context, reference, action)` denies when the context scope differs from the reference scope or the explicit policy returns false.
- It synchronously calls `self.audit.record(SecretAccessAuditEvent(..., outcome="denied", ...))`.
- Only after that call returns does it raise `AccessDeniedError`.
- The SecretAuditPort contract returns `None`; no typed COMMITTED / REJECTED / UNKNOWN receipt is defined.
- If `record()` raises, control never reaches the intended AccessDeniedError. The sink exception replaces the caller-visible denial.
- In `retrieve_jit`, authorization precedes `store.get_active`; therefore this denial branch prevents the protected read even when the audit sink fails. This is fail-closed for the protected read, but the caller-facing classification is not preserved.

The same `_authorize` method protects write, activate, read/list and retire operations. A4 must not be narrowed to a single read action without an approved D05 action schedule. The current method is shared by all operations.

### 2.2 TIA gateway wrapper boundary

In `src/tia/agents/secret_gateway.py`, the gateway:
- performs task capability, role capability, exact Business and registered-alias checks before entering SecretAccessService;
- performs fresh Foundation authorization before SecretAccessService;
- constructs SecretAccessContext from the validated role ID and exact Business scope;
- catches any exception from `SecretAccessService.retrieve_jit` and wraps it as generic `TIASecretAccessDenied("Secret retrieval was denied or unavailable")`.

This wrapper prevents provider/policy detail from being exposed to the adapter, but it also collapses a Secret policy denial and a Secret audit-sink failure into the same caller-facing exception class. Internal typed evidence/operation state is not available from this interface. This A4 review does not reinterpret that wrapper as proof that the audit append failed or that the provider read occurred.

A gateway-local or Foundation pre-service denial remains outside SecretAccessAuditEvent. The separate source map `W1_EC12_TIA_PRE_SERVICE_DENIAL_SOURCE_MAP.md` identifies local gateway rejection branches without a dedicated TIA audit-sink dependency and keeps their coverage UNKNOWN / NOT_PROVABLE until authoritative source mapping is proved.

### 2.3 D02 contract requirement versus current implementation

The D02 EC-12 contract §10.4 (A4/A10) requires:
- authorization denial remains explicit regardless of denial-audit append success;
- append failure is represented separately and must not convert denial into allow;
- an audit-sink exception must not replace the caller's denial result;
- the separate operational exception path has bounded metadata and its own COMMITTED / REJECTED / UNKNOWN delivery state.

That is a proposed future contract requirement, not an accepted Foundation/Secret runtime interface. Current SecretAuditPort has no typed acknowledgement, stable event identity, exact same-event resolution, or exception-channel receipt. The D02 draft does not itself supply those capabilities.

## 3. Existing tests and what they prove

Exact test file: `tests/test_secret_provider.py` (current branch blob `08acef04ab60a4331d00b8af822410b65d68900f`).

Relevant tests inspected, not executed in this increment:
- `test_no_default_permission_and_denial_is_audited_without_secret_material`: normal denied read produces one metadata-only `secret.read / denied` event and raises AccessDeniedError.
- `test_denial_audit_append_failure_replaces_access_denied`: injected `UnavailableSecretAudit.record()` raises RuntimeError; test asserts RuntimeError escapes, the attempted event outcome is `denied`, and `store.read_count == 0`. This explicitly characterizes the caller-result replacement defect and proves the protected store read was not performed in this reference test.
- `test_allowed_retrieval_audit_append_failure_hides_material_after_store_read`: with a read grant, the store read occurs before the allowed terminal audit append fails; the SecretMaterial is not returned, but the provider/store read has occurred. This is not an A4 denial case; it is a separate post-read evidence/operation outcome concern (A5/A6 and D02 UNKNOWN semantics).

The same test file includes mutation-before-terminal-audit failure characterizations for put, activate and retire. They are separate from A4 denial preservation and reinforce why the D02 intent/terminal acknowledgement work cannot be inferred from denial tests.

The test class uses in-memory reference policy/store/audit adapters. These tests do not prove production durability, independent failure domains, exception-channel delivery, or generic UNKNOWN resolution. No tests were run for this increment.

## 4. Relationship to A10 and EC-01 — shared invariant, distinct sources

A10 found the analogous structural defect in Foundation `ScopedAccessMixin.require_scope` and legacy `AccessController.require`: audit append occurs before the intended AccessDeniedError / RecordNotFoundError, so append failure can replace the caller result. A10's scoped test explicitly characterizes that replacement.

The EC-01 source review found the same general pattern in Foundation human/workload authentication and request-boundary denial/failure branches. Those are distinct Foundation producer/action sources.

Common invariant across these paths:
- preserve the original authorization/authentication decision for the caller;
- never turn a denial into allow;
- prevent the protected operation where authorization is denied;
- represent evidence-write failure independently, with uncertainty preserved;
- do not invent a successful audit acknowledgement.

But the streams and producer authorities remain separate:
- SecretAccessService denial → SecretAccessAuditEvent / SecretAuditPort;
- Foundation scoped/authentication denial → Foundation AuditEvent / RegistryRepository;
- TIA-local pre-service rejection → authoritative TIA application/ToolBroker source if established; otherwise UNKNOWN / NOT_PROVABLE.

Do not solve the shared invariant by merging streams, fabricating cross-source events, adding a parallel exception queue, or treating a low-level inbox as a trusted exception API.

## 5. Separate operational exception path — evidence gap

ARCHSEC-W1-EC12-001 Condition A4 requires the separate D01 operational exception path not to share an unexamined common failure domain with the failed Secret audit sink, and requires the denial-sink and exception-channel failure cases to be tested separately.

The bounded sources reviewed for this increment do not establish:
- a trusted exact-scope Secret exception-creation API;
- stable idempotent incident identity for this source event/operation;
- a trusted notification creation/acknowledgement contract;
- an external delivery receipt or human acknowledgement;
- independent production administrator, account, region, identity, key, database or transport failure domains.

A local inbox write, in-memory incident object, generic SLA handler, or separate Protocol is not proof of trusted creation or external delivery. Do not introduce a parallel queue or second effect journal. The exception state remains UNKNOWN / NOT_PROVABLE until the applicable D01/Architecture/Security contract and evidence establish it.

## 6. Required conformance evidence before A4 closure

1. Inject definite Secret audit append rejection for each approved SecretAccessService authorization action and assert the exact original AccessDeniedError remains caller-visible.
2. Assert the protected store/provider method is not invoked for each denied operation.
3. Keep scope mismatch and policy denial distinguishable internally where the approved contract requires it, without disclosing sensitive details to untrusted callers.
4. Test commit-then-lost-ack separately from definite pre-persistence rejection; do not treat a raised exception as proof of non-commit.
5. Preserve stable event/operation identity and exact immutable content for same-event resolution once the Secret-specific append contract is accepted. Empty or unavailable read-back remains UNKNOWN.
6. Inject failure of the separate operational exception path independently from Secret audit failure; prove its own COMMITTED / REJECTED / UNKNOWN state only after a trusted D01 API and receipt contract are accepted.
7. Prove exception metadata is bounded and excludes secret bytes, credentials, raw provider responses and unredacted exception text.
8. Prove the exception mechanism's relevant failure-domain independence; code/module separation alone is insufficient.
9. Exercise the full ToolBroker → gateway → Foundation authorizer → SecretAccessService path to distinguish local pre-service denial, Foundation denial, Secret policy denial and audit-evidence failure. Do not label a known pre-service denial as provider UNKNOWN solely because the generic ToolBroker wrapper records outcome_unknown.
10. Run focused and exact-head CI only under a separately authorized implementation increment after applicable contracts are accepted. This review did not run tests.

## 7. Disposition

**A4: DEFECT CHARACTERIZED; DENIAL REMAINS FAIL-CLOSED FOR THE PROTECTED SECRET READ IN THE INJECTED REFERENCE TEST, BUT CALLER-VISIBLE ACCESSDENIEDERROR IS REPLACED BY AUDIT-SINK ERROR; SEPARATE OPERATIONAL EXCEPTION PATH AND ITS FAILURE-DOMAIN PROOF NOT ESTABLISHED; OPEN.**

This does not constitute A4 acceptance, D02 contract acceptance, AD-040 independent assurance, runtime authorization, or production approval. No runtime, API, schema, permission, provider, credential, key, exception queue, notification, retention, export, replay, restore, deployment or production change is made or authorized.

Preserve the business-throughput guardrail: routine authorized Group-wide reads, research, analysis, comparison, verification and coordination remain low-friction. Audit witness eligibility/completeness is not access control.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; three mandatory production gates remain NOT PROVEN; TIA production integration remains after accepted W7; PR #1067 remains Draft and unmerged.
