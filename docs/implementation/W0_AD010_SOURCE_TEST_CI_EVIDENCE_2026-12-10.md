# W0 AD-010 — Unified Business Rules & Decision Logic Architecture: source/test evidence

**Source baseline:** `102098cbea49d5de221d1b7fc96add448fb41506`  
**Inspection date:** 10 December 2026  
**Disposition:** PARTIALLY IMPLEMENTED — specific explainable classification and governed permission/approval/SoD policy components exist; a generic enterprise business-rule registry/execution engine is not evidenced.

## 1. Source evidence

| Source | Inspected behavior | Established | Not established |
|---|---|---|---|
| `src/group_operating_systems/strategy/venture_classification.py` (blob `34b01de913503876a797ae80c8d65759595e0028`) | Versioned venture classification records; explicit boolean assessment facts, source refs, assumptions and unknowns; IDEA / BOUNDED_PROJECT / CONTINUING_OPERATING_BUSINESS / PLATFORM_COMPANY_PROPOSAL; confidence and rationale. The module states classification is a recommendation, not approval, provisioning, legal formation or launch. It requires legal-entity status to remain `not_determined` and source refs to remain not independently verified. | A transparent, bounded, versioned decision recommendation with explicit unknowns and no hidden score. | A universal rule engine or legal/financial/commercial approval; independent evidence verification; automatic company creation or launch. |
| `src/group_operating_systems/strategy/venture_evaluation.py` (blob `3cdec0b6d5580e6fa23a9d25d9e715566749bf05`) | Department selection and work-package planning based on venture profile; deliverable/evidence contracts, dependencies and independent review gate. | Bounded planning decision logic linked to D01–D09. | Automatic dispatch, arbitrary cross-domain rule evaluation or operational execution. |
| `src/group_foundation/permission_governance.py` (blob `ec5eef2c2a6aa7d3c06f610cb04c1a9d818fb79d`) | Owner-governed permission definitions and authority rules; active permission catalogue; exact scope validation for authority rules; transactional audit of rule creation/transitions. | A specific governed permission/authority policy catalogue and lifecycle. | Complete enterprise commercial/finance/legal/operational business-rule catalogue, rule simulation or generalized rule execution. |
| `src/group_foundation/approval_workflow.py` (blob `87730b9ec0531b0a7731a0f226964107730873b1`) | Approval request, review and Owner decision lifecycle; scope-bound authority rules and Owner-reserved action handling. | Governed approval and authority decisions for defined actions. | Approval as proof that the underlying business action executed, or a universal business decision engine. |
| `src/group_foundation/sod_policy_registry.py` (blob `f060886ad868a4b08a355a0d12f81fb5ef4e158b`) | Versioned DRAFT/APPROVED/RETIRED SoD policy persistence; approval verification against Foundation request/approval and evidence-integrity verifier; latest-version reads do not fall back to an older approved policy when a newer draft/retired version exists. | A specific versioned workforce separation-of-duties policy registry with guarded activation. | Full enterprise policy/rule lifecycle across all domains, production persistence or broad rule execution. |

## 2. Test evidence

| Test module | Current-main blob SHA | Coverage evidenced |
|---|---|---|
| `tests/test_strategy_venture_classification.py` | `9675feae51886933370f98268cfc1ce4ecb53c86` | Bounded-project, continuing-business, platform-company proposal and ambiguous-idea classification; explicit non-legal/non-authorization boundary; trusted authorization and audit/versioning. |
| `tests/test_strategy_venture_evaluation.py` | `d9ac9816ce77d19428cf6dff89a7ad16f0830818` | Department/work-package evaluation planning contracts and independent-review planning. |
| `tests/test_approval_workflow.py` | `c0a7ff2d478b64ab87b77598faa352614b948755` | Exact Group/Company/Business approval scope, independent review, Owner approval and SQLite reopen reference behavior. |
| `tests/test_foundation_sod_policy_registry.py` | `2992ec0bf295cabcbe2f2b66b8cb84711418db05` | Foundation-approved SoD policy activation, stale/unapproved request rejection, newer-draft no-fallback and connection-boundary behavior. |
| `tests/test_catalog_approval_policy.py` | `3b7f4e2d81c0e6a20331be4b1028e64fba06263d` | Separate catalog package approval state machine with preparer/reviewer/CEO/department-director separation and required approvals. |
| `tests/test_decision_policy_governance.py` | `15af600211dd375565113a0bb26732fd44a67a63` | Decision and policy lifecycle, Owner/SoD constraints, invalid transition and scope rejection. |

The canonical runner `tests/run_enterprise_department_acceptance.py` (blob `d59141a66988e59e3dbebf393be08abc900afb6e`) includes the venture classification/evaluation, approval, catalog approval and SoD policy modules in the D01–D09/shared acceptance suite.

## 3. Exact-head CI evidence

PR #1266 exact head `1e5071d63bed82b245b9b31be2214e2257afd0c3` ran Final Enterprise Batch #3038 (run ID `48425025180`): **1,017 passed, 0 failures, 0 errors, 0 skipped**. The one-shot D01–D09 enterprise acceptance suite ran. The canonical runner includes the relevant AD-010 reference test modules above. Project Activity Ledger run #8858 (run ID `48425025181`) also succeeded.

This is repository regression evidence on a documentation-only PR, not AD-010 requirement-by-requirement acceptance or production operation. The run does not prove a generic enterprise rule engine.

## 4. Gaps and acceptance boundary

1. **Generic rule catalogue/engine:** no complete enterprise catalogue/execution engine was evidenced for commercial eligibility, pricing, procurement, finance, tax, legal, operational and workforce rules.
2. **Rule governance:** no complete cross-domain effective-dated rule lifecycle with provenance, version migration, simulation, impact analysis, explanation and controlled rollout was established.
3. **Decision traceability:** bounded venture classification preserves rationale, source refs, assumptions and unknowns; this is not a universal decision record linking every business rule evaluation to authoritative evidence and rule version.
4. **Execution boundary:** recommendation, classification, policy approval and Owner approval are distinct. None alone proves the underlying action executed or an external commitment was made.
5. **Coverage:** tests exercise selected reference paths; they do not prove complete rule coverage, every department's P0 decisions, or production integration.

## 5. Dependency-safe next actions

- W0: map each applicable AD-010 requirement to an existing domain owner and source of truth; explicitly mark absent/not-applicable capabilities rather than creating a parallel rule registry.
- W1: preserve Foundation identity, exact-scope authorization, approval and audit append/ack contracts; do not widen permissions through a classification result.
- W3/W5: add domain-owned rule coverage and cross-domain conformance scenarios only where a concrete requirement and accountable owner exist.
- W6: prove operational rule change control, monitoring, rollback and incident response before production acceptance.
- W7: obtain Owner acceptance from requirement-to-source-to-test-to-operation evidence.

**Safety boundary:** Documentation/source inspection only. No rule, permission, approval, threshold, authority, schema, API, provider, external legal action, deployment or production behavior changed. No AD-010, W0 or W1 closure is claimed; W2 remains gated.
