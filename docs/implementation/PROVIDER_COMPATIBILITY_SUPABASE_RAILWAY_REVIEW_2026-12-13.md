# Supabase PostgreSQL and Railway runtime — provider compatibility review

**Date:** 13 December 2026  
**Status:** Technical compatibility assessment. Supabase PostgreSQL is now selected as the first managed persistence provider for the TIA MVP; this is not production approval, W1 acceptance, or deployment authorization.  
**Baseline:** `main` at `f2531a1ddddf23c696e05261429e194279d2af53` after PR #1467.  
**Related:** ADR-003; DEC-ARCH-002; Issue #521; Issue #510; `W1_SUPABASE_FOUNDATION_CANDIDATE_ASSESSMENT_2026-12-10.md`; `TIA_POSTGRES_PERSISTENCE_WORK_PACKAGE_2026-12-11.md`; `W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`.

## 1. Executive recommendation

1. **Supabase PostgreSQL:** selected as the first managed-persistence provider for the TIA MVP; integrate through the existing generic psycopg/PostgreSQL contracts and validate in isolation before controlled activation. The current repository already has generic psycopg-based PostgreSQL adapters, repositories, a PostgreSQL Unit of Work and a migration runner. Do not add Supabase-specific SDK dependencies to domain/application code.
2. **Railway:** technically capable of hosting the existing FastAPI application and independently run background workers/jobs, but it is not the currently approved initial runtime. ADR-003 selects Cloud Run as the initial runtime target. Railway remains an alternative candidate requiring an explicit architecture decision and a replacement workload-bootstrap identity adapter.
3. **Do not combine the two provider choices into a single approval.** Database selection, application runtime selection, workload identity, independent audit/recovery topology and production cutover are separate decisions.
4. **Do not use either service to bypass W1.** A managed PostgreSQL instance does not itself prove transaction, identity, audit, witness, denied-event recovery or independent failure-domain acceptance.

This is a compatibility recommendation, not an instruction to provision, migrate, spend, issue credentials or deploy.

## 2. Current repository and live Supabase evidence

### 2.1 Code already present

The current repository includes:
- Optional `psycopg[binary]` dependency.
- Provider-neutral schema-migration descriptors and `PostgresSchemaMigrationRunner`.
- PostgreSQL Unit of Work and caller-owned transaction contracts.
- Foundation PostgreSQL audit, identity, authorization, workforce and governance stores.
- TIA PostgreSQL repository families for requests, companies, evidence associations, discovery, offers, outreach, analysis, reporting, verification and research project-version links.
- PostgreSQL conformance suites for Foundation and TIA.

The existing TIA persistence work package explicitly requires generic PostgreSQL contracts and prohibits coupling TIA business code to Supabase-specific SDKs or services. The repository adapters use caller-managed psycopg connections; transaction ownership and exact connection identity are material correctness conditions.

### 2.2 Read-only inspection of connected Supabase projects

Two connected projects were inspected without changing schema, data, keys, settings or credentials:

| Project | Region | PostgreSQL | Status | Migration history |
|---|---|---:|---|---|
| AI-Group-Enterprise-Platform | eu-west-1 | 17.12.0.002 | ACTIVE_HEALTHY | No application migrations |
| AI-Group-W1-Test | eu-west-1 | 17.12.0.002 | ACTIVE_HEALTHY | Three W1 test/cleanup migrations |

The primary-named project currently has no application-owned tables in the inspected schemas. The W1 test project has the three recorded migration versions and only the Supabase migration-history table remained in the inspected non-system schema inventory. Supabase security, performance and health issue checks returned complete with no warning-level findings at the time of inspection.

These are point-in-time observations, not security certification, production readiness, backup proof, W1 acceptance or confirmation of the account's billing plan. No DDL or application data was written.

## 3. Supabase PostgreSQL compatibility

### 3.1 Positive fit

Supabase provides PostgreSQL rather than a proprietary database abstraction. The existing psycopg repositories and migration runner can therefore be evaluated against it without changing domain contracts. The best integration seam is the existing PostgreSQL connection/composition boundary, not a new Supabase-specific repository hierarchy.

Recommended connection policy for conformance:
- Use TLS and keep credentials server-side.
- Use a direct connection for migrations, backup/restore and administration where network addressing permits.
- For persistent API/worker containers on IPv4-only networks, test Supavisor session mode.
- Use transaction pooling only when required by the workload and after configuring the psycopg client to avoid unsupported prepared-statement/session behavior; run the full transaction and concurrency suite through that exact pooler mode.
- Preserve the existing rule that repositories never commit or roll back caller-owned transactions.

### 3.2 Required security boundaries

- Foundation remains the authority for principal, role, Group/Company/Business scope, capability and audit decisions.
- Supabase Auth, if ever adopted, may provide human authentication only after its issuer/session/revocation semantics pass the provider-neutral identity conformance plan. It does not become the workload identity issuer by implication.
- Never use client-editable user metadata for authorization.
- Never expose service-role/secret keys to browser clients, agents or logs.
- If any application schema is exposed through Supabase Data API, enable RLS on every exposed table and apply least-privilege policies. RLS is defense in depth, not a replacement for Foundation authorization.
- Keep audit events, Group Tool witness history, source outboxes and recovery records distinct according to their existing contracts.

### 3.3 What remains unproven

Supabase suitability is not established until the isolated test project passes:
- migration ordering, checksum/drift, failed migration and recovery;
- exact same-connection multi-repository transaction and optimistic concurrency;
- lost COMMIT acknowledgement and exact-event read-back from a fresh connection;
- pooler-mode conformance, reconnect, timeout and connection exhaustion;
- Group/Company/Business isolation, RLS, views, functions, grants and Storage policy tests;
- workload identity, replay, revocation, key rotation and outage fail-closed behavior;
- backup/restore drills including Storage objects and configuration;
- independent failure-domain evidence for denial-gap, witness and recovery paths.

A second schema or table in the same Supabase project is not an independent witness or recovery failure domain. A separate project alone is also insufficient without proving physical, administrative and backup/restore independence.

## 4. Railway runtime compatibility

### 4.1 Positive fit

Railway supports container-backed persistent services, GitHub-linked deployments, FastAPI hosting, separately configured long-running workers, scheduled jobs, private service networking, environment variables and deployment health checks. Those capabilities are sufficient to justify a bounded runtime proof of concept if the architecture decision is later changed.

A practical deployment topology could separate:
- API service;
- task/agent worker service(s);
- scheduled maintenance/reconciliation jobs;
- externally managed PostgreSQL connection.

The application must continue to own task lifecycle, idempotency, retries, leases, audit and recovery semantics. Railway scheduling or deployment health checks do not replace those platform contracts.

### 4.2 Architecture and identity conflict

ADR-003 is Owner-approved and establishes Google Cloud Run as the initial runtime target, with Cloudflare optional at the edge. The current reference workload-bootstrap verifier is specifically for Google-signed Cloud Run identity tokens. Railway private networking is useful transport isolation, but network membership is not a cryptographic workload principal and does not grant Foundation permission.

No Railway-native signed workload identity equivalent has been established by the repository or the reviewed Railway documentation. Before Railway can replace Cloud Run for protected workloads, the project must implement and test a Railway-compatible bootstrap proof adapter (or another approved workload identity mechanism) that exchanges verified workload identity for the same short-lived internal credential. It must preserve issuer, subject, audience, expiry, unique credential ID, replay protection, registration state, revocation, audit and exact Foundation scope/capability checks.

Choosing Railway as the initial runtime would therefore require an explicit amendment or superseding Owner decision to ADR-003, plus Architecture/Security review and a tested identity adapter. This review does not make that change.

### 4.3 Operational proof still required

A Railway proof of concept must test graceful shutdown, worker lease fencing, SIGTERM/drain behavior, restart and duplicate delivery, deployment rollback, environment isolation, secret injection, outbound network restrictions, health/readiness, metrics/traces, capacity and hard cost limits. Railway volume backup behavior and its limitations must be evaluated if any service stores durable files locally; do not place canonical business state or audit history on an unverified local volume.

## 5. Combined Supabase + Railway assessment

| Dimension | Supabase PostgreSQL | Railway runtime | Combined conclusion |
|---|---|---|---|
| Existing code fit | Strong: generic psycopg adapters exist | Good: FastAPI/container/worker model fits | Technically feasible without domain rewrite |
| Current approved architecture | Database provider not selected | Cloud Run is initial runtime target | Supabase can remain a candidate; Railway needs an ADR decision |
| Transaction semantics | Must test exact pooler/connection mode | Runtime must preserve caller-owned connection/UoW | No approval until exact combined conformance passes |
| Workload identity | Does not automatically satisfy Group workload credential contract | No accepted Railway bootstrap adapter currently exists | Material blocker for Railway protected workloads |
| Audit/recovery | PostgreSQL supports transactional records; independent witness remains separate | Platform runtime does not create independent witness | Neither provider combination closes W1 by itself |
| Operations | Managed DB, backups/PITR options depend on plan/configuration | API/worker/jobs/private networking/health checks available | Requires measured recovery, availability and cost evidence |
| Portability | Existing generic PostgreSQL adapters help | Container deployment helps portability | Keep provider selection in composition/configuration, not domain code |

## 6. Decision and next execution steps

**Delegated engineering disposition (updated 13 December 2026):**
- Keep the existing PostgreSQL repository/migration/UoW contracts as the canonical integration boundary.
- The primary-named Supabase project is the selected TIA MVP database target; implement and validate the exact versioned TIA schema/migration manifest before applying it.
- Keep the separate W1 test project reserved for W1 testing; do not repurpose it as the TIA MVP database.
- Do not apply application migrations to the selected primary project until the migration ownership, RLS/exposure, transaction composition and rollback plan have passed review.
- Keep Cloud Run as the approved initial runtime target for now. Do not configure Railway, connect it to GitHub, provision services or deploy.
- Design the runtime port so a Railway adapter can be evaluated later without changing domain/application contracts.
- Keep independent denial-gap/witness/recovery storage and Owner-approved physical/admin topology separate from the primary business database.

**W1 remains OPEN / BLOCKING W2.** The denial-gap logical contract accepted by D01 does not authorize runtime implementation. The 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 injected bindings remain open; Owner topology, trusted system identity, Operations APIs and restart/failure evidence remain open.

**W2 remains BLOCKED / NOT ACCEPTED.** Continue W2-A contract preflight only. Before formal entry, reconcile the duplicated mutable fields in TaskExecutionEnvelope, remove payload duplication from ExecutionResult, and define typed Group/Company/Business event scope. Do not add ExecutionRun/ExecutionResult runtime models, schemas, migrations, queues, dashboards or live assignment before W1 exit and the authorized phase gate.

**TIA remains a parallel NON-PRODUCTION workstream.** Continue only bounded increments with accepted contracts and exact-head test evidence. No paid provider, live research, external outreach, production integration or deployment is authorized.

## 7. External documentation reviewed

- Supabase: Connect to Postgres — https://supabase.com/docs/guides/database/connecting-to-postgres
- Supabase: Connection pooling and limits — https://supabase.com/docs/guides/database/connecting-to-postgres/pooling-and-limits
- Supabase: Database backups — https://supabase.com/docs/guides/platform/backups
- Supabase: Production checklist — https://supabase.com/docs/guides/deployment/going-into-prod
- Supabase: Production security checklist — https://supabase.com/docs/guides/security/production-checklist
- Railway: Services — https://docs.railway.com/services
- Railway: Private networking — https://docs.railway.com/networking/private-networking
- Railway: Healthchecks — https://docs.railway.com/deployments/healthchecks
- Railway: Backups — https://docs.railway.com/volumes/backups

---

**Non-claims:** This document is not a provider selection, billing approval, deployment authorization, production security certification, W1 closure, W2 acceptance, TIA production readiness or an instruction to create database objects.
