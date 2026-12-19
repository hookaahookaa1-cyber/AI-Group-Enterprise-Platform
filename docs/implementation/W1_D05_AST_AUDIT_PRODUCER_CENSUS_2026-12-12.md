# W1 D05 — reproducible AST audit producer census

**Date:** 2026-12-12  
**Issue:** #1415  
**Status:** merged and validated; current-main AST census artifact retained by workflow run #49023289248.

## Scope

The utility scans Python files under src/ using the standard-library AST parser. It reports:

1. Foundation AuditEvent constructor expressions, including direct imports, imported aliases and qualified module attributes.
2. Enclosing class/callable, source line and exact keyword-expression text.
3. Callables containing Foundation AuditEvent constructors and statically identifiable caller candidates.
4. Non-Foundation *AuditEvent constructors separately from the Foundation count.
5. Audit-like method-call candidates and audit/witness type/port declarations separately from constructor counts.
6. Parse errors and total scanned files.

A dedicated GitHub Actions workflow runs fixture tests, generates a JSON artifact and publishes a compact count summary.

## Exact-head result — 12 December 2026

PR #1416 merged to main as `f650f8cbaf33b77e38939e578681c84de1cbbf02`. Exact-head W1 D05 AST Census run `49023289248` passed four fixture tests and generated artifact `16637424086` at tested head `e9d153c95682af348c9d736fcd935950a277321e`. Final Enterprise Batch run `49023289264` passed **1,052 tests, 0 failures, 0 errors, 0 skipped**; Project Activity Ledger run `49023289259` succeeded.

| Measure | Result |
|---|---:|
| Python source files scanned | 411 |
| Python parse errors | 0 |
| Direct Foundation AuditEvent constructor expressions | 82 |
| Constructor-containing callables | 66 |
| Same-class/same-module caller candidates | 92 |
| Direct non-Foundation *AuditEvent constructor expressions | 1 |
| Audit-like method-call candidates | 560 |
| Audit/witness type declarations | 61 |
| Audit-like port declarations | 24 |

Reconciliation:
- Three constructor expressions are read-side reconstruction, not producer writes: `sqlite_repository.py:673` (`_load_records`), `sqlite_repository.py:1202` (`list_audit_events`) and `postgres_audit_store.py:169` (`list_audit_events`).
- Excluding those leaves **79 producer callsites**: the existing 77-row schedule plus two additional EC-09 source rows.
- FND-078 is `ReconciliationOutboxRelay._provider_usage_event` at `tia/agents/reconciliation_outbox.py:220`; FND-079 is `PostgreSQLModelUsageAuditOutboxRelay.relay_one` at `tia/agents/postgres_model_usage_audit.py:171`.
- Their bounded D05 mappings reuse the existing EC-09 finite action/outcome decisions only. The versioned addendum is `W1_D05_EC09_AST_CENSUS_DELTA_2026-12-12.md`; decision-register entry D05-W1-ROW-002 records the source-row mapping.
- The JSON artifact is retained by GitHub Actions for 14 days. Re-run the workflow to produce a fresh census after source changes.

## Interpretation rules

- The 77 historical direct-constructor inventory is not assumed to be complete; the scanner result is measured against the current source tree.
- Caller fan-in uses static name/containing-class evidence and is labelled as a candidate. Dynamic dispatch, decorators, aliases, dependency injection and runtime composition can remain unresolved.
- Keyword expressions are source text, not evaluated values.
- Static source presence is not proof of runtime reachability, production composition, D05 policy eligibility, D02 identity/actor/scope/transaction/ack conformance, or witness eligibility.
- Group Tool witness events, SecretAccessAuditEvent, TaskOutputAuditSink and other non-Foundation sources/ports remain separate from Foundation AuditEvent counts.
- No event schema, API, permissions, runtime behavior, source migration, bridge, reconciler, retention rule, provider or production wiring is changed.

## Next use

D05 should reconcile each observed constructor and helper-caller candidate with its row-level event-class disposition. D02 must map source identity, actor, exact scope, transaction ownership and acknowledgement semantics per producer family. Unresolved or dynamic paths remain UNKNOWN/NOT PROVABLE; the census alone cannot close W1.

 
## require_scope callsite census extension — 16 December 2026

The census utility/report schema is now v2 and also emits every source-level .require_scope(...) call under src/, including source path/line, receiver, enclosing class/method, positional/keyword argument expressions and a conservative source-path classification.

Reviewed baseline asserted by the fixture suite:
| Classification | Count |
|---|---:|
| Direct Foundation access-controller calls | 4 |
| GroupToolBroker adapter call | 1 |
| Injected authorizer-port calls | 38 |
| Total call expressions | 43 |
| Files containing calls | 37 |

The existing W1 D05 workflow publishes these counts and the complete callsite records in its JSON artifact. The count is a static syntax inventory, not a count of live production bindings. Classification is based on source path/receiver shape. It does not establish constructor reachability, active permission catalogue membership, grants, principal/session validity, exact runtime scope, audit durability or D05 eligibility. The new baseline is protected by a source-tree test and will fail when callsites change until the reviewed baseline is updated.

 
## Constructor reachability census v4 — 16 December 2026

The census now scans 425 source Python files and 353 test/reference Python files with zero parse errors. Across the 38 classes containing require_scope calls it found 194 direct-name constructor-call candidates.

- 38/38 classes have test/reference constructor-call candidates.
- Only 3 classes have direct constructor candidates in src/: FoundationAuditAppendWitnessAuthorizer, FoundationGroupToolAuthorizer and GroupToolBroker.
- Those 3 source constructor calls all occur inside one function: build_foundation_group_tool_broker in group_operating_systems/tools/foundation_context.py.
- That source-defined factory has zero source callers and one direct test caller: tests/test_foundation_group_tool_audit_adapter.py:140.
- 35 of the 38 require_scope-bearing classes have no direct-name constructor candidate in src/.
- FoundationApplication itself has test/reference constructor calls only; no direct source constructor candidate was found.

This is static direct-name AST evidence, not a proof that no import alias, reflection, dynamic dispatch or external runtime loader exists. A source constructor candidate inside an uncalled factory is not a production-reachable composition root. The result therefore identifies no demonstrated production construction path for the 38 require_scope-bearing classes.

Exact-head evidence on e29c895ac3fec9e056b8f2fefe4331413df53754:
- W1 D05 AST Census #49688899819 — PASS; schema v4 and source/test constructor scan.
- Final Enterprise Batch #49688899865 — PASS; 1,055/1,055.
- TIA DB2-L AST Census #49688899932 — PASS.
- Project Activity Ledger #49688899822 — PASS.

Disposition unchanged: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; no production Foundation binding or grant is inferred; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2.


## Import-alias-aware constructor reachability census v5 — 16 December 2026

The scanner now resolves simple `from module import Symbol as Alias` bindings when identifying constructor and source-factory call candidates. This closes one known blind spot in the v4 direct-name scan without treating an alias candidate as proof of runtime composition.

- Constructor candidates preserve the source spelling and also record the resolved imported symbol.
- Factory caller candidates likewise match imported aliases of source-defined factory functions.
- Module-qualified constructor calls continue to be matched by their class leaf and remain candidates, not resolved import or runtime bindings.
- Local assignment aliases, re-export chains, reflection, `getattr`, decorators, dynamic dispatch, external loaders and runtime dependency containers remain outside this bounded static analysis.

The fixture suite adds source and test cases for aliased service constructors and aliased factory imports. The reviewed repository baseline remains the existing 43 `require_scope` calls / 38 target classes / 194 direct-name constructor candidates unless exact-head execution demonstrates a changed count. Schema version is now v5.

This extension is source evidence only. It does not establish active permission catalogue membership, grants, production reachability, Foundation-bound authorizer composition, durable audit/denial acknowledgement, or promotion of any D05 EC-02 row. All 11 rows remain UNKNOWN / NOT_PROVABLE pending the required evidence.


## Current-main revalidation checkpoint — 19 December 2026

The source tree has advanced since the last recorded v5 census on 16 December. This checkpoint deliberately reruns the existing AST census workflow against the current-main source snapshot rather than assuming the earlier 425-source / 353-reference-file counts remain current.

- Revalidation base: `main` at `3354ddd2f7ff5d10be6f4e740de2d3609c4369af` (post-merge of PR #1716; test-only merge).
- The existing census utility and fixture suite are reused; no duplicate scanner is introduced.
- Exact refreshed counts and any baseline drift will be recorded after the W1 D05 AST Census workflow completes on this branch.
- Static results remain source inventory only. They do not prove runtime reachability, configured production composition, active permission/grant state, D05 eligibility, D02 transaction/ack conformance, witness coverage, or W1 acceptance.

This is documentation and non-production verification only. No runtime, schema, permission, identity, credential, provider, deployment or production state is changed.

### Exact-head result — 19 December 2026

- Tested branch head: `a2c1ab91356362006f7ea89f32e4b17a3b5bce60`; base: `main` at `3354ddd2f7ff5d10be6f4e740de2d3609c4369af`.
- W1 D05 AST Census workflow run: [50414842729](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/actions/runs/50414842729) — **SUCCESS**. Fixture test, source scan, summary publication and artifact upload all succeeded. Artifact: `w1-d05-ast-audit-producer-census` (ID `17278512594`).
- Report schema v5; **427 source Python files** and **356 test/reference Python files** scanned; **0 parse errors** in either tree.

| Measure | 16 Dec artifact (schema v4) | 19 Dec artifact (schema v5) |
|---|---:|---:|
| Foundation AuditEvent constructor expressions | 85 | 85 |
| Constructor-containing callables | 69 | 69 |
| Constructor-callable caller candidates | 99 | 99 |
| Non-Foundation AuditEvent constructors | 1 | 1 |
| Audit-like call candidates | 661 | 663 |
| Audit/witness type declarations | 67 | 67 |
| Audit-like port declarations | 25 | 25 |
| `require_scope` call expressions | 43 | 44 |
| `require_scope` caller files | 37 | 37 |
| `require_scope` target classes | 38 | 38 |
| Constructor-call candidates for those classes | 194 | 197 |

The `require_scope` classification changed from 4 direct Foundation access / 1 GroupToolBroker / 38 injected-authorizer calls to **5 / 1 / 38**. The net new source call is in `FoundationApplication.check_scope_access_for_protected_operation_as` (the standalone `check_scope_access_as` call moved with surrounding source edits). Source inspection confirms the new method requires an active caller-owned Foundation UoW and an explicitly atomic staged-audit repository before calling `require_scope(..., allow_staged=True)`; it is a protected-operation authorization boundary, distinct from standalone authorization.

The three source constructor-candidate classes remain `FoundationAuditAppendWitnessAuthorizer`, `FoundationGroupToolAuthorizer` and `GroupToolBroker`. The only source factory candidate remains `build_foundation_group_tool_broker`, with **zero source callers**. All 38 target classes have test/reference constructor candidates; the source scan still does not establish a production-reachable Foundation authorizer composition. All 38 injected-authorizer call expressions remain unbound by this census.

The Foundation constructor count remains 85, including the three previously identified read-side reconstructions; the measured count therefore does not itself establish a new producer family. Two additional audit-like call candidates were found, but their runtime semantics require source review before classification.

**Interpretation:** this exact-head run refreshes static inventory only. It does not prove runtime reachability, production composition, active catalogue/grant state, D05 policy eligibility, D02 transaction/ack conformance, witness coverage, or W1 acceptance. The 38 injected bindings, D02 R8, D01 durable-denial visibility/recovery, GAP-06/GAP-07 and W1/#521 remain open.
