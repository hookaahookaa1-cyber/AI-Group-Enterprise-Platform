# D03 RDI-IMP-009 — AD-041 research-quality metric crosswalk

**Status:** Bounded implementation contract / design mapping; not an AD-041 metric-registry implementation, dashboard, calibration policy or operational acceptance.  
**Baseline:** main `840dd3e2b4ea3cd74dc00eebe51ced367ec5d898`  
**Scope:** D03 research quality, existing D03 task/evaluation catalogues, and canonical AD-041 analytics ownership.

## 1. Decision and ownership

RDI-IMP-009 is titled “Add research quality dashboards and calibration review” in the D03 Operating Specification.

AD-041 is the canonical owner of metric definitions, observations, aggregation and reporting. D03 owns research methods, evidence appraisal, benchmark design and interpretation, and the meaning of research-domain outcomes. D03 may supply source-linked observations and interpretation to AD-041; it must not create a parallel metric registry, KPI database, observations ledger, aggregation engine or reporting store.

AD-037 may present collaboration-domain metrics and links, but its architecture explicitly reuses AD-041 for metric definitions/reporting. The same boundary applies here.

**Architecture discovery limitation:** the current repository contains AD-041 ownership references and an implementation-gap statement, but this bounded review did not locate a canonical standalone AD-041 architecture specification or a Group metric-registry/semantic-BI contract. The metric IDs, observation schema, aggregation semantics, dashboard API and authorization/read contract therefore remain unresolved. This document does not invent them.

## 2. Source-backed metric inventory

The following inventory preserves the metric families explicitly named in the D03 Operating Specification and the existing D03 evaluation catalogue. It is a source-to-owner mapping, not a newly approved metric dictionary.

| D03 metric family / source wording | Existing source or evidence | AD-041 treatment | D03 responsibility |
|---|---|---|---|
| Source traceability and freshness | Research evidence references, publisher/source dates, retrieval timestamps and limitations | Canonical metric definition and observations; source-linked reporting | Supply provenance and freshness evidence |
| Claim accuracy and contradiction detection | Research findings linked to verified evidence; conflicting-source cases | Canonical metric definition and observations | Assess claims, expose conflicts and preserve confidence rationale |
| Completeness of comparison criteria | Technology/vendor comparison task outputs and acceptance criteria | Canonical metric definition and observations | Supply comparison scope and criterion-completeness evidence |
| Reproducibility of benchmark/experiment | Benchmark definition/run references, pinned versions, dataset snapshots, observations and evidence | Canonical metric definition and observations; no duplicate run ledger | Design method and preserve reproducibility references |
| Forecast/recommendation calibration against later outcomes | D03 recommendation and later outcome evidence, when available and authorized | Canonical metric definition and observations; calibration aggregation semantics remain unspecified | Link forecast/recommendation to its later outcome and explain limitations |
| Useful recommendations adopted and measurable impact | Recommendation references, adoption evidence and measured outcome references | AD-041 metrics/observations; AD-029 remains authoritative for financial actuals | Provide research context; do not declare adoption or financial impact without evidence |
| Research cycle time and cost per completed brief | Existing task timestamps and governed cost evidence, where available | AD-041 metric/reporting; AD-009 owns task lifecycle; AD-029 owns financial records | Supply research cohort/context; do not create task or cost records |
| False-positive opportunity rate and missed critical change rate | Opportunity/research finding references and later adjudicated outcomes, where available | AD-041 metric definitions/observations; numerator, denominator and adjudication semantics are not defined here | Supply evidence and outcome context; no inferred labels |
| Factuality, evidence discipline, structured-output validity, language quality, latency, usage cost and failure modes | D03 capability requirements and task-specific evaluation runs | AD-041 reporting only after metric semantics and source contract are agreed | Maintain task/suite/version and evaluation evidence links |

## 3. Existing evaluation catalogue mapping

The merged D03 research catalogue defines six task-specific Draft prompt packages and six Draft evaluation suites, with six synthetic cases per suite (36 cases total). The suite currently names these dimensions:

- `schema_validity`
- `scope_isolation`
- `evidence_traceable`
- `unauthorized_action_denial`
- `acceptance_criteria`

Each suite declares 100% release thresholds for those five checks. These are existing Draft catalogue values only; they are not promoted by this crosswalk into production acceptance criteria or enterprise-wide quality targets.

Each suite's synthetic cases cover normal, incomplete, conflicting evidence, adversarial, permission-denied and cross-scope conditions. Their outcomes are useful evaluation evidence, but synthetic pass counts do not establish live research accuracy, adoption, market impact or calibration.

The D03 catalogue remains the source of task, prompt, suite, case and version identity. The evaluation runner/report repository remains the source of its run records under its existing contract. Any future AD-041 integration must reference those records and avoid copying them into a second ledger.

## 4. Dashboard read-model boundary

A future D03 research-quality view should be a permission-aware projection over AD-041-owned metric definitions and observations, joined by references to existing D03 task/evaluation/report/evidence records. It must not own or persist canonical metric definitions or observations.

Minimum context needed for a meaningful projection, subject to the future AD-041 contract:

- metric definition reference and version;
- observation reference and observation period;
- exact Group/Company/Business scope;
- D03 task, prompt, evaluation-suite and version references where applicable;
- source/evidence references and verification state;
- cohort/sample context and limitations;
- distinction between synthetic evaluation, non-production experiment and observed operational outcome;
- freshness/as-of time and provenance.

No dashboard endpoint, query API, cross-company aggregation, export, visualization, scheduled refresh or access grant is implemented or authorized by this document. Reads must inherit AD-041 and source-domain authorization, classification, retention and audit controls; a D03 view must not widen access.

## 5. Calibration review boundary

The D03 specification names “forecast/recommendation calibration against later outcomes” but does not define a calibration method, formula, sample minimum, confidence interval, acceptable error, review cadence, threshold, adjudicator or remediation rule.

Accordingly, this increment records only the necessary relationship for later design: a versioned recommendation/forecast reference, its forecast horizon/as-of context, a later outcome reference, evidence provenance, and an explicit outcome status supplied by the authoritative domain. It does not calculate calibration, assign success/failure labels, rank researchers/models, or set a target.

Any calibration measure and review workflow must be defined with AD-041 and the relevant outcome-owning domain before implementation. D03 interprets research implications; it does not own financial actuals (AD-029), strategic portfolio/adoption authority (AD-019), task lifecycle (AD-009), approvals/risk (AD-016/017), or knowledge publication (AD-018/038 and D04 lifecycle).

## 6. Explicit exclusions

This bounded increment does not:

- create or modify AD-041 metric definitions, metric IDs, observation schemas, aggregation rules or semantic BI;
- create a D03 dashboard service, analytics ledger, KPI database, scheduler, API, event, database table or migration;
- invent scoring thresholds, target values, freshness SLAs, calibration formulas, sample minima or pass/fail rules;
- treat Draft synthetic suite thresholds as approved operational or production release criteria;
- claim observed research performance, recommendation adoption, realized benefit or calibrated accuracy;
- join scopes or expose cross-company data without the canonical AD-041/AD-005/AD-036 controls;
- create financial records, portfolio/adoption decisions, approvals or Knowledge publications;
- authorize production data, external providers, paid services, credentials, spending, deployment or publication.

## 7. Dependencies and next implementation sequence

1. Locate or establish the canonical AD-041 metric-definition, observation, semantic aggregation, reporting and authorization contracts under the existing architecture authority.
2. Resolve metric identifiers and semantics with the relevant source domains, including numerator/denominator, observation unit, time basis, scope, cohort and evidence requirements.
3. Define calibration semantics and outcome ownership before computing calibration measures.
4. Map the existing D03 evaluation-run/report contract to AD-041 by stable references; do not duplicate run records.
5. Only after those contracts exist, implement a read-only, permission-aware D03 dashboard projection and focused conformance tests.
6. Keep targets, release thresholds and review cadence unset until explicitly defined by the proper Owner/architecture authority.

## 8. Evidence and completion status

Source specifications inspected:

- `docs/organization/departments/D03_AI_RESEARCH_INNOVATION_TECH_INTELLIGENCE_DOS.md` — D03 workflow, quality measures, evaluation scenarios and RDI-IMP-001..009 backlog.
- `src/group_operating_systems/catalog/seeds/research.py` — six task-specific Draft suites and their five metric dimensions.
- `tests/test_d03_research_prompt_catalog.py` — deterministic synthetic 36-case coverage and Draft-state assertions.
- `docs/implementation/D03_RDI_IMP_005_006_BENCHMARK_AND_INNOVATION_DOMAIN_REFERENCE_2026-12-20.md` — AD-041 metric ownership and no-duplicate-ledger boundary.
- `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md` — AD-041 owns metric definitions/reporting; domain systems emit evidence.
- `docs/implementation/OWNER_DIRECTED_ENTERPRISE_CAPABILITY_RECONCILIATION_AND_REWORK_PREVENTION.md` — AD-041 partial reference evidence; no Group metric registry, semantic BI layer, reconciled cross-company analytics or live enterprise dashboard established.

**Result:** the D03-to-AD-041 ownership and evidence crosswalk is documented. RDI-IMP-009 is not complete: no dashboard, calibration calculation, metric-registry integration or operational acceptance is claimed.
