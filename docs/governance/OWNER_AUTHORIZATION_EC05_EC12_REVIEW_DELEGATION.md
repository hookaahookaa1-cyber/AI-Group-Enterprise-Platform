# Owner Authorization Record — EC-05 / EC-12 and Review Delegation

**Record date:** 2026-12-04  
**Authority:** Project Owner, explicit approval in the TIA project conversation  
**Repository baseline:** `main` at `363390ab2d73cae88167555599d255ee6eb82118`  
**Status:** APPROVED FOR BOUNDED PREPARATION ONLY

## 1. Owner authorization received

The Owner explicitly approved the four bounded work items previously presented:

1. EC-05 exact-scope evidence authorization, including distinct register/read/verify authorization and negative cross-scope tests.
2. EC-12 sensitive-operation audit guarantees, including durable intent before mutation, explicit UNKNOWN and no blind retry, denial preservation when audit append fails, and metadata-only audit records.
3. Continued independent technical challenge across EC-01–EC-12, with particular attention to the classes not covered at the required depth in the prior Copilot report.
4. Preparation of design, code and test changes in branches and pull requests only, subject to review and approval gates.

The Owner's explicit restrictions remain binding:

- No code changes may be merged under this authorization.
- No production system may be activated or deployed under this authorization.
- No provider, database, KMS/HSM, external audit anchor, paid service, credential/key custody, permission widening, external commitment, or production infrastructure choice is authorized.
- Retention duration, legal hold, deletion, and other legal/operational records decisions remain reserved for separate Owner approval.
- Production gates and final production acceptance remain reserved for the Owner.

## 2. Delegation for software-based review

The Owner further delegated to the project assistant the authority to select and coordinate a **software-based technical reviewer/challenger**, and to resolve programming and technical workflow obstacles within the approved project boundary.

This delegation permits:
- selecting a suitable automated code-review or static-analysis mechanism where available;
- preparing bounded review packages and exact-head evidence;
- requesting software-based challenge of source mappings, design invariants, tests, and failure behavior;
- resolving technical findings in draft branches and PRs.

This delegation does **not** permit:
- representing an automated reviewer as a human independent assessor;
- claiming AD-040 independence or formal assurance without verifiable evidence of independence, scope, and completed review;
- changing Owner-reserved controls or production authority;
- self-approving the assistant's own implementation as independent review.

If no suitable independent software reviewer can be invoked through the connected repository/tooling, the limitation must be reported plainly. The work may continue with internal self-review and automated tests, but AD-040 remains NOT ASSIGNED / NOT STARTED until a qualifying independent reviewer is actually appointed and completes the mandate.

## 3. Execution boundary and evidence labels

All subsequent work must distinguish:
- **PROPOSED** — design or control not yet accepted;
- **DRAFTED** — recorded in a branch or PR;
- **TESTED** — exact test execution evidence exists for the exact commit;
- **REVIEWED** — named reviewer and bounded scope are evidenced;
- **MERGED** — repository confirms merge;
- **OWNER-ACCEPTED** — explicit Owner acceptance exists;
- **PRODUCTION-READY** — all mandatory production gates and Owner acceptance are proven.

No status may be inferred from another. A green test suite does not prove independent durability or production readiness.

## 4. Mandatory production gates remain open

1. Independent and durable recovery-record store.
2. Administrative privilege separation from the local database administrator boundary.
3. Owner-approved retention, backup and restore policy with operational evidence.

Until each gate is independently evidenced and accepted, production readiness remains NOT PROVEN.

## 5. Traceability

This record is linked to the existing EC-05 / EC-12 challenge assessment on Issue #521 and must be read together with the current D02 technical contract and cross-class reconciliation draft.

**Disposition:** bounded preparation authorized; merge and production activation explicitly not authorized.
