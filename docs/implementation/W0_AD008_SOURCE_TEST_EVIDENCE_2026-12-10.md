# W0 AD-008 — Business Applications & Functional Systems: source/test evidence

**Architecture:** AD-008 — Unified Business Application & Functional Systems Architecture.  
**Source baseline:** `main` at `102098cbea49d5de221d1b7fc96add448fb41506`.  
**Inspection date:** 10 December 2026.  
**Disposition:** PARTIALLY IMPLEMENTED — bounded reference applications and composition seams; enterprise-wide functional-system acceptance remains OPEN.

## 1. Scope and evidence boundary

This is a bounded source/test crosswalk for AD-008. It is not a full route, deployment, data, or operational census, and it does not establish that every departmental P0 capability is complete. The architecture catalogue, W0 register, Departmental Capability Audit/Findings, DOS documents and approved W3/W5/W7 gates remain controlling.

## 2. Source evidence

| Source | Inspected behavior | What it establishes | What it does not establish |
|---|---|---|---|
| `src/group_operating_systems/catalog/catalog.py` (blob `ed5074e58c0e75f8773acba25e1f79bd833607fb`) | Immutable `DepartmentCapabilityCatalog`; indexes service/task/prompt/tool/evaluation definitions by stable or exact-version keys; cross-validates department and scope policy, contracts, role, tool/permission allowlists, capability, approval policy and approved dependency states. | Declarative cross-reference and policy-ceiling validation for a supplied catalogue. | Persistence, populated/approved catalogues for all departments, runtime execution, Foundation authorization, or actual tool adapter availability. The module explicitly says Foundation remains the authority for identity, grants, approvals and tool invocation. |
| `src/ai_group_api/app.py` (blob `87a9c4745f31a88dee76e5039c49e6423226cc4c`) | Injected FastAPI factory; checks shared Foundation composition for TIA; mounts optional model, Company Factory and TIA routes only when services are injected; exposes liveness/readiness. | Explicit API composition seams and some fail-fast dependency checks. | That optional services are supplied in a deployed composition, that every route is registered, or that all routes have complete end-to-end identity/scope/audit tests. Default `app = create_app()` mounts only the default boundary. |
| `src/group_operating_systems/` | Departmental domain packages exist for multiple operating systems, including tasks, meetings, finance, knowledge, research, legal, strategy, HR, marketing, mobile and reports. | A modular Group OS reference codebase exists and is not a single undifferentiated application. | Complete P0 service coverage, active department catalogues, production adapters, or complete end-to-end department operation. |
| `tests/run_enterprise_department_acceptance.py` (blob `d59141a66988e59e3dbebf393be08abc900afb6e`) | The canonical D01–D09 runner explicitly loads departmental and shared modules, including `test_department_capability_catalog`, `test_group_operating_systems_architecture`, `test_group_operating_systems_integration`, D01 workflow modules, and selected D07 API modules. | The repository has a consolidated departmental regression suite and named reference tests. | The runner's module list is not itself a test result; nor does it prove every AD-008 requirement, all routes, all P0 scenarios, or production behavior. |
| `tests/test_department_capability_catalog.py` (blob `0b4e524e220ca370b9fa1828205049287112736d`) | Validates exact version resolution, duplicate rejection, service/task/prompt/tool/evaluation compatibility, tool and permission ceilings, human approval policy, and approved dependency states. | Focused catalog validation tests exist. | Production activation or all-department catalogue completeness. |
| `tests/test_group_operating_systems_architecture.py` (blob `33ef1ce24a1638b56a644fb0befaefd561b218ce`) | Guards module size, provider-framework separation, SQLite confinement to repository adapters, and a small legacy facade. | Architectural modularity constraints are executable. | Business workflow completeness or production integration. |
| `tests/test_group_operating_systems_integration.py` (blob `c4e81fe2d30659914145de395f3b23f4c29051e0`) | A synthetic SQLite integration flow links task lifecycle, performance, reporting, meetings, knowledge, finance and mobile read-model components. Its module docstring explicitly limits the test to domain/persistence composition. | A bounded cross-domain reference composition test exists. | Production authorization, identity transport, hosting, all-company isolation, all departments, or operational acceptance. |
| `tests/test_api_venture_intake.py` (blob `cc81a21cd37ad1836c394e1ded2ba7a615f0adba`) and `tests/test_api_company_blueprints.py` (blob `cd0805259448ccf562298f9b7f691f77c555535b`) | Exercise opt-in D07 API routes with synthetic Foundation/session/CSRF fixtures; blueprint tests assert draft creation does not provision a company, create a legal entity, grant permissions or authorize launch. | Selected route-registration, session/CSRF and bounded Owner-gated reference behavior. | Complete API route coverage, production session/permission composition, Owner/VP dashboards or deployed application behavior. |

## 3. Existing limitations and open acceptance

1. **Departmental P0 coverage:** The repository contains multiple departmental packages, but this evidence does not map every P0 requirement to an approved service/task/prompt/tool/evaluation package and an accepted end-to-end scenario.
2. **Catalogue activation:** The catalogue validates supplied definitions; it does not prove all nine department catalogues are populated, approved or bound to executable adapters. The Departmental Capability Audit/Findings records D01 seed entries as Draft and the current adapter builder as non-active for those seeds.
3. **API composition:** `create_app` is dependency-injected. Optional route seams are not proof of a complete configured application or production deployment. Route-specific tests cover selected D07 workflows, not every route or department.
4. **Authorization and audit:** The API factory's Foundation dependency checks and selected route tests do not establish complete per-operation authorization, exact Company/Business isolation, durable audit acknowledgement or W1 conformance across every service boundary.
5. **Executive surfaces:** Current API/frontend/dashboard references do not establish a complete responsive Owner and VP Command Center, shared human task inbox, live secure identity, notifications and approval experience.
6. **Commercial outcomes:** Synthetic reference tests do not establish end-to-end real business outcomes or production operation.

## 4. Exact-head CI evidence status

The source baseline and runner were inspected, but no new AD-008-specific test command was executed during this source inventory. Existing historical PR CI results must not be attributed to this evidence slice unless the exact tested head and executed modules are separately verified. The new documentation PR's CI result will be recorded only after its exact head completes.

## 5. Dependency-safe next actions

- W0: complete the requirement-to-source/test mapping for each AD-008 P0 capability and record explicit PRESENT / PARTIAL / ABSENT / UNKNOWN dispositions.
- W1: preserve Foundation identity, exact-scope authorization, append/acknowledgement and producer mapping as prerequisites; do not infer new permissions or bypass application services.
- W3: build the department-by-department P0 acceptance matrix and identify active internal/manual/adapter dispositions.
- W5: test cross-department workflows and company-isolation negative cases using accepted scenarios.
- W6: prove deployment, monitoring, incident response, backup/restore and operational runbooks.
- W7: obtain explicit Owner acceptance based on evidence. No AD-008 or W0 closure is claimed here.

**Safety boundary:** Documentation/source inspection only. No runtime, schema, API, permission, credential, provider, deployment, paid service, production or external-business behavior changed. No new department, architecture ID, phase, parallel application catalogue or duplicate system of record is introduced.
