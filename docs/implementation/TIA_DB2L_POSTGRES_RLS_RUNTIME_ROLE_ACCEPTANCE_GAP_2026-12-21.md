# TIA DB2-L — PostgreSQL RLS and Runtime Database-Role Acceptance Gap

**Snapshot:** 21 December 2026  
**Verified main after PR #1869:** 7c1180d0468cc2279bc87386cdf265ed8048f175  
**Scope:** Static source and test review only. No database connection or production role inspection was performed.

## 1. Executive finding

The TIA business migration plan enables PostgreSQL Row-Level Security (RLS) on the thirteen TIA business tables and the shared schema-migration ledger. The source then verifies only that PostgreSQL reports RLS as enabled. The bounded repository search found no CREATE POLICY or FORCE ROW LEVEL SECURITY declarations.

The current evidence therefore establishes **RLS enabled**, but does not establish the effective authorization behavior of the production TIA application role, a tenant-context propagation mechanism, or database-enforced tenant isolation. This is an acceptance gap, not proof that the current deployment is defective: the application may intentionally use a trusted owner/BYPASSRLS connection while the Data API is denied by default. That deployment role and trust model are not proven by the source reviewed.

## 2. Source evidence

### 2.1 Migration behavior

src/tia/postgres_migrations.py::TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS:
- executes ALTER TABLE ... ENABLE ROW LEVEL SECURITY for thirteen TIA business tables;
- also enables RLS on ai_group_schema_migrations;
- verifies each table's pg_class.relrowsecurity flag;
- does not declare row policies, FORCE ROW LEVEL SECURITY, or verify the set of pg_policies.

The migration plan applies this security component after the business repository migrations. It remains explicit and opt-in; repository construction does not run it.

### 2.2 Test behavior

tests/test_tia_postgres_migrations.py::test_ordered_plan_applies_verifies_and_is_idempotent:
- applies the complete ordered migration plan;
- verifies it;
- reapplies it to prove idempotency;
- checks that RLS is enabled on the expected fourteen relations;
- checks that Agent Runtime tables are absent.

The test does not create a non-owner application role, grant it schema/table privileges, issue SELECT/INSERT under that role, verify default-deny behavior, or verify tenant-specific row policies. The disposable workflow's PostgreSQL service is not evidence of the production runtime role.

### 2.4 Disposable non-owner characterization — PR #1869

The exact-head disposable PostgreSQL test `test_rls_default_denies_non_owner_role_without_policy` passed in workflow run `50831085802`. It creates a UUID-isolated schema and a unique NOLOGIN role, grants schema USAGE and table SELECT/INSERT/UPDATE/DELETE, and confirms:
- no row policy exists on the tested TIA business table;
- the non-owner role sees zero rows;
- UPDATE and DELETE affect zero rows;
- INSERT is rejected with `InsufficientPrivilege`;
- the table owner still sees its own seeded row.

The test cleans up the temporary role and grants. This proves the expected PostgreSQL default-deny behavior in disposable CI only. It does not identify the production application role, establish tenant-context handling, or approve a positive tenant policy.

**Exact-head checks:** PostgreSQL Persistence Conformance `50831085802`, Final Enterprise Batch Acceptance `50831085804`, DB2-L AST Census `50831085797`, Project Activity Ledger append-event runs `50831085754` and `50831077903`: all SUCCESS. PR #1869 merged as `7c1180d0468cc2279bc87386cdf265ed8048f175`.

### 2.3 Runtime composition behavior

src/tia/postgres_runtime.py::build_postgres_tia_composition:
- requires a caller-managed PostgreSQL connection;
- requires the supplied Foundation repository to retain the exact same connection object;
- constructs all TIA business repositories on that connection;
- does not validate the database role, issue SET ROLE, establish a tenant/session GUC, or install a database policy context.

The repositories apply Business-scoped predicates in their own SQL methods. Those predicates are application query behavior and are not a substitute for accepted database RLS policies.

## 3. PostgreSQL security semantics and the unresolved decision

For a table with RLS enabled and no applicable policy, ordinary roles subject to RLS receive default-deny behavior. Table owners normally bypass RLS unless FORCE ROW LEVEL SECURITY is enabled; superusers and roles with BYPASSRLS also bypass it.

Therefore two materially different runtime outcomes remain possible:
1. A non-owner, non-BYPASSRLS runtime role may be unable to read or write the TIA tables until explicit policies and tenant context are provided.
2. An owner/BYPASSRLS runtime role may operate successfully, but RLS is not enforcing row-level tenant isolation for that role.

The current source does not identify which outcome is intended or used in a real deployment. Do not infer either outcome from the disposable CI tests.

## 4. Required Architecture/Security acceptance inputs

The consolidated decision artifact is `TIA_DB2L_RLS_RUNTIME_ROLE_ARCHSEC_DECISION_BRIEF_2026-12-21.md`. It records the verified authorization/composition facts, thirteen-table scope-column map, two principal runtime-role models and the full decision checklist. No model is selected by that brief.

Before changing database policy or runtime role behavior, accept and record:
- exact production application database role(s), ownership and BYPASSRLS attributes;
- whether the application intentionally uses an owner/service role or a least-privilege non-owner role;
- the authoritative source and lifecycle of Group/Company/Business tenant context;
- whether tenant context is transaction-local and how it is cleared on connection reuse;
- the policy predicates and table-by-table read/write matrix;
- whether FORCE ROW LEVEL SECURITY is required and how migrations/maintenance operate under it;
- treatment of background workers, migrations, health checks, Foundation/TIA shared connection, and privileged administrative operations;
- negative cross-tenant tests and positive same-tenant tests under the exact non-owner runtime role.

No policy, role, grant, migration, runtime setting or production behavior is approved by this gap note.

## 5. Safe next increment

1. **Completed in this increment:** add a disposable-PostgreSQL characterization test using a uniquely named NOLOGIN non-owner role, with schema/table privileges granted explicitly. It confirms that, with RLS enabled and no row policy, SELECT returns no rows, UPDATE/DELETE affect zero rows, INSERT is rejected, and the table owner still sees its own row. The test creates and drops only its temporary role and uses the isolated test schema.
2. Obtain Architecture/Security disposition for the intended application database role and RLS trust boundary.
3. Only after policy acceptance, add positive tenant-scoped access tests and negative cross-tenant tests under the exact intended non-owner role.
4. Verify the complete TIA HTTP composition under the accepted role and exact Foundation/TIA connection topology.
5. Keep owner/BYPASSRLS behavior and Data API restrictions distinct; do not treat RLS-enabled catalog flags as proof of tenant isolation.

## 6. Non-claims and status

- No production database was inspected.
- No application database role, credential, grant, policy, tenant GUC or live data was accessed.
- No runtime or schema behavior changed.
- The twelve business-domain repository conformance suites remain useful for repository-port behavior, but do not close this RLS/runtime-role gate.
- The complete PostgreSQL Agent Runtime remains NON_ACTIVATABLE; EC-08 typed audit, W1/Foundation, DB2-L reachability, hosted recovery and production release gates remain open.
