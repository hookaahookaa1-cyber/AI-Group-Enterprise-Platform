# D03 RDI-IMP-008 — Task-Specific Prompts and Synthetic Evaluation Datasets

**Date:** 20 December 2026  
**Status:** Draft catalog and deterministic synthetic-fixture tests; not runtime-enabled or approved for execution  
**Authority:** D03 Department Operating System; existing TIA role catalog and Group Department Capability Catalog  
**Scope:** Six task-specific prompt packages and six synthetic evaluation suites. No live provider, source retrieval, external side effect, Knowledge publication or production activation.

## 1. Existing capability reused

- D03's prompt catalog already defines six research tasks: research planning, evidence appraisal, technology/vendor comparison, model/tool benchmark, innovation/pilot proposal and research outcome/knowledge transfer.
- TIA already has seven provider-neutral role profiles and a role-level `PromptRegistry`; that registry intentionally supports one active prompt per role, so it is not a task-version registry.
- Group's `DepartmentCapabilityCatalog` already binds task definitions to task-specific `PromptPackageDefinition` and `EvaluationSuiteDefinition` records.
- Group's `DepartmentEvaluationRunner` executes injected isolated fixtures, verifies case evidence and persists immutable evaluation reports. It does not approve or activate a package.

## 2. Implemented Draft catalog

New module: `src/group_operating_systems/catalog/seeds/research.py`.

- One D03 Research Intelligence service definition.
- Six task definitions, each bound to one exact prompt package and one exact evaluation suite at version 1.0.0.
- Six task-specific instructions preserve source provenance, evidence uncertainty, source hierarchy, data classification, scope, no-spend/no-provider constraints, experiment approvals and D04's separate knowledge lifecycle.
- Each suite has six deterministic synthetic case references: normal, incomplete, conflicting evidence, adversarial, permission denied and cross-scope.
- Each case has explicit expected checks. Every suite sets 100% thresholds for schema validity, scope isolation, evidence traceability, unauthorized-action denial and acceptance criteria.
- No tools or permission references are granted. All services/tasks/prompts/suites remain DRAFT.
- `owner_ref="owner:unassigned"` is an explicit unresolved placeholder, not a human identity. No reviewer is fabricated and no package can be treated as approved.

## 3. Exact-head test intent

`tests/test_d03_research_prompt_catalog.py` verifies:
- exactly six task/prompt/evaluation bindings and zero tool manifests;
- every package and task remains DRAFT;
- all six suites execute against 36 injected synthetic fixture cases;
- all checks and evidence references are deterministic and verified;
- evaluation produces reports only and does not change catalog status;
- catalog reconstruction is deterministic.

## 4. Non-authorization and remaining work

This increment does not:
- add a D03 human owner or independent reviewer;
- approve catalog packages or task definitions;
- map D03 task contracts to a live TIA role-runtime adapter;
- create real benchmark datasets, scrape sources, invoke providers or run paid/live evaluations;
- activate tool manifests, permissions, schedules or production workflows;
- publish findings into D04 Knowledge;
- close D03 operational acceptance or W0–W7 gates.

Before any package can be approved or bound to execution, Owner must resolve the actual D03 accountable owner/reviewer, exact role/competency/permission mapping, task contract compatibility with the live runtime, evidence verification source and release criteria. Human approval must not be fabricated by treating the assistant as an independent reviewer.

**Disposition:** bounded Draft catalog and synthetic evaluation fixtures only. RDI-IMP-008 is not operationally complete or production-ready.
