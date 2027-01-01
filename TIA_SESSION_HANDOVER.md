## Continuation override — PostgreSQL-backed evidence byte read-back hardening (PR #2108 MERGED)

- PR #2108 merged to `main` as `d1200c74df268ebd1014ad8c31c318805a1cabaa` from exact validated head `9482103c429458d556db056b209ddc0c64318d29`.
- Replaced the in-memory content adapter in the PostgreSQL Foundation evidence read-back integration test with the existing filesystem-backed content store while retaining the actual PostgreSQL Foundation metadata repository.
- Recreated the storage adapter and reader against the same temporary filesystem root and proved exact bytes remained readable after adapter recreation.
- Negative coverage proves modified bytes and missing bytes fail closed even when PostgreSQL metadata retains `INTEGRITY_VERIFIED`; exact Business-scope mismatch remains covered.
- Exact-head workflows passed: TIA PostgreSQL Persistence Conformance (run 51776637037), Final Enterprise Batch Acceptance (run 51776637052), TIA DB2-L AST Census (run 51776637015), Project Activity Ledger (run 51776637014).
- Boundary: local filesystem adapter lifecycle/read-back only. This does not prove multi-host durability, backup/restore/failover, encryption at rest, retention/deletion enforcement, malware scanning, production object storage, independent witness durability, D03 authoritative policy verification or live-source authenticity.
- No new production storage configuration, live retrieval/transfer, paid provider, credential change, deployment or release occurred.

### Next integrated execution

1. Close documentation for #2108 and keep the distinction between PostgreSQL metadata persistence and evidence-byte storage explicit.
2. Extend the composed TIA → Foundation → D03 journey so its exact TIA evidence reference, Foundation registry metadata, filesystem-backed bytes, digest/size verification and D03 reader all share one assertion path.
3. Add adversarial cases for digest mismatch, missing object, wrong Business scope, wrong evidence reference and stale/replaced metadata; all must fail closed without upgrading source claims to VERIFIED.
4. Keep local filesystem proof separate from production object-store, encryption/key custody, retention, independent backup/restore/failover and witness acceptance.
5. Continue to leave W0/W1, DB2-L, TIA Production and Group shared-engine gates open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

> **AUTHORITATIVE CONTINUATION UPDATE — 25 December 2026, PR #2105 merged:** PR #2105 merged to `main` as `983faff3d96822f3aa7e937ab8d3b3eb104bc3eb` from exact validated head `5898fe208129fd75bd443e390f7cad599f567491`. Added immutable `AnalysisInputEvidenceLink` records with SQLite and PostgreSQL adapters, exact Business/Offer/version lookup, unique per-input/evidence identity and caller-owned transactions. Added PostgreSQL migration component `tia.analysis-input-evidence-links` and default-deny RLS security migration v3 without changing security migration v1/v2 checksums. TIA application/API can record Offer fact and non-Offer calculation-input mappings; authenticated actor attribution and mapping-review timestamps are server-bound. Every new SOURCE_STATED calculation input is resolved to exactly one MAPPING_REVIEWED mapping for each referenced EvidenceItem: Offer price/currency/quote-time/valid-until use exact OfferFactEvidenceLink; other cost/FX/selling inputs use exact AnalysisInputEvidenceLink matching input key, kind, value, unit, currency, base currency, Offer version and evidence ID. Mapping IDs are bound before calculation, persisted in immutable AnalysisInputProvenance, included in calculator input fingerprints, returned by the analysis API, displayed in the analysis UI and projected in report 7C. Validation is repeated inside the shared Foundation/TIA unit of work before commit; failures prevent the analysis/audit transaction from committing. Exact-head eight-workflow CI passed on `5898fe208129fd75bd443e390f7cad599f567491`: PostgreSQL Conformance run 51734292333; TIA Operational Acceptance run 51734292359; DB2-L Census run 51734292358; W1 D05 Census run 51734292323; Final Enterprise Batch run 51734292334; Project Activity Ledger run 51734292375; Owner Dashboard Web Build run 51734292419; Owner Dashboard Playwright E2E run 51734292338. The API supports mapping capture; the analysis UI currently displays mapping refs but does not yet provide a full interactive evidence-mapping capture form. MAPPING_REVIEWED remains association review only, not independent claim confirmation, source authenticity, evidence-byte digest/read-back, D03 verification or Foundation object-storage proof. No source refresh, live retrieval, external transfer, paid provider usage or production activation. Next: build the interactive mapping capture/review workflow in the UI; then connect mappings to authoritative evidence-byte integrity/read-back and D03 typed verification where available. Preserve SOURCE_STATED/UNVERIFIED; do not upgrade evidence presence or mapping review to VERIFIED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No deployment, cutover or production release is authorized.

> **AUTHORITATIVE CONTINUATION UPDATE — 25 December 2026, PR #2103 merged:** PR #2103 merged to `main` as `498ad93c158774d9c70d767b1d9e4dc32dc02c1c` from exact validated head `dbda9ebc64d9aba27cf7d3d3d61b19b8547c3e9e`. Added provider-neutral append-only `OfferFactEvidenceLinkRepository` with SQLite reference and PostgreSQL adapter, exact Business/Offer/version readback, ordered lookup, duplicate link-ID rejection and caller-owned transaction semantics. Registered PostgreSQL component migration `tia.offer-fact-evidence-links`; the new RLS enablement is security component migration v2 so the existing v1 security migration checksum remains unchanged. New table is included in the default-deny RLS inventory. PostgreSQL TIA runtime composes the repository on the same Foundation/TIA connection. Foundation-authorized application operations record a field mapping only after exact current Offer and Business-scoped TIA EvidenceItem readback, bind mapping/review actor to the authenticated principal, append Foundation audit, and validate complete reviewed coverage for the exact current Offer version. Exact composed PostgreSQL request-to-report journey persisted/read back ten material Offer field mappings and rejected a mismatched price snapshot. Exact-head CI passed on `dbda9ebc64d9aba27cf7d3d3d61b19b8547c3e9e`: PostgreSQL Conformance run 51731762921 (783 passed, 1 warning); TIA Operational Acceptance run 51731763027; DB2-L Census run 51731762914; W1 D05 Census run 51731762905; Project Activity Ledger run 51731763033; Final Enterprise Batch run 51731762897. Mapping review means field-to-source association review only; it is not independent claim confirmation, source authenticity, evidence-byte digest/read-back, D03 verification or Foundation object-storage proof. The new application operations are available, but commercial analysis does not yet require every SOURCE_STATED `AnalysisInputProvenance` item to carry an exact Offer fact mapping or input-specific evidence mapping. No live retrieval, source refresh, external transfer, paid provider use or production activation. Next package: bind each SOURCE_STATED analysis input to exact TIA EvidenceItem and, where it is an Offer fact, the exact reviewed `OfferFactEvidenceLink`; add typed input-specific mappings for non-Offer cost/FX sources; validate these bindings inside the same analysis UoW before commit; preserve ASSUMPTION/UNKNOWN states and never upgrade evidence presence or mapping review to VERIFIED. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No live source retrieval, external transfer, deployment or production release is authorized.

> **AUTHORITATIVE CONTINUATION UPDATE — 25 December 2026, PR #2101 merged:** PR #2101 merged to `main` as `be37de36764e4d0f7f8d173c8ffe27daa0cfd684` from exact validated head `28bf4a431c327583ae0ccbd9efa5cfb9837a21f2`. Commercial result contract v2 preserves offer source reference, quote timestamp, optional `valid_until`, source evidence IDs and offer version in immutable scenario snapshots; all are included in the Landed Cost input fingerprint. The prior v1 contract remains readable; v1 snapshots lacking quote validity are freshness UNKNOWN, not assumed fresh. Operational calculation freshness is a separate dimension: FRESH only when explicit source evidence and future validity bounds exist for the offer and all relevant source-stated inputs; STALE_INPUTS when any declared expiry is at or before the assessment time; UNKNOWN when evidence/validity is absent or invalid. No age threshold is inferred from quoted/observed timestamps. Operational module fingerprints include the freshness state, so crossing an explicit expiry creates a new immutable assessment version while historical CommercialAnalysisRecord and prior assessment versions remain unchanged. Reports 7A/7B/7C expose freshness and checked-at time; a complete numeric result remains visible but marked stale/unknown. Pre-freshness operational assessment records decode as freshness UNKNOWN. No source refresh, live provider call, new migration, paid usage, or production activation was added. Exact-head CI passed: PostgreSQL Conformance run 51730098921 (783 passed, 1 warning), TIA Operational Acceptance run 51730099016, DB2-L Census run 51730098937, W1 D05 Census run 51730098993, Project Activity Ledger run 51730098922 and Final Enterprise Batch run 51730098991. Next: connect caller-declared source provenance to the existing TIA evidence and OfferFactEvidenceLink records, proving exact Business/offer-version/source-evidence binding before any source-stated input is treated as independently verified. Until then, freshness is a bounded timestamp/evidence-presence assessment, not source authenticity or factual verification. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No live source retrieval, external transfer, deployment or production release is authorized.

> **AUTHORITATIVE CONTINUATION UPDATE — 25 December 2026, PR #2099 merged:** PR #2099 merged to `main` as `0762e98529e3cdac6ca54a909329694998f5bd57` from exact validated head `e4e8641e31e72047b9f5d28cb5bdc0782efab512`. Immutable OperationalAnalysisResult now carries a separate `OperationalCalculationStatus` (`NOT_CALCULATED`, `COMPLETE`, `INCOMPLETE`, `UNVERSIONED`) plus exact calculation ref, calculator ID/version, calculation input fingerprint and dependency calculation refs. OperationalAssessmentService resolves the exact Business/request-scoped CommercialAnalysisRecord and projects existing typed Landed Cost/Profitability results; it does not recalculate or duplicate numeric payloads. Profitability's persisted selling terms are checked independently of `saleable_quantity`, which remains an operational-readiness requirement but is not required for a per-tonne margin. Reports 7A/7B distinguish readiness from calculation state; 7C projects a complete per-tonne result even when operational readiness is incomplete for an unrelated missing quantity, and states that limitation. Legacy analysis references are explicitly `UNVERSIONED`; readiness-only compositions remain `NOT_CALCULATED`. Final exact-head workflows all passed: PostgreSQL Conformance run 51728622497 (780 passed, 1 warning), TIA Operational Acceptance run 51728622519, DB2-L Census run 51728622528, W1 D05 Census run 51728622524, Final Enterprise Batch run 51728622498 and Project Activity Ledger run 51728622561. An initial PostgreSQL test failure was traced to a shared test composition retaining a readiness-only `commercial_analyses=None` mutation; unittest cleanup now restores the original repository service, and the final exact-head run passed. No new database migration or parallel result store was added. Next: freshness-aware calculation validity for commercial input provenance and offer validity, so an expired source can be shown as stale without rewriting immutable historical results or inventing refreshed values. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No live provider, paid usage, external transfer, deployment or release is authorized.

> **AUTHORITATIVE CONTINUATION UPDATE — 25 December 2026, PR #2097 merged:** The versioned module-local commercial calculation package merged to `main` as `2f2ce0714b2b2752cd06b891ff7b159bd858055b` from exact validated head `83e8cdf599adeb0a17d070188a9fc2ac17504814`. The existing append-only `CommercialAnalysisRecord` is the canonical persisted calculation snapshot; no parallel result store or database migration was added. New records use result contract v1 with explicit `tia.landed_cost@1.0.0` and `tia.profitability@1.0.0`, separate SHA-256 fingerprints, typed per-tonne `ProfitabilityResult` records, and explicit prior-result reuse references. Legacy records decode as contract version 0 / unknown calculator version rather than being falsely labeled v1. Landed Cost and Profitability calculation are separated: selling-term-only changes reuse the prior landed-cost result and recompute only dependent profitability; identical profitability fingerprints reuse the prior typed result; landed-cost input changes invalidate both. The composed PostgreSQL/Foundation journey proves selling-only recalculation, exact provenance preservation, PostgreSQL read-back and report projection. Final exact-head workflows all passed: PostgreSQL Conformance run 51727509464 (780 passed, 1 warning), Final Enterprise Batch run 51727509490, TIA Operational Acceptance run 51727509426, DB2-L Census run 51727509475, W1 D05 Census run 51727509413, Project Activity Ledger PR run 51727509412 and push run 51727503524. This is per-tonne profitability only; saleable quantity is not used to infer total-deal profit, and no tariffs, taxes, freight/insurance quote, regulatory clearance or professional approval are calculated. Next: inspect whether the existing seven-module operational readiness/report contract can consume these module result references without duplicating commercial outputs; add only explicitly supported calculator adapters. Keep all other modules non-calculated until authoritative data/formulas exist. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No live provider, paid usage, external transfer, deployment or release is authorized.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 25 December 2026, after PR #2095:** PR #2095 is merged to `main` as `efc5a8650dd7f2c9f9d86a514616ef876015c87d` from exact validated head `1195b533f4f3d0defe61c8146f39b2c206c03284`. It adds authenticated `analyze_offers_and_assess_as(...)`: the existing deterministic Landed Cost/gross-margin analysis is persisted and its exact analysis ID is bound into the operational assessment in one shared Foundation/TIA PostgreSQL transaction, with both audit events in that transaction. It requires LANDED_COST selected on the exact stored request, exact request/Business scope, unique typed operational inputs, and rejects conflicting caller-supplied analysis references. The composed PostgreSQL/Foundation journey now verifies Shipping, Landed Cost and Profitability readiness, persisted reference and report section 7C outputs. The first exact-head CI run found an open-transaction ordering defect: the method read the request before standalone Foundation authorization. The fix moved authorization ahead of the shared transaction and moved request read/scope/module validation inside the shared transaction. All six required workflows passed on the exact final head: PostgreSQL Conformance run 51725808537, Final Enterprise Batch run 51725808535, TIA Operational Acceptance run 51725808629, DB2-L Census run 51725808604, W1 D05 Census run 51725808558 and Project Activity Ledger run 51725808547. This is an atomic integration of the existing calculator, not a general typed calculator-result history or true module-local numeric dispatch. It does not add total-deal profit, quantity-unit conversion, tariffs, taxes, freight/insurance rates or regulatory determinations. Next: define typed/versioned calculator results and persisted immutable calculation-run history, then implement module-local dispatch for explicitly supported calculators and declared dependents only. Preserve readiness/professional-review gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358, TIA Production #455 and Group shared engine #521 remain OPEN / GATED; PostgreSQL Agent Runtime remains NON_ACTIVATABLE. No live provider, external transfer, paid usage, credentials, deployment, cutover or production release is authorized.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 23 December 2026, after PR #1995:** PR #1995 is merged to `main` as `d23a01315238116bddeeec321e8b18f446d49a86`. It adds `src/tia/agents/task_payload_classification.py` and focused tests. The contract computes a canonical SHA-256 payload digest, requires complete non-overlapping JSON-leaf-path coverage by typed source bindings, binds the attestation to exact task/request/role/input-contract/Business scope/payload, validates time bounds, requires model_processing purpose and explicit provider-transfer permission, and derives the most restrictive source classification. Exact-head checks on `ee41c3daf0d7a33170b43bc8ef157ffdc9ed74b0` all succeeded: TIA Agent Runtime, Enterprise Batch Tests, both Census checks and both Append Event checks. Important limit: this is a resolver/validation contract only, not a concrete trusted D03/Foundation attestor; source/evidence/policy references are trusted-port assertions and are not independently verified by this class. No runtime composition was changed, and the default `FailClosedTaskClassificationResolver` remains BUSINESS_CONFIDENTIAL. No provider transfer, live model invocation, paid usage, credentials, production activation, deployment or release was authorized. Next engineering step: inspect the actual D03/Foundation typed provenance and policy-verification interfaces; implement a concrete adapter only if they can authenticate exact source/version/evidence/policy/purpose/transfer permission. Otherwise document the missing API and retain fail-closed behavior. Runtime injection already accepts the `TaskClassificationResolver.resolve(task)` protocol, so composition can be wired once a genuine trusted attestor exists. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. Historical snapshots below are retained for lineage and do not override this update or live GitHub evidence.

> **AUTHORITATIVE CONTINUATION OVERRIDE — 22 December 2026, after PR #1982 and current PR #1983 branch work:** The historical snapshots below predate several merged implementation increments; use this override plus live GitHub state as authoritative. PR #1948 atomically connected the PostgreSQL ToolBroker invocation ledger and typed source audit outbox; PR #1953 added the PostgreSQL ToolBroker composition factory. PRs #1955/#1958 add exact Foundation primary read-back recovery and a test against the actual Foundation audit store. PR #1959 adds D05 effect classification and the witness gate. PR #1962 adds the TIA-specific witness intent/receipt/store/coordinator and migration 0021. PRs #1974/#1976/#1978 harden checkpoint self-verification, signing-key binding, UNKNOWN after failed post-CAS read, and monotonic epoch transition. PR #1980 defines provider-neutral CP-01..CP-24 conformance; #1981 adds deterministic CAS fault harness; #1982 adds synthetic restore/anchor model. PR #1983 adds synthetic CP-19/20/22, explicitly leaves CP-21 unmodeled because the current port has no transaction API, and defines a CP-24 provider-drill evidence template. Its latest exact-head run failed only CP-22 due an inconsistent fixture (primary was initialized to the candidate while the test expected stale primary); the fixture is corrected in the latest branch commit and requires a fresh exact-head run. No CP-24 provider drill has run. These components remain provider-neutral/reference or synthetic evidence; they do not prove independent production witness, real provider restore/failover, cross-domain acceptance, or production readiness. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. Next execution focus after #1983 is the integrated PostgreSQL Agent Runtime vertical slice and Foundation workload identity/transaction acceptance—not more isolated checkpoint-only tests. No paid provider, credentials, live source retrieval, external transfer, deployment, cutover or production release is authorized.

# TIA Session Handover

**Last updated:** 2026-12-22
**Repository:** `hookaahookaa1-cyber/AI-Group-Enterprise-Platform`  
**Default branch:** `main`  
**Latest verified code baseline:** `bb884f6a72a85b87111dd6e1015848a6786d839a`

> **CURRENT HANDOFF — 22 December 2026:** Read the canonical [Owner Execution Checkpoint](docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-21.md) first. PRs #1942, #1944, #1945 and #1946 are merged. PR #1942 implements the Foundation typed PostgreSQL append/read/resolve port on the existing `audit_events` table. PR #1944 adds the PostgreSQL TIA ToolBroker source outbox and typed Foundation relay. PR #1945 corrects the exact eight D02-selected outcome allowlist and adds the outbox test module to the PostgreSQL conformance workflow. PR #1946 fixes the envelope contract: fixed `producer_event_name="tia.tool.invoke"`, with the selected semantic transition carried in `outcome`. Exact-head PostgreSQL Conformance passed **687 tests** on PR #1946, including the outbox tests; TIA Runtime, Enterprise Acceptance, W1 D05 Census, DB2-L AST Census and Project Activity Ledger also succeeded. These are code-level components only: the outbox is not yet wired atomically into `PostgreSQLTIAToolInvocationLedger` or ToolBroker; the current ToolBroker still uses the legacy sink. No production database migration was applied and no runtime activation is authorized. The interim D01 Owner-only operating model and cached READ_ONLY Option A were accepted and recorded in PR #1936; this is not independent D01 or Foundation/Architecture-Security acceptance. Keep the runtime `NON_ACTIVATABLE`, W1/#521 and DB2-L/#1358 and TIA Production/#455 open/gated. Next: wire the source outbox into the PostgreSQL invocation ledger and ToolBroker, proving atomic source-transition persistence and restart recovery before any activation. Historical sections below are retained for lineage and do not override this latest handoff or live GitHub evidence.

## Current continuation snapshot — 22 December 2026 (after PR #1946)

- PR #1932 remains the latest bounded PostgreSQL worker-loop recovery proof: actual PostgreSQL task, reconciliation, incident and notification stores plus Foundation workforce enumeration; Foundation workload authorization and synthetic recipient queue remain controlled test dependencies.
- PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`: typed Foundation append/read/resolve port on the existing `audit_events` table, with same-table additive migration component, exact primary read and caller-owned transaction semantics. No production DB migration.
- PR #1944 merged as `8c204f56ccc6d774459b42c0a9f9699f1ae33cf2`: one PostgreSQL TIA ToolBroker source outbox and typed Foundation relay. It stores immutable canonical envelope bytes, uses deterministic semantic transition identity, and separates source delivery state from business-effect state.
- PR #1945 merged as `659257eac8f6f2cd1ab4219626ab7b30a0ee5c30`: exact eight D02-selected `outcome` values, deferred generic denials/claim-conflict branches, and explicit PostgreSQL conformance workflow coverage for `tests/test_tia_postgres_tool_audit_outbox.py`.
- PR #1946 merged as `bb884f6a72a85b87111dd6e1015848a6786d839a`: fixes producer-action/outcome separation; `producer_event_name` is fixed to `tia.tool.invoke`, while `outcome` carries one of the eight selected rows.
- Exact-head PR #1946 checks succeeded: PostgreSQL Conformance **687 passed** including the new outbox tests; TIA Runtime, Final Enterprise Batch Acceptance including D01-D09, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- The original PR #1944 PostgreSQL run reported 675 existing tests but did not include the new outbox module because the workflow had an explicit test list; PR #1945 corrected that gap. Only the later 687-test runs are counted as outbox-specific conformance.
- Owner decision accepted 22 Dec 2026: interim Owner-only fail-closed operations and cached READ_ONLY replay Option A. This is an interim Owner disposition only—not independent D01, Foundation or Architecture/Security acceptance. No runtime behavior changes until the typed audit contract and cross-domain gates are satisfied.
- The PostgreSQL TIA runtime composition still excludes ToolBroker/ToolAuditSink. The new source outbox/relay is not yet wired to `PostgreSQLTIAToolInvocationLedger`; atomicity between invocation transitions and source intents is not yet proven. The current ToolBroker still uses `FoundationRegistryToolAuditSink`.
- Incident Registry and Notification Inbox remain separate transactions; the durable OPEN reconciliation case remains the incident-projection retry source. PR #1944's ToolBroker audit outbox is a distinct source-side audit delivery component, not a second incident-recovery queue.
- No second scheduler, incident-projection queue or mutable processed marker was introduced. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE. No production DB migration, live source activation, external HTTP, paid provider usage, credential change, deployment or production release occurred.

## 1. Purpose

This file is the operational continuity record for work performed across TIA project conversations. It is a checkpoint, not a replacement for the approved project specifications, architecture register, decision records, or GitHub source of truth.

When a new ChatGPT conversation is opened because the previous conversation reached its context limit, read this file first, then verify the live repository state before changing code.

## 2. Current project state

- The wider AI Group Enterprise Platform is being built before TIA production activation.
- **Phase 0–2:** accepted according to the project decision history.
- **Phase 3–5:** accepted as Reference Delivery, not Production.
- **Phase 6 – Enterprise Integration & Operational Acceptance:** in progress.
- **Phase 7 – Day-One Launch:** not started.
- **Phase 8 – Expansion:** not started.
- TIA production/operational launch remains paused until Phase 6 acceptance evidence and required operational controls are complete.
- Do not describe the system as production-ready or claim a production deployment unless new evidence proves it.

## 3. Governing source hierarchy

Use the following order when resolving project questions:

1. Explicitly approved Owner decisions and current decision records.
2. Current project specifications and architecture records.
3. Relevant project conversation history available in the current ChatGPT Project context.
4. New engineering inference, which must remain a proposal unless it falls within an already approved implementation boundary.

Primary project documents currently supplied in the ChatGPT Project:

- `01_MASTER_PROJECT_SPEC.md`
- `Appendix_A_TIA_Expanded_Business_Vision-1.md`
- `AI Group – Organizational & Leadership Manual.md`
- `Implementation_Master_Blueprint.md`
- `Architecture_Master_Register.md`

The GitHub repository is the source of truth for code and merged implementation state. ChatGPT Project documents are the source of approved specifications and decisions. Compare commits before assuming a project document or conversation snapshot reflects the latest code.

## 4. Key approved boundaries and decisions

- TIA is the first operating business of AI Group, not the only future business.
- AI Group is a digital organizational framework; do not assume it is an already registered legal holding company.
- Day-One TIA model: **Trade Facilitator & Commercial Intelligence**, not Principal Trading.
- Telegram is an interaction and notification channel, not the system of record.
- No paid provider, subscription, spending commitment, or new financial obligation without the required Owner approval.
- No provider selection is final for hosting, database, AI, Search, or Browser services unless a later approved decision says so.
- No independent central TIA Business Lead / ninth central employee is to be created.
- No standalone Contract & Entity Intelligence Agent is to be created; related functions belong in existing systems and architecture boundaries.
- REQ-0001's 30 meq/kg condition is permanently removed and must not be reintroduced.
- Architecture register AD-001 through AD-073 remains the approved baseline; do not create AD-074. AD-012-A is a principle and does not increase the core architecture count.
- The central organization baseline is eight central employees across nine central departments, as recorded in the current decision history.
- Venture evaluation, Owner decisions, task creation, task assignment, task dispatch, spending, company formation, and external commitments are separate authority gates. Approval at one gate must never be treated as approval at another.

## 5. Recent implementation state

### D07 Venture Intake
- Accepts an initial, incomplete venture idea and records hypotheses, assumptions, unknowns, constraints, and version history.
- Ready for Discovery requires the defined core hypotheses.
- User-provided source references are unverified references, not verified evidence.
- Intake does not approve a venture, form a company, spend funds, or create external commitments.

### D06 Financial Scenario Model
- Supports conservative/base/upside scenarios and calculations for revenue, costs, contribution, margins, CAC, cash flow, break-even, funding need, payback, undiscounted ROI, and sensitivity.
- Does not invent market data or FX rates and does not infer taxes, VAT, customs, financing, interest, inflation, or discounting.
- It is not a production Finance OS and does not itself authorize investment or payments.

### Venture Evaluation Orchestration
- Coordinates the intake brief with D07 and mandatory/conditional departmental workstreams.
- Requires an independent review gate.
- Produces a planning record; it does not dispatch tasks or authorize spending or commitments.

### Venture Evaluation Report
- Persists an immutable, structured report with 12 sections, departmental output references, claim classifications, evidence/assumption references, confidence, and source quality/freshness notes.
- Report creation fails closed unless both artifact verification and independent-review verification succeed.
- The report is not the Owner's final decision.

### Owner Decision Gate and API
- One immutable Owner decision per verified report.
- Supports: approve_proceed, approve_limited_pilot, request_more_information, defer, reject.
- Enforces override rationale, critical-risk acceptance, and measurable pilot success/stop criteria where applicable.
- Owner decision does **not** authorize task dispatch, spending, company formation, or external commitments.

### PR #398 — Non-persistent venture task draft previews
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/398
- Status: merged.
- Merge commit: `9b61478ea06268c34693ac966a34615b53c8dd6d`.
- Adds `src/group_operating_systems/strategy/venture_task_draft_preview.py` and six tests.
- Produces immutable, in-memory proposals from venture evaluation work packages.
- Preserves Foundation scope, department, purpose, deliverable contracts, evidence requirements, and dependency references.
- Does not persist tasks, assign employees, bind task IDs or task types, create tasks, or dispatch work.
- GitHub Actions acceptance run: **500 tests passed, 0 failures, 0 errors, 0 skipped**. This was the D01–D09/shared enterprise acceptance suite; TIA-specific tests remain deliberately excluded while the Owner pause is active.

### PR #399 — Session continuity handover
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/399
- Status: merged.
- Adds this `TIA_SESSION_HANDOVER.md` checkpoint and the resume procedure for context-limited conversations.
- Documentation-only change; it does not alter runtime behavior or authority.

### PR #400 — Venture task catalog readiness
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/400
- Status: merged.
- Merge commit: `e0a1e45ce0b7616f886f7dc086f6c55f18addf35`.
- Adds `src/group_operating_systems/strategy/venture_task_catalog_readiness.py` and five tests.
- Reports, per venture work package, whether a department catalog is missing, task definitions are missing, no approved task package exists, or an approved package still needs an explicit binding.
- Checks task, service, prompt, evaluation, and referenced tool approval states.
- Does not infer semantic equivalence, select a task definition, create an execution envelope, create/persist tasks, assign employees, or dispatch work.
- GitHub Actions acceptance run: **505 tests passed, 0 failures, 0 errors, 0 skipped**. This was the D01–D09/shared enterprise acceptance suite; TIA-specific tests remain deliberately excluded while the Owner pause is active.

### DEC-ORG-003 — Virtual AI-operated company and catalog approval
- Owner clarification approved 29 November 2026: the Owner is the sole human participant; CEO, department directors, specialists, reviewers and assistants are AI agents / virtual assistants with stable identities and scoped roles.
- Routine department task-definition/capability-package approval requires independent review plus joint internal approval by the active AI Group CEO and the relevant Department Director.
- Owner is removed from routine catalog approval, while retaining reserved human authority for legal, structural, material financial, external-commitment and production-launch matters.
- AI agent approval is internal governance only. It does not make an agent a legal person or signatory and does not authorize spending, task dispatch, external commitments, incorporation or production launch.
- Both approver acts must come from distinct active principals and bind the exact package version and scope. If one agent holds both roles, it cannot satisfy both approvals.
- Policy documented in `docs/governance/VIRTUAL_COMPANY_OPERATING_AND_APPROVAL_MODEL.md` and recorded in `docs/governance/DECISION_REGISTER.md` as DEC-ORG-003.

### PR #401 — Virtual AI-operated company governance
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/401
- Status: merged; merge commit `84f44e84987f82f6f9c41cb8f413f88f6908b78e`.
- Records DEC-ORG-003: the Owner is the sole human participant; CEO, Department Directors, specialists, reviewers and assistants are AI agents / virtual assistants with stable identities and scoped role assignments.
- Routine department task-definition/capability-package approval requires independent review plus joint internal approval by the active AI Group CEO and relevant Department Director.
- Owner is not a routine catalog approver; reserved human authority remains for legal, structural, material financial, external-commitment and production-launch matters.
- AI approvals are internal governance only, not legal signatures or independent legal authority. No Foundation permission was auto-granted.

### PR #402 — Pure catalog approval state machine
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/402
- Status: merged; merge commit `ab90c01d66c670ee5f6cb2473523d420ec1f3580`.
- Adds `src/group_operating_systems/catalog/approval_policy.py` and 12 focused tests.
- Requires distinct preparer, independent reviewer, CEO and Department Director principals.
- Requires both CEO and Department Director approvals after successful independent review; either order is supported.
- Binds each approval case to exact package reference/version, Foundation scope, and SHA-256 package fingerprint.
- Requires reasons for rejection/withdrawal and rejects invalid/terminal transitions.
- This is a pure state machine only: no trusted-context verification, Foundation authorization, active-role resolution, persistence, audit adapter, catalog activation, task creation, assignment or dispatch is implemented.
- GitHub Actions enterprise acceptance: **517 tests passed, 0 failures, 0 errors, 0 skipped**. The first run found one order-dependent final-status bug; it was corrected and the rerun on the final PR head passed.

### PR #404 — Catalog approval role-separation refinement
- PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/404
- Status: merged; merge commit `a50d6ec659d13b65e78c2832b0a3acd97ea7f6ed`.
- Clarifies the Department Director is accountable owner and may prepare the package directly or delegate drafting.
- The independent reviewer must be distinct from the preparer; CEO and Department Director must be distinct from each other and the reviewer. The Director may also be the preparer.
- GitHub Actions enterprise acceptance: **518 tests passed, 0 failures, 0 errors, 0 skipped**.

## 6. Current D07-to-D01 integration boundary

The existing D01 task creation application service is already present:

- `src/group_operating_systems/tasks/application.py`
- It requires a verified trusted request context, exact Foundation scope authorization, an approved department capability package, atomic task/contract/audit persistence, and creates only unassigned Draft tasks.
- Its package binder rejects task definitions, services, prompts, evaluations, and tools that are not approved or do not match exactly.

The current D01 seed catalog is under:

- `src/group_operating_systems/catalog/seeds/operations.py`

The current D01 service/task/prompt/evaluation/tool seed definitions are Draft. They are not yet eligible for task creation through the governed task creation service.

The new readiness assessment confirms catalog state but does not establish a semantic work-package mapping. Even an approved task package is only a department candidate until an explicit, reviewable binding exists.

The current catalog model exposes Draft, In Review, Approved, and Retired statuses, but no catalog lifecycle application service or catalog-specific approval permission was found in the current implementation. DEC-ORG-003 now approves the target policy: independent review plus joint active CEO and relevant Department Director approval. This policy does not itself grant Foundation permissions. Implement the lifecycle with composition-configured permission references and fail closed until the required explicit Foundation grants, active assignments, reviewer separation, persistence and audit adapters are configured.

Therefore:
- Keep PR #398's preview non-persistent.
- Do not bypass the catalog binder or synthesize task definitions merely to make a preview creatable.
- Do not assign or dispatch tasks as a side effect of Owner venture approval.
- The next engineering work should implement the application/persistence layer around the pure state machine: trusted-context revalidation, Foundation scoped permission checks, active CEO and Department Director assignment resolution, distinct independent reviewer resolution, exact package fingerprint recomputation, immutable approval persistence, and atomic audit. Do not activate the catalog until all adapters and explicit Foundation grants are composed and tested.
- After catalog lifecycle governance exists, add explicit reviewed bindings from venture work packages to department task definitions; only then consider separately authorized Draft task creation.
- Preserve exact scope, dependency, evidence, audit, idempotency, and least-privilege controls.

## 7. Phase 6 operational acceptance gaps

The implementation blueprint requires evidence for end-to-end workflows, monitoring, capacity, security, recovery, and cost controls. Known production gaps include:

- Production OIDC/session store and real identity/session revalidation.
- Real Foundation grants and permission enforcement in the deployed environment.
- Production database/storage, backup, and tested restore.
- Selected and approved AI/Search/Browser providers and their quotas/terms.
- External audit anchor and immutable retention controls.
- Monitoring, workers, deployment, incident handling, and degraded-mode operation.
- End-to-end acceptance evidence for the complete TIA request-to-report path.
- Verified cost/quota hard stops and prevention of unapproved paid fallback.
- Operational acceptance checklist and Owner launch decision.

Do not silently choose a provider, accept paid usage, or invent RTO/RPO/SLO targets. These require live evaluation, evidence, and/or Owner approval as specified by the blueprint.

## 8. Working method for the next conversation

At the start of a new conversation:

1. Read this handover file.
2. Read the relevant current source files and tests; do not rely on this summary as a substitute for code.
3. Check current `main`, open PRs, branches, latest commits, CI runs, and review state.
4. Check whether a prior PR was merged before repeating any work.
5. Continue from the next incomplete engineering task.
6. Use a feature branch and PR workflow.
7. Run focused tests and the relevant acceptance suite; report only results backed by CI or actual execution.
8. Keep changes within approved authority and architecture boundaries.
9. Update this handover file at meaningful milestones, especially after merges, test acceptance, scope changes, or a new blocker.
10. Do not stop for routine status confirmations. Escalate only when a material Owner decision, financial/legal commitment, provider selection, production launch, or unresolved architectural choice is genuinely required.

## 9. Immediate next action

The pure work-package-to-approved-task-package mapping contract is merged in PR #410. The current increment is the Foundation-authorized application, persistence, audit and optional API layer in PR #411. It uses injected permission references and an injected preparer/reviewer resolver; it grants no permissions automatically. Even after merge, the binding workflow only records and reviews mappings. It does not activate catalog packages or create, assign or dispatch tasks. A later, separately authorized task-creation application must create only unassigned Draft tasks and preserve all existing execution gates.

---

**Continuity rule:** This file records the last known checkpoint. Always verify GitHub before acting; if live repository state differs, live merged code and explicit newer Owner decisions take precedence.


## 10. Catalog approval application delivery — PR #406 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/406

**Status: merged** into `main` by squash merge. Merge commit: `0cf232f6e06550f9f345af80a5e44deca2fb9106`.

Delivered:
- Foundation-authorized application service around the pure catalog approval state machine.
- Server-side canonical SHA-256 package snapshot over the exact task/service/prompt/evaluation/tool graph and Foundation scope.
- Active, scoped preparer, independent reviewer, CEO and Department Director resolution using explicit role IDs; reviewer candidates exclude preparer, CEO and Department Director.
- SQLite case versioning with optimistic concurrency and append-only full-state transition events.
- Shared Foundation/catalog SQLite transaction for state changes and audit.
- Optional authenticated API routes for create/read/history/submit/review/CEO approval/Department Director approval/withdraw.
- No automatic grants, catalog activation, task creation, assignment, dispatch, spend or external commitments.

**Acceptance evidence:** GitHub Actions run #1214 completed successfully: **521 tests passed, 0 failures, 0 errors, 0 skipped**. The three initial repository persistence tests were included. Direct application-service authorization/lifecycle tests were added in PR #409 and merged; the expanded enterprise acceptance suite passed 530 tests.

`catalog.approval.create/read/submit/review/ceo/department/withdraw` remain permission references only. They must be registered and explicitly granted in Foundation composition before use. CEO and Department Director role IDs must be supplied explicitly. Missing grants, ambiguous/missing role holders, unavailable transaction boundary or stale package snapshots fail closed.

## 11. Approved strategic direction — DEC-GROUP-001 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/408

**Status: merged** into `main`. Merge commit: `e285993f367644400ca57420b88614cc1d9d3974`.

The decision records the Group's long-term direction: a reusable, modular digital enterprise operating framework, initially staffed by AI agents/virtual assistants and designed to accommodate real human employees later through proportionate human-specific identity, HR, privacy, employment/legal and access-control extensions rather than a rebuild.

Technology strategy is value-first, not free-first or expensive-first. Use the least-cost model/tool that meets measured task requirements; measure quality, reliability, latency, throughput and cost per useful result; upgrade to paid or specialist tools only when evidence demonstrates incremental value and the applicable financial/provider approval exists. Routine chat and ordinary processing should not use an expensive model when a cheaper model is sufficient.

Research, product discovery, evaluation, benchmarking, pilot testing, integration and post-deployment measurement are continuous Group capabilities. The long-term ambition is bounded autonomy: agents can coordinate, learn, diagnose, research, test and implement improvements within explicit permissions, separation of duties, review, audit, rollback, privacy/security, cost and policy controls. Owner remains the human authority for reserved legal, structural, material financial, external-commitment and production-launch decisions.

The framework is scalable but modular and proportionate. Reuse existing systems; add departments, catalogs, agents and controls only where they close a real capability, accountability, risk or scale gap. This decision does not claim all capabilities are implemented or production-ready and does not authorize providers, paid usage, procurement, spending, automatic grants or launch.

Canonical decision: `DEC-GROUP-001`; full document: `docs/strategy/AI_GROUP_VALUE_DRIVEN_AUTONOMOUS_OPERATING_VISION.md`.

## 10. Approved strategic direction — DEC-GROUP-001 (29 Nov 2026)

Owner explicitly confirmed the Group's long-term direction: build a reusable, modular digital enterprise operating framework, initially staffed by AI agents/virtual assistants and designed to accommodate real human employees later through proportionate human-specific identity, HR, privacy, employment/legal and access-control extensions rather than a rebuild.

The Group's technology strategy is value-first, not free-first or expensive-first. Use the least-cost model/tool that meets measured task requirements; measure quality, reliability, latency, throughput and cost per useful result; upgrade to paid or specialist tools only when evidence demonstrates incremental value and the applicable financial/provider approval exists. This remains true even at high revenue levels: routine chat and ordinary processing should not use an expensive model when a cheaper model is sufficient. Specialized models are appropriate when they demonstrably improve demanding work (e.g. architecture or high-precision technical drawings).

Research, product discovery, evaluation, benchmarking, pilot testing, integration and post-deployment measurement are continuous Group capabilities. The long-term ambition is bounded autonomy: agents can coordinate, learn, diagnose, research, test and implement improvements within explicit permissions, separation of duties, review, audit, rollback, privacy/security, cost and policy controls. Owner remains the human authority for reserved legal, structural, material financial, external-commitment and production-launch decisions.

The framework is intentionally scalable and enterprise-oriented, but must remain modular and proportionate. Reuse existing systems; add departments, catalogs, agents and controls only where they close a real capability, accountability, risk or scale gap. This decision records strategic direction; it does not claim all capabilities are implemented or production-ready and does not authorize providers, paid usage, procurement, spending, automatic grants or launch.

Canonical decision: `DEC-GROUP-001`; full document: `docs/strategy/AI_GROUP_VALUE_DRIVEN_AUTONOMOUS_OPERATING_VISION.md`.

## 12. Catalog approval service acceptance coverage — PR #409 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/409

**Status: merged** into `main`. Merge commit: `f487c8f4f59b8250ce986490b4b79a4a5c4f643f`.

Adds direct application-service tests for explicit Foundation scoped authorization, exact package/scope binding, preparer submission, independent review, CEO and Department Director decisions, reviewer/CEO identity separation, stale package snapshots, optimistic version conflicts, event history, read authorization and atomic rollback when Foundation audit persistence fails.

The enterprise acceptance runner now includes `tests.test_catalog_approval_application_service`. GitHub Actions run #1217 passed: **530 tests, 0 failures, 0 errors, 0 skipped**.

No runtime behavior, Foundation grants, catalog activation, task creation, assignment, dispatch or production authority changed.

## 13. Explicit venture task package binding contract — PR #410 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/410

**Status: merged** into `main`. Merge commit: `28f3ed87744f1d6a4db4f8797bad2ae24967a612`.

Adds immutable work-package-to-approved-task-package mapping proposals and independent review records. Each proposal binds the exact plan, venture brief, scope, department, work-package ID, approved task package version and SHA-256 package fingerprint. Every deliverable maps explicitly to the task output contract; every evidence requirement maps to registered acceptance criteria. Dependencies must point to proposals in the same plan and cannot be independently approved before prerequisite bindings have approved reviews. Review rechecks current package fingerprints and approval status.

The domain contract is deliberately non-persistent and non-authorizing. It does not decide semantic suitability, authenticate reviewers, grant permissions, activate packages, create tasks, assign agents or dispatch work.

GitHub Actions run #1220 passed: **541 tests, 0 failures, 0 errors, 0 skipped**.

## 14. Foundation application for venture task bindings — PR #411 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/411

**Status: merged** into `main`. Merge commit: `b04a0283bdad7664774d9d9e0aad830f2dfda871`.

Adds SQLite persistence for immutable binding proposals and one independent review per proposal; Foundation-scoped create/read/review authorization; explicit preparer and reviewer resolution; recomputed plan preview/readiness and current catalog package snapshots; dependency-review ordering; shared-connection transactional audit; and optional authenticated API routes for create/get/list/review with CSRF on mutations.

GitHub Actions run #1223 passed: **554 tests, 0 failures, 0 errors, 0 skipped**.

The layer records and reviews mapping artifacts only. It does not activate catalog packages, create tasks, assign agents, dispatch work, spend funds or make external commitments. No Foundation grants are automatically created.

## 15. Independently permissioned Draft-task creation from approved venture bindings — PR #412 (merged)

Branch: `feat/venture-approved-draft-task-creation-gate`

The current increment composes the reviewed binding workflow with the existing governed `TaskCreationApplicationService`. It requires:
- An approved independent review of the exact proposal fingerprint.
- The source plan, scope, work package and package snapshot to remain current.
- Explicit Foundation permission for creating a Draft task from an approved venture binding, plus the existing independent `task.create` permission.
- A resolved task creator distinct from both the binding proposer and reviewer.
- Every prerequisite binding to be independently approved and its unassigned Draft task already created before a dependent task can be created.
- Stable task identity and idempotency per binding; retries with different payloads fail closed.

The operation creates exactly one unassigned `DRAFT` task and immutable execution envelope. It does not assign an agent, start execution, dispatch work, activate catalog packages or authorize spend/external commitments. The existing task lifecycle remains responsible for later assignment and transitions.


## 16. Governed Draft-task creation and workforce assignment boundary — PR #412 / follow-up (29 Nov 2026)

PR #412 (https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/412) is **merged** into `main`. Merge commit: `dee4c7ec3f38a23c7bcb21763196f10637e2c9d4`. GitHub Actions run #1229 passed: **564 tests, 0 failures, 0 errors, 0 skipped**. The governed venture-binding adapter creates only one unassigned Draft task and immutable execution envelope after revalidating the approved binding, independent review, current package snapshot, prerequisite state and two independent Foundation permissions. No assignment or dispatch is authorized.

The next workforce hardening increment is in branch `fix/workforce-assignment-role-boundary`. The Foundation-gated assignee verifier now treats the approved task package's `allowed_role_ids` as the maximum role allowlist. A principal-kind resolver may narrow this set, but cannot introduce a role outside it. Missing/empty task role allowlists, duplicate resolved roles and role escalation fail closed before Foundation eligibility checks or capacity reservation. Human and AI capability records remain separate; exact Foundation scope/active-role verification still precedes capacity reservation; assignment remains a separately permissioned task lifecycle transition (`task.assign`).

This follow-up does not choose an assignee automatically, dispatch work, execute prompts/tools, grant permissions or change production composition. The existing agent capability matcher still requires current verified capability/tool/competency evidence and available concurrency. Production identity, Foundation grants, workforce profile population/evaluation and deployment remain Phase 6 gaps.


## 17. Workforce assignment role-boundary hardening — PR #413 (29 Nov 2026)

PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/413

**Status: merged** into `main`. Merge commit: `d69fd61016e39005743281ea3813b2d96c4cb404`.

The Foundation-gated workforce assignment adapter now constrains the resolved role IDs to the exact approved task package `allowed_role_ids`. The resolver may narrow the task's role allowlist according to principal kind, but cannot widen it. Missing/empty task role allowlists, duplicate role IDs and out-of-package roles fail closed before Foundation eligibility verification or capacity reservation. The integrated D01 human/AI test fixture was aligned to the role IDs declared by the approved test task package rather than using unrelated synthetic role IDs.

**Acceptance evidence:** GitHub Actions run #1231 passed: **566 tests, 0 failures, 0 errors, 0 skipped**.

This is assignment eligibility hardening only. It does not auto-select or assign an agent, dispatch work, execute prompts/tools, grant Foundation permissions or activate production composition. Actual assignment still requires the separately configured lifecycle permission (for example `group.task.assign`), an exact-scope active Foundation role, and the relevant human or AI capability/competency/capacity evidence. Production workforce identity, grants, profile population/evaluation and runtime remain Phase 6 acceptance gaps.

## 18. Current TIA continuation — 12 December 2026

Canonical current checkpoint: `docs/implementation/TIA_EXECUTION_RECONCILIATION_2026-12-12.md`.

The Owner-approved decision `TIA-DEC-2026-12-10-01` is now recorded in `docs/governance/TIA-DEC-2026-12-10-01_Integrated_Execution_and_Programming_Delegation.md`. It adopts Integrated Work Packages, preserves the seven operational analyses as independent modules, defines the three Pilot acceptance archetypes, and delegates routine technical/programming execution within the stated governance and Owner-reserved boundaries.

Verified delivery state:
- TIA WP1–WP5 are merged (#1317–#1321): Request & Configuration; Operational Analysis Engine; Orchestration & Commercial Reporting; Integration & Operational Acceptance; Automated CI Workflow.
- D03 integration contracts/immutable links, D03 scoped authorized reads and the approved D02/D03 contract record are merged (#1323–#1325).
- TIA PostgreSQL persistence/transaction foundation issue #1329 is closed; TIA Foundation candidate-verification PostgreSQL read-port integration #1402 is merged.
- PR #1403 is merged at `64212762db03c82da2254ad62c8cd23ddfdf8dae`. It makes the migration runner row-factory agnostic while retaining tuple-row semantics for the composed Foundation stores. Exact PR-head PostgreSQL conformance passed 450 tests; Final Enterprise Batch passed.

Unchanged gates: W0 is ACTIVE / NOT CLOSED; W1/#521 is OPEN / BLOCKING W2; W2–W7 are NOT ACCEPTED. No production TIA composition, live provider, paid provider, external outreach, Telegram dispatch or production deployment is established. Do not interpret merged reference/integration tests as production acceptance.

Next dependency-safe action is the W1 contract gate, not a new TIA production slice: obtain fresh Architecture/Security disposition on D02 append/commit acknowledgement; complete D04/D01 agreement and D05 producer/action/actor/scope/source mapping; reconcile the D02 reference-adapter gaps from #1288; then build the authoritative producer-to-sink conformance inventory. Do not migrate producers or start W2 before the required cross-domain acceptance.

See the current reconciliation document for exact PRs, merge SHA, CI runs, boundaries and next actions.


## 19. Integrated execution update — 12 December 2026

Canonical continuation remains `docs/implementation/TIA_EXECUTION_RECONCILIATION_2026-12-12.md`. Latest verified repository increments:

- PR #1411 merged the bounded SQLite begin-ambiguity fix: a failed standalone `BEGIN IMMEDIATE` reports UNKNOWN, not REJECTED.
- PR #1412 merged bounded R6 conflict preservation: same source identity with different immutable content returns `AppendDisposition.CONFLICT`; exact-head Enterprise Batch passed 1,052 tests.
- PR #1414 merged the TIA in-memory research coverage planner. It preserves request ID/version and exact Group/Company/Business scope, keeps target-market/supplier/origin/buyer/destination/transit roles separate, and leaves coverage UNKNOWN until governed D03 metadata exists. Issue #1413 is closed.
- PR #1416 merged the reproducible W1 D05 AST producer census. Exact-head run #49023289248 scanned 411 Python files with 0 parse errors: 82 Foundation AuditEvent constructor expressions, 66 constructor-containing callables, 92 same-class/same-module caller candidates, 560 audit-like calls, 61 audit/witness type declarations and 24 audit-like port declarations. Three are read-side reconstruction calls; 79 producer callsites remain. Two additional EC-09 rows FND-078/FND-079 are mapped in `W1_D05_EC09_AST_CENSUS_DELTA_2026-12-12.md` under decision D05-W1-ROW-002. Exact-head Enterprise Batch #49023289264 passed 1,052 tests.

D02 reference-adapter dispositions now accepted with bounds: R4/R7 only for SQLite local/reference semantics; R6 only for the in-memory and SQLite reference adapters. R1/R2/R3/R5/R8 remain OPEN/DEFERRED. FND-078 provider-usage v2 has bounded D01-W1-EC09-002, D02-W1-EC09-002, D04-W1-A9-003, D05-W1-EC09-002 and ARCHSEC-W1-EC09-002 decisions. FND-079 PostgreSQL model-usage still needs source-specific D01/D02/D04/Architecture-Security review. D05 mapping covers 79 producer callsites, but remaining UNKNOWN rows, non-Foundation ports and source-to-sink/runtime conformance remain open. General D01 UNKNOWN/conflict/quarantine handling and AD-040 independent assurance remain outstanding.

TIA progress remains non-production: WP1–WP5 and D03 read/link contracts are merged; the P1 planner is an in-memory draft only. No D03 write/link creation, production composition, live/paid provider, external outreach, Telegram dispatch or deployment is established.

**Phase gates unchanged:** W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED. Do not start W2 or migrate producers before the required cross-domain and Owner gate acceptance.


## 2026-12-13 continuation — W1 D05 EC-02 11-row matrix

Current main baseline: `ebd42c1bfa75301b93bd340c087d9877dc48982e`. The 11-row matrix is in `docs/implementation/W1_D05_EC02_11_ROW_CLOSURE_MATRIX_2026-12-13.md`.

**What is evidenced:** PR #1450 fixes TIA missing-Business attribution; #1452 asserts exact FND-029 tuples for 17 bounded TIA permission IDs; #1454 covers all nine `AccessController.require` branches; #1456 covers eight `require_scope` denial branches and allowed FND-029. The EC-02 permission grammar and synchronous typed-append contract are bounded.

**What remains open:** all 11 D05 rows remain UNKNOWN / NOT_PROVABLE because full caller/composition, active catalogue, actor/scope and source-to-sink proof is incomplete. D02 R1/R2/R8 remain open globally. D01 durable denied-event gap visibility is not implemented; current fallback is only a fixed diagnostic. The matrix recommends reuse of the existing Operations incident/outbox boundary only after proving independent durability and exact same-event reconciliation.

**Execution order:** finish D05 caller/catalogue/composition joins; complete D02 source-specific R1/R2/R8 semantics without globalizing adapter-specific guarantees; obtain D01/D04 and internal Architecture/Security challenge of the denial-gap contract; then run consolidated cross-domain acceptance. W0 remains active and W1 blocks W2. Prepare W2 contracts only; do not begin W2 runtime/schema/queue work before W1 exit acceptance. Continue bounded TIA non-production work in parallel only where D03/D02/domain contracts are approved.

This is a documentation-only increment. No source code changed and no test pass is claimed.


## Parallel TIA checkpoint — 2026-12-13

D05-W1-FND062-002 classifies the exact actions `tia.operational_analysis.run` and `tia.operational_analysis.reuse` as EC-08 FOUNDATION_ONLY. The bounded TIAApplication helper set is 24 exact values; no wildcard is accepted and FND-062 is not globally conformant. D02 typed append/identity/read-back/restart, D01 UNKNOWN, D04 minimization and Architecture/Security conditions remain open.

D03 Batch-C source-coverage design and Architecture/Security challenge are REVIEWED-WITH-CONDITIONS for planning only. Before any implementation PR, resolve the exact D03 permission/audit action, migration/transaction/typed append contract, source-version/evidence/scope binding, reviewer separation and pinned complete-page read. TIA remains a read-only D03 consumer and NON-PRODUCTION.

The W1 D05 EC-02 matrix PR #1460 is merged as `81c9cdedf4f47b6b1618f48adef66601d45a29f4`; exact-head Final Enterprise Batch passed 1,054 tests and Project Activity Ledger succeeded. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R1/R2/R8 and D01 durable denial-gap visibility remain open. W0 ACTIVE / NOT CLOSED; W1 blocks W2.


## W1 EC-02 source envelope implementation — 2026-12-13

D04-W1-EC02-003 and D02-W1-EC02-005 approve the source-specific ten-field event envelope and one-event-ID/no-retry semantics for synchronous authorization. The implementation adds validation before any adapter append, with tests for malformed metadata, exact byte limits, branch IDs, resource/scope matching, and preservation of the original denial or fail-closed allowed path. Architecture/Security internal challenge is REVIEWED-WITH-CONDITIONS for this bounded source only.

R8 is bounded only for direct FoundationApplication-bound paths and explicit Foundation SQLite/PostgreSQL sinks. Six injected AccessController callers and 38 injected require_scope bindings remain unproven. Global R1/R2/R8 remain open; D01 durable denied-event gap visibility remains open. All 11 D05 rows remain UNKNOWN / NOT_PROVABLE. Exact-head CI pending; no test pass claimed. W0 active; W1 blocks W2.


## D01 denial-gap design — 2026-12-13

D01-W1-EC02-004 selects Option A as the logical operational design: extend the existing trusted incident/application boundaries; add exact Group/Company/Business scope and SYSTEM_UNRESOLVED_TARGET for FND-003; use original source_event_id plus D02 fingerprint for idempotency/read-only reconciliation; preserve the original denial; no retry/replay/replacement event. The current shared-connection SQLite incident/outbox and Business-only trusted APIs are insufficient; no trusted create APIs or system-scope authorization exist. Independent failure domain, trusted system/source identity, D05 capability, D04 gap metadata/lifecycle and Owner production topology remain open. ARCHSEC-W1-EC02-005 is REVIEWED-WITH-CONDITIONS for design only. No runtime implementation or durable path is claimed. W0 active; W1 blocks W2.


## AI Group W2-A preflight — 2026-12-13

W2-A contract freeze has been source-reconciled in `docs/implementation/W2_A_CONTRACT_FREEZE_CURRENT_MAIN_RECONCILIATION_2026-12-13.md`. Recommended model: TaskRecord is the single WorkItem system of record; attached TaskExecutionEnvelope is an immutable creation-time contract snapshot; ExecutionRun and ExecutionResult become new child records after W1 acceptance. TIA AgentTaskEnvelope/Result, TaskOutputRecord, Assignment, Review/Approval, Handoff and EventEnvelope remain separate linked contracts. The proposed ExecutionRun/ExecutionResult JSON schemas have no runtime models. Contract direction is now conditionally selected by ARCH-W2A-C-001/C-002: TaskExecutionEnvelope v1 is a creation snapshot, ExecutionArtifact is the immutable payload owner, ExecutionResult is a pointer/digest record, and EventEnvelope v2 uses typed Scope while v1 remains Business-only. W2 remains BLOCKED / NOT ACCEPTED; no implementation before W1/Owner gate.


## TIA D03 Batch-C reference slice — 2026-12-13

D05/D04/D02 decisions and ARCHSEC challenge now bound the D03 read-only coverage action. The technical acceptance allows only a source-version-bound ResearchCoverageAssertion read, typed Foundation audit append with exact COMMITTED receipt, and TIA adapter reference mapping. No assertion lifecycle write, taxonomy/freshness authority, source selection, TIA persistence, external research, PostgreSQL or production integration. Code branch: `feat/tia-d03-coverage-read-reference-20261213`. Exact-head TIA D03 workflow, Final Enterprise Batch and Project Activity Ledger required. W0 active; W1 blocks W2.


## TIA D03 Batch-C reference — merged and validated 2026-12-13

PR #1465 merged as `c46956034029a5eb0181ce4f4450f0917d4a0884` from exact tested head `5dd1a09851d30876dc711f6721b26fc76607d6e2`. A missing optional `coverage_audit_sink` constructor parameter was corrected before merge. Exact-head CI passed: D03 integration **48 tests** (run #49132891464); Final Enterprise Batch **1,054 tests** (run #49132891442); PostgreSQL persistence conformance **478 tests** (run #49132891440); D05 AST Census **4 tests** plus artifact (run #49132891445); Project Activity Ledger succeeded (run #49132891441).

The accepted feature remains a read-only, SQLite/reference D03 coverage path with exact source-version/scope/evidence binding and typed Foundation COMMITTED receipt. No assertion writes, taxonomy/freshness authority, MATCH/NO_MATCH inference, source selection, TIA persistence, external provider or production integration. This parallel TIA increment does not change W0/W1/W2 gates. W1/#521 remains OPEN / BLOCKING W2; all 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE; D01 durable denial-gap visibility remains OPEN.


## W1 denial-gap logical contract update — 2026-12-13

D05/D04/D02 logical decisions and Architecture/Security challenge are recorded; D01 accepts the minimized Operations pointer record and typed receipt contract, but runtime remains NOT AUTHORIZED. Owner-reserved failure-domain/backup/restore topology and system identity issuance remain open, as do trusted Operations APIs/failure tests, D02 R8 injected bindings and all 11 D05 rows. W1/#521 remains OPEN / BLOCKING W2.


## Live execution checkpoint — 13 December 2026 (after PR #1468)

**Verified main baseline before this documentation update:** `1f1dad7f895cc329d710fafe7646c4e88f097502`.

- PR #1465 merged the bounded D03 Batch-C read-only coverage reference. Exact-head evidence is recorded in the session handover and D03 reconciliation; it does not add assertion writes, source selection, TIA persistence, live providers or production integration.
- PR #1467 merged the denial-gap logical contract decisions. D01 accepted the logical record/receipt contract only; runtime remains NOT AUTHORIZED.
- PR #1468 merged `PROVIDER_COMPATIBILITY_SUPABASE_RAILWAY_REVIEW_2026-12-13.md`. Supabase PostgreSQL is a strong candidate for isolated conformance through existing generic psycopg adapters; it is not selected. Railway can host FastAPI/workers, but ADR-003 still selects Cloud Run as the initial runtime and a Railway workload-identity bootstrap adapter is not established.
- Read-only Supabase inspection: primary-named project ACTIVE_HEALTHY, PostgreSQL 17.12, no application tables/migration history; W1 test project ACTIVE_HEALTHY with three W1 test/cleanup migration records and no remaining application tables. No schema or data was changed.
- W0 remains ACTIVE / NOT CLOSED. W1/#521 remains OPEN / BLOCKING W2. W2 remains BLOCKED / NOT ACCEPTED; W2-A is preflight only. The 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8 injected bindings, trusted system identity, Owner-approved failure-domain topology, trusted Operations APIs and restart/failure evidence remain open.
- TIA remains a parallel NON-PRODUCTION track. Continue only bounded, contract-approved increments with exact-head evidence. No provider activation, paid use, external outreach, production integration or deployment is authorized.

**Next dependency-safe work:** complete W1 producer/composition proof and source-to-sink evidence; resolve the Owner-reserved independent failure-domain and identity gates; keep W2-A contract conflicts in preflight until W1 exit is accepted; continue TIA bounded product development without crossing W1/W7 production gates.


## Live execution checkpoint — 13 December 2026 (after PR #1470)

- PR #1470 merged as `0906ac87bbc794ed67bed752f09d3af1d0eab3fc`: TIA D03 Batch-D0 read-only descriptive coverage evidence projection. It reads approved D03 source/coverage references through the application-service adapter, enforces exact Scope/source-version and pinned-page invariants, discards partial coverage reads, and keeps all requirements UNKNOWN with no source selection. Ten focused tests were added; 58 D03 integration tests passed; Final Enterprise Batch passed 1,054 tests (0 failures/errors/skips); TIA PostgreSQL conformance, W1 D05 AST census and Project Activity Ledger passed on the exact PR head.
- PR #1468 provider review remains a candidate assessment only: Supabase PostgreSQL is suitable for isolated conformance through existing generic psycopg adapters; Railway is technically viable for FastAPI/workers but is not selected. ADR-003 Cloud Run initial runtime remains unchanged.
- W2-A delegated pre-freeze design decisions are recorded in `W2_A_DELEGATED_PRE_FREEZE_DECISIONS_2026-12-13.md`: TaskRecord is the WorkItem SoR; TaskExecutionEnvelope is an immutable creation snapshot; ExecutionRun owns actual human/agent/service attempt and fencing; ExecutionResult references TaskOutputRecord or TIA AgentTaskResult by exact typed reference/digest without copying payload; EventEnvelope v2 uses Foundation Scope while v1 remains legacy Business-only.
- These are design decisions only. No W2 runtime/schema/migration/queue/dashboard/live assignment is started. W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED.


## W2-A conditional contract and immutable artifact decisions — ARCH-W2A-C-001 / C-002 (2026-12-13)

The conditional contract direction is selected: TaskRecord is the sole WorkItem system of record; TaskExecutionEnvelope v1 is an immutable creation snapshot; ExecutionRun is per attempt; ExecutionResult is normalized metadata; Assignment/Review/Approval/Handoff remain separate; EventEnvelope v1 remains Business-only and typed-Scope v2 is required for Group/Company; TIA AgentTask remains Business-only. New TaskExecutionEnvelope v1 records are DRAFT, unassigned, attempt=1 and output=None.

Source review corrected payload ownership: TaskOutputRecord is a one-row-per-task current projection whose save can overwrite payload; TIA AgentTaskStore has one result_json slot per task. Neither preserves immutable per-run payload history. W2 v2 therefore requires immutable content-addressed ExecutionArtifact as the sole payload owner; ExecutionResult stores artifact refs/digests only; TaskOutputRecord v2 and AgentTaskResult v2 reference artifacts; ExecutionRun pins input ref/digest and stores no input_payload. No content-store provider or physical topology is selected.

These are pre-freeze contract decisions only. W1/#521 remains OPEN / BLOCKING W2; no runtime/schema/migration/content store/queue/dashboard/live assignment/provider/deployment before W1 exit and Owner gate. Full decisions: `docs/architecture/ARCH_W2A_CONDITIONAL_CONTRACT_FREEZE_DECISION_2026-12-13.md` and `docs/architecture/ARCH_W2A_IMMUTABLE_EXECUTION_ARTIFACT_DECISION_2026-12-13.md`.


## Live execution checkpoint — TIA D03 Batch-D1 — 13 December 2026

PR #1475 merged to main as `acb171a517a5ffbb29056c9152d31b213f6136f1`; exact tested PR head was `2e7e5ceb29d8b00e258721430020e2fa250a38f2`.

The accepted D03 Batch-D0 descriptive coverage reader is now exposed through `TIAApplication.assess_d03_research_coverage_as`. The facade first reads the exact TIA TradeRequest under the existing `tia.request.read` boundary, checks the request Scope against the authoritative Foundation Business tuple, derives the deterministic geography/product plan, then delegates only to the D03 application-service read port. D03 retains its independent `research.read` authorization and typed audit receipt. The result remains immutable/in-memory, descriptive and UNKNOWN; no source IDs are selected and no TIA research plan/result is persisted. The assessment API is exported from `tia.research_integration`.

Exact-head validation:
- TIA D03 Research Integration Contract Tests — **60 passed**.
- TIA Operational Acceptance — **42 passed**.
- Final Enterprise Batch — **1,054 tests passed**.
- TIA PostgreSQL persistence conformance — **481 passed**.
- W1 D05 AST Audit Producer Census — succeeded; artifact uploaded.
- Project Activity Ledger — succeeded.

No API route, D03 write, taxonomy/freshness authority, MATCH/PARTIAL/NO_MATCH inference, source selection, project link, TIA persistence, external provider, paid use, outreach, schema migration, production integration or deployment was added. The current slice is application-facade integration only; a separately bounded API/UI slice may follow after review.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. All 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE. Continue parallel non-production TIA work and source-to-sink W1 evidence only within approved contracts; Owner-reserved independent failure-domain and trusted system identity decisions remain unselected.


## Live execution checkpoint — TIA D03 Batch-D2 API — 13 December 2026

PR #1476 merged to main as `0febd9431f77cae62c91754a2c88294cfb0dfd12`; exact tested PR head was `cb24bc04a3d8290a072147be4641c9b353daf08d`.

Added authenticated `GET /api/v1/tia/requests/{request_id}/research-coverage?business_id=...` over the Batch-D1 TIA application facade. The response preserves exact request version and Group/Company/Business Scope, distinct geography roles (supplier, buyer, destination, origin, transit and target market), approved source-version references, raw assertion claim labels, evidence references, freshness labels and limitations. It explicitly reports UNKNOWN, blockers and an empty selected-source list. If D03 is unavailable or the exact-scope integration check fails, the endpoint returns a generic fail-closed 503 without exposing partial assertions.

Exact-head validation:
- TIA Operational Acceptance — **44 passed** (including authenticated coverage endpoint, descriptive UNKNOWN response, and D03-unavailable 503 behavior).
- Final Enterprise Batch — **1,054 passed**.
- W1 D05 AST Audit Producer Census — succeeded.
- Project Activity Ledger — succeeded.

This is an API capability in the opt-in TIA application composition, not evidence of production API deployment or live D03 production integration. No D03 write, taxonomy/freshness authority, MATCH/PARTIAL/NO_MATCH inference, source selection, TIA persistence, external provider, paid use, outreach, migration, production activation or deployment was added.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. All 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE. Continue bounded TIA work and W1 evidence closure in parallel; Owner-reserved failure-domain and trusted system identity gates remain unresolved.


## Live execution checkpoint — TIA D03 Batch-D3 Owner Dashboard — 13 December 2026

PR #1480 merged to main as `675e97d8fccb988c875ee25683de2c03eee70964`; exact tested PR head was `ad185995e3fc4c3227b9167a24f31e77ad2491ff`.

Added a read-only TIA research-coverage view to the React/TypeScript Owner Dashboard. The page accepts an exact Trade Request ID and Business ID and calls the authenticated same-origin `GET /api/v1/tia/requests/{request_id}/research-coverage?business_id=...` endpoint. It displays request version, exact Group/Company/Business scope, geography/product requirements, source-version-bound approved D03 assertions, evidence references, freshness labels, limitations and blocking gaps. It preserves UNKNOWN, explicitly shows no source selection, and does not infer NO_MATCH from absent assertions. The UI handles 401/403/404/503 without exposing partial coverage on a failed D03 read.

Exact-head checks all succeeded:
- Owner Dashboard Web Build — run #49154353616.
- Owner Dashboard Playwright E2E — run #49154353513.
- Final Enterprise Batch Acceptance Tests — run #49154353839.
- Project Activity Ledger — run #49154353593.

This is a UI/client increment only. It does not add backend routes, change Foundation permissions, create TIA/D03 records, select sources, activate providers, use paid services, send outreach, change schemas, deploy or establish production composition. The existing TIA API remains opt-in and non-production.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED. The 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; D02 R8, durable denial-gap visibility, trusted system identity and Owner-approved independent failure-domain topology remain open.


## TIA MVP provider selection correction — 13 December 2026

The user confirmed that TIA is to be developed as a production-like operational MVP with temporary, replaceable service providers behind adapters, and that Supabase is the first selected provider in the stack. This supersedes the earlier TIA-only disposition that treated Supabase solely as an unselected candidate.

The delegated engineering decision is recorded in `docs/implementation/TIA_MVP_PROVIDER_SELECTION_AND_EXECUTION_BASELINE_2026-12-13.md`:
- Supabase PostgreSQL is selected as the first managed persistence provider for the TIA MVP, using the existing `AI-Group-Enterprise-Platform` project in `eu-west-1` (ref `tlgdzpxafariqvpbfnxo`).
- Integration remains through generic psycopg/PostgreSQL ports, repositories, migration runner and Unit of Work. No Supabase SDK is introduced into TIA domain/application logic.
- The separate `AI-Group-W1-Test` project remains reserved for W1 testing.
- Foundation remains the authority for identity, permission and exact Group/Company/Business scope. Supabase Auth is not automatically selected as the authorization authority.
- Supabase Storage is the first evidence-storage candidate to validate, not yet activated; temporary discovery, website-inspection and model adapters remain provider-neutral and subject to capability, cost and safety gates.
- The existing Cloud Run initial-runtime decision remains unchanged.
- The MVP is not yet operationally composed: the PostgreSQL Foundation/TIA runtime, transaction participants, worker claims and exact audit/reconciliation boundaries still require implementation and acceptance.
- No schema, data, key, credential, setting or deployment change was made in the Supabase project.

W0/W1/W2 phase gates are unchanged. This decision authorizes parallel TIA MVP engineering and isolated provider integration work; it does not close W1, accept W2 runtime, authorize paid usage, live outreach or production cutover.


## Live execution checkpoint — PostgreSQL TIA DB2-L vertical slices — 14 December 2026

The following bounded implementation slices were merged after the 13 December handover. They are reference/provider-adapter work, not production deployment or W1 acceptance.

### Provider selection and inventory reconciliation

- PR #1481 selected Supabase PostgreSQL as the first managed persistence provider for the TIA MVP; merged as `68c55cf0ebfa9da3bad5409a67c047a546b8958e`. Selection does not imply schema application, credentials, data transfer or deployment.
- PR #1485 reconciled the DB2-L direct-SQLite inventory against current main; merged as `ee0572d94e1db8fd71efe48fbe258a9fb269f796`.
- PR #1486 documented the governed PostgreSQL Discovery write-path prerequisite; merged. Its later implementation status is superseded by PRs #1487–#1491 below.
- PR #1489 updated the DB2-L implementation record with the merged task-claim and Discovery destination slices.
- PR #1492 updated that record again with the ToolBroker connection-lifecycle fix and real Foundation workforce integration.

### PostgreSQL governed task claim and Discovery destination

- PR #1487 merged as `d03facf6685c5075023aae81d6e1c477e0c697f7`. `PostgreSQLAgentTaskStore` now composes the existing PostgreSQL Foundation workforce port and Group capability repository using exact-connection checks. Candidate revalidation, capacity reservation, task claim, selected worker, attempt ID, fencing generation and attempt history share the caller-owned transaction. Capacity is reconciled/released on retry, completion, terminal outcomes and lease expiry. Live attempt validation is implemented; initial alternate claims remain opt-in and disabled by default.
- PR #1488 merged as `351ee45297701fa3f629031b25e0eb7e4db9c180`. Added explicit-injection `PostgreSQLDiscoveryCandidateToolAdapter`. It locks/revalidates task, worker/attempt/fence, immutable policy, started invocation/payload digest and exact Business-scoped IN_DISCOVERY TradeRequest before inserting via the existing natural key. Added caller-transaction-owned `get_for_business_for_update`; no schema change or second effect journal.
- PR #1490 merged as `41e5620fe51081f3ae11f501735332ee5d18cf2f`. Standalone PostgreSQL lease/attempt checks now own a short read transaction only when idle and join an existing caller transaction otherwise. ToolBroker integration tests prove success/completion and lost destination commit acknowledgement -> outcome_unknown -> replay blocked.
- PR #1491 merged as `55680c7870c045abe3a3fc0d714d7231e3b25f73`. Real Foundation/Group PostgreSQL integration tests use `PostgreSQLFoundationWorkforceRepository`, `PostgreSQLFoundationWorkforcePort`, `PostgreSQLAgentCapabilityRepository` and `TIAWorkforceCandidateResolver`. They prove exact Business assignment, active virtual identity, principal binding, capability evidence, capacity reservation, task lease/fencing and same-connection fenced invocation claim; retry releases capacity and wrong Business scope fails closed.
- Exact-head PostgreSQL conformance progression: PR #1488 **488 passed**, PR #1490 **490 passed**, PR #1491 **492 passed**. Associated TIA Agent Runtime/Discovery, Final Enterprise Batch, Census and Project Activity Ledger checks succeeded as recorded in the respective PRs.

### Current-main SQLite/PostgreSQL source inventory

A current source search returns 21 TIA modules with direct `sqlite3` imports. Twenty domain/runtime-store modules have corresponding PostgreSQL implementations; the remaining direct-SQLite module without a PostgreSQL counterpart is `src/tia/agents/runtime.py`, the SQLite-specific composition root. PostgreSQL counterparts now include risk review, commercial analysis, operational analysis, discovery destination, research links, offers, requests, companies, evidence, outreach, reporting, verification, task/invocation/model-usage/reconciliation stores. Two `executescript` initializers remain in SQLite reference reconciliation/usage-overrun stores; PostgreSQL counterparts exist. This source-search inventory is not a complete indirect connection census or behavioral-parity proof.

### Current blockers and operating boundaries

- The PostgreSQL task-claim → real Foundation/Group resolver → fenced invocation ledger → ToolBroker → Discovery destination reference path is now tested. It is not a production runtime composition.
- Remaining DB2-L acceptance is the Foundation/TIA audit and Unit-of-Work proof: trusted actor/role/employee binding, exact scope authorization, typed append acknowledgement, exact event-ID read-back/recovery, complete history/witness semantics, cross-store transaction ownership and independent failure-domain evidence.
- `FoundationRegistryToolAuditSink` and the D05/D02/D04 audit decisions remain separate from the successful destination-write tests. Do not infer W1 audit closure from ToolBroker invocation-ledger tests.
- PostgreSQL risk/commercial/operational-analysis repositories already exist; do not create duplicate adapters merely because SQLite reference modules remain.
- W1 / Issue #521 remains OPEN / BLOCKING; TIA production gate / Issue #455 remains OPEN. Issue #1358 remains open until its full cross-store audit/UoW and runtime-composition acceptance criteria are satisfied.
- No production ToolRegistry/runtime activation, Supabase schema application, credentials, live provider, paid usage, external transfer, supplier outreach, deployment or gate waiver was performed.

**Next bounded direction:** continue source-to-sink Foundation audit/UoW characterization and reference composition design only within accepted contracts. Do not activate production runtime or cross W1/#521 and #455 gates.

## Live execution checkpoint — TIA EC-08 WP-A validation and evidence reconciliation — 14 December 2026

The following TIA audit-sink validation and ToolBroker denial/replay characterization increments are merged on `main`. They are non-production reference/test coverage and do not accept or migrate the TIA Foundation audit contract.

### Merged batches
- PR #1497: destination-fence denial audit failure; adapter remains unentered when denial audit append fails.
- PR #1498: stale-lease denial audit failure; adapter remains unentered.
- PR #1499: missing atomic lease-claim denial audit failure; adapter remains unentered.
- PR #1500: post-claim stale-lease terminal audit failure; invocation remains non-replayable.
- PR #1501: READ_ONLY replay audit failure, including pre-append and append-then-error cases; cached result is not returned on unresolved replay audit, and adapter is not reinvoked.
- PR #1502: blank required and optional Foundation sink metadata rejected before append.
- PR #1503: non-string required and optional metadata rejected before append.
- PR #1504: invalid Group/Company/Business scope identifiers rejected before append; tests assert no event is added.

PR #1504 merged as `939986911369ef658ec048ee5c821acdd6fb174d`. Exact-head validation succeeded for five workflows: TIA Governed Tool Broker Tests, TIA Agent Runtime Tests, Project Activity Ledger, W1 D05 AST Audit Producer Census, and Final Enterprise Batch Acceptance Tests.

The EC-08 integration test execution plan was reconciled to mark the currently identified WP-A characterization rows A01–A06 as covered by source/tests. This is not a claim of one unified test run for all rows and does not prove TIA sink durability, stable semantic event identity, typed append acknowledgement, exact event-ID recovery, complete history/witness, outer-UoW ownership or cross-store atomicity.

### Current implementation boundary and next work
- `FoundationRegistryToolAuditSink` still calls legacy `append_audit`, creates a fresh `tia-audit:{uuid4()}` on each call, returns no typed receipt and exposes no exact event-ID lookup.
- D02 EC-08 transition semantics and identity/recovery decisions remain NOT SELECTED / NOT ACCEPTED. D04 field minimization/bounds and D05 actor/effect/scope conditions remain separate dependencies.
- The FND-079 EC-09 typed-append decision is source-specific and must not be reused as EC-08 authorization.
- Next permissible work: maintain WP-A regression coverage and prepare/execute only dependency-safe characterization. WP-B/WP-C TIA adapter integration remains blocked until the applicable D02/D04/D05 and Foundation contract decisions are recorded.
- W1/#521 remains OPEN / BLOCKING; TIA #455 remains OPEN; Issue #1358 remains open. No production runtime activation, provider call, paid use, external transfer, outreach, schema migration, deployment or gate waiver occurred.


## Current unstaffed organization authority — 14 December 2026

- PR #1508 merged DEC-AUTH-004 as `805a5e80e5494875f95807dbfdf8deccf97de7c1`.
- PR #1509 merged the governance reconciliation as `80c09cd2297ac6c6528f0969f8c740523e7ee893`. Exact-head Final Enterprise Batch run #49212214668 passed **1,054 tests, 0 failures, 0 errors, 0 skipped**; Project Activity Ledger run #49212214796 succeeded.
- The organization chart and CEO/Director/reviewer/HR roles are future-compatible structure, not current staffing or Agent-instantiation evidence. Current human participants are the Owner and the Owner's partner. The assistant substitutes for routine internal decisions of unstaffed roles under DEC-AUTH-004; it does not fabricate distinct approvers or independent assurance. Owner remains final authority.
- The catalog approval workflow's multi-principal runtime cannot be satisfied by inventing an assistant principal or attributing an assistant decision to the Owner. Interim decisions are recorded truthfully under DEC-AUTH-004; runtime catalog activation and downstream actions remain gated until an approved authority representation exists.
- W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED; TIA production / #455 remains gated.
- Next: W1 source-to-sink closure — the 11 EC-02 D05 rows remain UNKNOWN / NOT_PROVABLE; six injected AccessController callers and 38 injected require_scope bindings remain unproven; D01 durable denial-gap runtime remains gated by trusted system identity and Owner-reserved failure-domain topology. Do not enter W2 early.


## W1 EC-02 raw-actor facade retirement — 14 December 2026

PR #1511 merged as `1a849dd520472899c730fac2eaddac373f3c45ce`. Removed the public `FoundationApplication.check_business_access(actor_id, permission, business_id)` facade, which accepted an actor string without `TrustedRequestContext`. The bounded search found only test callers; low-level tests now exercise `AccessController.require` directly and a regression test prevents the facade from returning.

Exact-head evidence:
- Final Enterprise Batch #49212844019: **1,054 passed, 0 failures, 0 errors, 0 skipped**.
- TIA PostgreSQL Persistence Conformance #49212843978: **492 passed**.
- W1 Workload Authentication #49212843988: succeeded.
- W1 EC-06 Owner Registry #49212844018: succeeded.
- W1 D05 AST Audit Producer Census #49212843929: succeeded.
- Project Activity Ledger #49212843910: succeeded.

Three direct FoundationApplication `AccessController.require` calls remain, all trusted-context-derived. Six injected AccessController calls and 38 injected `require_scope` bindings remain unproven; all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. W1/#521 remains OPEN / BLOCKING W2; no phase gate changed.


## TIA shared AI MVP live-state reconciliation — 14 December 2026

- PR #1481 merged as 68c55cf0ebfa9da3bad5409a67c047a546b8958e (head f19a075ae4676bab56b368f7f38e4359fa6765c1): Supabase PostgreSQL selected as the first TIA MVP persistence target through generic PostgreSQL adapters. Enterprise Batch 49155047399 and Activity Ledger 49179778571 succeeded. No schema, credentials or deployment changed.
- PR #1482 merged as bba08e0bda4e51d09faf21cb663a20f91dd95864 (head a160a36bfbc6068e78c08c4e43dc9db8a44421ff): provider-neutral model pools and cooldowns, process-local only. TIA Agent Runtime 49160037946, PostgreSQL Conformance 49160037939, Final Enterprise Batch 49160037901, W1 D05 AST Census 49160037900 and Activity Ledger 49175313869 succeeded.
- WP-A remains incomplete. Current source lacks trusted requester-project attribution, provider account/project/quota/API-surface/secret-reference binding on the model target/attempt, and a proven bridge from ModelAdapter.generate(ModelRequest) to the Foundation-gated JIT secret resolver. D03 ResearchProject IDs are not consuming-project identities.
- Next parallel TIA work: define and test an attempt-bound provider execution context using existing Foundation identity/secret contracts; do not create a duplicate registry/ledger or request a Google key before the deterministic adapter and non-billable smoke harness are ready.
- Canonical priority remains W1/#521 source-to-sink closure. W0 active; W1 open/blocking W2; W2–W7 not accepted; TIA production/#455 remains gated.


## W1 EC-02 — platform command Foundation boundary — 14 December 2026

PR #1514 merged as 75066d9af251ff1f390fd04d73e9379b2d6e0181 (head b97ae143f99e8f17dcf5c52c802bced604f2fdef). AuthorizedPlatformCommandService now requires FoundationApplication and routes all six Business-scoped authorization calls through check_business_access_as with the TrustedRequestContext. The real integration fixture now authenticates through FoundationApplication + RequestAuthenticationGuard and exercises allowed, cross-Business denied and suspended-identity denied paths.

Exact-head CI: Final Enterprise Batch #49303212516 — 1,054 passed, 0 failures, 0 errors, 0 skipped; W1 D05 AST Census #49303212246 succeeded; Project Activity Ledger #49303212327 succeeded after retry. The transient first Activity Ledger append attempt returned GitHub API 500 and was retried successfully.

This retires six injected low-level AccessController callsites in this class. It does not prove a non-test production construction or external runtime flow. The 38 injected require_scope bindings remain unproven; all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. Three direct FoundationApplication AccessController.require expressions remain trusted-context-derived. W0 active; W1/#521 open/blocking W2; W2–W7 not accepted; TIA production/#455 remains gated.


## TIA WP-A trusted adapter execution-context bridge — 14 December 2026

PR #1516 merged to `main` as `8faa4a88fa60f908f549fac63ad713d47a8b25f4`.

- `ModelAdapter.generate` now accepts the validated `AgentExecutionContext` as a separate keyword-only argument.
- `LLMRoleExecutor` forwards the exact execution context without adding it to `ModelRequest`.
- `_TargetBoundAdapter` validates and forwards the context to the concrete adapter.
- `PooledModelAdapter` preserves the same context across model-pool admission.
- Focused tests assert context identity/forwarding across direct runtime, provider-registry and model-pool paths.

Exact PR-head evidence (head `0193518a7de8f5a33a707f5a3bea559f3fa5dfef`):
- TIA Agent Runtime run #49323342209: **230 passed**.
- Final Enterprise Batch run #49323341613: **1,054 passed, 0 failures, 0 errors, 0 skipped**.
- W1 D05 AST Census run #49323341843: **4 passed**, artifact uploaded.
- Project Activity Ledger run #49323341533: succeeded.

This is only the trusted-context interface bridge. No concrete Google adapter, secret alias grant, requester-project identity, provider account/project/quota/API-surface binding, live credential, external provider call, paid usage, schema migration or deployment was added. No claim is made that a concrete adapter has yet invoked `TIAFoundationSecretGateway`.

**Next WP-A engineering increment:** identify the existing Group source-of-record and trusted boundary for consuming-project identity without repurposing D03 ResearchProject IDs; then add attempt-bound provider account/project/quota/API-surface and logical secret-reference binding, followed by concrete adapter JIT secret-gateway use and deterministic non-billable tests. No live key request or provider smoke test until those contracts and the harness are accepted.

Phase gates unchanged: W0 ACTIVE / NOT CLOSED; W1 / #521 OPEN / BLOCKING W2; W2 BLOCKED / NOT ACCEPTED; W3–W7 NOT ACCEPTED; TIA production / #455 remains OPEN / gated.


## TIA WP-A provider execution identity binding — 14 December 2026

PR #1517 merged as `2a4f51ad360a50b1d8c6d2648dad3f21e10f4048`.

- `ModelTarget` carries provider account/project identifiers, quota scope, API surface and logical secret-reference ID.
- Immutable `ModelExecutionTargetBinding` carries the same values into the selected attempt; configuration identity hashes include them.
- The existing Owner model-configuration API and versioned store persist and return the fields; historical snapshots without the new fields still decode.
- FREE-tier provider targets fail closed at registry resolution unless quota scope, API surface and logical secret-reference ID are present.
- `PooledModelAdapter` rejects a request when its bound quota scope differs from the configured pool key.

Exact PR-head `a5333b1cb3a4e09c90f85e84150326246e0eeee2`: TIA Agent Runtime **232 passed**; Final Enterprise Batch **1,055 passed, 0 failures/errors/skips**; W1 D05 AST Census **4 passed**; Project Activity Ledger succeeded.

No secret value, Google adapter, live provider call, paid use, schema migration, deployment or production activation. Remaining: trusted requester-project identity; concrete adapter use of the Foundation JIT secret gateway; adapter conformance and deterministic non-billable harness. Do not use D03 ResearchProject IDs as consuming-project identity. W0/W1/W2–W7 and TIA production gates unchanged.

 
## TIA WP-A Foundation JIT secret adapter — 14 December 2026

PR #1518 merged as `e5f3a19e53dbb8eaadd870c30e3dd7a9c140d43f`.

- `FoundationJITModelAdapter` requires a persisted model invocation attempt, immutable target binding and trusted execution context.
- It resolves the binding's logical secret alias through `TIAFoundationSecretGateway.retrieve_for_adapter` at invocation time.
- It verifies the returned `SecretMaterial` is scoped to the exact task Business and passes material separately to the provider adapter method.
- The secret value is not placed in `ModelRequest`, task state, prompt input or usage metadata.
- The TIA Agent Runtime workflow includes the gateway/adapter test module.

Exact PR-head `ccea8a17379915fd5b927f66af3e546f0b1e2b8b`: TIA Runtime **241 passed**; Final Enterprise Batch **1,055 passed, 0 failures/errors/skips**; W1 D05 AST Census **4 passed**; Project Activity Ledger succeeded.

No provider implementation, secret grant, live vault credential, external call, paid usage, deployment or production activation. Remaining: authoritative requester-project identity, concrete Google/provider adapter, approved secret grant/custody, and deterministic non-billable provider transport conformance. W0 active; W1/#521 blocks W2; W2–W7 not accepted; TIA production/#455 gated.

 
## TIA WP-A trusted requester Business binding — 14 December 2026

PR #1519 merged as `439130eb43ae1abe2199073ae7e3f477f6d276cf`.

- `ModelExecutionTargetBinding.requesting_business_id` is populated only from the trusted task scope.
- `FoundationJITModelAdapter` compares it to the Business ID in the same `AgentExecutionContext` and fails closed before secret lookup on mismatch.
- Current TIA consumer attribution is the Group Business ID. This remains separate from provider account/project/quota identity; no new Project Registry is created and D03 ResearchProject IDs are not reused.
- A future Business with multiple independently attributed projects needs an explicit Group identity/mapping contract.

Exact PR-head `a1202f25490052c6890363e7fb523beb4e4bad1f`: TIA Runtime **242 passed**; Final Enterprise Batch **1,055 passed, 0 failures/errors/skips**; W1 D05 AST Census **4 passed**; Project Activity Ledger succeeded. No live provider credential/call, paid use or production activation.

## TIA WP-A Gemini Interactions adapter — 14 December 2026

A delegated engineering decision is recorded in `docs/implementation/DEC-TIA-WPA-001_GEMINI_INTERACTIONS_ADAPTER.md` and `docs/governance/DECISION_REGISTER.md`. The new branch `tia/wp-a-gemini-free-adapter-20261214` adds `GeminiInteractionsAdapter` for `gemini-3.5-flash-lite` through the current Interactions API (`gemini.interactions.create`), with stateless `store=false` requests. The adapter is designed to sit behind `FoundationJITModelAdapter`; it receives only exact Business-scoped `SecretMaterial` at invocation time and does not retain credentials.

Changed paths: `src/tia/agents/gemini_model_adapter.py`, `tests/test_tia_model_gemini_adapter.py`, `pyproject.toml`, `.github/workflows/tia-agent-tests.yml`, `docs/architecture/ADR-004-GEMINI-MODEL-POOLS.md`, `docs/governance/DECISION_REGISTER.md`, `docs/implementation/DEC-TIA-WPA-001_GEMINI_INTERACTIONS_ADAPTER.md`, and the integrated execution/adapter documentation. The workflow explicitly runs the new focused test module. The optional `gemini` extra supplies `httpx`; it is not a core dependency.

At this checkpoint no API key was provisioned, no live Google request or external data transfer occurred, no paid path was enabled, and the adapter is not wired into a production runtime. Exact-head GitHub Actions results are pending PR creation/review. Next: validate focused TIA Agent Runtime and Final Enterprise Batch on the exact PR head; then complete registry/runtime composition and provider eligibility/secret-grant gates without bypassing W0/W1/#521 or TIA #455.

The Interactions API is selected because current Google documentation marks it as the recommended interface for new integrations and `generateContent` as legacy (though still supported). The advanced `gemini-3.6-flash` candidate remains unimplemented pending explicit project/model eligibility and quota evidence; it is not a fallback. `store=false` is not a data-transfer authorization.

## WP-A Gemini adapter CI evidence — 14 December 2026

On code head `59b6926bac691b9e15c8ed8ced7010df7467894d` (PR #1520): TIA Agent Runtime workflow #49338230764 **SUCCESS — 253 tests passed**; Final Enterprise Batch #49338230669 **SUCCESS — 1,055 tests passed**; W1 D05 AST Census #49338230725 **SUCCESS**; Audit Witness Conformance #49338231054 **SUCCESS**; Project Activity Ledger #49338230701 **SUCCESS**. PostgreSQL Persistence Conformance #49338230797 **FAILED — 8 failed / 484 passed**, with stale/expired worker-attempt lease rejections in PostgreSQL discovery-tool and governed-workforce integration tests. This failure is outside the PR's changed code paths and is separately recorded on Issue #1358; it remains a real acceptance blocker and is not waived. Local test execution was unavailable because this environment could not resolve GitHub DNS for a clone. No live provider or production action occurred.

## WP-A Gemini routed registration — 14 December 2026

After PR #1520 merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`, the next bounded increment is being implemented on branch `tia/wp-a-gemini-registration-20261214`: a small composition helper that wraps `GeminiInteractionsAdapter` with the existing `FoundationJITModelAdapter` and returns an ordinary `ModelAdapterRegistration` for the existing `ModelProviderAdapterRegistry`. It creates no new registry, gateway, secret store, router, usage ledger or runtime. Its provider-readiness callback is mandatory and supplied by the trusted composition; the helper does not probe Google or retrieve secrets.

A routed-runtime test exercises the existing `RoutedLLMRoleExecutor`, model invocation ledger and Business-scoped usage guard using only a fake transport and synthetic JIT secret material. The discovery role already declares `secret.read`; the task must request it and Foundation must grant it in the actual runtime. No role capability is broadened by this increment. The test's fake gateway is not production authorization evidence; the existing `TIAFoundationSecretGateway` tests remain the authority for the real Foundation checks.

The prior PostgreSQL test-clock failure was corrected and merged in PR #1521 as `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`; exact-head PostgreSQL conformance passed 492/492. PR #1520 was refreshed on top of that merge and all exact-head gates passed: TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, W1 D05 AST Census, Audit Witness and Activity Ledger. PR #1520 then merged as `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`.

Still not authorized or implemented: actual provider account/project/quota/secret alias values, active Google key, live provider call, production runtime composition, external data transfer, paid fallback or production launch. The next PR must keep provider readiness false until the exact project/model/quota eligibility and Owner-authorized secret grant are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 acceptance remain open.

## Data-classification constraint confirmed — 14 December 2026

The shipped `DEFAULT_PROMPTS` use `AgentPromptSpec.data_classification="business_confidential"` by default. The existing `ModelTarget` policy explicitly prohibits FREE-tier targets from `BUSINESS_CONFIDENTIAL` and `RESTRICTED` data. Therefore **the current default TIA agent prompts are not eligible to route to Gemini Free**. The adapter's routed-registration test now proves both sides: the default discovery prompt is rejected by the Free target, while a separate synthetic `INTERNAL`-only prompt can exercise the route with fake transport and fake secret material. This test does not alter or downgrade any shipped prompt.

Gemini Free remains a capability for explicitly approved PUBLIC/INTERNAL-only work after task data minimization and classification; it is not the default model path for real TIA business records. Any prompt/data reclassification requires its own evidence-backed review and must not be used to evade the Free-tier boundary. Provider activation and live data transfer remain disabled.

## WP-A implementation status after routed registration merge — 14 December 2026

Merged implementation:
- PR #1521 `ac9b49ae93ab10543b55b6c111dccb4d93c7badf`: injects a timezone-aware clock into `PostgreSQLAgentTaskStore` (runtime default remains UTC wall clock) and fixes deterministic lease validation in integration tests. PostgreSQL conformance passed 492/492; wider Issue #1358 remains open.
- PR #1520 `10cbd6b1fa8ceaa24ab51c2bc34eda9fbd72178b`: concrete Gemini Interactions adapter for `gemini-3.5-flash-lite`, stateless `store=false`, Foundation JIT secret boundary, optional httpx transport and deterministic tests. Refreshed pre-merge gates passed TIA Agent Runtime 253, PostgreSQL 492, Final Enterprise Batch 1,055, D05 Census, Audit Witness and Activity Ledger.
- PR #1522 `7b517cb47c0d3eba5e78cfd62be4317201702378`: composition helper returns a `ModelAdapterRegistration` wrapping the existing `FoundationJITModelAdapter`; routed synthetic test through `RoutedLLMRoleExecutor`, invocation ledger and Business usage guard. TIA Agent Runtime passed 255, Final Enterprise Batch 1,055, D05 Census and Activity Ledger passed.

**Critical routing constraint:** the shipped `DEFAULT_PROMPTS` use `business_confidential` by default. Existing ModelTarget policy forbids FREE-tier targets from `business_confidential` and `restricted` data. The routed registration test confirms the default discovery prompt is rejected; only a separate synthetic `internal` prompt is used for the fake invocation. No shipped prompt classification was changed, and no default TIA role is eligible for Gemini Free today.

Still not configured or authorized: real provider account/project/quota values, active Business-scoped secret grant, verified project/model Free-tier eligibility and production readiness callback. No live key, live provider call, real data transfer, paid fallback or production composition has occurred. The next work is to define the exact target/readiness configuration only after those prerequisites are evidenced. W0/W1/#521, TIA #455 and the wider DB2-L/#1358 remain open; no launch acceptance is implied.


## TIA operational MVP — concurrent assessment recovery — 15 December 2026

PR #1562 merged as `b0804d8fe274f6165d793bb5cc77e29221715d4f`.

- Operational assessment version collisions now trigger a bounded re-read/recompute loop (three attempts).
- Identical concurrent inputs reuse the winning immutable assessment; differing module fingerprints advance from the winning version.
- Repeated collisions fail explicitly with `OperationalAssessmentConcurrencyConflict`; no blind/infinite retry.
- Deterministic tests cover both concurrent identical and changed inputs.

Exact-head evidence on PR #1562:
- TIA Operational Acceptance: 46 passed (run `49630286290`).
- PostgreSQL 17 persistence conformance: 504 passed (run `49630286256`).
- Final Enterprise Batch Acceptance: 1,055 passed, 0 failures/errors/skips (run `49630286225`).
- TIA DB2-L AST Census succeeded (run `49630286311` and `49630286236`); Project Activity Ledger succeeded (run `49630286366`).

No database schema/migration, provider, credential, external outreach, runtime activation, or production deployment was changed. This is deterministic concurrency-fault coverage, not load testing or production acceptance.

Current verified main after the merge and WP3 evidence note: `2737417d76edfd3d6447bd1f8d0273dc2f4d8c22`.

W0 remains active; W1/#521 blocks W2; DB2-L/#1358 and TIA production/#455 remain open. Gemini Free is not eligible for the shipped business-confidential prompts; no live provider route or credential activation is authorized.


## TIA operational MVP — PostgreSQL two-connection concurrency proof — 15 December 2026

PR #1564 merged as `2c2e2ec75b40f49fecd3de308a511d5d19729223`.

- Operational assessment service now depends on the provider-neutral TradeRequestRepository port.
- Added a real PostgreSQL 17 integration test with two separate connections synchronized so both initially observe no assessment.
- One connection commits version 1; the second collides on the unique version constraint, re-reads the winner and returns it as reused.
- The database history contains exactly one version-1 assessment after both calls complete.

Exact-head CI:
- PostgreSQL 17 persistence conformance: **505 passed** (run `49631176204`).
- TIA Operational Acceptance, Final Enterprise Batch Acceptance, both AST Census workflows and Project Activity Ledger: succeeded.

No live DB, schema migration workflow, production DB, provider, credential, external communication, or runtime activation was changed. This is deterministic two-connection coverage, not load/stress testing.

Current main at this checkpoint: `2c2e2ec75b40f49fecd3de308a511d5d19729223`.
W0 remains active; W1/#521 blocks W2; DB2-L/#1358 and TIA production/#455 remain open.


## TIA operational MVP — PostgreSQL concurrent different-input recovery — 15 December 2026

PR #1566 merged as `d17edcb7c7617c8ccb7bc94aea486796d8675aaa`.

- Added a real PostgreSQL 17 test using two separate psycopg connections and different cargo-quantity fingerprints.
- Both connections first observe empty assessment history. One persists version 1; the competing call handles the unique-version collision, rereads version 1 and creates version 2.
- The test verifies both immutable history records remain, version 2 changes only SHIPPING_FEASIBILITY, and unchanged LANDED_COST results carry forward.
- Exact-head checks succeeded: PostgreSQL conformance (run `49633183566`), Final Enterprise Batch Acceptance (run `49633183592`), TIA DB2-L AST Census (run `49633183649`), and Activity Ledger/append-event (run `49633183542`).

No live database, schema migration, production provider, credential, external communication, runtime activation or deployment was changed. This is deterministic two-connection coverage, not load/stress testing.

Current verified main after PR #1566: `d17edcb7c7617c8ccb7bc94aea486796d8675aaa`.
W1/#521 continues to block W2; DB2-L/#1358 and TIA production/#455 remain open.


## TIA operational MVP — API progressive assessment history acceptance — 15 December 2026

PR #1568 merged as `849a8fa57fd8c4de9cc9c8312d1b796c708c450d`.

- Authenticated API acceptance now changes cargo quantity from 500 MT to 750 MT after version 1 and verifies version 2 is created, not reused.
- Only SHIPPING_FEASIBILITY is marked changed; both immutable input snapshots and source references remain in history.
- The unified commercial report contains both assessment IDs/versions and both source references.
- Exact-head CI succeeded: TIA Operational Acceptance (run `49634399229`), Enterprise Batch Acceptance (run `49634399537`), DB2-L AST Census (run `49634399274`) and Activity Ledger/append-event (run `49634399380`).

This is API/report integration acceptance using the in-memory Foundation/SQLite test composition, not production composition or live commercial-data verification. PostgreSQL two-connection same-input and different-input races are separately covered by PRs #1564 and #1566.

Current verified main after PR #1568: `849a8fa57fd8c4de9cc9c8312d1b796c708c450d`.
W1/#521 continues to block W2; DB2-L/#1358 and TIA production/#455 remain open.


## TIA operational MVP — per-version audit linkage acceptance — 15 December 2026

PR #1570 merged as `d009fb1da57323c3e6b1286d332ab7f487f245bd`.

- Progressive assessment API acceptance now asserts two completed
  `tia.operational_analysis.run` audit events, each linked to its exact
  assessment ID, `operational_assessment` resource type and
  `business:BUS-TIA` scope.
- Exact-head checks succeeded: TIA Operational Acceptance (run
  `49634802245`), Enterprise Batch Acceptance (run `49634802275`),
  DB2-L AST Census (run `49634802460`) and Activity Ledger/append-event
  (run `49634802281`).
- This is reference-composition audit-linkage coverage only; W1/#521 durable
  Foundation audit and production composition remain open.

Current verified main after PR #1570: `d009fb1da57323c3e6b1286d332ab7f487f245bd`.


## TIA operational MVP — assessment version audit-linkage documentation — 15 December 2026

PR #1571 merged as `6b3d56394a01e9d9dab5313df844f731c3064ef9`.

- Documents the per-version audit linkage acceptance from PR #1570.
- Explicitly distinguishes the in-memory reference audit test from W1 durable Foundation audit acceptance.
- No production composition, live database or provider state is implied.

## TIA operational MVP — progressive product-family requirements — 15 December 2026

PR #1572 merged as `74e5e60cff9d23bee8249fc21e58c75baf1cb422`.

- Adds progressive requirement profiles for crude fish oil, coal and apples.
- Initial discovery remains unblocked; product-specific missing fields and clarification questions are evaluated at product-matching or commercial-qualification stages.
- Requirement changes produce a new immutable TradeRequest snapshot with optimistic expected-version validation. The current profile attributes use a backward-compatible `tia.requirement.*` encoding in `other_requirements`; this is a compatibility bridge, not a canonical product master.
- Exact-head CI succeeded: TIA PostgreSQL Persistence Conformance (run `49636980479`), TIA Operational Acceptance (run `49636980541`), Final Enterprise Batch Acceptance (run `49636980612`), TIA DB2-L AST Census (run `49636980352`), W1 D05 AST Audit Producer Census (run `49636980382`) and Project Activity Ledger (run `49636980462`).
- The domain update helper does not itself persist or append audit events. No API write route, new permission/action, schema migration, external communication or production change is included.

## TIA operational MVP — authenticated progressive requirement assessment API — 15 December 2026

PR #1573 merged as `414ae257073e164f0f7a77b0465eaf5c5c435c77`.

- Adds read-only `GET /api/v1/tia/requests/{request_id}/product-requirements?business_id=...&stage=...`.
- The endpoint returns request version, product family, stage readiness, missing fields and clarification questions.
- It reuses the existing Business-scoped `tia.request.read` authorization/audit path. No new permission or audit action was introduced.
- API acceptance covers crude fish oil, thermal coal and Polish apples. Initial discovery remains ready despite missing product-specific details, and assessment leaves the request version unchanged.
- Exact-head checks succeeded: TIA Operational Acceptance (run `49637876116`), Final Enterprise Batch Acceptance (run `49637876126`), TIA DB2-L AST Census (run `49637876013`), W1 D05 AST Audit Producer Census (run `49637876027`) and Project Activity Ledger (run `49637875888`).

### Remaining requirement-change gate

The next implementation step is not to reuse `tia.request.transition` for product-specification edits. A requirement update is a distinct business mutation. Before exposing a write endpoint, obtain the exact Owner-governed permission/action and accepted durable Foundation audit contract for that mutation, then implement the API write path with optimistic version checks, atomic persistence/audit semantics where supported, authorization-denial and append-failure tests, and immutable version readback. No live DB migration is authorized by this handover.

The current endpoint is read-only. The metadata encoding remains transitional. Product taxonomy, numeric normalization and validation rules for product-specific commercial attributes require further domain review; no legal/customs certification or external product compliance is inferred.

W0 remains active; W1/#521 continues to block W2; DB2-L/#1358 and TIA production/#455 remain open. The current work does not establish W1 acceptance, production readiness, or durable Foundation audit acceptance.


## TIA operational MVP — progressive product requirements in unified reports — 15 December 2026

PR #1576 merged as `9339cc1ab5eac94154a5ce70c0c181fb6c83ae00`.

- Unified commercial report now includes a dedicated Progressive Product Requirements section.
- Product Matching and Commercial Qualification are assessed independently for the existing crude fish oil, coal and apples profiles.
- Missing fields and clarification questions are included in report open items, while initial discovery remains unblocked.
- API acceptance verifies that crude fish oil report output surfaces missing TOTOX and origin-country requirements.
- A brittle report test that selected the Verification Checks section by numeric index was corrected to select by stable heading after insertion of the new section.
- Exact-head CI on `59ad8b538ab67580204c6a64f38cc1945b15adce` succeeded: Enterprise Batch Acceptance, TIA Operational Acceptance, PostgreSQL 17 Conformance, both AST Census workflows and Project Activity Ledger/append-event checks.
- Merge commit: `9339cc1ab5eac94154a5ce70c0c181fb6c83ae00`.

This is report/readiness visibility, not verification of actual product specifications, regulatory eligibility, HS classification, customs, tax, freight, route feasibility, supplier quotations or profitability. It does not add a request mutation, permission, audit action, schema migration, external provider, supplier communication or production deployment.

Current verified main after PR #1576: `9339cc1ab5eac94154a5ce70c0c181fb6c83ae00`.

The Owner decision in #1575 remains open. No product-requirement write API is authorized. W1/#521 continues to block W2; DB2-L/#1358 and TIA production/#455 remain open. No W1 acceptance, durable Foundation audit acceptance or production readiness is implied.


## Continuation reconciliation — 16 December 2026

The current continuation checkpoint is `docs/implementation/TIA_CONTINUATION_RECONCILIATION_2026-12-16.md`. Verified `main` baseline at this checkpoint is `cea558208a9fc39eda1a9e6587cb27142360d27e` (PR #1593 merged). The 16-Dec W1 D05 EC-02 revalidation is evidence-only: default ASGI app has no injected Foundation/TIA/services; TIA routes are opt-in; the TIA agent runtime is a SQLite reference composition without lifecycle ownership; the 38 Group OS `require_scope` ports remain unbound in the bounded source review; all 11 D05 rows remain UNKNOWN / NOT_PROVABLE. External hosting wiring remains UNKNOWN, not disproven.

W0 remains ACTIVE / NOT CLOSED; W1/#521 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L/#1358 and TIA production/#455 remain open. The product-requirement assessment API is read-only and the Owner decision #1575 remains pending. WP-E must not default to the empty health/OpenAPI-only ASGI app. Local/CI packaging is permitted under ADR-003; explicit trusted factories are required, and no production composition or deployment is claimed. No production composition, migration, credential, provider call, external data transfer or deployment is authorized. See the reconciliation document for source-backed details and next sequence.

 
## WP-E portable runtime implementation — 16 December 2026

PR #1587 merged as `cdea11025d35bb75efb107d4356cb0900e1c3e30`: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1587

- Branch: `tia/wp-e-portable-runtime-20261216`
- Merged PR head: `e38e37e2420637a21bd520cc13b5070d6b5fcb19`
- Added a non-root OCI Dockerfile, API and worker console commands, explicit trusted factory resolution, bounded environment configuration, JSON metadata logging/redaction, graceful API shutdown, worker batch-boundary signal drain and resource cleanup.
- The API runner does not fall back to module-level `app = create_app()`; a trusted `AI_GROUP_API_FACTORY` is mandatory.
- The worker runner requires `AI_GROUP_TIA_WORKER_FACTORY` to return an object with `worker.run_once` and `close()`. It does not create stores, Foundation identity, permissions, audit sinks or providers.
- Exact-head focused workflow #49683967629 passed 15 tests and built the OCI image. Final Enterprise Batch #49683967525 passed 1,055/1,055; PostgreSQL conformance #49683967636 passed 506/506; TIA Agent Runtime #49683967570, Audit Witness #49683967798, D05 Census #49683967480, DB2-L AST Census #49683967836 and Activity Ledger #49683967484 succeeded.
- This does not supply a production API/worker factory or establish a production composition. DB2-L/#1358 and W1/#521 remain open; no GCP resources, credentials, billing, IAM grants, provider activation or deployment occurred.

 
## Cloud Run shutdown-budget hardening — PR #1588 — 16 December 2026

PR #1588 merged as `51faca97709d394cda36cce463eda429c546dc7d`. The API runner now defaults Uvicorn graceful shutdown to 8 seconds and rejects values above 9 seconds, leaving margin inside Cloud Run's documented 10-second SIGTERM period before SIGKILL. Exact-head validation on `55fb6cc29781e868534fe69506f5da00ff680180`: TIA Portable Runtime #49684586483 passed 16 tests and Docker build; Final Enterprise Batch #49684586569 passed 1,055/1,055; DB2-L Census #49684586626, D05 Census #49684586494 and Activity Ledger #49684586486 succeeded.

This is lifecycle hardening only. It does not instantiate production API/worker factories or authorize deployment, GCP resources, IAM/secret bindings, credentials, billing or provider activation. W0/W1/DB2-L/TIA production gates remain unchanged.

 
## DB3 logical-replication CI slice — 16 December 2026

PR #1590 merged as `25240f7b358c1f00acd7d2ce0fcf160b74e19164`. It adds a disposable PostgreSQL 17 publisher/subscriber conformance test for initial snapshot, ordered INSERT/UPDATE/DELETE delivery, pause/resume catch-up, local identity-sequence non-replication and promotion-style sequence reseeding.

Exact-head validation on `c65913edd5ba914ffbbe97fad1ab7d134af53d96`: PostgreSQL Persistence Conformance #49685658493 passed 507 tests; Final Enterprise Batch #49685658346 passed 1,055 tests with zero failures/errors/skips; DB2-L AST Census #49685658196 and Project Activity Ledger #49685658233 succeeded.

This is a disposable CI mechanics proof only. It does not establish hosted Supabase/Neon connectivity or compatibility, schema/DDL migration, single-writer fencing, independent failure domains, measured RPO/RTO, automated failover/failback, backup/restore acceptance or production HA. No hosted provider, database, credential, replication slot or production data was changed. #1358 remains open.

 
## W1 D05 incident/SLA authorizer source trace — 16 December 2026

The bounded source trace now records three additional injected-authorizer service contracts:
- IncidentApplicationService: operations.incident.read plus status-specific acknowledge/mitigate/resolve/close permissions; verified employee actor; caller-supplied exact Business Scope.
- SLAReviewOperationalReportService: fixed operations.sla.review.report permission; verified employee actor; caller-supplied Group/Business Scope checked against stored SLA record/profile; case/workflow/SLA repositories share one SQLite connection.
- SLAReviewCaseWorkflowService: exact claim/decide permission map; verified employee actor; Scope reconstructed from the stored case Group/Company/Business tuple; case/workflow repositories share one SQLite connection.

Exact-name construction searches find test constructors only. Service-specific authorizers, reviewer/evidence verifiers and audit sinks remain injected; no production Foundation binding, authoritative ACTIVE catalogue entry, role mapping or Business grant is proven. This is evidence refinement only: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE, 38 injected bindings remain unproven, D02 R8 and D01 durable-denial gap remain open, W1/#521 blocks W2.

 
## W1 D05 source inventory — require_scope AST register v2

PR #1593 merged as cea558208a9fc39eda1a9e6587cb27142360d27e. The D05 AST census now reports 43 source-level require_scope call expressions across 37 files: 4 direct Foundation access-controller calls, 1 GroupToolBroker adapter call and 38 injected-authorizer calls. The persisted full source/actor/permission/scope expression register is in W1_D05_EC02_INJECTED_REQUIRE_SCOPE_CONSTRUCTION_TRACE_2026-12-15.md section 8.4.

This is static source evidence, not proof of runtime composition, production reachability, active permission catalogue membership, grants, trusted principal provenance or D05 acceptance. All 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; the 38 injected call expressions remain unbound; D02 R8 and D01 durable-denial gap remain open; W1/#521 still blocks W2.

 
## Constructor reachability census v4 — 16 December 2026

The census now scans 425 source Python files and 353 test/reference Python files with zero parse errors. Across the 38 classes containing require_scope calls it found 194 direct-name constructor-call candidates.

- 38/38 classes have test/reference constructor-call candidates.
- Only 3 classes have direct constructor candidates in src/: FoundationAuditAppendWitnessAuthorizer, FoundationGroupToolAuthorizer and GroupToolBroker.
- Those 3 source constructor calls all occur inside one function: build_foundation_group_tool_broker in group_operating_systems/tools/foundation_context.py.
- That source-defined factory has zero source callers and one direct test caller: tests/test_foundation_group_tool_audit_adapter.py:140.
- 35 of the 38 require_scope-bearing classes have no direct-name constructor candidate in src/.
- FoundationApplication itself has test/reference constructor calls only; no direct source constructor candidate was found.

This is static direct-name AST evidence, not a proof that no import alias, reflection, dynamic dispatch or external runtime loader exists. A source constructor candidate inside an uncalled factory is not a production-reachable composition root. The result therefore identifies no demonstrated production construction path for the 38 require_scope-bearing classes.

Exact-head evidence on e29c895ac3fec9e056b8f2fefe4331413df53754:
- W1 D05 AST Census #49688899819 — PASS; schema v4 and source/test constructor scan.
- Final Enterprise Batch #49688899865 — PASS; 1,055/1,055.
- TIA DB2-L AST Census #49688899932 — PASS.
- Project Activity Ledger #49688899822 — PASS.

Disposition unchanged: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; no production Foundation binding or grant is inferred; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2.


## W1 D05 constructor-reachability census v5 — PR #1596 (16 December 2026)

- Merged PR: https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1596
- Merge commit / current main checkpoint: `bc18e8d33a566e610e23c46b0d3ff11bcb913f37`.
- Exact PR head: `4c8a2542f587a5a9fc5c456074fe2c341a6a30f6`.
- The census now resolves simple `from module import Symbol as Alias` bindings for authorizer service constructor and source-factory call candidates, preserves the source spelling, and emits schema v5.
- Exact-head W1 D05 AST Census run #49691341188: PASS; the eight focused census tests passed. Artifact: `w1-d05-ast-audit-producer-census`.
- Exact-head census result: 425 source files, 353 reference/test files, zero parse errors; 43 `require_scope` calls across 38 classes; 194 constructor candidates. The observed counts did not change after alias resolution. Only three target classes have source constructor candidates, all inside `build_foundation_group_tool_broker`; that factory has no source caller and one test/reference caller.
- Exact-head TIA DB2-L AST Census #49691341245: PASS. Final Enterprise Batch #49691341325: PASS, 1,055 passed, zero failures/errors/skips. Project Activity Ledger #49691341209: PASS.
- Post-merge W1 D05 Census #49691510336 and Project Activity Ledger #49691510116: PASS.
- Static AST evidence only: local assignment aliases, re-export chains, reflection, decorators, dynamic dispatch, external loaders and runtime dependency containers may remain unresolved. No production composition or live Foundation authorizer binding is proven.
- Disposition unchanged: all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE; 38 injected authorizer bindings remain unproven; D02 R8 and D01 durable-denial gap remain open; W1/#521 remains OPEN / BLOCKING W2. No W2, production composition, database cutover, provider, credential, permission, cloud resource or deployment is authorized by this increment.


## TIA synthetic MVP sandbox — 2026-12-16

A developer-only runner and runbook now expose the existing deterministic Crude Fish Oil request-to-report acceptance scenario as one command: `python scripts/run_tia_mvp_sandbox.py`. The scenario reuses the existing fake discovery/website adapters, local test identity, in-memory SQLite repositories, approval-request test double, offer analysis, manual risk review and persisted report assertions. No second runtime, API, repository or commercial workflow was introduced. It uses synthetic fixtures only and does not start an HTTP server/worker, invoke an external provider, contact a supplier, dispatch an RFQ, or use production data/credentials. See `docs/implementation/TIA_MVP_SANDBOX_RUNBOOK.md`.

**Evidence boundary:** this is an executable developer/test harness, not a live operating MVP. Local tests were not run in this repository-connected session. Exact-head Final Enterprise Batch and Project Activity Ledger checks passed; PR #1618 merged as `daa10f8feb76c37dd7f3e9018828979216e1caca`; post-merge Project Activity Ledger passed; W0 remains active, W1/#521 remains open and blocking W2, and TIA production/#455 remains gated. No phase acceptance, production readiness, provider activation, deployment or launch is claimed.


## TIA MVP sandbox and local UI boundary — 2026-12-16 follow-up

- PR #1618 merged as `daa10f8feb76c37dd7f3e9018828979216e1caca`. Exact PR-head Final Enterprise Batch and Project Activity Ledger passed; post-merge Project Activity Ledger passed. The merged runner is `python scripts/run_tia_mvp_sandbox.py`; it reuses the existing synthetic Crude Fish Oil request-to-report acceptance test. Local test execution was not performed in the repository-connected session.
- Reconciliation after merge confirms that `src/ai_group_api/app.py` defaults to a health/OpenAPI-only app. TIA routes are registered only when an explicit `TIAApplication` is injected alongside the exact same Foundation application. `src/ai_group_api/dependencies.py` resolves browser sessions through Foundation and requires CSRF for writes. The portable API runner requires an explicit trusted factory; WP-E intentionally supplies no TIA production factory.
- The existing Owner Dashboard contains model-intelligence screens and a read-only TIA/D03 research-coverage view only. It is not a commercial TIA workspace for request intake, candidate review, evidence/verification, RFQ approval, offer intake, analysis and reports.
- Therefore no safe interactive local TIA UI can be honestly exposed by pointing the default ASGI app at the browser, nor by inserting a fake Foundation identity into an app-level factory. A local synthetic interactive composition would need to remain isolated in test/developer-only code and must not be importable by the production launcher or weaken Foundation session/CSRF/scope checks. Do not create that composition as a shortcut to W1/#521 or DB2-L/#1358.
- Next executable boundary: keep the merged synthetic journey as the current acceptance baseline; if an interactive local demo is pursued, first design a clearly segregated developer-only harness using existing service contracts and explicit test-only identity, with localhost-only binding, synthetic fixtures, no external providers/outbound actions, and tests proving it cannot be selected by the production factory. Production API/worker composition remains blocked by W1/#521 and DB2-L/#1358; production/#455 remains gated. No gate or external-action authorization changes.


## TIA continuation — PR #1620 merged (2026-12-16)

- PR #1620 merged to main: `c24ef55b762fede3dc142f2ce139f3bb0c249b8a`; exact PR head `23ee1493b9ff15cfb0149b3a6f7379f69347baa4`.
- Added the commercial continuation after PR #1619: structured manual offer intake linked to evidence, explicit-input landed-cost/margin scenario, manual evidence-linked risk review, and persisted report generation/display. Existing evidence/verification and internal RFQ approval handoff remain in the same journey.
- Exact-head dashboard E2E, dashboard build, Final Enterprise Batch and Project Activity Ledger checks all succeeded. Post-merge Project Activity Ledger succeeded. Post-merge dashboard build and E2E both passed (runs `49849660069` and `49849659770`); post-merge Activity Ledger also passed (`49849659844`).
- E2E uses browser fixtures; it is not evidence of live DB persistence or production service. Supplier/source authenticity is not inferred; FX and costs are operator inputs; incomplete costs stay incomplete; no supplier dispatch occurs.
- The older reconciliation note below stating that the Owner Dashboard has no commercial workspace is superseded by PRs #1619/#1620. The safe production-composition boundary remains unchanged.
- W1/#521 and DB2-L/#1358 remain blockers; production/#455 remains gated. No live provider, external messaging, credential/spend, migration, cutover or deployment was authorized.

---
## Owner-approved integrated AI Group / TIA direction — 2026-12-16

The Owner confirmed that AI Group is a multi-company enterprise platform and must not be reduced to TIA's technical foundation. TIA is intended to be created, governed and managed by AI Group as one operating company/business, consuming shared Group services. TIA is the first operating proof point, not the only company the Group must support. This direction does not imply legal incorporation or override the Company Factory's separate digital/operational/commercial/legal readiness states.

The approved programme weighting is AI Group 60% / TIA 40%. Provisional indicators: AI Group 25%; TIA product implementation (non-production) 55%; TIA operational readiness 10%; TIA composite ~42%; whole programme ~32%. These estimates are provisional until W0 completes a source specification → AD → implementation → tests → operational evidence crosswalk.

Use `docs/implementation/AI_GROUP_TIA_MASTER_REVIEW_AND_EXECUTION_ROADMAP.md` as the living execution dashboard. Keep this handover synchronized after integrated batches; do not use old handover snapshots to override current main evidence.

At baseline main `b1b2035b0c395f77847bf9630723a4f36c1b2687`, W0 remains active, W1 remains open/blocking W2, W2–W7 are not accepted, DB2-L #1358 remains open and TIA production #455 remains gated. PR #1623 was open at head `e1954ba1d0d5913d26122d3be65f94248bc3903d`; PostgreSQL conformance failed (518 passed / 1 failed, `AuditAppendNotConfirmedError`). Do not merge until corrected and all required exact-head checks pass.

---
## W0 Batch 0 current-main reconciliation — 16 December 2026

Current main: `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. Evidence register: `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

Historical note from the earlier review: the five inception seed files were not readable in that session. Owner clarification on 16 December 2026 supersedes this availability concern: those seed documents are not current delivery prerequisites, maintained repository successor records govern execution, and no restoration is required.

Historical count snapshot before the current W0 traceability correction: 73 AD IDs in Owner reconciliation and Department-to-Architecture Traceability; 74 matrix rows / 68 unique keys with six exact duplicate pairs and 13 unmapped AD IDs. Superseded by the latest W0 traceability checkpoint below.

PR #1625 merged as `3f7b13344ad4e51128137176c5ce5f26b5a744f8`; the trusted identity read transaction leak was corrected and all exact-head required checks plus post-merge Activity Ledger/W1 D05 census passed. PR #1623 is closed unmerged. This does not close W1/#521, DB2-L/#1358 or TIA production/#455.

---
## Final W1 D02 standalone authorization status — 16 December 2026

Current main: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1625 fixed the trusted identity read transaction lifecycle; PR #1629 removed the facade-owned transaction and `allow_staged=True` from standalone `check_scope_access_as()`. Standalone authorization now rejects caller-owned transactions and requires default `allow_staged=False` / durable COMMITTED audit.

Exact-head checks on #1629 head `b0b7b22318d7232630cfe7f748b73cc273a466dc`: PostgreSQL 519 passed (`49881699151`); Final Enterprise Batch 1,055 passed, 0 failures/errors/skips (`49881699559`, TIA excluded); Activity Ledger `49881699185`; DB2-L AST `49881699339`; W1 D05 AST `49881699182`; Workload Auth `49881699278`; EC-06 `49881699198`. Post-merge W1 D05 census `49882275792` and Activity Ledger `49882275641` succeeded.

#1623 closed unmerged; #1625 and #1629 merged. W1 remains OPEN/BLOCKING W2; no production protected-operation UoW, production composition, full injected-binding closure, denial durability or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

The current W1 D05 AST/source census v5 records 43 source-level `require_scope` calls across 37 files, including 38 injected authorizer Protocol calls. Its constructor scan covered 425 source files and 353 test/reference files with zero parse errors; it found 194 direct-name constructor candidates across the 38 classes, but only three source constructor candidates, all inside `build_foundation_group_tool_broker`, which has no non-test source caller. All 38 classes have test/reference constructor candidates; 35 have no direct source constructor candidate in `src/`. `FoundationApplication` itself has test/reference construction only. Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE. Post-merge W1 D05 census `49882275792` passed.

No production source callsite currently opts into `allow_staged=True`; the staged adapter methods/tests exist, but no proven production protected operation combines its write and Foundation audit event in the same caller-owned Workforce UoW. This is a composition and transaction-boundary gap, not a missing unit test.

The next integrated W1 batch must establish the real Group API/worker composition root, bind the 38 injected authorizers and six AccessController callers to concrete Foundation implementations and active permission IDs, select one concrete protected operation with a same-connection UoW, and prove committed/staged/denial/lost-ack/rollback/restart/recovery semantics. No generic callback API or blanket staged permission should be introduced.


---
## Latest verified repository checkpoint — 16 December 2026

Latest repository main: `f0b1330080401e2b9c6e71620bc3bd96f98f43a4` (documentation synchronization). Latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a` (PR #1629).

PR #1623 closed unmerged/superseded; #1625 and #1629 merged. Standalone `check_scope_access_as()` now requires durable COMMITTED audit and rejects caller-owned transactions. Exact-head PR #1629 checks passed (PostgreSQL 519; Enterprise Batch 1,055 D01–D09/shared tests, TIA excluded; Activity Ledger; DB2-L AST; W1 D05 AST; Workload Auth; EC-06). Post-merge Activity Ledger and W1 D05 census passed.

W0 remains ACTIVE/NOT CLOSED; W1 remains OPEN/BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN/GATED. Remaining W1 engineering target: production-reachable Foundation composition and one concrete protected-operation UoW with the business write and audit event in the same caller-owned transaction. Five primary source specifications and current department DOS remain unavailable as readable Project Files in this session; do not infer their content.


---
## Latest W0/W1 handover checkpoint — 16 December 2026

Base repository main before this W0 traceability batch: `0f67adafc59de51366c268598ee55d2353cc191f`. Latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1634 merged as `ffd75714caa809c690f76771c40aba3763b37d18`; PR #1635 merged as `0f67adafc59de51366c268598ee55d2353cc191f`. Both exact-head Enterprise Batch and Activity Ledger checks passed; post-merge Activity Ledger `49889166173` for #1635 passed. No post-merge Enterprise Batch run was returned for #1635.

Owner clarification: the five original project documents are inception seed lineage superseded by maintained repository successor records; they do not need restoration. The corrected TRACEABILITY_MATRIX has 73 rows / 73 unique keys. TR-BASE-051..056 duplicate copies were removed after byte-identical comparison; TR-BASE-069..072 were added from Owner-approved AD-037/042/043/044 specifications and TR-BASE-073 from the Owner-approved AD-059 scope. Direct AD mapping is 66/73; seven remaining AD IDs are explicit source/requirement-elaboration gaps in the W0 baseline register §5.1. AD-049 and AD-059 are mapped for bounded scope but remain unevidenced operationally. No requirement wording was invented and no remaining AD is treated as N/A.

W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; W2–W7 NOT ACCEPTED; DB2-L #1358 OPEN; TIA production #455 OPEN / GATED. The remaining W1 target is production-reachable Foundation composition plus a concrete protected-operation UoW; no production readiness is claimed.


---
## Latest W0/TIA handover checkpoint — after PR #1636

Current main: `0c997ec2d0dedf072cafd9abe89c3150f69bdccb`. Latest application-source baseline remains `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1636 exact-head Enterprise Batch and Project Activity Ledger checks passed; no post-merge push workflow runs were returned. The corrected matrix has 73 rows / 73 unique keys, 66/73 direct AD mappings and seven remaining source-backed requirement-elaboration gaps: AD-061/062/063/068/070/071/072. The W0 source register links TR-BASE-069..073 to their exact successor-source sections. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; no production readiness is implied.


---
## Latest W0/TIA handover checkpoint — after PR #1637

Current main: `922571cee68457f29c30a75c0e8de55cb8ca2c95`. Latest application-source baseline remains `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. PR #1637 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push workflow run was returned. W0 source register §6.151 records bounded source/test evidence for AD-061/062/063/068/072 and bounded negative-search results for AD-070/071. Partial D05 legal, D08 creative-asset rights, D03 research provenance, D07 venture/business-case and TIA RFQ/offer primitives do not establish full architecture implementations. Seven direct AD requirement-elaboration gaps remain. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; no production readiness is implied.


---
## Latest W0/TIA handover checkpoint — after PR #1638

Current main before this batch: `fa63f6def654f442325e26879084fde331215b19`. The seven remaining direct AD requirement-elaboration gaps are consolidated in `docs/implementation/W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md`. This register is not an Owner decision and creates no requirements. Await explicit Owner dispositions before detailed implementation; retain the current partial-capability boundaries. W0 remains ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA production #455 remain open/gated.


---
## Latest W0/TIA handover checkpoint — after PR #1639

Current main before this batch: `8d8b962e9186efac065f252f43c7f619c7731d3f`. The W0 Owner Decision Gap Register consolidates the seven direct AD gaps and records a bounded check of DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD; no explicit decision reference for AD-061/062/063/068/070/071/072 was found. Broader Owner decisions may still apply; confirm before inferring requirements. No new architecture scope or production authority is created. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA production #455 remain open/gated.


---
## Latest W0/TIA handover checkpoint — after PR #1640

Current main: `276e1954825ce88e833a9257157b9e76d36b58df`. PR #1640 exact-head Enterprise Batch and Activity Ledger checks passed; post-merge Activity Ledger passed; no post-merge Enterprise Batch run was returned. The seven direct AD gaps are consolidated in the Owner Decision Gap Register; no explicit AD-specific decision reference was found in the current Decision Register or Owner Continuity Record, and broader decisions require Owner confirmation. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA production #455 remain open/gated.


---
## Owner execution checkpoint — 17 December 2026

Canonical continuation record: [Owner execution checkpoint — 17 December 2026](docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-17.md). It captures the Owner's free-first/live-pilot direction, adapter requirement, decision-escalation contract, W0/W1 interpretation, parallel W2–W5/W3 delivery rule, exact PR/CI checkpoint and immediate execution sequence. Revalidate live GitHub state before acting; the checkpoint is not a gate-closure claim.


## TIA agent resume path and MVP operating decision — 17 December 2026

Start new TIA sessions with `docs/implementation/TIA_AGENT_QUICK_START.md`, then the latest Owner checkpoint, `docs/governance/TIA_EXECUTION_DELEGATION.md`, and `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md`. Refresh live GitHub state and inspect only task-relevant sources; do not repeat a full project audit by default.

Owner decision `DEC-TIA-MVP-OPERATING-001` is recorded in `docs/implementation/DEC-TIA-MVP-OPERATING-001_FREE_FIRST_SEMIPRODUCTION_MEASUREMENT.md`: the MVP is a controlled semi-production pilot using eligible free tiers, with Human-in-the-loop effort measured and ROI assessed. Public, terms-permitted open-web research may be PUBLIC; paid/licensed data and direct/private counterparty conversations are BUSINESS_CONFIDENTIAL; unknown/mixed data fails closed. Gemini Free remains within DEC-TIA-WPA-002's PUBLIC-only limits. No paid usage or production gate is waived.


## Continuation update — 17 December 2026 (PRs #1648 / #1647 merged)

PR #1648 merged (`4aa7b90332c4069a55aecf5dd7176ebbf07bfd08`) and PR #1647 merged (`01d68f78bc402928b6b2f2efa7e0cf9d11fd978a`). The latter adds a Foundation-authenticated TIA request-to-report journey on disposable PostgreSQL with deterministic provider/website doubles. Exact-head six-workflow CI passed; post-merge Activity Ledger and W1 D05 census passed. No production runtime, W1, DB2-L or TIA Production gate closure is implied.

Continue from `docs/implementation/TIA_AGENT_QUICK_START.md` and `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-17.md`. The next W1 task is the real Group API/worker composition root and one concrete same-connection Foundation protected-operation vertical slice. #510/#521/#1358/#455/#417 remain open.


## W1 continuation — PR #1650 merged (17 December 2026)

PR #1650 merged (`8bfe49a007d08681a5ad275cc4d1571291579359`). The `tia.request.create` path now stages its allowed Foundation authorization receipt in the same caller-owned PostgreSQL UoW as the TradeRequest write and TIA action audit. Eight exact-head workflows passed, including PostgreSQL conformance (536 tests) and W1 D05 AST census. This is one bounded protected-operation slice, not W1 closure or production composition acceptance.

Next: prove the real Group API/worker production root, concrete trusted workload issuer/verifier, active permission catalogue/grants and remaining authorizer bindings; then prove denial visibility, lost-ack and recovery. W1/#521, DB2-L/#1358 and production remain open. Resume from `docs/implementation/TIA_AGENT_QUICK_START.md` and the updated 17 December Owner checkpoint.


## Runtime factory boundary clarification — 17 December 2026

Current source has portable `ai-group-api` and `ai-group-tia-worker` launchers, requiring explicit `AI_GROUP_API_FACTORY` / `AI_GROUP_TIA_WORKER_FACTORY`. They are process shells only. `build_postgres_tia_composition` is a reusable HTTP factory but has no non-test production caller established. Do not create duplicate launchers; the next missing layer is the trusted concrete API/worker factory and its Foundation/permission/PostgreSQL Agent Runtime bindings. DB2-L/#1358 and W1/#521 remain open; Cloud Run resources and deployment remain Owner-gated. See the updated 17 December Owner checkpoint and runtime-entrypoint revalidation Section 7.


## Latest TIA continuation — PRs #1877 and #1878 merged (21 December 2026)

- PR #1877 merged as `ae4100c5043443bed682c62adee77e3cd6e93f3f`: test-only PostgreSQL Tool Invocation Ledger COMMIT-acknowledgement-loss characterization. Exact-head PostgreSQL conformance **588 passed**; Enterprise Batch, DB2-L AST Census and Project Activity Ledger succeeded.
- PR #1878 merged as `9431cd8ec9d6d5124e4926c157b607c25e4c7e7c`: test-only coordinated reconciliation COMMIT-acknowledgement-loss characterization. Exact read-back verifies the reconciliation case, usage reservation, invocation status and one outbox event committed together; identical retry does not duplicate the event. Exact-head PostgreSQL conformance **589 passed**; Enterprise Batch, DB2-L AST Census and Project Activity Ledger succeeded.
- Both PRs changed tests only. No production runtime, schema, migration, provider, role, audit contract or activation behavior changed.
- Resume from `docs/implementation/TIA_AGENT_QUICK_START.md` and `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-21.md` Sections 51–52.
- Next: continue the bounded DB2-L transaction/recovery and operational-acceptance gap review. Keep EC-08 typed audit and PostgreSQL RLS runtime-role changes behind their explicit gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358 and #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest TIA continuation — PR #1879 merged (21 December 2026)

- PR #1879 merged as `5262eac0d587bd0d073bddbcb48a44d10f191bfe`: test-only PostgreSQL reconciliation audit outbox source-ACK COMMIT-loss characterization. Exact-head PostgreSQL conformance **590 passed**; Enterprise Batch, DB2-L AST Census and Project Activity Ledger succeeded.
- Lost source-ACK response is recovered through exact pending/health read-back; repeating the same source acknowledgement is a no-op. This is not proof of Foundation destination delivery or independent witness durability.
- Resume from `docs/implementation/TIA_AGENT_QUICK_START.md`, Owner checkpoint Section 53 and DB2-L inventory Section 14.
- Continue bounded DB2-L transaction/recovery and operational-acceptance review. Keep EC-08 typed audit and RLS runtime-role changes behind explicit gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## DB2-L transaction ownership and operational recovery review — 21 December 2026

The bounded review is recorded in `docs/implementation/TIA_DB2L_TRANSACTION_OWNERSHIP_AND_OPERATIONAL_RECOVERY_REVIEW_2026-12-21.md`. It maps transaction owners across the TIA business API composition, model-only worker, task claim, fenced Discovery write, model invocation, LOCAL/FREE usage reservation, FND-079 relay, reconciliation and usage-overrun settlement. It also separates source-side acknowledgement tests from Foundation delivery proof.

The key operational gaps are the missing managed `close()` contract on the model-only runtime relative to `worker_runner.py`, the absence of an established production relay scheduler/alert/escalation path, intentionally terminal quarantine without a separately approved same-identity resolution path, and the lack of independent failure-domain/backup/restore/RPO/RTO evidence. RLS role/tenant context and EC-08 remain behind their existing gates. No runtime or security behavior is changed; #1358 and #455 remain open/gated.


## TIA worker lifecycle hardening — 21 December 2026

PR #1881 merged as `e54211de6bb9b0dd4f91afacd5db61e95d6d8e23`. The worker runner now best-effort closes invalid runtime objects when called directly, awaits asynchronous close, and logs cleanup failures without masking the original runtime contract error. Added tests cover invalid-runtime cleanup, cleanup-error preservation and async close on normal shutdown. Exact-head Portable Runtime/OCI build, TIA Agent Runtime, Enterprise Batch Acceptance, Census and Project Activity Ledger checks succeeded.

This does not close the PostgreSQL managed-resource gap: `PostgreSQLTIAAgentRuntime` remains caller-owned, and there is still no concrete production `AI_GROUP_TIA_WORKER_FACTORY`. Do not add a fake `close()` to the composition root or infer production readiness. W0 ACTIVE; W1 OPEN/BLOCKING W2; #1358/#455 OPEN/GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.



## Latest TIA continuation — PR #1883 merged (21 December 2026)

PR #1883 merged as `7dffa1ae7f4363ddc003e55478d53b1b5710d59a`. Test-only failure injection cancels the worker-loop task during an in-flight batch and verifies both propagation of `asyncio.CancelledError` and awaited asynchronous `close()`. Exact-head TIA Portable Runtime (including lifecycle tests and OCI build), TIA DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance all succeeded.

This is generic runner cancellation/finally coverage, not proof of concrete driver/provider cancellation, cross-store rollback, deployed signal handling, or production resource ownership. Factory cleanup of partially acquired resources remains the factory's responsibility if it fails before returning a runtime; the runner cannot close an object it never received. The caller-owned `PostgreSQLTIAAgentRuntime` must not gain a misleading close method that closes injected shared resources.

Resume from Owner checkpoint Section 56, `TIA_AGENT_QUICK_START.md`, and the DB2-L transaction ownership review addendum for PR #1883. Continue only non-activating lifecycle/failure evidence. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE. Do not change EC-08 typed audit or the RLS runtime-role contract before their explicit Foundation and Architecture/Security gates.



## Latest TIA continuation — PR #1885 merged (21 December 2026)

PR #1885 merged as `826567f1a6e8bf3d12b7438a9294d7c93ba479b1`. The worker loop now preserves an active batch exception or `asyncio.CancelledError` when `close()` also raises an ordinary exception, logging cleanup failure separately. A cleanup-only failure on normal shutdown still propagates. Exact-head Portable Runtime/OCI build, TIA Agent Runtime Tests, Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 Census and Project Activity Ledger all succeeded.

This does not prove successful resource release when close fails. Keep operational recovery and resource-owner responsibility explicit. Resume from Owner checkpoint Section 57 and the DB2-L review addendum for PR #1885. Next bounded increment: test that a cleanup-only close failure is surfaced on normal shutdown. No production PostgreSQL factory or activation is authorized. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.



## Latest TIA continuation — PR #1887 merged (21 December 2026)

PR #1887 merged as `08f5346f7a977114a7f12e7755c0b41c758b2e8b`. Test-only coverage proves a managed-runtime `close()` exception propagates when the worker loop has no earlier failure. Together with PR #1885, both error-precedence branches are now characterized: preserve primary batch failure/cancellation, and surface cleanup-only failure. Exact-head TIA Portable Runtime/OCI build, DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance succeeded.

Resume from Owner checkpoint Section 58 and the DB2-L review addendum for PR #1887. Next: inspect factory construction failure and resource acquisition boundaries without adding a production factory or pretending the runner can clean resources it never received. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest TIA continuation — PR #1889 merged (21 December 2026)

PR #1889 merged as `8b98902e26bcfa26a4c383238b449eb03045d594`. It fixes a partial-initialization defect in `build_postgres_tia_agent_runtime`: the helper now delays the caller-injected task store's workforce configuration mutation until optional FND-079 relay validation/construction and all other composition steps have succeeded. Two failure-injection tests prove the store remains unchanged on same-connection and invalid lookup-contract failures.

Exact-head TIA Agent Runtime, PostgreSQL Persistence, Final Enterprise Batch, DB2-L AST Census, W1 D05 Census and Project Activity Ledger all succeeded (runs `50859033850`, `50859034056`, `50859033780`, `50859033791`, `50859033745`, `50859033872` respectively).

Resume from Owner checkpoint Section 59 and DB2-L review addendum. Next: define/test only the outer factory acquisition/rollback contract; resources acquired before runtime return belong to that factory, while the worker runner owns cleanup only after a managed runtime is returned. Do not add a close method that closes injected shared connections or activate a production factory. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest TIA continuation — outer worker-factory acquisition audit (21 December 2026)

The source-grounded audit is recorded in Owner checkpoint Section 60 and the DB2-L transaction ownership review addendum. The worker runner calls a synchronous configured factory before it receives a runtime; if construction raises, cleanup of resources acquired inside that factory belongs to the factory. The current PostgreSQL model-only composition accepts caller-owned connections and does not acquire pools/connections or own their lifecycle.

No concrete non-test `AI_GROUP_TIA_WORKER_FACTORY` caller, source-side psycopg pool, or existing ExitStack acquisition owner was established in the bounded repository scan. External deployment wiring remains UNKNOWN. The future factory contract is explicit immediate cleanup registration, reverse-order unwind on failure, precise pool/check-in ownership, primary-error preservation, and one-time transfer to a managed wrapper that closes only resources it owns. No speculative factory/helper was added.

Resume from Owner checkpoint Section 60. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE. Foundation identity/audit and Architecture/Security RLS gates remain prerequisites; no production activation.


## Latest TIA continuation — PR #1892 merged (21 December 2026)

PR #1892 merged as `946fdcea04a3bfd91f35866a597c93ba1b300e1b`. PostgreSQL test coverage now exercises the usage-overrun settlement boundary: atomic transition of reservation/invocation/overrun case, exactly one terminal TIA reconciliation outbox event, idempotent same-approval/actor retry, and fail-closed rejection when live approval revalidation returns false. Exact-head Final Enterprise Batch Acceptance, Project Activity Ledger, TIA DB2-L AST Census and TIA PostgreSQL Persistence Conformance all succeeded.

The revalidator used by these tests is synthetic and bound to the exact test connection; it is not the authoritative Foundation approval registry/verifier or production identity proof. No EC-08 typed audit acceptance, independent failure domains or production settlement readiness is established. No source runtime behavior, schema, migration, role, RLS, policy, credentials, provider, scheduler, deployment or activation changed.

Resume from Owner checkpoint Section 61 and the DB2-L transaction ownership review addendum. Next: continue source-grounded transaction-boundary tests without representing synthetic approval verification as Foundation integration. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON_ACTIVATABLE.


## Latest TIA continuation — PR #1893 merged and execution direction (21 December 2026)

PR #1893 merged as `7e6da543995f360bed69830eb3983c91fc15c737`. Exact-head TIA DB2-L AST Census, Project Activity Ledger, Final Enterprise Batch Acceptance and TIA PostgreSQL Persistence Conformance all succeeded. The test-only case verifies COMMIT acknowledgement loss during overrun settlement, atomic persisted state, exactly one TIA source outbox event and idempotent retry. The revalidator is synthetic; this is not proof of Foundation identity or destination delivery, independent witness durability, EC-08 typed audit acceptance or production relay operation.

**Execution direction:** continue toward the semi-production TIA MVP integrated with AI Group, not an endless sequence of isolated micro-hardening tasks. Prioritize concrete end-to-end blockers: Foundation's authoritative identity/approval, typed audit and destination-delivery contracts; Architecture/Security RLS/runtime-role decisions; and the externally owned worker factory/resource lifecycle. Do not invent missing deployment wiring or bypass gates. Add a narrow test only when tied to a named end-to-end acceptance criterion. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; #1358/#455 OPEN / GATED; full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## Latest TIA continuation — EC-08 ToolBroker typed-audit integration focus (21 December 2026)

The next concrete integration package is the EC-08 `tia.tool.invoke` producer boundary. Current-main `FoundationRegistryToolAuditSink` remains on legacy append semantics (fresh UUID per call, collapsed scope, free-form reason and no typed receipt/exact read-back). The provider-neutral `FoundationAuditAppendPort` exists, but the current PostgreSQL Foundation audit store does not implement it; the SQLite reference adapter is not the authoritative PostgreSQL system of record.

Do not implement a speculative adapter or parallel audit table. First close D02 event identity/immutable projection and typed API mapping; D04 metadata/provenance/retention; D01 UNKNOWN/CONFLICT hold/quarantine; D05 actor/scope attribution; and Foundation + Architecture/Security acceptance of the authoritative PostgreSQL store, exact primary lookup and transaction ownership. Then implement the adapter and TIA sink migration together with PostgreSQL fault/recovery conformance. B0 claim-intent work (#1770/#1774/#1820) is already implemented/tested and should not be reopened. W1/#521 remains OPEN/BLOCKING W2; #1358/#455 remain OPEN/GATED; full PostgreSQL Agent Runtime remains NON-ACTIVATABLE. See #521 comment `7922422037` and Owner checkpoint Section 63.


## Delegated execution posture — 21 December 2026

Apply the owner-approved TIA delegation directly: do not wait for inactive internal department Agents for routine technical/programming decisions. Make and record technical decisions as `Approved under Delegation`, execute integrated work packages and continue independent MVP work. Do not misrepresent specialist/Owner approval or cross reserved boundaries (group policy/architecture, professional Finance/Legal/Compliance judgment, external spend/providers/credentials, required security/repository review, production activation). For gated packages, stop only the affected portion; continue safe independent work. See Owner checkpoint Section 64 and `TIA-DEC-2026-12-10-01_Integrated_Execution_and_Programming_Delegation.md`.


## Latest TIA continuation — PR #1901 merged: shared D03 retrieval limiter (21 December 2026)

PR #1901 merged by squash as `6692aa2de7f6e7aa1d6124e0280a7bb9ecc554c2`; main was verified at that commit. The PR-head checks all succeeded, including TIA Discovery/Website Provider Tests, Governed Provider Integration, Operational Acceptance, Reconciliation, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census, Project Activity Ledger and PostgreSQL Persistence Conformance. The PostgreSQL suite reported 616 passed; the new independent-connection limiter migration and shared rate/concurrency tests passed.

The in-process source semaphore/deque has been replaced by an injected reservation-limiter contract. Automated retrieval now requires a shared limiter when enabled. The PostgreSQL implementation serializes reservations by source with transaction-scoped advisory locks, database time, a rolling 60-second request window and expiring concurrency leases. Each reservation/release uses a short independent connection transaction; no transaction is held open during HTTP.

The isolated `tia.website-retrieval-runtime` migration is intentionally outside the TIA business migration plan and Agent Runtime migrations. It is not applied by this PR. It enables RLS on the internal reservation table without a user-facing policy; runtime-role access remains a DB2-L/security acceptance item.

D03 remains the source-policy/grant authority through its application service. Its current SQLite repository is not transactionally atomic with the TIA PostgreSQL limiter; no cross-domain atomicity is claimed. The limiter enforces transport budgets only and does not grant permission or activate sources.

Automated retrieval remains disabled by default; the PostgreSQL composition requires an explicitly supplied PostgreSQL shared limiter, global enablement and a source-ID allowlist. No source was activated, no external HTTP was used, and no production migration, credential, deployment or activation was performed.

Next: continue the end-to-end D03-to-TIA authorization/policy evidence review and close only demonstrated gaps. Runtime-role RLS, production composition, source-specific approval/security review and explicit activation remain separate gates. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## D03 source-policy verifier regression closure — PR #1902 (21 December 2026)

PR #1902 merged to main as `d4f18d8dda85a98cea376ef88c9210a7d3cdb7e6`. The D03 Research Integration Contract Tests passed: 202 tests, including the new source-policy verifier lifecycle cases. Final Enterprise Batch Acceptance and TIA DB2-L AST Census also succeeded; Project Activity Ledger succeeded. The main branch was verified at the merge commit. No post-merge push workflow runs were returned at verification time.

The grant-creation path already required a callable `source_policy_verifier.verify_source_policy` and revalidated the exact source locator, terms, license, access policy, robots policy, permitted use and retrieval mode before persisting a retrieval grant. The earlier lifecycle test used `object()` as that dependency, which did not exercise the actual contract. PR #1902 corrected the fixture with a deterministic synthetic verifier and added explicit tests that:
- all exact source-policy inputs are passed to the verifier;
- a negative verifier result denies grant persistence; and
- a missing verifier contract fails closed.

This closes the test-fixture gap, not the operational implementation gap: the repository search found no concrete production `SourcePolicyVerifier` implementation (only the injected service port and test doubles). A production deployment must supply a trusted verifier implementation; the D03 service correctly denies grant creation when it is missing. Do not treat synthetic verifier tests as real terms/license/robots validation.

No source was activated, no live policy documents or external HTTP were accessed, and no production deployment or schema migration occurred. Existing statuses remain unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.

Next engineering focus: define and integrate the production-grade source-policy verification port/evidence contract (including provenance, freshness, scope and independent review) without weakening the fail-closed behavior. It must remain synthetic/local in tests until separately approved for any live source verification.


## Latest TIA continuation — D03 policy attestation v2 merged (21 December 2026)

PR #1903 merged as `b15bf0bc75088f84728b7b4ffbd985e6f7a4df63`. Main was subsequently advanced by test-fixture cleanup PR #1904 to `7b2db0f632b14de13fa38e0eac786d8fdb6fc1a3`; main was verified at this latest commit.

PR #1903 introduces `SourcePolicyVerifier` and immutable `SourcePolicyVerificationReceipt`. D03 now requires a typed, fresh receipt bound to exact source ID/version, Foundation scope, locator, permitted use, retrieval mode, intended purpose and all four terms/license/access/robots references. Each policy outcome must be VERIFIED and have its own evidence reference. The receipt carries verifier identity, immutable verification reference, verified-at and expiry. Source draft creation and automated grant creation require this receipt; D03 derives stored policy outcomes from it and stamps `policy_verification_ref`. Caller-supplied VERIFIED enums and legacy boolean verifier results are not authoritative. D03 retrieval authorization contract is v2; legacy v1 grants and grants without policy receipt provenance cannot authorize automated retrieval.

PR #1903 CI passed: D03 Research Integration Contract Tests (206 tests), TIA Operational Acceptance, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, Governed Provider Integration, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. PR #1904 then corrected test fixture field names/formatting and all the same applicable CI checks passed, including D03, operational acceptance, PostgreSQL conformance and enterprise batch. Main is at `7b2db0f632b14de13fa38e0eac786d8fdb6fc1a3`. No post-merge push workflows were returned at verification time.

Important remaining gap: the repository now has the typed verifier port and contract, but still no concrete production `SourcePolicyVerifier` implementation. Synthetic test doubles prove only contract behavior, not actual live terms/license/access/robots review. Production wiring must supply a trusted verifier that resolves and evaluates the exact evidence and returns current, source-bound receipts. No live policy documents were fetched and no source was activated.

No source-specific activation, paid provider, external HTTP, production migration, deployment or credential change occurred. D03 remains SQLite-backed; the TIA PostgreSQL shared retrieval limiter is a separate transport budget and no cross-domain atomicity is claimed. Runtime-role RLS, PostgreSQL authoritative D03 persistence, production worker composition and source-specific pilot approval/security gates remain separate.

Statuses unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.

Next: integrate a real production verifier behind the typed port only after its trusted evidence source and review responsibility are defined; otherwise continue independent end-to-end TIA backend work without activating retrieval.


## Delegated D01 operational path and trusted creation — PRs #1905–#1907 (21 December 2026)

The Owner clarified the operating model for this project: TIA is currently being managed and executed by the Owner and the delegated TIA execution lead. No departmental Agents, separately staffed authority owners, or independent reviewers are active. Internal technical, architectural, security-design, operational and implementation decisions within the agreed TIA vision are delegated to the execution lead; do not block engineering while waiting for unstaffed internal roles. The Owner retains decisions that require a real external person or commitment, including legal/professional judgment, paid spend, third-party accounts/credentials, external communications, and material production exposure requiring Owner action. Automated CI and self-review are engineering controls, not independent assurance. This clarification supersedes older handover wording that treated an unstaffed internal reviewer as a prerequisite for delegated engineering decisions.

### Merged work

- PR #1905 merged as `1d846afd7e4485af1516beaaad9425d56eb0a9de`: D04/EC-08 source bounds and canonicalization source review. It records the current 256-character Python string check, JSON payload canonicalization and SHA-256 behavior, missing UTF-8 byte bounds/closed identifier grammars, and the absence of a persisted canonicalization-version identifier. It does not turn the candidate canonicalization label into an approved production contract or close W1.
- PR #1906 merged as `bd8a7b8971be54dbb869ca8eda781b56bfdcd91e`: D01 delegated operational disposition. It establishes project triage, UNKNOWN/CONFLICT/quarantine handling, escalation to the Owner, and the boundary between GitHub engineering work tracking and production incident/notification systems.
- PR #1907 merged as `b96afbdeec67467eab86e2b74c71a0369927ff97`: trusted idempotent incident and internal-notification creation through the existing Platform Incident Registry and notification inbox. Main was verified at this merge commit.

### D01 implementation delivered

- `IncidentApplicationService.open_from_source` now creates or confirms a stable incident identity bound to source type/event identity and exact Group/Company/Business scope. It uses a dedicated `operations.incident.create` permission, preserves the trusted opener in incident history, and rejects same-identity immutable-content conflicts.
- `InternalNotificationService.create_incident_notification` now creates or confirms a stable notification bound to the same source identity and exact scope. It uses a separate `operations.notification.create` permission and an explicitly configured role queue. A conflicting incident/source/notification payload is rejected rather than silently accepted.
- The existing registry/inbox are reused; no parallel exception queue or new table was introduced.
- A focused test module was added and included in the Final Enterprise Batch Acceptance workflow's shared incident-registry test step. The W1 D05 AST census baseline was explicitly updated from 201 to 203 test/reference constructor candidates for the two new trusted-service fixtures; the census workflow passed.
- PR #1907 exact-head checks passed: Final Enterprise Batch Acceptance Tests, W1 D05 AST Audit Producer Census, TIA DB2-L AST Census and Project Activity Ledger. No PR review was requested or recorded; mergeability and checks were verified. This is delegated internal self-review plus automated CI, not independent assurance.
- No post-merge push workflow runs were returned at verification time.

### Remaining boundaries

- The new permission IDs are source-level service contracts. No production permission-catalogue activation, role assignment or live Foundation grant is established.
- SQLite remains a reference/development/test implementation. This does not establish PostgreSQL authoritative incident/inbox persistence or production service composition.
- A configured role queue does not imply that a human is staffed, receives an external alert, or acknowledges it. There is no staffed on-call rota, response SLA or external notification transport.
- No production activation, deployment, live external retrieval, paid provider, credential issuance or external communication occurred.
- D01 trusted creation is now implemented at the service boundary, but runtime wiring from TIA UNKNOWN/quarantine events into these services, durable PostgreSQL persistence, and end-to-end restart/recovery evidence remain future implementation work.

Statuses remain unchanged: W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE. Continue the TIA MVP/backend and AI Group integration path; do not divert to dashboard work.

### Free production tooling authority

The Owner also explicitly authorized progressive adoption of free production-grade tooling when it closes a real TIA operational gap. The execution lead may choose and integrate free/open-source/local/self-hosted tools for tests, CI/CD, security analysis, observability, backup/restore, failure injection, recovery and automation under delegation. A "free" hosted service that requires new external accounts/credentials, protected-data transfer, legal terms, paid upgrades or material external production exposure is still an Owner decision. Do not postpone useful production controls merely because this is an MVP.

## TIA reconciliation-to-incident projection — PR #1910 (21 December 2026)

PR #1910 merged as `e4a5ea8c9c77e518811d18962aecc45049adc71d`.

### Delivered capability

- Added `TIAReconciliationIncidentProjector` at `src/tia/agents/operational_incidents.py`.
- It projects an OPEN `ReconciliationCase` into the existing Platform Incident Registry and internal notification inbox using the already implemented trusted `IncidentApplicationService` and `InternalNotificationService`.
- Source identity is deterministic from exact Group/Company/Business scope, source type and reconciliation case ID. It does not create a second queue or persistence model.
- It requires a live `TrustedRequestContext`, exact incident read/create and notification-create permissions, an explicitly configured severity, and an explicitly configured role queue. Severity and staffing are not inferred.
- If incident creation commits but notification creation fails, a later same-case projection reuses the incident's original timestamp and safely retries notification creation without duplicating the incident.
- Tests cover idempotent projection, exact permission checks, scope mismatch rejection, non-OPEN case rejection, and failure/replay recovery.

### Validation evidence

Exact PR head `75e41ebeada6edf1ff09320f2c23df6b7dd02bbf` passed:
- Final Enterprise Batch Acceptance Tests.
- TIA Agent Runtime Tests.
- W1 D05 AST Audit Producer Census (the reviewed test/reference constructor baseline moved 203 → 206; source-side candidates unchanged).
- TIA DB2-L AST Census.
- TIA PostgreSQL Persistence Conformance.
- Project Activity Ledger.

PR #1910 merged successfully. Main was verified at `e4a5ea8c9c77e518811d18962aecc45049adc71d`. No post-merge push workflow runs were returned at verification time. No independent review was recorded; the change was delivered under Owner delegation with automated CI.

### Remaining integration boundary — do not overstate

This is a tested application-service projection capability, **not yet an automatically invoked production workflow**. The provider adapter's UNKNOWN hook is not yet composed with a live trusted-context provider/projector, and there is no scheduled recovery worker invoking projection for pending cases. A runtime composition must reauthenticate the exact workload identity and verify all three permissions before calling the projector. A production severity policy and real Foundation queue-to-role mapping must be explicitly configured; test values do not establish production policy or staffing.

SQLite incident/inbox stores remain reference persistence in this path. PostgreSQL authoritative persistence, cross-store transactional/outbox recovery, runtime worker wiring, external alert delivery and human acknowledgement remain unproven. No provider was activated, no external HTTP or paid provider was used, and no deployment or credential change occurred.

Next execution: build the trusted runtime composition and durable retry/recovery path for projecting open reconciliation cases, then establish PostgreSQL authoritative incident/inbox persistence and restart/failure-injection evidence. Keep W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 69. Foundation-authenticated D01 incident projection invoker — PR #1912 — 21 December 2026

### Merged implementation

- PR #1912 merged to `main` as `caf3124316f2ccf61a74f2b3f17ed40707932161` (squash merge); exact PR head: `b0ffff67129ad164bc51f9fd954f0b00639638a0`.
- Added `FoundationTIAIncidentProjectionInvoker` in `src/tia/agents/foundation_authorizer.py`. It authenticates the exact TIA task role and scope through Foundation, checks that the OPEN reconciliation case matches task ID, role ID and scope, and re-checks `operations.incident.read`, `operations.incident.create`, and `operations.notification.create`.
- A worker-specific credential is used only when the task has an execution policy and the worker identity is verified. The short-lived trusted session is revoked in `finally` after projection.
- Optional invoker injection is exposed through `src/tia/provider_tool_adapters.py` and `build_provider_tool_bindings`. Once a standard OPEN reconciliation case is durably created, a configured invoker may project it. If projection fails, the durable case remains; this PR does not add a scheduled retry worker. Overrun-case projection is not included.
- Focused tests cover short-lived session lifecycle, fixed permissions, Foundation denial/revocation, exact task/case/role/scope matching, worker mismatch and worker-specific credential selection.

### Exact-head CI and merge evidence

Exact PR head `b0ffff67129ad164bc51f9fd954f0b00639638a0` passed all eight reported workflow runs: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime Tests, TIA DB2-L AST Census, TIA Governed Provider Integration Tests, Project Activity Ledger, W1 D05 AST Audit Producer Census, TIA Reconciliation Tests, and Final Enterprise Batch Acceptance Tests. The previously pending PostgreSQL conformance job completed successfully before merge.

PR #1912 is closed/merged. The `main` branch was independently fetched and confirmed at `caf3124316f2ccf61a74f2b3f17ed40707932161`. No post-merge push workflow runs were returned at verification time.

### Remaining boundary and next work

- The invoker remains an optional composition port; this merge does not configure live Foundation credentials, role grants, severity policy, queue mapping, or a production runtime. No automatic retry/recovery worker is present.
- The projector still relies on SQLite reference persistence. PostgreSQL authoritative incident/inbox persistence, cross-store transaction/outbox semantics and restart recovery remain open.
- Next: implement durable replay/recovery from the reconciliation case without re-running provider execution or changing source identity/timestamps; then establish the authoritative PostgreSQL incident/inbox transaction and outbox boundary from existing contracts before changing schema or adding parallel persistence.
- No source activation, live external HTTP, paid provider, credential change, deployment or production release occurred.

W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 69. PR #1914 merged — reconciliation incident projection recovery — 22 December 2026

### Merge and exact-head validation

- **PR #1914** (restart-safe reconciliation incident projection recovery) merged by squash as `e8d3cbf8607b215255f879c6a598d8ce149e1be1`.
- Verified `main` HEAD equals the merge commit above; PR state is CLOSED / MERGED.
- Final PR head: `4ce176a1af44fc0307684cf92c0f0e572fa3c30d`.
- All six exact-head checks succeeded: Final Enterprise Batch Acceptance, TIA Agent Runtime, append-event / Project Activity Ledger, W1 D05 Census, DB2-L Census, and PostgreSQL Conformance.
- Post-merge push-run inspection returned Project Activity Ledger run `50914401846` as QUEUED; no post-merge acceptance result is claimed from that run.

### Delivered behavior

- Adds `TIAIncidentProjectionRecoveryWorker`, which reads existing OPEN standard reconciliation cases for one exact Group/Company/Business scope and replays the existing Foundation-authenticated incident projector.
- Resolves a fresh execution context for every case, delegates authentication and exact incident/read/notification permissions to `FoundationTIAIncidentProjectionInvoker`, and relies on existing stable incident/notification source identity for idempotent replay.
- Failed cases remain OPEN and are eligible for the next scan; the worker does not create a second queue or mutable processed marker. Cancellation propagates. Usage-overrun cases are skipped and retain their separate approval/projection path.
- This is a worker component only. It adds no scheduler, live context resolver, scope enumerator, runtime composition, persistence migration, deployment or activation.

### Runtime lifecycle source audit and next dependency

- The repository already has a portable lifecycle in `src/tia/agents/worker_runner.py`: configured factory, bounded `worker.run_once` batches, polling interval, SIGTERM/SIGINT stop handling and managed-runtime cleanup. `TIAAgentTaskWorker` explicitly leaves scheduling/process lifecycle to its caller. **Do not create a second scheduler or daemon**; the recovery pass should ultimately share this existing lifecycle.
- No concrete non-test `AI_GROUP_TIA_WORKER_FACTORY`, trusted incident-projection context resolver, or Foundation-authorized Business-scope enumerator was found in the inspected source. The PostgreSQL runtime composition remains model-only / NON_ACTIVATABLE and does not compose the incident projector or recovery worker.
- A concrete resolver cannot safely be inferred from the current case shape for policy-bound tasks: `ReconciliationCase` stores task ID and executor role but not the exact worker/attempt provenance; `FoundationTIAIncidentProjectionInvoker` requires a verified exact worker identity for policy-bound tasks. The provider adapter creates cases from the execution context but currently does not persist that worker/attempt identity. Do not synthesize it from a role or a mutable task's latest attempt without proving exact binding to the ambiguous invocation.
- The recovery worker requires one exact scope per scan. The current Foundation workload-authorization port checks permissions for a supplied scope but does not enumerate the exact Business scopes authorized for a recovery principal. Do not enumerate every tenant from the reconciliation database and treat that as authorization.
- PostgreSQL reconciliation `list_open(scope=...)` returns both standard reconciliation and usage-overrun cases; the worker correctly skips non-standard cases. Preserve this distinction.

### Approved-under-delegation disposition and next implementation package

1. Reuse the existing portable worker loop and its shutdown/cleanup contract; no parallel scheduler, queue or daemon.
2. Before composition, bind each standard reconciliation case immutably to its originating execution identity: exact role plus the exact policy-bound worker and attempt when applicable. Update SQLite reference and PostgreSQL persistence consistently, with legacy/missing identity failing closed for policy-bound replay.
3. Add an injected, trusted scope provider that yields only exact active Business scopes authorized for this recovery workload; do not infer authority from database visibility.
4. Implement the context resolver from the immutable case/task binding, verify exact task/role/scope and worker identity, and reauthenticate immediately through Foundation for each replay.
5. Compose the recovery pass into the existing worker lifecycle after the normal bounded task batch; test crash/restart, cancellation, repeated scans, wrong-scope denial, missing identity, and notification-failure replay. Keep PostgreSQL incident/inbox durability and cross-store outbox as separate acceptance gates.

No source activation, live external HTTP, paid provider, credential change, deployment or production release occurred. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 70. PRs #1915–#1916 merged — execution provenance for recovery — 22 December 2026

- PR #1915 refreshed this handover and the canonical Owner Execution Checkpoint; squash merge `1f2701027b4a4cc7e9d609dd975b33f95c331f54`. Its three exact-head checks (Enterprise Batch Acceptance and two append-event runs) succeeded.
- PR #1916 merged by squash as `d16346843c091f88c8444c659d2e7cb77a121b79` (exact PR head `39de47dafe968ac1ff12f00aea3b07db48a7d582`). All eight checks succeeded: TIA Agent Runtime, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 Census, TIA Governed Provider Integration, DB2-L Census, Project Activity Ledger and TIA PostgreSQL Persistence Conformance.
- PR #1916 adds nullable immutable `executor_worker_id` and `executor_attempt_id` to standard reconciliation cases, PostgreSQL migration `0019_add_reconciliation_execution_identity.sql`, backward-compatible SQLite column upgrade and pair-validation triggers. Provider adapter records the exact originating context identity when verified; if unavailable, it still retains the durable UNKNOWN case with NULL identity so recovery fails closed rather than losing the case.
- `FoundationTIAIncidentProjectionInvoker` now requires policy-bound case worker/attempt to equal the verified execution context. New `TIAReconciliationCaseExecutionContextResolver` rebuilds the exact task/role/scope and only restores policy-bound identity from the case's immutable worker/attempt pair; Foundation authentication and the fixed permission checks still occur for each projection.
- Legacy standard cases remain NULL-bound. Policy-bound recovery rejects them; no backfill or inferred identity was attempted. Usage-overrun cases remain on their separate path.
- PR #1914 remains the merged recovery component (`e8d3cbf8607b215255f879c6a598d8ce149e1be1`): it scans OPEN cases for one exact Business scope and retries idempotently. It still has no concrete authorized scope enumerator or periodic runtime composition.
- Post-merge push evidence for PR #1916: Project Activity Ledger run `50915802381` SUCCESS and W1 D05 Census run `50915802490` SUCCESS. No separate post-merge Enterprise Acceptance result is claimed.

### Next implementation order

1. Inspect Foundation workforce/authorization contracts for an authoritative, exact Business-scope enumeration capability bound to the recovery workload identity. If absent, define the narrowest Foundation-owned contract and preserve the W1/Architecture-Security gates; never infer authorization from tenant rows visible in PostgreSQL.
2. Implement a scope provider that returns only exact authorized Group/Company/Business scopes; test cross-tenant denial, empty assignments, revocation and changed assignment state.
3. Compose the existing recovery worker into the already implemented portable `worker_runner` polling lifecycle after bounded task batches. Do not add a second scheduler, daemon or queue.
4. Add restart/cancellation/repeated-scan tests with Foundation reauthentication per case. Keep PostgreSQL incident/inbox authoritative persistence and cross-store outbox as a separate end-to-end acceptance gate.

Main HEAD verified at `d16346843c091f88c8444c659d2e7cb77a121b79`. No live source activation, external HTTP, paid provider usage, credential change, deployment or production release occurred. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 71. PRs #1918–#1919 merged — recovery loop and PostgreSQL incident/inbox stores — 22 December 2026

### PR #1918 — exact scope enumeration and worker-loop recovery

- Merge commit: `8f5c999442133d1713bca9a017be5f66d8bdcc48`; exact tested head: `0a8c9834b29346bd75138643ed7850735dd05c31`.
- All eight exact-head checks succeeded: TIA Agent Runtime, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 Census, TIA Governed Provider Integration, DB2-L Census, Project Activity Ledger and TIA PostgreSQL Persistence Conformance.
- Foundation workforce adapters now expose `list_active_business_scopes(employee_id, role_id)`, returning only exact Group/Company/Business scopes with one active assignment for that worker and role. The TIA scope provider requires one active virtual-agent identity and revalidates the assignment immediately before each scope scan.
- `TIAIncidentProjectionRecoveryRunner` invokes the existing recovery worker for each currently authorized scope. `TIAAgentTaskWorker` invokes it after each bounded task batch, including empty batches; the existing portable worker loop logs scope/examined/projected/failed/skipped metrics. No parallel scheduler, daemon or queue was introduced.
- The SQLite/reference runtime can accept an injected recovery runner. The PostgreSQL runtime factory is not yet wired to it. The scope provider is a read boundary only; every case still passes through the existing context resolver and Foundation invoker for fresh originating-worker authentication and fixed incident/notification permissions.
- Post-merge runs: Project Activity Ledger `50917625951` SUCCESS; W1 D05 Census `50917626012` SUCCESS; TIA Portable Runtime `50917625965` SUCCESS; additional Project Activity Ledger `50918133902` SUCCESS.

### PR #1919 — PostgreSQL incident and notification persistence

- Merge commit: `861fb48d7fbc3c0afe6fc8cde6ea04997223c3fb`; exact tested head: `be857df90fbc248da9f9af646c5d7b6f154a8e07`.
- All five exact-head checks succeeded: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, Project Activity Ledger, DB2-L AST Census and W1 D05 AST Audit Producer Census. Post-merge Project Activity Ledger run `50919883261` and W1 D05 Census run `50919883405` also succeeded.
- Added `PostgreSQLIncidentRegistry` for active-fingerprint deduplication, exact Business reads, lifecycle transitions and incident event history; added `PostgreSQLInternalNotificationInbox` for stable source/recipient identity, exact Business reads, versioned transitions and idempotent actions.
- Added `db/migrations/platform/0002_create_incident_notification_stores.sql`. `IncidentApplicationService` now consumes the `IncidentRegistryPort`; `InternalNotificationService` consumes the inbox repository contract. SQLite remains the reference adapter.
- Disposable-PostgreSQL tests cover active-fingerprint replay, event history, exact Business scope, notification source replay, idempotent actions and recovery after incident creation succeeds but the notification transaction fails. The durable TIA reconciliation case remains the retry source; no second queue/outbox or mutable processed marker was introduced.
- The PostgreSQL adapters are not yet composed into `build_postgres_tia_agent_runtime`. No production activation or cutover is claimed.

### Next execution order

1. Add an explicit PostgreSQL TIA incident-projection composition path that constructs the PostgreSQL reconciliation case store, incident registry, notification inbox, context resolver, Foundation invoker, scope provider and recovery runner on the exact caller-owned connection; inject the runner into the existing worker loop without activating the runtime.
2. Require explicit configuration for recovery worker role, recipient role/queue mapping, incident severity, context verifier and scoped authorizer. Do not silently choose a human queue or production role assignment.
3. Prove PostgreSQL crash/restart, partial incident→notification failure, repeated scans, cancellation, revoked worker/assignment and per-case Foundation reauthentication. Keep the TIA case as the only durable retry source.
4. Keep cross-store delivery acknowledgement/outbox, W1/DB2-L gates and production activation as separate acceptance decisions. Do not enable live sources or external HTTP.

Latest verified code baseline: `861fb48d7fbc3c0afe6fc8cde6ea04997223c3fb`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 69. PR #1921 merged — PostgreSQL recovery composition — 22 December 2026

- PR #1921 merged by squash as `fc5ce267bbba62e244e9a6f7e6c5809e6a21d071`; exact PR head `a55e7834cd6c4d219e7521a1e051071098f21cb2`; verified `main` HEAD matches and PR is closed/merged.
- All six exact-head required checks succeeded: TIA Agent Runtime Tests (`50942381622`), W1 D05 AST Audit Producer Census (`50942381542`), TIA DB2-L AST Census (`50942381565`), Project Activity Ledger (`50942381524`), TIA PostgreSQL Persistence Conformance (`50942381532`), Final Enterprise Batch Acceptance Tests (`50942381676`). No post-merge push workflow runs were returned at verification time.
- Adds `PostgreSQLTIAIncidentProjectionComponents` and `build_postgres_tia_incident_projection_components` to compose the PostgreSQL reconciliation store, exact task context resolver, Foundation incident invoker, exact Business-scope provider and recovery runner. `build_postgres_tia_agent_runtime` optionally accepts these components and injects the runner into `TIAAgentTaskWorker`.
- Composition requires exact object identity for the shared caller-owned PostgreSQL connection and runtime dependencies; incident and notification services must share the same Foundation trusted-context verifier and scoped authorizer; severity and recipient queue must be explicit; the queue membership verifier must use the exact Foundation workforce port. The runtime activation status remains `NON_ACTIVATABLE`.
- `worker_runner.py` was source-checked: it passes the exact configured `worker_id` on every bounded `run_once`; recovery-enabled `TIAAgentTaskWorker` rejects a missing worker identity. Recovery runs after each bounded task batch, including empty batches, within the existing managed loop; no second scheduler, daemon or queue was added.
- Important limits: PR #1921 tests composition and fail-closed wiring, not a live composed runtime execution or process-kill/restart of the full PostgreSQL incident→notification recovery journey. No live credentials, severity/recipient configuration, production staffing, external delivery, source activation, external HTTP, deployment or production release was configured or performed.
- Next engineering package: add executable integration tests using disposable PostgreSQL and real service adapters that run the recovery runner through the composed worker, inject incident-success/notification-failure and process restart, prove same reconciliation case/source identity and no provider re-execution, and verify revoked assignment plus per-case Foundation reauthentication. Keep queue/severity explicit and preserve `NON_ACTIVATABLE`; production gates remain separate.


## 72. PR #1923 merged — PostgreSQL incident projection restart recovery — 22 December 2026

- PR #1923 (`test(tia): cover PostgreSQL incident projection restart recovery`) merged by squash as `0dea02672ceb22bfeadee350ddb0f34d62e2d6d8`; exact PR head `a2b5696f16d1f0fc258ec360b7599547d710721f`. PR is CLOSED / MERGED.
- All four exact-head workflows succeeded: TIA DB2-L AST Census (`50944719719`), TIA PostgreSQL Persistence Conformance (`50944719856`), Final Enterprise Batch Acceptance Tests (`50944719658`), and Project Activity Ledger (`50944719654`).
- Adds a disposable-PostgreSQL restart-recovery test to `tests/test_tia_postgres_reconciliation.py`: create an OPEN reconciliation case; commit the incident while simulating loss of PostgreSQL COMMIT acknowledgement before notification persistence; recreate persistence adapters and recovery worker; retry using stable source identity; verify one incident and one notification, preserve the original provider invocation as `outcome_unknown`, and prove repeated OPEN-case projection remains idempotent.
- The test deliberately injects a controlled invoker to isolate PostgreSQL persistence/replay semantics. Foundation authentication is not claimed by this test and remains separately covered by Foundation invoker tests. OPEN cases are intentionally replayed on each scan; no processed marker is introduced.
- No live provider execution, external delivery, production runtime activation, deployment, credential change or source activation occurred.

### Next implementation package

1. Add a separate Foundation authorization recovery test: enumerate an exact authorized Business scope, revoke/change the worker assignment before per-case processing, then prove the fresh context/credential and Foundation authorization path rejects projection; the case remains OPEN and no incident/notification is created.
2. Keep persistence restart/replay proof and Foundation authorization/revocation proof as distinct tests with explicit claims.
3. Continue the full composed PostgreSQL runtime acceptance only after the focused authorization/revocation test; preserve explicit severity/recipient configuration and `NON_ACTIVATABLE` status.

W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 73. PR #1925 merged — Foundation assignment revocation during recovery — 22 December 2026

- PR #1925 (`test(tia): reject recovery after Foundation assignment revocation`) merged by squash as `3f1233d20267d8c1b3368e90b2cf999f666d24e6`; exact tested head `7674ee553651e77f2e87850ad3324acae3d3d7d7`.
- All four exact-head checks succeeded: TIA DB2-L AST Census (`50945222833`), TIA Agent Runtime Tests (`50945222839`), Project Activity Ledger (`50945222855`), Final Enterprise Batch Acceptance Tests (`50945222976`).
- Adds an integrated controlled test using the Foundation-backed Business-scope provider, recovery runner, recovery worker and Foundation incident-projection invoker. After recovery-scope enumeration/revalidation, the controlled workforce port revokes the originating executor's scoped authorization before per-case projection. Fresh context resolution occurs; the Foundation authorization test double denies the exact-scope permission check; the temporary session is revoked; the case remains OPEN; and the projector is not called (no incident or notification is created).
- This is an authorization-contract/revocation integration test with controlled Foundation/workforce test doubles. It does not connect to a live Foundation database, credentials or production assignments. It does not activate runtime or external delivery.
- PR #1924 handover/checkpoint refresh merged as `6c7e039c1bfde2a2b825dc50a1094c452e42a3bb`; its Project Activity Ledger and Final Enterprise Batch Acceptance checks succeeded.

### Next implementation package

1. Expand the same revocation proof to the disposable-PostgreSQL composed runtime: persist a standard OPEN case with immutable originating identity, enumerate the recovery worker's authorized scope, revoke the originating executor's Foundation assignment before per-case authorization, and verify no incident/notification write while the case remains OPEN.
2. Keep authorization revocation and PostgreSQL restart replay as distinct failure modes and assert both against the same stable reconciliation/source identity.
3. After those proofs, reassess remaining runtime integration and cross-store audit/outbox gaps. Do not infer production acceptance from synthetic authorization tests or PostgreSQL conformance alone.

Latest verified merged code baseline: `3f1233d20267d8c1b3368e90b2cf999f666d24e6`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 74. PR #1927 merged — PostgreSQL case retention after Foundation revocation — 22 December 2026

- PR #1927 (`test(tia): preserve PostgreSQL reconciliation on Foundation revocation`) merged by squash as `029165e63c03dd54cf8d81c3f59f3d6530a5f982`; exact tested head `aa25ecbf31ea8f826dfdd7c494cf78b1120a7af1`.
- All four exact-head workflows succeeded: TIA PostgreSQL Persistence Conformance (`50945578685`), TIA DB2-L AST Census (`50945578719`), Final Enterprise Batch Acceptance Tests (`50945578704`), Project Activity Ledger (`50945578769`).
- Disposable-PostgreSQL test exercises the real PostgreSQL reconciliation store, Incident Registry, Notification Inbox, Foundation-backed scope provider, recovery runner/worker and Foundation incident-projection invoker. The controlled workforce port revokes the originating executor assignment after recovery-scope enumeration and before case projection. The controlled Foundation authorization port rejects the exact-scope permission check and revokes its temporary session.
- Assertions prove the durable reconciliation case remains OPEN, incident registry and notification inbox remain empty, projector is never invoked, and the original provider invocation remains `outcome_unknown` (no provider re-execution).
- Foundation/workforce are controlled test doubles, not live Foundation DB/credentials/assignments. PostgreSQL persistence is real and disposable; this is not live runtime activation or production acceptance.

### Next implementation package

1. Complete D04/D05 acceptance of the candidate immutable-envelope fields and the remaining worker/principal/employee/role and exact-scope provenance proof gaps.
2. Use `D02_EC08_FOUNDATION_AUDIT_EVENTS_COMPATIBILITY_MIGRATION_DESIGN_2026-12-22.md` for the Foundation schema path: preserve the existing `audit_events` table, add typed columns under a new migration-component identity, retain the old v1 history/checksum unchanged, and avoid a parallel Foundation event table.
3. Complete the legacy reader/writer/export inventory and prove that the typed row's legacy projection (especially `reason`) is compatible before schema work.
4. After D04/D05 and Foundation/Architecture-Security acceptance, implement the source intent/outbox, the shared PostgreSQL `FoundationAuditAppendPort` adapter and ToolBroker sink migration with exact-head PostgreSQL append/commit-ambiguity/restart tests.
5. Keep accepted Owner-only interim operations and cached READ_ONLY Option A as policy inputs; do not change runtime behavior until the typed contract is accepted.

Latest verified code baseline remains PR #1932 merge `560e4418d048f5dcf3562367fa5656821fda60a8`; latest documentation design baseline is PR #1938 merge `23fd6e7083eb14cd569cf986f12814470186f886`. W0 ACTIVE / NOT CLOSED; W1 OPEN / BLOCKING W2; DB2-L #1358 and TIA Production #455 OPEN / GATED; Full PostgreSQL Agent Runtime NON-ACTIVATABLE.


## 75. PR #1936 and EC-08 source-transition identity design — 22 December 2026

- PR #1936 merged by squash as `0b2e90a71d54c922a25e4cac00920d1cb29bcc75`; Owner accepted the temporary Owner-only fail-closed operating model and cached READ_ONLY replay Option A.
- This is an interim Owner operating disposition, not independent D01 acceptance, Foundation acceptance or Architecture/Security acceptance. No runtime behavior changed.
- Current source review confirms the invocation key `(task_id, tool_ref, idempotency_key)` identifies a logical tool operation, not every semantic transition or each cached replay observation. `attempt_id` is conditional; correlation ID is not event identity; the current sink's UUID-per-call is not retry-stable.
- Added `D02_EC08_TIA_SOURCE_TRANSITION_IDENTITY_DESIGN_2026-12-22.md`: internal technical direction is a durable source-transition intent ID, namespaced as `tia.tool.invoke:v1:<intent_uuid>`, with exact canonical immutable envelope and occurrence time frozen before Foundation append. Each cached READ_ONLY replay observation gets a distinct durable intent; append retry/restart reuses the same intent and content.
- The source-side outbox is only a delivery-intent/recovery mechanism, not a second audit history or system of record. Foundation remains the single authoritative audit store; no parallel Foundation audit table is proposed.
- This is internal design direction only. D04 field projection/bounds/lifecycle, D05 actor/effect/scope/witness, Foundation same-store schema/API/read-back/completeness/UoW, and Architecture/Security acceptance remain open. No code/schema/runtime changes or production authorization.
- Next: finalize the immutable envelope and same-store migration contract, then implement the single integrated adapter/sink package only after the required acceptance gates.



## 76. EC-08 immutable envelope projection — 22 December 2026

- Added `D02_EC08_TIA_IMMUTABLE_ENVELOPE_PROJECTION_2026-12-22.md` as a source-grounded candidate mapping for the existing `FoundationAuditEnvelopeV1`.
- Candidate projection preserves task ID once as `resource_id`, exact opaque source scope as `scope_ref`, the eight selected source outcomes, source occurrence time frozen with the durable intent, and correlation as correlation only.
- Candidate provenance retains canonical `tool_id`, exact contract-qualified `tool_ref` where required for the invocation-ledger join, `idempotency_key` as an operation reference, governed `attempt_id`, and only verified `approval_ref`. It recommends omitting duplicate `payload_digest` by default because the invocation ledger/verified approval record already binds it; reintroduce only on a proven independent need and D04 acceptance.
- D05 remains conditional: PR #1940 now carries a typed Foundation-authenticated principal/employee/worker/role/scope snapshot in policy-bound `AgentExecutionContext`; it is not yet persisted by the audit sink and still needs D04 field acceptance. Role-only actor remains UNKNOWN / NOT_PROVABLE. Exact scope ancestry beyond the trusted task Scope remains UNKNOWN / NOT_PROVABLE absent a historical proof.
- PR #1942 implements the typed PostgreSQL append port on the same authoritative `audit_events` table through a new migration component; the old v1 history/checksum is preserved. This code is exact-head tested but not applied to a production DB and is not wired to TIA ToolBroker yet.
- PR #1940 implements the policy-bound actor provenance snapshot. PR #1942 implements the Foundation PostgreSQL typed append port. Exact-head PostgreSQL Conformance passed 675 tests; TIA Runtime, W1 D05 AST Census, DB2-L AST Census, Project Activity Ledger and Final Enterprise Batch Acceptance also passed. The ToolBroker sink/source outbox remain unwired. Next: connect the source-side durable intent/outbox to this shared port, preserving D04 minimization and D05 UNKNOWN boundaries.



## 77. Foundation audit_events typed compatibility migration analysis — 22 December 2026

- Added `D02_EC08_FOUNDATION_AUDIT_EVENTS_COMPATIBILITY_MIGRATION_DESIGN_2026-12-22.md` after inspecting the actual PostgreSQL migration runner and Foundation audit migration.
- Critical constraint: existing `group_foundation.audit_events` v1 verifies exactly ten columns; the migration runner re-verifies applied migrations on every later `apply()` and `verify()`, and applied checksums are immutable. Adding columns under that old component would make later verification fail; editing v1 would cause a checksum mismatch.
- Preferred direction: preserve the same `audit_events` table and legacy columns, but introduce a new migration-component identity for the expanded typed schema. Update the Foundation store to use that component; retain the old migration history untouched. No parallel Foundation audit table.
- Candidate typed columns: nullable `source_system`, `source_event_id`, `schema_version`, and full canonical `immutable_content BYTEA`, with all-or-none typed-field constraint and unique source identity pair. Legacy rows remain unchanged/unbackfilled.
- Keep the legacy global `event_id` as a stable compatibility key derived from the namespaced identity pair; the source pair and full canonical bytes remain authoritative. Exact lookup stays primary-only and full-content.
- This is a technical design only. Legacy reader/export compatibility (especially `reason`), D04/D05 fields, Foundation/Architecture-Security schema/UoW/restore acceptance and all production gates remain open. No code/schema changes.



## 78. PR #1940 — Foundation-authenticated actor provenance snapshot — 22 December 2026

- PR #1940 merged as `38c82f7f1cc97bf63873e6a90ab5c7510891eb1d`.
- Added immutable `AgentActorProvenance` and `AgentAuthorizationResult` to the TIA execution boundary.
- The concrete `FoundationAgentCapabilityAuthorizer.authorize_for_worker_with_provenance` captures the authenticated `TrustedPrincipal.principal_id` and `employee_id`, the exact claimed `worker_id`, role ID, exact task Scope and Foundation authentication timestamp. `principal_type="virtual_agent"` is grounded in Foundation's `authenticate_virtual_agent` method, which checks the active registry identity type before returning.
- `AgentExecutionService` validates exact worker/employee equality, role and scope before passing the typed snapshot to the executor. The temporary Foundation session is revoked before the authorization result returns.
- Existing custom authorizers retain the compatibility fallback and do not fabricate provenance. Role-only execution retains `actor_provenance=None` and remains UNKNOWN / NOT_PROVABLE.
- Exact-head checks: TIA Agent Runtime Tests SUCCESS (287 tests); Final Enterprise Batch Acceptance SUCCESS (including one-shot D01-D09); W1 D05 AST Census SUCCESS; TIA DB2-L AST Census SUCCESS; Project Activity Ledger SUCCESS.
- This does not yet change ToolBroker audit projection or persist the actor snapshot into Foundation's typed envelope. D04 reference grammar and D05 cross-domain acceptance remain open. No production activation.



## 79. PR #1942 — PostgreSQL Foundation typed audit append port — 22 December 2026

- PR #1942 merged as `76d015021540a5a7f82fe676cc0202c9cdda6cc8`.
- `PostgreSQLFoundationAuditStore` now implements the generic typed append/read/resolve port on the existing `audit_events` table.
- New component identity: `group_foundation.audit_events.typed_contract`. It expands the same table with nullable `source_system`, `source_event_id`, `schema_version` and `immutable_content BYTEA`, preserving old ten-column v1 history/checksum. No parallel event table.
- Typed source pair has a partial unique index; all typed columns are all-or-none. The legacy global `event_id` is a domain-separated, length-framed SHA-256 compatibility key. Full canonical UTF-8 bytes are stored and compared.
- Exact primary reads acquire a transaction-scoped advisory lock for the identity before claiming complete absence, preventing an in-flight adapter writer from being mistaken for absence. Standalone commit acknowledgement loss, caller-owned STAGED/resolve, rollback, restart resolution and replica UNKNOWN behavior are covered.
- Legacy append/read methods remain compatible; typed legacy projection uses empty `reason`. No raw payload or free-form metadata is added.
- Exact-head checks: TIA PostgreSQL Persistence Conformance SUCCESS — **675 passed**; TIA Agent Runtime Tests SUCCESS; Final Enterprise Batch Acceptance SUCCESS including D01-D09; W1 D05 AST Census SUCCESS; TIA DB2-L AST Census SUCCESS; Project Activity Ledger SUCCESS.
- No production database migration was applied. The port is not yet wired to TIA ToolBroker/source outbox; no external delivery, witness activation, deployment or production release. D04/D05 final acceptance, legacy export census, trigger/privilege policy, restore/failover and independent assurance remain open.



## 80. PR #1948 — atomic PostgreSQL ToolBroker source-intent ledger integration — 22 December 2026

- PR #1948 merged by squash as `0c521f89df8dcde00bdaa8f0f4e9b56fe655deee`.
- The PostgreSQL invocation ledger now injects the TIA typed source outbox only when both use the exact same connection object. Typed intent persistence shares the transaction with `started` claim, cached READ_ONLY replay observation, completed, trusted pre-provider non-execution and UNKNOWN state transitions.
- Repeated UNKNOWN acceptance and COMMIT-ack-loss recovery require exact source-intent proof. The SQLite reference ledger explicitly rejects typed intents.
- Exact-head CI: PostgreSQL Conformance **695 passed**; TIA Runtime, Governed Tool Broker, Governed Provider Integration, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger succeeded.
- This proves source invocation-state + outbox atomicity for the covered ledger transitions. It does **not** prove ToolBroker is wired to create typed envelopes, Foundation relay delivery, independent witness durability or EC-08 cross-domain acceptance. The legacy ToolBroker sink remains active in code; no production runtime activation.
- New Owner decision brief: `docs/implementation/D04_EC08_TIA_TYPED_ENVELOPE_PROVENANCE_OWNER_DECISION_2026-12-22.md`. Recommendation: Option A bounded provenance (`tool_id`, exact `tool_ref`, `idempotency_key`, conditional governed `attempt_id`, verified `approval_ref`, and separately authenticated principal/employee/role refs); omit payload digest by default. Option B is an empty provenance tuple with materially weaker reconciliation.
- Next: obtain Owner's A/B selection; then implement the approved strict provenance grammar and ToolBroker typed intent factory. Enforce Foundation `COMMITTED` receipt for `started` before adapter entry; keep terminal/replay append failures separate and non-replayable. Then test crash/restart and relay recovery. Runtime remains `NON_ACTIVATABLE`.




## 81. Owner Option A accepted; typed ToolBroker intent factory and relay-before-effect path — 22 December 2026

- Owner explicitly accepted Option A bounded provenance. The accepted v1 grammar is implemented in `src/tia/agents/tool_audit_intents.py`: fixed ordered prefixes, no duplicates, ASCII opaque values <=128 bytes, at most eight refs and 1,024 aggregate bytes. The exact contract-qualified `tool_ref` retains its literal separators. `payload_digest` and raw/free-form payload/error content are excluded.
- PR #1950 merged as `e943e96c6f24de1ef8b014ee35f239ef66ef18d0`. It adds the typed intent factory and tests for minimized role/worker actor provenance, policy attempt, replay identity, exact scope reference and grammar.
- PR #1951 merged as `5483bf696bd6b7829ac6690b96cece69bfde46b0`. ToolBroker now optionally accepts a typed Foundation relay only when it shares the exact outbox instance owned by the PostgreSQL invocation ledger.
- In typed mode, the claim transaction atomically persists either `started` or a distinct cached READ_ONLY `idempotent_replay` intent. ToolBroker requires a durable Foundation `COMMITTED` receipt for `started` before adapter entry and for replay before returning the cached result. Terminal `completed`, `not_executed_before_provider`, `not_executed_stale_lease`, and `outcome_unknown` intents are paired atomically with the matching invocation-state transition before relay. A relay hold does not authorize effect replay.
- Exact-head checks for PR #1951 succeeded: TIA Governed Tool Broker, PostgreSQL Persistence Conformance, TIA Agent Runtime, Governed Provider Integration, TIA Reconciliation, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- **Not yet composed into a production/runtime builder:** typed relay is an explicit optional ToolBroker dependency. The existing runtime builder does not instantiate a Foundation typed append port or inject the relay; existing callers continue using the legacy sink unless they explicitly compose the typed path. No live Foundation endpoint was used by tests.
- This proves the optional code path and its ordering contracts, not live Foundation primary read-back/complete-absence, independent witness durability, cross-domain EC-08 acceptance or production operation. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.
- Next engineering increment: create a safe caller-owned PostgreSQL ToolBroker composition factory requiring the exact shared connection/outbox and an injected Foundation append port; add a PostgreSQL integration journey that exercises claim → Foundation COMMITTED → adapter → atomic terminal transition → relay, plus append UNKNOWN/conflict/ack-loss recovery. Keep runtime activation gated.



## 82. Explicit PostgreSQL typed ToolBroker composition factory — 22 December 2026

- PR #1953 merged as `0818b1ad6437b563c78f1cc906a1fae71fef7823`.
- Added `build_postgres_tia_tool_broker` and `PostgreSQLTIAToolBrokerComponents` in `src/tia/agents/postgres_tool_broker.py`.
- The factory composes PostgreSQL invocation ledger, typed source outbox, Foundation typed append relay and ToolBroker over one exact caller-owned connection and one exact outbox object. It requires an explicitly injected Foundation append port and the legacy payload-free sink for pre-claim denial paths.
- Construction does not run migrations, open transactions, call Foundation, invoke providers or activate runtime. Caller owns connection/schema/lifecycle.
- Tests cover exact shared component identities and no side effects during composition. PR #1953 exact-head TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger workflows passed.
- This factory is not injected by `build_postgres_tia_agent_runtime`; it is an explicit composition primitive only. No production path was activated.
- Next: add an actual PostgreSQL end-to-end ToolBroker integration journey with a fake typed Foundation append port (no external delivery), including append COMMITTED-before-adapter, append UNKNOWN/CONFLICT holds, terminal state/outbox atomicity, replay and process reconstruction. Then separately prove Foundation read-back/complete absence and independent witness durability. Runtime remains `NON_ACTIVATABLE`.



## 83. Exact Foundation read-back recovery and full PostgreSQL ToolBroker journey — 22 December 2026

- PR #1955 merged as `20f084d64375b3814098d2b925f80b78eaf7847d`.
- The typed Foundation port is now required to expose both `append` and authoritative `read_exact`.
- Relay performs exact primary lookup before every append. `FOUND_MATCH` with byte-for-byte canonical immutable content marks the same source outbox identity DELIVERED without another append. `FOUND_CONFLICT` quarantines the source row. `UNKNOWN`/lookup failure leaves it PENDING and blocks ToolBroker adapter entry.
- If append raises after possible commit, or returns UNKNOWN/STAGED, relay performs exact read-back. Exact match acknowledges the original event; incomplete lookup remains PENDING; complete absence permits a later same-identity append attempt. No replacement event ID or transition key is minted.
- Added disposable PostgreSQL integration tests covering append-then-ack-loss → exact match recovery, delayed exact-match recovery, conflicting identity quarantine, complete PostgreSQL ToolBroker → typed audit → Discovery Candidate destination success, and UNKNOWN read-back preventing destination adapter entry.
- Exact-head CI succeeded: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger.
- Foundation integration in these tests is a deterministic typed test port; no live Foundation endpoint was invoked. This proves source PostgreSQL transaction/outbox integration and relay state handling against the contract, not real Foundation primary read-back/complete-absence consistency, independent witness durability, failure-domain/restore guarantees or production runtime composition.
- Current unresolved lookup remains PENDING; the returned bounded hold code is not yet persisted as a separate pending-state field. Explicit conflict/rejection remains terminal quarantine.
- Runtime builder remains unchanged and full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 84. Real PostgreSQL Foundation store end-to-end verification — 22 December 2026

- PR #1958 merged as `57a70944804e02af7205fd2d916d95f1c24acfc8`.
- Added a disposable PostgreSQL integration journey that composes the actual `PostgreSQLFoundationAuditStore` typed append/read-back implementation in a separate isolated Foundation schema with the TIA PostgreSQL ToolBroker composition factory.
- One real PostgreSQL test journey now proves both start and completed source intents are delivered to the actual Foundation PostgreSQL audit store and independently read back as exact matches, while the Discovery Candidate destination and ToolBroker invocation complete.
- Exact-head CI passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger.
- This is actual PostgreSQL Foundation storage integration, but still a same-environment test with isolated schemas—not independent failure-domain durability, a production Foundation service, backup/restore/failover proof, or witness durability.



## 85. D05 actor/effect policy reference and witness-required fail-closed gate — 22 December 2026

- PR #1959 merged as `b17c94224add2ad1ebcb7b1edfaf4859ffaedae2`.
- TIA typed audit intent now derives `policy_class_ref` from the registered ToolSpec effect and exact authenticated worker provenance; no caller payload can set it.
- Exact allowlist:
  - `D05-W1-FND061-001/FOUNDATION_ONLY/READ_ONLY`
  - `D05-W1-FND061-001/WITNESS_REQUIRED/INTERNAL_WRITE`
  - `D05-W1-FND061-001/WITNESS_REQUIRED/EXTERNAL_SIDE_EFFECT`
  - `D05-W1-FND061-001/UNKNOWN_NOT_PROVABLE/ROLE_ONLY`
- Role-only attribution remains supported by the runtime and is explicitly marked UNKNOWN / NOT_PROVABLE; it is not accepted for EC-08 attributable-actor closure.
- For WITNESS_REQUIRED policy-bound effects, Foundation COMMITTED/read-back alone no longer acknowledges the TIA source outbox. The exact event remains PENDING and ToolBroker blocks adapter entry. Repeated relay scans exact-read the same event and do not append a replacement or enter the adapter.
- READ_ONLY continues through Foundation-only append/read-back. Real PostgreSQL Foundation integration tests verify exact worker actor provenance and the Foundation-only policy reference.
- Exact-head CI passed: TIA PostgreSQL Persistence Conformance, TIA Agent Runtime, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- No independent durable witness adapter is selected or implemented. WITNESS_REQUIRED internal/external effects remain gated; this is deliberate, not a production-readiness claim. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 86. Owner decision prepared for TIA-specific independent witness bridge — 22 December 2026

- PR #1959 merged as `b17c94224add2ad1ebcb7b1edfaf4859ffaedae2`: finite D05 effect reference and fail-closed WITNESS_REQUIRED gate.
- Current typed behavior: READ_ONLY may proceed after Foundation exact append/read-back; policy-bound INTERNAL_WRITE / EXTERNAL_SIDE_EFFECT remain PENDING and block adapter entry; role-only remains UNKNOWN / NOT_PROVABLE for actor-closure purposes.
- Source review confirms the existing `AuditAppendWitnessStore` is a Group Tool EC-10 port, its coordinator hardcodes Group Tool event/SQLite sink models, and its point-read receipt is not complete-history/cryptographic production proof.
- Added `docs/implementation/D02_EC08_TIA_INDEPENDENT_WITNESS_BRIDGE_OWNER_DECISION_2026-12-22.md` with three options. Technical recommendation: dedicated TIA witness port/envelope/coordinator (Option B), sharing lifecycle concepts but not Group Tool event types, stream or identities.
- No witness provider, trust root, credential, key custody, independent database, deployment or production service selected. WITNESS_REQUIRED remains blocked until Owner selects the architecture direction and separately resolves production witness trust/failure-domain requirements.
\n\n
## 87. Owner accepted Option B; TIA EC-08 witness contract v1 implemented — 22 December 2026

- Owner accepted Option B: TIA-owned independent witness port, records, envelope binding and coordinator; EC-10 Group Tool witness types, stream, identities and stores remain separate.
- PR #1962 opened: `feat(tia): implement TIA-owned EC-08 independent witness contract`.
- Added `src/tia/agents/audit_witness.py`: TIA-specific typed intent/receipt/store protocol, domain-separated length-framed SHA-256 chain binding, compare-and-set PREPARED intent, exact Foundation append/read-back, COMMITTED receipt and same-identity recovery.
- Integrated optional caller-supplied witness store into `build_postgres_tia_tool_broker` and the typed relay. WITNESS_REQUIRED source outbox is DELIVERED only after exact COMMITTED TIA witness receipt; absent/unavailable provider keeps PENDING; typed conflict quarantines. No store is configured by default.
- Added `tests/test_tia_audit_witness.py` for ordering, lost prepare/append/finalize acknowledgements, same-identity replay, conflicts, unknown absence, committed-witness/Foundation discrepancy and chain sequencing. Added PostgreSQL relay test for PREPARED → Foundation → COMMITTED → source ACK.
- Normative spec: `docs/implementation/TIA_EC08_INDEPENDENT_WITNESS_CONTRACT_V1_2026-12-22.md`. Decision brief updated to record Option B ACCEPTED.
- Reference in-memory store is test-only. No production durable/independent adapter, cryptographic receipt verification, authenticated complete-history enumeration, trusted checkpoint, anti-rollback, restore/failover or provider has been selected/implemented. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.



## 88. TIA EC-08 independent witness contract v1 merged — 22 December 2026

- PR #1962 merged as `0aea4ba49c5543fab04640beedb57212798bffe3`.
- Owner accepted Option B. TIA owns `TIAAuditWitnessIntent`, `TIAAuditWitnessReceipt`, `TIAAuditWitnessStore`, v1 hash framing and `TIAAuditWitnessCoordinator`; Group Tool EC-10 witness types, stream, identities and stores remain separate.
- Required relay ordering is PREPARED TIA witness → exact Foundation append/read-back → COMMITTED TIA witness receipt → source outbox DELIVERED. Same-identity recovery covers lost prepare, Foundation append and finalize acknowledgements. If no witness store is supplied, WITNESS_REQUIRED is blocked before Foundation append and before adapter entry. Conflicts quarantine using migration 0021.
- Exact-head checks passed: TIA Agent Runtime (297 tests, including witness conformance), TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Normative contract: `docs/implementation/TIA_EC08_INDEPENDENT_WITNESS_CONTRACT_V1_2026-12-22.md`.
- Reference store is test-only. No durable independent witness provider, authenticated receipt/full-history proof, trusted checkpoint, anti-rollback, restore/failover or operational production evidence exists. No provider is configured by default. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no deployment or production release occurred.



## 89. Exact D05 witness coordinator policy enforcement merged — 22 December 2026

- PR #1964 merged as `86a7caf35c3b8643d1a62bc41b730da8ee6a90ac`.
- TIA witness coordinator independently enforces the exact two WITNESS_REQUIRED D05 policy references, fixed `tia.tool_broker` source and `tia.tool.invoke` action, the eight D02 outcomes and worker actor kind. Malformed policy references and role actors are rejected.
- Added positive EXTERNAL_SIDE_EFFECT and negative malformed-policy/role-actor tests, plus optional witness-store composition coverage in PostgreSQL ToolBroker builder tests.
- Exact-head TIA Agent Runtime passed 305 tests; Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.
- No production witness provider or trust boundary is selected. Default composition remains fail-closed; test-only in-memory store is not durable/independent. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 90. TIA EC-08 full-history integrity verifier merged — 22 December 2026

- PR #1966 merged as `6a6e8bd4e3c32ee6859327a38fc7d9068a86ea27`.
- Added `list_intents(stream_id)` to the TIA witness store contract and `TIAAuditWitnessHistoryVerifier`.
- Verifies canonical envelope JSON, exact D05 TIA source/action/policy/outcome/worker actor, stable source-event/intent identity, contiguous committed sequence/hash linkage, one optional PREPARED tail, and stream-head agreement.
- Tests: complete two-event chain passes; PREPARED tail is reported but not committed; missing record, envelope/hash mutation and rollback-shaped head mismatch fail closed.
- Exact-head checks passed: 310 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- Report explicitly returns `authenticated=false`, `completeness_attested=false`, `anti_rollback_protected=false`. The adapter supplies both enumeration and head, so malicious omission plus a self-consistent older head is not detectable. No production adapter or external trust anchor is configured. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 91. TIA signed EC-08 witness history proof verifier merged — 22 December 2026

- PR #1968 merged as `c1481c10b65bc09106d0f812e01256b5af57ef7d`: TIA-owned RFC 8785 JCS, SHA-256 domain-separated and Ed25519 proof primitives with TIA-specific domain labels. No Group Tool witness record/store/identity is imported.
- PR #1969 merged as `fc493b6265569b2bb635374658360a9085dceb4e`: TIA history manifest/page/entry/final receipt types and verifier.
- Verifier requires caller-supplied resolved trusted public key/key ID and exact trusted starting checkpoint; verifies signed manifest and final receipt, page count/order/IDs/cursors/digest root, scope/stream/epoch, contiguous event hash chain and terminal head.
- Exact-head PR #1969 validation: 329 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger passed.
- This is a provider-neutral reference verifier only. No root trust bootstrap/delegation, key custody, durable provider, independent trusted checkpoint store/CAS, anti-rollback or restore/failover proof exists. The result keeps anti-rollback false. Full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.


## 92. TIA EC-08 root trust and monotonic checkpoint reference merged — 22 December 2026

- PR #1971 merged as `8f7e86a9dbea6fc68a8dc888400b4e3d4d5336d0`. Adds TIA-only root-signed delegation/revocation/epoch-transition policy. Delegations bind exact scope/stream/epoch/purpose/sequence range; overlap is ambiguous; unknown compromise boundary revokes all sequences; epoch transitions require exact prior checkpoint and one-epoch increment.
- PR #1972 merged as `f69d40490944c913019e3a2da130166803bb04fc`. Adds TIA signed checkpoint attestation, checkpoint-store CAS port/coordinator and in-memory test adapter. Candidate binds verified history manifest, exact prior checkpoint and terminal sequence/hash; checkpoint key must be delegated for `tia-ec08-checkpoint-signing`; same-candidate retries and unknown CAS responses resolve by stable identity.
- Exact-head CI: 338 TIA Agent Runtime tests + enterprise acceptance for #1971; 347 TIA Agent Runtime tests + enterprise acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger for #1972.
- In-memory checkpoint store is not independent/durable. No root trust bootstrap, production key custody, durable revocation feed, external checkpoint CAS, restore/rollback evidence or epoch-transition persistence adapter exists. Same-epoch CAS only. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 93. Checkpoint coordinator now verifies signed history itself — PR #1974

- PR #1974 merged as `9f9eb1c6fdd6953edec60306a4baaab3cd030236`.
- The checkpoint coordinator now takes the signed manifest/pages and internally resolves/verifies the exact delegated history-signing key and full history proof against the expected checkpoint. A caller cannot substitute a hand-constructed `VerifiedTIAWitnessHistory` result.
- It then verifies the checkpoint candidate with a separate `tia-ec08-checkpoint-signing` delegation before CAS.
- Exact-head validation passed 347 TIA Agent Runtime tests, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger.
- No production key custody, independent checkpoint store, durable CAS or anti-rollback authority is implemented.


## 94. EC-08 checkpoint key identity and UNKNOWN read-back — PR #1976

- PR #1976 merged as `447ac590e96dcc29b3790ba987c50c430b0b0904`.
- Checkpoint `signing_key_id` is now compared to the ID derived from the exact delegated public key that verifies the signature.
- Exact read-back failure after CAS becomes typed `TIAWitnessCheckpointUnavailable`, preserving UNKNOWN semantics.
- Exact-head CI: 349 TIA Agent Runtime tests; TIA DB2-L AST Census; W1 D05 AST Census; Final Enterprise Batch Acceptance; Project Activity Ledger — all passed.
- Production checkpoint storage, independent anti-rollback domain and root-key custody remain unimplemented.


## 95. EC-08 epoch transition is now composed with checkpoint CAS — PR #1978

- PR #1978 merged as `a0dd9e1f7ea60171067032b465f53c44eb4b3384`.
- The checkpoint coordinator verifies root-signed epoch transitions against the exact trusted prior checkpoint and calls atomic `advance_epoch` on the store.
- The target must be exactly epoch + 1, sequence zero, carrying the previous terminal hash. Stable transition ID and full transition content are retained; exact replay is idempotent and lost acknowledgement is resolved by same identity.
- Exact-head CI: 354 TIA Agent Runtime tests + TIA DB2-L AST Census + W1 D05 AST Census + Final Enterprise Batch Acceptance + Project Activity Ledger — all passed.
- No durable production checkpoint store, independent anti-rollback domain, root custody or restore/failover proof exists. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 96. Durable checkpoint provider conformance contract merged — 22 December 2026

- PR #1980 merged as `a1f6f3c2851c839a94da7d18999cf167899bb599`.
- Added `docs/implementation/TIA_EC08_DURABLE_CHECKPOINT_PROVIDER_CONFORMANCE_2026-12-22.md`.
- Defines provider-neutral requirements for exact primary read-back, atomic checkpoint/epoch CAS, immutable stable identity, typed UNKNOWN, complete authenticated history and cross-process concurrency.
- Separates witness history, checkpoint authority, signing trust and backup/restore domains; explicitly states that a same-database PostgreSQL adapter is not proof of independence.
- Defines independent monotonic-anchor requirements, fail-closed restore/failover/split-brain behavior, and 24 provider-level conformance scenarios.
- Documentation-only. No provider, database, credentials, key custody, external service, spend, runtime, deployment or production activation was selected or changed.
- Exact merge-commit workflow lookup returned no push workflow runs; no tests or CI pass are claimed for this documentation-only commit.
- Next safe work: implement reusable deterministic provider conformance/fault harness against the existing provider-neutral checkpoint port. Run provider-level CP-01–CP-24 only after an authorized concrete provider exists. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 97. EC-08 checkpoint fault harness merged — PR #1981

- PR #1981 merged as `767bde469a0d8cf3ea9cea73eafc0880ce3288f7`.
- Added deterministic fault injection for checkpoint/epoch CAS: lost acknowledgement after commit, failure before commit, unavailable read, concurrent competing successors, and same-identity changed-content conflict.
- Added explicit epoch-transition lost-ack recovery and pre-commit failure tests; removed an unused duplicate harness module.
- Fixed CI discovery: `tests/test_tia_checkpoint_fault_harness.py` is now explicitly included in `.github/workflows/tia-agent-tests.yml` paths and unittest invocation.
- Exact PR-head validation on commit `9a36de468ec18c89abe5dfaecd4634202c52949b`: TIA Agent Runtime **361 tests passed**; Final Enterprise Batch Acceptance **SUCCESS**; TIA DB2-L AST Census **SUCCESS**; Project Activity Ledger **SUCCESS**.
- These are deterministic reference-store/harness tests only. They do not prove durable provider storage, independent monotonic anchor, restore/failover safety, or anti-rollback.
- Next safe work: build a separately labeled synthetic restore/anchor fault model and map its assertions to CP-14–CP-18/CP-23/CP-24. Actual provider-level drills remain gated on Owner-authorized provider selection and credentials. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 98. Synthetic EC-08 restore/anchor fault model merged — PR #1982

- PR #1982 merged as `fbbb08340f14082048891aab409ac1f40ac3be2a`.
- Added a clearly labeled synthetic model for independent monotonic-anchor reconciliation; it is not a production adapter or provider proof.
- Tests model CP-14 witness-history restore rollback, CP-15 checkpoint restore rollback, CP-16 joint rollback, CP-17 anchor unavailability, CP-18 divergent heads/competing successors, and CP-23 anchor rollback or same-generation rewrite attempts.
- Exact PR-head validation on `1424aec0a6a5255010a8d6cf9fddef0eaf1bfcd9`: TIA Agent Runtime **368 tests passed**; Final Enterprise Batch Acceptance **SUCCESS**; TIA DB2-L AST Census **SUCCESS**; Project Activity Ledger **SUCCESS**.
- These tests validate the synthetic failure model only. No real provider restore/failover, independent administrative credentials, anchor custody, RPO/RTO, or CP-24 drill has been performed.
- Next safe work: continue deterministic coverage for CP-19–CP-22 and define the CP-24 evidence template without claiming provider conformance. Concrete infrastructure drills remain gated on Owner authorization. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 99. Synthetic EC-08 history/trust/read-back coverage — CP-19–CP-22

- Branch work adds synthetic CP-19 omitted-history-suffix detection against the trusted anchor; CP-20 stale/unavailable/revoked trust-state fail-closed behavior; and CP-22 rejection of replica/stale read-back as COMMITTED.
- CP-21 is explicitly not modeled against the current provider-neutral checkpoint port: it has no caller transaction or connection ownership API. No synthetic transaction interface was invented. Any future adapter must declare transaction support/limitations and prove caller ownership where supported.
- Added CP-24 real-provider drill evidence template: explicit Owner authorization, topology and role separation, backup/restore/failover evidence, anchor continuity, observed RPO/RTO against pre-approved targets, and retained evidence.
- These are synthetic contract tests and a template only; no provider was selected, no provider drill was run, and no RPO/RTO result exists. Existing TIA Agent Runtime workflow already explicitly discovers the model test module.
- PR #1983 merged as `dbd37ffdd6aa011f3e60b4d044909eea4812b4ec`. Exact-head TIA Agent Runtime, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all succeeded. PostgreSQL provider-level CP-24 drill remains unrun. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; EC-08 cross-domain acceptance remains open.


## 100. PostgreSQL incident projection recovery integration — PR #1984

- PR #1984 merged as `6f959f542ee6212b14d64cf5a68c0d1f7927f57c`.
- Ported the PostgreSQL incident-projection recovery test from stale PR #1929 onto current main; PR #1929 was closed as superseded rather than merging its 59-commit-diverged branch.
- Disposable PostgreSQL test exercises the actual `TIAReconciliationIncidentProjector`, Foundation-authenticated invoker, Incident Registry and Notification Inbox. A notification transaction failure after incident commit is retried with stable incident/notification identity and no duplicate; reconciliation remains OPEN and the original `outcome_unknown` tool invocation is unchanged.
- Exact-head checks: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all succeeded.
- Test doubles only for Foundation identity/authorization/queue membership. No live credentials, external notification delivery, worker daemon or runtime activation.

## 101. PostgreSQL Agent Runtime now accepts the typed ToolBroker graph — PR #1985

- PR #1985 merged as `aeccab5b7fe961fa5acd3f30730e28ed2a246448`.
- `PostgreSQLTIAAgentRuntime` now optionally exposes `tool_broker` / `tool_broker_components`, matching the reference runtime surface. It accepts the typed EC-08 ToolBroker graph only when it shares the exact caller-owned PostgreSQL connection and the exact same `FoundationAgentCapabilityAuthorizer` instance as the worker.
- If incident projection/reconciliation is also composed, it must share the exact ToolBroker invocation ledger; this prevents split tool-effect identity/state.
- Exact-head checks: TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- This is optional graph composition, not automatic activation. The caller still supplies schema, connection, adapters, Foundation typed append port and optional witness store. `NON_ACTIVATABLE` remains; no live Foundation service, independent production witness, deployment or external effect was activated. The worker-runner managed `close()`/resource-owner contract, Foundation W1 acceptance and full DB2-L transaction/consumer acceptance remain open.


## 102. Managed PostgreSQL Agent Runtime lifecycle adapter — PR #1987

- PR #1987 merged as `22cc90657095a45a9a59a7a478c1ac4f018f24f5`.
- Added `manage_postgres_tia_agent_runtime` / `ManagedPostgreSQLTIAAgentRuntime` to adapt the caller-composed runtime to the worker runner's `worker.run_once` + `close()` contract.
- A cleanup callback is mandatory and explicit. The wrapper does not implicitly close caller-injected connections; it invokes only the caller-supplied resource cleanup action, supports sync/awaitable callbacks, and is idempotent.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, W1 D05 AST Audit Producer Census, DB2-L AST Census and Project Activity Ledger all succeeded.
- This closes the interface gap for a managed host wrapper, not production resource provisioning. The actual deployment factory must supply a correct owner callback for every resource it creates and preserve Foundation session, connection, adapter and credential cleanup ordering. Runtime remains `NON_ACTIVATABLE`.

## 12. PR #1989 — unified PostgreSQL Agent Runtime composition conformance — 22 December 2026

- PR #1989 merged as `d417d9344b7fd35afd31dacc624e7f8381fb290f`.
- Added a construction-level test wiring the PostgreSQL worker, typed EC-08 ToolBroker, and incident/reconciliation recovery graph together.
- The test verifies the exact shared `FoundationAgentCapabilityAuthorizer`, caller-owned PostgreSQL connection, and ToolBroker invocation ledger shared with incident reconciliation; runtime activation remains `NON_ACTIVATABLE`.
- Exact-head checks succeeded: TIA Agent Runtime Tests, TIA PostgreSQL Persistence Conformance, TIA DB2-L AST Census, Final Enterprise Batch Acceptance, and Project Activity Ledger.
- Construction-only evidence: no SQL, Foundation append/read-back, credential retrieval, provider invocation, migration, or deployment. This does not prove a production host factory, live Foundation identity, independent witness domain, app-role/RLS acceptance, restore/failover, or operational readiness.


## 103. PostgreSQL request-to-report vertical slice — PR #1991

- PR #1991 merged as `43949ebdd3dff8fa13e9fe8b53a2d9b82055278d`.
- Added disposable-PostgreSQL integration coverage through composed TIA business repositories/services for the end-to-end business path: trade request lifecycle, deterministic synthetic discovery, candidate/counterparty, evidence and verification, RFQ draft, offer intake, commercial analysis, manual risk review, and persisted report/evidence/entity traceability.
- The scenario explicitly preserves incomplete commercial ranking: freight, insurance, customs and inland delivery are required; the resulting report records `ranking complete: False` and missing customs/inland delivery rather than inventing values. Synthetic provenance is visible in the report.
- Exact final PR-head `d3f363a02e05dd812e7ac5b451724cd5f19502fc` checks all succeeded: PostgreSQL Conformance, Final Enterprise Batch Acceptance, TIA DB2-L AST Census, Project Activity Ledger, and Push Activity Ledger.
- Scope boundary: deterministic synthetic fixtures and disposable PostgreSQL only. No live discovery, websites, supplier outreach, provider calls, trusted HTTP authentication, positive RLS tenant acceptance, migrations, policy/permission changes, deployment or runtime activation.
- This establishes a useful composed request-to-report integration baseline, not production acceptance. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.
- Next: extend the same vertical slice across the remaining optional operational analyses, preserving independent partial/blocked states and provenance when source data is absent. Do not fabricate prices, tax, freight, insurance, customs, inland-delivery or regulatory inputs. Then reconcile model/provider routing and free-first usage guard (#417) without paid calls or external activation.


## PostgreSQL request-to-report: all seven operational analyses — PR #1993

- PR [#1993](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1993) merged to main as `a6b214da286846c1bc9c265128298e199ad7ccd9` from exact head `5c84ead357f9b6db5582217672c8750c12222e2e`.
- Extended the existing disposable-PostgreSQL request-to-report journey so the request selects and assesses all seven operational modules: shipping feasibility, landed cost, profitability, licensing/compliance, customs/trade, freight/insurance and tax.
- Verified expected independent states: shipping feasibility `READY_FOR_ANALYST`; landed cost, profitability and freight/insurance `INCOMPLETE`; licensing/compliance, customs/trade and tax `REVIEW_REQUIRED`.
- Verified the persisted PostgreSQL assessment record retains synthetic official-rule, tariff and tax provenance references. The report asserts all seven readiness statuses and explicitly states that no legal/customs/tax clearance is implied.
- Exact-head checks on `5c84ead357f9b6db5582217672c8750c12222e2e` all succeeded: PostgreSQL Conformance, Enterprise Batch Tests, Census and Append Event.
- Synthetic-only integration conformance. No live tariffs/taxes/freight quotes/insurance premiums/licensing decisions, external provider calls, migration/policy/permission changes, deployment or runtime activation. This is not production acceptance; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.
- Next: continue the free-first model/provider governance reconciliation in #417 on current main, focusing on remaining Foundation-backed policy/identity/receipt and production acceptance gaps. Do not enable paid targets, live credentials, provider calls or production activation.


## D03 model-processing transfer authorization composition — PR #1998

- PR [#1998](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/1998) merged to main as `703112ff146176ebb5e2bc6553dc6eb5bb706b24`; exact validated head `0859dce013c30fe8d7bea12280c7504e31497b43`.
- Composes an explicit D03 service operation for model-processing transfer: trusted context, dedicated scope permission, exact current APPROVED source/version/scope, independently VERIFIED evidence records, one exact ACTIVE project, D03 policy receipt for `model_processing`, and typed transfer authorization for destination `unpaid_external_model`.
- The trusted authorizer port now receives the exact requested `evidence_ids` tuple as well as source/version/scope/destination/correlation. The synthetic test asserts the exact evidence identities reach that port.
- The W1 D05 census baseline was updated to account for the additional explicit `require_scope` authorization call (44 → 45; injected-authorizer-port count 38 → 39); census checks passed.
- Exact-head checks on `0859dce013c30fe8d7bea12280c7504e31497b43` all succeeded: Enterprise Batch Tests, Contract Tests, both Census checks and both Append Event checks.
- Boundary: the injected authorizer in tests is synthetic. There is still no concrete Foundation-backed D03 transfer authorizer, no actual evidence-byte read-back/digest verification, no TIA payload-to-evidence manifest, no integration with `AttestedTaskClassificationResolver` or model runtime, and no provider call or external data transfer. No credentials, paid usage, deployment or production activation.
- This is a composed fail-closed application service contract, not proof of production transfer authorization. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.
- Next: implement the Intake Provenance Manifest with per-JSON-pointer source/version/project/evidence/policy/purpose/destination bindings; establish trusted evidence object read-back and integrity verification; locate and use an actual Foundation authorization/evidence API only if it exists. Then integrate the exact D03 decision with the task classification resolver and prove pre-provider blocking. Keep provider transfer disabled absent Owner authorization.


## TIA per-field Intake Provenance Manifest and canonical D03 evidence correction — PRs #2000/#2002

- PR [#2000](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2000) merged as `df77b9cdc8277dec426a051a6b247dfd0698c07c`; exact validated head `44d59681b1dc5602e7c3f72907a79377765fd011`.
- PR [#2002](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2002) corrected the evidence ownership assumption and merged as `361e15bc5473dde6e8f7df85cbbb461c8712b2e3`; exact validated head `dbfedd2bfb70f5cc6c5eb8f537f211362c9f3859`.
- The manifest validates per-JSON-pointer provenance: exact task/request/role/input-contract/Group-Company-Business scope/payload digest; complete non-overlapping leaf coverage; D03 source record/version/project; policy verification; permitted purpose; exact destination; explicit transfer authorization; and most-restrictive classification.
- `ManifestTaskClassificationResolver` adapts the manifest attestor to TIA's existing `TaskClassificationResolver` port and fails closed if attestation is absent or invalid.
- **Canonical evidence ownership correction:** D03 `ResearchEvidence` and its approved document-storage contract remain the source of truth. TIA must not create a duplicate Foundation evidence master or assume a D03↔Foundation evidence-ID mapping.
- PR #2002 replaces the assumed Foundation evidence binding with exact D03 `document_ref` and `content_hash`, plus typed `D03EvidenceIntegrityReceipt` and `D03EvidenceObjectReadBackVerifier` contracts. The receipt binds document ref, content hash, byte size, exact Scope, verifier identity, verification reference and timestamp. Validation requires receipt scope to match the task and the read-back timestamp to fall within the manifest attestation window.
- The new TIA manifest test module is explicitly included in `.github/workflows/tia-agent-tests.yml`.
- Exact-head checks for both PRs succeeded. For #2002: TIA Agent Runtime, Enterprise Batch Tests, both Census checks and both Append Event checks succeeded.
- Boundary: synthetic contract tests only. No production D03 read-back verifier implementing the new typed receipt port; current `document_storage_verifier.verify_evidence_object` boolean contract does not itself provide an auditable receipt. No production manifest attestor, live D03 storage read, actual byte-level read-back proof, concrete D03 transfer authorizer, model adapter/provider integration, external transfer, credentials, paid usage, deployment or activation.
- Next: implement the typed D03 read-back verifier against the actual approved D03 document-storage adapter; make it verify exact document ref/content hash/scope and return a fresh auditable receipt; compose it with exact D03 source/policy/transfer authorization; wire the manifest resolver into PostgreSQL runtime composition; prove denied/stale/mismatched provenance blocks before model adapter entry. Preserve conservative default classification and no provider transfer absent Owner approval.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## D03 authorized evidence byte read-back — PR #2004

- PR [#2004](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2004) merged as `6351e3ec4716b403683a0533d9b748448694362b`; exact validated head `590378e39dd6e3ec83017a35ce54a85fc7985144`.
- Added D03-owned `ResearchEvidenceObjectReadReceipt`, binding the exact D03 evidence record/version, project, source/source-record version, document ref, canonical registered hash, byte size, exact Foundation scope, storage verifier identity, verification ref and timestamp.
- Added `ResearchIntelligenceApplicationService.read_model_processing_evidence_object`: re-checks the dedicated D03 model-processing transfer authorization for the exact evidence, re-reads current evidence/project/source records, requires VERIFIED evidence + ACTIVE project + APPROVED exact source version, requires a byte-level storage reader, reads immutable bytes, computes SHA-256 and compares it with the D03 canonical `ResearchEvidence.content_hash`.
- Successful read-back writes a bounded D03 audit event. Legacy Boolean `verify_evidence_object` alone is explicitly insufficient. Missing reader, changed bytes, invalid scope/records, or malformed clock fails closed.
- Read-back is bounded to 25 MiB per object.
- Exact-head checks all succeeded: Contract Tests (D03 research/domain tests), Enterprise Batch Tests (including TIA-D03 research integration and D03 authorized research read contracts), both Census checks and both Append Event checks.
- Boundary: this is a D03 application-service read-back path and storage-reader contract. The repository still has no concrete production object-storage reader; synthetic test reader only. No actual production evidence bytes were read. No TIA manifest-attestor composition, runtime resolver injection, model adapter/provider call, external transfer, credentials, paid usage, deployment or production activation.
- Next: add a TIA adapter that calls this D03 service with exact evidence/source/project/scope and translates the typed D03 receipt into the TIA provenance receipt; then compose the trusted manifest attestor and wire the resolver into PostgreSQL runtime with pre-provider denial tests. The real storage backend remains a gated dependency; do not fabricate one.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## TIA adapter for exact D03 evidence read-back — PR #2006

- PR [#2006](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2006) merged as `87a996c4479a4b5edf31ecd422743db47ea2a2c1`; exact validated head `139458a4e87bbcf5e7c5cf6d3f9e2f708781c297`.
- Added `D03ResearchEvidenceReadBackAdapter` in `src/tia/agents/d03_evidence_readback.py`. It calls D03 `read_model_processing_evidence_object` with exact evidence ID/version, project, source/source-record version, document ref/hash, scope, trusted context, destination and correlation ID; it accepts only a matching typed D03 receipt and translates it to the TIA receipt.
- Strengthened TIA `D03EvidenceIntegrityReceipt` and `TaskPayloadEvidenceBinding` to bind the exact D03 evidence ID/version, project, source/source-record version, document ref, registered hash, byte size, scope, verifier, verification ref and timestamp. A mismatched receipt cannot be attached to another evidence row.
- D03 read-back now receives the expected evidence record version and rejects a stale version before reading bytes.
- Explicitly added the adapter test module to TIA Agent Runtime workflow. Exact-head TIA Agent Runtime (390 focused tests), Contract Tests, Enterprise Batch Tests, both Census checks and both Append Event checks all succeeded.
- Boundary: this is the receipt adapter, not the full manifest attestor. No trusted payload-to-evidence manifest builder, production storage reader, PostgreSQL runtime resolver injection or pre-provider integration journey exists yet. Synthetic storage only; no live object bytes, model adapter/provider call, external transfer, credentials, paid usage, deployment or production activation.
- Next: implement a trusted manifest attestor that takes a verified task payload plus D03-owned exact evidence references, builds complete per-leaf bindings, calls this adapter for each exact evidence, verifies D03 policy/transfer receipts and issues a short-lived manifest. Then wire resolver into PostgreSQL runtime only after proving denial before adapter invocation. Real storage backend remains gated.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## Batched D03 read-back and TIA receipt binding — PRs #2008/#2009

- PR [#2008](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2008) merged as `15ccc5fc16e5e3f24bd3fe45c4fd3503dd3d5ef2`; exact validated head `774c8fc6f451aa0c6faf6ad3ba22504278aa8ab0`.
- PR [#2009](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2009) merged as `2ebb929b09966b742fe56b1a87144157376c1e04`; exact validated head `43554492a4058bdb4cc47aa65313b2924498fd17`.
- D03 now supports `read_model_processing_evidence_objects` for up to 50 exact evidence IDs/versions within one project/source/scope. It obtains one fresh transfer authorization for the exact evidence set and emits per-object receipts sharing the same policy verification and transfer authorization references. Singular read API remains a one-item wrapper.
- D03 receipt now includes policy verification ref, transfer authorization ref, purpose and destination in addition to evidence ID/version, project, source/source-record version, document/hash/size/scope/verifier/verification ref/time.
- TIA adapter now batches same-source/project requests, rejects incomplete/mismatched receipts, and confirms all returned receipts share one policy/transfer decision. TIA field bindings require their exact policy/transfer refs, purpose and destination to match every evidence receipt.
- Exact-head PR #2008 checks all succeeded: Contract Tests, Enterprise Batch Tests, both Census and both Append Event checks. Exact-head PR #2009 checks all succeeded: TIA Agent Runtime, Enterprise Batch Tests, both Census and both Append Event checks.
- Boundary: no production storage reader, no trusted task-to-field/evidence plan provider, no complete manifest attestor, and no PostgreSQL runtime resolver injection. Synthetic storage tests only; no actual production evidence bytes, provider invocation, external transfer, credentials, paid usage, deployment or activation.
- Next: implement the trusted Intake/D03 manifest plan and attestor. It must derive exact leaf-to-evidence mappings from a trusted task/intake provenance source, validate exact task/scope/payload digest, group evidence by source/project, obtain D03 batch read-back receipts, and construct short-lived manifest only when all leaf coverage and D03 policy/transfer refs reconcile. Then wire resolver into PostgreSQL runtime and prove pre-provider denial.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## Trusted TIA D03 task-payload attestor and pre-provider gate proof — PRs #2011/#2012

- PR [#2011](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2011) merged as `ac477e9de81accdb45bcaa4836405e2fccb0c674`; exact validated head `065c6ece30ff092dd8221cc4d7193bcdbbd9e44b`.
- PR [#2012](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2012) merged as `a3060d2bc550d4d15eea35539800822248da866d`; exact validated head `ce84069db5f8e7e518279662d8b09b0a205b1c83`.
- Added typed `TaskPayloadProvenancePlan`, `TaskPayloadFieldPlan`, `TaskPayloadEvidencePlan`, trusted plan-provider port and trusted Foundation context-provider port.
- Added `D03TaskPayloadProvenanceAttestor`: binds plan to exact task/request/role/input contract/Business scope/canonical payload digest; requires complete unique JSON-leaf coverage; caps manifest lifetime at five minutes; calls the D03 batch read-back adapter for each exact same-source/project field evidence set; builds and validates a short-lived `TaskPayloadProvenanceManifest` only after all exact D03 evidence/policy/transfer receipts reconcile.
- #2012 fixed a real immutable-payload compatibility defect: `AgentTaskEnvelope.input_payload` is a nested `MappingProxyType`/tuple tree, not a JSON dict/list. Canonical SHA-256 and JSON-pointer leaf enumeration now normalize immutable Mapping/tuple structures, preserving the same digest/paths as equivalent mutable JSON values.
- Added end-to-end `RoutedLLMRoleExecutor` test through `ManifestTaskClassificationResolver`: synthetic D03 denial occurs before provider adapter entry and before any model invocation ledger row. Exact-head TIA Agent Runtime, Enterprise Batch, both Census and all Append Event checks succeeded.
- Boundary: plan/context providers in tests are synthetic. No production trusted Intake plan provider, Foundation context provider, or concrete D03 object-storage reader exists. No real D03 bytes read, model adapter/provider invocation, external transfer, credentials, paid usage, deployment or production activation.
- Existing `RoutedLLMRoleExecutor` already accepts `TaskClassificationResolver`; the attestor/resolver can be composed at host construction. Do not widen runtime or enable Free external model routing until the real trusted plan provider, real Foundation context, storage reader and approved provider-transfer policy are supplied and exact integration tested.
- Next: implement the trusted Intake plan provider against the actual task creation/intake provenance records; verify the authoritative Foundation context acquisition path; separately obtain/implement the approved D03 storage reader. Then build a composed integration test with real D03 application-service interfaces and PostgreSQL runtime worker, preserving fail-closed pre-provider behavior.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PostgreSQL task-to-D03 provenance plan persistence — PR #2015

- PR [#2015](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2015) merged as `77c178edc08a77480069a2313c33376450802d79`; exact validated head `12690494929d3fce6a8000121cc24960a83e18ea`.
- Added migration `0022_create_tia_agent_task_provenance_plans.sql`: immutable plan row per task, exact task FK, plan ref, actor/request/role/input-contract/scope/payload digest indexes, JSONB plan refs, issued/expiry timestamps and UPDATE/DELETE rejection trigger.
- Added `PostgreSQLTaskPayloadProvenancePlanStore` as the trusted plan-provider adapter. It stores only TIA-owned task-to-D03 field/evidence references and classifications; it does not duplicate D03 source/evidence records or bytes, and does not store raw task payload.
- Added `PostgreSQLAgentTaskStore.enqueue_with_provenance`. It requires the exact same caller-owned PostgreSQL connection and wraps task insertion plus immutable plan persistence in one outer transaction; a plan write failure rolls back the task insert.
- Store reads rebind the immutable plan to exact task identity, request/role/input contract, Group/Company/Business scope and canonical payload SHA-256, and cross-check indexed columns against the stored JSON.
- Exact-head CI all succeeded: TIA Agent Runtime, Enterprise Batch Tests, PostgreSQL Persistence Conformance (including the new disposable-PostgreSQL test module), both Census checks and both Append Event checks.
- Boundary: this adds durable task-to-D03 linkage and atomic enqueue, not a production trusted Intake planner. The task creator must still derive the field-to-evidence plan from authenticated Intake records and call `enqueue_with_provenance`. No Foundation actor/context provider or concrete D03 object-storage reader exists; no real evidence bytes/provider transfer.
- Next: add a PostgreSQL resolver composition helper bound to the exact `PostgreSQLAgentTaskStore.connection`, then wire the resulting resolver into the host's `RoutedLLMRoleExecutor`. The remaining production blockers are trusted Intake plan construction, Foundation context acquisition, and approved D03 byte storage reader.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PostgreSQL D03 provenance composition root — PR #2017

- PR [#2017](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2017) merged as `4805851b86afb345d97142bde1a474c018c731b2`; exact validated head `04c53eab5ff9b9193978c7db87a727b3af82a1cc`.
- Added `build_postgres_d03_task_provenance_composition`: takes the exact `PostgreSQLAgentTaskStore`, creates `PostgreSQLTaskPayloadProvenancePlanStore` on the same connection, and composes the generic D03 adapter + trusted Foundation context port + task attestor + `ManifestTaskClassificationResolver`.
- Returns a typed composition with `task_store`, `plan_store`, and `classification_resolver`. The task creator uses `task_store.enqueue_with_provenance(task, plan, provenance_store=plan_store)`; the host injects `classification_resolver` into `RoutedLLMRoleExecutor`.
- Exact-head checks all succeeded: TIA Agent Runtime, Enterprise Batch Tests, PostgreSQL Persistence Conformance, both Census checks and both Append Event checks.
- Boundary: composition only. No production Intake plan builder, authenticated Foundation context provider or concrete D03 object-storage reader. No provider invocation, external transfer, credentials, paid usage, deployment or activation.
- Next: connect the real TIA task-intake creation path to build and atomically enqueue trusted plans; resolve the worker's exact Foundation TrustedRequestContext without deriving identity from role IDs; implement the approved D03 byte reader. Until all three are available, resolver injection stays opt-in and no external model transfer is enabled.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## Foundation-authenticated D03 task provenance context — PR #2020

- PR [#2020](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2020) merged as `2587b1d180c5486b8fce6b78c0618484917e6b0d`; exact validated head `9da9b8d83dd81a891d5e7d687065ef9faad71f80`.
- Added `FoundationTaskTrustedContextProvider`: a fresh credential is requested just in time for the exact verified task worker, role, task execution policy and Group/Company/Business scope. Foundation authentication must return the same principal and employee identity as the already verified actor provenance; role IDs are not used to infer principal identity.
- D03 attestation now receives the actual `AgentExecutionContext`, and the temporary Foundation session is revoked in a `finally` block after evidence reads; a mismatched authenticated identity is revoked immediately.
- `ManifestTaskClassificationResolver.resolve_for_execution` passes this exact execution context to the attestor. `RoutedLLMRoleExecutor` resolves classification before target selection, and `LLMRoleExecutor` receives the same effective class before provider invocation.
- Exact-head checks all succeeded: TIA Agent Runtime, PostgreSQL Persistence Conformance, Enterprise Batch Acceptance, both Census checks and both Append Event checks. A compatibility failure in task-only resolver tests and a PostgreSQL fixture missing explicit session cleanup were corrected before final green CI.
- No Foundation context is persisted or passed to the model adapter. No provider call, external transfer, credentials, paid usage, deployment or production activation occurred.
- Remaining production gaps: authenticated trusted Intake plan construction and real task-intake wiring; concrete approved D03 evidence-byte reader/storage integrity implementation; actual Foundation workload credential issuer/lifecycle and authorization-backed runtime composition. The current provider is a typed adapter over injected Foundation ports, not evidence that a production credential source is configured.
- Next: integrate trusted Intake plan construction into the actual PostgreSQL task enqueue path, using the exact authenticated request/actor/scope and D03 source/evidence versions; then add pre-provider denial and positive acceptance tests across the composed PostgreSQL worker. Keep transfer fail-closed until byte-level D03 read-back and Foundation dependencies are genuinely configured.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## Trusted Intake-to-D03 task provenance plan builder — PR #2022

- PR [#2022](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2022) merged as `6a6bf065da6451bf7f589d5ed07b27145fc913f7`; exact validated head `a7862c9dd7500a656832fe4a66a53cf6ffb727b0`.
- Added `task_payload_intake_planner.py` with explicit per-field mapping: payload leaf → exact Intake hypothesis → TIA evidence IDs → D03 evidence IDs. No payload-to-source relationship is inferred from free text or source similarity.
- Builder requires exact task/signal/packet scope and identity, RESEARCH/EVIDENCE_REVIEW state, worker-bound execution policy, full non-overlapping payload leaf coverage, hypothesis-attached TIA evidence, exact linked D03 evidence in the same project/scope with VERIFIED status, and current APPROVED D03 source metadata.
- Produces the existing `TaskPayloadProvenancePlan` with exact source record version, evidence record version, document ref and original content-hash representation. Deterministic plan identity includes task/request/role/contract/scope/payload digest, Intake signal version, D03 project, source versions, evidence identities/versions/refs/digests and classifications. Lifetime is bounded to five minutes.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance, Enterprise Batch Acceptance, both Census checks and both Append Event checks all succeeded.
- Boundary: pure trusted-plan builder/validator only. It does not create or authenticate the Intake field mapping, fetch the signal/D03 records, or provide a production task-enqueue host. The caller must obtain those inputs through authenticated Intake and D03 application services, then atomically call `PostgreSQLAgentTaskStore.enqueue_with_provenance`. No external model transfer.
- Next: implement the authenticated Intake orchestration that obtains the explicit field mapping, current D03 evidence page and approved source metadata, invokes this builder, and atomically enqueues task+plan on the same PostgreSQL connection. Add a composed worker test proving denial before provider invocation when any mapping/source/evidence/policy check fails, and positive synthetic conformance when all pass.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PostgreSQL trusted Intake task enqueue — PR #2024

- PR [#2024](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2024) merged as `0775947c3c97e4210102d7029427cc4cab041b3a`; exact validated head `cc94b2b8fae84a1a4381a90651f38d1e177a1765`.
- Added `PostgreSQLD03TaskProvenanceComposition.enqueue_trusted_intake_task`: accepts the exact task, trusted Intake signal, D03 provenance packet, explicit per-leaf mappings and current approved D03 source metadata; invokes the strict plan builder; atomically enqueues task and immutable plan through the exact shared PostgreSQL connection.
- Deterministic plan identity and bounded lifetime make exact duplicate submission idempotent; immutable plan conflicts protect changed mapping reuse.
- Exact-head TIA Agent Runtime, PostgreSQL Persistence Conformance (including the new end-to-end task+plan enqueue test), Enterprise Batch Acceptance, both Census checks and both Append Event checks all succeeded.
- Boundary: this is the trusted Intake-to-PostgreSQL handoff, not an authenticated Intake application/HTTP host. The caller must still fetch signal/mapping/D03 records and approved source metadata through authenticated application services. No actual production task creator/worker factory is configured in the repository.
- Next: implement the authenticated Intake host adapter and connect its actual task creation path to this method. Then run composed worker tests proving pre-provider denial for stale/missing evidence, wrong scope/source version, policy denial, and expired plans. Maintain fail-closed transfer until the host's Foundation identity/permission and D03 byte-storage dependencies are concretely configured.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.

## Authenticated Intake host boundary — PR #2026

- PR [#2026](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2026) merged as `10c53c4ef9b1c0462b6b4112117042213b275eb4`.
- Added `AuthenticatedIntakeTaskHost`: resolves Foundation-authenticated request context internally; accepts only signal/request selectors from the caller; reads persisted Intake signal and explicit payload-leaf mappings; reads exact D03 provenance and current approved source metadata; requires evidence byte read-back verification; builds a worker-bound task; then delegates atomic task+plan enqueue to `PostgreSQLD03TaskProvenanceComposition`.
- Host dependencies remain explicit ports. This does not create a concrete Foundation authenticator, persisted Intake repository, D03 document-store reader, or production task factory. No production host is configured and no provider transfer is enabled.
- Exact PR-head checks all succeeded: TIA Agent Runtime, Enterprise Batch Tests, Census x2 and Append Event x2.
- Follow-up hardening identified and is being implemented separately: require explicit context revocation in a `finally` path and test that failed validation still closes the short-lived authenticated context.
- Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.

## Authenticated Intake request-boundary correction — PR #2027

- PR #2027 no longer implements session revocation. The original close_context proposal was rejected after checking the real Foundation boundary: human request sessions are long-lived authenticated sessions and must not be revoked after each enqueue.
- Replaced the fictional actor_ref / Scope / datetime-expiry context with Foundation's actual AuthenticatedRequest, TrustedRequestContext and RequestAuthenticationGuard.bind() contract. Binding revalidates the request/session and binds correlation; it does not revoke the session.
- Added a minimal scope-resolution port that returns only the persisted scope for the caller's signal selector. The host calls FoundationApplication.check_scope_access_as() against that exact scope before loading Intake details, mappings or D03 evidence.
- The required scope permission is explicit host configuration (scope_permission). No dedicated approved tia.intake.task.enqueue permission grant or production host configuration is claimed to exist. Until the exact permission is registered/granted and the concrete authenticated request provider, persisted Intake scope reader, D03 object reader/verifier and task factory are composed, this remains a fail-closed host contract.
- Tests now assert expired/revoked request rejection before scope lookup, exact Foundation scope authorization before detail reads, and absence of per-request session revocation.
- Validation is pending exact-head CI. Do not merge until TIA Agent Runtime and Final Enterprise Batch Acceptance pass on the final head.
- PostgreSQL Agent Runtime remains NON_ACTIVATABLE; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PostgreSQL Intake persistence — PR #2028 (open)

- PR [#2028](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2028) adds `PostgreSQLIntakeSignalRepository` with caller-owned transaction semantics, typed signal snapshot serialization, exact Business-scoped reads, a scope-only lookup for authorization-before-details, optimistic version compare-and-set, and durable lifecycle transition records.
- Migration bundle creates `tia_intake_signals` and `tia_intake_signal_transitions` with exact scope columns, unique signal/version transition identity and verification queries. The repository never commits or rolls back.
- Focused tests cover serialization round-trip, scope-only lookup ordering, same-connection update + transition append, and migration invariants. Disposable PostgreSQL CI remains required for database-level proof.
- This is persistence only: no authenticated Intake repository composition, permission grant, D03 object verifier, task factory or provider transfer is enabled.
- PR #2027 is merged as `ba44f01cee86b801a0b32c5df1ec14623319cb31` after exact-head acceptance checks succeeded. Its request-boundary correction does not itself configure production authentication.
- Owner approved creation/activation of `tia.intake.task.enqueue` and a narrowly scoped grant once the beneficiary is identified. No grant has been created yet because the recipient principal/role and target Business scope have not been established from trusted Foundation records.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


### PR #2028 follow-up — migration registration and host adapter

- Registered Intake signal and transition migrations in the ordered `TIA_BUSINESS_POSTGRES_MIGRATION_PLAN` and included both tables in the TIA business RLS migration/acceptance inventory. Intake tables therefore receive the same default-deny RLS baseline as other business tables; no permissive policies were added.
- Added `PostgreSQLAuthenticatedIntakeSignalReader` to bridge the authenticated host to the caller-managed signal repository. It exposes scope-only lookup separately from Business-filtered detail read and delegates payload mapping reads to a separate authenticated port.
- Updated PostgreSQL migration/RLS tests to include the two Intake tables and parent-FK setup for transition-table probes.
- Exact-head CI must be rechecked after these follow-up commits; PR remains open until PostgreSQL conformance and all enterprise acceptance checks pass.


- Follow-up verification on #2028 found the Intake RLS probe needed `next_version = prior_version + 1`; corrected the probe fixture. Added an exact-connection invariant to `AuthenticatedIntakeTaskHost` and updated the host test fixture accordingly. Latest branch head `af432c56af105656b2d0ea59e8932b9314c9b9df` is undergoing a fresh exact-head CI run; prior-head successes are not treated as proof for this head.


### PR #2028 — PostgreSQL TIA Intake signal persistence (MERGED)
- Merged by squash as `0375a633ebb503ffd3a5f9c76ca2ff84fe73901b` after exact-head checks all succeeded on `76a2f31d223587950b2f922ca4d9bcd3429112b7`.
- Adds caller-managed PostgreSQL persistence for TIA Intake signal snapshots and versioned lifecycle transitions; scope-only lookup supports authorization before detail reads.
- Registers Intake migrations in ordered TIA PostgreSQL migration plan and RLS inventory.
- Adds PostgreSQL-backed authenticated Intake signal reader and enforces that its connection is object-identical to the task/provenance store connection.
- RLS probe fixture now seeds exactly one Intake parent row and reuses it for transition FK validation.
- Exact-head CI succeeded: TIA Agent Runtime, Enterprise Batch Tests, PostgreSQL Conformance, Append Event, Census (both), Operational Acceptance.
- Scope remains limited: no concrete production Foundation request provider, persisted Intake payload-mapping reader, production D03 provenance host adapter/task factory, permission grant/beneficiary activation, live model transfer, or production runtime activation. TIA Production #455 and related gates remain open.


### PR work in progress — PostgreSQL Intake payload field mappings
- New branch `feat/tia-postgres-intake-payload-mappings` adds `PostgreSQLIntakePayloadMappingRepository` for exact signal/request/payload-path mapping records, idempotent identical inserts, changed-content conflict, exact persisted Business parent check, typed reads, and database UPDATE/DELETE rejection.
- Adds ordered migration and includes the table in the TIA Business RLS inventory.
- `PostgreSQLAuthenticatedIntakeSignalReader` now rejects a mapping reader on a different connection from the signal repository; tests cover the shared-connection invariant.
- Exact-head CI is pending. The repository is a persistence adapter, not a public authorization boundary; a trusted application caller must perform Foundation scope authorization before writing mappings.
- Remaining after this slice: compose a concrete D03 provenance reader around the authorized D03 application service and actual evidence-byte read-back, then integrate with the host and end-to-end worker journey. No live model provider transfer or production activation.


### PR #2029 — PostgreSQL Intake payload field mappings (MERGED)
- Merged by squash as `9fcc5e2ba848eea83e1b643f02cc525cf11b1c2c`; final validated PR head was `7ea1d0e3aba6079f4a96365891391f04612aa761`.
- Adds `PostgreSQLIntakePayloadMappingRepository` for immutable exact signal/request/payload-path mappings, typed persistence, same-content idempotency, changed-content conflict detection, exact persisted Business-parent check, and database UPDATE/DELETE rejection.
- Registers the migration in the ordered TIA PostgreSQL plan and the default-deny business RLS baseline. The authenticated Intake reader enforces exact connection identity between signal and mapping readers.
- Initial PostgreSQL Conformance failure was a stale migration RLS inventory expectation (16 actual vs 17 expected); the test inventory was corrected to include `tia_intake_payload_field_mappings`.
- Exact final-head checks all succeeded: TIA Agent Runtime, Enterprise Batch Tests, PostgreSQL Conformance, both Census checks, and both Append Event checks. PR mergeability was true before squash merge.
- This remains a persistence adapter, not an authorization boundary. No concrete production Foundation request provider, beneficiary/Business permission grant, D03 evidence byte reader/verifier, production task factory, live provider transfer, or runtime activation is claimed.
- Next implementation slice: inspect the actual D03 application/evidence APIs, build a Foundation-authorized D03 provenance reader with exact source/evidence version and scope checks plus byte read-back/integrity verification, then compose it into `AuthenticatedIntakeTaskHost` and add the full disposable PostgreSQL Intake-to-worker fail-closed journey.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.



## Authenticated PostgreSQL Intake-to-D03 provenance reader — PR #2031 (MERGED)

- PR [#2031](https://github.com/hookaahookaa1-cyber/AI-Group-Enterprise-Platform/pull/2031) merged by squash as `d2edc54055110c87702dece7f4ac73ddaa555abd`; final validated head `46e9aa8628ea73008ea7e26c71edcba45d6d0e0f`.
- Added `PostgreSQLAuthenticatedD03TaskProvenanceReader` and bound `AuthenticatedIntakeTaskHost` to pass the exact submitted TradeRequest ID into the D03 provenance resolution path.
- The reader requires TradeRequest, immutable TIA↔D03 project link, and TIA evidence repositories to share the exact same caller-managed PostgreSQL connection. It resolves the exact TradeRequest version and Business scope, then requires the immutable project link to match that request version, project version and scope.
- D03 project is re-read as ACTIVE at the exact linked project version. Project evidence and approved source pages are collected with a bounded continuation loop, pinned query fingerprint/snapshot/ordering, and fail-closed handling for denied/unknown, incomplete-without-cursor, snapshot drift and page-limit exhaustion.
- TIA source evidence is resolved by exact persisted evidence IDs and Business scope; the existing D03 link contract assembles the Intake provenance packet. Current APPROVED D03 source metadata is read before byte read-back and that exact source-version snapshot is passed through to read-back, avoiding a second unpinned source lookup.
- Existing typed D03 evidence object read-back adapter is invoked for exact evidence ID/version, project/source version, document ref and registered content hash, grouped by source/version. No model provider invocation or external transfer occurs.
- Added tests for shared-connection identity and pagination success, snapshot drift and missing continuation. Exact final-head CI all succeeded: TIA Agent Runtime, Enterprise Batch Tests, Census x2 and Append Event x2.
- Boundary: this is a concrete reader over injected authenticated D03 and evidence-storage ports, not a complete production host factory. Concrete Foundation request provider, dedicated permission definition/activation and trusted beneficiary/Business grant, persisted Intake mapping composition, actual D03 object-store verifier wiring, production task factory and full composed Intake→worker proof remain outstanding. The typed read-back contract is not itself evidence of a live independent storage verifier.
- Next: inspect and compose the actual D03 read-back adapter, Foundation request/auth and permission lifecycle, Intake mapping reader, PostgreSQL task/provenance composition and worker factory; add a disposable PostgreSQL positive and negative end-to-end journey proving every mismatch denies before provider invocation. Do not infer beneficiary or Business scope. No provider transfer, credentials, paid usage or production activation.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PR #2034 — Fail-closed D03 model-processing composition (MERGED)

- PR #2034 merged by squash as `20975b12ba929c5491e31f0119ea30936c089c30`; exact validated head `d7e91bdc97122e47c163f4f774cb906363f2904a`.
- Composition now rejects an incompletely configured D03 application service before task execution. Required surfaces include trusted-context verification, Foundation scoped authorization, D03 source-policy verification, the dedicated model-processing transfer permission, typed transfer authorizer, and exact D03 read APIs; the byte-level document-storage reader/verifier identity requirement remains enforced.
- Exact-head CI: TIA Agent Runtime, Enterprise Batch Tests, Census x2, Append Event x2 — all succeeded.
- Boundary unchanged: no permission definition/activation, beneficiary grant, evidence transfer, external model call, provider credential, or production runtime activation was performed.
- Next implementation priority: prove a composed disposable PostgreSQL Intake → authenticated request → persisted mappings → exact D03 project/source/evidence provenance and byte verification → atomic task+plan enqueue → worker path, including pre-provider negative cases. Separately assess D03 authoritative persistence and production Foundation/object-storage adapters; do not claim PostgreSQL D03 or live object-store readiness until implemented and tested.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.



## D03 PostgreSQL research repository — PR #2036 (MERGED)

- PR #2036 merged by squash as `3dc8ed5e0c62f3de2fd649226edd883684ff096c`.
- Added `PostgreSQLResearchRepository` while retaining the D03 SQLite reference adapter and application-service contract. The PostgreSQL adapter uses the caller-managed connection and never commits, rolls back, or closes it.
- Added explicit D03 schema migration for research records and retrieval grants, scope/project indexes, and RLS enabled without permissive policies. Non-owner access therefore remains fail-closed until an independently authorized RLS policy and Foundation binding are implemented.
- Added PostgreSQL conformance coverage for migration verification, exact-scope reads, optimistic version conflict, duplicate/missing records, and caller-owned rollback.
- Exact-head CI for PR #2036 passed all seven checks, including PostgreSQL Conformance and Enterprise Batch Tests.
- Boundary: this is a tested adapter, not production database selection, live migration, production RLS policy, Foundation identity/permission activation, or D03 object-storage integration.

## D03 PostgreSQL service acceptance and Foundation evidence read-back — PR #2037 / #2039

- PR #2037 merged as `f51f7699b719b67786f35927318e354f7b14c595`. It added the PostgreSQL-backed D03 service acceptance harness and repository lifecycle tests. The first PostgreSQL workflow invocation at that time did not explicitly execute the service acceptance file; do not attribute its 728-test result to the nine service scenarios.
- PR #2039 merged as `601785471401e5c5c95617743f2e890da132cba8`, from exact validated head `521661161ae3ceb0735f0135034991ce96dd89fa`.
- PR #2039 adds `FoundationBusinessEvidenceObjectReader`, a read-only adapter over Foundation's evidence metadata and scoped content-store ports. It requires an exact Group/Company/Business match, Business-scoped evidence metadata in `INTEGRITY_VERIFIED` state, and a byte read whose size and SHA-256 match immutable Foundation metadata.
- D03 service-level acceptance now explicitly runs against both SQLite and disposable PostgreSQL. The D03 PostgreSQL persistence workflow explicitly includes the Foundation read-back unit tests and the full D03 Research Intelligence service acceptance file.
- Exact-head PostgreSQL conformance: **753 passed in 24.69s**. All seven exact-head checks passed, including Enterprise Batch Tests, PostgreSQL Conformance, D03 Contract Tests, Census x2, and Append Event x2.
- Tests prove five Foundation reader cases (exact read, scope mismatch, unverified metadata, wrong resource type, tampered/missing bytes) and D03 service composition on SQLite and PostgreSQL.
- Important boundary: the new adapter was composed in tests with synthetic Foundation metadata and `InMemoryEvidenceContentStore`. The adapter uses the same `get_business`, `get_evidence_record_by_ref`, and `get_scoped` ports available to Foundation's PostgreSQL repository/content-store composition, but a test against the actual PostgreSQL Foundation metadata repository has not yet been added. No production object-storage provider, encryption-at-rest guarantee, retention enforcement, or live evidence transfer is proven.
- Next: test the reader against the actual PostgreSQL Foundation metadata repository and a concrete scoped content-store adapter; verify the required encryption/retention capabilities before any production use. Then continue the full authenticated Intake → exact D03 provenance → task+plan enqueue → worker journey with pre-provider negative cases.
- No live source retrieval, provider transfer, external model call, Foundation permission activation/grant, production database selection, or runtime activation occurred.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## PostgreSQL Foundation evidence metadata integration — PR #2041 (MERGED)

- PR #2041 merged as `86f415f4af66bfc436e2926a1e37cb43260063f2`, from exact validated head `8bbe854d1d1cceb01d79c95000c6e02256ef7b59`.
- Added an integration test using the actual `PostgreSQLFoundationWorkforceRepository` and `EvidenceRegistryService`: seed an exact Group/Company/Business and employee, register evidence bytes, run Foundation integrity verification, then read the exact evidence through `FoundationBusinessEvidenceObjectReader`.
- The test proves the adapter can consume the real PostgreSQL Foundation metadata repository's `get_business` and `get_evidence_record_by_ref` read ports, while retrieving bytes through the injected scoped content-store port.
- Exact PostgreSQL conformance: **754 passed in 37.95s**. All five exact-head checks passed: Enterprise Batch Tests, PostgreSQL Conformance, DB2-L Census, Project Activity Ledger, Append Event.
- Storage boundary remains: the integration test uses `InMemoryEvidenceContentStore`; no production object-storage provider, durable cross-process storage, encryption-at-rest, retention enforcement, restore/failover, or live evidence transfer is proven.
- Next: choose/approve a production-capable scoped content-store deployment and key/retention controls, then test that concrete adapter against the same Foundation metadata contract. Separately proceed with the Owner-approved `tia.intake.task.enqueue` permission definition/activation while withholding any beneficiary grant until a trusted workforce principal, role/assignment, and exact Business target are resolved from Foundation records.
- No production database migration, provider credential, external data transfer, model call, permission beneficiary grant, or runtime activation occurred.


## Owner-approved TIA Intake enqueue permission operation — PR #2043 (MERGED)

- PR #2043 merged as `c7cebe8d93d36c9d330bb774bd59131b768d26d5`; all six exact-head checks passed, including TIA Operational Acceptance and Final Enterprise Batch Acceptance.
- Added `ensure_tia_intake_task_enqueue_permission_active(...)` for the dedicated `tia.intake.task.enqueue` permission. It requires a Foundation-issued, current trusted Owner context, creates/activates only the approved catalogue definition, validates exact description and `owner_reserved=false`, and is idempotent for an existing matching ACTIVE definition.
- Conflicting or retired definitions fail closed. The operation deliberately creates no role mapping, no Business-scoped grant, no beneficiary, and no task execution/model/provider permission.
- Six focused lifecycle tests passed, covering create+activate, DRAFT activation, idempotent ACTIVE, conflicting definition, retired definition, and non-owner/unissued context rejection.
- The operation was **not executed** against a live Foundation repository: this session has no Foundation-issued trusted Owner request context. The Owner approved definition/activation previously, so no new approval is needed to execute it once that trusted context is available.
- Grant remains blocked until trusted Foundation records identify the exact beneficiary employee/principal, role and active assignment, and Business scope. Do not infer from role ID, fixture Owner, or opaque scope key.
- Production evidence storage remains blocked on provider selection/configuration, key custody, encryption-at-rest and retention enforcement; current evidence integration tests use an in-memory content store.


## Foundation authenticated Intake request provider — PR #2045 (MERGED)

- PR #2045 merged as `69e7143cb139ac1adac340618e6ad99bb8bae79b`, from exact validated head `dc5fb45d2d9baec0b861f219a2575725045ebca1`; all six exact-head checks passed.
- Added `FoundationAuthenticatedRequestProvider`: a provider-neutral adapter that extracts only an opaque credential and delegates authentication/session binding to Foundation's `RequestAuthenticationGuard`. It never accepts caller-supplied actor, employee, role, scope, Business, permission or task claims.
- Provider/source failures are sanitized; credential material and raw provider exception text are not returned.
- `AuthenticatedIntakeTaskHost` is now pinned to `tia.intake.task.enqueue`; broader permission overrides are rejected. Host integration tests prove Foundation authorization denial occurs before Intake detail, payload mapping, D03 provenance, evidence, or task reads/building.
- Agent runtime tests, pytest-only host boundary tests, Enterprise Batch Acceptance, DB2-L Census, W1 D05 Census and Append Event checks all passed on the exact head.
- This is an adapter and conformance proof only. No real HTTP/API-gateway credential source, OIDC/JWT verifier, external identity-provider account, production IdentityBindingStore configuration, Owner session, role mapping, or Business grant is configured.
- Host remains fail-closed until the permission definition is activated in Foundation and the exact trusted beneficiary/role/active assignment/Business grant exists. PR #2043 prepared the Owner-only activation operation, but it was not executed because no Foundation-issued trusted Owner context was available.
- Next: select/configure the real request credential source and matching Foundation credential verifier/identity binding using Owner-approved provider credentials; resolve the beneficiary and exact Business scope from trusted Foundation records before any grant. Do not infer identity or scope from transport fields, role IDs, fixture Owner, or opaque scope keys.
- PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358 and TIA Production #455 remain open/gated.


## Positive authenticated Intake-to-task host journey — PR #2047 (MERGED)

- PR #2047 merged as `8be214eb71d55c185f8cea12054b45d926efad8c`, from exact validated head `8459d999d5b67d85d129df9ae45971cbc3617596`; all five exact-head checks passed.
- Added a positive-path host orchestration test with a persisted-signal fixture, exact Business scope, public-source evidence reference, exact D03 evidence linkage, APPROVED source metadata, VERIFIED D03 evidence, typed payload mapping and valid `AgentTaskEnvelope`.
- The test proves the order: Foundation exact-scope authorization → Intake signal/mappings → D03 provenance/source metadata → evidence read-back → task creation → atomic composition boundary call.
- TIA Agent Runtime and Final Enterprise Batch Acceptance passed. The test uses synthetic ports and a recording subclass of `PostgreSQLD03TaskProvenanceComposition`; it proves host orchestration and exact handoff, not a live PostgreSQL enqueue. The composition's atomic task+plan persistence remains covered by its dedicated PostgreSQL tests.
- No Foundation role/Business grant, real identity provider, provider credential, live data transfer, external model call, or runtime activation was introduced.
- Next: once a trusted Owner context and beneficiary/Business grant exist, add a disposable-PostgreSQL positive host journey using the actual `PostgreSQLAuthenticatedIntakeSignalReader`, `PostgreSQLAuthenticatedD03TaskProvenanceReader`, real task factory and actual `PostgreSQLD03TaskProvenanceComposition`; keep provider transfer disabled.


## Configurable authenticated Intake task factory — PR #2049 (MERGED)

- PR #2049 merged as `58416776727d32a7e16dd1c197983c819246d022`, from exact validated head `e7c763c0907df20b6ff79f845e06cab06779f579`; all six exact-head checks passed.
- Added `AuthenticatedIntakeAgentTaskFactory`, implementing the host task-factory port. It requires explicit role ID, input/output contracts, payload builder, and requested capabilities; it does not infer a role, product, geography, or capability.
- It requires a Foundation TrustedRequestContext with employee identity, a persisted Intake signal in RESEARCH/EVIDENCE_REVIEW, exact Group/Company/Business scope, JSON-safe payload, bounded attempt count and positive deadline. BUSINESS_CONFIDENTIAL is the default classification.
- Task ID and idempotency key are deterministic from signal ID/version, exact request ID and configured role/contract. Payload-builder failures are sanitized.
- Positive host journey now composes the actual task factory with the authenticated Intake host and exact D03 evidence mapping; the recording composition boundary proves the task, mappings, approved sources and issue time are handed off in the correct order.
- The positive host test still uses synthetic readers and a recording subclass of `PostgreSQLD03TaskProvenanceComposition`; it does not prove actual PostgreSQL enqueue. The composition's atomic task+plan persistence remains separately covered by PostgreSQL tests.
- All six exact-head checks passed: TIA Agent Runtime, Final Enterprise Batch Acceptance, W1 D05 Census, DB2-L Census, Project Activity Ledger, Append Event.
- No worker/role is selected for production, no permission grant is created, and no live provider/data transfer or runtime activation occurred.
- Next: compose the actual PostgreSQL Intake signal/mapping readers, D03 provenance reader, Foundation evidence read-back adapter, task factory and PostgreSQL task+plan composition in one disposable-PostgreSQL positive journey. Keep the real identity provider, Owner permission activation/grant and production storage gates separate.


## Authenticated Intake PostgreSQL host enqueue — PR #2051 (MERGED)

- PR #2051 merged as `b22636d8009df356f2db653b9ded11cc03f00fb7` from exact validated head `832fbf9cf5fa93eb4c6c6023dc94c00f83c5e2fc`.
- The test composes `AuthenticatedIntakeTaskHost`, the real `AuthenticatedIntakeAgentTaskFactory`, `PostgreSQLD03TaskProvenanceComposition`, PostgreSQL task storage and immutable provenance-plan storage on the exact shared connection.
- The authenticated host journey exercises exact-scope Foundation authorization, persisted Intake signal and payload mappings, D03 provenance packet, approved source metadata, evidence read-back port, atomic task/plan persistence and idempotent retry. The test's Foundation/D03/evidence readers remain synthetic fixtures; this is not production identity, evidence-storage or permission activation.
- The test initially exposed an assertion reading task-envelope fields from the wrong level of `StoredAgentTask`. The assertion was corrected to read through `.task`; the corrected exact-head PostgreSQL Conformance, Enterprise Batch Acceptance, Census and Append Event checks all passed.
- PR #2050, the preceding handover/checkpoint update for PR #2049, also merged as `e611611c519356c35e4c8264fe0b4bbabed06197`.
- Existing atomicity tests additionally prove that a provenance persistence failure rolls back task insertion, changed immutable plans conflict, mismatched plans are rejected before enqueue, and exact connection identity is enforced.
- No production Foundation identity provider, permission beneficiary grant, production content-store/key custody, live external transfer, provider call, worker assignment, deployment or runtime activation was introduced.
- Next: continue the integrated production-boundary closure, prioritizing concrete Foundation identity/permission wiring and a configured production evidence-storage provider; retain synthetic conformance evidence as such and keep all live activation gated by Owner approval.


## Authenticated Intake host uses persisted PostgreSQL Intake records — PR #2053 (MERGED)

- PR #2053 merged as `a4eba3341517f0863d770dac779018f2129dabeb` from exact validated head `dd863fa133d007fbd959f381ee4658ad8d46b701`.
- The authenticated host PostgreSQL journey now persists the Intake signal through `PostgreSQLIntakeSignalRepository` and immutable per-request payload field mappings through `PostgreSQLIntakePayloadMappingRepository`.
- The host uses the actual `PostgreSQLAuthenticatedIntakeSignalReader` for scope-only lookup, Business-filtered signal detail and typed mapping retrieval. The Intake signal, mapping rows, task row and immutable D03 provenance plan are all exercised against the disposable PostgreSQL database.
- One initial CI failure exposed a test-only identity comparison: the PostgreSQL reader returns a deserialized signal value, not the same in-memory object. The assertion now checks value equality. The corrected exact-head PostgreSQL Conformance, Enterprise Batch Acceptance, DB2-L Census, Append Event and Project Activity Ledger checks passed; a transient Project Activity Ledger HTTP 409 retry was rerun successfully.
- D03 provenance reader, Foundation authorization, request guard and evidence read-back remain synthetic fixtures in this host test. Separate D03/Foundation PostgreSQL adapter tests remain independent evidence; this PR does not claim one fully composed live Foundation+D03+TIA production path.
- No production credential source, Foundation permission activation/beneficiary grant, production object-storage configuration/key custody, live provider transfer, model invocation, worker assignment, deployment or runtime activation was introduced.
- Next: replace the remaining synthetic D03/Foundation/evidence ports in an integrated disposable-PostgreSQL journey where practical; preserve separate database ownership and exact-scope authorization. Production identity, permission beneficiary, storage encryption/retention/key custody and activation remain Owner-controlled gates.


## D03 PostgreSQL service → Foundation evidence byte read-back — PR #2055 (MERGED)

- PR #2055 merged as `e7b5ce8cae6c328d4afb34f1985772e6d3bc98a1` from exact validated head `848e370de19ae7253932fd853a822d0f563346ed`.
- Added a disposable-PostgreSQL D03 application-service journey using the real `PostgreSQLResearchRepository` and real `ResearchIntelligenceApplicationService` lifecycle for source approval, project activation, evidence capture/verification and model-processing read-back.
- The D03 document-storage port in this journey delegates to `FoundationBusinessEvidenceObjectReader`, which validates exact Business scope, Foundation evidence metadata status, stored byte length and SHA-256 before returning bytes.
- The resulting typed D03 receipt is asserted against exact evidence ID/version, Foundation document reference, digest, byte size, Group/Company/Business scope, model-processing purpose, destination class and verifier identity.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Append Event checks passed.
- Important boundary: the D03 repository is actual disposable PostgreSQL; Foundation Business/evidence metadata and content are scoped synthetic fixtures in this specific cross-domain test. Separate Foundation PostgreSQL integration tests independently prove the Foundation metadata repository and evidence registry against PostgreSQL. This PR does not yet compose those two independent PostgreSQL repositories in one end-to-end test.
- No production object store, durable encryption/key custody, retention enforcement, live model/provider call, external transfer, Foundation production identity, permission activation, deployment or runtime activation.
- Next: compose the TIA authenticated D03 reader with the real D03 PostgreSQL application service and Foundation PostgreSQL evidence metadata repository in a single disposable integration journey, while keeping database ownership and connections explicit. Then test out-of-scope/missing/altered evidence and transaction/retry behavior.


## D03 PostgreSQL ↔ Foundation PostgreSQL evidence registry journey — PR #2057 (MERGED)

- PR #2057 merged as `2a190a3f170ebd8450ec46ce3e3bdcf3488f54ea` from exact validated head `414a5dc8f27c09a3ddcf9a5ad129a4355bafca65`.
- One disposable integration journey now uses two distinct PostgreSQL schemas/connections: D03's `PostgreSQLResearchRepository` and Foundation's `PostgreSQLFoundationWorkforceRepository` + `EvidenceRegistryService`.
- The test registers a Business-scoped Foundation evidence object, runs Foundation integrity verification, reads back the exact Foundation metadata, then creates/captures/verifies D03 research evidence referencing the same Foundation evidence_ref and reads the bytes through `FoundationBusinessEvidenceObjectReader`.
- The D03 service returns a typed model-processing read-back receipt; assertions cover exact D03 evidence identity/version, Foundation evidence reference, digest, byte size, verifier identity and exact Group/Company/Business scope.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Append Event checks all passed.
- Boundary: the metadata repositories and registry are actual disposable PostgreSQL integrations, but content bytes use the explicit in-memory reference content store; trusted identity, D03 policy verifier and model-processing transfer authorizer are synthetic test ports. No production object storage, encryption/key custody, retention enforcement, live model/provider call or external transfer is proven.
- Next: compose this Foundation/D03 journey with `PostgreSQLAuthenticatedD03TaskProvenanceReader`, actual TIA request/project-link/evidence repositories and the authenticated Intake host, then test scope denial, missing metadata, altered bytes, source/project version drift and retry semantics. Production identity and storage activation remain gated.


## Authenticated D03 provenance reader backed by TIA PostgreSQL repositories — PR #2062 (MERGED)

- PR #2062 merged as `40689baaa4ae4052ff804cffaa993e908e1938e4` from exact validated head `9164f247ce3cc72a161d8afc206aceb4f11610a8`.
- The authenticated D03 reader integration test now persists Intake signal, exact TradeRequest, immutable request↔D03 project-version link, TIA evidence association and payload mapping using actual TIA PostgreSQL repositories on a dedicated TIA schema/connection.
- The reader composes with the actual D03 PostgreSQL research service and Foundation PostgreSQL evidence registry/read-back integration already established in the test suite. Separate domain schemas/connections remain explicit.
- Added fail-closed assertions for wrong Business, wrong request version and missing request selector. The reader normalizes a missing TradeRequest to its typed `AuthenticatedD03IntakeReaderError` boundary.
- Exact-head PostgreSQL Conformance, Enterprise Batch Acceptance, Census and Append Event checks passed.
- The test's Foundation evidence content bytes and trusted identity/policy/transfer ports remain synthetic/reference fixtures. This does not establish production object storage, live Foundation workforce identity, production permission activation or external model transfer.
- Important remaining integration seam: the authenticated Intake host → D03 reader → Foundation read-back → atomic task/provenance plan is still not one single composed test. The separate authenticated-host PostgreSQL test still uses a synthetic D03 reader; the D03 reader test independently exercises real TIA/D03/Foundation PostgreSQL repositories.
- Existing task+provenance atomicity coverage includes same-connection enforcement, rollback on provenance persistence failure, immutable plan conflict, task-payload mismatch rejection, and host-level idempotent retry. Expand these into one composed journey after the reader seam is wired.
- PR #2061 was closed as superseded; PR #2060 was closed as superseded. PR #2062 is the merged correction and validation record.
- Next: create one disposable cross-domain acceptance journey using actual authenticated Intake host, actual PostgreSQL TIA Intake/request/link/evidence repositories, actual D03 PostgreSQL service/read-back and Foundation PostgreSQL evidence registry; feed the verified provenance into the PostgreSQL task+plan composition. Add wrong-scope, absent/altered bytes, version drift, transaction rollback and idempotent/concurrent retry assertions.
- No production identity provider, permission beneficiary grant, production storage/key custody, live provider transfer, deployment or runtime activation was introduced.


## Concurrent task enqueue + Foundation filesystem evidence restart conformance — PRs #2065–#2066 (MERGED)

- PR #2065 merged after exact-head PostgreSQL Conformance, Enterprise Batch, Census and Append Event checks passed. It adds a two-connection concurrency test for identical immutable Agent Task + provenance-plan enqueue; exactly one task/plan row is persisted and the exact plan reads back. Merge commit: `e8196c3fe30445bb7a5c23a9be3bbfbc9202d03a`.
- PR #2066 merged as `32512c5872b886429814d84ebbd74790740efaeb` from exact validated head `5c50631c5ea434328c7be70857731190f10b84f7`. All exact-head Enterprise Batch, PostgreSQL Conformance, Census and Append Event checks passed.
- The existing composed acceptance journey in `tests/test_research_intelligence_workflows.py` exercises authenticated Intake host → actual TIA PostgreSQL Intake/request/project-link/evidence repositories → actual D03 PostgreSQL service/read-back → actual Foundation PostgreSQL evidence metadata registry → atomic Agent Task + immutable provenance plan. Domain schemas/connections remain separate; trusted Foundation identity/policy/transfer ports are still synthetic.
- PR #2066 changes the separate D03-service → Foundation-PostgreSQL evidence-registry journey's content bytes from the in-memory reference store to `FileSystemEvidenceContentStore`; it registers/verifies Foundation evidence, recreates the adapter, reads exact bytes back and exercises D03 read-back. The fully composed authenticated Intake → task/provenance journey still used the in-memory store at this point. PR #2067 is open to move that full journey to the filesystem adapter and prove restart recovery in the same composed path. Neither PR proves independent backup/restore, multi-host durability or production object storage.
- The filesystem adapter itself uses descriptor-relative POSIX operations, private directory/file modes, scope partitioning and no-follow handling; its declared capabilities explicitly remain encryption_at_rest=false and retention_enforced=false. Production storage selection, encryption/key custody, retention, malware scanning, backup/restore, monitoring and operational recovery remain open/Owner-controlled.
- PR #2066 initially exposed a test syntax error via Census; it was corrected on the same PR. The final exact head passed all required checks before merge.
- Remaining acceptance hardening: explicit missing-file, altered-byte/digest mismatch, wrong-scope, file-loss/corruption and failure-compensation assertions in the fully composed journey; validate adapter close/cleanup and concurrent/idempotent retry at the complete journey level.
- No production identity provider, permission beneficiary grant, live external transfer/model call, provider credential, paid storage, deployment, runtime activation or production gate closure was introduced. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 remain open/gated.


## Authenticated Intake full-journey filesystem evidence restart — PR #2067 (MERGED)

- PR #2067 merged as `a2a6be8f143ba4d453459818555b0e8f7207ecbd` from exact validated head `754027b6cfaae37d3979d9b8c13f834be90ddb5c`.
- The fully composed authenticated Intake → TIA PostgreSQL → D03 PostgreSQL → Foundation PostgreSQL → atomic task/provenance journey now uses `FileSystemEvidenceContentStore`: it registers and integrity-verifies Foundation evidence, closes/recreates the filesystem adapter, asserts exact bytes are recoverable, then performs Foundation evidence read-back through the restarted adapter as part of the authenticated host path.
- Exact-head checks for PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger completed successfully.
- This proves local filesystem persistence across adapter recreation inside the full composed journey. It does not prove production object storage, multi-host durability, independent backup/restore, encryption at rest, retention enforcement, production Foundation identity/policy ports or live model transfer. No credentials, provider spend, live transfer, deployment, runtime activation or production gate change.
- Next: add negative evidence-store assertions to the same composed journey (missing file, altered bytes/digest mismatch, wrong scope, file loss/corruption and failure compensation/idempotent retry), then continue the integrated seven-analysis orchestration/resumption and commercial-report closure. Keep PostgreSQL Agent Runtime `NON_ACTIVATABLE` and all production gates unchanged.


## Full composed Foundation evidence negative conformance — PR #2068 (MERGED)

- PR #2068 merged as `04532ea20200ab8030caf0cbe3aa6517161a9162` from exact validated head `5c8d728a8ae93a500fb86f994ce48b41087bc4f5`.
- The full authenticated Intake → TIA PostgreSQL → D03 PostgreSQL → Foundation PostgreSQL → task/provenance journey now tests wrong-Business scope rejection, missing evidence object, altered bytes/digest mismatch and typed read-back failure.
- The authenticated host is also tested to refuse task enqueue while Foundation evidence is missing (no task row created), then accept a retry using the same deterministic task identity after the exact original bytes are restored.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed. The PostgreSQL run included 759 passed tests; one initial assertion expectation was corrected to account for the intentionally exercised failed and successful authorization attempts, and the rerun passed.
- Boundary remains local filesystem storage with synthetic identity/policy ports. No production object storage, multi-host durability, independent backup/restore, encryption/retention, production Foundation identity or live model transfer is established.

## Operational input provenance/reporting extension — PR #2069 (OPEN)

- PR #2069: `tia/operational-input-provenance-and-reporting`, current head `5cb07265eaf0727c4532991a4cab86bdf0612979`.
- Adds typed input origin and appraisal state, source/evidence references, distinct source publication/observation/collection/validity times, narrative confidence notes and explicit assumption rationale to immutable operational assessment inputs.
- Metadata participates in module-local fingerprints, persists in the existing JSON record (no new table/migration), and is exposed through the authenticated assessment API and unified report. Legacy records default to `unclassified/unassessed` without inferred provenance.
- Confidence remains narrative rather than a numeric score. A recorded verification state/reference is not proof of D03 policy approval, evidence integrity, independent corroboration, source permission or legal clearance.
- Exact-head CI pending. Do not merge until all required checks pass.
- Next: complete PR #2069 validation, then continue operational report open-item/resumption and composed PostgreSQL API acceptance. Production gates and runtime activation remain unchanged.


## Operational input provenance/reporting extension — PR #2069 (MERGED)

- PR #2069 merged as `6113cbdd78cf7cc826cfab902f6134d39518d7d5` from exact validated head `f8516d917e5aab0a654fa19803fcbef9a5811f72`.
- Immutable operational inputs now preserve declared origin (`unclassified`, `source_stated`, `owner_provided`, `analyst_assumption`), appraisal state (`unassessed`, `verified`, `unverified`, `conflicting`, `stale`, `not_found`, `inaccessible`, `not_stated`), source/evidence references, publication/observation/collection/validity times, narrative confidence note and explicit assumption rationale.
- Metadata is persisted in the existing JSON assessment record, exposed through authenticated assessment API and unified report, and included in module-local fingerprints. A metadata change re-runs only modules consuming that input; unchanged module results carry forward.
- Backward compatibility: historical JSON lacking the new fields reads with `unclassified/unassessed` defaults. No new table or migration.
- Exact-head PostgreSQL Conformance, TIA Operational Acceptance, Final Enterprise Batch Acceptance, W1 D05 AST Census, DB2-L AST Census and Project Activity Ledger all passed.
- Safety boundary: `confidence_note` is narrative, not a numeric confidence score. A recorded verification label/reference does not prove D03 policy approval, evidence integrity, independent corroboration, source rights or legal clearance. No live source retrieval/transfer, provider activation, spend, credentials, deployment or production gate change.
- Next integrated work: verify report resumption/open-item behavior for changes limited to one module and ensure report history points to the exact assessment version and provenance snapshot; then strengthen composed PostgreSQL authenticated API acceptance. Production readiness gates remain open.


## Operational provenance-only resumption and report open-item recomputation — PR #2070 (MERGED)

- PR #2070 merged as `18dbed67e0a6d95af8e854724faa54e59403f686` from exact validated head `648c56b66348cdbfc5877c29b81c2c1d457eb38e`.
- Authenticated API acceptance now exercises four immutable operational assessment versions: initial shipping/tax, changed cargo quantity, provenance-only re-appraisal with unchanged quantity, then tax-only completion.
- Provenance-only change advances the assessment version and changes only `SHIPPING_FEASIBILITY`; then adding only tax-required inputs changes only `TAX` to `REVIEW_REQUIRED` while shipping readiness carries forward.
- Unified report retains all four exact assessment versions and their provenance snapshots, and recomputes open items from the latest assessment (no stale tax-incomplete open item remains after the tax module becomes review-required).
- Exact-head TIA Operational Acceptance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed.
- This proves the authenticated API test harness and SQLite reference adapter behavior. PostgreSQL persisted provenance/reporting remains covered by the separate PostgreSQL request-to-report vertical-slice acceptance; this PR does not claim a production authenticated PostgreSQL HTTP host.

## Current next focus

- Add a composed authenticated PostgreSQL API/application acceptance journey that binds request, assessment, report and audit on one caller-owned connection, with exact Business-scope isolation and immutable assessment/report snapshots.
- Continue production-boundary closure separately: concrete Foundation identity/permission integration, authoritative evidence storage and backup/restore, D03 policy verifier and recovery/operational acceptance. No live sources, external transfer, provider spend, credentials, deployment or production gate changes.


## Authenticated PostgreSQL request → assessment → report API journey — PR #2071 (MERGED)

- PR #2071 merged as `223fe5604e806a48bbf892ba8f15a7e15fb6f065` from exact validated head `b9ca14eca7f867ad3bbcab8faf499a98c3fe8007`.
- Added a composed HTTP journey using `build_postgres_tia_composition` and the actual PostgreSQL TIA repositories: idempotent request creation, authenticated operational assessment with source/appraisal metadata, report generation, PostgreSQL read-back, and exact Business-scope denial.
- The test asserts the TIA repositories share the same caller-owned PostgreSQL connection and that request/assessment/report audit append calls are invoked.
- Exact-head PostgreSQL Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed.
- Critical boundary: Foundation identity/session, authorization and audit append are a narrow synthetic test adapter. This proves the TIA API/composition and PostgreSQL persistence path, not production Foundation identity, live permission policy, persisted Foundation audit or positive production RLS acceptance. No production runtime activation.

## Current next work

- Inspect whether TIA production composition can use the real Foundation PostgreSQL identity/authorization and audit stores without a parallel connection or split transaction; map the remaining concrete ports and add a fail-closed production composition factory only when real providers are available.
- Continue authoritative evidence object storage/restore and D03 policy verifier closure; preserve current synthetic/local filesystem limits.
- Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Real Foundation PostgreSQL identity/session/authorization + TIA API composition — PR #2072 (MERGED)

- PR #2072 merged as `a39c66cd6bde1884e7a436badf14f7716b7c033b` from exact validated head `f30d7a0b712faf9e74e15d365eb0c2fb38d3e3b7`.
- Added an integration journey using the actual `FoundationApplication`, `PostgreSQLFoundationWorkforceRepository`, PostgreSQL identity/session/authorization stores, a synthetic scoped human principal, exact Business assignment, three TIA permissions and a CSRF-bound session.
- Exercises authenticated request creation, operational assessment, report generation, cross-Business denial, TIA persisted read-back and Foundation audit read-back. Asserts shared caller-owned PostgreSQL connection and persisted identity session.
- Fixed `PostgreSQLIdentitySessionStore` read transaction ownership: standalone reads own their transaction; reads join a caller-owned transaction.
- Exact-head checks all passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger.
- Boundary: this is a synthetic integration fixture against real Foundation PostgreSQL stores, not production credentials/identity or a live production policy activation. It does not establish production permission configuration, independent acceptance, live source transfer, external provider use, deployment or production readiness.

## Current next focus

- Extend the composed Foundation/TIA journey from the proven shared-connection path into explicit transaction-boundary and failure-atomicity assertions (rollback behavior, audit failure, retry/idempotency and session revocation) without weakening fail-closed behavior.
- Then complete the seven-analysis orchestration/resumption and unified commercial-report path over PostgreSQL, preserving independent selection, module-local recalculation, provenance snapshots and missing-data states.
- Continue concrete production-boundary closure separately: authoritative evidence object storage/backup/restore, D03 production policy verifier, Foundation production identity/permission configuration, independent witness/failure-domain proof and operational recovery acceptance. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## Foundation/TIA PostgreSQL audit-failure atomic rollback — PR #2073 (MERGED)

- PR #2073 merged as `283d527a15d2882c99c46cfde07e16162fcb0ed7` from exact validated head `b72c70e59707c17780b3c0813915bf5022149a86`.
- Added failure injection at the real `PostgreSQLFoundationWorkforceRepository.append_audit` boundary for `tia.request.create` in the composed Foundation/TIA PostgreSQL API journey.
- Verified that the request row is absent after the Foundation action-audit append raises, establishing rollback of the protected TIA write in the shared caller-owned PostgreSQL transaction. The test explicitly commits its verification read before subsequent standalone scoped authorization; no authorization policy was relaxed.
- Exact-head required checks all passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance Tests, TIA DB2-L AST Census and Project Activity Ledger.
- Boundary: disposable PostgreSQL and synthetic scoped Foundation identity/permissions. This is transaction-atomicity conformance, not production identity/configuration, independent audit acceptance, live delivery or production readiness.

## Next integrated focus — operational assessment/report recomputation

- Existing service/repository conformance already covers same-input idempotency, concurrent version creation, version ordering and preservation of unchanged module results. Extend the composed PostgreSQL/API/report journey to prove that a changed input creates the next immutable assessment version, the report includes ordered assessment history and updated latest-state missing items, and an unchanged-input retry creates no duplicate version.
- Preserve current readiness-only semantics: the seven modules do not yet perform authoritative live calculations. Do not infer tariffs, taxes, freight, insurance, licensing or customs clearance. Recompute only affected module outputs when real calculators are introduced.
- Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 70. PostgreSQL operational assessment resumption acceptance — PR #2075 (MERGED)

- PR #2075 merged as `750d4ff9e11a53aad1e2c408e24553f5793a9c51` from exact validated head `d6b2d8324d5cb62e5d80c96703e71b57bd97d7a8`.
- Extended the composed real Foundation PostgreSQL + TIA authenticated API journey to cover operational assessment resumption and report history.
- Initial assessment persists as version 1. Repeating identical inputs returns `reused=true`, the same assessment identity/version and no changed modules; no duplicate version is created.
- Changing only `cargo_quantity` to `750 MT` creates version 2 with `changed_modules=["shipping_feasibility"]`; unchanged TAX output is carried forward exactly.
- The unified report includes both immutable assessment identities/versions and the two cargo-input provenance snapshots; PostgreSQL read-back confirms version 2 is latest.
- Exact-head required checks all passed: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance Tests, DB2-L AST Census and Project Activity Ledger.
- This proves persisted output reuse/carry-forward and version/report behavior for the current readiness engine. It does not prove that future expensive calculators execute only one module internally; the current engine still computes readiness results globally before preserving unchanged prior outputs.
- No live tariffs, taxes, freight, insurance, customs or licensing calculations/data are introduced. Production Foundation identity/policy activation, live sources, deployment and production gates remain separate.

### Next integrated work

1. Extend the same composed PostgreSQL journey with tax-only input completion and assert only TAX is marked changed, unchanged shipping output is carried forward, and latest report open-items are recomputed without stale missing-data entries.
2. Review the full seven-module orchestration/report path for independent selection, partial completion, source freshness/expiry and selective resumption; preserve readiness-only semantics and never invent commercial/regulatory values.
3. Keep W0/W1, DB2-L #1358, TIA Production #455 and Group shared engine #521 open/gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`. No production activation, deployment, external transfer or paid provider use without Owner approval.


## 71. TAX-only PostgreSQL resumption and report open-item acceptance — PR #2077 (MERGED)

- PR #2077 merged as `8ce2bd786623c5a08065097b7cf51bf74115fef8` from exact validated head `f684c82aec745dc47605386d8b3ab881f07a8774`.
- Exact-head required checks all passed: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance Tests, DB2-L AST Census and Project Activity Ledger.
- Extended the composed real Foundation PostgreSQL + authenticated TIA PostgreSQL API journey beyond the cargo-only version-2 change: adding only the TAX-specific required input set creates immutable version 3 and reports `changed_modules=["tax"]`.
- The version-3 shipping result is asserted byte-for-byte/equality unchanged from version 2. TAX moves from `INCOMPLETE` to `REVIEW_REQUIRED`; synthetic evidence/review references are fixtures only and do not constitute tax calculation, authority evidence or professional review.
- Report retains all three immutable assessment versions and cargo provenance snapshots. The latest open-items section removes the stale TAX-incomplete item and replaces it with the qualified-review requirement; historical v1/v2 snapshots retain their original status.
- This proves persisted output carry-forward, changed-module classification, assessment history and latest report open-item recomputation for the current readiness engine. It does not prove future expensive calculators execute only the changed module internally; current readiness computation remains global before unchanged outputs are replaced by prior results.
- No authoritative rates, liability, tariffs, taxes, customs decisions, freight/insurance prices or live external inputs were introduced.

### Next integrated work

1. Inspect seven-module request selection and dependency/readiness contracts together; add composed tests for selecting one module independently and preserving unselected module state, where current API semantics support it.
2. Add partial-input and later-completion coverage across distinct modules without inventing values; verify only affected outputs advance and latest report open items refresh while history remains immutable.
3. Review source freshness/expiry and provenance continuity across reassessment/report. Preserve explicit REVIEW_REQUIRED/INCOMPLETE states and do not turn synthetic readiness into commercial or regulatory approval.
4. Continue production boundary work separately: Foundation production identity/policy activation, authoritative evidence/object storage and restore evidence, D03/EC-08 typed audit and witness acceptance, and gated production runtime remain open.


## 72. Operational evidence freshness gate and expiry-boundary resumption — PRs #2079/#2080 (MERGED)

- PR #2079 merged as `28c084653234ce7159ab149898ed369041ba3ab2`. It adds `STALE_INPUTS`, detects explicit STALE appraisal and elapsed `valid_until`, persists stale keys compatibly, exposes them in API/report and refreshes latest report open items.
- PR #2080 merged as `f615ab32e5fb945102cfd71f7c8d6ca6eaf0506d`. It closes a time-boundary idempotency gap: module fingerprints include the derived expired/not-expired state for selected-module inputs. Advancing assessment time before expiry still reuses the prior version; crossing expiry creates one new immutable version and changes only the affected module; later post-expiry retries reuse that new version.
- PR #2080 regression test asserts a cargo-quantity validity boundary: version 1 remains reusable before expiry; at expiry version 2 is created with SHIPPING_FEASIBILITY=`STALE_INPUTS`, while LANDED_COST is carried forward unchanged; a later retry reuses version 2.
- Exact-head checks for PR #2080 all passed: TIA PostgreSQL Persistence Conformance, TIA Operational Acceptance, Final Enterprise Batch Acceptance, DB2-L AST Census, W1 D05 AST Audit Producer Census and Project Activity Ledger.
- Expiry fingerprinting is scoped to keys required by selected modules; unselected module inputs do not force freshness timestamp parsing or affect selected-module idempotency.
- Boundary: `valid_until` and STALE appraisal are local declared metadata. No authoritative source refresh, independent freshness verification, external data retrieval, tariff/tax/freight/insurance calculation or regulatory decision is provided.
- Next integrated work: complete composed seven-module independent-selection/partial-completion acceptance, confirm module-local execution boundaries and latest report open-item recomputation. Keep production Foundation/D03/evidence/witness and release gates open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 73. PostgreSQL single-module selection and partial-completion acceptance — PR #2081 (MERGED)

- PR #2081 merged as `21e0949e0a2b89b1f1f235ac02ed63db00c71d57`.
- Added a disposable PostgreSQL acceptance journey with only SHIPPING_FEASIBILITY selected. All six other modules remain `NOT_SELECTED` and do not become blockers.
- First submission contains only origin port and cargo quantity; SHIPPING_FEASIBILITY is `INCOMPLETE` and the report exposes its missing-input open item. Supplying the remaining shipping inputs creates immutable assessment version 2 with only `shipping_feasibility` changed and status `READY_FOR_ANALYST`; all six unselected modules remain `NOT_SELECTED`.
- The latest report removes the obsolete shipping-incomplete open item while retaining both historical assessment versions/statuses. PostgreSQL read-back confirms ordered versions 2 and 1.
- Exact-head checks passed: TIA PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger. The changed test-only path did not trigger separate TIA Operational Acceptance or W1 D05 workflows.
- Boundary: synthetic local readiness inputs only. `READY_FOR_ANALYST` is not carrier confirmation, live freight feasibility, regulatory clearance or a commercial approval.
- Next: inspect whether authenticated request lifecycle supports a safe versioned change to selected modules; if not, preserve selection as immutable per request and make explicit how a new analysis selection is initiated. Continue seven-module cross-module partial-completion and report tests without inventing inputs.


## 74. Seven-module independent PostgreSQL resumption — PR #2082 (MERGED)

- PR #2082 merged to `main` as `e00d1edf10ed5959562e466157ade13d23a797a1` from exact validated head `e143c0ea995f4f4134656785590757ee1e8eb18c`.
- Added a composed PostgreSQL request-to-report acceptance journey with all seven operational modules selected and explicit synthetic values for every required input.
- Initial readiness boundary: SHIPPING_FEASIBILITY, LANDED_COST, PROFITABILITY and FREIGHT_INSURANCE are `READY_FOR_ANALYST`; LICENSING_COMPLIANCE, CUSTOMS_TRADE and TAX are `REVIEW_REQUIRED`. No legal, customs or tax clearance is implied.
- Sequentially changing one module-exclusive input for each of the seven modules creates immutable assessment versions 2–8. Each version reports exactly the affected module in `changed_modules`; all six unaffected result records are carried forward unchanged.
- PostgreSQL history read-back verifies versions 8 through 1. The latest persisted report includes all seven current statuses and the explicit no-clearance limitation.
- Exact-head PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger all passed. The two long-running workflows completed successfully before merge.
- Boundary: synthetic readiness/orchestration and persistence only—not live commercial calculations, authoritative source evidence, regulatory outcomes, freight quotes, taxes, duties or commercial decisions. The current engine still computes readiness globally before carrying unchanged results forward; module-local execution avoidance for future expensive calculators is not yet implemented or proven.
- Request module selection remains immutable within a request; no selection mutation route or permission expansion was introduced.

### Next integrated execution

1. Move from readiness-only orchestration toward a unified commercial-report contract that exposes per-module status, provenance, dependencies, missing-data impact and explicit limitations without fabricating missing prices, tariffs, taxes, freight or insurance.
2. Define dependency edges and invalidation rules between analyses (for example landed cost → profitability) and prove that a changed upstream input marks only genuinely dependent outputs for recalculation while independent analyses remain reusable.
3. Keep report history immutable and derive latest open items from the latest assessment; preserve historical status/provenance snapshots.
4. Implement true module-local calculator dispatch when calculators exist; do not mistake global readiness evaluation plus result carry-forward for compute isolation.
5. Keep Foundation production identity/permissions, authoritative evidence storage/restore, D03 policy verifier, EC-08 typed audit/witness and recovery/production gates open. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no live provider, external transfer, deployment or release is authorized.


## 75. Dependency-aware operational analysis invalidation — PR #2084 (MERGED)

- PR #2084 merged to `main` as `3043165561486664dc646f80419a966e83e0cb8e` from exact validated head `36d64867e9ab402890c44c5b92329e243c65b35e`.
- Adds an explicit conservative dependency graph: selected PROFITABILITY depends on selected LANDED_COST. Dependent fingerprints include upstream fingerprints, with cycle detection.
- A change to landed-cost inputs/provenance/freshness invalidates LANDED_COST and PROFITABILITY; a selling-price-only change invalidates PROFITABILITY only. SHIPPING_FEASIBILITY remains reusable.
- The composed PostgreSQL seven-module journey was updated to assert this dependency behavior.
- Exact-head checks passed: TIA Operational Acceptance, W1 D05 AST Census, TIA DB2-L AST Census, TIA PostgreSQL Persistence Conformance and Final Enterprise Batch Acceptance. Project Activity Ledger initially hit a GitHub 409 followed by transient GitHub HTML/502 response; the failed job was rerun and then passed before merge.
- Boundary: invalidation metadata/readiness only. No live calculator or module-local execution avoidance is proven; engine still computes readiness globally before carry-forward. Only the landed-cost → profitability edge is declared; no other cross-module edges inferred.

### Next integrated execution

1. Extend the report with a concise latest-state operational summary: each selected module's status, missing/stale inputs, qualified-review requirement, and source/provenance references; preserve full assessment history separately.
2. Make dependency impact explicit in the report: show that upstream changes can invalidate downstream readiness and identify the declared edge, without implying numeric recalculation.
3. Ensure open items are derived from the latest assessment only while prior reports/assessments remain immutable historical snapshots.
4. Add focused report tests for incomplete→completed and stale-input transitions, including removal of obsolete open items from the latest report.
5. Keep the dependency graph conservative; only add edges when a domain contract explicitly establishes them.
6. Production Foundation identity/permissions, authoritative evidence storage/restore, D03 policy verifier, EC-08 typed audit/witness and recovery gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 76. Latest operational state in commercial report — PR #2086 (MERGED)

- PR #2086 merged to `main` as `0701490f4db010ab42375d954d5fbf865ac61dce` from exact validated head `13bd42e80e3e128f7ac18e7d543df1e10deda071`.
- Adds report section `7B. Latest Operational State & Dependency Impact`, separate from the existing operational assessment history section.
- Latest-state summary reports selected modules only, their status, missing and stale inputs, qualified-review requirement, and supplied input origin, verification state, source reference and evidence references.
- When both LANDED_COST and PROFITABILITY are selected, the report states the explicit dependency and explains readiness invalidation without claiming numeric recalculation.
- Focused report test covers selected module statuses, provenance fields and dependency disclosure.
- Exact-head CI passed: TIA Operational Acceptance (run 405), TIA PostgreSQL Persistence Conformance (707), TIA DB2-L AST Census (803), W1 D05 AST Audit Producer Census (906), Project Activity Ledger (21382), Final Enterprise Batch Acceptance (4899).
- Initial run exposed a missing `dataclasses.replace` test import; fixed on branch, and all six workflows passed on the final exact head before merge.
- Boundary: report summary is a projection of stored assessments and input metadata, not a calculator, live source verifier or qualified professional approval. Existing assessment history remains separately preserved.

### Next integrated execution

1. Add regression coverage proving latest open items are recalculated from the latest assessment only, while historical report/assessment versions remain unchanged.
2. Add stale-input transition coverage: stale source becomes visible in latest status/open items, and a later refreshed input clears only the current stale condition without rewriting history.
3. Verify partial completion and affected-module-only updates remain consistent with dependency-aware invalidation and latest report projection.
4. Keep the only declared cross-module edge as LANDED_COST → PROFITABILITY until a further dependency is explicitly justified.
5. Continue to distinguish readiness from numeric analysis, external verification, and qualified clearance. Production gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 77. Latest open-item refresh with immutable report history — PR #2088 (MERGED)

- PR #2088 merged to `main` as `2970d33af77cf5fc97e7b706247e64bdbc9cb6a1` from exact validated head `30cb380e1c410fcd3b1cb74d7e986febb1438d61`.
- Added a composed reporting-service regression: selected SHIPPING_FEASIBILITY begins INCOMPLETE with missing `cargo_quantity`; supplying that input creates assessment v2, marks only Shipping changed and reaches `READY_FOR_ANALYST`.
- First report retains the missing-quantity open item and its original generated timestamp. Second report clears that obsolete operational open item. Operational history reads back versions 2 and 1.
- Exact-head workflows passed: TIA Operational Acceptance (406), TIA DB2-L AST Census (804), Project Activity Ledger (21395), Final Enterprise Batch Acceptance (4901).
- This is a synthetic readiness/report-history regression. It does not prove carrier confirmation, numeric shipping calculation, module-local expensive calculator dispatch or production readiness.

### Next integrated execution

1. Add a stale-input refresh journey: v1 carries an expired input and stale open item; a later refreshed input creates a new immutable assessment and clears only the latest stale condition.
2. Verify unrelated selected modules remain carried forward when only the expired input's module changes; verify dependency fan-out where the changed module is an explicit upstream dependency.
3. Keep prior report snapshots immutable and preserve exact source/verification/provenance snapshots for each assessment version.
4. Continue with real calculator dispatch only when concrete calculators exist; do not treat readiness status as a calculated result.
5. Production identity/permissions, D03 authoritative evidence/policy, EC-08 typed audit/witness, restore/failover evidence and runtime activation remain gated; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 78. Stale-input refresh and report-history acceptance — PR #2090 (MERGED)

- PR #2090 merged to `main` as `23a175a37b350044ce24617279df7eb33bf02395` from exact validated head `28eb5a592719f5cf4f440bc2f2f6914f6aeb393c`.
- Composed reporting regression starts with expired `cargo_quantity`, confirms SHIPPING_FEASIBILITY is `STALE_INPUTS`, and projects the stale field into the first report's open items.
- A refreshed `cargo_quantity` with a future `valid_until` creates assessment v2, changes only Shipping, returns `READY_FOR_ANALYST`, and clears the stale item from the latest report while the first report and both immutable assessment versions remain intact.
- The first CI run exposed a test assertion that assumed the input tuple's last element was cargo_quantity. The assertion now locates the input by key; no production codec defect was found.
- Exact-head workflows passed: TIA Operational Acceptance (408), TIA DB2-L AST Census (806), Project Activity Ledger (21416), Final Enterprise Batch Acceptance (4904). The operational acceptance suite passed after the correction; enterprise batch and all required workflows passed on the same final head.
- Synthetic freshness/readiness only: no external source refresh, carrier confirmation, numeric calculation, or production readiness is claimed.

### Closeout and next major package

The current readiness/orchestration/reporting sub-scope is closed for the covered behavior: module-local readiness, explicit LANDED_COST → PROFITABILITY invalidation, affected-module carry-forward, latest-state reporting, stale/open-item refresh, and immutable assessment/report history have regression coverage. Do not continue adding isolated cosmetic tests here.

Next major package: move from readiness-only orchestration to the Operational Calculation Engine. Establish typed calculator contracts and deterministic calculation execution for modules whose inputs and formulas are explicit (starting with landed cost and profitability), preserve missing-input and qualified-review gates, and keep shipping, customs, licensing, freight/insurance and tax outputs explicitly non-calculated until authoritative data and domain rules exist. Build one composed acceptance journey across request → input provenance → dependency-aware calculation → persisted versions → unified report. Do not invent tariffs, taxes, freight premiums, insurance rates, customs decisions, or legal clearance.

Production Foundation identity/permission setup, authoritative D03/evidence integration, EC-08 typed audit/witness acceptance, independent durability/restore/failover evidence and runtime activation remain separate blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 79. Persisted Landed Cost → Profitability calculation integration — PR #2093 (MERGED)

- PR #2093 merged to `main` as `af9c1a6984ae020215d9d88b11cbc21006172b67` from exact validated head `b02c5d275445394e26a616a5d60daa00e0396e6d`.
- The operational Profitability guard now requires the linked stored Landed Cost analysis to be Business/request/scope exact, ranking-complete, and to contain per-offer landed-cost and gross-margin outputs in one base currency.
- When selling inputs are supplied, operational selling price, currency and FX must exactly match every persisted scenario snapshot. Missing required readiness inputs remain `INCOMPLETE`; a supplied unknown, mismatched, incomplete or conflicting reference fails closed.
- The unified report adds section `7C. Persisted Landed Cost & Profitability Outputs`, projecting only a persisted, exact-scope linked analysis whose calculated outputs are present. It displays per-tonne landed cost, gross margin, gross-margin percentage, assumptions and excluded costs.
- Added acceptance coverage for selling-term mismatch, persisted output reporting, and a composed PostgreSQL journey that persists an offer and Landed Cost analysis, validates Profitability readiness against the stored analysis, generates the report and reads assessment/report state back from PostgreSQL.
- Exact-head checks on `b02c5d275445394e26a616a5d60daa00e0396e6d` passed: PostgreSQL Conformance (run 51724490529), Final Enterprise Batch Acceptance (run 51724490624), TIA Operational Acceptance, DB2-L Census, W1 D05 Census and Project Activity Ledger.
- The first test pass identified fixture and test-contract issues; these were corrected on the same branch without weakening production validation. Final exact-head CI was green before merge.
- Calculation boundary: reuses the existing deterministic Decimal Landed Cost calculator and its stored per-tonne gross-margin result. It does not implement new tariff, tax, freight, insurance, FX or regulatory calculations. It does not project total-deal profit because the persisted contract does not establish the saleable-quantity unit or all commercial deductions. Readiness is not professional approval.
- This is a calculation integration and report projection milestone, not proof of complete seven-module numeric execution or production readiness.

### Next integrated execution

1. Establish a typed, versioned calculator-result contract and module-local dispatch so only changed modules and declared dependents execute calculations; keep independent module results reusable.
2. Add deterministic calculation versioning, provenance and immutable result history linked to exact request, Business, scope, input fingerprint and calculator version.
3. Expand profitability only after saleable quantity units, currency normalization, included/excluded cost treatment and any required deductions are explicitly represented; otherwise retain per-tonne outputs and a clear limitation.
4. Keep shipping, customs, licensing, freight/insurance and tax explicitly non-calculated until their authoritative data and domain formulas are established.
5. Preserve exact-scope fail-closed validation, source freshness and historical report immutability.
6. Production Foundation identity/permissions, authoritative D03/evidence storage and policy verification, EC-08 typed audit/witness, independent durability/restore/failover evidence and runtime activation remain blocking gates. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; no live provider, external transfer, deployment or release is authorized.


## 80. D03 byte-read receipt preservation and fail-closed identity guards — PRs #2110/#2111 (MERGED)

- PR #2110 merged to `main` as `f25587dde01c648e9dfe2c327655c1fa990aa433`. Added negative Foundation read-back coverage for a wrong evidence reference and stale/replaced registry metadata digest. Both verification and byte read-back fail closed.
- PR #2110 exact-head CI passed: Project Activity Ledger push/PR, DB2-L AST Census, PostgreSQL Persistence Conformance run `51778263415`, and Final Enterprise Batch run `51778263427`.
- PR #2111 merged to `main` as `e69862c8dcff48c04d631eb1ce675ada9c496fde` from exact validated head `bb4ad514521c7049d5f113d4b7ab2b78a3e68abd`.
- The authenticated PostgreSQL Intake-to-D03 provenance reader now exposes `read_evidence_readback_receipts()`, returning the exact immutable D03 integrity receipts instead of discarding them behind a boolean. The compatibility `verify_evidence_readback()` delegates to this typed method.
- Receipt coverage is fail-closed for duplicate or incomplete evidence sets, exact packet project/scope drift, changed evidence version/source version/document reference/content digest, and mismatched receipt scope. Returned receipts are deterministically ordered by evidence ID and preserve byte size, storage verifier, verification reference, policy reference and transfer authorization reference.
- Added tests for exact receipt identity preservation, digest drift and incomplete receipt sets. Exact-head CI passed: Project Activity Ledger push run `51778702264` and PR run `51778723965`; DB2-L Census `51778723972`; W1 D05 Census `51778724006`; Final Enterprise Batch `51778724032`.
- These receipts prove only the D03 authorized byte-read contract for the exact evidence snapshot. They do not prove original source authenticity, independent witness durability, legal truth, production object storage, or permission to invoke an external model. No live provider invocation or external transfer occurred.

### Next integrated execution

1. Carry exact D03 receipt identity forward into the TIA calculation/report provenance chain; do not reduce a successful read-back to a boolean or infer receipt identity from a TIA EvidenceItem ID.
2. Bind TIA EvidenceItem → exact D03 evidence ID/version → document reference/digest/size → verification/policy/transfer references, with exact Business/project/source scope and source-version checks.
3. Compose that receipt binding with the existing immutable OfferFactEvidenceLink / AnalysisInputEvidenceLink and AnalysisInputProvenance fingerprints so mapping or receipt changes invalidate only the affected calculation and declared dependents.
4. Add end-to-end positive and adversarial tests: missing receipt, duplicate receipt, wrong evidence ID/version, wrong project/Business, digest/size drift, stale approved source version, and mapping-to-input value mismatch. All invalid cases fail closed; SOURCE_STATED remains distinct from VERIFIED.
5. Keep production source-policy verifier, independent evidence authenticity, production object storage/key custody/retention, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open. PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 81. Exact TIA ↔ D03 byte-read receipt binding contract — PR #2113 (MERGED)

- PR #2113 merged to `main` as `2b59c338f0148547230f0a0846ae2b5be29c836c` from exact validated head `0b24237609a94b5187e492e96bb07546debc3980`.
- Added immutable consumer-side `TIAEvidenceD03ReceiptBinding` and builder. It explicitly preserves separate TIA EvidenceItem and D03 ResearchEvidence identities and binds them only through exact byte-for-byte source URL, exact Business scope, D03 evidence ID/version, exact current approved source record version and typed byte-read receipt.
- Binding snapshot preserves D03 evidence status and source-version label separately from the current approved source record version, plus project/source, document reference, digest, byte size, storage verifier, verification/policy/transfer references and verified timestamp.
- Adversarial tests reject source URL drift, cross-Business receipt, D03 evidence-version drift, digest/document-reference mismatch and stale approved-source version.
- Exact-head CI passed: Project Activity Ledger push `51779248249`, PR `51779261997`; DB2-L Census `51779262029`; W1 D05 Census `51779262004`; TIA Operational Acceptance `51779262146`; Final Enterprise Batch `51779262037`.
- This is a pure consumer-side binding contract, not yet persisted into commercial analysis/report snapshots. It does not copy evidence bytes or replace D03 as the evidence system of record. It does not establish source authenticity, legal truth, or claim approval. No database migration, live retrieval/transfer, model call, production activation, deployment or release.

### Next integrated execution

1. Add a trusted TIA application port that can obtain/verify the binding from the authenticated D03 receipt path; caller-supplied receipt objects or IDs alone must never be accepted as proof.
2. Persist immutable binding records with exact TIA EvidenceItem, D03 evidence/version, approved source version and receipt identities, with Business-scoped reads and append-only semantics.
3. Attach binding references to matching SOURCE_STATED AnalysisInputProvenance only after exact Offer/Input mapping and current approved-source/readback checks; assumptions and UNKNOWN inputs must not acquire D03 receipt refs.
4. Include binding refs in calculation fingerprints and immutable commercial analysis snapshots/codecs; expose them in report section 7C and history without upgrading SOURCE_STATED to VERIFIED.
5. Add PostgreSQL composed acceptance across D03 receipt → binding persistence → calculation provenance → report, with rollback on audit/binding failure and adversarial missing/duplicate/stale/cross-scope/digest/value mismatch.
6. Keep D03 as canonical owner of evidence bytes and policy. Production source authenticity, object storage/key custody/retention, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates remain open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 82. PostgreSQL D03 receipt binding persistence and calculation provenance — PR #2115 (MERGED)

- PR #2115 merged to `main` as `3f7f58be23f7766e288d3e516aa9eb8a2617e0d3` from exact validated head `b86eb8c5d2d0d589fe3526efae1061a94ea6d897`.
- Added immutable `TIAEvidenceD03ReceiptBinding` persistence with SQLite reference and PostgreSQL adapters. The PostgreSQL component migration creates a Business-scoped table and adds RLS through additive business-security migration v4; existing v1-v3 checksums remain unchanged.
- Composed `PostgreSQLTIAEvidenceD03ReceiptBindingRepository` on the exact caller-owned TIA/Foundation PostgreSQL connection and exposed the repository to `TIAApplication`. Repository API is append-only and offers exact Business-scoped reads; no repository update/delete operation exists.
- Added `d03_receipt_binding_refs` to `AnalysisInputProvenance`, preserving the refs through the commercial-analysis codec, API read projection, report section 7C and calculation fingerprints. When no D03 refs exist, historical fingerprint serialization remains unchanged. Legacy analysis snapshots decode with an empty tuple.
- D03 binding refs are restricted to SOURCE_STATED provenance and require exact TIA evidence IDs plus reviewed calculation-input mapping refs. Assumptions and UNKNOWN/NOT_APPLICABLE inputs cannot claim byte-read bindings.
- The authenticated analysis boundary explicitly discards caller-supplied D03 binding refs. No trusted write/read-back application operation is included yet; therefore the new persistence and provenance contract is ready for the next trusted integration, not evidence that live analysis now acquires D03 receipts.
- Exact-head checks all passed on `b86eb8c5d2d0d589fe3526efae1061a94ea6d897`: Project Activity Ledger push `51781292830` and PR `51781298863`; TIA Operational Acceptance `51781298928`; PostgreSQL Persistence Conformance `51781298871`; Final Enterprise Batch Acceptance `51781298868`; Owner Dashboard Web Build `51781298913`; Owner Dashboard Playwright E2E `51781298866`; DB2-L AST Census `51781298870`; W1 D05 AST Census `51781298874`.
- PostgreSQL adapter conformance proves schema migration, exact Business-scoped read-back, append-only repository semantics, immutable version history and caller-owned transaction behavior. It is not production database deployment or production durability acceptance.
- This package stores only references/metadata; it does not copy D03 evidence bytes. A byte-read receipt proves scoped object read-back integrity, not source authenticity, legal truth, claim approval or permission for an external model call. No live model/provider call, external transfer, deployment, production activation or release occurred.

### Next integrated execution — trusted D03 receipt acquisition and report composition

1. Add an authenticated TIA application operation that obtains the current D03 evidence snapshot, current approved source version and exact typed byte-read receipts through the authorized D03 read path; do not accept caller-constructed binding objects or IDs as proof.
2. Bind TIA EvidenceItem → exact D03 evidence ID/version → current approved source ID/version → exact receipt identity, with Business/project/source/document/digest/size/verifier/policy/transfer-reference alignment. Reject missing, duplicate, stale, replaced, cross-scope and ambiguous source matches.
3. Persist the binding snapshot append-only through the new PostgreSQL repository in the same TIA transaction as its Foundation audit event; rollback binding writes if audit append fails. D03 remains the authority for its evidence metadata and bytes.
4. During commercial analysis, resolve binding references from the trusted repository/read path and pass only server-resolved refs into SOURCE_STATED provenance after exact OfferFactEvidenceLink / AnalysisInputEvidenceLink and input-value checks. Revalidate current D03 source/receipt freshness before use; historical snapshots remain immutable but must not be silently treated as current.
5. Verify that receipt/mapping changes alter only the affected calculator fingerprint and declared dependents; expose exact binding IDs in report section 7C and immutable report history.
6. Add a composed PostgreSQL journey: authenticated D03 read → binding write + Foundation audit → input mapping → calculation → report, with injected failures and adversarial missing/duplicate/stale/wrong-scope/wrong-version/digest/size/value mismatch cases.
7. Preserve SOURCE_STATED versus VERIFIED semantics. No claim authenticity or legal/regulatory approval is inferred from byte integrity. Keep production source-policy verifier, object storage/key custody/retention, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 83. Trusted D03 receipt acquisition and commercial-analysis binding — PR #2117 (MERGED)

- PR #2117 merged to `main` as `2f0780630849eebc3c119711e6d97e6c2a2b45f8` from exact validated head `25fbe94f48304ad480bb5e28c4a393812bccfbda`.
- Added `TIAEvidenceD03ReceiptBindingReadService`. It uses the trusted TIA request, immutable request↔D03 project-link history, active D03 project read, complete paginated project-evidence and approved-source reads, and the existing typed D03 byte-read adapter. Caller-provided evidence IDs/receipt objects are not accepted as proof.
- The reader requires exact Business scope, exact current TIA request version and project-link identity, active D03 project/version, byte-for-byte source URL match, one unambiguous D03 evidence identity/version, current APPROVED D03 source record version and exact typed byte-read receipt. It re-reads active project, selected evidence metadata and approved-source versions after byte verification and fails closed if any changed during acquisition.
- D03 binding snapshots now preserve D03 project version plus TIA request ID/version and immutable project-link ID. Additive PostgreSQL component migrations v2/v3 add these nullable legacy-compatible fields; old snapshots remain readable but cannot be attached as current provenance without the new exact identities.
- Added `list_for_request()` to SQLite/PostgreSQL TIA project-link repositories. Historical request links are ordered newest-first; a stale request-version link cannot silently be treated as no D03 link. If a request has D03 link history but the trusted byte-read adapter is unavailable, SOURCE_STATED analysis fails closed.
- PostgreSQL TIA composition constructs the reader from the existing D03 application service and exact project-link repository. No new permission or audit action was introduced: binding acquisition is part of the existing authenticated `tia.analysis.run` operation.
- Authenticated analysis strips caller-supplied D03 refs, obtains bindings from the trusted reader, persists them append-only, and attaches only server-resolved refs to SOURCE_STATED provenance after exact evidence/input mapping checks. The analysis boundary revalidates the current request, Business scope and immutable project link before accepting the record. Binding, analysis and the existing Foundation audit append share the caller-owned TIA/Foundation PostgreSQL transaction.
- Receipt refs enter calculation fingerprints and report section 7C. The PostgreSQL composed acceptance journey proves binding persistence, exact request/project-link identity, analysis provenance and report reference, including idempotent repeat with the same exact binding. Service-level adversarial tests cover ambiguous D03 evidence URLs, stale request link, active project version drift, approved source version drift during read-back and tampered receipt digest.
- Exact-head CI passed for `25fbe94f48304ad480bb5e28c4a393812bccfbda`: Project Activity Ledger push `51785771007` and PR `51785776211`; DB2-L AST Census `51785776221`; TIA Operational Acceptance `51785776230`; TIA D03 Research Integration Contract Tests `51785776247`; W1 D05 AST Census `51785776294`; Final Enterprise Batch Acceptance `51785776251`; PostgreSQL Persistence Conformance `51785776243`.
- Historical boundary at the exact #2117 head: its composed journey used a deterministic typed receipt-reader stub. PR #2119 superseded that test boundary with the concrete D03 `ResearchIntelligenceApplicationService` and adapters using synthetic authorization/policy/transfer/storage ports; PR #2130 moved the D03 repository to a separate PostgreSQL schema/connection. Production Foundation identity, D03 source-policy/transfer authorization and production object storage remain unproven.
- D03 remains canonical for evidence metadata and bytes; TIA stores only immutable binding references/metadata. The internal read-back returns typed receipt metadata only; no evidence bytes were sent to an external model/provider and no provider invocation occurred. Byte integrity does not establish original source authenticity, legal truth or claim approval. `SOURCE_STATED` remains `SOURCE_STATED`; it is not promoted to `VERIFIED`.
- No credential/permission changes, live external retrieval, external byte transfer, deployment, production activation or release. W0 remains ACTIVE/NOT CLOSED; W1 remains OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 remain OPEN/GATED; Group shared engine #521 remains open; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

### Next integrated execution

1. Exercise the actual `D03ResearchApplicationServiceAdapter` + `D03ResearchEvidenceReadBackAdapter` composition against a controlled synthetic D03 application service with an explicitly authorized test source; prove the real service authorization and exact receipt path without invoking an external provider or transferring bytes externally.
2. Add immutable report snapshot detail for each referenced binding (TIA/D03 evidence IDs and versions, request/project-link/project versions, approved source record version, document reference, digest, size, verifier and verification/policy/transfer references) while retaining D03 as canonical owner and avoiding raw evidence content.
3. Prove receipt-version changes alter only the affected input/module fingerprints and declared dependents; unrelated calculations remain reusable. Preserve immutable historical report snapshots.
4. Add injected audit-append failure coverage proving a newly created binding and its analysis roll back together on the same PostgreSQL UoW; keep the D03 read-back itself read-only and separately auditable.
5. Keep production source-policy verifier, object storage/key custody/retention/deletion, independent restore/failover/witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open until their existing evidence and Owner decisions are satisfied.


## 84. Concrete D03 receipt path, report detail and atomic rollback — PR #2119 (MERGED)

- PR #2119 merged to `main` as `e4784654d6960b417cb5f881285b72b791a05661` from exact validated head `1653260d9394191f4b46d703d788b61bb839bac5`.
- The PostgreSQL request-to-report acceptance journey no longer overrides `tia.d03_receipt_binding_reader` with `FakeD03ReceiptBindingReader`. It now exercises the actual factory-composed `D03ResearchApplicationServiceAdapter`, `D03ResearchEvidenceReadBackAdapter` and `TIAEvidenceD03ReceiptBindingReadService` over a real `ResearchIntelligenceApplicationService` instance.
- The controlled D03 fixture seeds a current APPROVED source (v3), an ACTIVE project through DRAFT v1 → ACTIVE v2, and VERIFIED evidence through CAPTURED v1 → VERIFIED v2. A deterministic in-memory document reader returns exact synthetic bytes; the service computes and checks the registered SHA-256 digest and emits the typed D03 read-back receipt.
- The test-only D03 permission authorizer, source-policy verifier and model-processing source authorizer explicitly bind the exact Business/source/evidence/destination and return typed decisions. The D03 service itself performs the authorized research reads, current source check, verified-evidence/project check, byte read-back and audit events. This proves the concrete application-service and adapter path in a controlled fixture; it does not prove production Foundation identity, source-policy verification, production transfer permission or object storage.
- Report service now receives the append-only D03 binding repository from PostgreSQL composition. Section 7C resolves every referenced binding from persisted Business-scoped records, rejects missing/cross-scope/mismatched evidence bindings, and renders immutable detail: TIA/D03 evidence IDs and versions/status, request/version, project-link identity, D03 project/version, approved source record version and source-version label, document reference, SHA-256, byte size, verifier, verification/policy/transfer refs, purpose/destination and verified timestamp. The report section carries the linked TIA evidence references; it never copies evidence bytes.
- The PostgreSQL journey injects a Foundation `tia.analysis.run` audit-append failure after D03 receipt acquisition, binding persistence and commercial analysis writes. It proves both the new binding and analysis are absent after rollback, then repeats the same call and proves successful binding/analysis/report persistence. D03's own read-only read-back audit remains a separate D03 evidence stream and is not claimed to roll back with TIA/Foundation.
- Exact-head CI passed on `1653260d9394191f4b46d703d788b61bb839bac5`: Project Activity Ledger push `51789145628` and PR `51789150890`; DB2-L AST Census `51789150888`; W1 D05 AST Census `51789150893`; TIA Operational Acceptance `51789150897`; PostgreSQL Persistence Conformance `51789150901`; Final Enterprise Batch Acceptance `51789150960`. The exact PostgreSQL composed journey passed in `test_postgres_foundation_workforce_repository.py`.
- No live HTTP retrieval, external evidence-byte transfer, model/provider invocation, paid usage, credentials/permission changes, deployment or production activation. The synthetic D03 transfer authorizer does not become a production permission. Byte integrity is not source authenticity, legal truth or claim verification; TIA input remains `SOURCE_STATED`, not `VERIFIED`.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next integrated package — receipt-sensitive invalidation and immutable history

1. Change only the D03 evidence version, approved-source record version, project version or typed receipt identity for one mapped `SOURCE_STATED` input. Prove the binding ID and that input's provenance/fingerprint change; unrelated inputs and declared module outputs remain reusable.
2. Prove the dependency graph invalidates only the affected calculation and declared dependents (currently PROFITABILITY depends on LANDED_COST); no global recalculation or inference of unrelated modules.
3. Preserve prior commercial analyses and generated report snapshots byte-for-byte/record-for-record; a newly generated report must expose the new receipt snapshot while old reports retain the prior one.
4. Add adversarial PostgreSQL acceptance for stale/replaced receipt, evidence-version drift, source-record-version drift, project-link drift, missing binding, duplicate binding identity and cross-Business binding.
5. Keep production D03 source-policy authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gates open until their existing evidence and Owner decisions are satisfied.


## 85. Receipt-sensitive calculation invalidation and immutable report history — PR #2121 (MERGED)

- PR #2121 merged to `main` as `a25b3ce77b5073964a792d87b615cf8591b223cb` from exact validated head `af2befad725e83ba26228d8b8f27895b38530cc0`.
- Extended the concrete D03/PostgreSQL request-to-report journey by advancing only the current APPROVED D03 source-record version from v3 to v4. D03 evidence identity/content/version (v2), document bytes/digest/ref, active project/version, TIA request, immutable request↔project link, source URL, mapping and numeric offer values stay unchanged.
- The exact typed receipt changes because approved source-record version, source-policy verification ref and transfer-authorization ref are bound to v4. A new append-only TIA binding ID is persisted; the prior v3 binding remains. The commercial analysis fingerprints for both Landed Cost and Profitability change, both calculators recalculate (no previous calculation reuse), and the historical analysis remains unchanged.
- Added the calculator input fingerprint to each selected calculation module's freshness/fingerprint payload. Operational module invalidation now follows actual calculator input change and the declared dependency graph: D03 source receipt change invalidates `LANDED_COST` and its dependent `PROFITABILITY`; `SHIPPING_FEASIBILITY` remains exactly reusable. Readiness status/required/missing values remain stable where their inputs are unchanged, while attached calculation references/fingerprints are refreshed to the new immutable analysis.
- Moved calculator-state attachment after unchanged readiness-result carry-forward. This preserves reusable readiness outputs but prevents a reused module result from retaining an obsolete calculator analysis reference/fingerprint.
- Generated a second immutable report. New section 7C displays source-record v4 and the new binding; re-read of the earlier report proves it still contains the original v3 binding snapshot. The analysis history retains the prior and revised analysis records; binding history retains both immutable snapshots.
- Exact-head CI passed for `af2befad725e83ba26228d8b8f27895b38530cc0`: Project Activity Ledger push `51791245838`, PR `51791251412`; W1 D05 AST Census `51791251376`; DB2-L AST Census `51791251492`; TIA Operational Acceptance `51791251399`; PostgreSQL Persistence Conformance `51791251382`; Final Enterprise Batch Acceptance `51791251385`.
- D03 source version change is performed against a controlled synthetic D03 repository record; no live source authorization or provider was used. No evidence bytes were changed or transferred externally, no model/provider was invoked, and no credential/permission changes, deployment or production activation occurred. The synthetic D03 authorizer remains test-only.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next integrated package — PostgreSQL adversarial binding acceptance

1. Compose failure cases at the authenticated TIA application boundary for missing binding, duplicate binding identity, cross-Business binding, stale request/project link and stale project/source/evidence/receipt version.
2. Inject read-back TOCTOU changes between initial D03 snapshot and post-read verification for evidence version, approved source version and active project version; prove no TIA binding/analysis/report is committed.
3. Prove an exact repeated request with the same current receipt is idempotent, while a replaced receipt yields a new append-only binding and never rewrites historical analyses/reports.
4. Keep D03 read-back audit separate from TIA/Foundation UoW; test TIA binding + analysis + Foundation audit rollback together, already proven for audit append failure.
5. Production D03 source-policy authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 86. D03 read-back TOCTOU rejection and stable retry — PR #2123 (MERGED)

- PR #2123 merged to `main` as `06c2e202338fe7bc4e06f35cb12e219dbd6b5ef9` from exact validated head `9a22f211e956602695d30dbe2504227c102012ec`.
- Extended the concrete D03/PostgreSQL acceptance journey with a one-shot race in the controlled document reader. The D03 application service loads and authorizes approved source v4, then the document reader advances the authoritative source record to v5 while returning the exact synthetic bytes. D03 emits the typed v4 read receipt; TIA's post-read source snapshot sees v5 and raises `TIAEvidenceD03ReceiptBindingReadError`.
- The TOCTOU rejection proves no new TIA D03 binding, commercial analysis or report is committed. The Foundation authorization attempt itself remains durably audited (one additional `tia.analysis.run` authorization record); D03's read-back/authorization audit remains in its own D03 stream. We do not incorrectly claim that an authorized attempt leaves no audit.
- With the source stable at v5, retry succeeds and creates a new append-only binding/analysis/report. The previous v3 and v4 binding, analysis and report snapshots remain unchanged and readable. The v5 binding carries source-policy verification and transfer-authorization references explicitly bound to v5.
- The test exercises the concrete `D03ResearchApplicationServiceAdapter`, `D03ResearchEvidenceReadBackAdapter` and trusted TIA read service with deterministic synthetic source and in-memory bytes. No live provider, HTTP retrieval or external byte transfer.
- Exact-head CI passed for `9a22f211e956602695d30dbe2504227c102012ec`: Project Activity Ledger push `51792564152`, PR `51792568199`; DB2-L AST Census `51792568205`; PostgreSQL Persistence Conformance `51792568192`; Final Enterprise Batch Acceptance `51792568204`.
- No production Foundation identity or D03 source-policy authorizer activation, credential/permission changes, model/provider invocation, deployment or production activation. D03 remains canonical evidence/byte owner; byte integrity is not source authenticity or legal truth.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next integrated package — binding repository and scope adversarial acceptance

1. Prove conflicting duplicate binding identity is rejected while an exact same-snapshot retry remains idempotent.
2. Prove missing persisted binding makes report generation fail closed and creates no report.
3. Prove cross-Business binding cannot be resolved or attached through authenticated TIA analysis/report paths.
4. Extend TOCTOU fault injection to active D03 project-version and evidence-version replacement, in addition to approved-source version drift already proven.
5. Prove stale request-version/project-link mismatch and current receipt replacement do not rewrite prior binding/analysis/report snapshots.
6. Keep production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gated.


## 87. D03 evidence/project TOCTOU and binding-scope adversarial acceptance — PR #2125 (MERGED)

- PR #2125 merged to `main` as `a1400b82657e4802483ff50cc130d32c3ed46381` from exact validated head `962d3104d37acef521ceb99fb4ce1cbad886a3c4`.
- Extended the real D03/PostgreSQL acceptance journey with evidence-version TOCTOU: while the document reader returns the exact registered bytes, the authoritative D03 evidence record advances v2→v3. TIA's post-read D03 evidence snapshot differs from the initial metadata and the binding read service raises `TIAEvidenceD03ReceiptBindingReadError`.
- The evidence-version race commits no new binding, commercial analysis or report. Once the D03 evidence snapshot is stable at v3, retry succeeds with a new immutable binding and report; prior bindings and report snapshots remain unchanged.
- Added active-project TOCTOU: while bytes are read for project v2, the D03 project record advances to v3. TIA's post-read active-project comparison detects the changed project and rejects the binding. No new binding, analysis or report is persisted. The immutable TIA request-version/project-link still identifies project v2, so the new active v3 project cannot be silently substituted; a fresh exact TIA request-version/project link is required before a later successful operation.
- Added report-boundary fail-closed tests. If the Business-scoped binding repository returns no persisted binding for an analysis reference, report generation raises and no report is appended. If a repository returns a binding snapshot carrying another Business scope, report generation rejects the cross-scope record and no report is appended.
- Added conflicting duplicate binding-ID test. The append-only PostgreSQL repository rejects a different snapshot under an existing binding identity and preserves the original binding history.
- These tests complement existing D03 repository conformance for exact Business isolation and duplicate identity rejection, and the source-record v4→v5 TOCTOU test in PR #2123.
- Exact-head CI passed for `962d3104d37acef521ceb99fb4ce1cbad886a3c4`: Project Activity Ledger push `51793428945`, PR `51793434439`; DB2-L AST Census `51793434357`; PostgreSQL Persistence Conformance `51793434354`; Final Enterprise Batch Acceptance `51793434402`.
- Controlled synthetic D03 records and in-memory bytes only. No live retrieval, external byte transfer, model/provider call, credential/permission change, deployment or production activation. D03 remains canonical owner of evidence bytes and source policy.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next integrated package — exact project-link renewal and final binding contract

1. Prove a legitimate new TIA request version can establish a new immutable link to the current D03 project version after project replacement; old request/project link and old report snapshots remain readable and immutable.
2. Add authenticated app-level exact same-receipt retry proving existing binding snapshot is reused without duplicate binding rows; conflicting same-ID snapshots remain rejected.
3. Prove a stale request version/project link is rejected before any D03 binding persistence and that a newly versioned link resolves only the exact current project.
4. Consolidate all positive, negative, TOCTOU, audit rollback, calculator invalidation and report-history tests into the one-shot PostgreSQL conformance path; avoid adding another micro-suite.
5. Production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine remain gated.


## 88. Exact TIA request/project-link renewal and same-receipt retry — PR #2127 (MERGED)

- PR #2127 merged to `main` as `cc4b73482d50d9da9eabd151da587bbbf0d45153` from exact validated head `f07ba02f7db1c78fb19b877ecf470754561820d9`.
- After D03 project v2→v3 replacement, the old immutable TIA request/project link remains bound to project v2 and is rejected. The test explicitly transitions the same Business request `IN_DISCOVERY → ON_HOLD → IN_DISCOVERY`, advancing its immutable request version, then creates a new project link for that exact new request version and active D03 project v3.
- The new binding proves exact request version, project-link ID `TIA-D03-LINK-PG-002`, D03 project v3, evidence v3 and approved source v5. Project-link history retains both the original request-version/project-v2 link and the new request-version/project-v3 link, ordered newest-first.
- The authenticated analysis/report journey succeeds only after the new exact link exists. Report section 7C records the new request/link/project identities; earlier v3/v4/v5 source and evidence reports remain immutable.
- Repeating the exact same current receipt-backed analysis produces the same binding ID and no additional binding row. Conflicting same-ID snapshots remain rejected (PR #2125).
- Exact-head CI passed for `f07ba02f7db1c78fb19b877ecf470754561820d9`: Project Activity Ledger push `51794045652`, PR `51794068344`; DB2-L AST Census `51794068517`; PostgreSQL Persistence Conformance `51794068462`; Final Enterprise Batch Acceptance `51794068399`.
- All D03 records, authorization decisions and bytes are deterministic synthetic fixtures. No live retrieval, external byte transfer, model/provider invocation, credential/permission change, deployment or production activation.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next package — integrated binding contract closure and Owner gate preparation

1. Consolidate the D03 binding positive, duplicate, missing, cross-Business, source/evidence/project TOCTOU, request-link renewal, exact retry, audit rollback, selective calculation invalidation and immutable report history into the existing one-shot PostgreSQL acceptance workflow.
2. Produce a single evidence-index/traceability matrix linking each acceptance assertion to its CI run, persisted TIA binding, D03 read receipt, analysis fingerprint, report snapshot and audit event, without copying evidence bytes.
3. Separate the remaining production-only blockers into explicit Owner decisions: Foundation identity/permission activation; production D03 source-policy authorizer; production evidence object storage/key custody/retention; independent restore/failover/witness; external transfer/provider activation; and production release gates.
4. Do not activate production or close W0/W1/DB2-L/TIA Production/Group shared-engine until those Owner decisions and independent evidence are available.


## 89. Consolidated TIA↔D03 receipt binding acceptance matrix

- Added `docs/implementation/TIA_D03_RECEIPT_BINDING_ACCEPTANCE_MATRIX_2026-12-25.md` as the consolidated traceability index for PRs #2117–#2128.
- Matrix maps the trusted D03 read/receipt path, exact scope/version binding, actual D03 service acceptance, atomic audit rollback, report 7C detail, receipt-sensitive calculation invalidation, source/evidence/project TOCTOU, missing/cross-Business report rejection, duplicate identity protection, immutable project-link renewal and exact-receipt retry to implementation heads and CI runs.
- Explicitly distinguishes test-only synthetic D03 identity/policy/byte-store ports from production dependencies. It lists open Owner decisions for Foundation identity/permissions, production D03 source policy, production evidence storage/key custody/retention, independent durability/recovery, external provider/transfer and deployment/release.
- No production gate is closed by this matrix. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.


## 90. Production authority gap confirmation and Owner decision packet

- Repository inspection reconfirmed that `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` are protocols with explicit trusted contracts; the D03 receipt acceptance uses synthetic test doubles, not production implementations.
- Added `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md` with the exact Owner decisions and required technical evidence for Foundation identity/scope, D03 source policy, model-processing transfer, evidence storage/key custody, independent durability/recovery, provider/spend and deployment/release.
- The packet distinguishes permission to read/retrieve from permission to transfer evidence bytes to a model/provider. No live source retrieval, external transfer, model call, paid usage, credential/permission change or deployment is authorized.
- Safe local/provider-neutral tests and documentation can continue. Production activation remains blocked: W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.


## 91. D03 PostgreSQL repository and stale request-link acceptance — PR #2130 (MERGED)

- PR #2130 merged to `main` as `1b144ad1642a60c1bd7a9c78c0141d5181650336` from exact validated head `3ba9f468a8a30507eabded268e37e925592054d2`.
- The integrated TIA/Foundation request-to-report journey now exercises D03's actual `PostgreSQLResearchRepository` in a separate disposable PostgreSQL schema and independent connection. D03 migration v1 is applied and verified. TIA/Foundation retain their shared caller-owned connection/UoW; no cross-domain atomicity is claimed.
- A request version advanced without a matching exact TIA→D03 project link is rejected before any D03 read. The D03 audit event count does not increase, and TIA binding, analysis and report histories remain unchanged for that rejected attempt.
- The already-merged #2127 path then renews the request through `IN_DISCOVERY → ON_HOLD → IN_DISCOVERY`, creates a new immutable project link to D03 project v3 and succeeds. The new report carries exact request/link/project/evidence/source versions; prior report snapshots remain immutable.
- Exact same-receipt retry reuses the same binding identity. #2130 strengthens the check by comparing the full append-only binding history, not only row count.
- Exact-head CI passed: Project Activity Ledger push `51794593234`, PR `51794615703`; PostgreSQL Persistence Conformance `51794615690`; Final Enterprise Batch Acceptance `51794615658`; DB2-L AST Census `51794615677`. Final batch D03 contract tests, D03 authorized research reads and one-shot D01–D09 acceptance all passed. No separate TIA Operational Acceptance or W1 D05 census was triggered for this test-only PR.
- D03 records are synthetic. Identity, permission, source-policy and model-transfer authorizers are controlled test ports; document bytes are in-memory test bytes. No live retrieval, external transfer, model/provider call, credential/permission change, deployment or production activation occurred.
- The consolidated matrix now includes PR #2130 and records D03 PostgreSQL RLS runtime policy as an open production blocker. PR #2133 separately documents the production source-policy and model-transfer authority gaps and required Owner decisions.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

1. Use the consolidated acceptance matrix and production-authority decision packet as the single evidence index for TIA/Group gate reconciliation.
2. Define and test the production D03 PostgreSQL runtime-role/RLS policy boundary; migrations remain default-deny until exact roles/policies are authorized.
3. Prepare evidence and explicit Owner decisions for Foundation identity/permissions, D03 source-policy and model-transfer authorizers, evidence storage/key custody/retention, independent restore/failover/witness, EC-08, external provider transfer and deployment/release.
4. No live source retrieval/transfer, provider invocation, credentials/permission widening, deployment or production release without explicit Owner approval.


## 92. D03 PostgreSQL non-owner RLS default-deny proof — PR #2136 (MERGED)

- PR #2136 merged to `main` as `5ac5576b29c041678ff0a10f9d1e0c146157da56` from exact validated head `533f118e01fd87c38bdd067d3ae0e6974d90ebea`.
- Strengthened `tests/test_d03_postgres_research_repository.py` beyond catalog inspection: the test creates a unique disposable non-owner role, grants only schema USAGE and table SELECT/INSERT, and sets that role against the RLS-enabled D03 research table.
- With no row policies defined, the non-owner role reads zero rows and its INSERT is rejected by PostgreSQL row-level security. The test rolls back and removes the ephemeral role/grants. It does not create or modify any production role or policy.
- Exact-head CI passed: PostgreSQL Persistence Conformance `51795706769`; Final Enterprise Batch Acceptance `51795706789`; DB2-L AST Census `51795706900`; Project Activity Ledger push `51795657259`, PR `51795706738`.
- This confirms the safe default-deny state only. Production D03 runtime roles and Group/Company/Business RLS policies remain undefined and unconfigured. No tenant policy, role, grant, permission or credential was widened.
- Updated the consolidated receipt-binding matrix and production authority decision packet with this evidence and an explicit Owner decision for production D03 RLS role/policy design.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

1. Draft a provider-neutral D03 PostgreSQL runtime role/RLS policy design with exact table/action/scope matrix, deny-by-default semantics, revocation and migration/rollback constraints; keep it documentation/test-fixture only.
2. Add negative/positive disposable-role tests only after the exact scope policy contract is agreed. Do not activate a production role or policy.
3. Continue production source-policy and model-processing authorization contract work without live retrieval or external byte transfer.
4. Keep Foundation identity, production source-policy/transfer authorizers, object storage/key custody/retention, independent restore/failover/witness, EC-08 and deployment/release gated.


## 93. D03 PostgreSQL runtime RLS policy design — documentation package

- PR #2137 merged to `main` as `7d3fcf63219e95b3e07b688951103c8adb8390b0` from exact validated head `35b66cd3eba378b87c2fd5644830bb1700827592`.
- Added the PR #2136 default-deny evidence to the consolidated acceptance matrix and updated the production authority packet. A non-owner runtime role with ordinary SELECT/INSERT privileges sees zero rows and cannot insert while D03 RLS has no policies.
- Added `docs/implementation/TIA_D03_POSTGRES_RLS_RUNTIME_POLICY_DESIGN_2026-12-25.md`: exact D03 table/action matrix, proposed role separation, deny-by-default behavior, old/new row checks for updates, no runtime DELETE, nullable scope semantics, trusted context options, migration/rollback and adversarial test requirements.
- The design explicitly rejects a caller-set custom GUC as a security boundary. It presents three Owner-selectable context patterns: per-scope DB login identity, signed Foundation context, or trusted connection broker. It does not choose or implement one.
- No production roles, grants, RLS policies, functions, triggers, migrations, credentials or permissions were changed. No tenant policy is activated. Current RLS remains enabled with no policies; default deny is proven only for a disposable non-owner role.
- Documentation PR CI: Project Activity Ledger push `51795998339`, PR `51796010952`; Final Enterprise Batch `51796011050` — success.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Owner decisions still required before policy implementation

1. Select the trusted database scope-context pattern.
2. Define whether D03 access is Group-, Company-, Business- or project-scoped; NULL must never mean wildcard.
3. Approve the runtime role topology, allowed SELECT/INSERT/UPDATE actions and explicit no-DELETE behavior.
4. Approve context expiry/revocation, connection-pool reset, role credential lifecycle and migration rollback.
5. Only after those decisions, add positive same-scope and negative cross-scope tests and a versioned policy migration. Until then, preserve default deny.


## 94. Exact D03 model-processing transfer snapshot binding — PR #2139 (MERGED)

- PR #2139 merged to `main` as `c6b7f59299a2b6afde735748442e4839f7c48c4f` from exact validated head `fa515cbc52f47ec2fc961de0e09b0dd998afe5e2`.
- `ModelProcessingSourceAuthorization` now binds exact source ID/version/scope, D03 project ID/version, ordered evidence IDs/versions/SHA-256 content hashes, purpose, destination class, policy-verification reference and validity interval.
- `authorize_model_processing_transfer` reads the exact active project and current VERIFIED evidence records, derives the exact ordered content hashes, passes the full snapshot to the injected authorizer and requires the returned typed decision to echo it exactly. Missing, malformed, duplicate, stale or mismatched identity/version/hash tuples fail closed.
- Before each byte read, `_read_authorized_model_processing_evidence_object` rechecks that the evidence ID/version/digest and project ID/version are covered by the same authorization snapshot. Mismatch fails before storage access and before a transfer-authorized audit event is appended.
- Added unit tests for source/project/evidence identity, project version, evidence version, digest, purpose, destination and expiry mismatch; integrated tests prove wrong project/evidence/version/digest authorizer snapshots do not trigger byte reads or transfer authorization audit.
- First D03 Contract run on the earlier head exposed one legacy negative test call missing the newly required `project_id` and `evidence_versions` arguments. The probe was updated and the exact final head rerun; all required workflows passed.
- Exact-head CI passed: Project Activity Ledger push `51797595226`, PR `51797600375`; D03 Research Integration Contract Tests `51797600357`; PostgreSQL Persistence Conformance `51797600356`; Final Enterprise Batch Acceptance `51797600379`; DB2-L AST Census `51797600406`; W1 D05 AST Census `51797600344`.
- This is typed-contract and synthetic-port conformance only. The production `ModelProcessingSourceAuthorizer` and `SourcePolicyVerifier` remain unimplemented; no live provider call, external byte transfer, credential/permission change, deployment or production activation occurred.
- Updated the acceptance matrix and Owner authority packet with exact evidence-snapshot transfer proof. Production source-policy, transfer-authorizer, Foundation identity, storage/key custody, RLS, independent durability/witness, EC-08 and release gates remain open.
- W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

1. Implement a repository-backed, append-only D03 model-transfer approval/attestation record and verifier using the exact snapshot contract, but keep it test-only/provider-neutral until Owner selects the trusted approval authority and identity context.
2. Keep production `SourcePolicyVerifier` and `ModelProcessingSourceAuthorizer` unavailable by default; do not turn synthetic allow decisions into production authorization.
3. Add approval expiry/revocation and evidence-version replacement tests before considering any production activation.


## 88. Exact D03 project-link renewal and same-receipt retry — PR #2127 (MERGED)

- PR #2127 merged to `main` as `cc4b73482d50d9da9eabd151da587bbbf0d45153` from exact validated head `f07ba02f7db1c78fb19b877ecf470754561820d9`.
- Following the active D03 project v2→v3 replacement race in #2125, the prior TIA request/project link remains immutable and continues to identify D03 project v2.
- The acceptance journey explicitly transitions the same TIA request through `ON_HOLD` then `IN_DISCOVERY`, creating a new immutable request version. It then creates a new TIA→D03 project link bound to that exact request version and active D03 project v3.
- The next analysis creates a binding snapshot that records the exact renewed TIA request version, new project-link ID, D03 project v3, evidence v3 and approved source record v5. The report's section 7C exposes the binding ID and exact request/project/evidence versions.
- Repeating the exact same receipt-backed analysis reuses the same binding ID and does not append a duplicate binding row; the previously persisted report remains byte/value-equivalent on read-back.
- Exact-head CI passed for `f07ba02f7db1c78fb19b877ecf470754561820d9`: Project Activity Ledger push `51794045652` and PR `51794068344` (also a later PR ledger event `51794271757`); DB2-L AST Census `51794068517`; PostgreSQL Persistence Conformance `51794068462`; Final Enterprise Batch Acceptance `51794068399`.
- Synthetic D03 project/evidence records and in-memory document bytes only. No live retrieval, external byte transfer, model/provider invocation, credential/permission change, deployment or production activation.
- This closes the exact project-link renewal acceptance gap for the synthetic conformance journey. It does not prove production D03 authorization, live source authenticity, object-storage durability or external transfer safety.
- W0 remains ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next integrated package — final consolidated TIA↔D03 provenance acceptance

1. Consolidate the full journey into one named acceptance test covering authenticated Foundation context, exact D03 evidence read-back, TIA binding persistence, calculation fingerprint/provenance, report section 7C, immutable history and exact retry.
2. Add explicit stale request-version/project-link rejection before binding persistence, including assertion that no binding, analysis or report is appended.
3. Add positive same-receipt retry and negative conflicting-snapshot duplicate-ID behavior in the same acceptance path.
4. Retain all three TOCTOU races (approved source v4→v5, evidence v2→v3, project v2→v3) and their stable recovery behavior; preserve the distinct Foundation authorization and D03 read-back audit streams.
5. Run the complete compatible PostgreSQL, SQLite reference, DB2-L, W1 D05, TIA Operational Acceptance and Final Enterprise Batch gates together; do not split into micro-PRs.
6. Keep production D03 authorizer, Foundation identity/permission activation, object storage/key custody/retention, restore/failover/independent witness, EC-08, W0/W1, DB2-L, TIA Production and Group shared-engine gated.


## 89. Current-main reconciliation — consolidated TIA↔D03 acceptance and production authority boundary (2026-12-25)

This section supersedes the "Next integrated package" checklist in §88 where it overlaps work already merged after PR #2127.

### Consolidated acceptance is already present on main

- PR #2130 merged `1b144ad1642a60c1bd7a9c78c0141d5181650336` from exact head `3ba9f468a8a30507eabded268e37e925592054d2`. It runs the TIA↔D03 receipt acceptance through a separate disposable PostgreSQL D03 schema/connection, rejects stale TIA request-version/project links before D03 reads, proves no D03 audit/binding/analysis/report append on that rejected attempt, and then proves exact renewed link + same-receipt retry + report history. Exact CI: PostgreSQL `51794615690`, Final Enterprise Batch `51794615658`, DB2-L `51794615677`, Project Activity Ledger push/PR `51794593234` / `51794615703`.
- PR #2136 merged `5ac5576b29c041678ff0a10f9d1e0c146157da56`. A disposable non-owner PostgreSQL role with ordinary SELECT/INSERT grants sees no D03 rows and cannot insert when RLS has no policies. This confirms default-deny only; it does not authorize a production role or define tenant policies. Exact CI: PostgreSQL `51795706769`, Final Enterprise Batch `51795706789`, DB2-L `51795706900`.
- PR #2139 merged `c6b7f59299a2b6afde735748442e4839f7c48c4f`. The typed model-processing transfer decision is bound to exact source ID/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 hashes, purpose, destination, policy receipt and validity interval; the service rechecks project/evidence snapshots before each byte read. Exact CI: D03 Contract `51797600357`, PostgreSQL `51797600356`, Final Enterprise Batch `51797600379`, DB2-L `51797600406`, W1 D05 `51797600344`.
- PR #2140 records the exact model-transfer evidence snapshot contract. PR #2141 records the exact project-link renewal and same-receipt retry closeout.
- The consolidated acceptance matrix is `docs/implementation/TIA_D03_RECEIPT_BINDING_ACCEPTANCE_MATRIX_2026-12-25.md`; the production authority decision packet is `docs/implementation/TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md`.

### Current technical boundary

- Consumer-side TIA↔D03 receipt binding, persistence, calculator fingerprint/provenance, report 7C, immutable history, source/evidence/project TOCTOU rejection, stable recovery, stale request-link rejection, exact link renewal, same-receipt idempotency and conflicting duplicate identity rejection are covered by merged synthetic PostgreSQL acceptance.
- D03 remains canonical owner of research evidence metadata, policy and bytes. TIA stores exact immutable binding metadata/references only.
- D03 runtime RLS remains default-deny because no production tenant policies or trusted scope-context mechanism are selected. The caller-set custom GUC alone is explicitly not an acceptable security boundary.
- Production Foundation identity/scope provider, concrete D03 `SourcePolicyVerifier`, concrete `ModelProcessingSourceAuthorizer`, object storage/key custody/retention, independent restore/failover/witness, provider transfer/spend, and deployment remain unimplemented or unauthorized.

### Next execution

1. Do not repeat the already-completed consolidated acceptance package. Use the matrix as the source of truth for merged consumer-side evidence.
2. Continue only provider-neutral/synthetic fail-closed tests, documentation and disposable migration rehearsals that do not choose production policy or change credentials/permissions.
3. Production activation requires explicit Owner decisions in the 2026-12-25 decision packet: Foundation identity/scope; D03 source-policy verifier; RLS scope-context and role/policy matrix; model-processing destination/purpose; evidence storage/key custody/retention; durability/RPO/RTO/witness; provider/spend; deployment/cutover.
4. Do not activate live retrieval, external byte transfer, model/provider usage, production roles/RLS policies, credentials, deployment or release based on the synthetic conformance results.

### Superseded PR cleanup

- PR #2074 was closed as superseded after confirming its single-file patch is covered by the stronger current-main authenticated PostgreSQL request→assessment→report journey in `tests/test_tia_postgres_request_to_report.py` (no-op retry, three immutable assessment versions, selective shipping/tax invalidation, historical report snapshots, current open items, Business isolation and actual Foundation PostgreSQL session/audit composition). Its historical exact-head CI had passed; no behavior was dropped.


## 90. D03 transfer authorization point-of-use expiry — PR #2143 (MERGED)

- PR #2143 merged to `main` as `96647478c42cfcb95a8bd46c3ccc74a209feb5a7` from exact validated head `3e5a4af7c168eaf82d146c82fd0130970e82c4f7`.
- Tightened `ModelProcessingSourceAuthorization.permits(...)` so both the transfer authorization validity interval and the exact source-policy verification receipt validity interval must include the current UTC time.
- The batch read path now retains the exact policy receipt together with the typed transfer decision and revalidates both immediately before and after each byte read. If either expires while a bounded batch is in progress, the operation stops before the next object read and emits no read-back receipt/audit for the expired attempt.
- Added controlled-clock batch coverage for transfer authorization expiry and source-policy receipt expiry between the first and second evidence reads. Each case proves only the first byte read occurred; no evidence read-back verified event is emitted after expiry.
- Exact-head CI passed for `3e5a4af7c168eaf82d146c82fd0130970e82c4f7`: D03 Research Integration Contract Tests `51816268738`; PostgreSQL Persistence Conformance `51816268729`; Final Enterprise Batch `51816268708`; DB2-L AST Census `51816268687`; W1 D05 AST Audit Producer Census `51816268829`; Project Activity Ledger `51816268681`.
- Synthetic authorizer, source-policy receipt and in-memory evidence bytes only. No live retrieval, external byte transfer, provider/model call, credentials/permissions, deployment or production activation.
- PR #2142 merged `f1e65a16827f6d88d2aa493cb8d3693ca5ea1fc0` and reconciles the handover with PRs #2130/#2136/#2139; the consolidated matrix and production Owner decision packet remain the source of truth.
- Production D03 authorizers, Foundation identity/scope, RLS tenant policies, object storage/key custody/retention, independent recovery/witness, external provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 open; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution boundary

The consumer-side D03 receipt-binding and transfer-authorization conformance work is complete for the currently selected synthetic contracts. Continue only bounded provider-neutral tests and migration/runbook preparation. Production progress now depends on explicit Owner decisions recorded in `TIA_D03_PRODUCTION_AUTHORITY_GAP_AND_OWNER_DECISION_PACKET_2026-12-25.md`; no production policy, role, source read or external transfer is inferred from CI success.


## 102. D03 immutable model-processing transfer attestation — PR #2145 (MERGED)

- PR #2145 merged to `main` as `6c8c55fcceed837925ca4dda0ebf131cfef32cd5` from exact validated head `2ff4b86248176f0172629aaf54d0fdc7b2c358ec`.
- Exact-head CI passed all six workflows: TIA PostgreSQL Persistence Conformance run `51833346836`; Final Enterprise Batch Acceptance run `51833346838`; W1 D05 AST Census run `51833346875`; D03 Research Integration Contract Tests run `51833347016`; DB2-L AST Census run `51833346825`; Project Activity Ledger run `51833346890`.
- Added immutable version-1 `ModelProcessingTransferAttestation`, bound to exact authorization ref/authorizer, source ID/version/scope, project ID/version, ordered evidence IDs/versions/SHA-256 digests, purpose, destination class, ALLOW disposition, policy verification ref, issue/expiry times, attesting principal/employee refs and correlation ID.
- Added a pure verifier against the exact typed authorization and current policy receipt. Persisted via existing D03 research-record repositories in SQLite and PostgreSQL; no parallel store or schema migration. Repository save/update rejects attestation mutation.
- Exact retry with stable authorization/correlation identity preserves the first immutable timestamp and accepts only an otherwise exact decision/actor snapshot; conflicting snapshots fail closed.
- Boundary: this records a typed decision snapshot only. It is not a cryptographic signature, independent witness, Owner approval, production authorizer, or permission to transfer bytes. Audit sink and attestation persistence remain distinct commit boundaries; no cross-store atomicity is claimed. Synthetic policy/identity adapters only; no live transfer, provider/model invocation, paid usage, credentials, permission changes, deployment or production activation.
- PR #2096 documentation closeout is confirmed merged as `bf9c54f05f3e0e3dbaeb76ae599fddfe39cdd023`.
- Production Foundation identity/scope, concrete D03 source-policy and model-transfer authorizers, trusted-context RLS policy, object storage/key custody/retention, independent restore/failover/witness, provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime `NON_ACTIVATABLE`.

### Next execution

1. Extend D03 attestation lifecycle conformance with explicit expiry, revocation/current-policy change, source/project/evidence replacement, exact retry and conflicting duplicate cases; preserve append-only history.
2. Add a single composed PostgreSQL acceptance journey that proves the attestation read-back and its relationship to the exact D03 byte-read receipt and TIA binding without conflating their authorities or transaction boundaries.
3. Keep production authorizer, identity, object storage/key custody/retention, independent witness/recovery, external transfer/provider activation and release as explicit Owner gates. Do not activate them based on synthetic CI.


## 103. D03 transfer-attestation lifecycle conformance — PR #2147 (MERGED)

- PR #2147 merged to `main` as `15d858c10646dbf9a27ef132a3232fbd417bc31e` from exact validated head `ec74a4b90bc17b3e53fd8dcf6ece0aa2e69f60a4`.
- All six exact-head workflows passed: D03 Research Integration Contract Tests run `51833856069`; Project Activity Ledger `51833856042`; DB2-L AST Census `51833856035`; W1 D05 AST Audit Producer Census `51833856047`; Final Enterprise Batch Acceptance `51833856026`; PostgreSQL Persistence Conformance `51833856030`.
- The pure attestation verifier now checks that `attested_at` falls within the exact authorization issuance/expiry window and is not later than the verification's current time. Malformed timestamps fail closed.
- Batched D03 lifecycle tests reject authorizer/source/source-version/scope/project/project-version/evidence-ID/evidence-version/evidence-digest/purpose/destination/policy-reference snapshot drift; a revoked/unknown policy receipt; expired authorization; and attestation timestamps before issuance or after verification time.
- This strengthens verification of an immutable historical decision snapshot. It does not add a revocation registry, current production policy lookup, cryptographic signature, independent witness, Owner approval, or production transfer authorization. Synthetic fixtures remain the only exercised identity/policy authority.
- PostgreSQL conformance, D03 contracts, enterprise batch and both AST censuses plus ledger passed on the exact PR head. This is conformance evidence, not production readiness.

### Next execution

1. Build one composed PostgreSQL acceptance journey connecting the exact TIA payload/evidence binding, D03 source/project/evidence versions, Foundation evidence byte-read receipt, authorization, persisted immutable attestation and exact read-back. Assert each identity/version/hash/scope boundary independently and avoid claiming cross-store atomicity.
2. Add changed-byte/content-hash and read-receipt mismatch negative cases, including missing/duplicate/stale receipt and exact same-identity retry versus conflicting retry.
3. Keep production identity and policy authorities, object storage/key custody/retention, independent witness/restore/failover, external byte transfer/provider activation and deployment as Owner-gated work. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.


## 104. Composed PostgreSQL D03 attestation and byte-read receipt journey — PR #2149 (MERGED)

- PR #2149 merged to `main` as `c1f0e692922d2c39574098ecb4dea6f2dcb896e3` from exact validated head `7ae816678cde92d90610f96744df74f637a93620`.
- Exact-head CI passed all six required workflows: PostgreSQL Persistence Conformance `51834853663`; Final Enterprise Batch Acceptance `51834853617`; W1 D05 AST Audit Producer Census `51834853644`; D03 Research Integration Contract Tests `51834853670`; DB2-L AST Census `51834853643`; Project Activity Ledger `51834853630`.
- Extended the composed authenticated TIA → D03 → Foundation PostgreSQL journey to perform the exact Foundation byte read, persist/read back the immutable D03 transfer attestation, and verify the receipt against the attestation's evidence ID/version/hash, source ID/version, project, exact Group/Company/Business scope, authorization and policy references, purpose, destination and UTC validity window.
- The journey repeats the same correlation identity and proves the immutable attestation collection is unchanged. Receipt mismatch cases reject evidence/source versions, project, scope, content hash, authorization/policy refs, purpose, destination and timestamps before issue, after expiry or in the future.
- The initial PostgreSQL run exposed a test assertion that incorrectly assumed the scope contained no prior attestations. The test now selects the single attestation by its exact correlation ID and compares the full scope collection before/after retry. The corrected exact-head run passed; 796 PostgreSQL tests passed in the original run before the single assertion correction.
- Boundary: this is composed conformance using synthetic identity/policy adapters and a filesystem-backed local content store. It does not establish production object storage, independent failure domains, key custody/retention, a production authorizer, independent witness, cross-store atomicity, live provider/model calls, outbound byte transfer, paid usage, credentials, permission widening, deployment or release.
- Production Foundation identity/scope, concrete D03 source-policy and model-transfer authorizers, trusted-context RLS policy, production evidence storage/key custody/retention, independent restore/failover/witness, provider/spend and deployment remain Owner-gated. W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN; PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`.

### Next execution

1. Continue with provider-neutral recovery and independent-failure-domain evidence gaps only; keep local filesystem conformance separate from production durability claims.
2. Prepare bounded acceptance contracts for production evidence storage/key custody/retention and independent witness/read-back without activating providers, credentials or live transfers.
3. Keep all production policy, identity, role/RLS, key custody, provider/spend, deployment and release decisions explicit Owner gates. CI success is not production readiness.


## 105. EC-08 epoch-transition CAS concurrency conformance — PR #2151 (MERGED)

- PR #2151 merged to `main` as `160685d5556b3d36e6a3c1df24af58885ae6a580` from exact validated head `1a3f6d02ac5cfcc5554f1e8398e2d90b882c29e7`.
- Added deterministic concurrent distinct epoch-transition CAS coverage against the in-memory reference: two transitions race from the same exact prior checkpoint; exactly one commits, the other returns typed CONFLICT, and the stored head equals the winning target.
- Added stable transition-ID conflict coverage: replaying the same transition identity with altered immutable transition content is rejected and leaves the committed head unchanged.
- All four exact-head workflows passed: TIA Agent Runtime `51835278971`; Final Enterprise Batch Acceptance `51835278983`; TIA DB2-L AST Census `51835278990`; Project Activity Ledger `51835278969`.
- Boundary: this closes two additional synthetic reference-model cases for CP-11 and conflicting same-identity retry. It does not establish multi-process/provider concurrency, durable storage, independent anchor, split-brain safety, production key custody, backup/restore/failover, CP-24, or operational acceptance. Full PostgreSQL Agent Runtime remains `NON_ACTIVATABLE`; W0 ACTIVE/NOT CLOSED; W1 OPEN/BLOCKING; DB2-L #1358 and TIA Production #455 OPEN/GATED; Group shared engine #521 OPEN.

### Next execution

1. Continue only provider-neutral conformance and evidence preparation. Distinguish synthetic CAS concurrency from real provider multi-process and failover guarantees.
2. Keep CP-21 explicitly unmodeled while the checkpoint port has no transaction API; do not invent transaction ownership semantics.
3. Keep independent anchor, production key custody, restore/failover, RPO/RTO targets, provider/spend, credentials, deployment and release behind explicit Owner authorization.


## 2026-12-27 — Integrated Search Disclosure & Research Desk execution package (in progress)

- Package branch: `tia/integrated-search-disclosure-research-desk`, based on main `e1dcc7a91c5140596f9da2b6568c8207768c5942`.
- Adds authenticated TIA preparation of an exact Group SearchRequest, immutable Foundation evidence containing canonical query text and provenance, and a distinct HTTP preparation endpoint. The endpoint does not invoke a provider or reserve usage.
- Disclosure task identity is stable over Business/request/version/plan/payload. The idempotency-key digest is stored in the immutable case: identical retries replay the same approval/evidence; a rotated key cannot create a second approval for the same payload.
- Both canonical and exploratory Group execution paths now use the same stable task identity as preparation, so Foundation authorization is checked against the exact prepared payload.
- Acceptance is pending exact-head integrated tests and enterprise checks. No provider activation, live search, paid usage, external transfer, target retrieval, supplier communication or deployment.


## 2026-12-27 — PR #2237 merged: TIA Foundation search-disclosure preparation

- Merge commit: `8ceba4052d427aee8f0c0f86f9dff0ad2355440f`; PR #2237; implementation head: `65b75d8b10b11bcb63476d80d2af14c6e6d74d12`.
- Delivered as one integrated package across TIA Application, Group Research runtime, Foundation approval evidence, authenticated TIA API, tests/CI and implementation documentation.
- Added request-bound preparation of the exact canonical/exploratory Group SearchRequest. Preparation stores reviewer-readable canonical query text and source/user-origin lineage in immutable Foundation evidence, and does not invoke the provider or reserve usage.
- Added authenticated CSRF-protected `POST /api/v1/tia/requests/{request_id}/research-desk/disclosure`, separate from `/run`, returning exact query text/provenance, provider/version, request/plan/payload identity and approval/evidence references.
- Canonical and exploratory execution now use the same stable Business/request/version/plan/payload task identity as preparation. Foundation approval locators do not rotate with task IDs, while the immutable case still binds the exact task ID and content.
- Idempotency-key digest is stored in Foundation evidence: same-key retries replay the same approval/evidence across clock changes; key rotation or payload drift conflicts rather than creating a second approval. Foundation workflow also rejects reuse of an existing locator for different evidence.
- Acceptance evidence on exact PR head:
  - TIA Foundation disclosure preparation: 4 passed in the dedicated module, included in D03 Research Integration run #52150401775.
  - D03 Research Integration #52150401775 — success.
  - Final Enterprise Batch #52150401734 — success.
  - PostgreSQL Persistence Conformance #52150401856 — success.
  - TIA Operational Acceptance #52150401729 — success, including API CSRF/idempotency/fail-closed tests.
  - Trade Discovery Evidence Chain #52150401704 — success.
  - D03 Evidence Capture #52150401720 — success.
  - DB2-L AST Census #52150401712 — success.
  - W1 D05 AST Audit Producer Census #52150401804 — success; reference-side census baseline updated for the added Foundation fixture.
  - Project Activity Ledger #52150401752 and #52150396337 — success.
- PR #2237 merged; no branch-protection bypass or self-approval. No live provider activation, credentials, live search, paid usage, model transfer, target-site retrieval, supplier communication or deployment.
- Next package: implement provider-specific governed search adapter and usage-evidence integration in test/sandbox mode, retaining Owner approval gates for live activation and any paid/external processing.


## 2026-12-27 — PostgreSQL Search Usage & Audit Integration package (in progress)

- Branch: `tia/postgres-search-usage-audit-integration`, based on main `a105f282608c0b16e4c127eab1e5ac7533bd5c92`.
- Adds a TIA PostgreSQL composition path that builds `GovernedResearchSearchRuntime` with `PostgreSQLProviderUsageGuard` over the exact same caller-owned connection as Foundation and TIA.
- Requires injected Group Search provider registry, exact provider/version, SearchUsageProfile, provider-specific usage receipt verifier and trusted classification resolver. It creates no usage policy, provider registration, credentials, activation, migration or worker.
- Paid reservation profiles require an explicit Foundation Owner approval verifier; without it, paid composition fails closed. The actual PostgreSQL policy must already exist and match Business/provider/service.
- Builds immutable D05 EC-09 audit metadata from the exact Foundation Business scope and a digest bound to request/version/plan/query payload/provider/version/service.
- Exposes a provider-usage-only `ReconciliationOutboxRelay` on `PostgreSQLTIAComposition`. It relays reservation/settlement/pre-invocation-release events to Foundation and acknowledges only after append or exact event read-back confirmation. Relay execution remains an explicit worker operation; composition does not start it.
- Acceptance is pending exact-head PostgreSQL, Research runtime, Operational Acceptance and Enterprise Batch checks. No provider activation, live search, paid use, external transfer or deployment.


## 2026-12-27 — PR #2238 merged: PostgreSQL TIA Search usage and audit integration

- Merge commit: `da6435e730a5ae2907084fe5f00104f09349e67b`; PR #2238; tested head: `2f8c8487ba465b5cbe6f1be33923ba44f55508b2`.
- Added `build_postgres_tia_research_search_runtime`, composing Group `GovernedResearchSearchRuntime` with `PostgreSQLProviderUsageGuard` over the exact caller-owned connection shared with Foundation/TIA.
- PostgreSQL TIA composition now exposes both `provider_usage_guard` and a provider-usage-only `ReconciliationOutboxRelay`. A deployment-owned worker can explicitly call `provider_usage_audit_relay.relay_provider_usage_batch(usage_outbox_store=provider_usage_guard)`; no worker is started automatically.
- Provider usage audit digest binds request ID/version, plan digest, canonical SearchRequest payload digest, provider ID/version and service ID. Reservation/settlement/pre-invocation-release event metadata is derived from the exact Foundation Business Group/Company scope.
- Relay normalizes PostgreSQL timestamptz values, appends immutable Foundation audit events, confirms exact existing event on replay, and acknowledges the PostgreSQL outbox only after append/read-back success.
- Paid usage profile composition requires an explicit Foundation Owner approval verifier. The factory does not create provider policy/registration, activate a provider, add credentials, run migrations, or perform external I/O.
- Exact-head acceptance checks all passed:
  - TIA PostgreSQL Persistence Conformance #52152208562 — success; includes PostgreSQL outbox-to-Foundation delivery and all 4 new composition contract tests.
  - Final Enterprise Batch #52152208430 — success.
  - TIA Operational Acceptance #52152208621 — success.
  - D03 Research Integration #52152208427 — success.
  - Async Provider Usage #52152208504 — success.
  - Governed Provider Integration #52152208589 — success.
  - Reconciliation Audit Outbox #52152208609 and Reconciliation Tests #52152208415 — success.
  - D03 Evidence Capture #52152208357 and Trade Discovery Evidence Chain #52152208425 — success.
  - W1 D05 Census #52152208558, DB2-L AST Census #52152208484, Agent Runtime #52152208703 — success.
  - Project Activity Ledger #52152208555 and #52152202801 — success.
- PR #2238 merged without self-approval or branch-protection bypass. No live provider, credentials, paid usage, external transfer, target-site retrieval, supplier communication or deployment.
- Remaining production gap: provider-specific search adapter and provider-origin usage receipt authenticity verifier are still injected contracts; synthetic fixtures are not proof of a live provider. Provider selection/activation and credentials remain separate Owner/deployment gates.


## 2026-12-27 — Exa Search Lite adapter candidate (disabled; acceptance pending)

- Added `src/group_operating_systems/research/exa_search_provider.py`: a disabled-by-default HTTPS Search Lite adapter and provider-response usage verifier. No API key, account, registration, activation, or live external request was created.
- The adapter is bounded to 25 queries per invocation, 10 results per query, 5 QPS, no redirects, TLS certificate verification, highlights only, and Exa's `lite` cached-index mode. It does not invoke Exa Contents or fetch target pages.
- Exa's response `requestId` and `costDollars.total` are validated against raw response bytes, exact SearchRequest identity and exact outbound query bodies. This is HTTPS response-backed evidence, not a cryptographically signed provider attestation.
- Added query-scaled SearchUsageProfile reservations. Exa Lite reserves one usage unit and USD 0.004 per query, capped at 25 queries; the PostgreSQL cost approval verifier remains mandatory for non-zero cost.
- Material data-use risk: Exa default query terms allow query data to be used to improve its services, including model training/fine-tuning; Zero Data Retention is only on paid Growth/Enterprise plans. Starter is free with monthly credits and 10 QPS, but is not a confidential-data plan.
- Only exact Owner-approved PUBLIC queries may ever be sent; no customer data or confidential trade terms. Exa Lite results remain LEAD_ONLY and are not current price/stock/availability evidence.
- Candidate review: `docs/implementation/TIA_EXA_SEARCH_PROVIDER_CANDIDATE_REVIEW_2026-12-27.md`.
- Owner approval required before provider selection/activation, acceptance of Exa's data-use terms, and API-key provisioning. Adapter remains disabled. Acceptance pending exact-head tests.


## 2026-12-27 — PR #2239 merged: disabled Exa Search Lite candidate adapter

- Merge commit: `05b6e60a066b18ef9942a65c0de01d3fe8e3645b`; PR #2239; exact tested head: `63a5208791e88640c754710bc358fe98661d74c7`.
- Added `ExaSearchProviderAdapter` and `ExaSearchUsageEvidenceVerifier` in `src/group_operating_systems/research/exa_search_provider.py`. Adapter defaults to disabled, has no registry entry, API key, provider activation or external call.
- Adapter is limited to Exa Search `type=lite`: exact approved query text, optional canonical country code, moderation and highlights only; HTTPS certificate verification, no redirects/proxies, 5 QPS, at most 25 queries per invocation and 10 results per query. It does not call Contents, request summaries or live-fetch target pages.
- Usage evidence verifier binds exact SearchRequest and normalized SearchResponse, validates outbound request-body fields and hashes, TLS transport assertion, Exa request IDs, provider-reported `costDollars.total`, and each projected lead against raw provider response evidence. This is HTTPS response-backed evidence, not a cryptographically signed provider attestation.
- Group `SearchUsageProfile` now supports query-scaled units/cost and a bounded reservation frontier. Exa Lite reserves one unit and USD 0.004 per query, capped at 25 queries. Runtime rejects under-reserved profiles before invocation; PostgreSQL composition requires the explicit Owner cost verifier for non-zero metered cost, including consumption of free credits.
- Candidate review: `docs/implementation/TIA_EXA_SEARCH_PROVIDER_CANDIDATE_REVIEW_2026-12-27.md`. Material constraint: Exa default Query Data terms permit service improvement/training; Starter has no Zero Data Retention. Only exact Owner-approved PUBLIC queries may ever be sent. No customer/confidential data.
- Exact-head checks all passed on `63a5208791e88640c754710bc358fe98661d74c7`:
  - TIA Async Provider Usage #52154260398 — success.
  - TIA PostgreSQL Persistence Conformance #52154260319 — success; new Exa adapter, usage profile and PostgreSQL Owner-cost gate tests passed.
  - Final Enterprise Batch #52154260334 — success.
  - D03 Research Integration #52154260328 — success.
  - D03 Evidence Capture #52154260336 — success.
  - TIA Operational Acceptance #52154260294 — success.
  - TIA Discovery and Website Provider #52154260321 — success.
  - Trade Discovery Evidence Chain #52154260522 — success.
  - W1 D05 AST Census #52154260303 and DB2-L AST Census #52154260322 — success.
  - Project Activity Ledger #52154260308 and #52154258560 — success.
- PR #2239 merged without self-approval or branch-protection bypass. No API key, provider registration, live search, external transfer, paid plan, payment method, auto-recharge, target-site retrieval, supplier communication or deployment.
- **Owner decision remains open:** accept or reject Exa Starter's query-use terms and approve use of its free monthly credits for PUBLIC queries, or nominate another provider. Until then, Exa remains disabled and no live search is possible.


## 2026-12-27 — Research Lead persistence boundary review (proposal only)

- `CountryDeskSearchLead` / `CountryDeskSearchResult` are currently ephemeral projections from Group Search. `TIAApplication.run_research_desk_as` and `_run_group_search_request_as` return the execution and audit the business action; they do not persist the lead projection or run coverage.
- `DiscoveryCandidate` is a structured pre-counterparty identity record requiring legal name, country, roles, source URL and source name. It is not an appropriate sink for raw SearchLead title/snippet results.
- The current ownership register assigns Counterparty identity/roles/capability to the TIA Counterparty Registry and Source Evidence/Claim Assessments to the TIA Evidence Registry. Raw Research Leads are a distinct observation and must not be misrepresented as either verified identity or source evidence.
- The WP5 inventory currently has `tia_discovery_candidates`, but no Research Desk Lead/Run persistent record family. The AD-023 full decision artifact was not found in this repository; the ownership register still marks Product/Service identity and cross-Business reuse boundary unresolved. No Product/Service master persistence is proposed.
- The data-classification working matrix still has no approved classifications; retention/legal hold remains open; source freshness requires source/field-specific policy and no universal TTL is authorized. A lead linked to a TradeRequest can reveal commercial sourcing intent even when its URL is public.
- Proposal only: create a separate TIA Research Lead observation store, LEAD_ONLY / identity UNRESOLVED / source policy UNKNOWN / no Counterparty link. Default persistence would omit raw query text, provider response bodies and snippet text (retain snippet digest/length only). No persistence without approved classification, retention and freshness policy references.
- Discovery must remain productive: absent persistence policy, return leads and coverage normally as ephemeral results; persistence failure must not suppress successful leads. D03 source-policy unknown/denied only blocks the protected retrieval operation.
- Design packet: `docs/implementation/TIA_RESEARCH_LEAD_PERSISTENCE_AND_DATA_OWNERSHIP_REVIEW_2026-12-27.md`. No schema, API, permission, runtime or production change is included in this review.


## 2026-12-27 — PR #2240 merged: Research Lead persistence boundary review

- Merge commit: `08325ce6058f87a9b3ef7080b8996703257cd1f1`; PR #2240.
- Project Activity Ledger #52154965306 — success.
- Recorded the current ephemeral Research Desk lead projection and its separation from structured `DiscoveryCandidate`, Counterparty identity and D03 source evidence.
- Recorded that the inspected data-classification matrix has no approved classifications, retention/legal-hold remains open, and freshness must be source/field-specific. The full AD-023 decision artifact was not located in this repository; product/service identity persistence remains out of scope.
- Proposed (not implemented) a separate policy-gated TIA Research Lead store: LEAD_ONLY, identity unresolved, source policy unknown, no Counterparty link, no raw query/snippet/provider response persistence by default. Missing policy must never suppress live lead discovery/display.
- No schema, API, permission, runtime, provider, source fetch, external transfer or production change.


## 2026-12-27 — Search provider selection review (Owner decision pending)

- Added `docs/implementation/TIA_SEARCH_PROVIDER_SELECTION_COMPARISON_2026-12-27.md`.
- Current preferred candidate is You.com Web Search API on data-handling posture: its product page states queries/results are not used for model training and Web Search API request/response content is automatically purged; Starter credits are $10 at signup plus $90 after verification, no card, expire after 90 days; search is $5/1,000 calls with up to 100 results and country/language filters.
- Important limitation: You.com's `X-YDC-Usage` header provides billed SKU counts and `estimated_cost_usd`, explicitly an estimate; it is not a provider-generated request ID in the documented response example. A You.com adapter would need a PROVIDER_ESTIMATE cost basis and separate invoice/balance reconciliation, not mislabel it as final cost.
- You.com's AUP prohibits storing significant portions of Search Content without written authorization. The proposed Research Lead store therefore retains references/title/URL and snippet digest only by default, not snippet text or raw response bodies.
- Exa remains a disabled fallback: $10 monthly Starter credits, $4/1,000 Lite requests, max 10 results, cache-only; but default Query Data terms allow service improvement/training and Starter has no ZDR.
- Neither provider is selected or activated. No API key, account, external request, payment method, auto-recharge, paid plan or provider registration exists.
- Owner decision is required on provider choice and exact public-query data terms before any adapter activation.


## 2026-12-27 — PR #2241 merged: You.com vs Exa search provider selection packet

- Merge commit: `c76704cc8c2c9617cfa69a4829217346aa42bfc7`; PR #2241.
- Project Activity Ledger #52155325539 — success.
- The decision packet ranks You.com Web Search API as preferred on data-handling posture (no model training; Web Search API ZDR per provider product page; $100 free credit without a card; country/language targeting and up to 100 results).
- You.com `X-YDC-Usage` reports billed SKU counts and an explicitly estimated cost; it is not to be represented as a final charge. A future adapter requires an explicit PROVIDER_ESTIMATE cost basis and reconciliation.
- You.com AUP limits storage of significant Search Content; proposed Research Lead persistence remains metadata/reference-only by default.
- Exa remains a disabled fallback. No provider selection, account, API key, provider registration, activation, external request, credit consumption, payment method, auto-recharge, paid plan or deployment.
- Owner decision required before any provider is selected or activated.


## 2026-12-28 — PR #2248 merged: PostgreSQL provider-account quotas wired into TIA search runtime

- Merge commit: `c4a6919391b13a1a922e8feac6aae8c5269065c7`; PR #2248.
- Connected the shared PostgreSQL minute/day account limiter to the Group governed search executor used by TIA. Primary and fallback have separate opaque `provider_account_ref` configuration and their own provider-account limit rows.
- Enabled/ready providers cannot be composed through PostgreSQL without an existing exact account/provider/service limit row. No quotas are inferred; deployment must provision actual contract limits before enabling a provider.
- Account quota reservation now runs after the Business usage reservation and before adapter I/O. A definitive account quota denial releases the Business usage reservation and produces a typed `ProviderInvocationNotStarted`; the failover router switches only on that exact account-quota cause. Unknown/disabled/missing configuration, authorization denials, accounting failures and ambiguous post-invocation outcomes do not trigger quota fallback.
- Exact-head acceptance checks all succeeded on `91010e6ba9e425e2d0a220328cbd0f6b007149ed`: Enterprise Batch, PostgreSQL Persistence Conformance, TIA Operational Acceptance, Governed Provider Integration, Async Provider Usage, Research Desk Contract Tests, Reconciliation, D03 Evidence Capture, Trade Discovery Evidence Chain, DB2-L/W1 D05 Census and Project Activity Ledger.
- This supersedes the prior checkpoint statement that the shared account limiter was not yet connected to the search runtime. The runtime guard is now wired; actual enforcement becomes active only when deployment supplies account refs and provisions exact provider/account/service limits for enabled providers.
- No provider credentials, account provisioning, activation, external request, balance polling, free-credit consumption, paid billing, auto-recharge, target-site retrieval, model transfer, supplier communication or production deployment occurred. Adapters remain disabled by default.


## 2026-12-28 — PR #2249 merged: prevent duplicate partial-search failover

- Merge commit: `3c236a7cccfde2925d3c03c0f790545f530ea2bf`; PR #2249, exact tested head `7c1d1e56beea41c95facf026cabc821a9e9e8c00`.
- When You.com (or another primary) completes some query cells and reports definitive rate-limit/credit exhaustion for the remainder, the router now preserves the completed primary results and does not replay the entire request through Exa. The API exposes `fallback_blocked_reason=partial_primary_completion_requires_exact_subset_disclosure`.
- Full-request fallback remains permitted only when the primary has completed no query cells and the failure is definitive. Exact request disclosure is not reused for a modified subset; a separately prepared subset authorization is required before partial retry can be implemented.
- Exact-head checks all succeeded: Enterprise Batch #52372132791; PostgreSQL Persistence Conformance #52372132720; TIA Operational Acceptance #52372132639; Async Provider Usage #52372132740; Research Integration Contract Tests #52372132645; D03 Evidence Capture #52372132634; Trade Discovery Evidence Chain #52372132702; DB2-L/W1 D05 Census #52372132760 and #52372132781; Project Activity Ledger #52372132663.
- Current search health handling is registry-state-aware (known healthy/degraded/unhealthy) but is not a dynamic, durable circuit breaker with rolling failure windows, half-open recovery probes or concurrency-safe shared transitions. That remains an engineering gap before live provider activation.
- No credentials, provider activation, live external calls, credit consumption, paid billing, target-site fetch, model transfer, supplier communication or production deployment occurred.


## 2026-12-28 — PR #2250 merged: explicit dual-provider deployment registry

- Merge commit: `34977b42eefd848170e89fd6c829fdbfd4d67f20`; exact tested head `aeb6317db9e57f8f174686046c89269065dd9467`.
- Added Group-owned `build_default_search_provider_registry`: You.com Web Search is the default primary and Exa Search Lite the fallback, both registered disabled/unready/unknown/non-conformant by default.
- Activation requires deployment-injected lazy secret providers plus explicit enabled, ready, healthy and conformance-passed state. The factory does not read/invoke secrets, create accounts, set usage/disclosure policy, perform network calls or activate providers.
- Both registrations are restricted to PUBLIC-classified web search. Provider-specific runtime, Foundation disclosure, provider/account/service quota and usage receipt verification remain independently required.
- Exact-head Enterprise Batch, Async Provider Usage, Contract Tests, PostgreSQL Conformance, D03 Evidence Capture, Trade Discovery Evidence Chain, both Census checks and Project Activity Ledger succeeded.
- No provider credentials/accounts, activation, live calls, credit consumption, paid usage or deployment.


## 2026-12-28 — PR #2251 merged: durable adaptive provider circuit breaker

- Merge commit: `5c1195a17189512f8c92feeefdc125ca8fd9d890`; exact tested head `1f1e5fb10305cbeb2fefe480e8a000c4f110318a`.
- Added Group-owned CLOSED/OPEN/HALF_OPEN provider circuit state, in-memory reference implementation, and PostgreSQL row-lock implementation scoped by opaque account reference + provider + service. Migration: `0003_create_provider_search_circuit_states.sql`.
- Governed search acquires the circuit before Business usage reservation and provider I/O. Only verified `provider_rate_limited` response failures increment the breaker; successful verified responses close/reset it. Open circuits block pre-invocation and existing failover can use the separately governed fallback. No health probes.
- PostgreSQL TIA Search composition wires the durable circuit store when an exact provider account reference is configured. Default policy is conservative application configuration, not provider quota.
- Exact-head Async Provider Usage, Enterprise Batch, PostgreSQL Conformance, Contract Tests, Operational Acceptance, D03 Evidence Capture, Trade Discovery Evidence Chain, Census and Project Activity Ledger checks all succeeded.
- No credentials, provider activation, external API calls, credit consumption, paid usage or deployment.
- Remaining before live API calls: exact failed-subset disclosure/retry, provider usage estimate-to-invoice reconciliation, end-to-end deployment configuration and live smoke-test runbook. Research lead persistence and D03 source/model-transfer/AD-058 boundaries remain separate gates.


## 2026-12-28 — PR #2252 merged: exact fallback subset disclosure preparation

- Merge commit: `dc57efdcba9b6d04f84c68d27b1c309b5cfaca47`; exact tested head `8341d03e24f09a3bfed86b7d572d938cc95466bc`.
- Added a fallback-provider-only disclosure preparation method for an explicitly selected non-empty set of exact query IDs from the current Research Desk plan. The derived subset plan digest binds the original plan digest, request/version, selected IDs and complete selected query payloads.
- Added authenticated `POST /api/v1/tia/requests/{request_id}/research-desk/subset-disclosure`. The response identifies the fallback provider/service, exact subset payload digest, task ID, Foundation approval request/evidence reference and selected queries.
- Subset preparation rejects unknown/duplicate IDs and verifies selected query payloads match the current plan exactly. It performs no provider invocation or usage reservation; the full-request approval cannot authorize this changed payload.
- **Execution of a subset retry remains intentionally unavailable.** Prior Research Desk run/query coverage is ephemeral, so the service cannot yet prove that selected cells were actually incomplete in a prior run. Do not accept client-supplied query IDs as proof and do not replay completed cells. Next engineering slice: establish an attested prior-run coverage record with exact completed/incomplete query IDs, response provenance and idempotent run identity; then bind subset execution to that record and its separately approved disclosure.
- Exact-head checks all succeeded on #2252 head: Final Enterprise Batch #52375338659; PostgreSQL Persistence Conformance #52375338793; TIA Operational Acceptance #52375338712; TIA D03 Research Integration Contract Tests #52375338745; DB2-L AST Census #52375338663; W1 D05 AST Census #52375338634; Project Activity Ledger #52375338703 and #52375329537.
- No credentials, provider activation, external calls, usage reservation, credits, paid usage or production deployment occurred.

## 2026-12-28 — PR #2253 merged: You.com cost-basis persistence and billing reconciliation review

- Merge commit: `4d3e54889535007a0bad6735ea1f12b0b601aff2`; documentation-only review.
- Identified an end-to-end provenance gap: You.com adapter/verifier labels X-YDC-Usage estimated_cost_usd as `PROVIDER_ESTIMATE`, but the governed executor passes only amount/units to usage settlement. PostgreSQL/SQLite reservation records and provider-usage outbox store `actual_cost` without preserving `cost_basis`; Foundation usage projection/digest likewise omits the basis.
- Consequence: after persistence/restart/reporting, a consumer cannot reliably distinguish a provider estimate from provider-reported final cost. This does not establish any actual overcharge or final invoice amount.
- Review defines the next implementation slice: preserve immutable cost basis through receipt → usage reservation → outbox → Foundation audit digest and internal reporting; keep later authenticated account-period invoice/billing evidence as separate append-only evidence. No aggregate invoice should be arbitrarily allocated to requests.
- No You.com balance/invoice API is assumed to exist; exact provider source, granularity, authentication, terms and semantics must be verified before integration. No account access, credentials, live API, credit use, paid billing, auto-recharge or deployment occurred.
- Project Activity Ledger for the docs PR #52377394839 — success.


## 2026-12-28 — PR #2254 merged: provider usage cost-basis persistence

- Merge commit: `8870bc7aca7fb9c224df2984aa93d771de238db3`; exact tested head: `63ec849c1fd3f095208839a6d34d118a4b91f88a`.
- Carries the typed `ProviderUsageReceipt.cost_basis` through governed provider execution into SQLite/PostgreSQL usage settlement, reservation readback, provider-usage audit outbox, and Foundation audit v3 projection/digest.
- Adds PostgreSQL migration `0004_add_provider_usage_cost_basis.sql` and SQLite additive initialization migration. Legacy reservation rows remain NULL/UNKNOWN; pre-invocation events use UNKNOWN. Supported bases: `PROVIDER_REPORTED`, `PROVIDER_ESTIMATE`, `FIXED_RATE_ESTIMATE`, `ZERO_COST`, `UNKNOWN`.
- Preserves exact v1/v2 Foundation event compatibility. TIA provider-tool settlement audit metadata and digest now bind the cost basis.
- Exact-head 13/13 checks succeeded: governed provider integration, Enterprise Batch, TIA Agent Runtime, reconciliation, async provider usage, two census checks, reconciliation outbox, two append-event checks, contract tests, operational acceptance and PostgreSQL conformance.
- This closes cost-basis provenance loss; it does **not** implement invoice/balance reconciliation. You.com `estimated_cost_usd` remains PROVIDER_ESTIMATE, not a final invoice. Authoritative account-period billing evidence must be a separate append-only evidence event; do not silently overwrite or arbitrarily allocate aggregate invoices to requests.
- No provider account/credential provisioning, activation, live API request, balance/invoice retrieval, credit consumption, paid usage, auto-recharge or deployment occurred. Existing disclosure, quota, D03, model-transfer and production gates remain unchanged.


## 2026-12-28 — PR #2256 merged: Research Run Coverage persistence decision packet

- Merge commit: `aa584bab2c5d15cef3800291525628d964c432de`; exact tested head: `5912f53731ed3417dd6df7a488da0221101b44de`.
- Added `docs/implementation/TIA_RESEARCH_RUN_COVERAGE_PERSISTENCE_DECISION_PACKET_2026-12-28.md` to define the minimum payload-free operational coverage record required before exact incomplete-query subset execution can be enabled.
- The packet distinguishes Research Run Coverage from Research Lead history, Counterparty identity and D03 evidence. Proposed fields include exact Business/request/version scope, plan and payload digests, provider/disclosure lineage, query-ID coverage sets, reason-coded outcomes, usage references and timestamps; no query text, provider bodies, snippets, titles or URLs.
- Owner decisions remain required for classification, audience/purpose, retention/legal hold, freshness and provider/source metadata-storage rights. Recommended starting class is BUSINESS_CONFIDENTIAL but is not approved by the packet. No retention period or deletion behavior is inferred.
- Option A remains active: current ephemeral Research Desk discovery remains productive; durable run coverage and subset execution stay unavailable until policy decisions are recorded and D02 implements/tests the approved controls.
- Exact-head Enterprise Batch and both Project Activity Ledger append-event checks passed. Documentation only; no schema/API/runtime/provider/production change.


## 2026-12-28 — PR #2257 merged: provider billing reconciliation evidence review

- Merge commit: `a3413c71814f280bccb2906715f82887cd72efeb`; exact tested head: `7fcd2bd36a46628e7580dd26ec8819087dc8227b`.
- Added `docs/implementation/TIA_SEARCH_PROVIDER_BILLING_RECONCILIATION_EVIDENCE_REVIEW_2026-12-28.md` from current official You.com and Exa billing documentation.
- You.com: `X-YDC-Usage.estimated_cost_usd` remains PROVIDER_ESTIMATE; documented Account Balance API is a billing-entity balance snapshot; Rate Card API supplies SKU/list-price/effective-date references but excludes contract rates, volume discounts and credits. Dashboard usage history is documented; no historical per-key usage or invoice-download API was found in the reviewed public docs.
- Exa: request `costDollars.total` remains response-backed PROVIDER_REPORTED evidence, not a cryptographically signed invoice. Official Team Management Get API Key Usage provides key/period aggregate totals and cost breakdown, requires team enablement and a dedicated service key, and limits lookback to 180 days. The response's `api_key_id` is documented as the key secret and must be redacted; use stable public ID.
- Reconciliation design separates request receipts, provider API-key period reports, account balance snapshots, rate cards and invoices. Period/account aggregates never overwrite or get allocated to individual requests without exact provider linkage or an approved deterministic rule.
- Documentation only. No billing API call, account/dashboard access, credentials, Team Management enablement, provider activation, balance probe, credit use, paid usage, auto-recharge, plan upgrade or deployment.


## 2026-12-28 — PR #2258 merged: provider decision-record refresh

- Merge commit: `2faea0c23b87bd7e0cead6d69a2d212d2a6c668e`; exact tested head: `c590b03541b144bf82e2bfa7de8773bdea6471bd`.
- Updated the earlier You.com cost-basis review to mark its implementation sequence complete under #2254 and link current billing-source findings.
- Updated the provider comparison record: Owner-approved order is You.com Web Search Primary / Exa Search Lite Fallback, reversible; terms acceptance and selection do not activate either provider.
- Added explicit current You.com account-balance/rate-card and Exa Team Management period-usage facts, including the Exa secret-bearing `api_key_id` redaction rule.
- Exact-head Enterprise Batch and both Project Activity Ledger checks succeeded. Documentation only; no billing access, credentials, external calls, provider activation or deployment.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2260 merged:** PR #2260 merged to `main` by squash as `78f15144cbfc0239a6cc51a61cacd858bc5d9704` from exact validated head `cbb8b74ac912b033c05ecc3e6cab6b97368cfc17`. Added payload-free TIA Research Run Coverage persistence with SQLite/PostgreSQL repositories, exact Business-scoped readback, idempotency, provider/query coverage metadata, opaque usage reservation references, PostgreSQL runtime wiring and API run ID/persistence status. Search leads/results remain available if the coverage store is unavailable; in that case no run ID is issued and subset retry cannot claim eligibility. Corrected migration ordering so `tia.research-run-coverage` is applied before `tia.business-security` enables RLS for the table, and added a regression assertion for this ordering. Exact latest-head checks all SUCCESS: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. Main's post-merge Project Activity Ledger also SUCCESS. This is durable coverage metadata only: no raw query text, snippets, result titles/URLs, provider bodies or secrets are persisted. Exact subset-retry execution remains the next implementation increment; it must be bound to a persisted prior run, exact same Business/request version/plan/payload digest and server-recorded incomplete/not-started IDs, with no replay of successful IDs, separate exact subset disclosure and separate provider usage reservation/receipt. Ambiguous timeouts remain ineligible. No provider account setup, credentials, activation, live calls, credit consumption, paid usage, migration application, deployment, external model transfer or supplier communication occurred.

### Next integrated execution

1. Implement persisted-run-bound exact subset retry and its authenticated API, with server-side eligibility derived exclusively from the stored prior run.
2. Require exact Business/request/version/plan/payload binding; reject cross-Business, stale version, changed payload, successful-query replay, arbitrary client query IDs and ambiguous outcomes.
3. Prepare a distinct exact-subset disclosure and obtain a distinct usage reservation/receipt for the selected subset; retain prior-run lineage and idempotency.
4. Add adversarial application/API/PostgreSQL tests for partial provider results, retry idempotency, no duplicate successful queries, scope/version mismatch, persistence unavailable and ambiguous timeout.
5. Then connect durable run coverage to real TIA workspace/API presentation and continue the production-first end-to-end research journey. Provider activation and live external operations remain separately Owner-gated.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2261 merged:** PR #2261 merged to `main` by squash as `5a3a011216224a2273f6f8ab9d0936bc26b9a5c5` from exact validated head `9a543c68c75464d44ad333ec1bfb2a88bf8e7fbb`. Added persisted-run-bound exact subset retry. Retry eligibility is derived server-side from the exact Business-scoped prior run: definitive `provider_rate_limited` failures explicitly marked retryable, plus queries the provider never started. Typed provider failures are persisted as incomplete; only the known definitive rate-limit category is retryable. Transport/unknown-outcome exceptions do not create a retry-eligible persisted run, so ambiguous timeouts cannot be replayed by asserting query IDs from the client. Current TradeRequest ID/version, full plan digest and payload digest must exactly match the prior run; completed IDs and arbitrary IDs are rejected. Retry disclosure is a distinct exact-subset approval with the prior run in evidence lineage and a task identity bound to that prior run and subset. Authenticated CSRF-protected endpoints expose retry disclosure preparation and execution. Execution uses a distinct governed invocation and usage reservation through the primary provider. Coverage is accumulated across the prior run and retry, including cumulative completed IDs and `prior_run_id`, preventing later replay of successful queries. Exact latest-head CI all SUCCESS: PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. Mainline merge is verified; post-merge W1 D05 and Project Activity Ledger runs were queued at checkpoint time. No provider credentials/accounts, activation, live calls, credit consumption, paid usage, migration application, deployment, model transfer or supplier communication occurred.

### Next integrated execution

1. Connect the persisted run/retry lineage to the actual TIA workspace/API presentation so users can inspect prior runs, exact coverage, retry eligibility and approval status without exposing internal receipts or raw provider payloads unnecessarily.
2. Add provider-specific fallback retry only when it has a separate exact subset disclosure and usage reservation/receipt for that provider; never reuse primary approval across providers.
3. Continue the real trade research path from search leads into source inspection under D03 source-specific grants, evidence capture/read-back, counterparty/product/capability linkage and comparable-offer workflow.
4. Keep provider activation, account/credential provisioning, live external calls, paid usage and production deployment separately Owner-gated.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2262 merged:** PR #2262 merged to `main` by squash as `aa5215e95052ea91c5a21fdf92a92b9800a49158` from exact validated head `b6417d7de0806a04e4e754480a48d7d08ed3b821`. Added bounded `list_for_business` reads to SQLite and PostgreSQL Research Run Coverage repositories; an audited TIA application read authorized by `tia.request.read`; and `GET /api/v1/tia/requests/{request_id}/research-desk/runs` with exact Business scoping. TIA Workspace now displays persisted run history for the selected request: run ID/status/time, request version, provider attribution, query coverage counts and IDs, server-derived retry eligibility, stale-version warning and prior-run lineage. It deliberately does not expose raw query text, snippets, provider response bodies, secrets or opaque usage reservation references. The panel is read-only; retry still requires the distinct exact-subset disclosure approval and governed retry endpoint. Exact latest-head CI all SUCCESS: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA Async Provider Usage, TIA Adaptive Country Intelligence Integration, TIA D03 Research Integration Contract Tests, TIA Discovery and Website Provider Tests, TIA Trade Discovery Evidence Chain Acceptance, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. Post-merge mainline Web Build, Playwright E2E, W1 D05 and Project Activity Ledger were running at checkpoint time. No provider activation, credentials, live calls, credit consumption, paid usage, deployment, model transfer or supplier communication occurred.

### Next integrated execution

1. Add the initial Research Desk run flow to TIA Workspace: plan preview, exact provider-bound disclosure preparation, visible approval state and execution only after the approval is confirmed.
2. Add UI controls for exact-subset retry: select only server-eligible IDs, prepare a distinct prior-run-bound disclosure, refresh approval status, and execute only when approved; retain separate idempotency keys for disclosure and execution.
3. Continue from lead discovery into D03-authorized source inspection, evidence capture/read-back, counterparty/product/capability linkage and comparable supplier-offer intake.
4. Keep account/credential provisioning, provider activation, live external calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2263 merged:** PR #2263 merged to `main` by squash as `4ac2e7c95597093ed15aa153bfac093ab804d679` from exact validated head `7cf0fc26d4e8d73d7583d09c21038715c2a330d9`. TIA Workspace now has a governed Research Desk flow: plan preview (no provider I/O), exact provider-bound disclosure preparation with query payload preview and Foundation approval request/evidence references, approval status refresh, and execution only after primary disclosure status is APPROVED. The workspace displays execution results, lead count, query coverage, fallback use and persisted run status. It also supports exact-subset retry from server-derived eligible IDs with separate disclosure and execution keys. Backend idempotency is stable against client-key rotation for provider execution; the Group usage executor rejects an existing reservation before adapter I/O. Initial full-plan execution uses a stable task execution key. A run already persisted for the same request version and plan digest blocks full-plan replay. A prior retry parent may have only one child; use that child for the next retry, and the history API removes parent eligibility. Retry must cover the complete server-eligible frontier, and completed/arbitrary IDs are rejected. Initial disclosure retains its rotating-key anti-replay protection; the workspace retains that key in session storage when available, with the server remaining authoritative. Exact latest-head CI all SUCCESS: Owner Dashboard Web Build, Owner Dashboard Playwright E2E, PostgreSQL Persistence Conformance, Final Enterprise Batch Acceptance, TIA Operational Acceptance, TIA D03 Research Integration Contract Tests, TIA DB2-L AST Census, W1 D05 AST Census and Project Activity Ledger. Post-merge mainline Web Build, Playwright E2E, W1 D05 and Project Activity Ledger were queued at checkpoint time. No provider activation, credentials, live calls, credit consumption, paid usage, deployment, migration application, model transfer or supplier communication occurred.

### Next integrated execution

1. Verify and surface the Owner approval workflow in the TIA Workspace, with an explicit navigation path to the canonical Foundation approval record; do not create a parallel approval system.
2. Continue the trade journey after discovery: D03-authorized source inspection, evidence capture/read-back, claim assessment, entity resolution, and linking verified product/capability claims to TIA counterparties.
3. Build comparable supplier-offer intake and commercial evaluation only from supplier-confirmed, current evidence; preserve the distinction between leads, capability claims, availability and binding offers.
4. Keep provider account/credential provisioning, activation, live external calls, paid usage, model transfer, supplier communication and deployment separately Owner-gated.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2264 merged:** PR #2264 merged to `main` as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7` from exact tested head `2d0f7a02ce0d0776f7abb153cfc239143b522468`. TIA now exposes the existing Foundation `research.search.disclosure` ApprovalRequest decision through `POST /api/v1/tia/research-disclosures/{approval_request_id}/decision`. The adapter requires a live authenticated Owner context, exact Business scope, exact disclosure action, exactly one registered `evidence://` record attached to the same ApprovalRequest, the expected `search-disclosure-approval.json` evidence filename/resource binding/uploader, and integrity-verified status before delegating to the canonical Foundation `decide_approval_request` workflow. The final authority, decision validation, evidence integrity re-read and audit remain Foundation-owned; no parallel approval system is created. TIA Workspace now presents explicit approve/reject controls for primary and fallback provider disclosures, including exact-subset retry disclosures; rejection requires a reason. Provider execution remains independently governed and requires the exact current approval for the exact provider/service/payload. Exact PR-head CI all SUCCESS: Owner Dashboard Web Build (#91), Owner Dashboard Playwright E2E (#89), Final Enterprise Batch Acceptance (#5457), TIA DB2-L AST Census (#1370), W1 D05 AST Audit Producer Census (#1527) and Project Activity Ledger (#25316). Post-merge mainline Owner Dashboard Web Build (#92) was queued at checkpoint time and must be verified after documentation updates. No actual Owner decision was made; no provider activation, credentials, external search, credit consumption, paid usage, model transfer, supplier communication, migration or deployment occurred.

### Next integrated execution

1. Verify post-merge mainline build/E2E and Project Activity Ledger after this checkpoint.
2. Continue from authorized D03 source reads/evidence capture into TIA claim assessment and counterparty/product/capability linkage. The current WP5 evidence catalogue still records that ClaimAssessment has repository primitives but no authorized TIAApplication/API create/list workflow; permission, classification semantics, source hierarchy, corroboration and claim-specific freshness must be made explicit before adding a write path.
3. Continue comparable supplier-offer intake and landed-cost/risk/time comparison using current supplier-confirmed facts only.
4. Keep provider account/credential provisioning, provider activation, live external calls, paid usage, external model transfer, supplier communication and deployment separately Owner-gated.


> **POST-MERGE VALIDATION UPDATE — 29 December 2026:** After PR #2264 merged as `c429ec8ca449ecff12f5d2c1fc8bf2ca23fd50b7`, mainline Owner Dashboard Web Build (#92), Owner Dashboard Playwright E2E (#90), W1 D05 AST Audit Producer Census (#1528) and Project Activity Ledger (#25320) all completed SUCCESS. The exact PR-head checks also all completed SUCCESS. The subsequent checkpoint/handover commits are documentation-only and do not change executable code; the next integrated PR's Project Activity Ledger check will reconcile those latest documentation commits. Current documented mainline head at this update: `f2a3ad816f76ffd98e925db8d21d0e8647bbb232`.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2265 merged:** PR #2265 merged to `main` as `984a641335bfeff2cd15d3d6ddbb20e0d9178b00` from exact tested head `43a6769caed9a40e1d9a56fea2ecb9e938dc267f`. TIA Workspace now renders every lead returned by the initial Research Desk run and exact-subset retry, with provider identity, query ID, title and source URL. Only HTTP(S) URLs without embedded username/password are clickable; unsafe or credential-bearing URLs are omitted as links. Every result is explicitly `LEAD ONLY`, not verified identity, product capability, stock, supplier-confirmed availability or binding offer. The result panel is session-visible only; persisted Research Run History remains payload-free and stores coverage metadata, not raw provider result content. Exact PR-head CI all SUCCESS: Owner Dashboard Web Build (#93), Owner Dashboard Playwright E2E (#91), Final Enterprise Batch Acceptance (#5458) and Project Activity Ledger (#25336). No raw lead persistence, DiscoveryCandidate/Counterparty promotion, target-site retrieval, supplier contact, provider activation/invocation, credential setup, credit consumption, paid usage, model transfer or deployment occurred.

### Next integrated execution

1. Connect the existing D03-authorized source/evidence read-back to TIA's evidence/claim review without duplicating D03's ResearchEvidence master or bypassing exact request/project/version bindings.
2. Reconcile the missing authorized TIA ClaimAssessment create/list facade/API. The field catalogue marks the classification semantics, source hierarchy, corroboration and claim-specific freshness as unresolved; D05 EC-08 currently has a finite action list and does not include a ClaimAssessment mutation action. Do not mislabel an assessment as `tia.evidence.add` or silently add an unapproved permission/action.
3. Link reviewed product/capability claims to counterparties and proceed to supplier-confirmed comparable-offer intake.
4. Keep provider activation, account/credential provisioning, live calls, paid usage, external model transfer, supplier communication and deployment separately Owner-gated.


> **AUTHORITATIVE CONTINUATION UPDATE — 29 December 2026, PR #2266 merged:** PR #2266 merged to `main` as `ecd972562aa2c6b55e6e44dc9699f3cef1dfe5f0` from exact tested head `6bd677f84fbc48b9391781d9bbec0bfd6f5f0bda`. TIA now has a read-only `GET /api/v1/tia/requests/{request_id}/d03-evidence` endpoint and Workspace panel. It resolves only the immutable D03 project link for the exact current TradeRequest version and authoritative Foundation Group/Company/Business scope; no caller-supplied project ID is accepted. It rechecks the active D03 project/version and reads the D03 evidence page through the existing D03 read port. TIA request-read authorization and D03 `research.read` remain separate gates; D03 owns the evidence master and read audit. The API exposes only evidence ID/version/status, source ID, sanitized HTTP(S) source URL, publisher/title, publication/retrieval timestamps and D03 verifier metadata; it does not expose document refs, object storage locations, bytes or content hashes. Pagination and incomplete/denied states remain explicit. Exact PR-head CI all SUCCESS: TIA Operational Acceptance (#674), TIA PostgreSQL Persistence Conformance (#1161), TIA D03 Research Integration Contract Tests (#604), Owner Dashboard Web Build (#96), Owner Dashboard Playwright E2E (#94), Final Enterprise Batch Acceptance (#5460), TIA DB2-L AST Census (#1372), W1 D05 AST Audit Producer Census (#1530) and Project Activity Ledger (#25368).

**Operational limitation remains explicit:** the view requires both the D03 research read port and the TIA-owned immutable project-link repository to be configured. The PostgreSQL link repository is optional in the current composition and its migration has not been applied. If no current link exists, the API returns `NOT_LINKED` or `STALE_LINK` without making a D03 read. This PR does not create project links. The current D05 EC-08 finite action set does not include a TIA project-link creation action; do not add a write route or reuse `tia.request.update`/ `tia.evidence.add` as a substitute without a separate exact action/permission disposition. No migration was applied, no D03 source was fetched, and no provider/supplier/production external side effect occurred.

### Next integrated execution

1. Resolve the authorized TIA-to-D03 project-link creation lifecycle: identify an already authorized creator or prepare the exact permission, action/resource/scope, audit, idempotency and immutable-version decision packet. Keep the current read-only panel and fail-closed NOT_LINKED/STALE_LINK behavior until that is resolved.
2. Once an exact link exists, surface D03 evidence metadata beside the discovered leads and enable field-level claim-to-evidence review without copying D03 masters.
3. Reconcile the missing authorized TIA ClaimAssessment write facade/API; its classification semantics, source hierarchy, corroboration and claim-specific freshness remain unresolved and D05 action coverage is finite.
4. Continue supplier-confirmed comparable-offer intake and commercial evaluation.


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

## 2027-01-01 continuation — PR #2274 and #2275 merged: durable Research Run attempts and visible unresolved history

### PR #2274 — durable provider-attempt intent

- PR #2274 merged to `main` as `e8a885ce7f08da5719299259e8be4bc040d44034` from exact tested head `d3dcd03f4aa0a424228b2ec76f15f45cedb2078a`.
- Added append-only SQLite/PostgreSQL `tia_research_run_attempt_events` lifecycle records with `STARTED`, `FINALIZED`, and `UNKNOWN`, exact Business/request binding, stable run identity, planned query IDs and digests. The STARTED intent is recorded before provider invocation; exceptions produce UNKNOWN. Final coverage remains separately persisted.
- Added PostgreSQL migration v2 for attempt events and business-security RLS migration v6 without rewriting prior migration history. No raw query text, provider request/response bodies, snippets or customer payloads are stored in the attempt log.
- A process interruption after STARTED and before a terminal event leaves an unresolved durable attempt. Such an attempt is not eligible for automatic retry.

### PR #2275 — authenticated attempt-history read and TIA Workspace projection

- PR #2275 merged to `main` as `a0753b7dfc55639696be15aee839bf0ca4883f34` from exact tested head `168d7dbf049558b2c38de85248b37dd5427faa63`.
- Added request-scoped repository reads in SQLite and PostgreSQL, filtered by exact `business_id` and `request_id`, with a dedicated composite index migration v3 on `(business_id, request_id, event_sequence)`.
- Added authenticated `GET /api/v1/tia/requests/{request_id}/research-desk/attempts`, protected by the existing `tia.request.read` authorization and audit boundary. The endpoint returns payload-free lifecycle metadata only and discloses when the bounded 200-event view may be truncated.
- TIA Workspace now shows the latest lifecycle state per run/provider/service. STARTED without a later terminal event is displayed as **UNRESOLVED — DO NOT AUTO-RETRY**; UNKNOWN is also explicitly non-replayable. A truncated history is disclosed rather than treating an incomplete view as proof that no older unresolved attempt exists.
- Exact-head validation: build, PostgreSQL conformance, enterprise batch, operational acceptance, contract tests, dashboard E2E, adaptive-country intelligence, D03/TIA provider contracts, evidence-chain, EC07 mirror and group-task contract checks all completed **SUCCESS**.
- The CI cycle also exposed pre-existing year-boundary test fixtures with expired synthetic grants/approvals and a non-frozen D09 capacity assessment clock. Test fixtures were corrected to remain deterministic; no runtime authorization, grant or production policy was relaxed.

### Current boundary and next integrated execution

- The attempt-history endpoint is read-only. It does not reconcile or resolve an ambiguous provider outcome, and it does not authorize retries.
- Next: design and implement exact-subset retry using completed durable coverage plus persisted prior-run lineage, exact disclosure authorization for the changed subset, and idempotent attempt linkage. Any unresolved STARTED/UNKNOWN attempt remains blocked from automatic replay unless an independently verifiable provider receipt or Owner-authorized reconciliation path resolves it.
- Do not invent a universal TTL or retention rule. Keep classification/retention and legal-hold decisions at their approved governance boundary.
- No provider account or credentials were provisioned, no provider was activated, no external search/provider request or health probe was made, no free credit or paid usage was consumed, no target-site retrieval, model transfer, supplier communication, migration application, production deployment or cutover occurred.

## 2027-01-01 continuation — PR #2276 merged: unresolved provider attempts block exact-subset retry

- PR #2276 merged to `main` as `d8183b718e39abb71a699ceeae7b45b87c7bfdd0` from exact tested head `0cd4224b68fa866ab611cbe0148c96198c0ba557`.
- `_build_research_desk_retry_subset_as` now requires the durable attempt-history repository read before deriving retry eligibility. A missing attempt-history read contract fails closed.
- Latest lifecycle event per provider/service is evaluated. Any latest `STARTED` or `UNKNOWN` blocks retry until provider outcome reconciliation; `FINALIZED` allows the existing persisted-coverage eligibility checks to proceed.
- A 200-event bounded history is treated as potentially truncated and blocks retry rather than assuming the visible subset proves completeness. Events are checked against the exact prior run, TradeRequest and Business scope.
- Legacy coverage rows with no attempt events retain the existing coverage-based retry path; no event history is fabricated for older runs.
- Exact-head contract tests, operational acceptance, enterprise batch, PostgreSQL conformance, DB2-L census, W1 census and append-event all completed **SUCCESS**.
- No automatic resolution of UNKNOWN was introduced. No retry of unresolved work, provider activation, external provider call, credentials, billing, model transfer, supplier communication or deployment occurred.

### Next integrated execution

1. Reconcile ambiguous attempts through a separately evidenced provider receipt or explicit authorized reconciliation action; do not auto-replay STARTED/UNKNOWN.
2. Complete the retry lifecycle end-to-end with durable child-run lineage, exact-subset disclosure, usage reservation, provider-attempt events and coverage linkage; verify the disclosure is bound to the exact selected query subset and provider/service/version.
3. Add user-facing resolution status only when backed by a durable reconciliation record; otherwise keep the attempt unresolved.

## 2027-01-01 continuation — PR #2277 merged: durable parent lineage for retry attempts

- PR #2277 merged to `main` as `b6854bd211c21c1747515cde0fda3695347199e8` from exact tested head `28f2ae0ee265d6f6fbe869e843d712ea69874141`.
- Extended the append-only attempt event with optional `prior_run_id`; old records remain readable as parentless events. SQLite and PostgreSQL serializers preserve the parent link in the existing immutable `record_json` payload, so no table rewrite or migration was needed.
- Retry execution now carries its parent run ID through STARTED, UNKNOWN and FINALIZED events. The authenticated attempt-history endpoint and Workspace show the parent link.
- Before deriving another retry subset, TIA inspects request-scoped attempt history. If a retry child attempt already exists for the selected parent but no durable child coverage record was committed, another subset is blocked. This prevents an ambiguous child attempt from being bypassed by selecting a different subset against the original parent.
- Request and Business scope are validated across the full bounded event read; a 200-event result fails closed because lineage completeness cannot be proven.
- Exact-head build, contract tests, PostgreSQL conformance, enterprise batch, operational acceptance, dashboard E2E, adaptive-country intelligence, D03/TIA provider contracts, trade-discovery evidence chain, DB2-L census, W1 census and append-event all completed **SUCCESS**.
- No provider invocation, automatic replay, provider activation, billing, external transfer, supplier communication or deployment occurred.

### Current next step

- The retry path now has durable parent lineage and blocks unresolved/orphan child attempts. Continue by validating the exact subset disclosure → governed invocation → usage settlement → attempt FINALIZED → child coverage transaction as one complete retry lifecycle, including idempotent replay after commit acknowledgement loss. Keep unresolved attempts blocked until independently evidenced reconciliation; do not invent a reconciliation status or infer provider completion from a UI action.

## 2027-01-01 continuation — PR #2278 and #2279 merged: exact retry finalization and durable replay

### PR #2278 — exact executed subset in FINALIZED event

- PR #2278 merged to `main` as `b2241e4abb8e17094e7db5867d54911c07fa45d6` from exact tested head `5f1cda00cb416bc45d90c28152661fdf0785dab5`.
- Retry coverage persistence now receives the exact `attempt_search_request` separately from the full original plan. The aggregate coverage record retains the full planned query set, while the child provider-attempt FINALIZED event records the exact subset actually executed.
- Request ID/version and subset membership are validated before persistence. This keeps the planned coverage denominator intact while preserving exact provider-attempt lineage.

### PR #2279 — idempotent replay from durable finalized child coverage

- PR #2279 merged to `main` as `669396e9e07ae43ed025669de3bc1d0a2130ae05` from exact tested head `5c50c516cf9d5f3f97b98d0535144cac504c6e9e`.
- A retry request can return an existing child run only when there is exactly one child coverage record and its Business/request scope, request version, full-plan digest, full-plan payload digest, deterministic retry idempotency digest and parent lineage match.
- Replay additionally requires a complete bounded child attempt history whose events bind the exact subset digest/query IDs and the expected provider/version/service. The latest event for each provider/service must be FINALIZED, and the durable child provider-attempt coverage must prove the exact subset was attempted.
- The replay outcome uses `REPLAYED_FROM_DURABLE_COVERAGE`, returns the persisted child run ID and deliberately does not reconstruct provider results or raw leads. Durable Research Run Coverage stores payload-free metadata, not provider response content.
- Multiple child records, missing child coverage with an existing child attempt, truncated/missing history, mismatched scope/digests/provider identity, or unresolved latest lifecycle state remain blocked for reconciliation. Replay itself does not invoke a provider.
- Exact-head checks all completed **SUCCESS**: append-event, operational acceptance, enterprise batch tests, contract tests, both census checks and PostgreSQL conformance.

### Verified transaction boundary and next integrated execution

- The child coverage insert and FINALIZED attempt-event append occur inside the same Foundation repository transaction. The event append is explicitly non-nested and any append failure raises, rolling back the transaction. STARTED is appended before provider invocation; provider exceptions append UNKNOWN where the intent append succeeded.
- Governed runtime execution returns only after its usage settlement path has returned; TIA then composes the durable coverage and FINALIZED event. This establishes the code-level ordering, not a claim of live provider execution or production deployment.
- Next, strengthen lifecycle acceptance around failure windows and cross-store composition: prove that a committed coverage + FINALIZED event is replayable after acknowledgement loss; a rolled-back coverage/finalization leaves no false terminal event; STARTED/UNKNOWN with no coverage remains blocked; and a settlement/receipt ambiguity cannot be promoted to FINALIZED.
- Verify retry disclosure is bound to the exact subset and provider/service/version at the invocation boundary, not merely prepared. Confirm the governed runtime independently enforces the matching authorization before any provider I/O.
- Keep provider activation, credentials, paid usage, external search, model transfer, supplier communication, migrations and production deployment behind their existing explicit gates. No such activity occurred in these merges.

