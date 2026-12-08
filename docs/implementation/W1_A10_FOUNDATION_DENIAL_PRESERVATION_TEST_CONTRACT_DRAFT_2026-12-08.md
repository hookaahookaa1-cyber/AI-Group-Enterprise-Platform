# W1 A10 — Foundation denial-preservation test contract draft

**Date:** 2026-12-08  
**Status:** DRAFT / DESIGN-REVIEW INPUT / NOT ACCEPTANCE  
**Branch:** `docs/w1-d02-d05-current-main-reconciliation-20261207`  
**Scope:** Test contract for the already source-mapped Foundation scoped and legacy authorization denial paths. Documentation only.  
**Related:** `W1_A10_FOUNDATION_DENIAL_PRESERVATION_RECONCILIATION_2026-12-08.md`; `SECRET_ACCESS_AUDIT_D02_TECHNICAL_CONTRACT.md` §§2.8, 3.2, 10.1; EC-01/EC-02 source maps and D01 operational constraints.

## 1. Purpose and boundary

This draft converts A10's source findings into a reviewable conformance matrix. It does not specify a code fix, choose a persistence adapter, create a new exception channel, or authorize runtime/API/schema/permission/notification/retention/replay/restore/deployment/production changes.

The governing invariant is: **a Foundation authorization denial remains the caller-visible denial when denial-evidence append fails**. The append failure is a separate evidence/operational condition. It must not turn denial into allow, trigger protected work, or replace the intended denial with a sink exception.

D02 states the policy-level rule that denial remains denial and requires the evidence-write failure to be separately observable through a governed operational channel. D02 is a draft technical contract and does not by itself approve a Foundation append API or adapter. This test contract therefore does not assume that the current `RegistryRepository.append_audit` supports typed `COMMITTED / REJECTED / UNKNOWN` acknowledgements. That capability and its Foundation-specific semantics must be resolved before a lost-ack test can be treated as executable conformance.

## 2. Source boundary confirmed for this draft

### 2.1 Scoped path

`ScopedAccessMixin._audit_scope_denial` directly invokes `repository.append_audit` with a denied Foundation `AuditEvent`. `require_scope` invokes this helper before raising its intended exception for:
- nonexistent/inconsistent Group, Company or Business scope → `RecordNotFoundError`;
- missing/inactive permission catalogue entry → `AccessDeniedError`;
- actor not registered as an employee → `AccessDeniedError`;
- no active assignment covering the scope → `AccessDeniedError`;
- no active role-permission mapping → `AccessDeniedError`;
- no active subject permission grant → `AccessDeniedError`;
- linked workforce identity not Active → `AccessDeniedError`;
- missing explicit Owner approval for an Owner-reserved action → `AccessDeniedError`.

An exception from `append_audit` currently escapes before the intended exception is raised.

### 2.2 Legacy Business path

`AccessController.require` also appends a denied event inline before raising on its observed Business-not-found and authorization-denial branches. The same structural exception-replacement risk exists. The bounded inventory found no equivalent injected-append test for this legacy path.

### 2.3 Allowed path is separate

Successful authorization also appends an allowed event before returning. Its append failure is not a denial. A10 denial tests must not redefine that behavior as denied or claim that allowed evidence was durably recorded. Allowed-path semantics require a separately accepted source-specific contract.

## 3. Test harness requirements

The future test harness should:
- use a repository test double that can fail only the targeted `append_audit` call, and record whether the call was attempted;
- seed each authorization case so the intended denial branch is deterministic;
- use a protected-operation spy or downstream sentinel to prove no protected operation occurred;
- assert the exact requested actor, permission and Group/Company/Business scope remain unchanged;
- capture the caller-visible exception type and safe message without asserting or emitting raw sensitive denial reasons;
- distinguish a definite append rejection from a commit-then-lost-ack scenario only when the adapter contract can faithfully represent both;
- avoid relying on timestamps, random event IDs or incidental exception text as proof of idempotency;
- keep all fakes/in-memory stores explicitly identified as test-only.

A test double that merely raises before storing an event proves the definite-rejection case only. It does not simulate an append that committed and then lost its acknowledgement.

## 4. Required test matrix

| ID | Path / denial | Failure injection | Caller-visible invariant | Required side-effect assertions |
|---|---|---|---|---|
| A10-S01 | Scoped: missing/inconsistent Group/Company/Business | definite append rejection | original `RecordNotFoundError` | no protected operation; no widened/fallback scope |
| A10-S02 | Scoped: missing/inactive permission | definite append rejection | original `AccessDeniedError` | no protected operation; no allow |
| A10-S03 | Scoped: unknown employee | definite append rejection | original `AccessDeniedError` | no protected operation; actor unchanged |
| A10-S04 | Scoped: missing active assignment | definite append rejection | original `AccessDeniedError` | no protected operation; exact scope unchanged |
| A10-S05 | Scoped: missing role-permission mapping | definite append rejection | original `AccessDeniedError` | no protected operation; permission unchanged |
| A10-S06 | Scoped: missing subject grant | definite append rejection | original `AccessDeniedError` | no protected operation; exact scope unchanged |
| A10-S07 | Scoped: inactive workforce identity | definite append rejection | original `AccessDeniedError` | no protected operation; no alternate identity substituted |
| A10-S08 | Scoped: missing Owner approval | definite append rejection | original `AccessDeniedError` | no protected operation; no implicit approval |
| A10-L01 | Legacy: Business not found | definite append rejection | original `RecordNotFoundError` | no protected operation; Business scope unchanged |
| A10-L02 | Legacy: permission/employee/assignment/role-permission denial | definite append rejection | original `AccessDeniedError` | no protected operation; no allow |
| A10-U01 | Scoped and legacy: any representative denial | commit may have occurred, acknowledgement lost | original denial/not-found remains stable; append state separately UNKNOWN | same logical event identity resolved; no blind duplicate append; no fabricated durable acknowledgement |
| A10-X01 | Both paths: exception wrapper/caller boundary | append failure plus normal wrapping | original denial/not-found semantics preserved | no raw sensitive reason/credential data in exception, logs or captured output |
| A10-A01 | Allowed evaluation (separate suite) | definite rejection or lost acknowledgement | follow separately approved allowed-evaluation contract | never relabel as DENIED; do not claim durable allowed evidence |

S01–S08 and L01–L02 should be parameterized only where the setup preserves branch-specific semantics. At minimum, each denial branch listed in §2 must have coverage; a single generic permission-denial test is not sufficient to claim exhaustive scoped coverage.

## 5. Lost-acknowledgement prerequisite

The current inspected Foundation repository interface exposes `append_audit` and `list_audit_events`; the reviewed contract does not establish a typed append receipt, stable caller-supplied event identity, or Foundation-specific committed-but-unacknowledged resolution API.

Accordingly:
- A10-U01 is a required conformance case, but it is **not currently executable as a valid Foundation adapter conformance test** without an accepted contract and adapter capability that can model commit-then-lost-ack.
- Do not emulate UNKNOWN by raising an ordinary exception before commit; that is only definite rejection.
- Do not retry with a newly generated event identity after a possible commit.
- Do not infer that a duplicate event is harmless or that a missing immediate query proves no commit.
- Resolve the Foundation-specific identity, append acknowledgement and same-event lookup semantics through the applicable accepted contract before implementation.

## 6. Exception-channel boundary

The A10 source reconciliation found no proven trusted exact-scope incident-creation API, stable idempotent incident identity, trusted notification creation/acknowledgement API, or external delivery receipt for this failure.

Until such a governed boundary is evidenced and accepted:
- tests may assert that the append failure is safely classified internally as unresolved/UNKNOWN where supported;
- tests must not assert that an alert was delivered, a human was paged, or an acknowledgement was received;
- no low-level incident/inbox persistence substitute, parallel exception queue or second effect journal is introduced;
- absence of an exception channel must never change the original denial or cause access to be granted.

## 7. Exit criteria for A10 test evidence

A10 test evidence may be considered complete only when:
1. every scoped denial branch and the relevant legacy Business denial/not-found branches have definite-rejection fault coverage;
2. original `AccessDeniedError` and `RecordNotFoundError` semantics are preserved;
3. protected operations are proven not to execute and no false allow is possible;
4. exact actor, permission and scope remain bound;
5. lost-ack behavior is tested only against an accepted Foundation-specific identity/acknowledgement contract; otherwise it remains OPEN / NOT PROVEN;
6. allowed-evaluation append failure is tested separately and not conflated with denial;
7. safe exception/telemetry output is included in the test evidence;
8. exact-head test commands, environment, exit status and results are recorded, including limitations of test doubles.

A defect-characterization test that expects a sink exception to replace the denial is not a passing regression. Source inspection and unexecuted tests are not test results.

## 8. Current disposition

**A10 remains OPEN.** Source-level exception replacement is confirmed in both scoped and legacy paths. The scoped path has one inspected defect-characterization test; equivalent legacy injected-append coverage was not located in the bounded review. No tests were run for this draft. The lost-ack contract and governed exception channel remain unresolved.

W0 ACTIVE / NOT CLOSED. W1 / #521 OPEN / BLOCKING W2. W2–W7 NOT ACCEPTED. Three mandatory production gates NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft.
