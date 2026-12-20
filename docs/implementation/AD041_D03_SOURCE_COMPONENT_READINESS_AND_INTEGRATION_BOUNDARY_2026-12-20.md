# AD-041 / D03 — Source component readiness and integration boundary

**Status:** Evidence-backed implementation inventory and integration design input; not an AD-041 registry, dashboard or operational acceptance.  
**Baseline:** `main` at `c7d40d03c1a4dd9c1b8baf99d4b3c81b157e1445`.  
**Related:** D03 RDI-IMP-009 crosswalk; AD-041; AD-035; AD-036; AD-037; AD-038; AD-044.

## 1. Finding

The repository contains multiple domain-specific evidence/report stores and calculators. These are useful source systems, but none is the canonical Group metric registry or semantic analytics layer. The W0 baseline explicitly classifies AD-041 as partial reference evidence: scoped task-performance snapshots and domain reports exist; no Group metric registry, semantic BI layer, reconciled cross-company analytics or live enterprise dashboard was established.

The correct next increment is contract discovery and integration hardening—not a new D03 KPI database or a parallel analytics service.

## 2. Existing component inventory

| Component | What is actually implemented | Scope and control evidence | AD-041 integration disposition |
|---|---|---|---|
| D03 Research Intelligence | `ResearchSource`, `ResearchProject`, `ResearchEvidence`, `ResearchFinding`, `ResearchReport` and coverage assertions; SQLite repository; application service for governed lifecycle | Domain records carry Foundation Scope. Service verifies trusted request context, exact-scope permission, lifecycle/reviewer/approval evidence and audit events. Research reads return explicit COMPLETE/INCOMPLETE/DENIED/NOT_FOUND/UNKNOWN outcomes and completeness metadata. | Keep as D03 system of record for research evidence/findings/reports. AD-041 should reference stable report/finding/evidence identities; do not copy their records into analytics. |
| D03 model-source research | Allowlisted official model-source registry, bounded HTTPS fetcher and supervised research runner are described by D03 DOS; repository contains research source governance and evidence capture | Explicit allowlists, source policy/terms/license/access controls; no general crawler or always-on autonomous loop implied | Source freshness/coverage evidence may be supplied as domain observations only after metric semantics and observation contract are defined. |
| TIA model evaluation harness | Synthetic-only `BenchmarkCase`, `EvaluationObservation`, `ModelEvaluationRunner`, `EvaluationThresholds` and immutable `ModelEvaluationReport`; computes pass rate, means for factual accuracy/evidence discipline/language quality, p95 latency and estimated cost | Benchmark cases explicitly require `synthetic=True`; evaluator is injected; harness does not call providers. Default thresholds exist in the harness but are harness-specific defaults, not Owner-approved enterprise or production targets. | Preserve the evaluation report as the source artifact. Metric mappings must retain dataset version, candidate identity, run interval and synthetic designation. Never treat these values as live operational model performance. |
| TIA model evaluation report store | `SQLiteModelEvaluationReportStore` append-only report archive with get/list and report JSON round-trip | Store records actor, candidate, dataset version, run timestamps and result payload. The store interface itself has no Foundation Scope, trusted context, permission check or scope-aware list filter. It requires caller-managed SQLite connection. | Not safe to expose directly through a Group dashboard or cross-company read. Before integration, identify its production caller and add/use the canonical authorized read boundary and exact-scope binding. Do not add scope locally without an architecture decision on ownership. |
| D01 task performance | `TaskPerformanceCalculator` creates immutable `TaskPerformanceSnapshot` from task history: counts, completion rate, on-time rate, overdue/open/blocked counts and quality notes | Requires exact Foundation Scope and rejects mixed-scope task inputs; timestamps are timezone-aware; rates are undefined when denominators are zero; no person rating or target-setting | D01 remains source owner for task lifecycle/performance facts. AD-041 should consume a stable snapshot/observation reference, not recompute task state in D03. |
| D01 operational reports | `OperationalReport` and `OperationalReportBuilder` produce scoped report snapshots with source task references and quality notes | Foundation Scope is required; report records are versioned and status-controlled. This is operational report content, not a metric semantic registry. | Keep report lifecycle in D01; AD-041 may index/report metrics by canonical references once the registry/read contract exists. |
| D03 AD-044 benchmark domain references | Immutable non-persistent `BenchmarkDatasetSnapshot`, `BenchmarkDefinition`, `BenchmarkMetricObservation`, `BenchmarkRunRecord` | Provider-neutral references; no benchmark runner, ingestion, authorization, persistence or metric storage is implemented. Run identity/version/evidence and independent review references are represented. | Candidate mapping metadata only. These records do not substitute for AD-041 definitions/observations or the durable D03/TIA report artifacts. |

## 3. Material integration risks

### 3.1 Synthetic evaluation must remain distinguishable

The model evaluation harness explicitly rejects non-synthetic benchmark cases. Its default thresholds (factual accuracy 0.90, evidence discipline 0.95, language quality 0.85, maximum latency 5,000 ms, maximum estimated cost 0.05 per case, structured output required) are constructor defaults for that harness. They are not the Owner-approved Model A innovation scoring rubric, not the D03 prompt-catalog's five 100% Draft checks, and not production release criteria.

A future analytics observation must carry an evidence class such as synthetic evaluation / non-production experiment / operational observation, but the canonical enum and metric schema must be defined by AD-041/AD-036 rather than invented here.

### 3.2 Report store is not an authorized dashboard read API

The SQLite model evaluation store supports filtering by provider, model and dataset version. Its interface does not accept trusted identity or Foundation Scope and does not authorize reads. Therefore a dashboard must not call `list_reports()` directly for user-facing or cross-company data. The authorized source-domain service/read adapter and exact scope policy must be established first.

### 3.3 Domain reports are not interchangeable

D03 research reports, D01 operational reports and model evaluation reports have different meanings, lifecycle controls and provenance. A shared dashboard may reference them but must not flatten them into a generic report record or infer that a Draft/synthetic evaluation is an approved operational finding.

### 3.4 No cross-domain aggregation without semantics

Before aggregation, AD-041 must define the metric identity/version, unit, numerator/denominator (where applicable), time basis, scope semantics, cohort, null/unknown handling, evidence class, source authority, freshness and aggregation rules. D03 cannot infer these for other domains.

## 4. Required AD-041 canonical contract before dashboard work

The following are dependency requirements for a future architecture-owned contract, not a locally invented schema:

1. **Metric definition:** stable ID, version, owner, meaning, unit, allowed dimensions, scope applicability, source contract, evidence class, lifecycle and effective period.
2. **Observation:** stable ID, metric-definition version, exact scope, period/as-of, typed value, denominator/sample context, source record references, provenance, evidence class and quality/completeness status.
3. **Aggregation:** allowed dimensions and roll-up rules, cohort comparability, missing/unknown treatment, duplicate prevention, temporal semantics and reconciliation.
4. **Read/report contract:** trusted identity, exact-scope authorization, permitted drill-down, pagination/completeness, freshness, classification, audit and export controls.
5. **Correction/version policy:** append/correction semantics, supersession, late-arriving evidence, lineage and reproducible historical views.
6. **Domain adapter contract:** how source systems publish or expose observations without transferring ownership of their source records or duplicating ledgers.

No IDs, table names, API routes, event names, enums or database migrations are specified here.

## 5. D03 contribution map

| D03 measure family | Primary source artifact | Required AD-041 handling |
|---|---|---|
| Source traceability/freshness | ResearchSource + ResearchEvidence + coverage assertions | Reference evidence and retrieval/source-version timestamps; define freshness calculation centrally |
| Claim accuracy/contradiction handling | Reviewed ResearchFinding + evidence references | Do not infer correctness from citation count; require a defined adjudication method and source evidence |
| Evidence discipline and factuality | Synthetic ModelEvaluationReport or separately authorized reviewed research outcome | Separate synthetic model scores from verified real-world research outcomes |
| Structured output and language quality | ModelEvaluationReport case observations | Preserve dataset version, rubric version and synthetic context |
| Benchmark reproducibility | BenchmarkDefinition/RunRecord plus durable report and dataset references | Link run evidence; do not duplicate benchmark execution records |
| Recommendation calibration | Versioned recommendation/forecast and later authoritative outcome | No calculation until outcome owner, horizon, formula, sample sufficiency and review method are defined |
| Research cycle time | D01 canonical task lifecycle/history | Consume D01 metrics; do not reconstruct or persist task events in D03 |
| Adoption and realized benefit | AD-019 adoption/portfolio evidence and AD-029 finance actuals, with AD-041 reporting | Preserve distinct adoption decision and financial actual authority; no D03 self-declared benefit |
| Research report quality | D03 reviewed ResearchReport and linked findings/evidence | Report quality assessment remains D03 domain evidence; aggregation definition belongs to AD-041 |

## 6. Sequenced implementation plan

1. **Architecture discovery:** locate the authoritative AD-041 specification/owner decision and exact code/test/read-path references. The standalone AD-041 architecture file was not found at the expected path in this review; the W0 reconciliation is the current status evidence.
2. **Registry contract:** complete or approve canonical AD-041 metric-definition, observation, aggregation, provenance and read authorization contracts.
3. **Source adapters:** identify exact authorized read interfaces for D03 research, model evaluation, D01 task metrics, AD-019 outcomes and AD-029 financial actuals.
4. **Conformance tests:** verify exact scope isolation, denied/unknown/incomplete reads, provenance, synthetic-vs-operational separation, denominator semantics, duplicate prevention, versioning and reconciliation.
5. **D03 read-only projection:** implement only after contracts and source read authorization are proven; no new D03 metric store.
6. **Calibration review:** design only after forecast/outcome ownership and calibration semantics are agreed.

## 7. Explicit non-claims and exclusions

This document does not implement or authorize a metric registry, semantic BI, cross-company aggregation, dashboard, API, event, scheduler, export, provider, production data read, schema or migration. It does not approve metric targets, calibration formula, sample minima, review cadence or release thresholds. It does not establish W0/W1/DB2-L closure or production readiness.

**Current conclusion:** D03 and adjacent domains already own useful source artifacts and scoped domain calculations. AD-041 remains the missing canonical aggregation/reporting contract. The next technical work should establish that contract and authorized adapters, not duplicate source records.
