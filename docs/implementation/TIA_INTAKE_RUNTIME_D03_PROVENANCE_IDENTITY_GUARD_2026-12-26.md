# TIA Authenticated Intake ↔ Runtime D03 Provenance Identity Guard

**Date:** 2026-12-26  
**Baseline:** Main after PR #2166, merge `c19383e697758418e127390f1d2caa9fe6b950fe`  
**Status:** BOUNDED IMPLEMENTATION + TESTS IN PR — NON-ACTIVATABLE

## Finding

PR #2166 bound the PostgreSQL routed runtime to one exact `PostgreSQLD03TaskProvenanceComposition` and verified that the routed executor uses that composition's exact classification resolver. The authenticated Intake host separately accepted a `task_composition` and used it to enqueue task + immutable provenance plan. There was no identity check tying the host's enqueue composition to the runtime's execution composition.

That left a composition seam: the task could be enqueued with provenance plan A while the routed runtime classified/executed with resolver B.

## Bounded change

`AuthenticatedIntakeTaskHost` now requires the composed routed runtime and fails closed unless:

`runtime.task_provenance_composition is task_composition`

The exact object identity transitively guarantees that the host's enqueue plan store/task store and the runtime's resolver are the same composition already validated by PR #2166. The guard does not create a runtime, choose a resolver, authorize source transfer, or relax the default classification.

Existing host tests are updated to bind the same composition; a negative test verifies a different runtime composition is rejected before Intake reads/enqueue.

## Scope and non-claims

- No source is inferred PUBLIC from URL, approval, evidence status, or caller claims.
- No D03 source-policy verifier or model-processing transfer authorizer is implemented by this change.
- No Gemini request, API key, project quota, external transfer, paid use, deployment or production activation.
- Runtime remains `NON_ACTIVATABLE`; W0, W1/#521, DB2-L/#1358 and TIA Production/#455 remain separate acceptance gates.

## Acceptance

- Authenticated Intake host rejects a runtime with a different D03 composition.
- Host and runtime accept only the exact same composition object.
- Existing scope authorization ordering, Intake evidence readback, task + provenance atomic enqueue, and PostgreSQL task/provenance tests pass.
- Exact-head focused host, PostgreSQL provenance, TIA runtime, Enterprise Batch and Project Activity Ledger checks pass.
