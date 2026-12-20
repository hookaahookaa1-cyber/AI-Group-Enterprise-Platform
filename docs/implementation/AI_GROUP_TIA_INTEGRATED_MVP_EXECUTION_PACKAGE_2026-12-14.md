# Integrated AI Group ↔ TIA MVP Work Package

**Work package:** AG-TIA-MVP-INT-001  
**Date:** 14 December 2026  
**Status:** Planned / dependency-aware execution baseline — documentation increment only  
**Parent:** MASTER_EXECUTION_PLAN.md  
**Authority:** DEC-PROGRAM-001; TIA-DEC-2026-12-10-01; current Owner direction in the TIA project conversation  
**Related:** PR #1481 (Supabase MVP provider decision), PR #1482 (Gemini model pools), Issue #521 (W1 shared Foundation blocker), Issue #455 (TIA production controls), ADR-003 (Cloud Run initial runtime), DEC-ARCH-002 (provider-neutral adapter architecture)

> This package coordinates existing AI Group and TIA capabilities into one internal operating outcome. It is not a new phase, department, microservice, ledger, database, AI Gateway product, or production authorization. It does not reorder W0–W7 or authorize spending, credentials, provider activation, external data transfer, production deployment or launch.

---

## 1. Target operating outcome

TIA is the first operating business/project that AI Group is expected to establish and enable through its own shared capabilities. The goal is not merely to make TIA call an LLM. The goal is to demonstrate an integrated internal service lifecycle:

1. AI Group provides a shared AI Gateway and model pool.
2. TIA authenticates to that Gateway as a registered consuming project.
3. CEO/model-routing policy selects an eligible model for the task, independently of which project submitted it.
4. The Gateway selects an eligible provider account/project credential and quota scope.
5. The invocation executes through the provider-neutral adapter.
6. Provider/model usage and invocation evidence are recorded through existing governed records.
7. Usage is attributed to the requesting project (TIA, D01, D02, etc.), independently of the provider project/key used for execution.
8. AI Group's existing Owner Dashboard presents project-level and Group-level usage/economics read models.
9. TIA consumes the same shared identity, persistence, design/brand, research, finance and operating capabilities as they become accepted and available through the relevant Group interfaces.

### Ultimate AI Group outcome — create and operate productive digital companies

The ultimate program outcome is broader than the TIA integration MVP: **AI Group must be able to create a digital company, equip it with governed AI agents and shared services, and bring it from initial software setup to a productive online operation.** TIA is the first enabled operating business and an early proving ground for this reusable Company Factory capability; it is not the limit of the platform.

For this program, “create a company” means digital/cloud establishment and operation, including as applicable:
- Create the company/business workspace and its approved identity, scope, operating blueprint and service configuration.
- Generate or configure its software foundation, applications, data stores, integrations, workflows and operating interfaces.
- Provision and assign governed agents, tools, model access, knowledge and task permissions according to company/business scope.
- Connect reusable Group capabilities such as Foundation identity and authorization, AI Gateway, research, finance, design/brand, communications and operational services through accepted interfaces.
- Establish its digital presence and online operating surfaces (for example, approved web properties, applications, portals, APIs and business communication channels), with publication and external actions remaining subject to their own approval.
- Configure monitoring, audit, usage/cost attribution, recovery and operational controls.
- Demonstrate real, repeatable business workflows and measurable productive output, not merely a generated codebase, deployed landing page or collection of agents.

**Explicit scope exclusion:** this digital-company outcome does not include legal incorporation, government/company registration, commercial-register filing, real-estate registration, notarization, statutory licensing or other in-person/official legal formation procedures. Those are separate external legal processes and are not implied by digital provisioning.

### Continuing service relationship with AI Group's nine departments

Company enablement is **not a one-time build-and-handover**. After creation and launch, each company remains within the AI Group operating ecosystem and can continuously access the Group's nine specialized departments through AI Group whenever a business need arises.

The target service lifecycle is:
1. The company or its authorized agent identifies a need and submits a service request through the Group.
2. AI Group resolves the company scope, requester identity, permissions and service eligibility.
3. The request is routed to the responsible one of the nine departments and its accepted service/agent/workflow.
4. The department delivers the service using approved shared capabilities and company-scoped data access.
5. AI Group returns the result/status and preserves evidence, audit, escalation/exception handling and project/company usage attribution.
6. The company can request follow-on or recurring services throughout its operating life.

The nine departments remain central Group departments and shared service providers—not nine departments copied into every company, and not a one-time setup team. A company-specific agent can consume their services through governed interfaces but does not bypass or replace them. Company Factory is therefore the onboarding and enablement entry point into a **continuing Group-managed service relationship**.

This is the target operating model, not a claim that all nine departments' catalogues and automations are already complete. Each service is available only when its contract, capability, authorization, audit and acceptance evidence are ready. Preserve company isolation, least privilege, data governance, service-level observability and attributable usage. Do not create a tenth central department for a specialist company requirement; follow the existing Shared Core / reusable opt-in capability pack / company-specific module classification.

### Portfolio-wide intelligence, company development and synergy discovery

AI Group's nine departments work across the full portfolio of enabled companies—not as isolated service desks for one company at a time. Their combined capabilities support continuous company development and the discovery of useful connections between companies and between information gathered by the Group.

The target capability includes:
- Maintain a governed portfolio view of companies, their approved capabilities, needs, products/services, markets, suppliers, customers, operating status and relevant evidence.
- Correlate approved information and evidence across company scopes to discover complementary supply/demand, shared market access, supplier or distribution relationships, overlapping research, reusable capabilities, joint delivery possibilities and other potential synergies.
- Combine information gathered by different departments into useful Group intelligence, while preserving provenance, source quality, freshness, confidence, ownership, purpose and permitted-use restrictions.
- Feed validated findings back into each company's development roadmap, agent knowledge/configuration, workflows, service requests and operating decisions.
- Coordinate cross-company opportunities through the responsible departments and approved workflows, including validation, review, permissions, introductions and follow-up where authorized.
- Learn from actual outcomes, service quality, exceptions and feedback so that both company operations and shared departmental services improve continuously.

**Information-governance boundary:** Group-wide intelligence does not mean unrestricted pooling or automatic disclosure of one company's raw/confidential information to another. Each access, correlation, derived signal, disclosure and proposed collaboration must respect company identity/scope, authorization, data classification, purpose limitation, contractual/source restrictions and audit requirements. Where raw data cannot be shared, use approved aggregate or derived signals only if policy permits. A detected synergy is a recommendation requiring validation and any necessary Owner/company approval; it is not permission to disclose, contact, commit resources or transact.

This portfolio intelligence and synergy capability is a core part of the long-term AI Group operating model, not an optional afterthought to Company Factory. It should be developed through accepted Group intelligence, research, data, identity, authorization and audit capabilities; do not create an ungoverned cross-company data lake or bypass the existing systems of record.

**Parallel delivery rule:** AI Group's reusable Company Factory, shared platform and company-enablement capabilities, and TIA's specialized commercial-intelligence product are developed in coordinated parallel workstreams wherever dependencies permit. TIA requirements, bounded implementation and tests do not wait for all Group capabilities to finish; conversely, TIA production integration may use only accepted Group contracts and remains subject to W0–W7, Issue #521 and TIA Issue #455. This preserves the approved DEC-PROGRAM-001 sequencing and does not relax any gate.

**Ownership rule:** project identity answers *who requested the work*; provider account/project/quota scope answers *which external capacity executed it*. They must never be conflated.

**Shared-pool rule:** projects do not own a private copy of each model. All eligible projects may use the centrally governed model catalogue/pool subject to scope, classification, quota, concurrency, priority and usage policies. A project API credential is an internal Gateway credential, not a provider API key.

## 2. Existing assets to reuse — no parallel rebuild

The repository already has substantial foundations. Implementation must begin with source/test reconciliation and extend only verified gaps.

| Existing asset | Intended use | Boundary / remaining proof |
|---|---|---|
| Provider-neutral ModelAdapter, target binding, provider registry and model router | Shared model execution contract and CEO-directed routing | No live Google adapter/credential or complete production composition is established |
| Model evaluation / benchmark contracts | Compare model quality and task suitability | Synthetic evaluation is not live quality/cost evidence |
| Model invocation ledger and TIA task runtime | Invocation identity, idempotency, attempt lifecycle and uncertain outcomes | Must be composed into the real request path and proven across restart/worker boundaries |
| ModelPoolManager / PooledModelAdapter in PR #1482 | Per-model/per-provider-quota-scope admission and cooldown foundation | Process-local; not distributed across replicas; exact adapter/credential registration still needs integration |
| Group provider usage guard and governed provider executor | Existing reserve-before-call / settlement boundary for provider usage | No real AI provider adapter is yet routed through the complete governed executor |
| TIA model usage governance and PostgreSQL store | TIA model usage records and project/business attribution where its contract applies | Keep semantics distinct from Group provider reservations; reconcile, do not duplicate or collapse records prematurely |
| Provider usage receipt/evidence verification contract | Trusted provider-reported usage, authenticity, replay and reconciliation requirements | No Google trust profile/authenticated billing source is currently proven |
| Foundation audit/outbox and existing runtime coordination | Governed audit and durable event delivery | W1 source-to-sink, lost-ack, independent recovery and production composition remain open |
| Secret Gateway / SecretReference | Server-side JIT secret resolution | Production permission mapping, durable provider, rotation and deployment wiring remain gated |
| Owner Dashboard | Existing Owner-facing presentation surface | AI usage/economics read model and API binding need source-to-UI traceability |
| Supabase PostgreSQL provider-neutral repositories/UoW | First TIA MVP persistence target after PR #1481 and exact migration/composition acceptance | No schema is applied; no complete TIA production composition or cutover is proven |
| D03 Research / D07 Company Factory / D06 Finance / design capabilities | Future Group-owned services consumed by TIA | Reuse each accepted owning interface; do not create TIA copies or imply unaccepted departmental capability |

**Non-duplication:** no new universal AI ledger, separate EAS database, third ToolBroker, new scheduler, new cache, Redis quota database, or standalone AI analytics microservice is introduced. The economics dashboard is a read model over accepted canonical records and verified receipts.

## 3. Integrated workstreams and dependency order

### WP-A — Shared AI Gateway and Gemini Free Pool

**Outcome:** all authorized projects call a single Group-owned Gateway; CEO routing chooses the model; Gateway routing chooses a valid provider account/project/quota scope.

Deliverables:
- Finalize existing ModelAdapter / ModelTarget / registration contracts for multiple provider-account and provider-project instances where required.
- Separate requesting_project_id, provider_account_id, provider_project_id, quota_scope_id, model_id, API surface and secret reference. Never key quotas by API key when the provider enforces them at project/account/model/endpoint scope.
- Keep provider credentials as secret references only; never store values in source, logs, task envelopes, dashboard payloads or repository config.
- Register only the approved Gemini free-tier target initially. Other model families remain disabled catalogue entries unless a concrete contract/test need exists; do not activate or benchmark-spend against them.
- Add a Google adapter behind the existing ModelAdapter contract, with model/API-surface compatibility, bounded timeouts, cancellation/unknown-outcome behavior, structured response/usage metadata, error normalization and redaction.
- Use the shared pool across projects. Multiple Google projects can provide separate quota scopes only when legitimately eligible and authorized; multiple keys in one Google project do not create new quota.
- Route only across explicitly eligible pools. Distinguish 429 throttling, daily quota exhaustion, 403 eligibility/permission errors, billing errors, malformed requests and uncertain outcomes. Never treat every failure as a retryable rate limit.
- Keep paid models, paid fallback and automatic billing disabled.

Acceptance:
- Two requesting projects can invoke the same centrally registered model; usage attribution remains with the requester while provider quota is charged to the actual provider project.
- Two provider projects with the same model have isolated quota/cooldown state; two keys in the same quota project do not create independent capacity.
- A rate limit cools only the matching provider/model/quota scope; other eligible pools remain routable.
- No eligible free pool produces a clear deferred/unavailable result, not an implicit paid call.
- Exact-head tests cover 429/403/daily-quota/timeout, cancellation, replay/unknown outcome, concurrency, cooldown, secret redaction and scope isolation.

Dependencies reconciled 14 December: PR #1482 is merged as bba08e0bda4e51d09faf21cb663a20f91dd95864; PR #1481 is merged as 68c55cf0ebfa9da3bad5409a67c047a546b8958e. The pool manager remains process-local and is valid only for single-process reference use. WP-A is still incomplete: there is no live Google adapter, no registered provider account/project/quota identity binding, no trusted requester-project attribution in ModelRequest, and no verified secret-resolution bridge from the trusted execution context to ModelAdapter.generate. Accepted Foundation secret-read/identity/audit contracts remain prerequisites.

### WP-B — AI Usage & Economics (EAS view), using existing ledgers

**Outcome:** reliable per-project measurement and a decision-quality economics view without inventing billing facts.

Deliverables:
- Trace the real request path from project Gateway authentication through router, provider reservation, adapter invocation, provider receipt, settlement and audit.
- Reuse Group provider usage guard/executor for provider quota and settlement semantics, and TIA model usage governance for its existing model-level semantics. Define the authoritative mapping between them; do not create a duplicate record for the same event.
- Capture, when actually supplied and validated: requester project, business scope, model/provider, provider account/project/quota scope, adapter version, request/correlation/invocation IDs, input/output tokens, cached/reasoning tokens if exposed, latency, outcome, retry/defer reason, reservation and settlement state.
- Separate (1) observed provider-reported usage, (2) verified/settled provider usage, and (3) estimated cost from a versioned price schedule. Unknown/missing token counts remain unknown; do not infer them.
- Add versioned provider/model price schedules with effective dates and currency. Estimates disclose source and version. No live prices or FX are invented.
- Attribute usage to the project that initiated the request even when another provider project/key executed it.
- Preserve idempotency, append/read-back, uncertain outcome and correction/reconciliation semantics.
- Add daily/monthly aggregations and task-class/model quality comparisons only as derived read models.

Acceptance:
- Every completed, failed, deferred and uncertain invocation has a traceable state and exact requesting-project attribution.
- Replaying the same invocation does not double count usage or cost.
- Unverified provider metadata is never labeled as actual billed cost.
- Reports can show missing/unverified values without silently filling them.
- Tests cover concurrent settlement, duplicate receipt, price-version change, currency mismatch, unknown outcome and project-scope isolation.

Dependencies: WP-A invocation path and existing usage/receipt contracts; Foundation W1 audit and persistence acceptance for any durable production claims.

### WP-C — Existing Owner Dashboard integration

**Outcome:** CEO can see what AI Group and each project use, what it costs or is estimated to cost, and where free-tier capacity is constrained.

Deliverables:
- Reuse the current Owner Dashboard and its existing authorization/API patterns.
- Add read-only Group summary, per-project view, provider/model breakdown, usage trend, estimated-vs-verified cost, quota/cooldown/degraded state, task category and evaluation result where evidence exists.
- Display provider project/key identity only to authorized operational roles; ordinary project users see their own usage and safe availability status.
- Label data as provider-observed, verified/settled or estimated; show price schedule version and missing-data warnings.
- Link dashboard drill-down to invocation/correlation references without exposing prompts, confidential payloads, provider secrets or restricted business data.
- Keep the UI read-only; policy edits, key management, paid activation and spend approvals remain separate privileged workflows.

Acceptance:
- Dashboard totals reconcile to canonical ledger/read-model queries.
- Project filters cannot expose another project's restricted invocation details.
- UI tests cover empty, partial, stale, unverified, error and restricted-access states.
- Dashboard numbers are traceable to a source record and calculation version.

Dependencies: WP-B stable read contract and existing Owner Dashboard API/UI composition.

### WP-D — TIA consumes AI Group as an internal service

**Outcome:** TIA is a registered consuming project, not a separately keyed Gemini client.

Deliverables:
- Register TIA in the existing Group project/business identity boundary with a stable internal project ID.
- Issue a Gateway credential for TIA only after the approved Foundation identity/secret boundary is ready. This credential identifies the caller; it is not a Google API key.
- Replace direct model-provider wiring in TIA composition with the Group Gateway client/adapter.
- Preserve TIA's exact Group/Company/Business scope and data classification in every request.
- Add request correlation from TIA task/invocation to Group Gateway invocation and back.
- Attribute all usage to TIA even when shared provider capacity from another Google project is selected.
- Add an end-to-end contract test: TIA request → Group Gateway → Gemini free adapter → normalized response → TIA task result → usage ledger → Owner Dashboard read model.

Acceptance:
- TIA does not possess or expose Google provider keys.
- TIA can use the central model catalogue without knowing which provider project/key executed the request.
- A TIA invocation appears once in Group economics reporting under TIA and reconciles with the provider-side quota scope.
- Denied scope/classification/secret access fails closed and is auditable.

Dependencies: WP-A Gateway contract; WP-B attribution contract; accepted Foundation identity/authorization/audit contracts. Bounded non-production integration may proceed in parallel with Group gates where DEC-PROGRAM-001 allows; production integration remains after W7 and TIA production controls.

### WP-E — Portable MVP runtime, logs and deployment lifecycle

**Outcome:** same application/container and external service contracts can run in a developer preview environment and later on the approved production runtime without domain changes.

#### Current governing decision

The current repository records **Cloud Run as the approved initial runtime target** (ADR-003, referenced by PR #1481). The existing review explicitly says Railway is not selected, must not be configured or deployed, and would require a superseding decision plus a Railway-compatible workload-bootstrap identity adapter. This package does not silently supersede ADR-003.

#### Recommendation for the Owner to decide at the deployment gate

- **Preferred baseline:** keep Cloud Run as the first controlled integrated MVP runtime, because it is already the recorded target and has native resource types for HTTP services, run-to-completion jobs and background worker pools. It also integrates with Cloud Logging and Secret Manager.
- **Railway option:** evaluate only as an optional developer-preview / synthetic-data sandbox if the Owner wants ChatGPT-assisted log inspection and faster iteration. Do not use it for protected real TIA data, authoritative audit/recovery, production secrets or canonical persistence until its workload identity, permissions, network, recovery and cost boundaries are accepted.
- If Railway is chosen for an actual integrated MVP deployment, explicitly supersede/amend ADR-003 first and implement a Railway-compatible cryptographic workload bootstrap. Private networking or a project token alone is not a Foundation workload identity.
- Do not run two competing production stacks. Railway preview and Cloud Run controlled runtime, if both approved, must have clearly separate environments and data classifications.

Portability requirements for either host:
- Build one OCI/Docker image; host-specific settings live only in deployment configuration.
- Separate API and worker processes/commands; keep API stateless and persist state in Supabase PostgreSQL / accepted stores, not local container filesystem.
- Use explicit startup/shutdown hooks, SIGTERM drain, worker lease fencing, bounded concurrency and safe in-flight completion.
- Provide liveness, readiness and dependency health separately. Health endpoints reveal no secrets or tenant details.
- Use structured JSON logs with correlation ID, project ID, invocation ID, provider/model IDs, outcome and latency; never log prompts or secrets by default.
- Use environment-specific secret references; no credential values in Docker image or GitHub.
- Externalize scheduled jobs and migrations as explicit commands; only one migration runner may apply a version at a time.
- Implement deployment rollback, configuration versioning, startup validation, connection pool limits, request timeout and graceful degradation.
- Use the same health, worker, persistence, provider and acceptance tests on both hosts.

Railway-specific value and controls:
- Railway supports persistent services, separate workers/jobs, deployment health checks, structured logs, metrics and RailQL/API-based log queries; its docs also describe assistant/MCP log search.
- A Railway API token can grant account/workspace/project access. If the Owner later approves a Railway preview, prefer a narrowly scoped project/environment token and read-only log access for ChatGPT inspection; never use an account-wide token in a general agent context.
- Railway's deployment health check is a deployment activation check; it is not a substitute for continuous monitoring, application readiness, Foundation authorization or independent audit.
- No Railway service, GitHub autodeploy, token, paid plan, database or deployment is created by this work package.

Cloud Run-specific target:
- API: Cloud Run service.
- One-off migration/reconciliation/maintenance tasks: Cloud Run Jobs where appropriate.
- Persistent pull-driven worker processes: evaluate Cloud Run Worker Pools only after worker contract, minimum-instance/cost behavior, queue source and shutdown semantics are proven; otherwise use the accepted task/runtime primitive with an explicitly managed service/job.
- Logs: Cloud Logging; secrets: Secret Manager; images: Artifact Registry; deployment identity: least-privilege service account and workload identity.
- Keep the Cloud Run hosting project separate from Gemini quota projects where practical, so application hosting and AI provider quota/billing scopes remain independently attributable.

Acceptance:
- Same image passes smoke, health, shutdown, worker recovery and integration tests on the selected non-production host.
- Logs are queryable by correlation/invocation ID without exposing sensitive payloads.
- No state depends on local container disk.
- Deployment identity is cryptographically verified and exchanged for short-lived Foundation authorization; no trust is derived from network membership alone.
- Rollback and failed startup leave the previous healthy revision/service intact.

### WP-F — TIA is enabled by AI Group's company-creation capabilities

This is a progressive integration track, not a claim that all departments are production-ready:
- Company Factory / D07 coordinates TIA's company/project blueprint and required shared capabilities under AD-066.
- Design/brand service is consumed through the accepted D09/marketing/design capability interface when available; TIA supplies a brief and receives governed identity assets, not a separate design tool stack.
- AI Gateway is supplied centrally by the AI Group shared capability.
- Supabase PostgreSQL is the first TIA MVP persistence provider through the generic PostgreSQL adapter; no Supabase SDK in TIA domain code.
- Foundation provides identity, exact-scope authorization and audit.
- D03 provides approved research source/evidence capabilities; TIA links to D03 records rather than creating a duplicate source master.
- D06 Finance reviews cost, usage economics and business-case assumptions.
- Owner Dashboard surfaces TIA status and consumption using the relevant authorized read models.

Acceptance:
- TIA's blueprint identifies each required shared capability, owner, interface, data scope, status and acceptance evidence.
- A capability is shown as available only when its owner interface and applicable gate are accepted.
- No legal entity, external brand publication, domain purchase, paid service, or company launch is inferred from digital provisioning.

## 4. Milestones and owner-input requests

| Milestone | What engineering completes first | What will be requested from the Owner | Why it is needed |
|---|---|---|---|
| M0 — plan and contract reconciliation (this package) | **Complete:** package linked; PR #1481/#1482 and existing ledgers/dashboard reconciled against live main | **Nothing now** | Documentation and provider-neutral design proceeded without credentials |
| M1 — Gemini adapter ready | Adapter, tests, secret reference, project/quota registry and non-billable smoke-test harness | Provide/authorize one Google AI Studio API key through the approved secret channel; if multiple eligible Google projects are to be used, provide their project identifiers and confirm each is authorized | Live smoke test must prove actual free-tier eligibility, model availability and quota; do not paste keys into chat or GitHub |
| M2 — non-production hosting decision | Portable container, API/worker commands, health/logging and deployment manifest tested locally/CI | Choose/approve Railway preview or keep Cloud Run as first integrated runtime; if Railway, connect the Railway app with project-scoped access and approve any expected platform spend | Host connection/token is not needed until the deployable image and identity design are ready |
| M3 — Supabase integration ready | Exact migration manifest, same-connection UoW proof, RLS/exposure review, backups/restore and transaction conformance | Confirm the approved Supabase project/secret channel and authorize applying the reviewed migration when all gates pass | No database DDL or credential transfer before migration and rollback review |
| M4 — Cloud Run production candidate | W1/W7/TIA gates, service/worker topology, workload identity, Secret Manager, monitoring, backups, RTO/RPO and incident runbooks | Approve GCP project/region, billing boundary, service accounts/IAM, Secret Manager access, deployment identity and any paid resources | Production infrastructure/spend decision must be explicit |
| M5 — controlled production cutover | Full exact-head operational/security/performance/recovery acceptance and rollback rehearsal | Separate explicit production deployment/cutover and data-use approval | Passing CI or a non-production deploy is not production authorization |
| M6 — paid AI activation | Quality/cost benchmark, measured free-tier saturation, model/price/receipt validation, budget policy and paid fallback controls | Explicit paid provider/account/key and spend limit approval | No paid key, billing activation or automatic paid fallback before approval |

Credential handling rule: secrets must be entered directly into the selected provider's approved secret manager or connected secret-management interface. Do not send API keys, database passwords, Railway tokens, Google service-account private keys or OAuth client secrets in chat, source files, issues or PR descriptions.

## 5. Production-readiness items and when to introduce them

Do not front-load every production feature into the first preview. Introduce controls at the earliest point they become necessary:

**Before any real provider request**
- Secret resolution, model/API-surface allowlist, data-classification gate, bounded timeout, redaction, request correlation, quota-aware routing and no paid fallback.
- Verify Google Free Tier eligibility and model-specific quota for each provider project. A new API key in the same Google project does not add quota.

**Before any real TIA/business data leaves the Group boundary**
- Explicit data classification and provider terms/privacy review; approved processing purpose; minimize prompt/context; strip secrets and unnecessary personal data; approved region/retention/storage mode; auditable transfer and failure behavior.
- Free-tier availability is not equivalent to approval for confidential/restricted data.

**Before multi-instance/multi-worker use**
- Shared/durable quota reservation and cooldown where provider limits are global to a quota scope; atomicity/idempotency; distributed concurrency; lease fencing; restart and lost-commit tests.
- Process-local PR #1482 manager alone is insufficient.

**Before controlled MVP operation with real records**
- Accepted Foundation identity and exact-scope authorization; production persistence composition; migrations/rollback; same-connection transaction proof; audit append/read-back and UNKNOWN reconciliation; backups/restore; structured logs/metrics/alerts; incident owner/runbook; rate/connection limits; degraded mode.
- Preserve W0/W1/W2/W7 and TIA-specific gates.

**Before production launch**
- W0/W1/W2/W3/W4/W5/W6/W7 acceptance as required by canonical plan; TIA operational acceptance; production security review; independent audit/recovery failure-domain evidence; RTO/RPO and restore drill; performance/load/capacity and cost limits; secret rotation; vulnerability/dependency scanning; rollback/cutover rehearsal; incident/on-call ownership; privacy/legal/terms approvals; explicit Owner launch decision.

## 6. Current blockers and no-claims

- W0 remains ACTIVE / NOT CLOSED.
- W1 / Issue #521 remains OPEN / BLOCKING W2.
- W2 remains BLOCKED / NOT ACCEPTED.
- TIA production integration remains after accepted W7 under the canonical Master Execution Plan; bounded non-production product work may continue in parallel under DEC-PROGRAM-001.
- Issue #455 TIA production controls remain applicable.
- PR #1481 merged at 68c55cf0ebfa9da3bad5409a67c047a546b8958e (head f19a075ae4676bab56b368f7f38e4359fa6765c1). Exact-head Enterprise Batch run 49155047399 and Project Activity Ledger run 49179778571 succeeded. It records Supabase PostgreSQL as the first TIA MVP persistence target; no schema, data, credentials or deployment were changed.
- PR #1482 merged at bba08e0bda4e51d09faf21cb663a20f91dd95864 (head a160a36bfbc6068e78c08c4e43dc9db8a44421ff). Exact-head TIA Agent Runtime 49160037946, PostgreSQL Conformance 49160037939, Final Enterprise Batch 49160037901, W1 D05 AST Census 49160037900 and Project Activity Ledger 49175313869 succeeded. It adds per-model/per-quota-scope process-local pools and cooldowns; it does not implement a live Google adapter or distributed coordination.
- The current plan is not implementation completion. No Railway/GCP deployment, Google key, Supabase migration, paid service, provider activation, external data transfer or production cutover was performed.

## 7. Delivery and closeout rules

- Keep this work as one integrated package with dependency-safe internal commits/PRs; do not split each field or dashboard widget into an independent acceptance cycle.
- Run focused tests during development and one combined exact-head acceptance set at package boundaries.
- Update the Master Execution Plan, Phase Tracker and relevant operational gap matrix whenever implementation status changes.
- Record changed paths, exact SHAs, CI workflow IDs/results and unresolved conditions.
- A passing code test, connected plugin, provider catalogue entry, dashboard screen or successful preview deployment is not equivalent to production acceptance.
- Merge only after current-base review, required checks and repository protections pass. No production deploy follows automatically from merge.

---

## 8. External platform references reviewed

- Railway services / workers / jobs: https://docs.railway.com/build-deploy
- Railway observability and agent/MCP log search: https://docs.railway.com/observability/logs
- Railway public API and scoped token types: https://docs.railway.com/integrations/api
- Railway deployment health checks: https://docs.railway.com/deployments/healthchecks
- Cloud Run resource types (services, jobs, worker pools): https://docs.cloud.google.com/run/docs/overview/what-is-cloud-run
- Cloud Run structured logs: https://docs.cloud.google.com/run/docs/logging
- Cloud Run Secret Manager integration: https://docs.cloud.google.com/run/docs/configuring/jobs/secrets
- Gemini API rate limits: https://ai.google.dev/gemini-api/docs/rate-limits

---

**Decision summary:** Reuse existing AI Group/TIA adapters, registries, invocation and usage ledgers, Foundation audit/secret boundaries and Owner Dashboard. Start with one Gemini free-tier model in a shared Group pool, attribute usage to the requesting project, and build an economics read model over existing evidence. Keep Cloud Run as the currently approved runtime; evaluate Railway only as a separately approved non-production preview unless the Owner explicitly supersedes ADR-003. Production activation, paid use and launch remain separately gated.


### WP-A source-backed readiness reconciliation — 14 December 2026

The merged code and contracts were inspected on current main (5d94f4d08aacd030e5d86efe32e9d39d3a7842b4). The following gaps must be closed before a live Gemini adapter can be safely composed:

- ModelTarget does not yet carry provider account, provider project, quota-scope, API-surface or secret-reference identity.
- ModelExecutionTargetBinding does not bind those provider execution identities to the selected attempt.
- ModelRequest does not carry a trusted requesting_project_id; no Group consuming-project identity registry/contract was found in the inspected source. D03 ResearchProject.project_id is a research-workspace identifier and must not be repurposed as the requesting-project identity.
- ModelAdapter.generate receives only ModelRequest, while TIAFoundationSecretGateway.retrieve_for_adapter requires the trusted AgentExecutionContext to revalidate workload identity, exact Business scope and secret.read. The current adapter seam therefore has no proven JIT secret-resolution context bridge.
- ModelPoolKey correctly excludes API-key identity, but the provider-project-to-quota-scope mapping is not yet bound to the selected target/attempt.

Next WP-A engineering increment: define a provider-neutral, attempt-bound execution context that obtains requester identity from the trusted Foundation/workload boundary, binds provider account/project/quota/API surface and a logical secret reference, and permits JIT secret resolution without exposing credential material to task/model state. Reuse existing Foundation and model invocation/usage records; do not add a parallel project registry, AI ledger or scheduler without first proving the existing owner/SoR. Until this contract and deterministic tests pass, no Google key request or live provider smoke test is appropriate.

This work remains a non-production parallel track and does not displace the canonical W1/#521 source-to-sink priority or change W0–W7/TIA production gates.


### WP-A engineering checkpoint — trusted adapter execution-context bridge — 14 December 2026

Branch `tia/wp-a-execution-context-bridge-20261214` carries the first bounded implementation slice for the previously identified JIT secret-resolution seam:

- The provider-neutral `ModelAdapter.generate` contract now receives the validated `AgentExecutionContext` as a separate keyword-only argument, not as part of `ModelRequest`.
- `LLMRoleExecutor` passes the exact context it received from the execution service.
- `_TargetBoundAdapter` validates the context type and forwards it to the concrete provider adapter; `PooledModelAdapter` preserves the same context through pool admission.
- Focused runtime, provider-registry and model-pool tests assert context identity/forwarding. The adapter still receives no secret material through task/model request state.

This is an interface bridge only. It does **not** create a trusted requester-project identity, provider account/project/quota/API-surface binding, a Google adapter, a secret alias grant, or a production composition. It does not prove that an adapter has called `TIAFoundationSecretGateway`; concrete adapters must explicitly use the supplied context and the registered logical secret alias. No external credential, provider call, paid use, migration or deployment is authorized. PR #1516 merged as `8faa4a88fa60f908f549fac63ad713d47a8b25f4`; exact-head TIA Agent Runtime run #49323342209 passed 230 tests, Final Enterprise Batch run #49323341613 passed 1,054 tests with zero failures/errors/skips, W1 D05 AST Census run #49323341843 passed 4 tests, and Project Activity Ledger run #49323341533 succeeded. Phase gates are unchanged.


### WP-A engineering checkpoint — provider execution identity binding — 14 December 2026

Branch `tia/wp-a-provider-execution-identity-20261214` adds provider execution metadata to the existing model-target and attempt-binding contracts:

- `ModelTarget` now carries optional provider account and provider project identity plus the required execution trio: quota scope, API surface and logical secret-reference ID.
- Provider identity is validated as a complete execution trio; account/project identifiers remain provider-specific optional dimensions rather than falsely universal requirements.
- `ModelProviderAdapterRegistry.resolve` rejects FREE-tier external targets without quota scope, API surface and logical secret reference.
- `ModelExecutionTargetBinding` carries the same metadata into the selected adapter attempt; configuration identity hashes include it.
- The existing Owner model-configuration API and versioned configuration store preserve these fields. Historical snapshots without the new keys remain readable.
- `PooledModelAdapter` rejects a request whose bound quota scope differs from its configured `ModelPoolKey`.

The secret field is an opaque logical reference only; no secret value is accepted, stored or exposed. No credential, provider call, paid usage, schema migration or deployment is part of this increment. The project-consumer identity remains unresolved and is not substituted with D03 ResearchProject IDs. The concrete adapter/JIT gateway call remains to be implemented and tested.


PR #1517 merged as `2a4f51ad360a50b1d8c6d2648dad3f21e10f4048`. Exact-head validation on `a5333b1cb3a4e09c90f85e84150326246e0eeee2`: TIA Agent Runtime run #49325264572 **232 passed**; Final Enterprise Batch run #49325264901 **1,055 passed, 0 failures, 0 errors, 0 skipped**; W1 D05 AST Census run #49325264449 **4 passed**; Project Activity Ledger run #49325264499 succeeded. This closes only the provider identity metadata/binding slice. Requester-project identity, concrete JIT gateway use, adapter conformance and non-billable provider harness remain open.


### WP-A engineering checkpoint — Foundation JIT secret adapter decorator — 14 December 2026

Branch `tia/wp-a-foundation-jit-secret-adapter-20261214` adds `FoundationJITModelAdapter`, a provider-neutral decorator that:

- Requires an immutable target binding, a persisted invocation attempt ID and the exact trusted `AgentExecutionContext`.
- Resolves only the binding's registered logical secret alias through `TIAFoundationSecretGateway.retrieve_for_adapter` at invocation time.
- Rechecks that returned `SecretMaterial` is scoped to the task's exact Business.
- Passes `SecretMaterial` separately to a secret-aware provider adapter method; it is never copied into `ModelRequest`, task payload, prompt input or usage metadata.
- Rejects unknown aliases before the provider adapter is invoked.

The existing gateway remains authoritative for fresh Foundation workload authorization and the second explicit SecretAccessService policy gate. This decorator does not create a provider implementation or a secret grant. Tests use the existing in-memory secret store and fake Foundation authorizer only; no external vault, credential, provider network call, paid usage or deployment is involved. A real Google adapter and a non-billable provider transport harness remain future work.

 
PR #1518 merged as `e5f3a19e53dbb8eaadd870c30e3dd7a9c140d43f`. `FoundationJITModelAdapter` now requires the persisted attempt ID, immutable target binding and trusted `AgentExecutionContext`; it resolves the logical alias through `TIAFoundationSecretGateway`, checks exact Business scope and passes `SecretMaterial` separately to a secret-aware provider adapter method. The TIA Agent Runtime workflow now includes `tests.test_tia_foundation_secret_gateway`.

Exact-head evidence on `ccea8a17379915fd5b927f66af3e546f0b1e2b8b`: TIA Agent Runtime #49326802456 **241 passed**; Final Enterprise Batch #49326802462 **1,055 passed, 0 failures/errors/skips**; W1 D05 AST Census #49326802490 **4 passed**; Project Activity Ledger #49326802400 succeeded.

This closes the provider-neutral JIT secret-resolution decorator slice only. No concrete Google adapter, secret grant, live vault credential, external provider call, paid use, or production composition was added. Requester-project identity and non-billable provider transport conformance remain open.


### WP-A consumer identity disposition — 14 December 2026

**Approved under Owner-delegated interim decision-surrogate authority for the current TIA consumer:**

- TIA is the first Group operating Business. For current TIA model consumption, the requester identity is the exact `business_id` carried by the trusted `AgentExecutionContext.task.scope`.
- The routed runtime's existing model-usage reservation/outbox already records the exact Group/Company/Business scope. `ModelExecutionTargetBinding` now also carries `requesting_business_id` for the selected attempt, populated only from that trusted execution context.
- `FoundationJITModelAdapter` requires the binding's requester Business to match the trusted execution context before it resolves a secret alias. A mismatch is rejected before Foundation secret authorization or provider adapter entry.
- This requester Business identity is separate from provider account ID, provider project ID, quota scope, API surface and secret alias. It is not the provider's project/quota identity.
- No Group-wide consuming-project registry or separate TIA project record is introduced. D03 `ResearchProject.project_id` is not repurposed. If a future Business contains multiple independently attributed consuming projects, that future requirement needs an explicit Group identity contract/mapping before it is used.

This is a current-TIA Business-level attribution decision, not a claim that arbitrary project-level attribution is implemented for every future multi-project Business.

 
PR #1519 merged as `439130eb43ae1abe2199073ae7e3f477f6d276cf`. `ModelExecutionTargetBinding` now carries `requesting_business_id`, populated only from the trusted `AgentExecutionContext.task.scope.business_id`; the JIT adapter rejects any mismatch before secret lookup. This is the current TIA Business-level consumer attribution, not a general multi-project identity registry.

Exact-head `a1202f25490052c6890363e7fb523beb4e4bad1f`: TIA Agent Runtime #49328361906 **242 passed**; Final Enterprise Batch #49328361877 **1,055 passed, 0 failures/errors/skips**; W1 D05 AST Census #49328361931 **4 passed**; Project Activity Ledger #49328361843 succeeded.

The current TIA consumer identity is the trusted Business ID. Future separate projects inside a Business require a distinct approved Group identity/mapping contract. D03 ResearchProject IDs remain out of scope.

## WP-A concrete Gemini Interactions adapter — 14 December 2026

Delegated implementation decision `DEC-TIA-WPA-001` selects the current Gemini Interactions API (`gemini.interactions.create`) rather than the legacy `generateContent` surface for the new adapter. The implementation branch adds `GeminiInteractionsAdapter` for the approved default model `gemini-3.5-flash-lite`, stateless requests (`store=false`), exact Business-scoped Foundation JIT secret material, an injectable HTTP transport, optional `httpx` runtime extra, and deterministic tests. The advanced `gemini-3.6-flash` target remains a separate candidate; it is not enabled by this adapter and no fallback is introduced.

The focused TIA Agent Runtime workflow was updated to run `tests.test_tia_model_gemini_adapter`. The PR must provide exact-head CI evidence before this increment is accepted. This code does not provision a key, activate the provider, perform a live call, transfer real TIA data, enable paid usage, or compose the adapter into production runtime. `store=false` is provider-retention minimization, not permission to send restricted data.

The adapter normalizes 429 rate-limit responses separately from quota restrictions, maps 402 billing and 401/403 access failures distinctly, and preserves 5xx/transport/cancellation as uncertain outcomes. Provider usage metadata remains diagnostic; no authenticated usage receipt is emitted. Process-local pool coordination and all W0/W1/TIA production gates remain unchanged.

## WP-A Gemini adapter CI evidence — 14 December 2026

On code head `59b6926bac691b9e15c8ed8ced7010df7467894d` (PR #1520): TIA Agent Runtime workflow #49338230764 **SUCCESS — 253 tests passed**; Final Enterprise Batch #49338230669 **SUCCESS — 1,055 tests passed**; W1 D05 AST Census #49338230725 **SUCCESS**; Audit Witness Conformance #49338231054 **SUCCESS**; Project Activity Ledger #49338230701 **SUCCESS**. PostgreSQL Persistence Conformance #49338230797 **FAILED — 8 failed / 484 passed**, with stale/expired worker-attempt lease rejections in PostgreSQL discovery-tool and governed-workforce integration tests. This failure is outside the PR's changed code paths and is separately recorded on Issue #1358; it remains a real acceptance blocker and is not waived. Local test execution was unavailable because this environment could not resolve GitHub DNS for a clone. No live provider or production action occurred.

## WP-A Gemini routed registration — 14 December 2026

After PR #1520 merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`, the next bounded increment is being implemented on branch `tia/wp-a-gemini-registration-20261214`: a small composition helper that wraps `GeminiInteractionsAdapter` with the existing `FoundationJITModelAdapter` and returns an ordinary `ModelAdapterRegistration` for the existing `ModelProviderAdapterRegistry`. It creates no new registry, gateway, secret store, router, usage ledger or runtime. Its provider-readiness callback is mandatory and supplied by the trusted composition; the helper does not probe Google or retrieve secrets.

A routed-runtime test exercises the existing `RoutedLLMRoleExecutor`, model invocation ledger and Business-scoped usage guard using only a fake transport and synthetic JIT secret material. The discovery role already declares `secret.read`; the task must request it and Foundation must grant it in the actual runtime. No role capability is broadened by this increment. The test's fake gateway is not production authorization evidence; the existing `TIAFoundationSecretGateway` tests remain the authority for the real Foundation checks.

The prior PostgreSQL test-clock failure was corrected and merged in PR #1521 as `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`; exact-head PostgreSQL conformance passed 492/492. PR #1520 was refreshed on top of that merge and all exact-head gates passed: TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, W1 D05 AST Census, Audit Witness and Activity Ledger. PR #1520 then merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`.

Still not authorized or implemented: actual provider account/project/quota/secret alias values, active Google key, live provider call, production runtime composition, external data transfer, paid fallback or production launch. The next PR must keep provider readiness false until the exact project/model/quota eligibility and Owner-authorized secret grant are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 acceptance remain open.

## Data-classification constraint confirmed — 14 December 2026

The shipped `DEFAULT_PROMPTS` use `AgentPromptSpec.data_classification="business_confidential"` by default. The existing `ModelTarget` policy explicitly prohibits FREE-tier targets from `BUSINESS_CONFIDENTIAL` and `RESTRICTED` data. Therefore **the current default TIA agent prompts are not eligible to route to Gemini Free**. The adapter's routed-registration test now proves both sides: the default discovery prompt is rejected by the Free target, while a separate synthetic `INTERNAL`-only prompt can exercise the route with fake transport and fake secret material. This test does not alter or downgrade any shipped prompt.

Gemini Free remains a capability for explicitly approved PUBLIC/INTERNAL-only work after task data minimization and classification; it is not the default model path for real TIA business records. Any prompt/data reclassification requires its own evidence-backed review and must not be used to evade the Free-tier boundary. Provider activation and live data transfer remain disabled.

## WP-A implementation status after routed registration merge — 14 December 2026

Merged implementation:
- PR #1521 `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`: injects a timezone-aware clock into `PostgreSQLAgentTaskStore` (runtime default remains UTC wall clock) and fixes deterministic lease validation in integration tests. PostgreSQL conformance passed 492/492; wider Issue #1358 remains open.
- PR #1520 `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`: concrete Gemini Interactions adapter for `gemini-3.5-flash-lite`, stateless `store=false`, Foundation JIT secret boundary, optional httpx transport and deterministic tests. Refreshed pre-merge gates passed TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, D05 Census, Audit Witness and Activity Ledger.
- PR #1522 `7b517cb47c0d3eba5e78cfd62be4317201702378`: composition helper returns a `ModelAdapterRegistration` wrapping the existing `FoundationJITModelAdapter`; routed synthetic test through `RoutedLLMRoleExecutor`, invocation ledger and Business usage guard. TIA Agent Runtime passed 255, Final Enterprise Batch 1,055, D05 Census and Activity Ledger passed.

**Critical routing constraint:** the shipped `DEFAULT_PROMPTS` use `business_confidential` by default. Existing ModelTarget policy forbids FREE-tier targets from `business_confidential` and `restricted` data. The routed registration test confirms the default discovery prompt is rejected; only a separate synthetic `internal` prompt is used for the fake invocation. No shipped prompt classification was changed, and no default TIA role is eligible for Gemini Free today.

Still not configured or authorized: real provider account/project/quota values, active Business-scoped secret grant, verified project/model Free-tier eligibility and production readiness callback. No live key, live provider call, real data transfer, paid fallback or production composition has occurred. The next work is to define the exact target/readiness configuration only after those prerequisites are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 remain open; no launch acceptance is implied.


---

## Operational MVP reality check and execution reorientation — 20 December 2026

**Purpose:** distinguish the approved semi-production MVP target from what is actually operational today, and prevent further progress reporting from treating domain models, fake-provider tests or planning-only workflows as live commercial capability.

### 1. Target remains unchanged

The intended MVP is a **controlled, semi-production operating slice** that uses eligible external free-tier integrations first, preserves a path to later trial/paid tiers only through separate approval, and demonstrates a real TIA commercial workflow. It is not satisfied by provider-neutral interfaces, synthetic tests or a repository that merely contains adapters.

This note does not authorize any specific provider account, credential, secret grant, external data transfer, paid usage, production deployment or release. Existing Owner-reserved decisions and W0–W7 gates remain in force.

### 2. Evidence-based status at main `228c7a58de5d6b9ec51a654a013e0bb0c20e0369`

| Capability | Implemented evidence | What is still not demonstrated |
|---|---|---|
| Gemini Free model adapter | Concrete Gemini Interactions adapter, provider-neutral registration and JIT secret decorator are in the repository with deterministic fake-transport tests | No authorized live provider account/project/quota binding, active secret grant, live provider invocation or production composition |
| Free-tier data eligibility | Model policy rejects FREE targets for BUSINESS_CONFIDENTIAL and RESTRICTED data; tests preserve that restriction | Default TIA prompts are BUSINESS_CONFIDENTIAL and therefore are not eligible for Gemini Free. Only a separately classified PUBLIC/INTERNAL synthetic prompt has been exercised |
| TIA commercial intake | WP-1 product identity, WP-2 capability assertions and WP-3 capability-led intake/review domain models exist | Several of these compositions are pure in-memory domain paths; no complete persistent manufacturer registration/update journey is proven |
| Buyer research | Four-layer planning-only buyer research plan exists for explicit supplier-led signals | Plans remain blocked; tasks are DRAFT/non-executable; no D03 source IDs are selected and no external buyer research is performed |
| Research evidence | Exact-source D03 provenance adapters exist for discovery candidates, capability evidence and intake source evidence | They consume an authorized D03 page; they do not themselves select sources, retrieve websites, crawl, search or verify a supplier |
| Persistence and runtime | PostgreSQL repositories/migrations and durable task/claim/supervisor components exist in bounded areas | No complete accepted TIA runtime composition/cutover or production recovery proof; W1 #521 and DB2-L #1358 remain open |
| Production control | Reference identity, authorization, audit, approval and recovery contracts/tests exist | TIA production issue #455 remains open; production database, workload credential lifecycle, durable audit anchoring, provider receipt trust and recovery operations are not accepted |

**Interpretation:** the current repository is a substantial reference implementation and domain/test foundation. It is not yet the agreed semi-production MVP. “Adapter implemented”, “planning completed”, “test passed” and “production integration operational” must be reported as different states.

### 3. Mandatory free-tier constraint

Free-tier use is a cost strategy, not an exemption from data classification, authorization, reliability or provider terms.

- Gemini Free is currently eligible only for explicitly permitted PUBLIC/INTERNAL tasks under the existing model policy; BUSINESS_CONFIDENTIAL and RESTRICTED remain prohibited.
- Do not downgrade or relabel real commercial records to make them eligible for a free model.
- No paid fallback or automatic billing.
- Use public or synthetic data for any initial external-provider proof until the applicable data-transfer and secret grants are explicitly authorized.
- A successful fake-transport test is not a live integration test.

### 4. Execution reorientation: prioritize one real vertical slice

The next engineering priority is to compose existing components into one bounded, observable commercial journey, not to add more isolated domain models.

**Proposed vertical-slice sequence (within existing approved workstreams):**

1. **Intake:** accept one explicit TradeRequest or supplier-led TIAIntakeSignal and exact WP-1 product identity; preserve unknown fields and hypotheses.
2. **Research execution:** use the accepted D03 source-selection/retrieval contract and an authorized free-tier/public source integration; capture exact source URLs, timestamps, page completeness and source status.
3. **Evidence review:** connect source evidence to the exact candidate, product/capability claim and scope; preserve contradictions, missing evidence and stale claims.
4. **Commercial output:** produce a reviewable buyer/supplier shortlist and a structured report that distinguishes lead, potential interest, documented demand, verified request and actual order.
5. **Continuity:** persist the case and its task/evidence states through the accepted TIA/Foundation stores, support restart/resume and preserve audit/idempotency/unknown-outcome semantics.
6. **Human decision:** present qualification gaps, technical-fit limitations and risks for human disposition. No automatic outreach, quote, bid or commitment.

The fourth GRP manufacturer fixture is a parallel synthetic test of supplier-led intake and buyer-plan composition only; it does not claim this vertical slice is operational.

### 5. Stop/go criteria for calling the MVP semi-production

Do not use the label “semi-production MVP” until there is exact-head evidence of all applicable items below:

- At least one authorized external free-tier integration has completed a real, non-billable or explicitly free-tier invocation through the actual TIA runtime—not only a fake transport.
- The integration is bound to the correct requester Business, provider project/quota scope and logical secret reference, with least-privilege JIT secret access and redaction.
- At least one complete public/synthetic commercial research case has run through intake, source retrieval, evidence capture/review and a human-reviewable output.
- The case is durably persisted, restartable and resumable without duplicate or blind replay.
- Provider quota/rate-limit, timeout/unknown outcome, source failure, missing evidence and partial-result behavior are observable and tested.
- The data classification and purpose of every external transfer are explicit; no BUSINESS_CONFIDENTIAL or RESTRICTED data is sent to a Free target.
- The applicable W1, D03, D05, DB2-L and TIA production controls are accepted for the specific environment and activity.

Until these conditions are met, report the state as **reference implementation / non-production integration testing / planning-only**, as applicable.

### 6. Management rule

Pause new domain-only increments unless they close a demonstrated vertical-slice gap or a material correctness/security issue. Keep the original three trade scenarios on their current acceptance path and use the GRP manufacturer scenario as a parallel fourth fixture. Report progress by demonstrated operating capability and exact evidence, not PR count, document count or unit-test volume.
