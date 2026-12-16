# TIA layered research plan — non-persistent planning increment

**Date:** 2026-12-16  
**Branch:** `tia/layered-research-plan-draft-20261216`  
**Base:** `6e37aa4bd6f48e7169a0f0b23ee749c927d9c94c`  
**Parent work:** TIA commercial domain #1053; TIA–D03 integration #1313  
**Status:** Implementation proposal in PR review; not runtime or operational acceptance.

## 1. Why this increment exists

The existing TIA coverage planner already binds an immutable in-memory draft to the exact TradeRequest ID/version and Group/Company/Business scope. The D03 coverage reader/API/dashboard already expose approved source-version-bound descriptive assertions, but preserve UNKNOWN and select no sources while approved taxonomy and freshness authorities are absent.

This increment does not repeat those capabilities. It decomposes each explicit geography-role/product requirement into a deterministic, in-memory dependency graph of research-layer placeholders.

## 2. Layer sequence

For each distinct (geography role, exact country string) requirement, the planner emits:

1. **Coverage gap assessment** — represent the unresolved D03 coverage gate; does not create or approve D03 assertions.
2. **Market context** — dependent on the coverage gate.
3. **Company discovery** — dependent on the coverage gate.
4. **Website intelligence** — dependent on company discovery.
5. **Evidence review** — dependent on market context, discovery and website intelligence.
6. **Completeness review** — dependent on evidence review.

The same country in different commercial roles creates separate task chains. The planner preserves the request's exact product name and does not infer aliases, country codes, HS codes, activity jurisdiction, route legs or supplier eligibility.

## 3. Identity and resume boundary

Each task ID is a deterministic SHA-256 digest over request ID/version, exact Group/Company/Business scope, product name, geography role, exact country string and layer. A changed request version or scope produces different task identities.

`next_planning_frontier` is a pure dependency calculation over caller-supplied completed task IDs. It is only a planning simulation: it does not persist completion, verify a D03 review, establish authorization, or enable task execution. Durable resume remains gated by W1 typed write/audit/acknowledgement/transaction/recovery acceptance.

## 4. Hard constraints

- Every task remains DRAFT; `execution_enabled` is always false.
- Every task has an empty source-ID set; no source is selected.
- No D03 table/repository access or D03 write is introduced.
- No TIA plan/run/task persistence, worker scheduling, provider call, browser/search activation, paid usage, external transfer or supplier outreach is introduced.
- D03 remains the sole owner of source/project/evidence records and source lifecycle.
- No MATCH/PARTIAL/NO_MATCH is inferred. Unknown coverage remains a blocker.
- No legal, licensing, customs, certification, tax, supplier-qualification or financial conclusion is made.

## 5. Focused acceptance tests

`tests/test_tia_layered_research_plan.py` covers:
- exact geography-role separation and cross-trade country reuse;
- deterministic identity bound to request version and exact scope;
- dependency ordering and parallel market-context/company-discovery branches;
- planning-frontier calculation without execution readiness;
- missing-geography blockers;
- rejection of selected source IDs and execution-enabled tasks;
- invalid/duplicate completion references;
- rejection of self-referential and cyclic dependency graphs, including manually constructed drafts;
- exact six-layer completeness for every explicit geography-role/country requirement;
- deterministic task identity and exact product binding;
- rejection of cross-product and cross-geography dependency edges.

Full repository and exact-head CI are required before merge. This increment does not close #1313, #521, #1358 or #455 and does not change any phase gate.
