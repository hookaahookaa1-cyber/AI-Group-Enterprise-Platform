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
- InnovationCriterionAssessment and InnovationAssessmentRecord: criterion-level scores, rationale and evidence tied to a versioned, explicitly approved rubric. The final Owner-approved Model A weights and inclusive priority threshold are recorded in TIA-DEC-2026-12-20-01: commercial value/expected return 25%; strategic fit 15%; problem size/demand 15%; technical feasibility 15%; operational feasibility 10%; risk/compliance 10%; evidence quality 10%; priority threshold ≥75/100. The criterion scale, weighted calculation, rounding and missing/not-applicable rules remain unspecified; this domain record therefore does not calculate or infer an aggregate. An externally governed aggregate may be recorded only with an explicit aggregation-method reference.
- InnovationStageGateEvidence: stage-specific required/supplied evidence, unresolved questions, risk, finance and legal/IP references. missing_evidence_refs identifies absent declared references; evidence_readiness distinguishes missing evidence, unresolved questions, both, or READY_FOR_AUTHORITY_REVIEW. The last state means only that the submitted documentary package has no declared evidence gaps or open questions; it does not infer risk/legal/financial clearance or approval. gate_approved is always false. Any decision reference points to the canonical AD-016/017 or AD-019 decision owner.
- InnovationBenefitMeasurementPlan: AD-041 metric reference/version, explicit baseline availability, optional existing baseline/target references, measurement method/window, accountable owner and AD-029 cost references. It does not create metric observations, financial actuals, targets or a benefits ledger.

AD-019 remains authoritative for strategic intake, opportunity, business case and portfolio. AD-016/017 remain authoritative for risk, policy and approval. AD-029 owns financial records; AD-041 owns metric definitions and observations. AD-030/061 retain legal/IP/contract authority. AD-009 retains task and handoff ownership.

## 3. Explicit non-authorization and exclusions

This package does not:
- create a database, repository, migration, API, event, scheduler, benchmark runner or innovation portfolio;
- approve an experiment, benchmark, pilot, stage gate, development, adoption, spend, provider, contract or production action; readiness is never a gate decision;
- invent criterion scales, scoring calculations, rounding or missing-value rules; alter the approved Model A weights or inclusive ≥75 threshold; or invent benefit targets or ROI;
- access production data, external contributors, paid datasets or providers;
- replace D02/AD-035 model lifecycle, AD-036 data quality, AD-019 portfolio, AD-016/017 approvals, AD-029 finance or AD-041 analytics.

No benchmark execution, calculated innovation priority, operational benefit or D03 completion is claimed. The approved policy is authoritative; its unresolved calculation and risk-classification details remain outside this bounded domain increment. The records are traceability and validation boundaries only.
