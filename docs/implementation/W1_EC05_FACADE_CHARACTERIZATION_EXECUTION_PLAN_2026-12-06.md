# W1 EC-05 — Facade Characterization Execution Plan

**Date:** 2026-12-06  
**Base:** `main` at `b41b4295a77145570a746a4e2fe14e44b5b81da6`  
**Status:** Test execution plan only; NOT an accepted D02 contract, NOT runtime authorization, NOT W1/AD-040 acceptance.  
**Related source review:** `W1_EC05_READ_VERIFY_HISTORY_SOURCE_RECONCILIATION_2026-12-06.md`

## 1. Purpose

Translate the already documented EC-05 facade-level gaps into a bounded, deterministic characterization sequence. The plan is intentionally limited to describing current behavior and recording evidence. It must not encode uploader or Owner behavior as the desired future policy.

No production or runtime changes are proposed. No permission identifiers, role grants, Owner exceptions, audit schema, retention rules, or caller-visible error contract are approved by this plan.

## 2. Source baseline and boundaries

The source review identifies these relevant current-main boundaries:

- `FoundationApplication.get_evidence_as`: loads evidence, applies uploader-or-enrolled-Owner local check, then appends the metadata-read access event.
- `FoundationApplication.verify_evidence_integrity_as`: applies the same local check, appends the integrity-verification access event, then invokes the evidence service.
- `FoundationApplication.audit_history_as_owner`: appends an access event, enforces the enrolled-Owner check, then returns the repository history query.
- `ScopedAccessMixin.require_scope`: validates canonical Group/Company/Business scope, permission catalogue, assignment, role mapping, subject grant, identity status and Owner-reserved approval; its denial audit append can replace the intended denial if append itself raises.

The source review is bounded to the inspected files and does not claim a complete dynamic caller or production-composition census.

## 3. Execution sequence

Execute only against isolated test fixtures. Use trusted request contexts issued by the test FoundationApplication; do not forge or bypass the trusted-context boundary.

| Order | Case | Fixture and fault setup | Assertions to record | Non-claim |
|---|---|---|---|---|
| 1 | EVID-READ-01 | Existing evidence; authenticated employee is neither uploader nor enrolled Owner | Actual exception; no metadata returned; exact audit event fields and count | Does not approve the current denial rule |
| 2 | EVID-READ-02 | Existing evidence uploaded by actor; target Business differs from actor's active assignment/grants | Whether metadata is returned; access event scope key; whether any exact-scope check was invoked | Does not approve uploader-based access |
| 3 | EVID-READ-03 | Enrolled Owner reads evidence outside ordinary assignment scope | Actual return/exception and access event | Does not approve a permanent Owner bypass |
| 4 | EVID-VERIFY-01 | Uploader invokes verification where no exact-scope permission is configured | Whether verifier executes; access event and result event presence/order | Does not approve uploader-based verification |
| 5 | EVID-VERIFY-02 | Inject verifier failure after access-decision audit succeeds | Actual exception; access event remains distinguishable from result event; persisted evidence status | Does not select terminal outcome semantics |
| 6 | EVID-AUDIT-01 | Inject audit append failure on metadata read, verification access decision and history read, one operation per test | Actual caller-visible exception; whether protected data/result is returned; repository state after reopen where applicable | Does not establish desired denial/audit-failure precedence |
| 7 | EVID-HIST-01 | Enrolled Owner performs filtered history query over a deterministic event set | Returned ordering, filters, count and access-event placement | Does not prove snapshot completeness |
| 8 | EVID-HIST-02 | Controlled mutation between history reads, plus a fixture with duplicate or omitted rows if repository boundary permits | Whether current interface can detect drift, duplicates, omissions or premature termination | Does not claim current API can provide completeness proof |

### Test instrumentation requirements

For each test, capture:

1. Exact test function name and tested commit SHA.
2. Fixture type (in-memory, SQLite, filesystem-backed, or other explicitly named adapter).
3. Actor principal ID and employee ID as separate fields; do not conflate them.
4. Evidence resource type/ID and canonical Group/Company/Business ancestry used by the fixture.
5. Permission catalogue, role assignment, role-permission mapping and subject-grant state relevant to the case.
6. Injected fault point and exception type.
7. Returned value or proof that no protected value was returned.
8. Relevant audit events in order, including event action, outcome, actor, resource, scope key and correlation/operation identity where present.
9. Persisted state after closing and reopening a durable test repository.
10. Exact CI workflow/run IDs and explicit adapter limitations.

Do not write tests that infer a production property from an in-memory fixture. SQLite reopen evidence is limited to the tested SQLite repository and does not prove independent audit durability or cross-store atomicity.

## 4. History completeness boundary

The current audit-history repository query returns a tuple and supports optional correlation/resource filters. The inspected interface does not expose a snapshot token, high-water mark, expected count, bounded continuation cursor or terminal completeness receipt.

Therefore EVID-HIST-02 is a capability characterization, not an attempt to simulate a complete pagination contract that does not yet exist. Record the missing capability as NOT AVAILABLE rather than inventing a synthetic proof.

Any future conformance test must wait for an accepted D02 contract that defines snapshot acquisition, cursor binding, deterministic ordering, duplicate/gap handling, bounded page size and terminal completeness evidence.

## 5. Contract and governance dependencies

No runtime implementation or final conformance assertion may proceed until the applicable decisions and reviews are complete:

- D02 accepts the technical event, permission, acknowledgement and failure semantics.
- D05 conditions for EC-05 are satisfied, including the policy-class boundary and its required reviews.
- D01 defines operational handling for UNKNOWN, orphan, quarantine and no-blind-retry states.
- D04 provides records/provenance advice.
- Architecture/Security review confirms authorization and trust boundaries.
- AD-040 is performed by an independently appointed reviewer as required by the accepted governance record.

This plan does not appoint an AD-040 reviewer and does not claim independence.

## 6. Explicit exclusions

This work does not:

- add or grant `evidence.register`, `evidence.metadata.read`, `evidence.integrity.verify` or `evidence.history.read`;
- alter uploader or Owner access behavior;
- change exception precedence or audit failure handling;
- introduce snapshot/cursor APIs or change audit event envelopes;
- change providers, credentials, storage, retention, deletion, replay, restore, deployment or production configuration;
- authorize W1 exit, W2 start, W7 acceptance, Day-One launch or production activation.

## 7. Exit evidence for this plan

The plan is complete when each executed characterization case has a reproducible test, exact-head CI evidence and a concise result record that preserves all non-claims above. Unexecuted cases must remain explicitly marked NOT RUN. Passing tests do not themselves accept D02, satisfy AD-040 or close W1.

**Current governance status remains:** W1 OPEN; W2 BLOCKED; AD-040 NOT ASSIGNED / NOT STARTED; W7 NOT ACCEPTED; Day-One NOT AUTHORIZED.
