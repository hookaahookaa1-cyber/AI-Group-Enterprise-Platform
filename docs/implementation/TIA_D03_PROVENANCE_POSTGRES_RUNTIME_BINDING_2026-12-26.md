# TIA D03 Provenance-to-PostgreSQL Runtime Binding

**Date:** 2026-12-26  
**Baseline:** Main after PR #2165, merge `d5322a6dc330b3022f90630f7d2f9c0199c42fe3`  
**Status:** BOUNDED IMPLEMENTATION + CONFORMANCE TESTS IN PR — NON-ACTIVATABLE

## Current-main source findings

Current main already contains more than a draft contract:

- D03-owned `ModelProcessingSourceAuthorization` with exact source/version, Foundation scope, project/version, evidence IDs/versions/content hashes, purpose, destination, policy verification ref, disposition and bounded validity.
- TIA canonical payload digest and leaf-path coverage validation; source/prompt/task classification floors are combined by the most-restrictive rule.
- `D03TaskPayloadProvenanceAttestor` performs exact task binding, short-lived manifest creation and D03 byte-level evidence read-back through an authenticated Foundation context.
- `PostgreSQLTaskPayloadProvenancePlanStore` persists immutable per-task field/source/evidence references and payload digest; the task store enqueues task + plan through its caller-managed PostgreSQL connection.
- `PostgreSQLAuthenticatedD03TaskProvenanceReader` reads exact TIA request/project/evidence links and delegates source policy and byte-read authorization to D03.
- `AuthenticatedIntakeTaskHost` performs Foundation request binding, exact Business authorization, persisted Intake/D03 reads, evidence verification and atomic task + plan enqueue.
- `build_postgres_d03_task_provenance_composition` creates the plan store and trusted classification resolver.

## Gap confirmed

The provenance pipeline and the PostgreSQL runtime existed as separate composition objects. `build_postgres_tia_agent_runtime` accepted an arbitrary executor and checked its invocation ledger and usage guard, but did not accept or verify the `PostgreSQLD03TaskProvenanceComposition`. Consequently, a caller could correctly compose an authenticated Intake host and provenance plan store yet accidentally inject a routed executor with a different resolver (or leave it on the fail-closed default). The code had the pieces, but the runtime composition did not enforce the identity relationship.

## Bounded implementation in this PR

The PR adds an optional `task_provenance_composition` argument to `build_postgres_tia_agent_runtime` and retains the exact composition on `PostgreSQLTIAAgentRuntime`.

When supplied, the builder now fails closed unless:

1. It is the typed `PostgreSQLD03TaskProvenanceComposition`.
2. Its task store is the exact runtime task store.
3. Its plan store uses the exact runtime PostgreSQL connection.
4. Its classification resolver supports exact `AgentExecutionContext` resolution.
5. The injected routed executor uses that exact resolver object by identity.

Three focused tests cover successful binding, resolver mismatch and task-store mismatch. The existing fail-closed path remains the default when no trusted D03 composition is supplied. Runtime activation status remains `NON_ACTIVATABLE`; this does not enable a provider, task execution, D03 retrieval, database migration or deployment.

## Explicit remaining gates

- The host must be constructed with the same `runtime.task_provenance_composition` object; this PR exposes and validates the shared runtime object but does not create an HTTP/worker host or infer trusted Intake mappings.
- The D03 application service still must be composed with real trusted context verification, exact-scope authorization, a concrete source-policy verifier, a model-processing transfer authorizer and a real document-storage byte verifier. The D03 source-policy v2 contract states that no concrete production `SourcePolicyVerifier` is currently provided.
- PostgreSQL task/provenance adapters and their disposable CI tests do not close W1/#521, DB2-L/#1358, or TIA Production/#455. D03 authoritative production persistence, workload identity, independent audit anchoring, cross-store UNKNOWN recovery, host lifecycle, and backup/restore acceptance remain gated.
- No live Gemini invocation, API credential, quota claim, external transfer, paid usage, confidential data transfer or production activation is authorized by this PR.

## Acceptance evidence required

- Exact-head PostgreSQL runtime composition tests pass, including the three new binding cases.
- PostgreSQL task/provenance conformance and D03 byte-readback/provenance suites pass.
- Final Enterprise Batch Acceptance and Project Activity Ledger succeed on the exact PR head.
- Review the final diff to ensure no migration, schema, API, permission, external communication or activation change is included.
