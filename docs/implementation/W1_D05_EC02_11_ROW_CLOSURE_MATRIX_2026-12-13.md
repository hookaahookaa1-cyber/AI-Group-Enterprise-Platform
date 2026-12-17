# W1 D05 EC-02 — 11-row authorization producer closure matrix

**Date:** 2026-12-13  
**Original source-review baseline:** `ebd42c1bfa75301b93bd340c087d9877dc48982e`  
**Latest revalidation baseline:** `ec36f866acbd150e96d6fbeafc054be51ff07cca`  
**Status:** BOUNDED SOURCE-TO-SINK MATRIX PREPARED — ALL 11 D05 ROWS REMAIN UNKNOWN / NOT_PROVABLE  
**Scope:** FND-003–011 and FND-028–029 only  
**Authority:** DEC-AUTH-001 / DEC-AUTH-002 interim departmental decision-surrogate authority; this document is an evidence reconciliation, not a new D05 witness-eligibility approval.

## 1. Executive disposition

This matrix joins the latest source, caller, actor, permission, scope, event-sink and test evidence for the 11 EC-02 rows. It does **not** promote any row to CONFORMANT or WITNESS_REQUIRED and does not close W1.

The current evidence is materially better than the earlier bounded census:

- PR #1450 corrects the TIA missing-Business path: it raises the local TIA authorization error before calling Foundation and emits no FND-003 event.
- PR #1452 proves exact FND-029 event tuples for the 17 permission IDs in the bounded TIA existing-Business caller subset.
- PR #1454 proves exact event tuples for all nine `AccessController.require` branches FND-003–011.
- PR #1456 proves exact event tuples for all eight `ScopedAccessMixin.require_scope` denial branches and its allowed FND-029 branch.
- D04/D02 have bounded EC-02 permission-input and synchronous append decisions. Those decisions do not prove complete callers, live catalogue membership, production composition, stable identity across retries/restarts, or durable denied-event visibility.

**Disposition remains 11 UNKNOWN / NOT_PROVABLE rows:** FND-003–011 (nine rows) and FND-028–029 (two rows).

## 2. Shared source-to-sink facts

### 2.1 FND-003–011 producer

- **Producer:** `src/group_foundation/access_control.py::AccessController.require`.
- **Foundation binding:** `FoundationApplication.__init__` constructs `AccessController(self.repository)`; the three remaining direct `FoundationApplication` call expressions are `check_business_access_as`, `get_business_as`, and `transition_incident_as`. The legacy raw-actor `check_business_access` facade was removed by D02-W1-EC02-007.
- **Additional source callers:** `AuthorizedPlatformCommandService` now has six `self.foundation.check_business_access_as` expressions. Its constructor requires a concrete `FoundationApplication`; every call passes the exact `TrustedRequestContext` and Business ID, and the Foundation helper derives the actor through `_trusted_employee_id`. The six permission constants are `platform.event.publish`, `platform.schedule.manage` (two calls), `platform.schedule.audit.read` (two calls), and `platform.dead_letter.read`. No non-test production construction was found, so this proves the class-level Foundation boundary but not an active production event flow.
- **Fan-in:** `list_businesses_as` calls `check_business_access_as` for each candidate Business; `list_companies_as` delegates through that path. They are fan-in, not new direct `AccessController.require` expressions.
- **Actor:** the method receives `actor_id`. All three remaining direct facade paths derive it from `_trusted_employee_id(context)`. The removed raw-actor compatibility facade is no longer an application entrypoint. The six AuthorizedPlatformCommandService calls now delegate through FoundationApplication.check_business_access_as, which validates the TrustedRequestContext and derives the employee ID via _trusted_employee_id. No non-test production construction was found; the class-level binding is proven, but production composition remains unproven.
- **Permission/action:** the exact validated caller-supplied `permission` string. FND-003 is emitted before active-catalogue lookup; FND-004–011 are reached after an ACTIVE catalogue definition is found. D04-W1-EC02-002 bounds the identifier grammar to 128 UTF-8 bytes, case-preserving ASCII segmented identifiers, without normalization or truncation.
- **Resource/scope:** `resource_type="business"`, `resource_id=business_id`, `scope_key="business:" + business_id`.
- **Destination:** Foundation `AuditEvent` through the repository's typed `append_audit_once` path. This is the Foundation audit store, not D03 and not an independently proven witness/anchor destination.
- **Append behavior:** allowed FND-011 requires a matching COMMITTED receipt (or the narrowly approved, explicitly opted-in PostgreSQL STAGED UoW case). Denied/not-found rows preserve the original denial even when append is unconfirmed; only a fixed payload-free diagnostic is attempted. No durable denial-gap outbox/quarantine is currently established.
- **Caller completeness:** three direct trusted-context Foundation facade expressions and six injected service expressions are bounded source findings, not a complete public/external ingress census. Active runtime catalogue membership and production composition remain unproven.

### 2.2 FND-028–029 producer

- **Producer:** `src/group_foundation/scoped_access.py::ScopedAccessMixin.require_scope`.
- **Foundation binding:** direct Foundation facade calls delegate to the Foundation `AccessController`; other source callsites use injected authorizer Protocols. The broader draft schedule records 43 `require_scope` call expressions across 37 source files; 38 injected authorizer bindings remain unproven. The Group Tool builder path has no established non-test composition caller in the bounded search.
- **TIA caller subset:** `src/tia/application.py` contains 23 source expressions: seven direct `_authorize` calls and sixteen `_authorize_business` calls. The actor is `context.principal.employee_id` from `TrustedRequestContext`. The 16 business-helper calls construct `Scope(business.group_id, business.company_id, business.business_id)` and enter the scoped producer only when the Business exists. If it is missing, the helper raises `TIAAuthorizationError("Business scope is not available")` locally and emits no Foundation event.
- **TIA permissions:** the bounded 17-value set is `tia.request.create`, `tia.request.read`, `tia.request.transition`, `tia.counterparty.create`, `tia.counterparty.read`, `tia.evidence.add`, `tia.discovery.run`, `tia.website.inspect`, `tia.verification.record`, `tia.rfq.create`, `tia.rfq.read`, `tia.rfq.submit`, `tia.offer.receive`, `tia.offer.read`, `tia.analysis.run`, `tia.risk.review`, and `tia.report.generate`. This is a bounded TIA source subset, not a finite global permission catalogue.
- **Actor/action/scope:** the producer receives `actor_id`, exact validated `permission`, and a typed Foundation `Scope`. Resource type, resource ID and `scope_key` are derived from that Scope (Business, else Company, else Group); no parsing of opaque scope strings is approved.
- **Destination:** Foundation `AuditEvent` through `append_audit_once`, with no proven independent witness/anchor delivery.
- **Append behavior:** allowed FND-029 requires a matching COMMITTED receipt. The STAGED exception is limited to explicitly opted-in PostgreSQL Foundation Workforce/Scoped Authorization callsites with proven same-connection UoW atomicity; TIA/injected Protocol calls retain `allow_staged=False`. Denied/not-found outcomes remain primary if append is unconfirmed; diagnostics are best-effort only.
- **Caller completeness:** the 23 TIA calls and broader 43-call schedule are bounded source evidence. The concrete Foundation binding of the 38 injected authorizer callsites, active runtime catalogue contents, external ingress and production composition remain unproven.

## 3. Eleven-row closure matrix

| D05 row | Producer branch and trigger | Caller / actor evidence | Permission / action | Resource and scope | Event destination and append semantics | Current proof | Remaining closure evidence |
|---|---|---|---|---|---|---|---|
| **FND-003** | `AccessController.require`: requested Business is absent. This check precedes catalogue lookup. | Three direct FoundationApplication `AccessController.require` expressions remain and derive actor identity from `_trusted_employee_id(context)`. The raw-actor compatibility facade was removed. Six `AuthorizedPlatformCommandService` callsites now pass the exact `TrustedRequestContext` and Business ID to `FoundationApplication.check_business_access_as`; the constructor requires a concrete `FoundationApplication`. The class-level Foundation binding is source-proven, but bounded search found no non-test production construction. TIA missing-Business calls fail locally and are **not** FND-003. | Caller-supplied validated permission; not proven to be an ACTIVE catalogue ID on this branch. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent via `append_audit_once`; denial append is best-effort and preserves `RecordNotFoundError`. | #1454 branch tuple; #1450 negative TIA missing-Business regression; D04 permission grammar. | Exhaust public/external callers; prove actor lineage and Foundation composition; define durable denial-gap handling; same-event/restart semantics. |
| **FND-004** | Permission missing from catalogue or not ACTIVE. | Same bounded caller family; direct Foundation facade paths use trusted context, and the six platform command callers now delegate through the concrete FoundationApplication boundary. Production construction and caller completeness remain open. | Exact validated caller permission; catalogue lookup proves missing/inactive for this branch, not global caller membership. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple; D04/D02 EC-02 input validation. | Full callers and permission values; authoritative catalogue snapshot; actor/scope provenance; durable denial gap and recovery evidence. |
| **FND-005** | Active permission exists, but actor is not a registered employee. | Same caller family; actor is method argument, with trusted and raw compatibility paths distinguished above. | Exact validated permission with ACTIVE definition on this path. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple. | Full callers, actor trust and production binding; append-failure/restart proof; D05 row-level disposition. |
| **FND-006** | No active role assignment covers the Business. | Same caller family; method actor is checked against active assignment scope. | Exact validated ACTIVE permission. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple. | Full callers; exact assignment/Business scope lineage for each call; durable denial gap and source-to-sink proof. |
| **FND-007** | No active role-permission mapping covers the action and Business. | Same caller family; role resolution is performed from the actor's active assignments. | Exact validated ACTIVE permission; action is the same permission ID checked by the role mapping. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple. | Full callers; authoritative mapping/catalogue state and composition; denial-gap recovery proof. |
| **FND-008** | A workforce identity row exists for the employee but its status is not ACTIVE. Absence of an identity row does not trigger this denial branch. | Same caller family; actor is method argument; identity is resolved for that employee. | Exact validated ACTIVE permission. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple, including independent inactive-identity branch setup. | Full callers; identity-to-employee provenance and production binding; append-failure/restart and durable denial-gap proof. |
| **FND-009** | No active permission grant matches actor, permission and Business. | Same caller family; actor/permission/Business tuple is checked against active grants. | Exact validated ACTIVE permission. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple with independent no-grant case. | Full callers; authoritative grant/catalogue snapshot and actor scope; durable denial-gap recovery. |
| **FND-010** | Permission is Owner-reserved and no approved matching Owner approval exists for the same action and Business scope. | Same caller family; Owner approval is checked against exact permission and Business scope. | Exact validated ACTIVE permission whose definition is Owner-reserved. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; denial append best-effort; preserves `AccessDeniedError`. | #1454 exact branch tuple. | Full callers; exact Owner approval source and production catalogue binding; durable denial-gap recovery. |
| **FND-011** | All preceding `AccessController.require` checks pass. | Same caller family; trusted and raw compatibility paths remain distinct; six injected service bindings remain unproven. | Exact validated ACTIVE permission. | Business / requested `business_id` / `business:{business_id}`. | Foundation AuditEvent; protected operation proceeds only after matching COMMITTED receipt; unconfirmed append raises `AuditAppendNotConfirmedError`. STAGED is limited to explicitly opted-in PostgreSQL same-UoW paths. | #1454 exact allowed tuple; D02-W1-EC02-003/004 bounded receipt contract. | Prove complete callers, active catalogue, exact same-UoW composition for any STAGED caller, and same-event/restart semantics. |
| **FND-028** | `require_scope`: one of eight scope/authorization denial conditions (missing/inconsistent scope; missing/inactive permission; unknown employee; no assignment; no role mapping; inactive identity; no exact grant; missing Owner approval). | TIA subset: 23 expressions, trusted actor from request context; 16 Business helper calls enter this producer only when Business exists. Broader schedule: 43 expressions / 37 files; 38 injected bindings unproven. | Exact validated caller permission; TIA's 17 IDs are a bounded subset only. | Typed `Scope`; producer derives resource type, resource ID and scope key from Group/Company/Business ancestry. | Foundation AuditEvent via `append_audit_once`; denial/not-found is preserved if append is unconfirmed; only fixed payload-free diagnostic, no durable incident delivery. | #1456 all eight denial tuples; #1452 exact FND-029 TIA caller subset; #1450 missing-Business separation. | Complete caller/composition graph; active catalogue snapshot; exact actor and Scope lineage; durable denied-event gap path; typed read-back/restart evidence. |
| **FND-029** | `require_scope`: all scope and authorization checks pass. | Same caller population as FND-028; TIA actor is trusted context principal. No injected Protocol binding is inferred from interface shape or tests. | Exact validated caller permission; TIA 17-value set is not global. | Typed `Scope`; resource and scope key are derived from its exact Group/Company/Business members. | Foundation AuditEvent; protected operation requires matching COMMITTED receipt. STAGED only for explicitly opted-in PostgreSQL same-connection UoW callsites; TIA remains default false. | #1456 allowed tuple; #1452 exact actor/action/resource/scope/outcome for 17 TIA IDs; D02-W1-EC02-003/004. | Complete callers, active catalogue and production composition; prove same-UoW binding per opted-in call; exact same-event resolution and restart semantics. |

## 4. D02 R1 / R2 / R8 — what this matrix does and does not close

| Requirement | Current evidence | Disposition |
|---|---|---|
| **R1 — source-specific stable identity / preimage** | Authorization event IDs are opaque UUIDs. The same event object/ID is used for the append attempt and its in-call exact confirmation. A later caller invocation is a new authorization evaluation with a new ID; there is no durable source intent or stable retry identity across process restart. | **OPEN** globally and for durable denial-gap recovery. Do not invent a universal ID derivation. |
| **R2 — immutable fields, classification, bounds and canonicalization** | EC-02 permission grammar is bounded at 128 UTF-8 bytes and the typed receipt fingerprints the canonical immutable AuditEvent fields. This is a source-specific input/minimization decision, not a Group-wide D04 allowlist/bounds decision for all event families and fields. | **OPEN** globally; EC-02 permission-input sub-gap is bounded, not global closure. |
| **R8 — exhaustive source/stream and producer-to-sink map** | The reproducible AST census scanned 411 Python files with zero parse errors and reported 82 constructor expressions, 66 constructor-containing callables, 92 same-class/module caller candidates, 560 audit-like calls, 61 audit/witness type declarations and 24 audit-like port declarations. Three constructor expressions are read-model reconstruction; 79 producer callsites remain. This matrix closes no population-completeness claim for non-Foundation ports, injected composition or external runtime ingress. | **OPEN**. D05's 11 rows remain UNKNOWN / NOT_PROVABLE. |

R3/R5/R4/R6/R7 source-specific reference-adapter decisions must remain within their recorded boundaries. SQLite, in-memory and PostgreSQL evidence must not be generalized across adapters or producers.

## 5. D01 denied-event gap — required permanent handling boundary

The current synchronous authorization contract preserves the primary denial/not-found result if the Foundation audit append is rejected, UNKNOWN, conflicting, malformed or otherwise unconfirmed. That behavior must remain unchanged.

The current fallback is only a fixed, payload-free diagnostic. It is **not** a durable incident, quarantine, outbox receipt or notification. D05-W1-EC02-002, D04-W1-EC02-004 and D02-W1-EC02-006 now accept the logical system capability, minimized record and typed receipt contract; no durable runtime path is established.

Accepted bounded logical design under D01-W1-EC02-005 and ARCHSEC-W1-EC02-006:

1. Reuse the existing shared Operations incident/outbox boundary; do not create a parallel event bus or a second authoritative audit history.
2. Record only a minimized gap reference: original opaque event ID, canonical content fingerprint, producer family, fixed failure code/type, and occurrence/correlation reference. Do not copy the full denial payload, raw exception, credentials or provider data into the gap record.
3. The gap record must be durably acknowledged by a failure domain that is not the same failing audit transaction/store. A same-connection/same-transaction write is not independent evidence of a gap.
4. Reconciliation may inspect only the original event ID and exact immutable-content fingerprint. It must never retry the authorization decision, invent a replacement event ID, or treat absence as proven when the selected adapter cannot establish complete exact absence.
5. Keep the original AccessDeniedError / RecordNotFoundError as the caller-visible result regardless of gap-record success. A gap-record failure must not authorize the operation or soften the denial.
6. Require fresh authorization for gap inspection/resolution and preserve executor/reviewer separation. Use existing least-privilege Operations/incident workflow where its contract is proven.
7. No production store, provider, credential, monitoring service or physical failure-domain topology is selected here. A provider-neutral reference contract and deterministic tests may be prepared; production durability/activation remains separately gated.

**Decision state:** the logical record and typed-receipt contract is accepted with bounds. The physical failure domain, trusted system identity, trusted Operations APIs and runtime remain NOT AUTHORIZED; no durable path exists today.

## 6. Ordered closure work

1. **D05:** use this matrix as the row-level work register; complete exact ingress/composition and authoritative permission-catalogue evidence. Keep the 11 rows UNKNOWN until each row's caller, actor, action, scope and sink are proven. D05 has separately classified the system-only denial-gap capability; that does not close the 11 rows. D05 has separately classified the system-only denial-gap capability; that does not close the 11 rows.
2. **D02:** R1/R2 have bounded EC-02 decisions; R8 remains OPEN for six injected AccessController callers, 38 injected require_scope bindings, external ingress and production composition. Preserve adapter-specific R3/R5/R7/R4/R6 limits.
3. **D01:** the logical denial-gap record and typed receipt contract is accepted. Obtain Owner approval of the physical failure domain and trusted system identity before any runtime implementation; prove trusted Operations create/read-back and failure-injection/restart behavior. Do not alter the original denial.
4. **D04:** the gap-record field allowlist is approved; retention/deletion/legal-hold/export remain open and no retention rule is inferred.
5. **Architecture/Security:** the logical design was reviewed with conditions. Independent failure-domain and production topology proof remains required; internal review is not independent certification.
6. **W1/W2:** W1 remains OPEN / BLOCKING W2. W2 preflight and contract preparation may continue, but W2 runtime/schema/queue implementation does not start before W1 exit evidence and the controlling gate are accepted.
7. **Parallel TIA:** continue only bounded non-production slices with approved D03/D02/domain contracts. No live provider, external outreach, paid usage, production integration or deployment is authorized by this matrix.

## 7. Evidence references

- `docs/implementation/W1_D05_EC02_PERMISSION_BOUNDARY_RECONCILIATION_2026-12-13.md`
- `docs/implementation/W1_FND003_011_ACCESSCONTROLLER_SOURCE_CALLER_CHARACTERIZATION_2026-12-08.md`
- `docs/implementation/W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md`
- `docs/implementation/W1_D05_FOUNDATION_PRODUCER_ACTION_ROW_LEVEL_DISPOSITION_2026-12-08.md`
- `docs/implementation/W1_D05_EC09_AST_CENSUS_DELTA_2026-12-12.md`
- `docs/implementation/D02_W1_EC02_SYNC_AUTHORIZATION_AUDIT_APPEND_DECISION_2026-12-13.md`
- `docs/implementation/D01_W1_EC02_SYNC_AUTHORIZATION_AUDIT_UNCERTAINTY_DECISION_2026-12-13.md`
- `docs/implementation/D01_W1_EC02_ATOMIC_UOW_DENIAL_GAP_DECISION_2026-12-13.md`
- `docs/architecture/ARCHSEC_W1_EC02_SYNC_AUTHORIZATION_APPEND_CHALLENGE_2026-12-13.md`
- Master Execution Plan §§17.119–17.127; Issue #521.

## 8. Non-claims

This document does not: close any of the 11 D05 rows; close global D02 R1/R2/R8; implement a durable denial-gap store/outbox; approve a witness bridge or resolver; establish production permission-catalogue contents or production composition; select a provider/database/KMS/monitoring service; change permissions, schemas, retention or credentials; accept W0/W1/W2; or authorize production activation.

**Current gate:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. TIA bounded product development remains parallel and NON-PRODUCTION.


## 9. D02/D04 source-specific event-envelope amendment — 2026-12-13

The following source-specific decisions and implementation are now recorded in the current EC-02 envelope package:

- D04-W1-EC02-003 approves the exact ten-field immutable envelope and UTF-8 bounds for actor/resource/correlation identifiers, fixed branch+UUID event IDs, exact permission grammar, derived resource/scope key, fixed outcome/reason vocabulary and UTC timestamp. It is limited to EC-02 authorization events.
- D02-W1-EC02-005 accepts R1 with bounds for one event ID per synchronous authorization evaluation and a strict no-retry/no-replay rule; the same event object and immutable fingerprint are passed to the typed append verifier. This does not provide durable same-event recovery across process restart; D01 gap reconciliation remains open.
- D02-W1-EC02-005 accepts R2 with bounds for this source class, enforced before any adapter call by the EC-02 validator. Invalid metadata is not sent to SQLite, PostgreSQL, in-memory or injected adapters; invalid allowed events fail closed and invalid denied events preserve the primary denial.
- R8 is accepted with bounds only for the direct FoundationApplication-bound path and the exact Foundation SQLite/PostgreSQL sink adapters described in the D02 decision. Six injected AccessController callers and 38 injected require_scope authorizer bindings remain unproven; external ingress and production composition remain unknown. R8 therefore remains OPEN for the 11 D05 rows and globally.

**Supersession:** Section 4's prior statement that all three requirements were open is refined: R1/R2 now have bounded EC-02 source decisions, while R8 has a bounded direct-path map. All three remain OPEN globally; none of these decisions promotes a D05 row or closes W1.

Implementation source: `src/group_foundation/scoped_access.py::_is_valid_authorization_audit_event`. Regression coverage: `tests/test_ec02_authorization_audit_envelope.py` and the invalid-metadata caller-outcome tests in `tests/test_scoped_access_control.py`. Exact-head CI is pending; no test pass is claimed yet.


## 10. D01 denied-event gap design amendment — 2026-12-13

D01-W1-EC02-004 supersedes the earlier Option-A-for-review-only recommendation in Section 5 with a selected logical design direction: extend the existing trusted incident/application boundaries, add exact Group/Company/Business scope plus `SYSTEM_UNRESOLVED_TARGET` for FND-003, and deduplicate/reconcile by the original source event ID and D02 fingerprint. It is not a new queue or a replacement AuditEvent. No blind retry, new event ID or authorization replay is permitted; the original DENIED/NOT_FOUND result remains unchanged.

The current same-connection SQLite incident/outbox, Business-only scope, low-level create methods and absence of trusted create APIs are not sufficient for a durable path. A separately verified failure domain, trusted system/source identity, D05 system capability/classification, D04 gap-record metadata/lifecycle and Owner-reserved production topology remain open. ARCHSEC-W1-EC02-005 challenges the design with conditions. **D01 durable gap visibility remains OPEN; no runtime implementation is authorized.**


## 11. Denial-gap logical contract decision update — 2026-12-13

D05-W1-EC02-002 approves only the system capability `foundation.authorization.denial_gap.record` / action `authorization.denial_gap.record` as EC-02 FOUNDATION_ONLY on resource `authorization_denial_gap`. D04-W1-EC02-004 approves the minimized record fields and exact GROUP/COMPANY/BUSINESS/SYSTEM_UNRESOLVED_TARGET tuple rules. D02-W1-EC02-006 accepts source_event_id + exact source_fingerprint idempotency and a typed receipt; only a durable receipt from an independently verified Owner-approved failure domain is accepted. ARCHSEC-W1-EC02-006 reviewed the logical contract with conditions, and D01-W1-EC02-005 accepts it as a logical design only. **No runtime is authorized.** The 11 D05 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 remains OPEN; W1/#521 remains OPEN / BLOCKING W2.


## 11. Denial-gap logical contract decision update — 2026-12-13

D05-W1-EC02-002 approves only the system capability `foundation.authorization.denial_gap.record` / action `authorization.denial_gap.record` as EC-02 FOUNDATION_ONLY on resource `authorization_denial_gap`. D04-W1-EC02-004 approves the minimized record fields and exact GROUP/COMPANY/BUSINESS/SYSTEM_UNRESOLVED_TARGET tuple rules. D02-W1-EC02-006 accepts source_event_id + exact source_fingerprint idempotency and a typed receipt; only a durable receipt from an independently verified Owner-approved failure domain is accepted. ARCHSEC-W1-EC02-006 reviewed the logical contract with conditions, and D01-W1-EC02-005 accepts it as a logical design only. **No runtime is authorized.** The 11 D05 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 remains OPEN; W1/#521 remains OPEN / BLOCKING W2.


## 12. Current-main revalidation after TIA D03 Batch-D2 — 2026-12-13

Current main is `ec36f866acbd150e96d6fbeafc054be51ff07cca`. Revalidation against the intervening TIA PRs #1470, #1475 and #1476 found no change to the Foundation EC-02 producer branches, caller-composition evidence, permission-catalogue evidence, D02 sink disposition or D01 denial-gap prerequisites. The TIA changes add only a read-only descriptive D03 assessment facade and authenticated API endpoint; they do not add or alter Foundation authorization event producers.

The W1 D05 AST Audit Producer Census succeeded on the exact PR #1476 head `cb24bc04a3d8290a072147be4641c9b353daf08d` (workflow run #49141634418; artifact uploaded). This is a reproducible static producer-census artifact, not proof of external ingress completeness, production composition, active catalogue membership, runtime caller binding or witness eligibility.

**Disposition unchanged:** FND-003–011 and FND-028–029 remain 11 UNKNOWN / NOT_PROVABLE rows. Six injected `AccessController.require` callers and 38 injected `require_scope` bindings remain without proven production Foundation composition. External ingress and active runtime permission-catalogue state remain unknown. D02 R8 remains open globally. D01 durable denial-gap visibility remains OPEN; trusted system identity and Owner-approved independent failure-domain topology remain unselected and no runtime is authorized. W1 / Issue #521 remains OPEN / BLOCKING W2.

No row is promoted by this revalidation. The next permitted W1 work is evidence collection against the exact caller/actor/action/scope/sink requirements and preparation of the Owner-reserved failure-domain/system-identity decision pack; no placeholder identity, store, queue or runtime path is introduced.


## 6. Current-main source hardening revalidation — 14 December 2026

D02-W1-EC02-007 removes the public `FoundationApplication.check_business_access(actor_id, permission, business_id)` compatibility facade. It accepted a caller-supplied actor string without a `TrustedRequestContext`; bounded repository search found its callsites only in tests and no non-test source caller. Those tests now exercise the lower-level `AccessController.require` component directly, while the application retains its trusted-context entrypoints.

**Updated bounded caller count:** three direct FoundationApplication `AccessController.require` facade expressions remain: `check_business_access_as`, `get_business_as`, and `transition_incident_as`. Each derives the actor through `_trusted_employee_id(context)`. Six injected `AuthorizedPlatformCommandService` calls remain unbound candidates. The 38 injected `require_scope` bindings remain unproven.

This is a narrow actor-provenance hardening change. It does not establish external ingress completeness, production composition, active runtime permission-catalogue membership, durable denied-event visibility or same-event restart recovery. **All 11 D05 rows FND-003–011 and FND-028–029 remain UNKNOWN / NOT_PROVABLE.** D02 global R8 remains OPEN; W1/#521 remains OPEN / BLOCKING W2.


## 12. Current-main injected `require_scope` permission-configuration census — 2026-12-15

**Purpose:** refine the source-level permission/action evidence for the 38 injected authorizer Protocol call expressions without treating constructor injection, unit tests, or service-local maps as a Foundation production binding.

### 12.1 Method and limits

The 43-call / 37-file candidate schedule in `W1_D05_EC02_REQUIRE_SCOPE_CALLSITE_SCHEDULE_DRAFT_2026-12-08.md` was cross-checked against current-main source for the listed callsite files. This is a bounded source inspection, not a new exhaustive AST census, runtime inspection, production deployment inspection, or composition-root proof.

For each injected caller, the source may establish:
- the actor expression passed to the Protocol (commonly `trusted.principal.employee_id`);
- the typed `Scope` expression passed by the caller;
- whether the permission is a fixed source literal, a service-local map value, a constructor-injected string/map, or a caller-supplied dynamic value.

It does **not** establish that the injected object is a Foundation `ScopedAccessMixin`, that the permission exists and is ACTIVE in the authoritative runtime catalogue, or that the call is reachable in a production runtime.

### 12.2 Source-visible exact permission IDs

The following exact values are present in the inspected candidate source, rather than inferred from a test fixture or guessed from a service-local key:

| Source | Exact permission IDs visible in source | Configuration boundary |
|---|---|---|
| `src/group_operating_systems/tasks/sla_dead_letter_governance.py` | `operations.outbox.dead_letter.read`; `operations.outbox.dead_letter.replay` | Class-level `PERMISSIONS` map; authorizer remains injected. |
| `src/ai_group_platform/incident_workflow.py` | `operations.incident.read`; `operations.incident.acknowledge`; `operations.incident.mitigate`; `operations.incident.resolve`; `operations.incident.close` | Read literal plus class-level status-to-permission map; authorizer remains injected. |
| `src/ai_group_platform/internal_notifications.py` | `operations.notification.read`; `operations.notification.acknowledge`; `operations.notification.resolve` | Class-level `PERMISSIONS` map; authorizer remains injected. |
| `src/group_operating_systems/tools/audit.py` | `group.tool.audit.read` | Default constructor value, with a caller-overridable argument; authorizer remains injected. |
| `src/group_operating_systems/tasks/sla_review_reporting.py` | `operations.sla.review.report` | Exact constructor default and runtime equality guard; authorizer remains injected. |
| `src/group_operating_systems/tasks/sla_clock.py` | `sla.task.pause`; `sla.task.resume` | Exact constructor-injected map is validated against these two values; authorizer remains injected. |

These are source literals only. They are not proof of authoritative permission-catalogue registration, ACTIVE state, role mapping, grant, production invocation, or Foundation binding.

### 12.3 Constructor-injected or caller-dynamic permission values

The remaining inspected candidate callers use one or more of these forms:
- scalar constructor inputs such as `create_permission_ref`, `read_permission_ref`, `write_permission_ref`, `draft_creation_permission_ref`, or `audit_permission_ref`;
- constructor-injected maps such as `permission_refs`, `transition_permission_refs`, or status/action keyed permission maps;
- caller-dynamic values such as `permission`, `manifest.required_permission_ref`, or `permission_ref` passed through an operation.

The source validates some map key sets and non-empty string values, but those checks establish configuration shape only. They do not reveal the exact runtime values where the values are supplied by a caller outside the inspected class, and they do not prove Foundation binding.

Examples include the task-creation, HR, Legal, Operations query, Venture/Strategy, Finance, Knowledge, Research, Marketing, Technology, Invoice, Workforce, Task Output, Handoff, Assignment Lifecycle, SLA Review Workflow, and Foundation audit-witness authorizer paths. The source-level callsite inventory remains the authority for the exact 38 candidate expressions; this addendum does not collapse multiple expressions in one file or treat a map key (for example `pause`, `read`, `create`, or a lifecycle status) as the emitted audit action.

### 12.4 Composition and D05 disposition

- The current composition-binding audit still finds no in-repository non-test production composition root binding the 38 injected authorizer Protocols to Foundation.
- The Group Tool builder that wires `FoundationGroupToolAuthorizer` remains test-invoked only in the bounded search; it is not counted as an active production binding.
- Direct Foundation-owned `self.foundation.access` / `self.access` calls remain a distinct category and are not reclassified as injected Protocol calls.
- The exact source literals above improve action-value characterization only. They do not resolve caller reachability, trusted actor provenance at the actual composition boundary, exact runtime scope provenance, active catalogue membership, or the Foundation append/read-back contract.
- No new composition root, launcher, API, runtime wiring, permission seed/grant, schema, migration, or production operation is introduced by this census.

**Disposition unchanged:** all 11 D05 EC-02 rows FND-003–011 and FND-028–029 remain UNKNOWN / NOT_PROVABLE; D02 R8 remains OPEN for injected callers, external ingress and production composition; D01 durable denied-event visibility remains OPEN; W1/#521 remains OPEN / BLOCKING W2; W2 remains BLOCKED / NOT ACCEPTED.

### 12.5 Next safe evidence step

Continue by tracing only existing non-test constructor callsites and exact permission-map suppliers for the listed services. If no in-repository non-test construction exists, retain that as a negative bounded finding and do not create one as an incidental D05 fix. External runtime binding remains UNKNOWN until its separately governed runtime boundary is identified and evidenced.


## 13. Current-main correction — six platform-command callers are Foundation-facade calls (17 December 2026)

The 14 December section above is superseded only for the six former `AuthorizedPlatformCommandService` low-level calls. PR #1514 replaced them with six calls to `FoundationApplication.check_business_access_as`; the service constructor now requires an actual FoundationApplication, and each operation supplies a request-guard-bound trusted context plus exact Business ID and source-visible permission:
- `platform.event.publish`
- `platform.schedule.manage` (two operations)
- `platform.schedule.audit.read` (two operations)
- `platform.dead_letter.read`

Bounded constructor/import searches find only three test construction sites and no non-test source factory/caller. Thus these six are now **Foundation-facade source callers with production reachability UNKNOWN**, not injected low-level AccessController calls.

The current inventory is three direct FoundationApplication `AccessController.require` expressions, six Foundation-facade calls above, and 38 separate injected `require_scope` bindings. The 38 remain unproven. No active catalogue/grant snapshot or external runtime composition was inspected. All 11 D05 rows remain UNKNOWN / NOT_PROVABLE; D02 global R8 remains OPEN.
