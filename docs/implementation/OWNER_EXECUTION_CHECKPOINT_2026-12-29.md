# Owner Execution Checkpoint — 29 December 2026

## Current mainline

- Research Run Coverage implementation PR #2260 merged by squash as `78f15144cbfc0239a6cc51a61cacd858bc5d9704`.
- Exact tested PR head: `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`.
- Follow-up documentation commits: `994d46c0e1b6f594a2c15a9eb34c13955962b3dd`, `a20668d1e3a0dadc69363b022edbaaf42223f556`, `be3844625f1a57db24f44f10ad548870241fcac3`.

## Delivered

- Payload-free `TIAResearchRunCoverage` immutable record.
- SQLite and PostgreSQL repositories with append/idempotency semantics and exact Business-scoped readback.
- Records bind Business scope, request ID/version, plan and payload digests, query coverage sets, provider/service/version, opaque usage reservation references, run status and timestamp.
- TIAApplication persists coverage after governed Research Desk execution and exposes `run_id` and `coverage_persistence_status` through the API.
- Search results remain available when coverage persistence is unavailable; the application does not issue a run ID in that case.
- PostgreSQL TIA composition and ordered migration plan include the new component. The coverage table migration precedes Business RLS enablement; a regression test protects this ordering.

## Exact-head validation

All checks passed on `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`:
- TIA PostgreSQL Persistence Conformance
- Final Enterprise Batch Acceptance
- TIA Operational Acceptance
- TIA Async Provider Usage
- TIA Adaptive Country Intelligence Integration
- TIA D03 Research Integration Contract Tests
- TIA Discovery and Website Provider Tests
- TIA Trade Discovery Evidence Chain Acceptance
- TIA DB2-L AST Census
- W1 D05 AST Census
- Project Activity Ledger

Post-merge Project Activity Ledger passed on merge commit `78f15144cbfc0239a6cc51a61cacd858bc5d9704`.

## Boundaries

- No raw query text, snippets, result titles/URLs, provider response bodies or secrets are persisted in Research Run Coverage.
- No provider accounts/credentials were created; no provider was activated; no live provider call, credit consumption, paid usage, target-site retrieval, model transfer, supplier communication, production migration application or deployment occurred.
- Run Coverage persistence is not the same as exact subset-retry execution or complete production acceptance.
- A missing run ID means subset retry cannot claim server-proven eligibility.

## Next execution

Implement authenticated, persisted-run-bound exact subset retry:
1. Load prior coverage by exact Business and run ID.
2. Verify same request ID/version, current plan digest and payload digest.
3. Accept only query IDs in the server-recorded incomplete/not-started sets; never replay completed IDs.
4. Reject cross-Business access, changed request/version/payload, arbitrary IDs, duplicate IDs, missing persistence and ambiguous timeouts.
5. Prepare a separate exact-subset disclosure bound to the exact subset request.
6. Reserve and settle a distinct provider usage record/receipt for the subset; retain prior-run linkage and idempotency.
7. Test partial provider success, provider failover, retries, duplicate prevention, authorization, PostgreSQL persistence and API behavior.

Continue the production-first TIA trade desk path. Provider activation, credentials, live external operations, paid services and deployment remain separately Owner-gated.


## Follow-on delivery — PR #2261 merged

- Merge commit: `5a3a011216224a2273f6f8ab9d0936bc26b9a5c5`.
- Exact tested head: `9a543c68c75464d44ad333ec1bfb2a88bf8e7fbb`.
- Implemented server-derived retry eligibility from persisted prior run only: definitive provider `provider_rate_limited` failures marked retryable and provider-not-started query IDs. Unknown transport outcomes do not create retry-eligible coverage.
- Exact Business/request/version/full plan/full payload binding; completed-query replay and arbitrary query IDs rejected.
- Separate prior-run-bound exact subset disclosure and authenticated retry execution endpoints; distinct governed provider invocation/usage reservation; cumulative coverage and prior-run lineage.
- Exact latest-head PostgreSQL Conformance, Enterprise Batch, Operational Acceptance, Async Provider Usage, Adaptive Country Intelligence, D03 Contract, Discovery Provider, Trade Discovery Evidence Chain, DB2-L Census, W1 D05 Census and Project Activity Ledger all passed.
- No live provider activity, credentials, credit consumption, paid usage or deployment.

## Next execution

1. Surface run IDs, coverage, retry eligibility, approval status and prior-run lineage in the TIA workspace/API.
2. Add provider-specific fallback retry only with a distinct provider-bound exact-subset disclosure and separate usage reservation/receipt.
3. Continue D03-authorized source inspection, evidence capture/read-back, counterparty/product/capability linkage and comparable-offer intake.
4. Keep account/credential provisioning, provider activation, live external calls, paid usage and deployment separately Owner-gated.


## Follow-on delivery — PR #2262 merged

- Merge commit: `aa5215e95052ea91c5a21fdf92a92b9800a49158`.
- Exact tested head: `b6417d7de0806a04e4e754480a48d7d08ed3b821`.
- Added bounded SQLite/PostgreSQL exact-Business run-history listing and audited `tia.request.read` application method.
- Added authenticated GET run-history API and read-only TIA Workspace history panel showing run lineage, query coverage, provider attribution, retry eligibility and stale-version warning. No raw query/provider payloads or opaque usage refs exposed.
- Exact latest-head Owner Dashboard Web Build, Playwright E2E, PostgreSQL Conformance, Enterprise Batch, Operational Acceptance, Async Provider Usage, Adaptive Country Intelligence, D03 Contract, Discovery Provider, Trade Discovery Evidence Chain, DB2-L Census, W1 D05 Census and Project Activity Ledger all passed.
- The history panel is read-only; initial run interaction and retry controls are next. Retry still requires exact prior-run-bound disclosure approval and governed execution.

## Next execution

1. Add initial Research Desk plan preview, disclosure preparation, visible approval state and execution controls in TIA Workspace.
2. Add exact-subset retry controls that only use server-derived eligible query IDs and require separate disclosure approval and execution idempotency.
3. Continue D03-authorized source inspection, evidence capture/read-back, counterparty/product/capability linkage and comparable-offer intake.
4. Keep provider activation, credentials, live calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


## Follow-on delivery — PR #2263 merged

- Merge commit: `4ac2e7c95597093ed15aa153bfac093ab804d679`.
- Exact tested head: `7cf0fc26d4e8d73d7583d09c21038715c2a330d9`.
- TIA Workspace now previews Research Desk plans without provider I/O, prepares exact provider-bound disclosure, shows query payload and approval/evidence metadata, refreshes approval status and executes only after primary disclosure is approved.
- Displays execution results, leads and persisted coverage; supports exact-subset retry from server-derived eligible IDs.
- Stable task execution idempotency and existing-reservation rejection prevent duplicate provider calls; a prior run can have only one retry child and subsequent retries advance from cumulative coverage. Initial disclosure retains rotating-key anti-replay.
- Exact latest-head Web Build, Playwright E2E, PostgreSQL Conformance, Enterprise Batch, Operational Acceptance, D03 Contract Tests, DB2-L Census, W1 D05 Census and Project Activity Ledger all passed.
- No provider activation, credentials, live calls, paid usage or deployment.

## Next execution

1. Surface the canonical Foundation Owner approval record/workflow in TIA Workspace without duplicating approval authority.
2. Continue D03-authorized source inspection, evidence capture/read-back, claim assessment and entity resolution.
3. Link verified product/capability claims to counterparties and implement comparable supplier-offer intake/evaluation.
4. Keep account/credential provisioning, provider activation, live calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


## Follow-on delivery — PR #2264 merged

- Merge commit: `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7`.
- Exact tested head: `2d0f7a02ce0d0776f7abb153cfc239143b522468`.
- Added authenticated Owner-only TIA decision route over the canonical Foundation `research.search.disclosure` ApprovalRequest.
- Route enforces exact Business/action binding and one correctly bound, registered, integrity-verified Foundation evidence record before delegating to Foundation's decision workflow.
- TIA Workspace exposes explicit approve/reject controls for primary/fallback and retry disclosures; rejection requires a reason. Provider runtime independently re-verifies current exact authorization before invocation.
- Exact PR-head Owner Dashboard Web Build, Playwright E2E, Final Enterprise Batch Acceptance, TIA DB2-L Census, W1 D05 Census and Project Activity Ledger all passed.
- No live disclosure was approved, no provider activation/credentials/search/credit consumption/external transfer/supplier communication/deployment occurred.

## Next execution

1. Verify post-merge mainline Web Build/E2E and Project Activity Ledger after documentation updates.
2. Continue D03 source evidence read-back and TIA claim assessment. The ClaimAssessment repository primitives still lack an authorized TIAApplication/API workflow; do not add a write path until exact permission, classification semantics, source hierarchy/corroboration and claim-specific freshness are grounded.
3. Link reviewed product/capability claims to counterparties and build supplier-confirmed comparable-offer intake/evaluation.
4. Keep account/credential provisioning, provider activation, live calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


> **POST-MERGE VALIDATION UPDATE — 29 December 2026:** After PR #2264 merged as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7`, mainline Owner Dashboard Web Build (#92), Owner Dashboard Playwright E2E (#90), W1 D05 AST Audit Producer Census (#1528) and Project Activity Ledger (#25320) all completed SUCCESS. The exact PR-head checks also all completed SUCCESS. The subsequent checkpoint/handover commits are documentation-only and do not change executable code; the next integrated PR's Project Activity Ledger check will reconcile those latest documentation commits. Current documented mainline head at this update: `f2a3ad816f76ffd98e925db8d21d0e8647bbb232`.


## Follow-on delivery — PR #2265 merged

- Merge commit: `984a641335bfeff2cd15d3d6ddbb20e0d9178b00`.
- Exact tested head: `43a6769caed9a40e1d9a56fea2ecb9e938dc267f`.
- TIA Workspace now renders every returned initial-run and exact-subset-retry lead with provider, query ID, title and URL.
- Only HTTP(S) links without embedded credentials are clickable. Results are labelled LEAD ONLY and are not verified identity, capability, stock, confirmed availability or binding offers.
- Raw result content remains session-visible only; run history persists coverage metadata, not provider result bodies.
- Exact PR-head Owner Dashboard Web Build, Playwright E2E, Final Enterprise Batch Acceptance and Project Activity Ledger all passed.
- No result persistence/promotion, target-site fetch, supplier contact, provider activation, credentials, credit consumption, paid usage, model transfer or deployment occurred.

## Next execution

1. Connect D03-authorized source/evidence read-back to TIA evidence and counterparty review without copying D03 evidence masters.
2. Reconcile the missing authorized ClaimAssessment facade/API and its unresolved classification semantics, source hierarchy, corroboration, claim-specific freshness and D05 action disposition. Do not reuse `tia.evidence.add` or silently widen the approved finite action list.
3. Link reviewed product/capability claims to counterparties and build supplier-confirmed comparable-offer intake.
4. Keep provider activation, credentials, live calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


## Follow-on delivery — PR #2266 merged

- Merge commit: `ecd972562aa2c6b55e6e44dc9699f3cef1dfe5f0`.
- Exact tested head: `6bd677f84fbc48b9391781d9bbec0bfd6f5f0bda`.
- Added read-only `GET /api/v1/tia/requests/{request_id}/d03-evidence` and a TIA Workspace panel.
- Reads only through the immutable project link for the exact current TradeRequest version and authoritative Foundation Business scope; rechecks active D03 project/version.
- TIA request-read and D03 research.read remain separate. Only safe evidence metadata is exposed; no document refs, storage refs, bytes or hashes. Credential-bearing source URLs are withheld.
- NOT_LINKED, STALE_LINK, DENIED and INCOMPLETE remain explicit; no project is guessed.
- Exact PR-head TIA Operational, PostgreSQL Conformance, D03 Contract, Web Build, Playwright E2E, Enterprise Batch, DB2-L Census, W1 D05 Census and Project Activity Ledger all passed.
- The feature requires a configured D03 read port and TIA project-link repository. The repository is optional in runtime composition; no migration was applied. No project-link creation action exists in the current D05 finite action set, so this PR adds no link-creation write path.

## Next execution

1. Resolve authorized TIA↔D03 project-link creation, including exact permission/action/resource/scope/audit/idempotency and immutable-version behavior; do not reuse another action.
2. Connect linked D03 evidence metadata to product/capability claim review.
3. Resolve ClaimAssessment write authorization and classification/source/corroboration/freshness semantics.
4. Continue supplier-confirmed offer intake and commercial evaluation.


## 2026-12-29 continuation — PR #2267 merged: Owner-only immutable TIA↔D03 project link

PR #2267 merged to `main` as `b0b93cf4434835b261a85fb03349551205d56dd7` from exact tested head `79da788e1d36a3f50e9ad83c3bb28d2a67e9418a`. This supersedes the #2266 note below that said no link-creation path existed.

- Added the exact delegated D05 EC-08 action `tia.research.project.link` on resource `tia_d03_research_project_link`, recorded in D05-W1-FND062-005 and the finite EC-08/FND-062 action set. It is FOUNDATION_ONLY and Owner-only; no new permission ID, role mapping or employee grant is created.
- Added CSRF-protected `POST /api/v1/tia/requests/{request_id}/d03-project-link?business_id=...` and the Workspace exact-project-ID control. It links only one existing ACTIVE D03 project version to the exact current TIA TradeRequest version in the authoritative Foundation Business scope.
- The operation requires D03 `research.read`, rechecks the TIA request version before writing, requires the link repository and Foundation audit to share the same physical database transaction, and rolls back the link if audit append fails. Exact replay returns the immutable existing link without a duplicate creation event; conflicting bindings are rejected. A D03 project version cannot be reused for another TIA request version.
- #2266's read-only `GET /api/v1/tia/requests/{request_id}/d03-evidence` and metadata-only Workspace panel remain. No document bytes, object refs or content hashes are exposed; unsafe/credential-bearing URLs are withheld. D03 remains evidence system of record.
- Exact PR-head CI SUCCESS: TIA Operational Acceptance #676, PostgreSQL Persistence Conformance #1163, D03 Research Integration Contract Tests #606, Owner Dashboard Web Build #99, Owner Dashboard Playwright E2E #97, Final Enterprise Batch Acceptance #5462, TIA DB2-L AST Census #1374, W1 D05 AST Audit Producer Census #1533, Project Activity Ledger #25414.

**Runtime boundary:** the PostgreSQL TIA project-link repository remains optional in composition, and its existing migration has not been applied. Both the D03 read port and project-link repository must be configured; otherwise the API reports unavailable. No D03 project or evidence was created/modified, no target site was fetched, no migration was applied, and no provider activation, credentials, paid usage, model transfer, supplier communication or deployment occurred.

**Governance boundary:** the exact EC-08 action is Owner-only and does not create/grant a permission. D05 FOUNDATION_ONLY classification is not production acceptance. D02 append acknowledgement/read-back/UNKNOWN handling, D01 idempotency, D04 minimization, Architecture/Security, W1/#521, DB2-L/#1358 and TIA Production/#455 remain open/gated.

### Next integrated execution

1. Verify/configure the existing PostgreSQL project-link repository and D03 read port in the approved runtime composition; do not apply the migration or change production runtime without the relevant Owner gate. Do not create a live link until an exact active D03 project ID and configured authorized runtime are available.
2. Connect linked D03 evidence metadata to TIA product/capability claims through provenance-only references; do not copy D03 masters or promote D03 VERIFIED to commercial truth.
3. Resolve the missing authorized TIA ClaimAssessment write facade and its exact action, classification, source hierarchy, corroboration and field-specific freshness semantics.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2268 merged: Owner-only ClaimAssessment workflow

PR #2268 merged to `main` as `bcbf29a68202591d6b771668db0e284764dcd4bd` from exact tested head `2340b483f67929c2e4b496e83953ed3af77d590a`.

- Added the exact D05-W1-FND062-006 disposition for only `tia.evidence.assess` on resource `claim_assessment`, EC-08 FOUNDATION_ONLY and Owner-only. No permission ID, role mapping or employee grant is created.
- Added `TIAApplication.assess_claim_as_owner` and CSRF-protected `POST /api/v1/tia/claim-assessments`. The facade requires an authenticated Foundation Owner context, exact Group/Company/Business scope, a registered Counterparty or TradeRequest, and every EvidenceItem reference to match the exact scope, subject and claim key.
- ClaimAssessment actor and timestamp are server-attributed. Assessment ID is deterministic from Owner, Business and `Idempotency-Key`; exact replay returns the original record without a second audit event, while same-key/different-payload conflicts.
- SQLite and PostgreSQL evidence repositories now support exact assessment read-back. Assessment persistence and minimal Foundation audit event share the caller-owned transaction; audit failure rolls back the assessment.
- All six existing EvidenceClassification values remain explicit Owner-authored labels. No automatic source hierarchy, corroboration count, freshness TTL, website verification or promotion to commercial truth was added. In particular, `confirmed`/`corroborated` are recorded as Owner-attributed assessment labels, not live supplier availability or binding offers.
- Exact PR-head checks all SUCCESS: TIA Operational Acceptance #678; PostgreSQL Persistence Conformance #1165; D03 Research Integration Contract Tests #608; Final Enterprise Batch Acceptance #5464; TIA DB2-L AST Census #1376; W1 D05 AST Audit Producer Census #1536; Project Activity Ledger #25446.

**Runtime/governance boundary:** no migration was applied, no production runtime changed, no D03 evidence master mutated, no source retrieved, no external model/provider invoked, no supplier communication or RFQ dispatch, no paid usage or deployment. D02 typed append acknowledgement/read-back/UNKNOWN, D01/D04, Architecture/Security, W1/#521, DB2-L/#1358 and TIA Production/#455 remain open/gated. The new API is an application capability, not proof of a live production workflow.

### Next integrated execution

1. Connect the Owner assessment workflow to the TIA Workspace for existing TIA EvidenceItems, with explicit display of scope, subject, claim, evidence refs, classification, rationale, actor and timestamp; no assessment of raw D03 metadata as if it were a TIA EvidenceItem.
2. Implement provenance-only TIA references to exact D03 evidence IDs/versions, preserving D03 as evidence system of record and preventing D03 VERIFIED from being promoted automatically to TIA commercial truth.
3. Add read-back/history for ClaimAssessment and ensure idempotent UI replay uses the same Idempotency-Key.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2269 merged: ClaimAssessment in TIA Commercial Workspace

PR #2269 merged to `main` as `19af6b966db946e6a2f390ad86b1d8049b48ab46` from exact tested head `9e76c9e42b9ce7c02ae35eb573a410e5966d8cb6`.

- Added Business-scoped ClaimAssessment history through the existing exact classified `tia.evidence.list` action and `tia.counterparty.read` scope authorization. Repository adapters now provide one bounded subject-history query in SQLite and PostgreSQL, avoiding per-claim N+1 reads.
- TIA Commercial Workspace now loads claim assessment history alongside source evidence and verification checks. Owner can select one or more evidence records belonging to exactly one claim, choose one of the six existing classifications, provide rationale, and submit using a stable Idempotency-Key.
- History displays assessment ID, claim/classification, exact evidence IDs, Owner employee attribution, timestamp and the explicit non-truth-promotion boundary. Existing verification checks remain separate from ClaimAssessment.
- Exact PR-head checks all SUCCESS: TIA Operational Acceptance #680; PostgreSQL Persistence Conformance #1167; D03 Research Integration Contract Tests #610; Final Enterprise Batch Acceptance #5466; TIA DB2-L AST Census #1378; W1 D05 AST Census #1539; Owner Dashboard Web Build #102; Owner Dashboard Playwright E2E #100; Project Activity Ledger #25474.

**Runtime boundary:** This is a Workspace/API integration, not a production activation. No migrations were applied, no D03 evidence master was mutated/copied, no provider activated, no external model transfer, supplier communication, RFQ dispatch, paid usage, deployment or production cutover occurred. Claim classifications remain explicit Owner-attributed assessments, not automatic proof of current capability, stock or binding offers.

### Next integrated execution

1. Connect the existing TIA D03 receipt-binding reader to an explicit Owner review flow for evidence references, using the established typed byte-read receipt and exact project/source/evidence versions; do not create a parallel D03 evidence store.
2. Expose D03 receipt-binding history next to the ClaimAssessment history while preserving D03 as evidence system of record and its status as distinct from TIA commercial assessment.
3. Resolve source hierarchy, independent corroboration and field-specific freshness semantics through evidence-backed policy, without inventing universal TTLs.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2270 merged: exact TIA↔D03 capability provenance preview

PR #2270 merged to `main` as `4f0b460c7d440531bef20f0a5fc443ea277820ea` from exact tested head `c6b4a72d3ca2eeac7d3c3cdb987ff4a62349249b`.

- Added `TIAApplication.preview_capability_evidence_provenance_as`, CSRF-protected POST `/api/v1/tia/requests/{request_id}/capability-evidence-provenance`, typed client support and a per-evidence preview control in TIA Commercial Workspace.
- The user selects one exact TIA counterparty EvidenceItem, capability family and source-grounded activity. TIA builds an ephemeral WP-2 assertion with the original EvidenceItem observation and `UNASSESSED` state; no capability assertion is persisted.
- The preview reads only through the exact immutable current-request D03 project link and D03 `research.read` contract. It matches source URLs byte-for-byte; no URL normalization, hostname/company-name matching, target fetch or source-content copy.
- D03 pages are read in a bounded maximum of five pages × 100 records. Every page must preserve the same request version, immutable project link, scope, query fingerprint, snapshot and ordering. The set must end in a terminal `COMPLETE` page before matching. Incomplete, denied, drifting or over-limit reads produce a gap and no match.
- Exact D03 evidence IDs/versions/status/publisher/title/timestamps are returned as metadata only. `CAPTURED`/`REJECTED` warnings remain visible. D03 `VERIFIED` is not TIA claim verification, supplier qualification, current capability, stock or offer confirmation.
- This is a read-only composition over existing `tia.counterparty.read`, `tia.evidence.list`, `tia.request.read` and D03 `research.read` paths. No new permission, Foundation action, D05 disposition, evidence master, data classification or retention decision is introduced.

**Exact PR-head validation all SUCCESS:** TIA Operational Acceptance #684; PostgreSQL Conformance #1171; D03 Contract Tests #614; Enterprise Batch #5470; DB2-L AST Census #1382; W1 D05 Census #1544; Web Build #107; Playwright E2E #105; Project Activity Ledger #25508. Post-merge checks: Project Activity Ledger #25512 and W1 D05 Census #1545 completed SUCCESS; Web Build #108 and Playwright E2E #106 were still running at this documentation update and must be refreshed before further merge/production claims.

No D03 project/evidence mutation, target-site retrieval, capability persistence, migration, provider activation, credentials, paid usage, model transfer, supplier communication, deployment or production cutover occurred.

### Next integrated execution
1. Connect the existing TIA D03 receipt-binding reader to an explicit Owner review flow for exact project/source/evidence versions and typed byte-read receipts; do not create a parallel evidence store.
2. Expose D03 receipt-binding history alongside ClaimAssessment history while keeping D03 as evidence system of record and preserving the difference between D03 evidence verification and TIA commercial assessment.
3. Resolve source hierarchy, independent corroboration and field-specific freshness semantics without universal TTL assumptions.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2271 merged: Owner D03 receipt-binding history review

PR #2271 merged to `main` as `5c4970c14b30a1b765f35592f0099c889f51422b` from exact tested head `5edbd7d24bb3484a5327314c48c8b79c6ac18318`.

- Added exact D05 action `tia.evidence.d03_receipt_binding.list` on resource `tia_d03_receipt_binding_collection`, EC-08 FOUNDATION_ONLY under D05-W1-FND062-007. The action is Owner-only; no permission ID, role mapping or employee grant is created.
- Added `TIAApplication.list_counterparty_d03_receipt_bindings_as_owner` and GET `/api/v1/tia/requests/{request_id}/counterparties/{counterparty_id}/d03-receipt-bindings`. The method checks the authenticated Owner identity and matching Business authorization actor before repository reads, exact Group/Company/Business scope, and a shared physical transaction connection across Foundation/TIA repositories.
- The Owner Workspace now displays immutable receipt-binding history alongside ClaimAssessment history. Each binding is classified CURRENT, HISTORICAL, LINK_MISSING, LINK_CONFLICT or LEGACY_UNBOUND by comparing the stored request version and exact immutable project-link/project identity. The result exposes an explicit history-complete/truncated flag.
- Existing receipt metadata is preserved: TIA/D03 evidence IDs and versions/status, D03 project/source versions, source URL, opaque document reference, digest, byte size, storage verifier, verification/policy/transfer references, purpose, destination class and verified timestamp. No document bytes, download/export or D03 re-read occurs.
- The exact Foundation audit action is appended in the same transaction. Audit append failure withholds the response. This does not close D02 typed acknowledgement/read-back/UNKNOWN handling.
- The PostgreSQL receipt-binding repository is already part of `src/tia/postgres_runtime.py` composition and the existing migration bundle. Its migration has not been applied here; the immutable project-link repository/read port remains a required runtime dependency for current-vs-historical reconciliation.

**Exact PR-head validation all SUCCESS:** TIA Operational Acceptance #687; PostgreSQL Conformance #1174; D03 Contract Tests #617; Enterprise Batch #5473; DB2-L AST Census #1385; W1 D05 Census #1548; Web Build #110; Playwright E2E #108; Project Activity Ledger #25607. **Post-merge checks all SUCCESS:** W1 D05 Census #1549; Project Activity Ledger #25609; Web Build #111; Playwright E2E #109.

No migration was applied, no runtime/production activation occurred, and no D03 project/evidence was read, mutated or re-fetched by the history endpoint. No document bytes/download/export, provider activation, credentials, paid usage, model transfer, supplier communication, deployment or production cutover occurred.

### Next integrated execution
1. Perform a read-only preflight of the deployed/approved PostgreSQL migration ledger and exact D03 project-link/read-port composition for receipt history. Do not apply migrations or change production runtime without the Owner production gate.
2. Reconcile the receipt-binding producer with D02 typed append acknowledgement, exact read-back, restart durability and UNKNOWN handling; same-connection transaction tests alone are not production audit acceptance.
3. Implement field-specific source hierarchy, independent corroboration and freshness semantics without universal TTL or promoting D03 status to commercial truth.
4. Continue supplier-confirmed comparable-offer intake and evidence-backed landed-cost/time/risk comparison.


## 2026-12-29 continuation — PR #2181 merged: authenticated immutable Intake mapping writer

PR #2181 merged to `main` as `2c5377c275d6b66eb6191782aa48123ba8d31b42` from exact tested head `a468866f7bf6ac1781056d97b7b3f224f875eb39`, after reconciliation against `main` at `9b01e98ddae055adef13da8e87150499b92c5753`. The merged change set contains 31 files (3,382 additions / 331 deletions); the PR was refreshed on the current mainline rather than leaving the original branch stale or opening a replacement PR.

- Added the authenticated `TIAApplication.create_intake_payload_mapping_set_as` write path. It requires the exact Business-scoped Foundation permission `tia.intake.payload_mapping.write`, trusted actor-kind resolution, current Intake/request context, exact D03 provenance, source-policy verification for the mapping purpose, and evidence read-back before creating an immutable mapping set.
- Added PostgreSQL persistence for immutable mapping-set revisions and field mappings, with the corresponding append-only audit outbox and row-level security migration. The repository and migration code are present; this merge did not apply a database migration.
- Added the typed `PostgreSQLIntakePayloadMappingAuditRelay` and its caller-scheduled delivery contract. Its presence is not evidence of a deployed production scheduler, durable Foundation acknowledgement/read-back, or active delivery.
- Connected the authenticated Intake task host to the verified mapping set and exact D03 provenance so task enqueue and immutable provenance persistence are covered by the same PostgreSQL unit of work. D03 remains the evidence system of record; TIA stores exact references and mapping decisions rather than duplicating D03 evidence.
- Added authenticated D03 source-policy verification receipt contracts and the PostgreSQL reader composition needed by the Intake mapping path.

**Exact PR-head validation all SUCCESS:** TIA PostgreSQL Persistence Conformance; Final Enterprise Batch Acceptance Tests; TIA Agent Runtime Tests; TIA D03 Research Integration Contract Tests; TIA D03 Evidence Capture Integration Tests; TIA Async Provider Usage Tests; TIA Operational Acceptance; TIA Trade Claim D03 Integration Tests; TIA Trade Discovery Evidence Chain Acceptance; TIA DB2-L AST Census; W1 D05 AST Audit Producer Census; Project Activity Ledger; and append-event. **Post-merge validation:** Project Activity Ledger and W1 D05 AST Audit Producer Census both completed SUCCESS.

**Governance and production boundary unchanged:** this merge did not register or grant `tia.intake.payload_mapping.write`, approve the D05 disposition for the `tia.intake.payload_mapping.create` action, activate a production writer/relay, apply migrations, provision credentials, perform target-site retrieval, transfer source data to an external model, contact suppliers, or deploy/cut over production. The new code remains fail-closed until the required permission/action disposition, D02 audit acknowledgement/read-back, and runtime composition gates are satisfied. W0/W1 status is not closed by this PR.

### Next integrated execution

1. Complete the exact D05 action disposition and Foundation permission registration/grant through their authorized governance paths; do not infer approval from code merge or passing tests.
2. Wire the caller-scheduled mapping audit relay only after exact D02 append acknowledgement, same-event read-back, restart durability and UNKNOWN handling are established.
3. Complete a read-only PostgreSQL migration/runtime preflight before any Owner-authorized production activation; do not apply migrations or activate the writer as part of this documentation update.
4. Continue the independent D03 receipt-binding history, Research Run Coverage and supplier-confirmed comparable-offer work without making them depend on this writer's production activation.
