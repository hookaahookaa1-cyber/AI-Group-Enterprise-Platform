# TIA MVP Provider Selection and Execution Baseline

**Date:** 13 December 2026  
**Status:** Delegated TIA MVP engineering decision — Supabase selected as the first managed persistence provider for the TIA MVP; this is not a production deployment, paid-service, or W2 authorization.  
**Authority:** User direction in the TIA project conversation, confirmed 13 December 2026.  
**Architecture basis:** DEC-ARCH-002 provider-agnostic pluggable architecture; existing TIA PostgreSQL persistence work; ADR-003 Cloud Run initial runtime decision.

## 1. Decision

TIA shall progress as an operationally usable, production-like MVP, not as a read-only demonstration or a collection of disconnected prototypes.

**Supabase PostgreSQL is selected as the first managed database provider for the TIA MVP.** Use the existing connected Supabase project:

- Project: `AI-Group-Enterprise-Platform`
- Project ref: `tlgdzpxafariqvpbfnxo`
- Region: `eu-west-1`
- PostgreSQL: `17.12.0.002`
- Current observed state: `ACTIVE_HEALTHY`, no application tables, no application migration history.

The separate `AI-Group-W1-Test` project remains reserved for W1 testing and must not be repurposed as the TIA MVP database.

Supabase is the first provider implementation, not the owner of TIA business rules. TIA shall use the existing provider-neutral PostgreSQL contracts and psycopg adapters. Do not add Supabase SDK imports to TIA domain/application packages. Supabase-specific connection, secret, pooler and operational settings belong only in infrastructure composition/configuration.

## 2. Provider substitution rule

Every external or infrastructure dependency used by TIA MUST be behind a platform-owned, versioned port/adapter contract. Provider selection is configuration/composition, not a business-rule branch.

A replacement provider must pass the same conformance suite and declare:
- provider ID and adapter contract version;
- supported capabilities and explicit unsupported behavior;
- health/readiness and bounded timeout behavior;
- retry/idempotency and UNKNOWN-outcome handling;
- data export/import and migration compatibility where state is held;
- security, privacy, residency, retention and terms review;
- quota, rate-limit, cost and operational limits;
- switching, in-flight work, rollback and reconciliation behavior.

Do not require a second provider for every capability. A capability may have one selected provider and a deterministic unavailable state.

## 3. Initial MVP provider map

| Capability | MVP first implementation | Boundary / restriction |
|---|---|---|
| Canonical TIA business persistence | Supabase PostgreSQL through generic psycopg/PostgreSQL repositories | Platform-owned schema, migrations, transaction/UoW contracts; no Supabase SDK in domain code |
| Human sign-in | Existing Foundation identity boundary remains authoritative initially | Supabase Auth is not automatically an authorization authority; any later Auth adapter must pass issuer, session, revocation and identity conformance |
| Group/Company/Business authorization | Foundation | Exact-scope checks remain mandatory; database RLS is defense in depth, not a replacement for Foundation |
| Evidence binary storage | Provider-neutral EvidenceContentStore; Supabase Storage is the first candidate to validate | No content bytes or credentials in logs; prove object policy, integrity, retention, backup/restore and portability before enabling |
| Discovery/search | Existing DiscoveryAdapter / provider-tool adapter contracts | Temporary adapter may be deterministic/free/read-only; no automatic match or commercial eligibility inference |
| Website inspection | Existing WebsiteInspectionAdapter | SSRF controls, bounded fetch, content-type/size/time limits and evidence provenance remain mandatory |
| LLM/extraction/drafting | Existing versioned ModelAdapter and routed provider registry | Use LOCAL/FREE or deterministic adapters for the initial MVP; paid targets remain disabled pending explicit approval |
| Email/outreach | Existing RFQ draft lifecycle and transport adapter boundary | Draft and review only initially; no live dispatch without separate permission, provider and approval controls |
| Background execution | Existing TIA task/attempt/effect contracts | No production worker claim until Foundation workforce, capability, auth and audit participants share the proven transaction topology |
| Application runtime | ADR-003 Cloud Run remains the initial target | Do not switch to Railway or another host without a superseding architecture decision and workload-identity proof |

## 4. MVP definition of done

The MVP is production-like when the following end-to-end path is demonstrated in a controlled environment:

1. Authenticated user enters through the trusted Foundation identity boundary.
2. Every read/write is authorized against the exact Group/Company/Business scope.
3. A Trade Request is created, versioned and durably persisted in Supabase PostgreSQL.
4. Discovery produces attributable candidates through a replaceable adapter; no unsupported match/verification is promoted.
5. Company, website and evidence checks preserve source references, freshness, limitations and human review.
6. Supplier offers are captured with source identity and immutable/versioned commercial facts.
7. Commercial/landed-cost analysis records assumptions and unknowns; no silent FX, freight, tax, Incoterm or legal assumptions.
8. RFQ and correspondence are drafted and reviewed; no outbound send by default.
9. Reports are generated from stored evidence and decisions, with provenance and explicit limitations.
10. Audit events, correlation, idempotency, retries, UNKNOWN outcomes and reconciliation are observable and tested.
11. Restart, database disconnect, pool exhaustion, duplicate delivery and failed external adapter behavior are tested.
12. Provider adapters can be replaced in conformance tests without changing TIA domain/application logic.

## 5. Work already present and what it does not prove

The repository already contains:
- provider-neutral PostgreSQL migration runner and PostgreSQL Unit of Work;
- PostgreSQL adapters for TIA business repositories including requests, counterparties, discovery, evidence associations, offers, RFQ drafts, analysis, risk reviews, reports, verification, operational assessments and D03 request-version links;
- PostgreSQL Foundation identity, audit, authorization, workforce and governance store families;
- model, task, tool-effect and usage-ledger PostgreSQL adapters in several Agent/Runtime slices;
- provider-neutral model, discovery, website-inspection and evidence-content adapter seams.

This is substantial implementation groundwork. It does **not** yet prove a complete TIA PostgreSQL application/runtime composition or authorize a database cutover. In particular:
- `TIAApplication` still has concrete SQLite annotations/dependencies in its composition surface;
- no production/non-test TIA application composition root was identified in the repository audit;
- Foundation and TIA transaction participation must be proven with the exact same physical connection where atomicity is claimed;
- source outboxes and append-or-confirm/acknowledgement/reconciliation are required where stores are independent;
- Agent/Runtime PostgreSQL stores are not yet a fully accepted governed worker composition;
- complete direct/indirect SQLite consumer and constructor-DDL census remains open.

## 6. Execution sequence

### Batch 1 — Supabase PostgreSQL provider bring-up
- Add a provider-neutral connection/configuration boundary using a server-side DSN and psycopg 3.
- Require TLS, bounded connection timeout, explicit application name and documented direct/session-pooler connection modes.
- Keep credentials out of source, browser bundles, task envelopes and logs.
- Add a disposable integration environment and run the existing migration, repository, transaction, concurrency and lost-COMMIT tests against PostgreSQL 17.
- Prepare a reviewed migration manifest from the existing versioned TIA migration descriptors/files.
- Do not expose internal TIA tables through the Supabase Data API. If exposure is ever needed, grant minimally and enable RLS on every exposed table/view.

### Batch 2 — Provider-neutral TIA application composition
- Introduce repository protocols for every concrete SQLite dependency still named by `TIAApplication`.
- Build a single explicit composition root that constructs Foundation and TIA repositories over one caller-managed PostgreSQL connection/UoW where required.
- Validate exact connection identity at composition time.
- Preserve Foundation identity/session/replay/audit transaction sequencing and event-class separation.
- Keep SQLite as a reference adapter and run shared conformance against both.

### Batch 3 — Replaceable service adapters
- Register temporary discovery, website inspection, model and evidence-storage adapters through versioned contracts.
- Start with deterministic/free/read-only or sandbox implementations.
- Add adapter health, timeout, rate limit, idempotency and explicit unavailable behavior.
- Do not enable paid model targets, external outreach or irreversible provider effects without separate authorization.

### Batch 4 — Operational API and worker
- Add an explicit environment-driven ASGI composition root; do not rely on module import side effects.
- Expose only authenticated, scoped TIA APIs.
- Start background workers only through explicit host lifecycle management after governed claim/authorization/audit conformance.
- Add readiness/liveness, structured logs, metrics/traces, reconciliation jobs and restart/failure tests.

### Batch 5 — Controlled MVP acceptance
- Run the full TIA acceptance suite, Foundation/PostgreSQL conformance, provider-adapter conformance, security tests and end-to-end browser/API workflows on the exact candidate commit.
- Complete backup/restore and data export tests for the selected persistence/storage providers.
- Record known limitations and operational runbooks.
- Treat deployment/production cutover, paid usage and live outreach as separate explicit gates.

## 7. Supabase security and operational constraints

- Use PostgreSQL direct or session-mode connections appropriate to the persistent API/worker runtime; transaction pooling must pass the exact psycopg transaction/concurrency suite before use.
- Use server-side secret references. Never expose a Supabase secret/service-role key or database password to browser clients.
- Keep TIA internal tables in non-exposed schemas where feasible. Do not rely on default Data API grants.
- If a table/view is exposed through the Data API, enable RLS and least-privilege grants. `TO authenticated` alone is not business authorization.
- Do not use `user_metadata` for authorization claims.
- Supabase Auth, if later adopted, must be a replaceable human-identity adapter and must not replace Foundation permission/scope checks without conformance and an explicit decision.
- Verify backup/restore, object-storage recovery, connection exhaustion, pooler behavior and provider outage handling. A second schema/table or a separate logical database on the same project is not an independent audit/recovery failure domain.

## 8. Existing phase gates remain distinct

This TIA MVP decision does not close W0/W1, accept W2, or authorize W2 runtime. It also does not approve a production cutover or live external side effects.

W1 remains OPEN / BLOCKING W2. TIA may continue in parallel on the business/product path, but any shared Foundation/runtime capability must preserve its current authorization, audit and identity gates. W2 runtime, independent audit witness/recovery topology and Owner-reserved identity/failure-domain decisions remain governed by their own acceptance process.

## 9. Supabase point-in-time verification

On 13 December 2026, the connected primary-named Supabase project was read-only inspected:
- PostgreSQL 17.12.0.002, `ACTIVE_HEALTHY`;
- no application tables and no application migrations;
- Supabase security/performance/health checks reported complete with no warning-level issues at inspection time.

The separate W1 test project also reported healthy, but contains W1 test/cleanup migration history and is not the TIA target.

No Supabase schema, data, keys, settings or credentials were changed by this decision record.

## 10. External Supabase documentation reviewed

- Changelog: https://supabase.com/changelog.md
- Securing the Data API: https://supabase.com/docs/guides/api/securing-your-api
- Securing data: https://supabase.com/docs/guides/database/secure-data
- PostgreSQL connection and pooling: https://supabase.com/docs/guides/database/connecting-to-postgres
- Database backups: https://supabase.com/docs/guides/platform/backups
- Production checklist: https://supabase.com/docs/guides/deployment/going-into-prod

The current changelog reviewed included the November 4, 2026 Supabase CLI v3 behavior change (local by default and hosted-change confirmation) and the November 16, 2026 requirement for Production Branches read-write permission when merging a Supabase branch. No breaking change in the reviewed entries alters the generic psycopg/PostgreSQL adapter design selected here.

---

**Non-claims:** This decision does not assert that the MVP is already operational, that all provider adapters are implemented, that Supabase Auth is selected, that Supabase Storage is production-approved, that a migration has been applied, that W1 is closed, or that TIA is deployed.
