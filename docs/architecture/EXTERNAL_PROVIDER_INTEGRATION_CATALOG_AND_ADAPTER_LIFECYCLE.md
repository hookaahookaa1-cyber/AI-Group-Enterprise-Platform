# External Provider Integration Catalog & Adapter Lifecycle

**Document type:** Group-wide implementation requirement and integration design baseline  
**Status:** Proposed implementation specification under approved DEC-ARCH-002  
**Scope:** AI Group shared platform and all nine central departments; reusable by every Group Company/Business, including TIA  
**Owner direction:** Every department must be able to discover, evaluate, connect, test, activate, replace, pause and retire external capabilities through governed, replaceable integrations.  
**Architecture authority:** DEC-ARCH-002 — Provider-Agnostic, Pluggable & Replaceable Architecture  
**Execution parent:** Issue #510 / AI Group W0–W7; canonical sequence remains `docs/implementation/MASTER_EXECUTION_PLAN.md`.

## 1. Purpose

AI Group must not be limited to the capabilities implemented natively in its own code. Each department must be able to use suitable external capabilities supplied by:

- Open-source projects that are self-hosted or externally hosted.
- Commercial SaaS products and paid APIs.
- Public/free APIs and free-tier services.
- Internal Group services and reusable shared engines.
- Human/manual fallback processes where no suitable integration exists.

The platform owns the workflow, canonical data, permissions, approvals, audit trail and provider-selection policy. External providers supply replaceable capabilities behind platform-owned contracts.

This is a required part of completing the AI Group enterprise engine, not an optional future enhancement and not a reason to rewrite the architecture. It implements the already-approved DEC-ARCH-002 direction.

## 2. Core requirement

For every approved departmental P0 capability and every later adopted P1/P2 capability:

1. Identify the business task and required capability before selecting a product.
2. Identify suitable open-source, free/API and paid provider candidates.
3. Assess functional fit, API maturity, authentication, quotas, rate limits, data handling, privacy, security, licensing/terms, cost, portability, support and exit path.
4. Define a stable, versioned AI Group contract for the capability.
5. Implement provider-specific behavior only inside a dedicated adapter.
6. Run the same applicable capability conformance suite against every candidate adapter.
7. Make the provider selectable through validated configuration and policy, not code edits to departmental business logic.
8. Permit an authorized operator to disable, pause, replace or roll back an adapter without rewriting the department workflow.
9. Preserve canonical Group/Company/Business data, task state, evidence provenance, permissions and audit history during provider changes.
10. Keep a manual, local or approved alternate path where feasible; otherwise expose an explicit unavailable/degraded state.

A provider is not considered compatible merely because it has an API or passes a health check. It must pass the relevant functional conformance and security/operational gates.

## 3. Shared architecture

The required integration path is:

`Department workflow / Agent` → `Group capability contract` → `Provider registry and policy router` → `Selected adapter` → `External API / self-hosted tool / internal service`

Cross-cutting components:

- **Capability Catalog:** what the business needs, owner, inputs/outputs, required/optional behavior and acceptance criteria.
- **Provider Pool Registry:** provider identity, service/capability, adapter and contract versions, environment, account/project reference, secret reference, declared capabilities, limits, health/readiness, data constraints, cost/quota, priority, status and verification date.
- **Adapter Registry:** installed adapter, supported contract versions, capabilities, configuration schema, conformance status and lifecycle state.
- **Policy Router:** selects only an eligible adapter according to task class, required capabilities, data classification, company/business scope, permissions, provider health, quota, rate limits, latency, quality and approved cost policy.
- **Conformance Harness:** executes the shared test suite for the relevant capability contract against fakes/sandboxes and, when authorized, provider test environments.
- **Credential/Secret Boundary:** resolves approved secret references at runtime; secrets never enter source code, prompts, logs or ordinary configuration.
- **Audit and Usage:** records provider/adapter/contract/config revision, routing reason, result class, latency, quota/cost where known, retries and switching events without logging secrets or sensitive payloads.
- **Operations Controls:** configure, validate, test, activate, pause, drain, switch, roll back and retire adapters under role/approval controls.

Departmental business logic must not import vendor SDKs or depend on provider-specific response schemas.

## 4. Dynamic provider lifecycle

The standard lifecycle is:

1. **Discovered** — candidate found by departmental owner or D03 research.
2. **Assessed** — capability fit, license/terms, API, privacy, security, data residency, cost, limits and portability reviewed.
3. **Specified** — Group contract, adapter boundary, permissions, data mapping, failure semantics and tests defined.
4. **Implemented** — adapter exists behind the contract; provider is not thereby activated.
5. **Conformance-tested** — shared capability test suite passes, including positive and negative cases.
6. **Sandbox-verified** — provider test account or isolated self-hosted environment is verified where available.
7. **Approved** — required departmental, Technology, Legal, Finance, Security and Owner approvals are recorded according to risk and authority.
8. **Configured** — validated non-secret configuration and approved secret references are present.
9. **Ready** — authentication, functional readiness, quota and policy checks pass.
10. **Active** — explicitly enabled for the permitted environment and task scopes.
11. **Paused / Degraded** — disabled for new work or restricted after failure, quota, security or policy events.
12. **Replaced / Rolled back** — another compatible adapter is selected through a controlled, audited change.
13. **Retired** — credentials revoked through the approved secret process, data exported/retained as required, and adapter removed from active routing.

Configuration changes must be versioned and validated. A candidate must not become active merely because it was installed or configured.

## 5. Standard compatibility test suite

The phrase “test once” means one reusable, standardized conformance harness per capability contract—not one superficial test. Every adapter for the same capability runs the same relevant suite.

Minimum test families:

- Contract/schema and version compatibility.
- Required capability declaration; explicit rejection of unsupported optional/required features.
- Authentication success, expiry, revocation and insufficient-scope denial.
- Company/Business isolation and least-privilege enforcement.
- Valid request/response mapping and canonical output correctness.
- Missing, malformed, duplicated, conflicting and oversized responses.
- Timeout, network failure, provider outage and cancellation.
- Rate limiting, quota exhaustion, retry/backoff and idempotency.
- Partial success, ambiguous outcome and reconciliation.
- Data classification, redaction, retention and export behavior.
- Cost/usage accounting and hard limits where applicable.
- Health versus functional readiness distinction.
- Pause, switch, in-flight work handling, rollback and degraded-mode behavior.
- Audit completeness without secrets or sensitive payload leakage.

Provider-specific extensions are permitted, but they do not replace the shared contract suite. A passing fake-based test is reference evidence only; sandbox and production evidence remain separate.

## 6. Department integration coverage

The Capability Catalog must contain an integration matrix for all nine departments. The examples below are candidate capability families, not approved vendor selections.

| Department | Required integration families (examples) |
|---|---|
| D01 Operations & Organizational Management | Workflow/BPM, project/task management, calendars/meetings, service desk, reporting/BI, process analytics, notifications |
| D02 Technology & AI Systems | Git/source control, CI/CD, code quality/security scanning, API testing, runtime/hosting, databases, queues, observability, secrets and infrastructure |
| D03 AI Research, Innovation & Technology Intelligence | Search/research sources, vendor/product discovery, model registries, benchmark/evaluation tools, experiment tracking and technical intelligence |
| D04 Learning, Development & Knowledge Management | Document/content management, object storage, OCR/parsing, search/vector retrieval, knowledge bases, LMS and authoring |
| D05 Legal & Governance | Legal/regulatory research sources, contract/document management, obligation/compliance calendars, policy/e-signature services where approved |
| D06 Finance & Administration | Accounting/ERP, invoicing, banking/payment data, FX/tax sources, expense/procurement and reconciliation; all live financial actions remain separately approved |
| D07 Strategy & Business Development | Market/competitor data, company intelligence, CRM/pipeline, business intelligence, financial/market datasets and venture research |
| D08 Marketing & Communications | Meta/Facebook/Instagram and other channel APIs, social publishing/scheduling, creative image/video generation, ad platforms, analytics, CRM/leads, email marketing and campaign automation |
| D09 HR & Talent Management | HRIS, recruitment/ATS, learning systems, skills/assessment tools, scheduling and workforce analytics, subject to strict HR privacy boundaries |

The matrix must identify for each capability: accountable department, business workflow, required inputs/outputs, system-of-record owner, candidate providers, open-source/self-hosted alternative, API type, required scopes, data class, cost model, quotas, test environment, adapter status, conformance evidence, approval status, fallback, switching class and exit plan.

## 7. Shared once, reused across companies

- Implement each cross-company connector or capability adapter once where the underlying service and contract are genuinely shared.
- Allow Company/Business-specific provider accounts, credentials, configuration, branding, policies, quotas and data scopes.
- Enforce exact Group/Company/Business scope on every invocation and prevent cross-company data leakage.
- A department may consume shared Group services but remains owner of its domain workflow and domain records.
- Do not create duplicate CRM, notification, storage, task, identity or audit systems merely because another company needs the same function.
- If a company requires a different provider, select a different adapter/configuration behind the same approved contract where compatible.


## 7A. Shared Core, reusable capability packs and company-specific modules

The nine central departments remain **general Group-wide departments**. They define ownership, governance and common workflows; they are not required to contain every industry-specific specialty. Do not add a new central department or enlarge the Shared Core merely because one company needs a specialist function.

Classify every capability before implementation:

1. **Shared Core capability** — a foundational service genuinely needed across multiple companies, such as identity and access, approvals, workflow orchestration, document/knowledge services, notifications, audit, reporting, provider routing and common data exchange. Build it once and reuse it with strict Company/Business isolation.
2. **Reusable specialized capability pack** — a specialist toolset that may be needed by more than one company but is not part of the universal Core. Examples include engineering/design (CAD), computer-aided engineering (CAE), simulation and analysis, product lifecycle management (PLM), computer-aided manufacturing (CAM), advanced marketing, or specialist research. Keep each pack modular and opt-in; connect external software through capability contracts and replaceable adapters.
3. **Company-specific module or service** — a capability whose workflow, data and operating rules belong to one company's business model. Build and operate it within that company boundary. It may expose an explicitly governed service to other companies when reuse is justified, without exposing its private records or allowing cross-company access.

**Examples and placement:**
- CAD/CAE/PLM/CAM software APIs and engineering analysis/simulation tools belong in an Engineering & Manufacturing capability pack, not automatically in the Shared Core or as a tenth central department. A company that needs engineering activates the pack and selects compatible adapters.
- TIA's freight, shipping, port, cargo-handling and logistics workflows begin as TIA-specific business capabilities because they serve TIA's commercial activity. If another company later needs the same capability, first assess whether it should consume an approved TIA service or whether the reusable domain engine should be extracted into a shared specialized Logistics capability pack. Do not duplicate the engine, and do not make unrelated companies depend on TIA's private business data.
- A capability used by two or more companies is not automatically a Core capability. Reuse alone is insufficient; Core placement requires that it is foundational and broadly applicable. Otherwise keep it as a reusable pack or governed company service.

**Required decision record for every new capability:** classify it as Core / reusable pack / company-specific; identify its business owner and consuming companies; state why the placement is appropriate; define its contract and data boundary; identify candidate open-source, free/API and paid providers; record adapter/conformance evidence, permissions, cost and approval gates; and document the reuse or extraction path if demand expands.

The Company Factory must provision only the capabilities selected for that company. It must not install every specialist pack by default. All three levels use the same provider-neutral integration lifecycle, conformance harness, credential boundary, audit and operational controls defined in this document.

## 8. Provider selection and safety rules

- Open-source does not automatically mean safe, maintained, license-compatible or free to operate.
- Paid provider use, subscriptions, procurement, billing commitments and paid fallback require explicit Owner approval.
- Live credentials, external data transfer, production activation, privilege changes and production cutover require the applicable approvals.
- Do not send confidential, personal, HR, legal or commercially sensitive data to a candidate until data-processing, privacy, security and authorization gates are satisfied.
- Never automatically fall back to a paid provider.
- Do not silently downgrade required capabilities or change task semantics during fallback.
- When no compatible provider is available, fail closed for correctness/security-critical work or use an explicitly approved degraded/manual path.
- Provider selection is not a commitment to support every provider or run multiple providers simultaneously.
- Preserve vendor-neutral domain records and export/exit capability.

## 9. Execution timing within W0–W7

This work is dependency-ordered and must not bypass the current W1 blocker.

| Stage | Required work |
|---|---|
| **Now / W1** | Preserve DEC-ARCH-002; keep this document as the approved-direction implementation specification. No live provider activation is implied. |
| **W2 — shared execution contracts** | Ensure the canonical task/execution/tool contracts can reference capability IDs, provider/adapter versions, permissions, data classification, evaluation suite and execution evidence without embedding vendor-specific schemas. |
| **W3 — departmental P0 capability completion** | For every D01–D09 P0 workflow, define the required external/internal capabilities and create the first integration matrix entries. Specify shared contracts and Tool Manifests. |
| **W4 — Company Factory** | Ensure new companies inherit reusable shared integration capabilities with isolated Company/Business configuration and no automatic credentials or paid activation. |
| **W5 — cross-department workflows** | Implement and test the adapters needed by accepted P0 scenarios. Demonstrate at least one provider replacement/configuration switch for a representative capability, using fakes or approved sandbox providers. |
| **W6 — operational/security acceptance** | Complete provider onboarding gates, secret handling, quotas/cost controls, monitoring, incident response, data export, switching/rollback and operational runbooks for integrations required by the accepted Group operating scope. |
| **W7 — Group acceptance** | The Owner acceptance package must show each P0 workflow's integration disposition: tested adapter, approved internal capability, documented manual fallback, or explicit accepted gap. No P0 workflow may be represented as operationally complete merely because its adapter interface exists. |
| **After W7 — TIA production integration** | Add TIA-specific commercial sources and outbound channels through the same Group contracts and approval controls. |
| **After Group baseline / controlled expansion** | Add optional P1/P2/P3 integrations based on measured business value. Advanced autonomous social publishing and paid marketing automation are not silently promoted into W7 blockers unless the approved business scope makes them necessary. |

No arbitrary calendar date is assigned. The work is scheduled by dependency and acceptance gate, not by an invented month or sprint.

## 10. Minimum acceptance criteria

The integration capability is accepted only when:

1. All nine departments have a traceable integration matrix.
2. Every P0 workflow identifies required providers/capabilities, an internal implementation or an explicit manual fallback.
3. Shared capability contracts and adapter lifecycle are versioned and provider-neutral.
4. Every adopted adapter passes its shared conformance suite and relevant security tests.
5. Provider selection, pause, replacement and rollback are configuration/policy-driven and audited.
6. Company/Business isolation, permissions, approval and secret boundaries are tested.
7. Cost, quota, rate-limit, usage and paid-fallback controls are enforced.
8. Data portability, exit path and provider-specific limitations are documented.
9. W5 cross-department scenarios exercise the required integrations end-to-end.
10. W6 operational evidence and W7 Owner acceptance explicitly cover the integration disposition.
11. No paid service, production credential, external data transfer or production activation occurs without the required approval.

## 11. Required deliverables

- Nine-department Integration Matrix.
- Provider/Service Candidate Catalog with dated evaluation scorecards.
- Capability Contract and Adapter Manifest schemas.
- Provider Pool Registry and Adapter Registry requirements.
- Reusable Conformance Test Suite per capability contract.
- Configuration/policy routing, activation and rollback design.
- Credential/secret reference and access-control mapping.
- Per-provider runbook, cost/quota profile, data/exit plan and approval record.
- W5 cross-department integration evidence and W6/W7 acceptance evidence.

## 12. Relationship to existing project documents

- **DEC-ARCH-002** is the approved architectural decision and remains authoritative.
- **DEPARTMENTAL_CAPABILITY_REGISTER.md** defines the department capability families; this document adds the mandatory external/internal provider integration dimension.
- **ENTERPRISE_CAPABILITY_IMPLEMENTATION_ROADMAP.md** defines the dependency order and Workstream E provider/tool evaluation; this document makes its integration lifecycle and acceptance criteria explicit.
- **MASTER_EXECUTION_PLAN.md** remains the canonical execution sequence and must link this document.
- This document does not authorize a vendor, subscription, credential, data transfer, production deployment, live account action or external commitment.
