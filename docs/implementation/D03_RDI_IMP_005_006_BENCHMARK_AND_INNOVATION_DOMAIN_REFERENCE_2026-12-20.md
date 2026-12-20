# D03 RDI-IMP-005 / RDI-IMP-006 bounded domain reference

**Status:** Implemented pure-domain reference records; no persistence or operational acceptance.  
**Authority:** Owner-approved AD-044 / DEC-GROUP-012 and D03 Operating Specification.  
**Scope:** RDI-IMP-005 reproducible benchmark and experiment registry boundary; RDI-IMP-006 innovation intake, scoring evidence, stage-gate evidence and benefit measurement references.

## 1. RDI-IMP-005 — benchmark and experiment evidence

The existing AD-044 ExperimentDesign / ExperimentResult records remain the canonical bounded experiment reference in this package. This increment adds:

- BenchmarkDatasetSnapshot: exact dataset reference/version, SHA-256 snapshot digest, data classification, task-representativeness statement and canonical governance reference.
- BenchmarkDefinition: versioned benchmark method, evaluator version, dataset snapshots, metric identifiers, acceptance criteria, exact Foundation scope, accountable owner and synthetic/isolated non-production environment.
- BenchmarkMetricObservation: finite decimal value, unit, positive sample size and immutable evidence references.
- BenchmarkRunRecord: benchmark/version, subject type/reference/version, dataset snapshot references, method snapshot, environment fingerprint, explicit execution-authorization reference, metric observations, evidence and optional independent review.

Reproducibility is represented by pinned benchmark/evaluator/dataset/method/subject versions, dataset content digest and environment fingerprint. The model does not execute a benchmark or verify that an authorization reference is valid. The caller must resolve authorization through AD-016/017 and applicable D02/AD-035 controls before execution. Dataset classification is restricted to synthetic or isolated non-production.

Existing model-evaluation reports/stores remain distinct and are not duplicated or silently migrated by this package. A later integration must map them to this reference contract only after owner and architecture contracts establish the exact relationship.

## 2. RDI-IMP-006 — innovation intake and assessment evidence

This increment adds:

- InnovationIntakeRecord: immutable, scoped idea intake with submitter/source provenance, problem/need, proposed change, domain, beneficiary and evidence references. It is not automatically an AD-019 opportunity or portfolio entry.
- InnovationCriterionAssessment and InnovationAssessmentRecord: criterion-level scores, rationale and evidence tied to a versioned rubric and explicit approval reference. No criteria weights, scoring scale, aggregate score or prioritization thresholds are invented. An aggregate score is recorded only when an explicit aggregation-method reference is supplied; calculation and rubric governance remain external.
- InnovationStageGateEvidence: stage-specific required/supplied evidence, unresolved questions, risk, finance and legal/IP references. evidence_complete reports only documentary completeness; gate_approved is always false. Any decision reference points to the canonical AD-016/017 or AD-019 decision owner.
- InnovationBenefitMeasurementPlan: AD-041 metric reference/version, explicit baseline availability, optional existing baseline/target references, measurement method/window, accountable owner and AD-029 cost references. It does not create metric observations, financial actuals, targets or a benefits ledger.

AD-019 remains authoritative for strategic intake, opportunity, business case and portfolio. AD-016/017 remain authoritative for risk, policy and approval. AD-029 owns financial records; AD-041 owns metric definitions and observations. AD-030/061 retain legal/IP/contract authority. AD-009 retains task and handoff ownership.

## 3. Explicit non-authorization and exclusions

This package does not:
- create a database, repository, migration, API, event, scheduler, benchmark runner or innovation portfolio;
- approve an experiment, benchmark, pilot, stage gate, development, adoption, spend, provider, contract or production action;
- select or invent Owner scoring criteria, weights, thresholds, benefit targets or ROI;
- access production data, external contributors, paid datasets or providers;
- replace D02/AD-035 model lifecycle, AD-036 data quality, AD-019 portfolio, AD-016/017 approvals, AD-029 finance or AD-041 analytics.

No benchmark execution, innovation prioritization, operational benefit or D03 completion is claimed. The records are traceability and validation boundaries only.
