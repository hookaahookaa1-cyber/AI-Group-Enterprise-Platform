# TIA↔D03 Receipt Binding Acceptance Evidence Index — 25 December 2026

## 1. Purpose and boundary

This index consolidates the already-merged D03 receipt-binding acceptance evidence into one traceable view. It points to test assertions and CI runs; it does not copy evidence bytes, replace D03 as evidence system of record, or claim production authorization.

The integrated acceptance test is:

`tests/test_postgres_foundation_workforce_repository.py::PostgreSQLFoundationWorkforceRepositoryTests::test_full_tia_postgres_request_to_report_journey_uses_shared_foundation_connection`

It exercises:
- TIA and Foundation repositories over one exact PostgreSQL connection and caller-owned UoW.
- D03 research records over a separate PostgreSQL schema and connection using `PostgreSQLResearchRepository`.
- The concrete `ResearchIntelligenceApplicationService`, `D03ResearchApplicationServiceAdapter`, `D03ResearchEvidenceReadBackAdapter`, and `TIAEvidenceD03ReceiptBindingReadService`.
- Deterministic synthetic authorization, source-policy and model-processing-transfer ports, plus an in-memory document-byte fixture.

The separate D03 connection is intentional. TIA/Foundation rollback does not claim to roll back D03 read authorization or D03 read-back audit events.

## 2. Acceptance traceability

| Acceptance assertion | Executable evidence | Persisted/read-back evidence | CI evidence |
|---|---|---|---|
| Exact D03 source/project/evidence read and typed byte receipt | Integrated test above; D03 application-service and adapter calls | Exact Business, request/project link, active project, evidence/source versions, document ref, digest, byte size, verifier and policy/transfer refs | PR #2119: PostgreSQL Conformance `51789150901`; Final Enterprise Batch `51789150960`; TIA Operational Acceptance `51789150897` |
| Binding + analysis rollback when Foundation audit append fails | Injected `tia.analysis.run` append failure in integrated test | No binding or commercial analysis survives; retry then persists both | PR #2119: same runs above |
| Source-record TOCTOU | PR #2123 integrated race during byte read-back | v4 receipt rejected after source advances to v5; no new TIA binding/analysis/report; stable retry creates new immutable snapshot | PostgreSQL Conformance `51792568192`; Final Enterprise Batch `51792568204` |
| Evidence/project TOCTOU and report fail-closed scope | PR #2125 integrated races and report fault injection | Evidence v2→v3 and project v2→v3 replacements fail closed; missing/cross-Business binding report reads fail; duplicate conflicting binding ID cannot overwrite | PostgreSQL Conformance `51793434354`; Final Enterprise Batch `51793434402` |
| Receipt-sensitive calculator invalidation | PR #2121 changes only approved source-record version | Landed Cost and dependent Profitability fingerprints recalculate; Shipping remains reusable; prior analysis/report snapshots remain unchanged | PostgreSQL Conformance `51791251382`; Final Enterprise Batch `51791251385`; TIA Operational Acceptance `51791251399` |
| Exact request/project-link renewal and same-receipt retry | PR #2127 transitions request IN_DISCOVERY → ON_HOLD → IN_DISCOVERY and links the new request version to D03 project v3 | New binding records exact request version/link/project v3; exact receipt retry reuses binding ID without duplicate row; link history retains old and new versions | PostgreSQL Conformance `51794068462`; Final Enterprise Batch `51794068399` |
| D03 repository is PostgreSQL and stale request link is rejected before D03 reads | PR #2130 changes the integrated journey to a separately migrated PostgreSQL D03 schema/connection and adds stale-link rejection | D03 audit count does not increase; TIA binding, analysis and report histories remain unchanged for stale request version; full binding history equality on exact retry; earlier report snapshots remain immutable | PostgreSQL Conformance `51794615690`; Final Enterprise Batch `51794615658`; DB2-L AST Census `51794615677`; Project Activity Ledger push `51794593234` and PR `51794615703` |

## 3. PR #2130 exact-head verification

- PR: [#2130](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2130)
- Exact validated head: `3ba9f468a8a30507eabded268e37e925592054d2`
- Merge commit: `1b144ad1642a60c1bd7a9c78c0141d5181650336`
- Project Activity Ledger push: `51794593234` — success.
- Project Activity Ledger pull request: `51794615703` — success.
- TIA PostgreSQL Persistence Conformance: `51794615690` — success.
- Final Enterprise Batch Acceptance: `51794615658` — success.
- TIA DB2-L AST Census: `51794615677` — success.

The Final Enterprise Batch completed its D03 integration contract tests, D03 authorized research read tests and one-shot D01–D09 acceptance steps successfully. A separate TIA Operational Acceptance workflow and W1 D05 census were not triggered for this test-only change; they are not represented here as passing on the #2130 head.

## 4. Remaining production-only decisions and evidence

The conformance chain above is not production readiness. These items remain open and must not be inferred from synthetic acceptance:

1. **Foundation identity and permission activation:** production workload identity, employee/role/assignment binding, exact Business authorization and approved permission catalogue/grants.
2. **D03 source-policy verification:** a concrete production `SourcePolicyVerifier` that resolves and verifies current terms, license, access and robots evidence for the exact source/version/scope/intended use. The current integrated test uses a deterministic test verifier.
3. **D03 model-processing transfer authorization:** production authorizer and permission binding for the exact source/evidence set, purpose and destination. The integrated test uses a deterministic test authorizer; no external transfer occurred.
4. **Evidence object storage:** production storage implementation, encryption/key custody, access controls, retention/deletion/legal hold and independent restore/failover evidence. The integrated test uses in-memory synthetic bytes; byte integrity is not source authenticity.
5. **D03 PostgreSQL runtime security:** migration enables RLS with no policies; non-owner runtime roles remain default-denied until an explicit authorized policy/role design is accepted and tested.
6. **Independent durability and audit assurance:** independent witness/failure domain, restore/failover and recovery evidence, EC-08 typed audit acceptance, W0/W1 and DB2-L closure.
7. **External provider/model activation:** source-specific external transfer approval, provider/account/credential selection and any paid usage require separate Owner authorization.
8. **Deployment and release:** TIA Production, Group shared engine and PostgreSQL Agent Runtime activation/cutover remain gated.

## 5. Current non-claims

- No live web retrieval or external source fetch was performed.
- No evidence bytes were transferred to an external model/provider.
- No model/provider call, paid usage, credential change, permission widening, deployment or production release occurred.
- D03 remains canonical for evidence metadata and bytes.
- TIA binding metadata records integrity/read-back lineage; it does not prove original source authenticity, legal truth, claim correctness or regulatory approval.
- `SOURCE_STATED` remains `SOURCE_STATED`; it is not promoted to `VERIFIED` by byte-read integrity.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING; DB2-L #1358 and TIA Production #455 remain OPEN / GATED; Group shared engine #521 remains open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

## 6. Next execution

The next useful package is not another D03 binding feature. Use this index to reconcile the existing acceptance into the TIA/Group gate evidence set, then work only on the production blockers that are safe and authorized: source-policy verifier contract, RLS/runtime authorization design, and provider-neutral storage/recovery requirements. Do not activate live sources, external transfer, production identity, credentials, deployment or release without the reserved Owner decisions.
