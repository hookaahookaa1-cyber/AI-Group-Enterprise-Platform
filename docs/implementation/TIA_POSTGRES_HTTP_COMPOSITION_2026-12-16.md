# TIA PostgreSQL HTTP composition — 16 December 2026

**Status:** merged reusable composition factory; production deployment and activation remain unproven and blocked by the existing W1/DB2-L/TIA production gates.  
**Code:** `src/tia/postgres_runtime.py`  
**Related merges:** PR #1644 (`796aadf07e7c6ec19d9749ea577b6617285bbfe0`); PR #1645 (`df4a38f27c97733045d333d29154607aaa55d291`).

## 1. Purpose

Provide one explicit, caller-invoked composition path for the TIA business HTTP application using PostgreSQL repositories and the existing Foundation application. This removes the need for tests or deployment code to manually wire every TIA service and makes the shared connection boundary executable and testable.

The factory is a reusable source composition, not proof that the default ASGI process or an external deployment invokes it.

## 2. Composition contract

`build_postgres_tia_composition(connection, foundation_application=...)`:

1. Requires a caller-managed PostgreSQL connection exposing psycopg cursor behavior.
2. Requires `foundation_application.repository.connection is connection`; a separate Foundation connection is rejected.
3. Constructs the eleven PostgreSQL TIA business repositories on that exact object:
   - Trade Requests
   - Counterparties
   - Evidence
   - Discovery
   - Verification
   - Offers
   - RFQs
   - Commercial Analysis
   - Risk Reviews
   - Operational Assessments
   - Reports
4. Verifies each repository retained the exact same connection.
5. Composes Discovery, Verification, Website Inspection, Offer Intake, Commercial Analysis, Risk Review, Operational Assessment and Reporting services.
6. Constructs `TIAApplication` and passes it with the same Foundation application to the existing `ai_group_api.app.create_app` factory, which registers TIA HTTP routes and enforces Foundation identity equality.
7. Returns the API app, TIA application and an immutable mapping of the repositories.

The existing PostgreSQL D03 project-link adapter may be supplied through `research_project_links`; the factory rejects it unless it exposes the exact same connection. The D03 research-read port remains an optional injected read-only dependency.

## 3. Transaction and persistence boundary

- PostgreSQL TIA repositories are caller-transaction-managed; the factory does not commit, roll back or close the connection.
- The factory does not apply or verify schema migrations. The caller must prepare and verify the required schema before composition.
- The explicit `apply_tia_business_postgres_migrations` / `verify_tia_business_postgres_migrations` functions remain separate operations and are not called by the factory.
- The TradeRequest create/transition vertical slice additionally rejects split Foundation/TIA repository connections. Its PostgreSQL integration test proves successful creation plus Foundation action audit, missing-Business denial, and rollback when action-audit append fails.
- The factory ensures all eleven TIA repositories are composed over the same Foundation connection. Manually constructed `TIAApplication` instances outside this factory do not receive that all-repository composition guarantee.

## 4. Non-activation boundaries

The factory does not:
- apply migrations or write schema/data during composition;
- create, close or otherwise own the caller's database connection;
- start Agent/Runtime workers or a task scheduler;
- activate provider registries, models, paid services or external data-transfer paths;
- dispatch RFQs, send buyer/supplier communications, issue offers or create commercial commitments;
- change the module-level `app = create_app()` in `src/ai_group_api/app.py`.

The default module-level ASGI app still receives no `tia_application` argument and therefore does not register TIA routes. No in-repository production deployment caller for this factory has been established.

## 5. Validation evidence

### PR #1644 — provider-neutral services and request vertical slice

- PostgreSQL Persistence Conformance: 522 passed.
- Final Enterprise Batch Acceptance: 1,055 passed, 0 failures, 0 errors, 0 skips.
- TIA Operational Acceptance, D03 Research Integration, Discovery Provider Tests, Governed Provider Integration, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger: success.
- Merged as `796aadf07e7c6ec19d9749ea577b6617285bbfe0`.

### PR #1645 — PostgreSQL HTTP composition factory

- PostgreSQL Persistence Conformance: 533 passed.
- Final Enterprise Batch Acceptance: 1,055 passed, 0 failures, 0 errors, 0 skips.
- TIA Operational Acceptance: 61 passed, 1 warning.
- D03 Research Integration, Discovery Provider Tests, Governed Provider Integration, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger: success.
- Composition tests cover exact Foundation/TIA connection identity, all eleven repository bindings, TIA route registration, invalid Foundation connection, invalid database connection and rejection of split D03 project-link persistence.
- Merged as `df4a38f27c97733045d333d29154607aaa55d291`.

These tests prove the bounded factory and the TradeRequest PostgreSQL vertical slice. They do not prove the complete request-to-report commercial journey on PostgreSQL, live provider behavior, deployment invocation, production readiness, or W1/DB2-L acceptance.

## 6. Remaining dependency-safe work

1. Add a disposable-PostgreSQL end-to-end TIA business journey test through request, discovery, counterparty/evidence, verification, RFQ, offer intake, analysis, risk and report using the new composition.
2. Prove API authentication/session and persisted audit correlation through the composed HTTP app; the composition factory alone does not close D02 read-after-access acknowledgement, event-identity or correlation gaps.
3. Reconcile the full Foundation PostgreSQL repository contract and remaining mutation participants without weakening the exact connection boundary.
4. Keep Agent/Runtime PostgreSQL composition, migrations and activation separate; `src/tia/agents/runtime.py` remains the SQLite reference runtime.
5. Keep W0 active, W1/#521 and DB2-L/#1358 open, and TIA Production/#455 blocked until their governed acceptance criteria are met.

No Supabase database was inspected, migrated or written during these merges. Supabase verification remains deferred until the database integration step in the execution sequence.
