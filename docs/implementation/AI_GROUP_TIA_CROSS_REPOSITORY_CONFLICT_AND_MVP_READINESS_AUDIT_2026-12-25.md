# AI Group ↔ TIA Cross-Repository Conflict & MVP Readiness Audit

**Date:** 2026-12-25  
**Audit ID:** AG-TIA-CONFLICT-AUDIT-001  
**Reviewed main:** `a4fef2382e372007a2491a7fcc714189bc783792`  
**Feature-code baseline after audit follow-up:** `5bced0918bd775c848e28028e068aed2a0d54d71` (PRs #2153, #2154 and #2156; PR #2155 merged the audit)  
**Status:** MVP-relevant repository and decision reconciliation; not phase acceptance, production approval, or a claim that every one of the 73 architectures has been independently re-audited.

## 1. Executive disposition

**The core architecture is not in conflict:** AI Group remains the shared enterprise platform and operating/intelligence engine; TIA remains the trade-domain application. Shared Group capabilities must be consumed by TIA, while TIA owns trade-specific request, product requirement, counterparty, RFQ, offer, negotiation and commercial-analysis semantics. No parallel Group task, evidence, source, identity, audit, Finance or D07 opportunity master should be created inside TIA.

**However, the repository contains stale or insufficiently reconciled decision/status records that could cause the wrong implementation or an incorrect assumption about production authorization.** These must be corrected before the next persistence/runtime integration. Several are documentation/issue hygiene problems, not conflicting Owner decisions.

The audit distinguishes:
- **TRUE STATUS CONFLICT:** a maintained status record contradicts a later approved decision.
- **STALE EVIDENCE:** an old source audit or issue body still describes code before later merged implementation.
- **UNRESOLVED OWNERSHIP / CONTRACT:** architecture domains meet but the exact shared-vs-domain contract is not yet settled.
- **HARD GATE:** a consistent and still-open production prerequisite.
- **MISSING CAPABILITY:** no accepted operating implementation was found.

## 2. Repository inventory

The connected GitHub repository search for AI Group/TIA returned:
1. `hookaahookaa1-cyber/AI-Group-Enterprise-Platform` — the actual implementation repository; contains Group Foundation, Group operating systems, AI Group APIs, TIA domain/application code, tests, workflows and governance/architecture records.
2. `hookaahookaa1-cyber/Ai-group` — a separate repository containing only a README; no independent TIA implementation or second codebase was found there.

No separate TIA repository was returned by the connected repository search. The actual TIA code is under `src/tia` in the Enterprise Platform repository. The audit therefore reviewed the two discoverable repositories and the MVP-relevant source/decision records in the implementation repository; it did not infer that inaccessible or unindexed repositories do not exist.

## 3. Confirmed conflicts and stale records

### C-01 — Provider decision register is too broad and now stale

**Severity:** HIGH — governance/status conflict; must reconcile before provider/runtime work.

`docs/governance/DECISION_REGISTER.md` still says in DEC-BASE-007 that hosting, database, AI, search and browser providers are not finally selected.

Later, narrower and explicit decisions exist:
- ADR-003 (Owner-approved 2026-11-27) selects Google Cloud Run as the initial runtime target and Cloudflare as an optional edge layer. It does not authorize cloud resources, billing, credentials or deployment.
- PR #1481 merged 2026-12-13 records the Owner-confirmed selection of the existing Supabase PostgreSQL project as the first managed persistence provider for the TIA MVP. It does not authorize schema changes, migration, credentials, paid activation, W1/W2 or production cutover.
- DEC-TIA-WPA-002 authorizes only a bounded Gemini Free PUBLIC-only TIA MVP lane, subject to exact project/quota, trusted classification, Foundation secret grant and smoke-test prerequisites. It does not authorize confidential data, paid fallback, billing or production deployment.
- Search/browser providers remain unselected. Supabase Storage remains a candidate, not an activated production store.
- Issue #1529 describes Neon as a secondary/recovery target for non-production resilience design. No separate Owner decision selecting Neon as a production secondary has been identified. Treat Neon as a design candidate only, not an approved provider.

**Required reconciliation:** change DEC-BASE-007 from a blanket “not selected” status to a scoped status: Cloud Run initial runtime target approved; Supabase first TIA MVP database target selected; Gemini Free PUBLIC-only lane narrowly authorized; remaining production topology, storage, identity, search/browser, provider activation, paid use, Neon secondary and deployment decisions remain open or separately gated.

### C-02 — Master Plan, Phase Tracker and README do not share one current checkpoint

**Severity:** HIGH — execution sequencing/status drift.

- `MASTER_EXECUTION_PLAN.md` remains Version 4.15 dated 2026-12-21, with baseline SHA `b1d4e75...`.
- `PHASE_TRACKER.md` still exposes a 2026-12-21 continuation checkpoint and a long append-only historical record; it does not carry the 2026-12-25 feature baseline and commercial-domain changes as its current snapshot.
- `README.md` still directs readers to an older 2026-12-21 continuation checkpoint and includes broad statements that no hosting/database decisions exist, despite ADR-003 and PR #1481.
- Main now contains PR #2153 (capability/gap matrix) and PR #2154 (buyer/seller potential-fit assessment), with later documentation commits.

**Required reconciliation:** preserve historical entries, but add one clearly marked 2026-12-25 current status override to the Master Plan and Phase Tracker, and update README's current entry point/provider wording. Do not rewrite historical evidence or imply a phase gate has closed.

### C-03 — Issue #1053 has stale “not implemented” source findings

**Severity:** HIGH — can cause duplicate work and wrong next package.

Issue #1053's original body says no ProductServiceIdentity, typed CounterpartyCapability, or capability-led intake model was found. That was true of its earlier reviewed baseline but is no longer true of current main.

Current source includes:
- `src/tia/products/models.py`: immutable, non-persistent ProductServiceIdentity, alias, classification and specification domain records.
- `src/tia/capabilities/models.py`: immutable, non-persistent, evidence-linked CounterpartyCapabilityAssertion and typed dimensions/geography.
- `src/tia/intake/models.py` and `lifecycle.py`: non-persistent TIAIntakeSignal and lifecycle.
- `src/tia/commercial_context/models.py`: non-persistent transaction/relationship/TIA-role/rights-reference/remuneration-scenario context.
- PR #2154 adds a pure, non-persistent evidence-led buyer/seller match assessment.

These are not persistent, authenticated, integrated or production-accepted packages. Issue #1053 remains valid as the umbrella gap, but its current-state section must be refreshed to distinguish **pure domain implemented** from **persistence/API/integration/acceptance still missing**.

### C-04 — D07 linkage proposal is stale after a later conceptual decision

**Severity:** HIGH — ownership ambiguity if the old proposal is treated as current.

`DEC-TIA-D07-LINKAGE-001` (2026-12-19) selects an explicit many-to-many association with the non-authorizing meaning `CONTRIBUTES_EVIDENCE_TO` between TIAIntakeSignal and canonical D07 OpportunityRecord. It requires both canonical records to exist independently, exact scope/purpose authorization, evidence, attribution, idempotency and immutable correction/unlink history. It forbids automatic promotion and lifecycle synchronization.

The older `TIA_D07_OPPORTUNITY_LINKAGE_CONTRACT_PROPOSAL_2026-12-09.md` still labels itself a design proposal and says cardinality/semantics remain undecided. It must be marked superseded by the 2026-12-19 conceptual decision. No runtime link, repository, API, permission or production association has been implemented.

### C-05 — D03 retrieval proposal remains open although its policy questions were superseded

**Severity:** MEDIUM — stale open proposal.

PR #1793 was an open draft at audit start proposing D03 automated retrieval policy. It was closed as superseded during this reconciliation. The later Owner-authorized `TIA-DEC-2026-12-20-04_D03_Delegated_Retrieval_Policy.md` explicitly supersedes the proposal's unresolved policy questions within the delegated TIA/D03 scope.

The effective posture remains **manual-only**. The decision permits implementation of the D03-owned contract and synthetic conformance tests, but does not authorize live HTTP retrieval, source/domain activation, external data transfer, credentials, paid services or production release. PR #1793 is now closed as superseded; its proposal remains historical context.

## 3.1 Open pull-request triage

The following open drafts were inspected to prevent a proposal or test probe from being mistaken for an accepted operating capability:
- PR #1750 and #1756: W1 workload-auth attempt-identity/recovery design notes. They remain design/review material, not W1 acceptance or runtime authorization.
- PR #1769: D03→D04 knowledge integration contract draft; it is non-mergeable and still records missing D03 per-Finding read/authority surfaces. Do not compose it as a live integration or treat it as D03 retrieval permission.
- PR #1876: future deal-engineering company concept, explicitly future-only and not a change to TIA MVP scope.
- PR #904: intentionally red EC-05 exact-scope authorization probe; its own instructions say do not merge while red.
- PR #169: proposed AIMO architecture, still a draft and not an approved Group domain.
- PR #1068: shadow-only lab concept; no runtime/provider activation and no TIA priority change.
- PR #1793 (D03 automated retrieval proposal) and PR #1825 (21 December checkpoint refresh) were closed as superseded during this reconciliation. Their decision/history context is preserved in the later D03 policy and current Owner checkpoint.

None of these drafts closes W1/W2/W7 or authorizes external communication, live retrieval, provider activation or production behavior.
## 4. Unresolved ownership and contract boundaries

### U-01 — AD-023 Group product/service portfolio vs TIA WP-1 reference

AD-023 assigns Group-wide product/service lifecycle and portfolio scope to D07/D08. The approved TIA WP-1 decision currently permits a minimal **TIA-scoped, non-persistent** ProductServiceIdentity reference model. It deliberately does not establish a Group-wide master, shared namespace, taxonomy authority or cross-Business reuse.

This is not yet a proven architecture contradiction because the TIA model is non-persistent and the Group-wide shared catalogue contract has not been selected. It is an unresolved ownership seam. Before persistence or cross-Business reuse, reconcile the TIA reference with AD-023 and DEC-TIA-DATA-002, and decide whether TIA remains a bounded local reference or consumes a future Group-owned product/service identity. Do not silently create a second persistent master.

### U-02 — D07 canonical opportunity vs TIA commercial case

The canonical boundary is conceptually settled:
- TIA owns TradeRequest, TIAIntakeSignal, RFQ/Offer/negotiation and its commercial working context.
- D07 owns canonical Group OpportunityRecord and its lifecycle.
- TIAIntakeSignal may remain TIA-only when buyer/problem evidence is absent.
- The later explicit association is many-to-many and non-authorizing.

The association implementation remains missing and W1-gated. The TIA Data Ownership Register wording “TIA request/opportunity records” should be clarified as TIA commercial workflow records, not a second canonical Group opportunity identity.

### U-03 — Internal collaboration is not external supplier messaging

AD-037 is the Group internal collaboration/digital workplace architecture. AD-058 is the external stakeholder collaboration/partner interaction boundary; its detailed external portal/interaction implementation is not established as an accepted operating capability.

Current source has internal notifications, event inbox/outbox reference components and a Telegram Owner command gateway. Telegram is not a supplier messaging gateway. TIA has RFQ drafts and approval handoff, but no complete external send/receive, supplier mailbox ingestion or attachment correlation.

**Required boundary:** Group owns the reusable external interaction transport/gateway only after AD-058 scope, identity, consent, retention, evidence and approvals are settled; TIA owns trade-specific RFQ/offer content and correlation. Do not treat AD-037 or Telegram as permission to send supplier communications.

### U-04 — Group task/handoff contracts vs accepted execution runtime

Group TaskRecord, service/task catalogue and HandoffRecord exist. They are not equivalent to a fully accepted request→assignment→execution→result→review→return runtime. W2 ExecutionRun/ExecutionResult/ExecutionArtifact remains design/contract direction blocked by W1. TIA must not create a parallel task engine while this is being completed.

## 5. Current operative capability state

| Capability | Current state | What is still missing |
|---|---|---|
| TIA import/export/cross-trade request | Implemented reference + tests | Complete governed clarification/version/write flow and production acceptance |
| Product/service reference | Pure non-persistent domain implemented | Group AD-023 ownership seam, taxonomy/namespace, persistence, authorization and acceptance |
| Counterparty capability | Pure non-persistent evidence-linked assertions implemented | Persistent lifecycle, freshness/supersession enforcement, API and acceptance |
| Buyer/seller match | Pure non-persistent potential-fit assessment merged in PR #2154 | Persisted/API/workspace composition; no ranking/qualification/availability/legal clearance |
| D03 research integration | TIA project/coverage/receipt-binding reference path exists | Live retrieval remains manual-only; source-specific pilot activation not approved |
| RFQ | Draft and approval lifecycle exists | External dispatch transport, delivery receipt and inbound correlation |
| Offer intake | Manual structured offer capture and PostgreSQL repository exist | Immutable offer revision/supersession history, counter-offers, expiry enforcement and negotiation lifecycle |
| Commercial context | Pure non-persistent transaction/relationship/TIA-role/rights/remuneration semantics exist | Approved integrated persistence/API; D05 rights and D06 Finance remain authoritative |
| D07 opportunity | Canonical Group opportunity service exists | Approved many-to-many TIA signal/opportunity association runtime and tests |
| Route/logistics | Shipping feasibility readiness module exists | Evidence-backed route alternatives, carrier quote/booking and shipment execution; no invented ports, costs or ETAs |
| Shared task orchestration | Task/catalogue/handoff reference components exist | W1 exit and accepted W2 execution/result/artifact runtime |
| External communication | Not operative for supplier/buyer exchange | AD-058-aligned shared gateway, exact authorization, outbox/inbox, sender/attachment evidence, idempotency and operational acceptance |

### Offer lifecycle source finding
> **Decision update (25 December 2026):** OFR-03 is now resolved for pure domain semantics by `DEC-TIA-OFR-003_IMMUTABLE_SUPPLIER_OFFER_REVISION_SEMANTICS_2026-12-25.md`. PR #2156 merged the immutable OfferRevision/OfferRevisionChain domain and deterministic tests only. Important version distinction: Offer.version is the optimistic record version and may change for workflow/status updates; OfferRevision.revision_number is the independent supplier quote revision sequence. Existing OfferFactEvidenceLink.offer_version references the record version, not the supplier revision; a future persistent evidence contract must bind an immutable revision_id separately. The current Offer row still updates in place; no persistent revision ledger, same-UoW projection update, API, expiry enforcement or production behavior is included. Those remain W1/#521, DB2-L/#1358 and TIA Production/#455 gated.


Current `Offer` has a version field and `valid_until`, and the repository exposes optimistic `save`; the PostgreSQL adapter updates the existing offer row/record payload. It does not provide an immutable per-revision history or a counter-offer/negotiation aggregate. RFQ drafts similarly cover draft/approval states, not dispatch/response. This is a concrete next TIA-domain package, but persistence/runtime activation must respect W1/DB2-L/TIA production gates.

## 6. Hard gates — consistent, still open

No contradiction was found that authorizes bypassing these gates. Current status remains:

- W0: ACTIVE / NOT CLOSED.
- W1 / Issue #521: OPEN / BLOCKING W2.
- W2: BLOCKED / NOT ACCEPTED; ExecutionRun/Result/Artifact runtime not accepted.
- W3–W7: not accepted; W7 remains a TIA production integration dependency.
- DB2-L / Issue #1358: OPEN / GATED; full PostgreSQL Agent Runtime remains NON_ACTIVATABLE.
- TIA Production / Issue #455: OPEN / GATED.
- Parent execution program / Issue #510: OPEN.
- TIA model provider adapter execution / Issue #417: OPEN.
- TIA DB3 Supabase/Neon resilience design / Issue #1529: OPEN; no live replication, failover or cutover.
- D03 retrieval: manual-only effective posture; no live retrieval.
- External supplier/customer communication, paid spend, credentials/key custody, production data transfer, deployment/cutover/release and binding commitments remain separately Owner-controlled.

### Development vs production distinction

DEC-AUTH-002/003 and DEC-PROGRAM-001 permit bounded design, documentation, deterministic tests and non-production development in parallel with Group Foundation work. They do **not** permit production activation or bypass of W0/W1/W2/W7, DB2-L, TIA Production, provider terms, exact-scope authorization or Owner-reserved actions.

The term “production-relevant semi-production pilot” in DEC-TIA-MVP-OPERATING-001 is the target operating direction, not evidence that the current repository is production-operational or that any gate has been waived.

## 7. Corrected execution order

1. **Reconcile current authority/status records first:** DECISION_REGISTER provider scope, Master Plan, Phase Tracker, README, TIA handover, capability matrix, Issue #1053 and superseded proposal labels.
2. **Continue safe non-production commercial-domain work in parallel:** design and test immutable OfferRevision / supersession / expiry / counter-offer semantics; connect negotiation history to the existing TradeRequest/RFQ/Offer records without creating a parallel commercial pipeline.
3. **Prepare the D07 association implementation contract/tests** from DEC-TIA-D07-LINKAGE-001; keep it non-persistent until W1 exact-scope authorization, audit and transaction requirements are accepted.
4. **Specify the AD-058 external interaction gateway boundary** with D01/D02/D05/D08 responsibilities, and TIA RFQ/offer correlation. Draft-only; no live dispatch or inbound external account.
5. **Continue Group W1/#521, W2 entry and TIA DB2-L/#1358 / TIA Production/#455 closure in parallel.** Only after their acceptance may the corresponding persistent/runtime/production compositions be activated.
6. **Then run one integrated acceptance journey** for Polish apples import to Egypt, Egyptian coal export and crude fish-oil cross-trade, preserving exact party roles, origin/destination/transit geography, evidence status, open questions, offer revisions, approvals and D07 association. No fabricated price, freight, insurance, tariff, tax, availability or route result.

## 8. Audit limitations and evidence discipline

This is a focused cross-repository and MVP-relevant governance/source audit. It inventories all matching repositories returned by the connected GitHub repository search and inspects the key decisions, open blocker issues, open PRs, TIA domain models, Group task/handoff code, communication paths, offer persistence and current execution documents.

It is **not** a claim that every source file, every test, every architecture AD-001–AD-073 or every issue in the organization has been exhaustively re-reviewed. The next full architecture-wide reconciliation should use the Owner-Directed Enterprise Capability Reconciliation Register and W0 source register, then trace only material changes since their last exact-main review. Do not relabel this bounded audit as W0, W1, W7 or production acceptance.

### Primary repository evidence

- `docs/governance/DECISION_REGISTER.md` — current baseline decisions and later TIA-specific decisions.
- `docs/architecture/ADR-003-CLOUD-RUN-CLOUDFLARE-PORTABILITY.md` — Owner-approved initial runtime target.
- `docs/implementation/TIA_MVP_PROVIDER_SELECTION_AND_EXECUTION_BASELINE_2026-12-13.md` and merged PR #1481 — Supabase first TIA MVP database target, no production activation.
- `docs/implementation/DEC-TIA-WPA-002_OWNER_AUTHORIZATION_GEMINI_FREE_MVP.md` — narrow PUBLIC-only Gemini Free authorization and operational prerequisites.
- `docs/governance/TIA-DEC-2026-12-20-04_D03_Delegated_Retrieval_Policy.md` — manual-only effective D03 retrieval posture; PR #1793 policy questions superseded.
- `docs/implementation/DEC-TIA-WP1-PRODUCT-REFERENCE-001_PURE_DOMAIN_2026-12-20.md`; `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`; `DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001`; `DEC-TIA-WP5-PROVENANCE-001` — pure domain permissions and boundaries.
- `docs/implementation/DEC-TIA-D07-LINKAGE-001_CAPABILITY_SIGNAL_ASSOCIATION_DECISION_2026-12-19.md` — explicit many-to-many conceptual D07 link.
- `docs/architecture/AD-037_UNIFIED_ENTERPRISE_COLLABORATION_COMMUNICATION_DIGITAL_WORKPLACE.md` and the AD-058 scope in the architecture/department traceability records — internal vs external interaction boundary.
- `src/tia/offers/models.py`, `src/tia/offers/postgres_repository.py`, `src/tia/outreach/models.py`, `src/tia/outreach/lifecycle.py` — current offer/RFQ state and persistence.
- `src/group_operating_systems/tasks/`, `src/ai_group_platform/inbox.py`, `src/ai_group_platform/internal_notifications.py`, `src/group_operating_systems/mobile/telegram_gateway.py` — shared task/handoff and internal/Telegram interaction components.
- Issues #510, #521, #417, #455, #1053, #1358 and #1529; PRs #1481, #1793 (closed as superseded), #1825 (closed as superseded), #2153, #2154, #2155 and #2156.

**Final disposition:** reconcile the stale authority/status records before expanding persistence or production-facing behavior. Do not restart architecture design, rebuild already implemented D03/TIA links, create duplicate Group engines, or bypass any accepted gate.
