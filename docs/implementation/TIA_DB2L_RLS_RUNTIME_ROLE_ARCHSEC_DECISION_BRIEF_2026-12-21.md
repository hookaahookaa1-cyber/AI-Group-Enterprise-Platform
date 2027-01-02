# TIA PostgreSQL RLS Runtime-Role — Architecture/Security Decision Brief

**Date:** 21 December 2026  
**Verified source baseline:** `a25f31cef0409e8286347268689da534a5f04143` (PR #1870)  
**Related issue:** #1358  
**Status:** EVIDENCE-BASED DECISION BRIEF — NO OPTION SELECTED / NO RUNTIME AUTHORIZATION

## 1. Decision requested

Architecture/Security must define the database trust boundary for the TIA PostgreSQL HTTP composition before any positive tenant-policy implementation or production role configuration.

This brief presents the source facts and the two principal viable role models. It does not approve a database role, grant, policy, migration, tenant context, runtime behavior, production deployment or data access.

## 2. Verified source and test facts

### 2.1 TIA application authorization

`src/tia/application.py::TIAApplication._authorize_business`:
1. Resolves the requested Business through the supplied Foundation repository.
2. Rejects when the Business is unavailable.
3. Constructs the exact Group/Company/Business `Scope` from the authoritative Business record.
4. Delegates the permission and exact Scope through the TIA authorization path to Foundation.

This establishes an application authorization path. It does not itself install PostgreSQL row context or change the database role.

### 2.2 PostgreSQL composition and transaction ownership

`src/tia/postgres_runtime.py::build_postgres_tia_composition`:
- Requires Foundation and all TIA business repositories to share the exact same caller-managed PostgreSQL connection.
- Does not apply migrations, commit/rollback/close the connection, set a database role, or establish a tenant/session variable.
- TIA PostgreSQL adapters are caller-transaction-managed. The composition does not provide a per-request transaction wrapper or a connection-pool reset contract.

The request/worker transaction owner and context lifecycle must therefore be identified before transaction-local RLS context can be safely introduced.

### 2.3 Business table scope columns

The 13 relations protected by the current TIA business-security migration all have a relational `business_id` and `group_id`. The relational `company_id` projection is not uniform:

| TIA table | Relational scope columns |
|---|---|
| `tia_trade_requests` | group_id, company_id (nullable), business_id |
| `tia_counterparties` | group_id, company_id (nullable), business_id |
| `tia_discovery_candidates` | group_id, business_id |
| `tia_source_evidence` | group_id, business_id |
| `tia_claim_assessments` | group_id, business_id |
| `tia_supplier_offers` | group_id, business_id |
| `tia_rfq_drafts` | group_id, business_id |
| `tia_commercial_analyses` | group_id, business_id |
| `tia_offer_risk_reviews` | group_id, business_id |
| `tia_reports` | group_id, business_id |
| `tia_operational_assessments` | group_id, business_id |
| `tia_d03_research_project_links` | group_id, company_id, business_id |
| `tia_verification_checks` | group_id, business_id |

Thus `business_id` is the common relational discriminator across all 13 tables. A Business-only RLS predicate is technically expressible, but it does not by itself verify that the stored `group_id` (or any JSON-only Company scope) is consistent with the authoritative Business hierarchy. Architecture/Security and D02 must explicitly decide whether Business identity alone is the row boundary or whether composite hierarchy consistency must be enforced by relational constraints, policy joins, or validated write contracts.

The shared `ai_group_schema_migrations` ledger is also RLS-enabled, but is platform migration metadata, not a tenant row set. Its intended reader/writer roles must be separately specified.

### 2.4 Repository query behavior

The PostgreSQL repositories commonly include explicit `business_id` predicates in scoped get/list operations and persist Group/Business identifiers on writes. Some repository methods are intentionally unscoped/internal (for example, lookup by primary key); application authorization and trusted call paths remain necessary. Repository predicates are not database-enforced RLS.

### 2.5 Existing RLS migration and characterization

- `src/tia/postgres_migrations.py` enables RLS on the 13 business tables and the migration ledger. The reviewed repository contains no `CREATE POLICY` or `FORCE ROW LEVEL SECURITY` declaration.
- `tests/test_tia_postgres_migrations.py` now verifies the PostgreSQL default-deny baseline with a temporary NOLOGIN non-owner role granted schema USAGE and table SELECT/INSERT/UPDATE/DELETE. With no row policy, SELECT returns zero rows, UPDATE/DELETE affect zero rows, INSERT is rejected, and the table owner still sees its row.
- Exact-head PR #1869 PostgreSQL Persistence Conformance run `50831085802`, Enterprise Acceptance `50831085804`, DB2-L Census `50831085797`, and Activity Ledger runs `50831085754` / `50831077903` succeeded. PR #1869 merged as `7c1180d0468cc2279bc87386cdf265ed8048f175`; checkpoint PR #1870 merged as `a25f31cef0409e8286347268689da534a5f04143`.

This proves PostgreSQL behavior in disposable CI only. It does not reveal the role, grants, policies or connection settings used by any deployed environment.

## 3. Principal runtime-role models

### Model A — Trusted owner/service role; application-enforced scope

- Runtime uses a tightly controlled service role that owns the TIA tables or has `BYPASSRLS`.
- Foundation trusted-context authorization and TIA Business-scoped repository methods remain the primary row-access controls.
- RLS default-deny continues to protect roles that are not the trusted service role (for example, a restricted Data API role).
- Migration and application role may be the same or separate; this must be explicitly documented.

**Benefits:** Minimal runtime changes; compatible with current caller-managed composition and query behavior.

**Risks/limits:** RLS does not provide row isolation against the owner/BYPASSRLS runtime role. A missed or incorrectly scoped repository query is not stopped by the database. This is an application-trust model, not database-enforced tenant isolation.

### Model B — Non-owner least-privilege application role; transaction-local tenant context

- A separate migration/table-owner role prepares schema; the application role is non-owner and lacks `BYPASSRLS`.
- After Foundation authorizes the exact Business Scope, the request transaction establishes a transaction-local Business context; RLS policies use that context for all TIA business tables.
- Missing/empty context fails closed. Context is reset automatically at transaction end and cannot leak across pooled connection reuse.
- The application role receives only required schema/table privileges; the migration ledger is not granted to ordinary runtime requests.

**Benefits:** Database enforces a second Business-row boundary even when a repository query omits its explicit Business predicate.

**Risks/limits:** Every read/write path must run inside a correctly owned transaction after authorization. The context-setting operation and all repository calls must share the same transaction/connection. A custom session variable set by the trusted application role is defense-in-depth against query mistakes, not protection against compromise of the application credential itself; the role can generally set its own custom variable. Hierarchy consistency (Group/Company/Business) still needs a deliberate relational contract because Company is absent from most table schemas.

### Not selected here

Neither model is approved. A hybrid or more constrained design may be proposed by Architecture/Security, but it must state its trust assumptions and prove behavior with exact roles and connection lifecycle.

## 4. Required Architecture/Security decisions

Before implementation, record explicit answers for:

1. **Runtime identity:** exact PostgreSQL role(s), role ownership, superuser/BYPASSRLS flags, login status and credential custody for API, worker, migration, Data API and operations.
2. **Trust model:** Model A, Model B or another explicit model; whether database-enforced Business isolation is a requirement or whether application authorization is the accepted boundary.
3. **Tenant identity:** authoritative source for Group/Company/Business identifiers; whether Business ID is globally unique and sufficient as the RLS row discriminator.
4. **Hierarchy integrity:** treatment of tables without relational company_id; whether Group/Company consistency is enforced by constraints, policies, trusted write validation or another accepted mechanism.
5. **Transaction lifecycle:** per-request UoW owner, authorization-before-context ordering, context setting, commit/rollback, nested service calls, streaming responses, background workers, connection pooling and cleanup on error.
6. **Policy matrix:** per-table SELECT/INSERT/UPDATE/DELETE rules, default-deny behavior, migration ledger access, maintenance and administrative exceptions.
7. **Owner semantics:** whether `FORCE ROW LEVEL SECURITY` is needed, and how migrations, table owners, backup/restore and break-glass operations behave.
8. **Evidence:** positive same-Business tests, negative cross-Business tests, wrong Group/Company hierarchy tests, missing-context tests, context-reset/reuse tests, and tests under the exact non-owner runtime role.
9. **Operational controls:** grant/revoke lifecycle, role rotation, monitoring, incident response, policy migration rollback and release authority.

## 5. Recommended validation sequence after decision

1. Freeze the accepted role/policy contract and table-by-table matrix.
2. Implement only the disposable-PostgreSQL test fixture for the selected role model.
3. Prove missing-context default deny and same-Business allow behavior.
4. Prove cross-Business denial and wrong Group/Company hierarchy handling.
5. Prove context cannot survive commit, rollback, exception or pooled connection reuse.
6. Exercise the complete TIA HTTP composition and Foundation authorization path under the exact non-owner role.
7. Only after all gates pass, request separate approval for production role/grant/policy migration and deployment.

## 6. Non-authorization and current status

- No production DB or deployed role was inspected.
- No credentials, live tenant data, role membership, grants or policies were accessed or changed.
- No `CREATE POLICY`, `FORCE ROW LEVEL SECURITY`, role, grant, GUC, connection-pool or runtime change is approved.
- The default-deny CI test is **TESTED**; application role selection and tenant isolation are **NOT ACCEPTED**.
- Full PostgreSQL Agent Runtime remains **NON_ACTIVATABLE**. Issue #1358, W1/Foundation, EC-08 typed audit, DB2-L reachability and production release gates remain open.


## 7. Current-main revalidation — 2 January 2027

The 21 December 2026 table inventory above is historical and must not be treated as a complete current-main inventory. Revalidation against current `main` found the following:

### 7.1 RLS-enabled relations

The current `TIA_BUSINESS_SECURITY_POSTGRES_MIGRATIONS` enables RLS on **24 TIA data relations**, plus the internal `ai_group_schema_migrations` ledger. The 24 TIA relations are:

- Core/business records (17): `tia_trade_requests`, `tia_counterparties`, `tia_discovery_candidates`, `tia_research_run_coverage`, `tia_source_evidence`, `tia_claim_assessments`, `tia_supplier_offers`, `tia_rfq_drafts`, `tia_commercial_analyses`, `tia_offer_risk_reviews`, `tia_reports`, `tia_operational_assessments`, `tia_d03_research_project_links`, `tia_verification_checks`, `tia_intake_signals`, `tia_intake_signal_transitions`, `tia_intake_payload_field_mappings`.
- Evidence/revision relations (7): `tia_offer_fact_evidence_links`, `tia_analysis_input_evidence_links`, `tia_d03_receipt_bindings`, `tia_intake_payload_mapping_sets`, `tia_intake_payload_mapping_set_fields`, `tia_intake_payload_mapping_audit_outbox`, `tia_research_run_attempt_events`.

The current migration statements contain `ENABLE ROW LEVEL SECURITY` for these relations. They do **not** contain `CREATE POLICY` or `FORCE ROW LEVEL SECURITY`. Therefore, for a role subject to RLS and not owning/bypassing the tables, the current no-policy behavior is default deny. This is not evidence that the actual TIA HTTP/worker runtime uses such a role.

### 7.2 Test coverage boundary — updated after PR #2339

- **PR #2339** merged to `main` as `dd1ff70bd7068b3c304b22df292632d0645f5a3a`.
- `test_rls_default_denies_non_owner_role_without_policy` now behaviorally probes **all 24 current TIA data relations** using a temporary NOLOGIN non-owner role with ordinary table privileges.
- The expanded probes include Research Run Coverage, Research Run Attempt Events, and all three immutable intake mapping revision/outbox relations. The fixtures satisfy required FK and immutable-record contracts so the denial is attributable to RLS rather than a missing parent or malformed row.
- For each relation, the test verifies the non-owner sees zero owner-seeded rows, UPDATE/DELETE affect zero rows, and INSERT is rejected. The table owner retains visibility of exactly the owner-seeded row.
- The test also verifies the 24 relations have RLS enabled and zero row policies. The internal `ai_group_schema_migrations` ledger is catalog-verified but is not part of the 24-table tenant-row behavioral probe.

This is still a **default-deny characterization**, not positive tenant-policy acceptance and not evidence that the TIA HTTP/worker runtime uses the temporary non-owner role. PR #2329's cross-Business tests continue to prove repository predicates using PostgreSQL test-owner connections, not RLS isolation.

### 7.3 Research Run Coverage and attempt history

Both `tia_research_run_coverage` and `tia_research_run_attempt_events` have relational `group_id`, nullable `company_id` and non-null `business_id` columns. Both are RLS-enabled under the current migration plan, and neither has a row policy. The coverage repository's exact Business predicates and the attempt-history repository's exact Business predicates remain application/repository controls when exercised by an owner/bypass role.

The new single-flight index on attempt events is a uniqueness/concurrency constraint; it is not a tenant-isolation policy and must not be described as one.

### 7.4 Current decision state unchanged

This revalidation changes only the evidence inventory. It does not select Model A or Model B, establish a trusted tenant context, choose the production role, create grants or policies, add `FORCE ROW LEVEL SECURITY`, or authorize a runtime/deployment change. The existing decision questions in §4 remain open.

The next safe engineering step is a separately reviewed current-main crosswalk of relational scope columns, parent-FK scope inheritance and repository operations for all 24 relations. Positive same-Business access must remain unimplemented until the Owner/Architecture-Security trust model is selected. No production role, credential or policy change is authorized by this addendum.


### 7.5 Current-main relational scope matrix — PR #2341

- **PR #2341** merged to `main` as `57149b07889e3aaa4979fd97374dfb7b404cf492`.
- The disposable PostgreSQL schema contract now asserts scope-column presence/nullability and the relevant foreign-key edges for all 24 RLS-enabled TIA data relations.
- **22/24** relations carry a direct, non-null `business_id`. The two exceptions are `tia_intake_payload_mapping_set_fields` and `tia_intake_payload_mapping_audit_outbox`; both carry only `mapping_set_id`, with a foreign key to `tia_intake_payload_mapping_sets`. Their Business scope must be inherited through that parent relation if a future policy uses a relational join.
- **20/24** relations carry a direct, non-null `group_id`.
- **8/24** relations carry `company_id`: seven nullable and one required. The required Company relation is `tia_d03_research_project_links`; the nullable Company relations are `tia_trade_requests`, `tia_counterparties`, `tia_research_run_coverage`, `tia_research_run_attempt_events`, `tia_intake_signals`, `tia_d03_receipt_bindings` and `tia_intake_payload_mapping_sets`.
- `tia_intake_signal_transitions` and `tia_intake_payload_field_mappings` carry direct `business_id` but no `group_id/company_id`; both have a `signal_id` foreign key to `tia_intake_signals`.
- The remaining 20 relations carry direct `group_id`; the two mapping child/outbox relations above are the only RLS-enabled relations without direct Group or Business columns.

This is a schema/FK contract, not a complete repository-operation authorization audit. It does not prove that every read, update, delete, join or background-worker query binds the correct Business. It also does not prove Group/Company/Business hierarchy consistency for all rows, especially where Company is nullable or absent. Repository-method and write-contract review remains required before a positive RLS policy matrix can be safely designed.


### 7.6 Bounded repository-operation review — 2 January 2027

The following critical paths were traced against current-main repository and application code. This is a bounded review, not a claim that all 24 relations and every method have been audited.

| Path | Observed application/repository control | RLS design implication |
|---|---|---|
| Intake signal detail | `get_scope_for_signal` reads scope metadata by opaque signal ID only. `AuthenticatedIntakeTaskHost.enqueue` performs exact Foundation `check_scope_access_as` on that scope before calling Business-filtered `load_signal`. | Preserve the metadata-only pre-auth step; never return signal details before exact Foundation authorization. A future policy must scope detail reads, not block the minimal scope-resolution path needed to authorize. |
| Intake mapping revision | `create_revision` locks the parent signal and TradeRequest, compares exact Group/Company/Business scope and versions, then writes the mapping set, child fields and outbox in one transaction. Verified reads compare mapping-set, signal and request scopes/versions and require DELIVERED audit state. | Mapping child/outbox tables have only `mapping_set_id`; future policy must inherit scope through the parent mapping set. Parent/child FK and Business consistency remain important. |
| Intake transitions and legacy field mappings | Both have direct `business_id` and `signal_id` FK. Host loads the signal only after Foundation scope authorization; mapping-set path also verifies exact signal/request scope. | Current app path is scoped, but simple single-column FK does not enforce that child `business_id` equals parent signal `business_id`. A future policy/write invariant must check parent scope, not merely the child column. |
| Offer/analysis evidence links | TIA application validates each link against the exact Offer and Evidence scope before repository `add`; list operations are Business-filtered. | Repository inserts themselves are append-only and do not independently resolve both parents. Future policy must not assume the row's `business_id` alone proves that the referenced Offer/Evidence belong to the same Business. |
| TIA-to-D03 project links | Application validates the TradeRequest against the authoritative Foundation Business and the active immutable D03 project version before create. Repository reads bind exact Group/Company/Business scope. | The creation path is application-validated; do not infer that the table's scope columns alone prove current parent/project authorization. |
| D03 receipt bindings | Preparation checks Offer, TradeRequest and Evidence exact scope, obtains the binding through the trusted D03 reader, and rechecks the immutable project-link/request snapshot before append. Owner history revalidates request, counterparty, evidence and link scope. | Append repository is not a standalone authorization boundary. Future policies and role design must preserve exact lineage checks. |
| Research Run Coverage/attempt history | TIA authorizes the Business and derives exact Scope from the persisted TradeRequest; repositories filter history by Business. Attempt events have a single-flight uniqueness index. | The index is concurrency-only. Neither it nor Business predicates proves Group/Company hierarchy or database RLS. |

#### 7.6.1 Remaining schema-level integrity questions

1. `tia_intake_signal_transitions` and `tia_intake_payload_field_mappings` have direct Business scope plus a simple `signal_id` FK; the database does not currently declare a composite FK that enforces child Business equals parent signal Business.
2. `tia_intake_payload_mapping_sets` has direct Group/Company/Business columns and parent references to signal/request; application code checks exact parent scope/version, but current schema FK declarations do not encode the complete scope tuple.
3. Offer/analysis evidence link rows retain their own Business scope and reference IDs; application validators enforce exact Offer/Evidence scope before insert, but the repository/table does not have composite parent-scope FKs.
4. D03 receipt binding and project-link rows similarly depend on application-level lineage/scope checks; no positive RLS policy currently adds a second database enforcement layer.

These are not automatic instructions to add composite constraints. Some parent relations have nullable Company scope, and adding constraints may require an approved NULL semantics and migration/backfill decision. The safe next step is to finish the method-by-method repository audit, prove existing write-path validators with targeted tests, and prepare a policy/constraint proposal for the selected Owner trust model. Do not add `SET app.business_id`, positive RLS policies, composite constraints, role grants or runtime credentials as part of this evidence-only review.


### 7.7 Intake parent-scope negative acceptance — PRs #2344 and #2346

- **PR #2344** merged to `main` as `cdda9086b59e0f89c0fbda3bcbe3ac9a75ccf537`.
- Authenticated Intake mapping creation is explicitly tested against a TradeRequest with the same Business ID but a different Group, and against a TradeRequest with the same Business ID but a different Company. Both are rejected before the mapping repository is called.
- A D03 evidence record with a different Company under the same Business is also rejected before persistence.
- This proves the TIA application boundary compares the full `Scope(group_id, company_id, business_id)`, not merely `business_id`, for these mapping-write paths. It does not create a database composite FK or a positive RLS policy.

- **PR #2346** merged to `main` as `648b2e8d3a1ffb9a67466711b233173926bfbb7f`.
- A disposable PostgreSQL test seeds real TradeRequest and Intake Signal parents under one scope, then calls `PostgreSQLIntakePayloadMappingRepository.create_revision` with the same Business but a different Group and, separately, a different Company. The repository's `FOR UPDATE` parent reads reject both mismatches before any mapping-set, field or audit-outbox row is written.
- This proves the repository's locked parent comparison checks exact Group/Company/Business plus parent versions in the real PostgreSQL path. It remains an application/repository validation; no composite FK or RLS policy was added.


### 7.8 Cross-Business evidence-link negative acceptance — PRs #2348 and #2349

- **PR #2348** merged to `main` as `afd9228c25681ba2392c2fadb7c687960bb3eb9d`.
- A real PostgreSQL test seeds Evidence under a different Business while retaining the same Group and Company. TIA then attempts to link that Evidence to an Offer in the authorized Business. The Business-scoped Evidence read rejects the link before the append-only Offer/Evidence repository is called.
- **PR #2349** merged to `main` as `8f5672fd55ea856334e55cc7cd2771d24a85d000`.
- The same real PostgreSQL fixture is used to attempt an Analysis/Evidence link across Businesses. The TIA application rejects it through the Business-scoped Evidence read before the append-only Analysis/Evidence repository is called.
- These tests establish a current application-level Business boundary for both evidence-link write paths. They do not establish Group/Company hierarchy enforcement at the database layer or a positive RLS policy. They also do not prove the repositories independently validate both parent records; the application performs the Business-scoped parent reads before append.

The remaining exact-scope review should cover same-Business/different-Group and same-Business/different-Company D03 receipt/project-link paths, and should verify Research Run Coverage/attempt scope is derived from an authorized persisted TradeRequest. No positive RLS policy or runtime-role change is implied.


### 7.9 D03 receipt scope and authoritative TradeRequest read acceptance — PRs #2351 and #2352

- **PR #2351** merged to `main` as ``f177ba36c8b706d0b503fec62867b2c620948836``. D03 receipt-binding read-service tests reject TIA Evidence and D03 evidence pages that retain the same Business ID but differ in Group or Company. The D03 byte-read verification port is not invoked for a wrong-scope page.
- **PR #2352** merged to `main` as `5d3987d0b365c893b3e9742d3aea6dd9e250ee05`. A shared TIA application helper reads the authoritative Foundation Business record and compares its Group/Company/Business tuple with the persisted TradeRequest before protected request reads and the covered Research Desk planning, discovery, D03 project-link, retry, coverage persistence and history paths proceed.
- The helper fails closed with a typed integration error when the Foundation Business read port or authoritative Business record is unavailable. Research Run Coverage and attempt-history operations therefore cannot rely only on the caller-supplied Business ID or a Business-filtered history query.
- The contract test fixtures now implement the real Foundation repository `get_business` read contract; this is a test-double correction, not a production repository API addition.
- These are application/read-service exact-scope checks. They do not add positive RLS policies, `FORCE ROW LEVEL SECURITY`, composite foreign keys, tenant GUC context, runtime roles or grants.
- The current helper has deliberately not yet replaced every direct `trade_requests.get_for_business` call. Remaining direct lookups include Intake mapping/transition/replay, claim/evidence paths, RFQ creation, D03 receipt preparation/snapshot checks, source-stated analysis inputs and offer analysis. Continue the method-by-method audit before claiming complete coverage.


### 7.10 D03 analysis, request transition, evidence and RFQ exact-scope enforcement — PRs #2354 and #2355

- **PR #2354** merged to `main` as `00058948cc51cb23a1f07a02a26f459ccc0c229d`. D03 receipt preparation, immutable project-link/request snapshot rechecks, source-stated analysis provenance re-reads and the atomic commercial/operational assessment request read now use the authoritative Foundation Business full-scope validator.
- **PR #2355** merged to `main` as `88f89139184bde1a9a52fe65597750fc978c7278`. TradeRequest lifecycle transitions, TradeRequest-backed claim assessments/evidence additions and RFQ creation now use the same authoritative full-scope check.
- TradeRequest creation now canonicalizes an omitted Company ID from the authoritative Foundation Business before authorization, idempotency fingerprinting and persistence. A caller-supplied non-matching Group, Company or Business is rejected. This preserves progressive request intake without storing an incomplete tenant scope.
- The remaining direct TradeRequest reads in `create_intake_payload_mapping_set_as` and `_reconcile_tia_request_create_replay` retain explicit exact-scope comparisons. The mapping path validates both unlocked and locked request/signal parents against the authorized Foundation scope and versions before immutable append; replay reconciliation compares the exact stored scope, actor and request fingerprint.
- Current application-level TradeRequest read/write paths have therefore been reviewed for exact scope, but this is not proof of complete authorization coverage for every repository method, background worker, reporting join or database role. Continue the separate 24-relation method audit.
- All exact-head checks for #2354 and #2355 passed, including contract tests, PostgreSQL conformance, enterprise batch, census, operational acceptance and append-event.
- No RLS policies, `FORCE ROW LEVEL SECURITY`, composite FKs, tenant GUC, runtime roles/grants, credentials, provider activation or production deployment were added.


### 7.11 Current-main repository scope inventory for the 24 RLS-enabled TIA relations

This is a bounded source inspection of the current PostgreSQL repository adapters and their public methods. It records what each adapter filters or locks itself, and where application/worker validation remains part of the trust boundary. It is not a claim that every call site, background job or reporting join has completed security review.

| # | Relation | Repository surface / observed read behavior | Write and parent-scope boundary |
|---:|---|---|---|
| 1 | `tia_trade_requests` | `get_for_business`, `get_for_business_for_update`, and `list_for_business` filter by Business; `get` is an unscoped repository primitive. | Create/save are caller-UoW operations. TIA now validates the complete stored Scope against Foundation on protected detail paths and canonicalizes omitted Company only from Foundation at creation. |
| 2 | `tia_counterparties` | `get` and `list_for_business` filter by Business. | `create` inserts the supplied record; exact Foundation authorization and parent identity are application responsibilities. |
| 3 | `tia_discovery_candidates` | `get_for_request`, `set_status`, and `list_for_request` filter by request and Business. | `add` inserts a candidate. TIA discovery composition is responsible for deriving its request scope and preserving evidence/identity status. |
| 4 | `tia_research_run_coverage` | `get_for_business`, `list_for_business`, and idempotency lookup filter by Business/request. | `add` is append/idempotency oriented. TIA derives the persisted record Scope from an authorized TradeRequest and reconciles exact retry identities before finalization. |
| 5 | `tia_source_evidence` | `get_evidence` and subject listing filter by Business (and subject identity). | `add_evidence` inserts the record. TIA checks exact subject, request/counterparty and evidence scope before trusted writes. |
| 6 | `tia_claim_assessments` | Assessment reads/listing filter by Business, subject and claim. | `add_assessment` inserts; TIA checks the exact subject Scope and every evidence reference before append. |
| 7 | `tia_supplier_offers` | `get_for_business` and `list_for_request` filter by Business; update reloads the current row by Business and uses version matching. | Create is an insert; TIA Offer intake validates request/counterparty and exact scope before it reaches the repository. |
| 8 | `tia_rfq_drafts` | `get_for_business`, request listing and Business listing filter by Business. Save reloads the current RFQ by Business and updates with version matching. | Create is an insert; TIA now checks the persisted TradeRequest against Foundation and validates the counterparty before create. |
| 9 | `tia_commercial_analyses` | `get_for_business` and `list_for_request` filter by Business/request. | `add` inserts; TIA checks analyzed Offer/request Scope, exact evidence links and D03 receipt lineage before committing. |
| 10 | `tia_offer_risk_reviews` | `list_for_offer` filters by Offer and Business. | `add` inserts; the risk-review application validates Offer and evidence scope. |
| 11 | `tia_reports` | `get_for_business` and `list_for_request` filter by Business/request. | `add` inserts; reporting service performs source/parent lineage validation. The repository is not a standalone authorization boundary. |
| 12 | `tia_operational_assessments` | Latest/list reads filter by request and Business. | `add` inserts; TIA atomic commercial/operational flow now validates the authoritative request Scope before persisting the assessment. |
| 13 | `tia_d03_research_project_links` | Request/project reads bind exact Group, Company and Business, plus request/project version. | Create is a caller-UoW operation; TIA validates the authorized persisted request and D03 active immutable project reference. |
| 14 | `tia_verification_checks` | Listing filters by counterparty and Business. | `add` inserts; TIA verification service validates counterparty, evidence and criterion relationships. |
| 15 | `tia_intake_signals` | Business-scoped get and locked get exist; `get_scope_for_signal` is a metadata/scope-resolution primitive. | Create inserts a scoped signal; TIA resolves the Foundation scope before protected Intake operations. |
| 16 | `tia_intake_signal_transitions` | Transition history filters by signal and Business. | Transition append/update path checks signal ID, Business and expected version; it remains an application-mediated state transition. |
| 17 | `tia_intake_payload_field_mappings` | Legacy field-mapping reads use Business/signal/request identity. | Legacy writes are separate from immutable mapping-set revisions; do not treat a Business predicate as proof of exact parent lineage. |
| 18 | `tia_offer_fact_evidence_links` | List reads filter by Offer, Business and Offer version. | Append inserts the link; TIA validates the exact Offer and Evidence parent records before write. |
| 19 | `tia_analysis_input_evidence_links` | List reads filter by Offer, Business and Offer version. | Append inserts the link; TIA validates the exact Analysis input, Offer and Evidence references before write. |
| 20 | `tia_d03_receipt_bindings` | Reads filter by TIA Evidence and Business or list by Business. | Append inserts the immutable binding; TIA/D03 read service validates the full Scope, request snapshot, active project link/version and receipt lineage before write. |
| 21 | `tia_intake_payload_mapping_sets` | Verified-set loading joins the mapping set to its audit outbox, Intake Signal and TradeRequest; the selected mapping set is Business-scoped. | Revision creation locks the parent Signal and TradeRequest and compares exact Group/Company/Business plus versions before inserting. |
| 22 | `tia_intake_payload_mapping_set_fields` | Fields are loaded by mapping-set ID after the parent mapping set has been selected and verified. | Child rows inherit scope through the mapping-set parent; they have no direct tenant discriminator. |
| 23 | `tia_intake_payload_mapping_audit_outbox` | Relay worker lists pending/unknown/quarantined records by lifecycle state, not by caller Business. This is a system-worker surface, not a user-facing tenant list. | The outbox carries a typed scope-bound event envelope; relay reconciliation/acknowledgement is an internal cross-Business worker operation and must remain separately authorized/audited. |
| 24 | `tia_research_run_attempt_events` | Append-only history reads filter by run/request and Business; a trigger prevents mutation. | Append stores Group/Company/Business and request/run lineage. TIA validates the authorized persisted request before appending and before exposing history. |

#### 7.11.1 Cross-cutting repository findings

1. Most business adapters are caller-connection/caller-UoW components. A Business predicate on an adapter method is useful defense in depth, but does not independently prove the caller's authorization or the referenced parent's Group/Company.
2. Several `add/create` methods intentionally accept already-validated domain records and perform inserts rather than re-authorizing the caller. The application service must validate the full scope and parent lineage before invoking them.
3. The D03 project-link repository is stronger at read time: its selectors include Group, Company and Business. Other adapters predominantly filter by Business because the current relational schemas do not consistently carry the full scope tuple on every relation.
4. Intake mapping revision creation is a stronger write path: it locks both parents and compares exact Group/Company/Business plus versions before append. Its child-field table inherits scope through the mapping-set ID.
5. The Intake mapping audit relay's unscoped lifecycle-state scan is an intentional internal worker pattern, not evidence of an unscoped user API. It needs a separately reviewed worker identity, Foundation envelope validation and durable acknowledgement semantics.
6. Research Run Coverage and Attempt Events store full scope metadata, but repository reads filter by Business. The application-level authoritative TradeRequest check is therefore essential for Group/Company integrity.
7. None of these observations changes the current RLS fact: ENABLE ROW LEVEL SECURITY exists without positive policies or FORCE RLS. No runtime role or deployment role is inferred from repository tests.

The next audit increment should inspect every application and worker call site for these repository methods, then validate the effective actor, full-scope source, parent joins, UoW and audit behavior. Do not add policies, composite constraints, role grants or tenant GUC context until the Owner trust-model decision is made.


### 7.12 Protected entity reads and verification/RFQ/risk call-site hardening — PRs #2358 and #2359

- **PR #2358** merged as `67c850dec48c22b1b42e9128701bc01c9cc15128`. The TIA application now centralizes authoritative Foundation Business scope resolution and exact Scope assertions for protected entity reads. Business request lists and request offer lists suppress rows whose full Group/Company/Business scope does not match Foundation/the exact persisted request. Counterparty, RFQ and commercial-analysis detail reads reject same-Business rows with a different Group or Company. Operational assessment and report generation first resolve the exact persisted TradeRequest.
- **PR #2359** merged as `c39c8e236824b95ae8d166c0d38676907ca20358`. Website inspection and verification require the counterparty's full Scope to match Foundation; verification history is filtered to that exact counterparty scope. RFQ creation validates the counterparty, detail read and approval submission validate the exact parent TradeRequest, and risk review validates both Offer and parent request scope.
- These changes close application-facade gaps found during the 24-relation call-site audit. They do not establish that every internal service can be safely invoked without its TIA facade, nor do they replace repository-level Business predicates.
- Remaining direct TradeRequest repository lookups in the TIA facade are limited to the Intake mapping path (which compares exact Foundation/Signal/Request scope and locked versions before immutable append) and idempotent create replay (which compares exact stored scope, actor and request fingerprint). Continue reviewing internal service, reporting, join and worker call sites separately.
- All exact-head checks passed for both PRs, including PostgreSQL conformance, contract tests, enterprise batch, operational acceptance, census and append-event.
- No positive RLS policy, `FORCE ROW LEVEL SECURITY`, composite FK, tenant GUC, runtime role/grant, credential or production deployment was introduced.


### 7.13 Internal service and worker boundary review — PRs #2361 and #2362

- **PR #2361** merged as `f47d869318a9d58bd628b4e5098044b1a0d5962c`. `OfferIntakeService.receive` now compares the returned Counterparty profile's full Group/Company/Business Scope with the incoming Offer before persistence. Previously it read the Counterparty by Business but did not compare the returned profile Scope.
- **PR #2362** merged as `b1e71b0eae075811e915f75c3dc7db3aaa7e0575`. `TIAReportService.generate` now rejects VerificationCheck and RiskReview records whose full Scope differs from the report's TradeRequest Scope. Previously the report explicitly checked request, candidates, counterparties, offers, analyses, RFQs, operational assessments, evidence and D03 bindings, but did not perform the same check on the verification/risk-review collections.
- Current service-level observations:
  - Offer Intake validates exact request/Offer scope and source-evidence ownership; it now also validates exact Counterparty scope.
  - Risk Review validates Offer/evidence scope and criterion ownership. Foundation authorization and parent request Scope are enforced by the TIA application facade before service invocation.
  - Counterparty Verification validates Group/Business, counterparty identity, claim key, evidence consistency and polarity; the facade supplies the exact Foundation-validated Counterparty Scope.
  - Reporting anchors aggregation to the request Scope and checks candidates, counterparties, offers, analyses, RFQs, operational assessments, D03 receipt bindings, verification records, risk reviews and evidence.
  - Operational Assessment validates request and linked-analysis Scope; TIA facade resolves the exact persisted request against Foundation first.
  - Discovery ingestion validates the task Scope against the request Group/Company/Business (Company when present); new TradeRequests now receive Company from Foundation at creation.
  - D03 receipt-binding read service compares exact Scope across TIA evidence, active project, project evidence, source policy and receipt snapshots.
- Intake mapping audit relay remains a distinct internal worker boundary. It performs state-based outbox scans, verifies source projection digest/schema/scope shape, requires exact approved D05 disposition, and uses typed Foundation append plus exact primary read-back. It is **not wired into `tia.postgres_runtime.py`**, has no deployed scheduler/worker composition in the inspected runtime, and no production activation is established. Its caller-scheduled contract and separate Foundation connection are not proof of an authorized production worker identity.
- The service review is bounded to the inspected classes and their current TIA facade callers. Continue checking alternate direct invocation, reporting joins and worker entrypoints. No RLS policy, FORCE RLS, composite constraint, runtime role/grant or deployment decision follows from this review.


### 7.14 Offer evidence mapping history and report aggregation follow-through — PR #2364

- **PR #2364** merged as `ccbfd96a41c01210886b6ebf691b1dfe69be7a04`. `list_offer_evidence_mappings_as` now validates every returned OfferFactEvidenceLink and AnalysisInputEvidenceLink against the exact authoritative Offer Scope before exposing mapping history. The repository filters by Business/Offer/version; the application now additionally checks Group and Company.
- Negative PostgreSQL/application tests now cover same-Business/different-Group or Company records at TradeRequest, Counterparty, D03 receipt, report Verification/Risk and Offer evidence mapping boundaries.
- PRs #2361 and #2362 also merged: Offer Intake verifies exact Counterparty Scope; report aggregation verifies VerificationCheck and RiskReview Scope. Their service-level boundaries are recorded in §7.13.
- This closes the inspected Offer mapping read gap. It does not prove that every alternate internal caller, direct repository consumer, background worker or reporting join has been exhaustively tested. The 24-relation call-site audit remains open.
- The Intake audit relay remains uncomposed in the PostgreSQL TIA runtime and has no production scheduler/worker identity. No change to RLS policies, FORCE RLS, constraints, roles, grants, tenant GUC, provider activation or deployment.


### 7.15 Accepted DiscoveryCandidate replay scope check — PR #2366

- **PR #2366** merged as `39117ba4205e20697f087013a9c9b9eb41ff5b41`. When an already-accepted DiscoveryCandidate is replayed, TIA now reloads the promoted Counterparty and validates its complete Group/Company/Business Scope against both authoritative Foundation and the exact candidate/TradeRequest Scope before returning it.
- The first test run failed only because the negative test expected the later candidate-specific error rather than the earlier authoritative Foundation scope error; the assertion was corrected, and all exact-head checks passed on the final head.
- This closes the accepted-promotion replay read path. The 24-relation internal call-site and worker audit remains open; the Intake audit relay remains uncomposed and gated by D05/W1 worker authorization.


### 7.16 Report aggregation join coverage and bounded internal caller census — PR #2368

- **PR #2368** merged as `2fc218565b01eedfc27dadab59ce5fe4ba1f3185`. Added negative report-aggregation tests where a record retains the same Business ID but carries a mismatched Group or Company Scope. Covered DiscoveryCandidate, Counterparty, Offer, RFQ, CommercialAnalysis, source Evidence, OperationalAssessment and D03 receipt binding; the existing tests already cover VerificationCheck and RiskReview. This gives explicit negative coverage for all ten report input families currently joined by `TIAReportService.generate`.
- The report service's source reads are all Business-filtered at repository level, then the service checks full `Scope` equality against the request for candidates, counterparties, offers, analyses, RFQs, operational assessments, verification checks, risk reviews, evidence and referenced D03 bindings. The TIA facade additionally resolves the persisted TradeRequest against authoritative Foundation before report generation.
- Bounded source search found the TIA domain services constructed in `src/tia/postgres_runtime.py` and tests; protected calls to OfferIntake, verification, risk review, operational assessment and report generation occur through `TIAApplication` methods. No additional non-test direct invocation of those service methods was found in the inspected source search. This is not proof of external deployment wiring or of every dynamically loaded caller.
- `build_postgres_tia_composition` remains a reusable composition helper; the bounded repository search has not established a non-test production factory caller. The `TIAApplication` facade boundary is therefore present in source, but production API reachability remains UNKNOWN / NOT ESTABLISHED.
- The Intake mapping audit relay has no source construction outside its tests and no configured relay worker factory/scheduler in the TIA runtime. `TIAAgentTaskWorker` is a separate task-execution worker and is not the Intake audit relay. No production worker identity, authorization binding or delivery activation is inferred.
- No RLS policy, FORCE RLS, composite FK, tenant GUC, runtime role/grant, schema migration application, credential, provider activation or deployment change was made. The 24-relation call-site matrix remains bounded/open for alternate/dynamic callers, write/delete/replay completeness and operational worker evidence.


### 7.17 Research Run history exact request and audit ordering — PR #2370

- **PR #2370** merged as `e64e6346d3b6bde42a2ce3dc128a523ed7610dd0`. `list_research_run_coverage_as` now verifies each returned row's full Group/Company/Business Scope and exact `request_id` against the authorized persisted TradeRequest. `list_research_run_attempt_events_as` verifies full Scope and request identity.
- Both history methods now perform those integrity checks inside the same Foundation read transaction and only append the successful `tia.request.read` audit after validation. Previously the success audit was appended before the post-read integrity check, which could produce a completed-read audit even when the response was rejected.
- Negative application tests cover same-Business/different-Group Coverage rows, same-Business/different-Company Attempt Events, and Coverage payload request-identity drift. All exact-head checks passed: Enterprise Batch, PostgreSQL Conformance, both Census, Contract Tests, Operational Acceptance and both Append Event runs.
- This closes the inspected Research Run history read/audit ordering gap. It does not establish complete production API reachability, database tenant policy, or deployed worker identity. The 24-relation operation matrix remains open for the remaining repository writes/transitions, legacy mapping reads, worker/outbox lifecycle and dynamic callers.


### 7.18 Relation write/transition and legacy Intake caller census — 2 January 2027

- **TradeRequest:** the TIA facade creates requests, supports idempotent create replay, lists/reads by authorized Business and performs versioned lifecycle transitions. `PostgreSQLTradeRequestRepository.save` internally reloads by primary key, but it rejects changes to the stored full Scope or creator before its version-checked update. The facade obtains and validates the exact persisted request before transition.
- **DiscoveryCandidate:** ingestion appends candidates; acceptance/rejection reads the exact request/candidate, validates full candidate and promoted Counterparty Scope, then uses the repository's expected-status transition. No candidate delete path was found in the inspected repository/API surface.
- **Offer:** receive is routed through `OfferIntakeService` after the facade authorizes the exact Offer Scope; the service validates the persisted TradeRequest, source Evidence and Counterparty full Scope. `PostgreSQLOfferRepository.save` supports versioned status changes and immutable lineage checks, but no non-test source caller of this save method was found. Do not treat repository capability as an exposed Offer edit workflow.
- **RFQ:** create, exact detail read and approval submission are routed through TIA facade methods. The approval request and RFQ state transition are distinct; no outbound RFQ dispatch is inferred. The versioned repository save is called by the authenticated submission path.
- **Intake Signal:** `PostgreSQLIntakeSignalRepository` exposes `create` and `save_transition`, but bounded source search found no non-test caller for either method and no TIAApplication create/transition facade. Current authenticated Intake task host uses a metadata-only `get_scope_for_signal` pre-auth read, then exact Foundation authorization before loading signal details and the verified mapping set. Therefore the repository's signal lifecycle methods are not evidence of a currently exposed production Intake signal lifecycle.
- **Intake mapping set/children:** `create_intake_payload_mapping_set_as` is the inspected writer. It resolves scope metadata, obtains exact Foundation authorization, locks both signal and TradeRequest, compares full Group/Company/Business Scope and parent versions, then creates the immutable mapping-set revision, child fields and audit outbox in the caller transaction. `load_verified_payload_mapping_set` joins the mapping-set parent, outbox, signal and TradeRequest; compares full parent scopes/versions; verifies delivered Foundation event identity and immutable digest; and only then loads child fields by mapping-set ID. Child-field scope is inherited through that verified parent.
- **Research Run Coverage/Attempt Events:** append-only run/attempt history is written through the TIA facade; immutable database triggers reject UPDATE/DELETE on Attempt Events. History reads validate full Scope and exact request identity before successful-read audit. No generic update/delete API is exposed.
- **Intake audit outbox:** delivery-state transitions are owned by the relay; pending/unknown/quarantined scans are intentionally not caller-Business filtered. This is an internal cross-Business worker surface, not a user-facing list. The relay still lacks an established production factory/scheduler/worker identity and remains uncomposed.
- Bounded repository search did not find a non-test business-facing delete API for the reviewed 24-relation TIA set. This is a source-search result, not a database-wide guarantee. Immutable triggers protect the reviewed mapping-set/field and Research Run Attempt Event records; mutable lifecycle state remains relation-specific.
- These findings refine the operation matrix but do not close it: legacy mapping reads, alternate/dynamic callers, transaction-owner proof, direct repository consumers and worker/outbox identity remain open. No schema, RLS, role, grant, tenant GUC, runtime or deployment change was made.


### 7.19 Report aggregation exact request lineage — PR #2373

- **PR #2373** merged as `4c0e1ae952b36d97746e0e5289527031d9a42046`. `TIAReportService.generate` now validates the exact `request_id` on all request-bound inputs before assembling a report: DiscoveryCandidate, Offer, CommercialAnalysis, OperationalAssessment and RFQ. Referenced D03 receipt bindings must match both the report's full Business Scope and `tia_request_id`.
- This supplements PR #2368's full Group/Company/Business Scope validation and ten report-family negative tests. New negative tests cover same-scope records with a different request identity across all six request-bound report input types. Exact-head Enterprise Batch, PostgreSQL Conformance, both Census, Operational Acceptance and both Append Event checks succeeded.
- Counterparty, VerificationCheck, RiskReview and source Evidence remain linked through exact same-scope Counterparty/Offer/Evidence relationships; they are not all direct TradeRequest records. The report still aggregates Business-level Counterparty verification history for the counterparties linked to this request, which is intentional current behavior and not a claim that those checks were created by this specific request.
- This closes the inspected report request-lineage gap. It does not establish complete production API reachability, RLS tenant policy, worker identity or full dynamic caller coverage.


### 7.20 D03 project-link and Evidence/ClaimAssessment write boundaries — PR #2375

- **PR #2375** merged as `f26aea8d03355f7f8c22a1229f965bef7fd5e597`. `TIAApplication.add_evidence_as` now requires the EvidenceItem's full Group/Company/Business Scope to equal the exact persisted Counterparty or TradeRequest subject before insert. Previously the counterparty lookup was Business-filtered but its returned full Scope was not compared with the evidence Scope. A negative same-Business/different-Group test proves the evidence is rejected and not persisted.
- `assess_claim_as_owner` already verifies the exact Owner context, subject Scope, each evidence item's full Scope, subject identity and claim key before append; the repository additionally verifies that the referenced evidence belongs to the same Business/subject/claim. ClaimAssessment has no update/delete API in the inspected repository.
- D03 project-link creation is Owner-only and idempotent per exact TradeRequest version. The facade verifies authoritative Foundation Business Scope, exact persisted request, shared Foundation/TIA UoW, reads one exact ACTIVE D03 project version, then revalidates the Business and unchanged request version before immutable link creation and audit. The PostgreSQL link repository uses full Group/Company/Business predicates for request/project selectors and conflict recovery.
- VerificationCheck, RiskReview, OperationalAssessment and TIAReport repositories expose append/read projections rather than in-place update/delete methods in the inspected source. Their facade/service paths validate exact Counterparty, Offer, TradeRequest, evidence and report request lineage before append; report aggregation now validates both full Scope and exact request identity.
- Exact-head PR #2375 checks passed: Enterprise Batch, PostgreSQL Conformance, both Census, Contract Tests, Operational Acceptance and both Append Event checks. This closes the inspected EvidenceItem subject-scope write gap; it does not close production API reachability, RLS policy selection, dynamic callers or worker identity.


### 7.21 Legacy Intake mapping and signal-transition relations — 2 January 2027

- `tia_intake_payload_field_mappings` remains in the 24-relation RLS-enabled set, but bounded source search found no current non-test reader/writer of that legacy table outside its migration/initialization references. `PostgreSQLIntakePayloadMappingRepository.save_for_request` explicitly rejects unauthenticated legacy writes; the canonical writer is `create_revision` into immutable mapping-set/field/outbox relations. `load_payload_field_mappings` is only a compatibility projection over `load_verified_payload_mapping_set`, and no non-test source caller of the compatibility method was found. The authenticated task host calls the verified loader after exact Foundation scope authorization.
- `PostgreSQLIntakeSignalRepository.create` and `save_transition` / `list_transitions` are repository methods, but no non-test source caller was found. There is no current TIA API/application facade for Intake Signal create or transition. The active authenticated task path performs only a metadata-only scope lookup before Foundation authorization, then reads signal details and the verified mapping set.
- These relations remain in schema/RLS inventory and must not be mistaken for active production workflows. No legacy table drop, migration, API surface, new permission or Intake lifecycle implementation is introduced by this audit.
