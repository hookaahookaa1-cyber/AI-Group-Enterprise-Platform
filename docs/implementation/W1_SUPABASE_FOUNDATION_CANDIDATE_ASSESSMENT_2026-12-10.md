# W1 — Supabase Group-Wide Foundation Candidate Assessment

**Date:** 2026-12-10  
**Baseline:** `main` at `7518f2bd60239bc2dd073efe1edd9fa6bff201e4`  
**Status:** Initial evidence-backed candidate assessment and test plan; NOT provider selection, W1 acceptance, or production approval.  
**Scope:** Evaluate Supabase as a possible shared platform for AI Group and TIA, using isolated/free-first tests. This is not a TIA-only evaluation.

## 1. Decision boundary

Supabase remains the first candidate to test for the complete Group platform, including shared persistence, human authentication, scoped access, file storage, operational APIs and supporting services. It is not selected or approved as the production provider.

The evaluation must preserve:
- Platform-owned provider-neutral interfaces and adapter/conformance tests.
- The distinction between a product feature and evidence that a W1 control is satisfied.
- The distinction between a Supabase-managed service and an independently controlled audit/recovery failure domain.
- Free-first testing, with no paid usage, provider activation, production credentials, confidential data transfer, production cutover or real operational data.
- SQLite as the current reference/test adapter, not a production choice.
- The Owner's reserved authority over external provider selection/activation, spend, credentials/key custody and production cutover.

A successful Supabase feature test does not automatically close a W1 requirement. Any unmet control remains a gap; do not weaken the acceptance criterion to fit the candidate.

## 2. Repository and live-project baseline

### 2.1 GitHub baseline

- Current `main` inspected: `7518f2bd60239bc2dd073efe1edd9fa6bff201e4`.
- Parent W1 blocker: Issue [#521](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/521), still OPEN and BLOCKING W2.
- Parent Group execution program: Issue [#510](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/510), still OPEN.
- TIA production controls remain separately tracked by Issue [#455](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/issues/455), still OPEN.
- Current-main Foundation audit append contract core exists at `src/group_foundation/audit_contract.py` with unit tests in `tests/test_foundation_audit_contract.py`. It defines versioned immutable event envelopes, STAGED/COMMITTED/REJECTED/UNKNOWN receipts, exact-event lookup outcomes and transaction ownership semantics. It is a contract/reference layer, not proof of durable production conformance.
- Current-main W1 records continue to identify independent witness durability, workload credential issuance/custody, complete history enumeration, cross-store recovery and production operations as open.

### 2.2 Supabase project observation (read-only)

Project: `AI-Group-Enterprise-Platform`  
Project ref: `tlgdzpxafariqvpbfnxo`  
Region: `eu-west-1`  
Observed status: `ACTIVE_HEALTHY`  
Observed PostgreSQL version: `17.12.0.002` (PostgreSQL 17).

Read-only inspection on 2026-12-10 found:
- No application-owned tables in the inspected schemas; the 41 listed tables were Supabase-managed `auth`, `realtime`, `storage` and `vault` objects.
- No project migration history entries.
- Installed extensions observed: `pgcrypto`, `uuid-ossp`, `supabase_vault`, `pg_stat_statements`, `plpgsql`.
- Supabase security, performance and health issue checks returned completed status with no findings at the time of inspection. This is a platform check snapshot, not a security certification or W1 acceptance.
- No schema, data, key, setting, credential, function or deployment was changed by this inspection.

The separate disposable GitHub-to-Supabase migration pipeline experiment proved GitHub Actions can authenticate and apply versioned migrations to an isolated Supabase project, and that a cleanup migration removed the probe schema. This proves the tested CI migration path only. It does not prove production database behavior, backup/restore, RLS isolation, audit durability, workload identity or recovery.

## 3. Initial suitability findings

| W1 capability | Supabase contribution to test | Initial boundary / concern | Current status |
|---|---|---|---|
| PostgreSQL persistence and migrations | Managed PostgreSQL 17, CLI migrations, GitHub Actions deployment | Must prove transaction ownership, isolation, CAS, idempotency, migrations under failure and adapter conformance | Candidate; CI migration path proven only |
| Human identity and authentication | Supabase Auth, JWT sessions, MFA and RLS integration | Human Auth is not automatically the Group workload-identity issuer; exact Group/Company/Business scope, capability, audience, replay and immediate revocation still need proof | NOT PROVEN |
| Authorization and tenant/company isolation | PostgreSQL roles, grants, RLS policies, security-definer controls | Every exposed table/view/function and every cross-scope path needs adversarial tests; JWT user metadata is not a trusted authorization source | NOT PROVEN |
| Workload identity | Auth hooks/JWT facilities may support parts of an issuer/verifier adapter | Must prove stable non-human principal, role, exact scope, capability, audience, expiry, token ID, replay protection, key rotation, retirement, revocation and outage fail-closed behavior | NOT PROVEN |
| Audit append and transaction receipts | PostgreSQL transactions and unique constraints can support an adapter | Database-local audit rows are not an independent witness; typed receipts, exact-event read-back, lost-ack resolution and producer identity lifecycle remain to be implemented/conformed | NOT PROVEN |
| Independent audit witness / anchor | Supabase can store application data and may host a reference verifier | A witness stored in the same project/account/provider failure domain is not independent durability; external anchor selection and custody remain separate | NOT PROVEN |
| Outbox, relay and replay | PostgreSQL tables, transactional outbox patterns, Edge Functions/queues can support components | Need append-before-ack, idempotent relay, crash/restart, dead-letter, replay authorization, delivery monitoring and no lost/duplicate terminal events | NOT PROVEN |
| Backup and restore | CLI logical exports and restore can be tested | Free plan has no automatic backups or PITR; a separate off-site copy, independent custody, measured RPO/RTO and restore drill are required | Free plan alone does NOT satisfy production recovery |
| File/evidence storage | Supabase Storage with access policies | Need exact scope isolation, integrity/digest verification, version/retention/deletion rules, backup and restore of object data plus metadata | NOT PROVEN |
| Operational monitoring and incident recovery | Project health checks, logs, metrics and operational APIs | Free log retention is short and does not create an independent audit trail, alerting workflow, SLA or operator recovery queue | NOT PROVEN |
| Runtime/background execution | Edge Functions and database scheduling facilities may support bounded jobs | Need execution limits, timeout/at-least-once behavior, retry, concurrency, idempotency and durable scheduling evidence; not a substitute for long-lived worker orchestration without tests | NOT PROVEN |
| Cost and availability | Free tier enables initial isolated evaluation | Free projects may pause after inactivity; quotas and shared compute are not a production availability commitment | Suitable for evaluation only |

## 4. Free-plan constraints relevant to W1

The official Supabase pricing and platform documentation reviewed on 2026-12-10 state the following Free-plan constraints:
- 500 MB database size per project and shared compute.
- 1 GB Storage.
- 5 GB egress and 5 GB cached egress.
- 500,000 Edge Function invocations and 2 million Realtime messages per month.
- 200 peak concurrent connections.
- No automatic database backups and no Point-in-Time Recovery on Free.
- Free projects may pause after one week of inactivity.
- One day of API/database log retention is shown in the plan comparison; platform audit logs and log drains are not included.
- The current plan allows two active Free projects across the user's organizations.

These are current plan limits, not a workload forecast. The team must measure actual AI Group resource needs and must not assume that a free quota, an API feature or a passing test implies production availability.

Official references:
- https://supabase.com/pricing
- https://supabase.com/docs/guides/platform/backups
- https://supabase.com/kb/faqs/platform/free-plan-backups
- https://supabase.com/docs/guides/auth
- https://supabase.com/docs/guides/auth/architecture
- https://supabase.com/docs/guides/deployment/going-into-prod

## 5. Required isolated conformance programme

All tests below must use disposable data and an isolated Supabase test project. Do not create application tables or test data in the current primary project. First verify that the previously used pipeline-test project has been cleaned up/deleted or reuse it only after an explicit, documented decision that it is now the disposable conformance environment. Respect the Free-plan active-project limit.

### S1 — Migration and schema lifecycle
1. Apply a baseline migration from a clean project using the same GitHub Actions path.
2. Re-run the pipeline and prove idempotent no-op behavior.
3. Test ordered migrations, failed migration, repair/retry, checksum/drift detection and incompatible schema upgrade.
4. Prove rollback/forward-recovery behavior and capture exact migration versions.
5. Assert no partial schema state after injected failure.

Acceptance: deterministic, versioned, reviewable migrations; exact-head CI evidence; no hidden manual schema edits; documented recovery path.

### S2 — Transaction and concurrency conformance
1. Concurrent inserts/updates against unique idempotency keys.
2. Optimistic concurrency/CAS under conflicting writers.
3. Atomic multi-record write across registry, approval, provisioning ledger, audit and outbox when they share one Postgres transaction.
4. Lost COMMIT acknowledgement followed by exact read-back on a fresh connection.
5. Nested savepoint failure, ROLLBACK TO failure, RELEASE failure, outer rollback failure and connection quarantine.
6. Connection pool exhaustion, dropped connection, timeout, failover/reconnect and serialization/deadlock retry behavior.

Acceptance: one safe terminal outcome; no partial cross-record commit; no duplicate event; UNKNOWN remains UNKNOWN until exact authoritative reconciliation; caller-owned transactions are never silently committed by an adapter.

### S3 — Scope isolation and authorization
1. Seed synthetic Group, Company and Business identities and two unrelated scopes.
2. Attempt cross-company and cross-business reads, writes, list/filter, RPC, Storage object access and Realtime subscriptions.
3. Test anonymous, authenticated, expired, revoked and wrong-audience tokens.
4. Test UPDATE/DELETE policies, views, functions, SECURITY DEFINER exposure and grants.
5. Prove user-editable metadata cannot grant a role or scope.
6. Verify privileged service credentials are server-only and never returned to clients/logs.

Acceptance: all wrong-scope/unauthenticated/expired/revoked attempts fail closed; allowed paths are least-privilege and attributable; no bypass via view, function, storage or realtime.

### S4 — Human and workload identity separation
1. Test Supabase Auth only for human authentication/session lifecycle.
2. Implement/test a provider-neutral workload issuer/verifier adapter separately from human login.
3. Bind stable principal, actor kind, role, exact Group/Company/Business scope, capability, audience, expiry, token ID and replay protection.
4. Test key rotation, key retirement, revocation, session invalidation, stale JWT behavior and verifier outage.
5. Verify identity provenance reaches the Foundation audit envelope without treating role labels as principal identity.

Acceptance: exact identity/scope survives the end-to-end call; revoked/expired/replayed/wrong-scope credentials fail closed; provider-specific JWT claims do not leak into the platform contract.

### S5 — Audit append, witness and outbox
1. Implement Supabase/Postgres adapter against the current provider-neutral Foundation append contract.
2. Prove STAGED inside caller-owned transaction and COMMITTED only after the outer transaction commits.
3. Inject insert/commit response loss and resolve through exact identity + complete immutable content.
4. Prove same identity/same content idempotency and same identity/different content conflict.
5. Prove producer identity is created once and survives process restart/retry.
6. Test outbox append-before-ack, relay crash/restart, duplicate receipt, dead-letter, authorized replay and independent hook/audit outcomes.
7. Keep Foundation events, Group Tool witness records, SecretAccessAuditEvent and TIA source-native outboxes distinct.

Acceptance: no lost or duplicated terminal event; typed receipt and exact-event read-back conform; no blind replay; independent witness requirements are met by a genuinely separate failure domain, not merely another schema/table in the same Supabase project.

### S6 — Backup, restore and disaster recovery
1. Create a logical database backup using the documented CLI path.
2. Store a copy outside the source project/account failure domain using a test-only destination; do not select a production provider.
3. Verify backup integrity and digest, restore into a fresh isolated project, and compare exact row/object counts and event identities.
4. Test corrupt, truncated, stale and wrong-key/wrong-digest backups.
5. Test recovery of database state together with Storage objects, migrations, auth configuration and outbox state.
6. Measure achieved RPO/RTO for the test, including time to restore and validate.
7. Repeat after simulated loss/unavailability of the source project.

Acceptance: independently held recoverable copy; verified restore into a clean environment; measured RPO/RTO; no source-project dependency; authorized restore/cutover procedure. Free-plan manual backup is a test path, not automatic production DR.

### S7 — Operational security and recovery workflow
1. Test secret separation, rotation and revocation without exposing secret values.
2. Test least-privilege dashboard/database roles and break-glass access recording.
3. Test logs/metrics availability, retention, export and failure behavior.
4. Test operator queues for audit/outbox/authorization exceptions, separate executor/evidence submitter/reviewer/Owner decision roles and fresh authorization on retry/resolution.
5. Test alert deduplication, incident lifecycle, restart and evidence preservation.
6. Test platform outage, Auth outage, database outage, Storage outage and audit-anchor outage independently.

Acceptance: operators can detect, investigate and recover without bypassing least privilege; evidence survives the incident and is independently verifiable.

## 6. Cross-cutting pass/fail rules

- Define each scenario's preconditions, injected fault, expected state, observable evidence and cleanup before running it.
- Use unique disposable project/data names and synthetic identities only.
- Capture exact GitHub commit, workflow run, migration version, project ref and test results.
- Keep secrets out of chat, source files, logs and workflow output.
- Run negative tests, not only happy paths.
- A missing/ambiguous observation is UNKNOWN, not PASS.
- A Supabase-specific capability is not accepted until it passes the platform-owned provider-neutral contract.
- Any test requiring paid usage, a new external provider, live credentials, confidential data or production activation stops for the applicable Owner decision.
- Clean up disposable schemas, data and projects after evidence capture, while retaining non-secret test reports and migration artifacts in GitHub.
- Do not merge this assessment or any implementation PR without review and exact-head required CI. Do not close Issue #521 or accept W1 based on this document.

## 7. Initial disposition and next action

**Initial disposition:** Supabase is a viable candidate for controlled evaluation of PostgreSQL persistence, migrations, human Auth, RLS and Storage. The Free plan by itself is not sufficient evidence or a complete solution for production backup/restore, independent audit witnessing, workload identity, operational monitoring or availability. It may require separately governed components or a different production provider after measured conformance.

**Next action:** begin with S1 migration lifecycle and S2 transaction/concurrency tests in an isolated disposable project, then proceed through S3–S7 in dependency order. Do not touch the primary AI Group project. The existing pipeline test demonstrates only the migration deployment path and must not be repeated as if it covered these additional gates.

No production provider is selected. No production database, credential, key custody, paid service, permission widening, confidential data transfer, deployment or cutover is authorized by this assessment.
