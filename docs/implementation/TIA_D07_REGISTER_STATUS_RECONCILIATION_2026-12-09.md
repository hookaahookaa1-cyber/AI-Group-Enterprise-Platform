# D07 Opportunity Register — Source Status Reconciliation

**Date:** 2026-12-09  
**Baseline:** `main` at `43c981e051893d5bee812540a75811a9818c097d`  
**Source files:** `docs/organization/departments/D07_STRATEGY_BUSINESS_DEVELOPMENT_DOS.md`; `docs/implementation/APPENDIX_B_IMPLEMENTATION_IMPACT_CROSSWALK_2026-12-08.md`; `docs/implementation/TIA_D07_OPPORTUNITY_LINKAGE_CONTRACT_PROPOSAL_2026-12-09.md`; `docs/implementation/TIA_COMMERCIAL_DOMAIN_IMPLEMENTATION_PACKAGE_MAP_2026-12-09.md`  
**Status:** BOUNDED DOCUMENT RECONCILIATION — NO AUTHORITY OR IMPLEMENTATION CHANGE

## 1. Purpose

Resolve the wording/status ambiguity identified in the earlier TIA commercial capability draft, using the current-main source documents. This note records what each source actually says and the narrow conclusion supported by the combined evidence. It does not amend the D07 Department Operating Specification, approve an architecture decision, assign a new System of Record, or authorize runtime work.

## 2. Exact source statements

### 2.1 D07 Department Operating Specification

The D07 DOS declares its **Specification status** as **Draft for enterprise capability audit**.

Its §6, “Tool and knowledge requirements,” lists the “Opportunity/CRM pipeline” current baseline as:

> TIA commercial pipeline is specialized; group strategic opportunity register needs specification.

Its §8, “Repository evidence review — refreshed 2026-11-29,” states that the repository contains a D07 Strategy & Business Development reference operating system and identifies these implemented/tested reference-level elements:
- `OpportunityRecord` and `OpportunityStage`, with evidence-linked stage transitions;
- `MarketSizingAssessment`;
- `BusinessCase`;
- `OpportunityRevenueEvidence`, separating pipeline forecast from contracted, invoiced and collected values; and
- `OpportunityPortfolioSnapshot`.

The same §8 separately records material remaining gaps, including no live market/search source, incomplete investment-model coverage, incomplete venture-intake conversion/linkage to OpportunityRecord, and reference-only persistence/authorization tests.

### 2.2 Appendix B implementation impact crosswalk

Appendix B §1 says D07 already owns a typed Group opportunity lifecycle, scoped repository, evidence-gated transitions, business-case and market-sizing records, and revenue-stage evidence. It also says the Group Intelligence cross-company read and governed feed into D07 are not implemented and accepted.

Appendix B §4 classifies the D07 Group opportunity register/lifecycle as an implemented and tested **reference capability**, identifies `src/group_operating_systems/strategy/models.py`, `service.py`, and `repository.py`, and explicitly states that the pipeline is not yet fed by a proven Group Intelligence cross-company workflow.

Appendix B separately classifies capability-led opportunity intake as planned/not implemented and warns against fabricating a buyer request.

### 2.3 TIA–D07 linkage proposal and package map

The merged TIA–D07 linkage proposal keeps D07 as the canonical Group opportunity identity/lifecycle and TIA as owner of its commercial request/deal workflow records, while leaving link cardinality, link vocabulary, promotion and projection/synchronization unresolved.

The merged #1053 execution map preserves the same boundary and does not resolve D07's capability-led representation or TIA–D07 link contract.

## 3. Reconciled interpretation supported by the sources

There is no necessary contradiction between an existing reference-level D07 opportunity lifecycle and an incomplete Group strategic opportunity register as an end-to-end operating capability.

The narrow supported interpretation is:

1. **Implemented at reference level:** D07 has typed opportunity, market-sizing, business-case and revenue-stage records, scoped persistence and evidence-gated lifecycle operations, with named reference tests.
2. **Not established as complete/accepted:** the broader strategic opportunity register/intake operating capability, its complete source coverage, Group Intelligence cross-company feed, end-to-end departmental orchestration and operational/production acceptance.
3. **Still absent:** an approved capability-led intake path that represents a sourced capability or market-gap signal without fabricating a buyer, customer problem, demand quantity or TradeRequest.
4. **Canonical identity boundary:** reuse D07's existing Group opportunity identity/lifecycle; TIA retains its own commercial request/deal records. Do not create a parallel Group opportunity master.
5. **Unresolved contract:** cardinality, link types, promotion authority, capability-led D07 representation, read projections, synchronization, scope authorization and audit remain undecided.

This interpretation preserves the wording of both D07 DOS §6 and §8 without silently rewriting either.

## 4. Required source correction — owner/steward review, not selected here

D07/Architecture should decide whether a future D07 DOS revision should distinguish these two statements explicitly:
- “D07 typed OpportunityRecord reference lifecycle exists”; and
- “the complete Group strategic opportunity register/intake and cross-department intelligence feed remain incomplete.”

Until that review, retain the D07 DOS's declared Draft status and do not treat this note as an approved replacement.

## 5. Implementation and acceptance implications

No runtime work should be inferred from this reconciliation. Before any capability-led D07 implementation, the accountable authorities must approve:
- the record that may exist before a buyer/problem is validated;
- the evidence and qualification criteria for promotion into OpportunityRecord;
- link cardinality and identity mapping between TIA records and D07;
- actor, exact scope, permissions, audit, history, idempotency and concurrency semantics;
- lifecycle synchronization/projection rules and conflict handling; and
- migration, rollback and recovery evidence under accepted W1 contracts.

Acceptance must prove that a capability-only signal can exist without fabricated buyer demand, demand/capability/hybrid provenance remains distinct, D07 stage gates remain intact, TIA and D07 lifecycles do not silently synchronize, retries do not duplicate links, and cross-scope access is denied absent explicit authority.

## 6. Disposition

- D07 OpportunityRecord reference lifecycle: **PRESENT — REFERENCE LEVEL**.
- Complete Group strategic opportunity register/intelligence feed: **NOT ESTABLISHED / NOT ACCEPTED**.
- Capability-led intake without fabricated demand: **NOT IMPLEMENTED**.
- TIA–D07 cardinality/promotion/projection contract: **OPEN**.
- D07 DOS §6/§8 wording: **REQUIRES D07/ARCHITECTURE REVIEW**.
- W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain unaccepted; TIA commercial runtime implementation remains sequenced after accepted W7.

No runtime, schema, API, migration, permission, provider, credential, retention, export, deployment or production behavior changed. No tests were run for this documentation-only increment.
