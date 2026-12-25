# D03 PostgreSQL Runtime Role and RLS Policy Design — 25 December 2026

## 1. Status and non-goals

This is a provider-neutral, decision-ready design for the D03 PostgreSQL runtime authorization boundary. It is documentation only.

- No production role, grant, RLS policy, function, trigger, migration or credential is created or changed by this design.
- The current D03 migration enables RLS on `group_research_records` and `group_research_retrieval_grants`, with no row policies. The safe default is deny for non-owner roles.
- PR #2136 proves this default: an ephemeral non-owner role with ordinary SELECT/INSERT table grants reads zero rows and cannot insert when no policy exists.
- This does not establish tenant isolation for a production runtime role. Table owners, superusers and roles with `BYPASSRLS` can bypass ordinary RLS unless separately constrained.

## 2. Current schema and access surface

### `group_research_records`

Indexed columns:
- `record_type`, `record_id`
- `group_id`, nullable `company_id`, nullable `business_id`
- nullable `project_id`
- `status`, `version`, `record_json`

The repository supports create and versioned save/update operations, plus scope/project reads. It has no general delete operation.

### `group_research_retrieval_grants`

Indexed columns:
- `grant_id`
- `source_id`, `source_version`
- `group_id`, nullable `company_id`, nullable `business_id`
- `revoked`, `record_json`

The repository creates, reads and revokes grants. Revocation is an update, not deletion.

The current repository SQL includes exact scope predicates. For nullable company/business columns it uses `IS NOT DISTINCT FROM`, which treats NULL as an exact value rather than a wildcard. These application predicates are useful defense-in-depth, but they are not a substitute for RLS.

## 3. Proposed role separation

| Role class | Intended responsibility | Required restrictions |
|---|---|---|
| Migration owner | Owns D03 schema/tables and applies reviewed migrations | Not used by the application; credentials isolated; no interactive application traffic |
| Runtime login | Connection identity used by the D03 application/pool | Not table owner; not superuser; no `BYPASSRLS`; no DDL, role creation or policy administration |
| Runtime capability role | Optional non-login role for the minimum table privileges | No broad membership path that lets callers choose another tenant/scope role |
| Read-only operator/auditor | Operational inspection only, if Owner approves | Separate audited path; no source mutation, grant revocation or policy changes |

Do not run the application as the migration owner, table owner or superuser. Consider `FORCE ROW LEVEL SECURITY` on protected tables so the table owner is also subject to policies; superusers and `BYPASSRLS` roles still bypass RLS and must never be used by the runtime.

No role names or memberships are selected by this document. Production role creation requires explicit Owner authorization and a credential/key-custody decision.

## 4. Trusted scope context — unresolved design choice

Every policy must evaluate an authenticated, exact scope context. The context must identify the exact `group_id`, `company_id` and `business_id` (and project, if project-level isolation is required), plus the authorized operations and a bounded validity interval.

**A caller-set custom GUC alone is not a security boundary.** PostgreSQL custom settings can be set by ordinary sessions. A policy that trusts `SET app.business_id = ...` or `set_config(...)` without an independently verified binding is vulnerable to scope forgery.

Three provider-neutral patterns are available for Owner selection:

1. **Per-scope database login identity.** Map `session_user` to one exact scope in a protected mapping table. Strong database-native binding, but requires a credential/connection-pool lifecycle per scope and careful rotation.
2. **Signed Foundation context.** A narrowly granted `SECURITY DEFINER` context function verifies a short-lived, signed Foundation authorization assertion and binds it to the current transaction/backend. Signing-key custody, rotation, revocation and replay controls become explicit dependencies.
3. **Trusted connection broker.** A separately authenticated broker owns scope-bound connections and exposes only narrowly parameterized operations. The broker becomes a privileged security boundary and needs independent audit/recovery tests.

Do not select one by inference. In particular:
- Do not use employee/role IDs as proof of scope.
- Do not infer Company or Business ancestry from an opaque scope key.
- Do not let a runtime login switch among tenant roles unless the exact membership and context-binding design prevents cross-scope selection.
- Missing, expired, revoked, malformed or mismatched context must evaluate to DENY.
- Context must be transaction-local or otherwise reliably reset on every pool checkout/check-in; a previous request's scope must never leak to the next request.

## 5. Policy matrix to implement only after scope context is selected

| Table | Operation | Proposed predicate | Default |
|---|---|---|---|
| `group_research_records` | SELECT | Exact row Group/Company/Business scope matches trusted context; project check added if Owner requires project-level isolation | DENY without context |
| `group_research_records` | INSERT | `WITH CHECK` requires exact trusted scope; indexed scope columns and scope embedded in `record_json` must agree | DENY without context |
| `group_research_records` | UPDATE | `USING` checks old row scope and `WITH CHECK` checks new row scope; update cannot move a record to another tenant | DENY without context |
| `group_research_records` | DELETE | No policy; use versioned lifecycle/retention workflow rather than direct runtime deletion | DENY |
| `group_research_retrieval_grants` | SELECT | Exact trusted scope and exact source/version authorization | DENY without context |
| `group_research_retrieval_grants` | INSERT | Grant scope and source/version must match trusted context and approved grant decision | DENY without context |
| `group_research_retrieval_grants` | UPDATE | Exact old/new scope; permit only the approved revocation transition and required metadata | DENY without context |
| `group_research_retrieval_grants` | DELETE | No policy; revocation is explicit and auditable | DENY |

For nullable `company_id` and `business_id`, NULL must be interpreted only as an explicitly authorized scope level. It must never mean “all companies” or “all businesses.” The Owner must decide whether D03 production access is Group-, Company- or Business-scoped and whether project-level restrictions are required.

If scope fields are duplicated in `record_json`, add a database-level consistency check (constraint or trigger) so indexed policy columns cannot authorize a row whose serialized domain object carries a different scope.

## 6. Required adversarial conformance before any policy activation

The existing PR #2136 test proves only the no-policy default-deny baseline. After the Owner selects the trusted context mechanism, add one integrated disposable-PostgreSQL role test matrix:

1. Exact same-scope SELECT, INSERT and allowed UPDATE succeed.
2. Cross-Business, cross-Company and cross-Group reads return no rows; writes fail.
3. Missing context, NULL context, expired context, revoked context and mismatched actor/context fail closed.
4. Forged custom GUC values do not grant access.
5. UPDATE cannot change Group/Company/Business/project scope.
6. DELETE remains denied to the runtime role.
7. A retrieval grant cannot be read, created or revoked outside its exact source/version/scope.
8. Transaction rollback removes context and writes; pooled connection reuse cannot carry prior scope.
9. Runtime role cannot create roles, alter policies, disable/force-toggle RLS, own protected tables or obtain `BYPASSRLS`.
10. Migration-owner, runtime-role and read-only-operator behavior are tested separately; no test uses the production application credential.

## 7. Migration and rollback constraints

- Keep the current no-policy default-deny behavior until the full role/context design and positive/negative test matrix are accepted.
- Apply policy migrations in an explicit versioned migration; never silently add broad `USING (true)`, wildcard or fallback policies.
- Verify `pg_class.relrowsecurity`, `relforcerowsecurity`, `pg_policies`, table owners, role attributes, grants and memberships after migration.
- Test rollback on a disposable database. Rollback must restore the previous default-deny state, not disable RLS or grant broad access.
- Do not make the runtime role owner of protected tables or grant it policy/DDL administration.
- Keep RLS policy version and trusted-context version visible in deployment evidence and audit metadata without recording secrets or signed token contents.

## 8. Owner decisions required before production policy implementation

1. Choose the authoritative scope-context pattern (per-scope DB identity, signed Foundation context, or trusted connection broker).
2. Define whether D03 production access is Group-, Company- or Business-scoped, and whether project-level restrictions are required.
3. Approve exact runtime operations for research records and retrieval grants, including lifecycle update and revocation behavior.
4. Approve role ownership, membership, credential rotation and connection-pool boundaries.
5. Approve policy versioning, migration window, rollback and operational audit expectations.

Until these decisions are made, continue only with default-deny tests and provider-neutral design. Do not add production RLS policies, create production roles, widen grants, change credentials, deploy, retrieve live sources or transfer evidence bytes externally.
