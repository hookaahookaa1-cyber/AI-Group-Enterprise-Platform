# W1 GAP-06 — Foundation Scope Source Inventory and Resolver Boundary

**Date:** 2026-12-07  
**Type:** D02 read-only source inventory / contract input  
**Status:** OBSERVED CURRENT-MAIN FACTS; NO UNIVERSAL RESOLVER FOUND; NO IMPLEMENTATION AUTHORIZED  
**Current-main baseline:** `cf765cd3479bf30eaafc577067758344761cb1f1`  
**Related:** D02 metadata/scope decision §4; D02 source-specific GAP-06/GAP-07 proposal; ARCHSEC-W1-CROSS-CLASS-ENVELOPE-001; Issue #521; PR #1067

## 1. Executive finding

A read-only search of current-main source found a canonical structured `Scope` model and multiple producer-specific scope-key serialization conventions, but **did not find one authoritative, versioned resolver that maps every Foundation `AuditEvent.scope_key` to a validated Group/Company/Business tuple**.

Therefore the correct next design step is not to invent a generic resolver or parse existing strings. It is to inventory each in-scope producer/call site, record the exact scope construction and the authoritative registry checks it already performs, and identify which event families cannot currently be resolved safely. Only then can D05 approve exact source/action coverage and D02 define a source-specific resolution contract.

## 2. Current source facts

### 2.1 Canonical structured scope and registry hierarchy

Current `src/group_foundation/models.py` defines:

- `Scope(group_id, company_id?, business_id?)`;
- `Company(company_id, group_id, ...)`;
- `Business(business_id, group_id, company_id, ...)`.

This is a structured domain model, not a universal parser for Foundation `scope_key` strings.

Current `src/group_foundation/approval_workflow.py` validates that the Group exists, that a supplied Company belongs to the Group, and that a supplied Business belongs to the exact Group and Company. Its private `_approval_scope_key` serializes one approval scope to one of `group:{id}`, `company:{id}` or `business:{id}`. This behavior is local to that approval workflow and is not declared as a general Foundation AuditEvent resolver.

### 2.2 Different observed serialization conventions

| Source/call-site family | Observed scope representation | What this proves | What it does not prove |
|---|---|---|---|
| Foundation approval workflow | `group:{id}`, `company:{id}`, `business:{id}` | This producer validates parent-child registry hierarchy before returning its scope key | That all Foundation producers use the same format or validation path |
| Group Operating Systems catalog approval / venture task binding | `group:{id}|company:{id or -}|business:{id or -}` | A separate producer-specific composite serialization exists | That Foundation consumers may parse it or that it is equivalent to the approval-workflow format |
| TIA ToolAuditSink | Business, else Company, else Group key using the selected ID | TIA source uses the execution Scope object to select one level | That Foundation independently validates the ancestry or actor binding for every TIA record |
| Foundation EvidenceService | `{resource_type}:{resource_id}` | This is a resource-reference key for evidence attribution | That the key denotes Group/Company/Business authorization scope |
| TIA ModelUsage / Reconciliation outboxes | Business-scoped keys in inspected call sites | Those specific records use Business IDs | That all TIA audit records or all Foundation events share the same scope policy |

These forms are not interchangeable. A value such as `company:X` identifies a source-selected scope level; it does not itself prove the Company belongs to a particular Group unless the producer's authoritative validation path establishes that fact.

### 2.3 Foundation AuditEvent limitations

The current Foundation AuditEvent stores a single string `scope_key`. It does not store typed Group/Company/Business IDs or the registry mapping version used at event creation. Its repository list API does not add a canonical scope filter or resolver result. A later reader cannot infer the original hierarchy from the string alone unless the exact producer semantics and historical registry facts are available.

## 3. Required producer inventory before resolver contract freeze

For every candidate Foundation producer/action pair, D02 must record:

1. source file, concrete call site and owning application service;
2. exact `action` and `resource_type`;
3. exact scope-key construction function and version (if any);
4. trusted structured Scope or authenticated context from which the key is derived;
5. registry reads and parent-child validations performed before append;
6. whether scope is Group, Company, Business, resource reference, or another domain-specific scope;
7. whether the source event preserves enough information to reconstruct exact ancestry later;
8. actor/role/employee/workload identity binding and its source;
9. approved metadata fields and excluded payload/reason fields;
10. source/action D05 disposition and whether witness mapping is required, optional or excluded.

Do not assume that a common string format, matching prefix or resource ID creates a trustworthy mapping.

## 4. Resolver contract boundary

A future resolver may be defined only for a producer family whose source semantics and authority are known. It must take a source/producer identifier and exact scope value, use the corresponding authoritative registry facts, return one exact structured Scope plus the source mapping/version evidence, and reject ambiguous or non-resolvable historical records.

A universal resolver is not established by the existing `Scope` dataclass, repository dictionaries or any one private `_scope_key` helper. No new central registry or mapping table is approved.

If the source producer did not validate ancestry and the historical record lacks sufficient information, the result is `UNKNOWN / NOT_PROVABLE`; do not manufacture ancestry from current mutable registry state and present it as historical truth.

## 5. Minimum adversarial test hypotheses

- same textual scope value produced by different producer families does not silently cross-resolve;
- Group/Company/Business IDs from different parents are rejected;
- Business resolution requires exact Company and Group ancestry;
- stale, deleted, moved or conflicting registry relationships do not rewrite historical scope facts;
- resource-reference keys such as `legal_entity:{id}` are not accepted as authorization scopes;
- composite strings and single-level strings are not parsed by one generic heuristic;
- missing producer/version context returns UNKNOWN / NOT_PROVABLE;
- caller-supplied scope cannot override source-derived scope;
- exact scope authorization is independently rechecked at Foundation, witness and recovery-source boundaries.

These are proposed tests; no test execution is claimed.

## 6. Disposition

**Decision:** No universal Foundation scope resolver exists in the inspected current-main source. Preserve this as an explicit GAP-06 blocker. Continue with producer/call-site inventory and source-specific contracts only. Do not implement a parser, resolver, schema, mapping store, API, migration or permission based on this inventory.

This is an internal Owner-led source review under DEC-GROUP-003, not independent certification or a separate human departmental sign-off. The existing ARCHSEC-W1-CROSS-CLASS-ENVELOPE-001 remains REVIEWED-WITH-BLOCKERS for the broader cross-class envelope; this inventory narrows one of its open scope-binding findings but does not supersede or close it.

GAP-06 remains OPEN; GAP-07 remains OPEN; W1/#521 remains OPEN / BLOCKING W2. No production or runtime change is authorized.


## 4. Current-main revalidation note — 2026-12-08

Rechecked the source inventory against `main` at `2d406c78032d767da5d4e6457fb3d0b23a384996`. The Foundation AuditEvent model still carries `scope_key` as a string; the repository history interface still has no scope-bound enumeration, cursor, pinned snapshot, high-water mark or completeness result. The Group Tool witness event/port remains a separate source family. PR #1073 changes denial-append failure handling only; it does not add source identity, scope resolution or complete-history proof. The inventory remains a bounded source inventory, not an exhaustive D05 producer/action schedule.
