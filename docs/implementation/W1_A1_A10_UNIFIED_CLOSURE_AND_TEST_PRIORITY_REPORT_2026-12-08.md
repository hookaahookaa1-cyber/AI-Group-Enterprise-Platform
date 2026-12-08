# W1 A1–A10 — Unified closure evidence and test-priority report

**Date:** 2026-12-08  
**Status:** Consolidated internal planning baseline — OPEN / NOT ACCEPTANCE  
**Branch:** `docs/w1-d02-d05-current-main-reconciliation-20261207`  
**Scope:** Consolidation of the ten bounded Architecture/Security findings and their source-reconciliation records. Documentation only; no runtime remediation or test execution.

## 1. Purpose and evidence rules

This report consolidates, but does not supersede, the individual A1–A10 records, D02 technical contract, D05 event-class decisions, D01 operational boundary, D04 records advice, or Owner decisions.

It distinguishes four evidence states:

- **Source-confirmed behavior/defect:** directly observed in the inspected source.
- **Existing test characterization:** a test is present and its assertions were inspected; this is not a claim that it was run or that the behavior is correct.
- **Required conformance evidence:** a test or operational proof still needed; it is not represented as an existing or passing test.
- **UNKNOWN / NOT PROVEN:** the bounded source review did not establish the required property. Absence from a bounded search is not proof of global absence.

No application tests were executed for the A1–A10 reconciliation increments. Tests described below were inspected, not run. No exact-head application-test result is claimed.

## 2. Consolidated disposition

| Finding | Current disposition | Material evidence / open condition |
|---|---|---|
| A1 — TIA pre-service denial | PARTIALLY EVIDENCED / OPEN | Seven integrated ToolBroker → Foundation-authorizer/gateway → SecretAccess characterization tests exist on test-only in-memory stores/sinks. Concrete Foundation event emission and exhaustive local rejection mapping remain open. A known second denial after ToolBroker start is represented as generic `outcome_unknown` although adapter/Secret service were not entered. |
| A2 — trusted actor and exact scope | PARTIALLY EVIDENCED / OPEN | Policy-bound authorizer compares authenticated Foundation employee ID with task worker ID. Role ID, principal ID, employee ID, worker ID, attempt ID and Owner identity remain distinct. Role-only paths still use role metadata as ToolBroker/Secret actor; Secret context carries exact Business scope, not a proven Group/Company binding. |
| A3 — invocation identity/idempotency | PARTIALLY EVIDENCED / OPEN | Local `ToolInvocationLedger` binds task/tool/idempotency identity, exact scope and payload digest, and blocks replay of incomplete/write invocations. A committed-but-unacknowledged start audit can cause `release_unstarted` to delete the claim and permit a retry. Terminal audit acknowledgement loss after effect completion remains unresolved. |
| A4 — Secret denial preservation | DEFECT CONFIRMED / FIX AND EXCEPTION CHANNEL OPEN | `SecretAccessService._authorize` appends denied event before raising; append failure replaces intended `AccessDeniedError`. Existing focused test explicitly characterizes this defect and confirms no SecretStore read. A trusted, exact-scope exception/notification channel is not established. |
| A5 — provider failure / UNKNOWN | PARTIALLY EVIDENCED / OPEN | Business-scoped usage reservation precedes Discovery provider entry; timeout/cancellation/generic provider errors preserve RESERVED/UNKNOWN and blind replay is blocked. Provider-specific definitive no-effect classification/status lookup, receipt resolution and production durability are not proven. Website Inspection fetch occurs before parser reservation and is a separate uncovered boundary. |
| A6 — caller outcome / wrapper semantics | PARTIALLY EVIDENCED / OPEN | Wrapper paths are source-mapped and integrated probes characterize selected denials, Secret denial and terminal acknowledgement loss. Source-specific caller/ledger/usage outcomes, known-not-entered versus UNKNOWN distinction, terminal resolution and end-to-end redaction remain open. |
| A7 — historical audit read | DESIGN BASELINE PRESENT / POLICY AND PROOF OPEN | Owner-gated read facade and read-attempt event exist. Repository query lacks immutable high-water snapshot, stable bounded cursor/pages, count and terminal completeness proof. Fixed `governance:audit` scope is not an exact Group/Company/Business scope. |
| A8 — threat model / failure-domain independence | SOURCE INVENTORY COMPLETED; INDEPENDENCE NOT PROVEN; OPEN | In-memory stores/test doubles and Protocol abstractions do not prove independent production storage, identity, administrators, key custody, backup/restore or monitoring domains. Trusted exception delivery/acknowledgement is also unproven. |
| A9 — metadata minimization/redaction | LOCAL PROTECTIONS PARTIALLY EVIDENCED; END-TO-END REDACTION NOT PROVEN; OPEN | Secret material repr/str redaction and a narrow TIA sentinel assertion exist. No complete producer/sink inventory or executed negative test coverage across errors, telemetry, incidents, witness, recovery, exports and CI artifacts is established. |
| A10 — Foundation denial preservation | SOURCE MAPPED; SCOPED DEFECT CHARACTERIZED; LEGACY FAULT COVERAGE NOT PROVEN; OPEN | Both scoped and legacy authorization paths append inline before raising. Scoped injected-append test characterizes exception replacement; equivalent legacy fault coverage was not located in the bounded search. Fix, regressions and exception evidence remain open. |

## 3. Cross-finding dependency interpretation

The findings are related but not interchangeable:

1. **Denial semantics (A1, A4, A10)** must preserve the original denial/not-found result independently of evidence append success. A failed append must never create an allow, trigger protected work, or replace the intended denial with an unrelated sink exception.
2. **Identity/scope (A2)** must be resolved from trusted source bindings before evidence is attributed. Role metadata is not a substitute for authenticated employee/principal identity; an opaque scope string is not a universal scope resolver.
3. **Effect identity and acknowledgement (A3, A5, A6)** must distinguish not-entered, entered/UNKNOWN, completed-but-unacknowledged and reconciled states. A local ledger or reservation does not prove provider-side idempotency or remote status.
4. **Historical proof (A7)** depends on stable, immutable enumeration and exact-scope authorization. An Owner-only read facade does not prove completeness of the returned history.
5. **Independence (A8)** requires actual topology, administrative and operational evidence. Different interfaces, tables, Protocols or in-memory stores are not independent failure domains.
6. **Minimization (A9)** applies across every relevant boundary and output sink. A redacted object representation does not establish safe exceptions, telemetry, witness envelopes, recovery artifacts or exports.

Audit-witness eligibility and completeness are evidence properties, not access-control policy. They must not obstruct authorized Group-wide commercial knowledge sharing, routine internal reads, research, comparison, verification, analysis or coordination.

## 4. Prioritized conformance and proof plan

The ordering below prioritizes safety-critical caller semantics and effect ambiguity, while explicitly identifying prerequisite contracts. It is a planning order, not authorization to implement the tests or change runtime behavior.

### Priority 0 — settle governing contracts before implementation

- Confirm the accepted D02 source-specific denial/evidence semantics, including definite append rejection versus committed-but-unacknowledged UNKNOWN.
- Define how the original authorization result is preserved while append state is separately represented; do not invent a parallel journal or queue.
- Establish exact actor/scope binding rules for each producer. Keep role, employee, principal, worker and Owner identities distinct; preserve opaque scope values unless an authoritative versioned resolver is approved.
- Resolve whether a trusted exception channel is available through an already-governed boundary. Current evidence does not authorize low-level incident/inbox writes, a new exception API, a parallel queue, or claims of external paging/acknowledgement.
- Do not proceed to production or runtime remediation while the relevant contracts and Owner-reserved decisions remain unaccepted.

### Priority 1 — A10 Foundation denial preservation

Required cases:
- `ScopedAccessMixin.require_scope`: permission, assignment, grant, workforce identity and Owner-approval denials with definite append rejection.
- Scoped missing/inconsistent Group/Company/Business target with definite append rejection; preserve `RecordNotFoundError`.
- Legacy `AccessController.require`: Business denial and missing Business with definite append rejection.
- Both paths: committed-but-lost append acknowledgement; preserve caller-visible denial/not-found while classifying append state UNKNOWN and resolving by stable event identity, not blind duplicate append.
- Allowed-evaluation append failure as a separate case: never relabel it DENIED and never claim durable allowed evidence.
- Assert no protected operation, no false allow, exact scope unchanged, and safe caller/operational exception evidence.

Reason: A scoped-path defect is explicitly characterized and the legacy path has the same source-level structure. The current test is not a passing regression.

### Priority 2 — A4 Secret denial preservation and governed exception handling

Required cases:
- Secret policy denial with definite audit append rejection; original `AccessDeniedError` remains caller-visible and SecretStore/provider is not entered.
- Lost acknowledgement after a possible committed denial event; preserve denial and classify append state UNKNOWN without duplicate effect.
- Read/list/retrieve and other protected operations remain unentered after denial.
- Verify a separately governed exception path only if an accepted trusted exact-scope contract exists. Until then, report exception evidence as UNKNOWN / NOT_PROVABLE; do not create a substitute queue or claim delivery.

Reason: The Secret path has a directly characterized defect and protects credential material.

### Priority 3 — A3 TIA invocation claim, start-audit acknowledgement and replay

Required cases:
- Local ledger claim followed by definite start-audit rejection versus committed-but-lost acknowledgement.
- Prove the same invocation identity cannot be released and re-claimed when the start event may have committed.
- Repeated same-key calls across process restart and adapter failure; distinguish read-only cached replay from prohibited write/external-effect replay.
- Terminal audit append rejection/lost acknowledgement after adapter effect and after ledger completion; preserve effect identity and reconciliation state.
- Assert no second adapter/provider effect and no fabricated durable audit acknowledgement.

Prerequisite: accepted audit append acknowledgement/UNKNOWN contract and source-specific event identity semantics. Existing local ledger controls do not prove remote provider idempotency.

### Priority 4 — A5 provider UNKNOWN, receipt and settlement conformance

Required cases:
- Provider not entered versus entered/timeout/cancellation/generic exception.
- Missing, mismatched, duplicate, late and valid typed receipts; settlement success/failure and usage overrun.
- Provider-side status lookup or definitive no-effect result only where the provider contract supports it; otherwise retain UNKNOWN and block blind replay.
- Website Inspection fetch and parser boundaries tested separately; do not infer parser reservation covers the earlier fetch.
- Cross-check invocation ledger, usage reservation, provider operation and immutable usage-audit outbox state after each injected failure.

Prerequisite: provider-specific receipt/status contracts, approved accounting semantics and an accepted durable adapter profile. SQLite reference behavior is not production durability proof.

### Priority 5 — A1/A6 pre-service denial and caller outcome matrix

Required cases:
- Every local gateway rejection and Foundation denial before ToolBroker start; prove no start claim, adapter entry or Secret call where not authorized.
- Denial after ToolBroker start but before adapter/Secret entry; distinguish known-not-entered denial from provider/effect UNKNOWN.
- Secret denial after start; preserve source identity and distinguish Secret denial from generic unknown.
- Terminal acknowledgement loss after adapter completion; verify caller result, ledger state, read-only replay and write-effect non-replay.
- Verify source-specific audit event existence/absence and caller-visible outcome against concrete accepted contracts.

Existing seven integrated probes are useful characterization but use test-only in-memory dependencies and do not prove concrete Foundation event emission or production behavior.

### Priority 6 — A2 trusted actor and exact-scope binding

Required cases:
- Worker-specific credential resolves to trusted Foundation principal and exact employee; mismatch, stale identity, revoked identity and missing binding fail closed.
- Role-only task paths do not misrepresent role ID as employee/principal identity.
- Verify task worker, attempt, actor, Secret principal and Business scope binding across the complete invocation.
- Group/Company/Business scope mapping only through an accepted authoritative versioned resolver; no parsing, inference, prefix/fuzzy matching or widening.
- Verify correlation and actor propagation through wrapper and audit boundaries.

### Priority 7 — A9 end-to-end minimization and redaction matrix

Use distinct sentinels for secret bytes, password, bearer token, private key, request body, provider response body and raw exception text. Capture and inspect:
- source audit events, append requests and receipts;
- caller-facing exceptions and exception chains;
- Foundation/TIA/Secret/Group Tool records;
- incidents and notification metadata (if a governed path is later established);
- logs, traces, metrics and exception telemetry;
- witness envelopes, receipts, recovery pages, manifests, checkpoints and reconciliation output;
- test stdout/stderr, tracebacks, assertion diffs, JUnit/CI artifacts and exports.

Require positive controls and negative assertions at each sink. A repr-only assertion or deterministic canonical serialization is not a semantic redaction proof.

Prerequisite: approved source-specific allowlists and normalized safe-error taxonomy; exhaustive sink inventory.

### Priority 8 — A7 historical audit snapshot and completeness proof

Required design/test evidence:
- immutable pinned snapshot/high-water boundary;
- deterministic stable ordering and snapshot-bound cursor;
- bounded pages with declared expected count/page count/root and terminal completeness assertion;
- exact scope/filter binding and reauthorization;
- mutation during enumeration, duplicate/missing page, cursor tampering, restart/connection loss and incomplete/unknown source behavior;
- fail closed on PARTIAL / UNKNOWN / CONFLICT; EOF alone is not completeness.

Do not use `occurred_at`, SQLite `rowid`, timestamps or unbounded tuple reads as stable cross-adapter page boundaries. Preserve the existing no-inference rule for `scope_key`.

### Priority 9 — A8 production failure-domain evidence

This is primarily an operational/architecture proof, not a unit-test-only task. Establish actual deployed and target topology for storage, accounts, regions, processes, identity provider, privileged administrators, key custody, backup/restore, monitoring and exception delivery. Demonstrate authenticated read-back, restore and common-mode failure scenarios. Record shared/separate/unknown relationships and Owner-reserved decisions. Protocols, test doubles and distinct local tables are insufficient.

## 5. Required evidence package for each completed test family

For each case, retain:
- exact source and contract revision, exact repository HEAD and test identifier;
- injected failure point and whether the operation had entered the external/provider boundary;
- stable operation/event/idempotency identity and exact scope;
- expected caller-visible result and observed side effects;
- audit/usage/ledger/receipt state, including UNKNOWN where acknowledgement is ambiguous;
- captured output from exceptions, logs, traces, metrics and CI artifacts where relevant;
- exact command, environment, exit status and result summary;
- limitations of fakes, in-memory stores, SQLite reference adapters and non-production providers;
- reviewer disposition and any Owner-reserved decision.

A test that asserts the current defect is a characterization test, not a passing regression. A source review is not test execution. A successful reference test is not production acceptance.

## 6. Explicit non-claims and guardrails

- No A1–A10 application tests were executed as part of these reconciliation increments.
- No end-to-end production redaction, provider idempotency, remote status resolution, immutable history completeness or failure-domain independence is claimed.
- No independent certification or external reviewer conclusion is claimed. Owner-led internal verification remains required under the applicable decisions.
- No runtime fix, schema/API/permission/provider/credential/key/retention/export/replay/restore/deployment/production change is authorized by this report.
- No new exception queue, duplicate effect journal, universal audit sink, generic scope parser or cross-source event coercion is approved.
- No audit witness or history completeness requirement may become an access barrier for routine authorized Group-wide commercial collaboration.

## 7. Consolidated conclusion

A1–A10 now have bounded source-reconciliation records and a consolidated, dependency-aware closure plan. Several important local controls are present, but multiple caller-visible denial defects are characterized, acknowledgement ambiguity remains in TIA invocation paths, and end-to-end operational proofs are missing. **A1–A10 remain OPEN; this report is a planning and evidence-alignment artifact, not W1 acceptance.**

W0 remains ACTIVE / NOT CLOSED. W1 / Issue #521 remains OPEN / BLOCKING W2. W2–W7 remain NOT ACCEPTED. The three mandatory production gates remain NOT PROVEN. TIA production integration remains after accepted W7. PR #1067 remains Draft and must not be merged automatically.
