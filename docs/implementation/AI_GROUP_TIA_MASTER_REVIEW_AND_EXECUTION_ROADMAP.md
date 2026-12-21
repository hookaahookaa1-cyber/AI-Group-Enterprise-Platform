# AI Group + TIA — Master Review & Integrated Execution Roadmap

**Document ID:** AG-TIA-MASTER-REVIEW-ROADMAP-001  
**Version:** 1.6 — W0 post-1640 exact-main checkpoint  
**Date:** 16 December 2026  
**Repository baseline reviewed:** `276e1954825ce88e833a9257157b9e76d36b58df` (post-PR #1640 main)  
**Status:** APPROVED AS THE LIVING EXECUTION DASHBOARD; progress estimates remain provisional.

> **Authority:** Primary Project specifications, approved architecture decisions and explicit Owner decisions outrank this roadmap. This document controls execution sequencing and progress reporting; it does not silently approve open commercial decisions, providers, spending, production deployment or launch.

## 1. Owner-approved strategic direction

- [x] AI Group remains the full multi-company enterprise platform. It must not be reduced to a TIA-only foundation.
- [x] TIA is intended to be created, governed and managed by AI Group as one of its operating businesses, consuming the Group's shared Foundation and departmental services.
- [x] The platform must support multiple Group companies and future businesses through shared services, exact-scope isolation and canonical systems of record.
- [x] Programme weighting: **AI Group 60% / TIA 40%**.
- [x] This roadmap is the living execution dashboard and must be synchronized with the Master Execution Plan, Phase Tracker, Dependency Map, README and TIA handover/reconciliation documents.
- [ ] Do not interpret a platform Company record as legal incorporation, registration or licensing. Those remain separate legal processes and readiness decisions.
- [ ] Do not interpret approval of this roadmap as approval of OD/DD commercial decisions, provider activation, paid services, external data transfer, production deployment or Day-One launch.

## 2. Target end-state

### 2.1 AI Group Enterprise Platform

A governed private operating platform for multiple companies, with:
- Foundation identity, authority, authorization, audit, persistence and security.
- One canonical execution/workforce/task lifecycle.
- Nine shared central departments (D01–D09), not duplicated inside every company.
- Company Factory for evidence-backed classification, blueprint, preflight and gated digital provisioning.
- Cross-department workflows, portfolio intelligence and company isolation.
- Operational monitoring, incident management, backup, restore, disaster recovery and cost controls.
- Formal W0–W7 enterprise acceptance.

### 2.2 TIA as an AI Group-created and managed operating business

TIA is the first operating proof point and must be run through Group capabilities, not as a parallel enterprise stack. Its target workflow:
1. Trade request/opportunity intake.
2. Product/service and counterparty identity/capability.
3. Buyer, supplier, origin, target market, destination and transit role separation.
4. Research, company/website intelligence and source provenance.
5. Claim-level evidence, verification, freshness and uncertainty.
6. RFQ drafting and internal approval.
7. Supplier offer intake and evidence linkage.
8. Landed-cost, margin and scenario analysis from explicit inputs.
9. Evidence-linked manual/assisted risk review.
10. Persisted commercial reports and decision support.

TIA must consume Group identity, permissions, tasks, workforce, evidence, approvals, audit, finance and shared departmental services. It must not create competing master records.

## 3. Progress dashboard — provisional

| Scope | Current estimate | Interpretation |
|---|---:|---|
| AI Group engine | **25%** | Engineering progress estimate; W0–W7 are not accepted |
| TIA product implementation (non-production) | **55%** | Internal request-to-report workflow and workspace exist; live operation is not established |
| TIA operational readiness | **10%** | Packaging and synthetic runner exist; production composition and controls remain gated |
| TIA composite | **~42%** | 70% product implementation + 30% operational readiness |
| **Whole programme** | **~32%** | 60% × AI Group 25% + 40% × TIA 42% |

**Scoring rules:** These are management estimates, not audited requirement completion or gate acceptance. Score each work package on a 0–5 scale: 0 not started; 1 designed; 2 partially implemented; 3 implemented and tested on exact head; 4 integrated and operationally exercised; 5 formally accepted/activated. Weighted progress = package weight × score/5. A gate remains OPEN until its explicit evidence and authority criteria are satisfied. Passing CI, merging a PR or creating a document does not close a gate.

**Confidence:** low-to-medium until Batch 0 completes the current-successor-record requirements crosswalk and closes its identified mapping gaps. Do not inflate percentages from PR count, lines of code or synthetic tests.

## 4. Controlling gate status

| Gate | State | Consequence |
|---|---|---|
| W0 baseline reconciliation | ACTIVE / NOT CLOSED | Source-to-code-to-test-to-operations crosswalk outstanding |
| W1 Foundation (#521) | OPEN / BLOCKING W2 | Identity, authorization, audit, workload identity and authority evidence incomplete |
| W2 canonical execution | NOT ACCEPTED | Depends on W1 |
| W3 nine departmental P0 services | NOT ACCEPTED | Full operating capability and acceptance outstanding |
| W4 Company Factory | NOT ACCEPTED | Governed end-to-end company lifecycle not accepted |
| W5 enterprise scenarios | NOT ACCEPTED | Cross-department acceptance outstanding |
| W6 operations/continuity | NOT ACCEPTED | Target-environment operational and recovery evidence outstanding |
| W7 Group acceptance | NOT ACCEPTED | Formal Group acceptance outstanding |
| DB2-L (#1358) | OPEN | TIA persistence, transaction/outbox and recovery evidence incomplete |
| TIA production (#455) | OPEN / GATED | No accepted production composition/operational readiness |
| TIA commercial domain (#1053) | OPEN | Owner and specialist decisions remain outstanding |

No green CI result or PR merge changes these statuses without the required acceptance evidence.

## 5. Evidence baseline and preserve-existing inventory

Known assets to reuse rather than rebuild:
- TIA Request & Configuration (#1317), Operational Analysis Engine (#1318), Orchestration & Commercial Reporting (#1319), Integration & Operational Acceptance (#1320/#1321).
- Synthetic end-to-end request-to-report scenario and `scripts/run_tia_mvp_sandbox.py` (#1618).
- Internal trade workspace request intake/candidate review (#1619) and evidence/verification/RFQ approval/offer analysis/report workflow (#1620).
- Layered research planning DAG (#1598) and existing D03 coverage API/UI integration (#1414, #1465, #1475, #1476, #1480).
- D03 remains canonical owner of ResearchSource, ResearchProject, ResearchEvidence, ResearchFinding and ResearchReport.
- Existing TIA API/worker packaging (#1587/#1588) is portable packaging, not a production factory.
- Existing PostgreSQL adapters and tests are partial evidence, not a complete production Foundation/TIA composition.
- Existing Company Factory classification/blueprint/preflight assets must be reconciled and extended, not recreated.

### Superseded PR #1623 and completed standalone-audit corrections

PR #1623 was closed unmerged and superseded. Its PostgreSQL failure was traced to trusted identity/session reads leaving an implicit PostgreSQL transaction active before the audit append. PR #1625 corrected the trusted-read transaction boundary; PR #1629 then restored the accepted D02 distinction by making standalone `check_scope_access_as()` require a durable COMMITTED receipt and reject caller-owned transactions.

PR #1629 merged as `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. Its exact-head checks passed: PostgreSQL Conformance 519; Final Enterprise Batch 1,055 passed (D01–D09/shared suite; TIA tests excluded); Project Activity Ledger; DB2-L AST; W1 D05 AST; W1 workload-auth audit; W1 EC-06 Owner Registry. Post-merge W1 D05 census and Activity Ledger also passed.

- [x] Correct the standalone PostgreSQL authorization/audit path through #1625 and #1629.
- [x] Preserve the D02 rule: STAGED is restricted to the same caller-owned Foundation Workforce UoW that contains the protected write; standalone authorization requires COMMITTED.
- [x] Verify exact-head checks and post-merge Activity Ledger/W1 D05 census.
- [ ] Implement and prove a concrete production protected-operation UoW; no production source callsite currently opts into STAGED.
- [ ] Do not claim W1 closure.

## 6. Dependency-ordered integrated execution plan

### Batch 0 — W0: establish the single source of truth
- [ ] Freeze current main SHA, branches, open PRs, issues, checks and merge relationships.
- [ ] Reconcile PRs #1598–#1629 as merged, open, corrected, superseded or blocked.
- [ ] Build the AD-001–AD-073 → requirement → owner/SoR → implementation → tests → operational evidence crosswalk from the actual primary Project sources.
- [ ] Mark every item DONE / PARTIAL / BLOCKED / NOT STARTED / SUPERSEDED / N/A.
- [ ] Refresh Master Execution Plan, Phase Tracker and Dependency Map to one exact checkpoint.
- [ ] Record a do-not-rebuild inventory and unresolved decision register.
- [ ] Recalculate percentages from the evidence register.
- [ ] Obtain Owner approval of the baseline and scoring method.

**Exit:** current, traceable baseline; no new feature work where the implementation/source status is ambiguous.

### Batch 1 — W1: Foundation and authority
- [ ] Reconcile production-reachable composition for authorization-bearing services.
- [ ] Resolve all 38 injected `require_scope` bindings and 11 D05 EC-02 UNKNOWN/NOT_PROVABLE rows with source-to-sink evidence.
- [ ] Prove canonical Group/Company/Business/agent identity and exact-scope isolation.
- [ ] Prove workload identity verification, issuer/audience, expiry, replay, rotation, revocation and session invalidation.
- [ ] Implement/prove protected-operation authorization UoW: authorization + protected write + required audit confirmation in one accepted transaction boundary or approved protocol.
- [ ] Keep standalone authorization on durable COMMITTED audit; STAGED only within protected operation caller-owned UoW per D02.
- [ ] Prove audit append, acknowledgement/read-back, idempotency, UNKNOWN outcome, denial visibility and independent recovery/witness.
- [ ] Prove secret access, classification, least privilege, separation of duties and Owner-reserved actions.
- [ ] Run consolidated failure tests: append failure, lost commit acknowledgement, rollback, duplicate/replay, restart, database outage, revocation and cross-scope denial.
- [ ] Obtain formal W1 acceptance; close #521 only against full exit criteria.

### Batch 2 — DB2-L: TIA persistence and cross-store semantics
- [ ] Inventory every SQLite store/direct consumer: task, tool/model invocation, usage guard/overrun, usage audit outbox/reconciliation and runtime-local stores.
- [ ] Classify reference-only, migrated, intentionally SQLite-bound and Foundation-coupled consumers.
- [ ] Define transaction ownership, cross-store outbox/reconciliation, stable IDs, append-before-ack, idempotent read-back and UNKNOWN handling.
- [ ] Complete PostgreSQL adapters only after the accepted transaction model is clear.
- [ ] Prove migration, schema compatibility, rollback, lease fencing, idempotency, concurrency, restart and recovery.
- [ ] Run crash, lost acknowledgement, duplicate delivery, reconciliation and backup/restore matrix.
- [ ] Obtain DB2-L acceptance; no runtime cutover before exit.

### Batch 3 — W2: canonical execution and shared services
- [ ] Freeze canonical task/work-item, execution envelope/run/result and system-of-record ownership.
- [ ] Bind service/task catalogues to accountable owners and approved capability packages.
- [ ] Implement intake, decomposition, dependencies, scheduling, claim, assignment, execution, handoff, review, escalation, closure and resumption.
- [ ] Implement workforce eligibility, skill, capability, availability and capacity checks.
- [ ] Implement human task publication, atomic claim, duplicate prevention, expiry/reassignment and evidence hand-back.
- [ ] Integrate approvals, evidence, audit, exceptions, reporting and model/tool/prompt version registry.
- [ ] Prove idempotency, concurrency, retries, fencing and recovery.

### Batch 4 — W3: nine departmental P0 capabilities
- [ ] D01 Operations: service catalogue, ownership, handoffs, SLA, escalation and reporting.
- [ ] D02 Technology: architecture/SDLC, security, change/release, runtime and recovery.
- [ ] D03 AI Research: canonical research, source/evidence, experiments and provider/tool evaluation.
- [ ] D04 Learning & Knowledge: governed documents, permission-aware retrieval, SOPs and evaluations.
- [ ] D05 Legal & Governance: obligations, jurisdiction/source evidence, contracts, review and escalation.
- [ ] D06 Finance & Administration: budgets, cost/usage controls, finance evidence, reconciliation and tax boundaries.
- [ ] D07 Strategy & Business Development: venture intake/classification, evaluation and portfolio decisions.
- [ ] D08 Marketing & Communications: market insight, brand/content, campaign/lead workflows and publication controls.
- [ ] D09 HR & Talent: agent/human identity, competencies, workforce lifecycle, assignment, eligibility and capacity.
- [ ] Bind each service to exact permissions, data owner, audit events, service contract and acceptance tests.
- [ ] Accept all nine P0 packages; defer non-P0 enhancements explicitly.

### Batch 5 — W4: Company Factory (AD-066)
- [ ] Preserve evidence-backed classification: Idea, Bounded Project, Continuing Operating Business, Platform Company record, Legal Entity.
- [ ] Preserve D07 venture ownership and DEC-VENTURE-001; no duplicate opportunity master.
- [ ] Complete evaluation routing, independent challenge and Owner decision.
- [ ] Produce versioned Company Blueprint: proposition, services, workflows, workforce, systems, data, integrations, cost, risk and acceptance.
- [ ] Bind department capability packs and specialist packs to exact versions/scope.
- [ ] Complete registry, operating plan, role packs, workflow specs, environment plan and readiness preflight.
- [ ] Keep digital, operational, commercial and legal/regulatory readiness separate.
- [ ] Prove staged provisioning, isolation, rollback, audit and no unintended activation.
- [ ] Keep legal formation and official registration separate from platform provisioning.

### Batch 6 — W5: integrated enterprise scenarios
- [ ] Venture intake → classification → departmental evaluation → Owner decision → Blueprint → gated provisioning.
- [ ] Task intake → ownership → workforce match → AI/human execution → evidence → review → resumption → audit/report.
- [ ] Agent onboarding/change/suspension/revocation → reassignment and permission recalculation → session revoke → audit.
- [ ] Budget/usage request → authority → approval → reservation/settlement or rejection → reconciliation.
- [ ] Incident → triage → containment → escalation → recovery → post-incident review.
- [ ] Document/evidence intake → classification → access → review/version → retention/export/audit.
- [ ] Prove company isolation and shared-service access without data leakage.
- [ ] Prove concurrent human task claim has exactly one executor.
- [ ] Publish one integrated evidence pack and unresolved risk register.

### Batch 7 — W6: operations, security and continuity
- [ ] Complete environment/configuration and secret lifecycle.
- [ ] Health/readiness, structured logs, metrics, tracing, alerting and dashboards.
- [ ] Incident severity, response, escalation, communications and post-incident review.
- [ ] Backup, restore, retention, export, legal hold and disaster recovery.
- [ ] Failover/failback and single-writer fencing where applicable.
- [ ] Release/change control, rollback and degraded-mode behavior.
- [ ] Cost/quota ceilings and hard stops; no unapproved paid fallback.
- [ ] Operator runbooks, access reviews and periodic recertification.
- [ ] Obtain target-environment operational acceptance.

### Batch 8 — W7: formal AI Group acceptance
- [ ] Shared services accepted.
- [ ] Nine departmental P0 packages accepted.
- [ ] Company Factory scenarios accepted.
- [ ] Identity, exact-scope isolation, least privilege, separation of duties and Owner authority tests pass.
- [ ] Persistence, concurrency, restart, backup/restore, outage and recovery pass.
- [ ] Cross-department scenarios pass end-to-end.
- [ ] Dashboards, runbooks, support/escalation and risk registers accepted.
- [ ] No unresolved critical security/data-integrity/legal/financial/operational blocker.
- [ ] Owner formally accepts W7.

### Batch 9 — TIA production integration and operating acceptance
- [ ] Preserve existing request-to-report workflow and Owner Dashboard; no rebuild.
- [ ] Complete OD-01..05 and DD-05/06/02/02A decisions before corresponding runtime semantics.
- [ ] WP-1 Product/Service identity/taxonomy/specification authority.
- [ ] WP-2 Counterparty capability vocabulary, evidence, freshness and conflict handling.
- [ ] WP-3 Capability-led intake without fabricated buyer demand or duplicate D07 identity.
- [ ] WP-4 transaction/relationship/TIA role/rights/remuneration separation.
- [ ] WP-5 source-to-field traceability, SoR, owner, classification, access, audit and tests.
- [ ] Reuse D03 canonical research records; no parallel source/evidence master.
- [ ] Approve provider, data class, retention, transfer, terms, quota, credential and receipt-trust controls before live research.
- [ ] Create trusted production factory only after W1, DB2-L and W7 dependencies are accepted.
- [ ] Prove Foundation/TIA composition, PostgreSQL persistence, outbox, audit, provider hard stops and recovery.
- [ ] Run approved pilots only when live sources and operational controls are authorized.
- [ ] Obtain TIA operational acceptance and separate Owner production/launch decision.

## 7. Pilot acceptance scenarios

### Crude Fish Oil — Cross Trade
- [ ] Buyer/target market China.
- [ ] Candidate supplier/origin: Peru, Morocco, Mauritania, only as supported by request/evidence.
- [ ] Destination ports: Shenzhen or Shanghai.
- [ ] Supplier, Origin, Buyer, Target Market, Destination and Transit remain distinct.
- [ ] Never assume Egypt transit.
- [ ] Missing specifications, purchase price, freight, insurance, FX, tax, HS code or sale price remain explicit gaps.

### Egyptian Coal — Export
- [ ] Supplier/origin Egypt.
- [ ] Target market/destination initially unknown; discover candidates only through approved sources.
- [ ] Progressively collect missing product specifications.
- [ ] Do not invent buyer, market, HS code, permit or legal conclusion.

### Polish Apples — Import
- [ ] Importer/destination market Egypt.
- [ ] Supplier/origin search Poland.
- [ ] Progressively collect variety, grade, packaging, season and quantity.
- [ ] Preserve source, evidence and freshness; customs/tax conclusions require qualified evidence/review.

Common: incomplete inputs remain incomplete; conflicting/stale evidence, provider timeout, audit failure, duplicate retry, cross-scope attempt and missing cost components are explicit acceptance cases.

## 8. Stop-doing / rework prevention

- [ ] No micro-PRs for isolated minor improvements; batch mutually dependent changes by operational outcome.
- [ ] No rebuilding existing TIA APIs, workflows, dashboard, D03 adapters or reporting without a proven gap.
- [ ] No parallel master records for source/evidence, product, counterparty, opportunity, task, audit, contract or finance.
- [ ] No treating merge/CI/AST census/planning docs/synthetic tests as phase acceptance.
- [ ] No restoring behavior superseded by an architectural correction.
- [ ] No promoting test doubles, SQLite reference adapters or fake providers to production claims.
- [ ] No weakening Foundation session, CSRF, exact-scope or audit fail-closed controls to make demos work.
- [ ] No provider/infra choice, spend, credential, external transfer, supplier outreach, RFQ dispatch or binding action without its own authority.
- [ ] No inferred HS code, origin, transit, legal, tax, customs or compliance conclusion from names or incomplete data.
- [ ] No SaaS/customer commercialization or unrelated venture expansion until separately justified and authorized.

## 9. Update protocol

At each integrated batch closeout:
- [ ] Record exact main SHA/date.
- [ ] Update package status and 0–5 score with evidence links.
- [ ] Record PR head checks separately from post-merge checks.
- [ ] Update dependencies, newly unblocked work and blockers.
- [ ] Record decisions approved/deferred/rejected/superseded.
- [ ] Update risks, assumptions and source gaps.
- [ ] Recalculate Group, TIA and total progress using the fixed 60/40 weights.
- [ ] Synchronize this roadmap, Master Execution Plan, Phase Tracker, Dependency Map, README and TIA handover.
- [ ] Preserve previous checkpoints; append corrections rather than rewriting history.

Status vocabulary: NOT STARTED; DESIGNED; IN PROGRESS; IMPLEMENTED — NOT ACCEPTED; TESTED — NOT INTEGRATED; INTEGRATED — NOT OPERATIONALLY ACCEPTED; ACCEPTED; BLOCKED; SUPERSEDED; NOT APPLICABLE.

## 10. Immediate next actions

1. [x] Correct the PR #1623 PostgreSQL failure through merged PRs #1625 and #1629; continue with the remaining production protected-operation UoW and Foundation composition gaps.
2. [ ] Complete Batch 0: reconcile all active/merged PRs and current successor records, especially AD-001–AD-073.
3. [ ] Refresh Master Execution Plan, Phase Tracker and Dependency Map to one exact checkpoint.
4. [ ] Build W1 closure batch around production-reachable Foundation composition and protected-operation UoW.
5. [ ] Complete DB2-L persistence/outbox/recovery inventory before runtime cutover.
6. [ ] Continue only integrated TIA non-production work that advances a material journey or closes a critical blocker.
7. [ ] Resolve OD/DD decisions before commercial-domain runtime modelling.
8. [ ] Proceed W2→W7, then TIA production composition/acceptance.

## 11. Owner approval record

- [x] Approved: AI Group 60% / TIA 40%.
- [x] Approved: this document as the living execution dashboard, with related planning documents synchronized.
- [x] Approved: preserve the full AI Group multi-company scope; do not reduce it to TIA.
- [x] Confirmed: TIA is to be created and managed by AI Group as one operating business.
- [ ] Primary source-to-code crosswalk complete.
- [ ] Final audited progress percentages accepted after Batch 0.

**Owner approval date:** 16 December 2026.  
**Current percentage estimates remain provisional.**

---
## Batch 0 — repository evidence findings, 16 December 2026

**Latest repository main checkpoint:** `23ffa2860931ccd75a7e8a498338e37587b4cad0` (PR #1641 documentation synchronization). **Latest application-source baseline:** `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a` (no application-source changes through PR #1641).  
**Detailed evidence register:** `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

- [x] 73/73 AD IDs confirmed in Owner capability register.
- [x] 73/73 AD IDs confirmed in Department-to-Architecture Traceability.
- [x] Corrected TRACEABILITY_MATRIX contains 73 rows / 73 unique TR-BASE IDs after duplicate audit and five source-grounded additions.
- [x] Six repeated TR-BASE-051..056 pairs were byte-identical; one canonical row per key retained.
- [x] 66/73 AD IDs are directly mapped; seven remaining AD IDs have explicit conditional/requirement-elaboration dispositions in W0 §5.1. AD-049 and AD-059 are mapped by TR-BASE-071/073 for bounded scope but their operating implementations remain unevidenced.
- [x] The five inception documents are historical seed lineage superseded by current repository successor records; no restoration is required.
- [x] PRs #1634–#1636 corrected successor-source authority and traceability integrity; PR #1636 exact-head Enterprise Batch and Activity Ledger checks passed.
- [x] PRs #1637–#1640 extended source/test evidence and consolidated the seven Owner decision gaps; PR #1640 exact-head Enterprise Batch and Activity Ledger checks passed, post-merge Activity Ledger passed.
- [x] PR #1641 synchronized the W0 baseline, source register, decision-gap register, execution plan, dependency map, README and handover to the post-#1640 checkpoint; application code was unchanged.
- [ ] Resolve the seven architecture-level requirement-elaboration gaps (AD-061/062/063/068/070/071/072) only after explicit Owner disposition and approved source/acceptance wording; do not infer requirements.
- [ ] Refresh the per-AD source/test/CI inventory beyond W0 §6.150 (AD-015, 10 Dec).
- [ ] Produce exact source→requirement→AD→SoR→code→test→CI→integration→operations evidence for every applicable architecture.
- [ ] Recalculate progress using weighted business outcomes rather than AD/PR counts.

### PR #1625 — W1 trusted identity read transaction correction

Merged as `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. The root cause was a PostgreSQL implicit transaction started by trusted session/identity SELECTs outside the repository transaction boundary. The fix bounds the trusted read sequence in `self.repository.transaction()`, preserving caller-owned UoW ownership. Exact-head PostgreSQL Conformance, Final Enterprise Batch, Activity Ledger, DB2-L AST, W1 D05 AST, W1 workload-auth and W1 EC-06 checks all passed; post-merge Activity Ledger run `49877850760` and W1 D05 census run `49877850889` passed. PR #1623 was closed unmerged as superseded.

**This is not W1 acceptance.** W1/#521 remains OPEN/BLOCKING W2; production-reachable Foundation composition, 38 authorizer bindings, protected-operation UoW, durable independent audit witness/recovery and formal W1 acceptance remain open.

The W0 source register's supplemental current-main findings are recorded in `docs/implementation/W0_SOURCE_REGISTER_CURRENT_MAIN_ADDENDUM_2026-12-16.md`; the original W0 source register remains historical evidence through §6.150.

---
## W0 domain decision records consolidated — 16 December 2026

The current-main baseline now preserves three delegated internal design/policy records from stale draft branches: D05/D06 read completeness, TIA source freshness/offer validity, and read-only third-party stock observation. Their exact semantics and limits are linked from the W0 exit checklist and source-register addendum. They do not authorize implementation or production operation. Numeric freshness thresholds, cursor/page schema, source-specific legal rules, classification/retention, and stock allocation authority remain open.

---
## AD-001–AD-015 evidence freshness review — 16 December 2026

The per-AD source/test evidence records for AD-001..AD-015 contain 91 path references; current-main blob comparison shows 81 unchanged references and 10 changed references, with no missing paths. After deduplicating shared test-file references, nine unique files have changed; their paths are listed in the W0 baseline register. Historical PR #1264–#1269 CI remains tied to those PR heads. Current PR #1627 exact-head Final Enterprise Batch passed 1,055 D01–D09/shared enterprise tests, but explicitly excludes TIA tests and does not prove all AD-specific tests ran.

---
## Current-main PR stack disposition — 16 December 2026

Current main after W0 decision consolidation: `b5b718fa776c8091578d7d5e7154f9f3f40d1353`. W0 PR inventory is maintained in `AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md`.

Four stale W0 PRs (#1258/#1260/#1261/#1259) were closed unmerged after their useful decision/review content was ported to canonical documents in #1626/#1627. Superseded #1623 was closed after #1625 merged. Ten older drafts remain open but non-mergeable; they are classified as proposal, stale W1 evidence, Telegram overlap, intentionally red EC-05 probe, or Owner-review AIMO. No bulk rebase/merge. Port only unique current evidence; close only after preservation.

---
## Current repository checkpoint after W0 consolidation

Current main is `b5b718fa776c8091578d7d5e7154f9f3f40d1353` after PR #1627. That PR changed documentation only; the source-code baseline for the AD-001..AD-015 blob freshness audit remains `3f7b13344ad4e51128137176c5ce5f26b5a744f8`. The latest current-main PR stack disposition is in W0 baseline register §8.

---
## Historical W1 D02 standalone authorization checkpoint — superseded by merged PR #1629

This section records the pre-#1629 state only. It is superseded by the final W1 D02 standalone authorization status immediately below. PR #1629 subsequently merged and restored COMMITTED-only standalone authorization. The remaining W1 protected-operation UoW and production-composition gaps remain open.

---
## Final W1 D02 standalone authorization status — 16 December 2026

**Latest application-source baseline:** `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`. **Latest repository main checkpoint:** `f0b1330080401e2b9c6e71620bc3bd96f98f43a4`.

PR #1625 fixed the PostgreSQL implicit transaction leak in `_trusted_employee_id()`. PR #1629 then restored the D02 boundary in `check_scope_access_as()`: standalone authorization rejects caller-owned transactions, does not open a facade-owned transaction, and calls `require_scope()` with default `allow_staged=False`, requiring a durable COMMITTED audit receipt. The PostgreSQL regression test makes the staged append method unavailable during standalone authorization and confirms exactly one persisted allowed event.

Exact-head PR #1629 checks on `b0b7b22318d7232630cfe7f748b73cc273a466dc`:
- PostgreSQL Conformance: 519 passed — `49881699151`
- Final Enterprise Batch: 1,055 passed, 0 failures/errors/skips — `49881699559` (D01–D09/shared; TIA tests excluded)
- Project Activity Ledger — `49881699185`
- DB2-L AST Census — `49881699339`
- W1 D05 AST Census — `49881699182`
- W1 Workload Authentication Audit — `49881699278`
- W1 EC-06 Owner Registry — `49881699198`

Post-merge:
- W1 D05 AST Census `49882275792`: SUCCESS
- Project Activity Ledger `49882275641`: SUCCESS

PR #1623 is closed unmerged; #1625 and #1629 are merged. **W1 remains OPEN / BLOCKING W2.** This corrects standalone authorization only; no production protected-operation UoW, production-reachable composition, all 38 injected bindings, 11 D05 UNKNOWN/NOT_PROVABLE rows, durable denial visibility or independent audit recovery is claimed.

---
## W1 production composition and protected-operation UoW evidence — 16 December 2026

The current W1 D05 AST/source census v5 provides a more precise explanation for why W1 remains open:

- 43 source-level `require_scope(...)` call expressions across 37 source files; 38 are through injected authorizer Protocols.
- The constructor reachability scan covered 425 source Python files and 353 test/reference Python files with zero parse errors.
- Across the 38 `require_scope`-bearing classes it found 194 direct-name constructor-call candidates; all 38 have test/reference construction candidates.
- Only three classes have direct constructor candidates in `src/`: `FoundationAuditAppendWitnessAuthorizer`, `FoundationGroupToolAuthorizer` and `GroupToolBroker`. All three occur inside `build_foundation_group_tool_broker`, which has zero non-test source callers and one direct test caller.
- 35/38 classes have no direct-name constructor candidate in source. `FoundationApplication` itself has test/reference constructor calls only; no direct source constructor candidate was found.
- Six injected `AccessController.require` callers and all 11 D05 EC-02 rows remain UNKNOWN / NOT_PROVABLE.

Post-merge W1 D05 AST Census run `49882275792` succeeded. These are static source/AST findings, not proof that no external loader exists; however, the repository does not currently demonstrate a production-reachable Foundation authorization composition root for these services.

**Protected-operation UoW gap:** after PR #1629, no production source callsite opts into `allow_staged=True`. The STAGED adapter methods and adapter tests exist, but no proven production operation currently executes both the protected business write and its Foundation authorization audit event in the same caller-owned Workforce UoW. Do not invent a generic callback API or mark this complete until a concrete protected operation, canonical repository owner, transaction boundary, audit identity and failure/recovery protocol are selected and tested.

Next W1 batch must therefore be a single integrated outcome:
1. identify the production API/worker composition root for Group services;
2. map all 38 injected authorizer ports and six AccessController callers to concrete Foundation implementations and exact permission IDs;
3. verify active catalogue entries, role mappings, grants, scope and identity at runtime;
4. select one concrete protected Foundation operation whose business write and audit event share the same caller-owned UoW;
5. prove COMMITTED standalone evaluation, STAGED protected-operation atomicity, denial preservation, lost-ack/rollback/restart behavior and independent recovery;
6. only then expand the same proven composition pattern to the remaining services.


---
## Repository checkpoint after PR #1629 documentation synchronization — 16 December 2026

- Latest repository main: `f0b1330080401e2b9c6e71620bc3bd96f98f43a4` (documentation synchronization commit).
- Latest application-source baseline: `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a` (PR #1629 merge).
- PR #1623: CLOSED unmerged / SUPERSEDED. PR #1625 and #1629: MERGED.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; DB2-L #1358 remains OPEN; TIA production #455 remains OPEN / GATED.
- The next W1 engineering outcome is the concrete production-reachable Foundation composition and protected-operation UoW, not another standalone authorization patch.


### Owner clarification — historical seed-document supersession (16 December 2026)

The five original project documents were the inception seed set. The maintained repository governance, architecture, requirements, departmental DOS/service, decision and implementation records have since elaborated and superseded them for current execution. W0 does not require those seed files to be reattached. Its remaining task is to verify complete and conflict-free traceability across the successor records, preserving historical lineage and explicitly resolving any unmapped requirement. See the W0 evidence register §2 and Source Reconciliation & Conflict Log §1A.


---
## Repository checkpoint after PR #1634 — 16 December 2026

- Repository `main` now points to `ffd75714caa809c690f76771c40aba3763b37d18` after the documentation-only squash merge of PR #1634.
- Exact PR-head Enterprise Batch and Project Activity Ledger checks both succeeded. No `push` workflow runs were returned for the merge SHA; post-merge CI success is therefore not claimed.
- The five original project documents are inception seed lineage superseded for current execution by maintained repository successor records. They do not need restoration. W0 now concerns completeness and conflict-free traceability across successor records.
- W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; DB2-L #1358 remains OPEN; TIA production #455 remains OPEN / GATED.
- Latest application-source baseline remains `ee0cdf2aeaa9faae451f1ba3916e80b4bec58f1a`; PR #1634 changed documentation only.


---
## W0 traceability integrity update — 16 December 2026

Base main before this batch: `0f67adafc59de51366c268598ee55d2353cc191f`. The six exact duplicate copies in TR-BASE-051..056 were removed after comparison; one canonical row remains for each. Five internal trace keys (TR-BASE-069..073) were added from Owner-approved AD-037/042/043/044 specifications and the Owner-approved AD-059 scope. The matrix now has 73 rows / 73 unique keys, with 66/73 AD IDs directly mapped. Seven remaining AD IDs are explicitly dispositioned as source-backed requirement-elaboration gaps in the W0 baseline register §5.1. AD-049 and AD-059 are mapped for bounded scope but remain unevidenced operationally. This does not close W0 or change any gate.


---
## Post-PR #1636 exact-main checkpoint — 16 December 2026

Current main: `0c997ec2d0dedf072cafd9abe89c3150f69bdccb`. The W0 source register now links the new trace keys to the relevant AD-037/042/043/044/049/059 source sections and explicitly records why AD-061/062/063/068/070/071/072 remain unmapped. Matrix status: 73/73 unique TR rows, 66/73 direct AD mappings, seven source-backed requirement-elaboration gaps. PR #1636 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push runs were returned. W0 remains ACTIVE / NOT CLOSED.


---
## Post-PR #1637 source/test evidence checkpoint — 16 December 2026

Current main: `922571cee68457f29c30a75c0e8de55cb8ca2c95`. W0 source register §6.151 records bounded code/test evidence for AD-061/062/063/068/072 and bounded negative-search results for AD-070/071. Existing D05 legal, D08 marketing-rights, D03 research-provenance, D07 business-case and TIA RFQ/offer primitives do not constitute the complete corresponding architectures. Seven direct AD requirement-elaboration gaps remain; no new TR row was invented. PR #1637 exact-head Enterprise Batch and Activity Ledger checks passed; no post-merge push run was returned. W0 remains ACTIVE / NOT CLOSED.


---
## W0 Owner decision gate — 16 December 2026

Current main before this batch: `fa63f6def654f442325e26879084fde331215b19`. The seven direct AD gaps (AD-061/062/063/068/070/071/072) now have a consolidated [Owner Decision Gap Register](W0_OWNER_DECISION_GAP_REGISTER_2026-12-16.md). No Owner decision is made by the register. Do not create requirement rows or implementation work for these scopes until their source requirements and acceptance criteria are approved. W0 remains ACTIVE / NOT CLOSED.


---
## W0 governance decision check — 16 December 2026

Current main before this batch: `8d8b962e9186efac065f252f43c7f619c7731d3f`. A bounded check of DECISION_REGISTER and OWNER_DECISIONS_AND_CONTINUITY_RECORD found no explicit decision reference for AD-061/062/063/068/070/071/072. This is not proof that no broader decision applies; Owner confirmation is required. Do not infer scope or write requirement rows without that confirmation. W0 remains ACTIVE / NOT CLOSED.


---
## Post-PR #1640 W0 checkpoint — 16 December 2026

Current main: `276e1954825ce88e833a9257157b9e76d36b58df`. PR #1640 exact-head Enterprise Batch and Activity Ledger checks passed; post-merge Activity Ledger passed; no post-merge Enterprise Batch run was returned. Seven direct AD gaps remain pending explicit Owner disposition. No new requirement rows or architecture decisions were created. W0 remains ACTIVE / NOT CLOSED.


---

## TIA DB2-L commit-acknowledgement recovery evidence — 21 December 2026

The following bounded test-only increments are merged and recorded in the current Owner Execution Checkpoint (Sections 51–53), TIA Agent Quick Start and DB2-L inventory:

- **PR #1877** — PostgreSQL Tool Invocation Ledger first-claim and completion COMMIT-acknowledgement-loss characterization; exact-head PostgreSQL conformance: 588 passed.
- **PR #1878** — coordinated reconciliation transaction COMMIT-acknowledgement-loss characterization across case, Business usage reservation, invocation state and one TIA audit outbox event; exact-head PostgreSQL conformance: 589 passed.
- **PR #1879** — TIA reconciliation source-outbox `delivered_at` acknowledgement COMMIT-loss characterization; exact-head PostgreSQL conformance: 590 passed.

All three PRs changed tests only; associated Final Enterprise Batch Acceptance, DB2-L AST Census and Project Activity Ledger checks passed. No production source, schema, migration, runtime, Foundation audit contract, RLS role/policy, provider or activation behavior changed.

These tests characterize specific TIA-owned PostgreSQL transaction recovery paths. They do not establish Foundation destination delivery, independent witness durability, complete cross-store transaction acceptance, production RLS isolation, complete PostgreSQL Agent Runtime composition or operational acceptance.

**Execution boundary unchanged:** W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; DB2-L #1358 and TIA production #455 remain OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE. Continue the bounded DB2-L transaction/connection ownership and operational-recovery review. Keep EC-08 typed audit and the RLS runtime-role contract behind their explicit Architecture/Security and Foundation gates.

## DB2-L transaction ownership and operational recovery review — 21 December 2026

The bounded review is recorded in `docs/implementation/TIA_DB2L_TRANSACTION_OWNERSHIP_AND_OPERATIONAL_RECOVERY_REVIEW_2026-12-21.md`. It maps transaction owners across the TIA business API composition, model-only worker, task claim, fenced Discovery write, model invocation, LOCAL/FREE usage reservation, FND-079 relay, reconciliation and usage-overrun settlement. It also separates source-side acknowledgement tests from Foundation delivery proof.

The key operational gaps are the missing managed `close()` contract on the model-only runtime relative to `worker_runner.py`, the absence of an established production relay scheduler/alert/escalation path, intentionally terminal quarantine without a separately approved same-identity resolution path, and the lack of independent failure-domain/backup/restore/RPO/RTO evidence. RLS role/tenant context and EC-08 remain behind their existing gates. No runtime or security behavior is changed; #1358 and #455 remain open/gated.
