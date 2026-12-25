# TIA ↔ D03 Receipt Binding Acceptance Matrix — 2026-12-25

## Purpose and boundary

This matrix consolidates consumer-side acceptance evidence for the trusted D03 evidence read-back and immutable receipt-binding chain. It is a traceability index, not a production authorization, source-authenticity statement, or release acceptance.

D03 remains canonical for research evidence metadata and bytes. TIA persists immutable binding metadata/references and attaches them only to exact mapped `SOURCE_STATED` analysis inputs. Byte integrity does not prove original source authenticity, legal truth, or claim approval; `SOURCE_STATED` is not promoted to `VERIFIED`.

All composed D03 acceptance described here uses deterministic synthetic D03 records, test-only authorization/policy ports, and an in-memory byte reader. No live external retrieval, external byte transfer, model/provider invocation, paid usage, credential/permission change, deployment, or production activation occurred.

The integrated journey uses `PostgreSQLResearchRepository` for D03 records on a separate disposable PostgreSQL schema/connection, independent of the shared TIA/Foundation connection. Synthetic authorization/policy/transfer ports and in-memory bytes remain test-only.

## Acceptance traceability

| ID | Contract / failure mode | Implementation / persisted result | Acceptance evidence |
|---|---|---|---|
| D03-BIND-01 | Trusted TIA request → exact immutable request/project link → active D03 project → evidence and approved-source snapshots → typed byte-read receipt | `TIAEvidenceD03ReceiptBindingReadService`; `D03ResearchApplicationServiceAdapter`; `D03ResearchEvidenceReadBackAdapter` | PR #2117; `tests/test_tia_d03_receipt_binding_read_service.py`; PostgreSQL run `51785776243`; D03 contract `51785776247`; TIA Operational `51785776230`; Final Batch `51785776251`. Exact head `25fbe94f48304ad480bb5e28c4a393812bccfbda`. |
| D03-BIND-02 | Exact Business, request/version, project-link/project version, evidence identity/version, source URL, current APPROVED source version, digest and receipt | Append-only `TIAEvidenceD03ReceiptBinding`; server-resolved refs attach only to mapped SOURCE_STATED provenance; refs enter calculation fingerprints | PR #2117, exact-head tests above; adversarial reader tests for stale request link, project/source drift and digest mismatch. |
| D03-BIND-03 | PostgreSQL composition exercises actual D03 application service/read-back, not a fake binding reader | Real `ResearchIntelligenceApplicationService` fixture; versioned D03 source/project/evidence; exact byte read-back and D03 audit events | PR #2119; PostgreSQL `51789150901`; TIA Operational `51789150897`; Final Batch `51789150960`. Exact head `1653260d9394191f4b46d703d788b61bb839bac5`. |
| D03-BIND-04 | Foundation audit append failure rolls back new TIA binding and analysis in caller-owned PostgreSQL UoW | Injected `tia.analysis.run` append failure; no new binding or analysis survives; retry succeeds | PR #2119; PostgreSQL run `51789150901`. D03 read-back audit remains a separate D03 stream. |
| D03-BIND-05 | Report 7C carries immutable binding detail and fails closed for missing/cross-scope/mismatched binding | `TIAReportService` resolves persisted bindings; renders TIA/D03 evidence, request/link/project/source versions, document ref, digest/size/verifier, verification/policy/transfer refs, purpose/destination and verified time | PR #2119 PostgreSQL `51789150901`; missing/cross-Business report rejection in PR #2125 PostgreSQL `51793434354`. |
| D03-BIND-06 | Receipt/source version changes only affected calculator fingerprints and declared dependents | Calculator fingerprints participate in operational module fingerprints; calculator metadata refreshes after readiness-result carry-forward | PR #2121; PostgreSQL `51791251382`; TIA Operational `51791251399`; Final Batch `51791251385`. Exact head `af2befad725e83ba26228d8b8f27895b38530cc0`. |
| D03-BIND-07 | Approved-source TOCTOU during byte read-back is rejected; stable retry succeeds | Post-read source snapshot comparison; Foundation authorization attempt remains audited; stable v5 retry creates new binding | PR #2123; PostgreSQL `51792568192`; Final Batch `51792568204`. Exact head `9a22f211e956602695d30dbe2504227c102012ec`. |
| D03-BIND-08 | Evidence-version and active-project TOCTOU are rejected; duplicate identity, missing binding and cross-Business report snapshot fail closed | Post-read evidence/project comparison; append-only duplicate conflict; report lookup requires exact Business scope | PR #2125; PostgreSQL `51793434354`; Final Batch `51793434402`. Exact head `962d3104d37acef521ceb99fb4ce1cbad886a3c4`. |
| D03-BIND-09 | Replaced D03 project cannot be silently substituted under old immutable TIA link | Request transitions `IN_DISCOVERY → ON_HOLD → IN_DISCOVERY` advance request version; new link binds exact version to D03 project v3; old link remains | PR #2127; PostgreSQL `51794068462`; Final Batch `51794068399`. Exact head `f07ba02f7db1c78fb19b877ecf470754561820d9`. |
| D03-BIND-10 | Exact same-receipt retry does not create duplicate binding row | Deterministic exact receipt resolves to same binding ID; append-only history count unchanged | PR #2127 PostgreSQL run `51794068462`; conflicting same-ID snapshot rejected in PR #2125. |
| D03-BIND-11 | D03 PostgreSQL repository is isolated from the TIA/Foundation UoW; stale request-version link is rejected before D03 reads | Separate disposable D03 PostgreSQL schema/connection with migration v1; stale-link attempt leaves D03 audit count and TIA binding/analysis/report histories unchanged; renewed link and same-receipt retry retain exact immutable binding/report history | PR #2130; PostgreSQL Conformance `51794615690`; Final Enterprise Batch `51794615658`; DB2-L AST Census `51794615677`; Project Activity Ledger push `51794593234`, PR `51794615703`. Exact head `3ba9f468a8a30507eabded268e37e925592054d2`; merge `1b144ad1642a60c1bd7a9c78c0141d5181650336`. |
| D03-BIND-12 | D03 PostgreSQL RLS is default-deny for non-owner runtime roles when no explicit scope policy exists | An ephemeral non-owner role with ordinary SELECT/INSERT grants sees zero rows and cannot insert into RLS-enabled D03 records; role/grants are removed after the test. No production role or policy is created. | PR #2136; PostgreSQL Conformance `51795706769`; Final Enterprise Batch `51795706789`; DB2-L AST Census `51795706900`; Project Activity Ledger push `51795657259`, PR `51795706738`. Exact head `533f118e01fd87c38bdd067d3ae0e6974d90ebea`; merge `5ac5576b29c041678ff0a10f9d1e0c146157da56`. |
| D03-BIND-13 | Model-processing transfer authorization is bound to exact project and evidence snapshot | Typed decision binds source/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 hashes, purpose, destination, policy receipt and expiry; each byte read rechecks project/evidence version and digest. Mismatched authorizer snapshots fail before storage read and transfer-authorization audit. | PR #2139; D03 Contract `51797600357`; PostgreSQL Conformance `51797600356`; Final Enterprise Batch `51797600379`; DB2-L `51797600406`; W1 D05 `51797600344`; Project Activity Ledger push `51797595226`, PR `51797600375`. Exact head `fa515cbc52f47ec2fc961de0e09b0dd998afe5e2`; merge `c6b7f59299a2b6afde735748442e4839f7c48c4f`. |
| D03-BIND-14 | Transfer authorization and source-policy receipt remain valid at point of use throughout bounded byte-read batches | Both validity intervals are rechecked immediately before and after each object read; expiry during a batch stops subsequent reads and emits no expired read-back receipt/audit | PR #2143; D03 Contract `51816268738`; PostgreSQL `51816268729`; Final Batch `51816268708`; DB2-L `51816268687`; W1 D05 `51816268829`; Ledger `51816268681`. Exact head `3e5a4af7c168eaf82d146c82fd0130970e82c4f7`; merge `96647478c42cfcb95a8bd46c3ccc74a209feb5a7`. |

## Merged implementation and documentation closeouts

| PR | State | Purpose |
|---|---|---|
| #2117 / #2118 | MERGED | Trusted D03 receipt acquisition, TIA binding persistence, calculation provenance and initial report reference; documentation closeout |
| #2119 / #2120 | MERGED | Actual D03 application-service/read-back acceptance, report 7C detail and atomic audit rollback; documentation closeout |
| #2121 / #2122 | MERGED | Receipt-sensitive calculation fingerprints, selective invalidation and immutable history; documentation closeout |
| #2123 / #2124 | MERGED | Source-version TOCTOU rejection and stable retry; documentation closeout |
| #2125 / #2126 | MERGED | Evidence/project TOCTOU, duplicate/missing/cross-Business adversarial acceptance; documentation closeout |
| #2127 / #2128 | MERGED | Exact request/project-link renewal and same-receipt retry; documentation closeout |
| #2130 | MERGED | Separate PostgreSQL D03 repository, stale request-link fail-closed proof and exact retry/report-history strengthening |
| #2131 | MERGED | Consolidated acceptance matrix and Owner gate index |
| #2133 | MERGED | Production authority gap and explicit Owner decision packet |
| #2136 | MERGED | Non-owner D03 PostgreSQL runtime role is proven default-deny without RLS scope policies |
| #2139 | MERGED | Model-processing transfer authorization binds exact project/evidence versions and content digests; per-read recheck |
| #2143 | MERGED | Transfer and source-policy receipt expiry revalidated before/after each evidence byte read |

## CI run index

All listed implementation heads passed PostgreSQL Persistence Conformance and Final Enterprise Batch. Additional TIA Operational Acceptance, D03 Contract, DB2-L and W1 D05 runs are recorded above or in the linked PRs.

PR #2136 additionally passed PostgreSQL Persistence Conformance `51795706769`, Final Enterprise Batch `51795706789`, DB2-L AST Census `51795706900`, and Project Activity Ledger push/PR `51795657259` / `51795706738`. This test proves only default-deny behavior for a disposable non-owner role; it does not define production tenant policies.

PR #2139 passed D03 Research Integration Contract Tests `51797600357`, PostgreSQL Persistence Conformance `51797600356`, Final Enterprise Batch `51797600379`, DB2-L AST Census `51797600406`, W1 D05 AST Census `51797600344`, and Project Activity Ledger push/PR `51797595226` / `51797600375`. Exact head `fa515cbc52f47ec2fc961de0e09b0dd998afe5e2`; merge `c6b7f59299a2b6afde735748442e4839f7c48c4f`. This is a typed-contract and synthetic-port proof only; no production transfer authorizer or external transfer was activated.

Documentation-only PR #2128: Project Activity Ledger PR run `51794341475` initially encountered a transient GitHub API/Unicorn response. Only the failed ledger job was rerun and succeeded. Final Enterprise Batch run `51794341511` succeeded. No code change was made for this infrastructure retry.

## Production-only Owner decisions — still open

| Gate | Required Owner decision / evidence | State |
|---|---|---|
| Foundation identity/session/permission | Authorize production identity, session, Business scope and least-privilege permission wiring | NOT ACTIVATED |
| D03 source policy | Approve production D03 source-policy authorizer and exact permitted-use evidence | TEST PORTS ONLY |
| D03 PostgreSQL runtime security | Define and verify exact runtime roles/RLS policies; migrations remain default-deny until explicit policies are accepted | DEFAULT DENY TESTED; PRODUCTION POLICIES NOT CONFIGURED |
| Evidence storage and key custody | Approve production object storage, encryption/key custody, retention/deletion/legal hold and access controls | NOT PROVEN |
| Durability and recovery | Approve independent backup/restore, failover, monotonic witness, retention and RPO/RTO targets | NOT PROVEN |
| External transfer/provider | Explicitly authorize live evidence-byte transfer, external model/provider, provider account/credentials and paid usage | NOT AUTHORIZED |
| Deployment/release | Explicitly authorize deployment, cutover and production gate acceptance | NOT AUTHORIZED |

## Overall project gate state

- W0: ACTIVE / NOT CLOSED.
- W1: OPEN / BLOCKING.
- DB2-L #1358: OPEN / GATED.
- TIA Production #455: OPEN / GATED.
- Group shared engine #521: OPEN.
- PostgreSQL Agent Runtime: `NON_ACTIVATABLE`.

This matrix indexes consumer-side contract/conformance evidence only. It does not close production gates or transfer D03 system-of-record ownership to TIA.


## Production authority gap companion

See `TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md` for the verified protocol-only status of the D03 source-policy/model-processing authorizers and the exact Owner decisions/evidence required before production activation. The acceptance matrix remains consumer-side conformance evidence, not production authorization.
