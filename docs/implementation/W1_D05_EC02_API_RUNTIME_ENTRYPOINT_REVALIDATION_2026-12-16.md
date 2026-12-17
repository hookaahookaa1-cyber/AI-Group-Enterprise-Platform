# W1 D05 EC-02 — API and runtime entrypoint revalidation

**Review date:** 2026-12-16  
**Baseline:** current `main` after PR #1584 merge  
**Status:** BOUNDED SOURCE REVALIDATION — NOT A DEPLOYMENT OR RUNTIME WITNESS

## 1. Purpose

Revalidate whether the API/application entrypoints provide an in-repository path that constructs the 38 injected `require_scope` service authorizers and makes those services reachable from a non-test runtime. This is a continuation of the W1 EC-02 composition-binding audit, not an authorization to create missing runtime wiring.

## 2. Current source facts

### 2.1 FastAPI factory

Current `src/ai_group_api/app.py` defines `create_app(...)` with optional injected `foundation_application`, TIA application, and individual business services.

- It enforces that a supplied TIA application shares the exact supplied FoundationApplication object.
- TIA request, commercial, outreach, analysis and reporting routes are registered only when a non-null `tia_application` is supplied.
- Other domain routes are likewise opt-in and require their corresponding injected services.
- The module-level ASGI object is exactly `app = create_app()`, with no Foundation application, TIA application, or optional business services.
- Therefore the default ASGI object is the health/OpenAPI boundary; it does not register the TIA business routes or construct the Group OS services/38 authorizers.

This is source-proven for the default module object. It says nothing about external hosts injecting services into a separately constructed app.

### 2.2 Owner model-intelligence factory

Current `src/ai_group_api/owner_model_intelligence.py` defines:
- `build_owner_model_intelligence_services(runtime, foundation_application, owner_employee_id=...)`;
- `create_owner_model_intelligence_app(runtime, foundation_application, owner_employee_id=..., **app_options)`.

The helper validates that Foundation and PlatformRuntime share the exact SQLite connection and that the configured Owner employee matches the enrolled active Foundation identity. It then constructs Owner model-intelligence services and passes them to `create_app`.

A current-main exact-name search for `create_owner_model_intelligence_app(` returned the source definition and `tests/api/test_owner_model_intelligence_composition.py`; no non-test caller was returned. This helper does not construct the 38 Group OS service authorizers and is not evidence of production reachability.

### 2.3 TIA Agent runtime factory

Current `src/tia/agents/runtime.py` defines `build_tia_agent_runtime(...)`. It explicitly constructs `FoundationAgentCapabilityAuthorizer` and injects it into the TIA worker and tool broker. However:
- the factory is a caller-owned reference composition helper;
- it requires SQLite stores/ledgers and exact SQLite connection sharing for selected participants;
- it does not start the worker or own lifecycle;
- the factory does not instantiate the 38 Group OS `ScopedTaskAuthorizer` ports;
- prior current-main bounded searches and the TIA DB2-L reconciliation identify no non-test production TIA runtime/API composition caller or launcher.

This is a separate TIA Agent authorization path and must not be counted as closing the Group OS EC-02 authorizer binding gap.

### 2.4 Declared application launch surface — historical 16 December snapshot

At the time of the original 16 December review, the portable API/worker process entrypoint implementation had not yet been incorporated into this revalidation document. The original statement that only the model-research console command existed is superseded by the 17 December current-main correction in Section 7 below.

The current process commands are:
- `ai-group-api = ai_group_api.runner:main`
- `ai-group-tia-worker = tia.agents.worker_runner:main`

These are portable process/lifecycle entrypoints, not concrete TIA or Group Foundation service factories.

## 3. Search results and limits

Current-main exact-name searches:
- `create_owner_model_intelligence_app(`: source definition plus one test caller.
- `build_owner_model_intelligence_services(`: source definition and internal call from the app factory only.
- `create_app(`: source factory/default module construction and numerous test constructions; no result establishes a production composition root for the 38 injected authorizers.
- `uvicorn`: now used by `src/ai_group_api/runner.py` to serve the explicitly factory-composed ASGI app.
- `ai_group_api.app:app`: remains the health/OpenAPI-only default; the portable runner deliberately does not fall back to it.
- `gunicorn`: no current source launcher evidence was found in the bounded search.
- `AI_GROUP_API_FACTORY` and `AI_GROUP_TIA_WORKER_FACTORY`: exact-name source results are the two runner consumers; no in-repository concrete production factory definition/caller was established.

These are bounded indexed-source searches. They do not inspect a hosting provider, external deployment repository, container command injected by an operator, runtime process, reflection, generated code, or private environment variables. External wiring remains UNKNOWN.

## 4. EC-02 disposition

The API entrypoint revalidation does not change the prior classification:
- 38 injected `require_scope` authorizer calls remain unbound source candidates for production Foundation audit-event purposes.
- The one explicit `FoundationGroupToolAuthorizer` factory remains a concrete source adapter, but no non-test factory caller has been established.
- The TIA Agent runtime's `FoundationAgentCapabilityAuthorizer` is a distinct explicit reference path, not a substitute for the Group OS authorizer Protocol bindings.
- No production composition root currently proven in this bounded repository review constructs the full Group OS service graph and binds those 38 ports to Foundation.

Do not infer a production negative beyond the search boundary. The correct classification is **NOT ESTABLISHED / UNKNOWN OUTSIDE THE REPOSITORY**, not “external deployment does not exist.”

## 5. Governance and next dependency

No new composition root, API launcher, runtime adapter, permission map, catalogue entry, role mapping, grant, migration, deployment, provider activation, or external contact is proposed or implemented here.

The unresolved architectural dependency is an Owner-governed identification of the intended private runtime boundary and lifecycle owner. Only after that boundary is explicitly approved can a source-specific wiring review establish whether the 38 authorizer ports are bound and whether their Foundation producer, actor, exact permission, typed Scope, append/acknowledgement and transaction semantics satisfy EC-02/D02.

**Disposition:** evidence-only revalidation. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 and D01 denial-gap remain OPEN; W1 remains NOT ACCEPTED; W2 remains BLOCKED; Issue #521 remains OPEN / BLOCKING W2.


## 6. Permission catalogue seed boundary — additional current-main search

Exact searches for selected source-visible EC-02 permission IDs and `seed_permission_catalogue` returned:

- `tests/permission_fixtures.py` defines `seed_permission_catalogue(app)`; its import/use results are test modules.
- The fixture creates/activates a bounded set of permissions and authority rules for tests. It is not a production bootstrap or deployment seed.
- Additional exact permission definitions and grants appear in dedicated tests, including tests for Group Tool audit reader/anchor, Operations adapters, SLA review, notifications and dead-letter governance.
- Source declarations such as `operations.outbox.dead_letter.read`, `operations.notification.read`, `operations.sla.review.claim`, and `operations.incident.read` prove caller-side action strings only. Test-created ACTIVE definitions and grants prove only the corresponding test setup.
- No current production permission-catalogue seed/activation path or live catalogue snapshot was established by these searches.

Accordingly, permission identity and caller-side value can be source-proven in selected cases, but ACTIVE catalogue membership, role mapping, employee assignment and individual Business grant remain UNKNOWN outside test fixtures. This is a separate gap from the injected-authorizer composition binding and must not be conflated with it.

 
## Follow-up caller-map evidence — 16 December 2026

The injected authorizer source map is refined by a direct read of:
- src/ai_group_platform/incident_workflow.py (IncidentApplicationService, lines 15–64);
- src/group_operating_systems/tasks/sla_review_reporting.py (SLAReviewOperationalReportService, lines 50–105);
- src/group_operating_systems/tasks/sla_review_workflow.py (SLAReviewCaseWorkflowService, lines 124–176).

Exact permission inputs and actor/scope lineage are recorded in W1_D05_EC02_INJECTED_REQUIRE_SCOPE_CONSTRUCTION_TRACE_2026-12-15.md section 8.3. Exact-name construction searches found test constructors only. No production service factory, Foundation-bound authorizer, active permission catalogue snapshot, role mapping or Business grant is proven.

This narrows source-level permission-input uncertainty for three services but does not reduce the 38 unproven injected bindings, promote any of the 11 D05 EC-02 rows, or close D02 R8 / D01 denial-gap. W1/#521 remains OPEN / BLOCKING W2.

 
## W1 D05 source inventory — require_scope AST register v2

PR #1593 merged as cea558208a9fc39eda1a9e6587cb27142360d27e. The D05 AST census now reports 43 source-level require_scope call expressions across 37 files: 4 direct Foundation access-controller calls, 1 GroupToolBroker adapter call and 38 injected-authorizer calls. The persisted full source/actor/permission/scope expression register is in W1_D05_EC02_INJECTED_REQUIRE_SCOPE_CONSTRUCTION_TRACE_2026-12-15.md section 8.4.

This is static source evidence, not proof of runtime composition, production reachability, active permission catalogue membership, grants, trusted principal provenance or D05 acceptance. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; the 38 injected call expressions remain unbound; D02 R8 and D01 durable-denial gap remain open; W1/#521 still blocks W2.

 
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


## 7. Current-main correction — portable process entrypoints are present; concrete factories remain absent (17 December 2026)

**Current main baseline:** `0dc0a5cc6c5f51fb90b4a3b9269d5100ea71a03b` (after PR #1651 merge).

The 16 December text above is now reconciled against the merged WP-E portable runtime implementation:

### 7.1 API process

- `pyproject.toml` declares `ai-group-api = ai_group_api.runner:main`.
- `src/ai_group_api/runner.py::build_configured_app` requires `AI_GROUP_API_FACTORY=package.module:callable`, resolves it through `load_factory`, invokes it and rejects a non-ASGI result.
- The runner then starts Uvicorn with bounded host/port and graceful-shutdown settings.
- It does not fall back to `src/ai_group_api/app.py::app`; the module-level `app = create_app()` remains health/OpenAPI only and has no Foundation/TIA business services.

### 7.2 TIA worker process

- `pyproject.toml` declares `ai-group-tia-worker = tia.agents.worker_runner:main`.
- `src/tia/agents/worker_runner.py` requires `AI_GROUP_TIA_WORKER_FACTORY=package.module:callable`.
- The factory result must expose `worker.run_once(limit, worker_id)` and `close()`; the runner handles bounded polling and graceful batch-boundary stop/cleanup.
- The runner does not construct database stores, Foundation identity, permissions, authorization, audit sinks, provider adapters or a TIA Agent Runtime.

### 7.3 TIA PostgreSQL HTTP composition

`src/tia/postgres_runtime.py::build_postgres_tia_composition` is a real reusable composition helper. It builds eleven TIA business repositories and the TIA HTTP application over the exact caller-owned PostgreSQL connection shared with the supplied FoundationApplication. It does not own/close the connection, migrate schemas, start workers or activate providers.

Exact-name bounded source search for `build_postgres_tia_composition(` returned its source definition, its documentation and test callers only; no non-test production API/worker factory caller was established. The helper therefore proves that the composition can be constructed, not that the deployed process invokes it.

### 7.4 What is and is not established

| Capability | Current evidence | Disposition |
|---|---|---|
| Portable API process launcher | `ai-group-api`, explicit factory loader, Uvicorn and bounded shutdown | IMPLEMENTED / CI-tested |
| Portable TIA worker process launcher | `ai-group-tia-worker`, explicit managed runtime factory, batch-boundary shutdown and close | IMPLEMENTED / CI-tested |
| TIA business HTTP composition helper | `build_postgres_tia_composition`, eleven PostgreSQL repositories and same Foundation connection | IMPLEMENTED / integration-tested |
| Concrete production API factory | No source definition/caller found for `AI_GROUP_API_FACTORY` | NOT ESTABLISHED |
| Concrete production TIA worker factory | No source definition/caller found for `AI_GROUP_TIA_WORKER_FACTORY` | NOT ESTABLISHED |
| PostgreSQL TIA Agent/Runtime worker | Existing Agent runtime remains SQLite reference; no PostgreSQL Agent Runtime composition established | OPEN — DB2-L/#1358 |
| External deployment invocation / Cloud Run service wiring | Not inspectable from repository-only evidence; no deployment/secret/IAM activation was performed | UNKNOWN / OWNER-GATED |

### 7.5 Correct next dependency

Do not create another launcher or duplicate process lifecycle. The next technical work is to prepare the concrete factory contract only after the trusted production runtime boundary, identity issuer/verifier, exact Foundation connection, permission catalogue/grants, and PostgreSQL Agent/Runtime persistence dependencies are proven. The portable runners should remain thin, provider-neutral process shells.

The intended runtime target remains Cloud Run under ADR-003. GCP project/account/region/billing, service accounts/IAM, live secret bindings, cloud resource creation and deployment/cutover remain Owner-reserved. No such resource or service was activated by this review.

This correction supersedes only the stale launcher statement in the 16 December source revalidation. It does not change W0/W1/DB2-L/TIA Production gates or prove any production runtime composition.
## 8. Current-main Foundation identity and TIA authorization source map — 17 December 2026

**Baseline:** main at 5ab2f64b85c591e99ffe75a05760f97bac13fd17. This is a bounded source inspection, not a live catalogue export or deployment witness.

### 8.1 TIA API and process boundary

- src/ai_group_api/runner.py::build_configured_app resolves only the explicit AI_GROUP_API_FACTORY=module:callable, invokes it, and requires an ASGI callable. src/ai_group_platform/runtime_entrypoints.py::load_factory has no default fallback. The module-level ai_group_api.app:app remains the health/OpenAPI-only app.
- src/tia/agents/worker_runner.py similarly requires AI_GROUP_TIA_WORKER_FACTORY; its returned object must expose worker.run_once and close(). The runner does not construct Foundation, persistence, permissions, audit sinks or Agent Runtime.
- src/tia/postgres_runtime.py::build_postgres_tia_composition is a reusable PostgreSQL HTTP composition helper over the caller-supplied FoundationApplication and exact caller-owned connection. It is not itself a process factory or worker composition. Current-main bounded search evidence in Section 7 still finds no non-test production factory caller. External invocation remains UNKNOWN / OWNER-GATED.

### 8.2 Trusted Foundation context and actor lineage

- FoundationApplication.authenticate requires configured credential verification, resolves the verified issuer/subject through the identity binding store, checks the registered employee and Active workforce identity, creates a bounded session, and appends authentication audit in the repository transaction.
- FoundationApplication._trusted_employee_id accepts only the exact in-process TrustedRequestContext object issued by that FoundationApplication instance, checks expiry/session identity, and revalidates the persisted session and issuer/subject binding. A context from another application instance is rejected.
- TIAApplication._authorize calls foundation.check_scope_access_as(context, permission, scope); the actor returned to TIA audit/business methods is context.principal.employee_id. _authorize_business resolves the Business from the Foundation repository and constructs Scope(group_id, company_id, business_id); it does not trust a client-supplied Group/Company tuple.
- This establishes source-level trusted context and exact Business ancestry checks for this application path. It does not establish which credential verifier, identity binding, database, or app instance is configured in an external deployment.

### 8.3 TIA permission input inventory (caller-side strings only)

The current src/tia/application.py source passes these distinct permission IDs into Foundation scoped authorization:

- tia.analysis.run
- tia.counterparty.create, tia.counterparty.read
- tia.discovery.run
- tia.evidence.add
- tia.offer.read, tia.offer.receive
- tia.report.generate
- tia.request.create, tia.request.read, tia.request.transition
- tia.rfq.create, tia.rfq.read, tia.rfq.submit
- tia.risk.review
- tia.verification.record
- tia.website.inspect

This list is the bounded set of literal authorization inputs found in the TIA application source, not an approved permission inventory. Operational assessment currently authorizes through tia.analysis.run; audit action tia.operational_analysis.run (or tia.operational_analysis.reuse) is a separate event label and is not evidence of a matching permission catalogue entry.

### 8.4 Foundation evaluation and grant chain

- AccessController.require_scope validates the permission identifier and typed Scope; it requires an existing consistent scope, ACTIVE permission definition, registered employee, covering active assignment, covering active role-permission mapping, active subject grant, and Active workforce identity when one is present. Owner-reserved definitions additionally require explicit Owner approval.
- Permission definitions are Owner-created as DRAFT and Owner-transitioned to ACTIVE/RETIRED. Role mappings and grants are separate governed records; caller strings alone do not create or activate them.
- check_scope_access_as is a standalone authorization evaluation: on PostgreSQL it requires an idle connection and uses the committed audit path. Protected request creation has a separate check_scope_access_for_protected_operation_as path that accepts STAGED only when the repository attests same-connection atomic staged audit and the caller owns the outer UoW.
- tests/permission_fixtures.py seeds only nine generic test permissions; it contains no TIA permission seed. It is not a production catalogue. The bounded current-main inspection did not establish active TIA catalogue entries, role mappings, assignments or Business grants in a live runtime.

### 8.5 Disposition and next evidence

| Layer | Source evidence | Runtime disposition |
|---|---|---|
| API/worker portable launchers | Explicit factory variables and fail-closed factory loader | Implemented; factory caller not established |
| TIA request actor | Foundation-issued context, persisted session and identity binding revalidation | Source contract established; deployed verifier/config unknown |
| TIA Business scope | Foundation Business lookup → exact Group/Company/Business Scope | Source contract established |
| TIA permission strings | 17 distinct caller-side permission inputs listed above | Caller strings known; ACTIVE catalogue/mapping/grants unknown |
| Foundation authorization | Catalogue + assignment + role mapping + individual grant + identity + Owner rule | Source lifecycle/evaluator implemented; live state unknown |
| Audit | Standalone authorization requires committed audit; protected create has explicit staged atomic boundary | Source boundary established; production durable anchor/read-back not proven |

No production factory, permission, grant, identity, database, audit anchor, credential, provider, cloud resource or deployment was created or changed. W1/#521 remains OPEN / BLOCKING W2; DB2-L/#1358 remains OPEN; TIA Production/#455 remains gated; product-requirement mutation decision #1575 remains OPEN. External deployment wiring remains UNKNOWN.
### 8.6 Denial-audit durability is not equivalent to fail-closed authorization

Current src/group_foundation/scoped_access.py distinguishes the authorization decision from its denial witness:

- The allowed path calls _append_authorization_audit and raises AuditAppendNotConfirmedError unless it validates a COMMITTED receipt (or an explicitly permitted STAGED receipt within the protected caller UoW).
- The denial path calls _audit_scope_denial → _append_denial_audit → _append_authorization_audit. If the append is not confirmed, _append_denial_audit emits a payload-free logger.error diagnostic and returns; the original AccessDeniedError/RecordNotFoundError remains the primary result.
- Consequently, authorization remains fail-closed, but a denied attempt can lack a confirmed durable audit record. A process log is not proof of durable, independently recoverable denial evidence or an operator recovery queue.
- The code's typed append result vocabulary includes LOOKUP_UNAVAILABLE, ACK_LOSS_CONFIRMED and COMMIT_OUTCOME_UNKNOWN, but the denial helper does not convert an unconfirmed denial receipt into a durable incident/reconciliation artifact.

Disposition: D01 durable-denial visibility/recovery remains OPEN. Do not weaken the denial or silently change its exception semantics. Closure needs an approved durable denial/outbox/incident contract, typed acknowledgement and reconciliation/alerting evidence under W1/#521. This review adds no production change.

### 8.7 D01 denial-gap logical contract — test-only choreography

The cross-domain logical contract is already accepted by D01-W1-EC02-005, D02-W1-EC02-006, D04-W1-EC02-004, D05-W1-EC02-002 and ARCHSEC-W1-EC02-006. These decisions do **not** authorize runtime.

PR test-only work adds `tests/test_w1_denial_gap_contract.py`, a self-contained in-memory fake that:
- binds idempotency to the original source event ID and exact conflict tuple (D02 fingerprint, source family, scope tuple and failure code);
- returns the same logical record on exact replay and CONFLICT without overwrite for changed immutable identity/scope;
- enforces D04's closed source/failure vocabularies, exact GROUP/COMPANY/BUSINESS tuple forms, minimized fields and UTC timestamp;
- limits `SYSTEM_UNRESOLVED_TARGET` to the FND-003 family, excludes Business ID and requires explicit trusted-context provenance for any retained Group/Company references;
- always returns `UNVERIFIED_FAILURE_DOMAIN` with no durability attestation, so an in-memory fake cannot masquerade as durable storage.

The fake is not imported by `src/`, has no production caller, no system principal, no database, no Operations API and no reconciliation/notification path. It is only deterministic logical-contract choreography; it does not close D02 R8, the 11 D05 row-level proofs, Owner topology/backup/restore, D04 retention/export/legal-hold, or D01 durable visibility.

No production source, schema, migration, permission, identity, credential, provider, cloud resource or deployment changed. W1/#521 remains OPEN / BLOCKING W2; runtime remains NOT AUTHORIZED.
