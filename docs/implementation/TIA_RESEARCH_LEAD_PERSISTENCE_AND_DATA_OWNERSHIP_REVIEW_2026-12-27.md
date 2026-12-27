# TIA Research Lead Persistence and Data Ownership Review

**Date:** 27 December 2026  
**Status:** Architecture review / proposal only. No schema, API, permission, runtime or production change is authorized by this document.

## 1. Current implementation facts

1. Group Search responses are projected by `src/tia/discovery/search_results.py` into `CountryDeskSearchLead` and `CountryDeskSearchResult`.
2. The projection explicitly states that it does not persist evidence, create a `DiscoveryCandidate`, or verify supplier identity.
3. `TIAApplication.run_research_desk_as` and `_run_group_search_request_as` execute the governed Group search, record the TIA business audit event, and return a `CountryDeskSearchExecution`. They do not persist the projected leads or run coverage.
4. `DiscoveryCandidate` is a structured pre-counterparty identity record requiring a legal name, country, at least one role, source URL and source name. It is not a safe storage target for an unverified search-result title/snippet.
5. `decide_discovery_candidate_as` is the explicit decision point that can convert an accepted discovery candidate into a Counterparty profile. A raw SearchLead must never reach that transition directly.

## 2. Ownership and storage boundary

The current TIA data-domain ownership register assigns:
- Counterparty identity, roles and supplier/buyer capability to the TIA Counterparty Registry; external official registries remain authoritative.
- Source Evidence and Claim Assessments to the TIA Evidence Registry; source evidence remains distinct from supplier identity and capability assertions.

The current WP5 storage inventory contains a persistent `tia_discovery_candidates` family, but no persistent Research Desk Lead / Search Run family. The raw Group Search projection is therefore ephemeral today.

The full AD-023 decision artifact was not located in this repository during this review. The current TIA ownership register references AD-023 and explicitly leaves the shared Product/Service identity and cross-Business reuse boundary unresolved before product identity persistence. This proposal creates no Product/Service master and does not alter that boundary.

## 3. Data-governance blockers

- `TIA_DATA_CLASSIFICATION_WORKING_MATRIX.md` records no approved classifications for the listed TIA record families; classification remains unassessed.
- Retention and legal-hold rules remain open.
- The approved source-freshness decision requires source/field-specific freshness and recheck rules; it does not authorize a universal TTL or numeric age threshold.
- A Research Lead linked to a TradeRequest reveals commercial sourcing intent. Public source URL does not make the linked Research Lead record PUBLIC.
- Provider terms may separately constrain storing result snippets or excerpts. Query-disclosure approval is not, by itself, a storage-retention or excerpt-licensing approval.

Consequently, no persistent Research Lead store should be activated until the Owner-approved classification, retention/legal-hold and freshness policy references exist. This must not block live discovery or display of authorized lead-only results.

## 4. Proposed next integrated work package

**Research Lead History and Policy-Gated Persistence**

Create a TIA-owned Research Desk Lead observation store, separate from both the Counterparty master and the D03 evidence store.

### Record semantics

- `LEAD_ONLY`: a search result, not a verified supplier.
- `identity_state=UNRESOLVED`: no legal identity has been established.
- `source_policy_state=UNKNOWN`: no D03 source retrieval grant is implied.
- `counterparty_id=null`: no Counterparty profile has been created.
- Preserve Group provider ID/version, request ID/version, plan digest, query ID, rank, result URL/title, observation time, country/language/role context and source-category context.
- Preserve run coverage, attempted/completed/incomplete/not-started query IDs, failures, usage units and partial status.
- Deterministic lead IDs and scope-bound idempotent upsert prevent duplicate records on retries.
- Keep each Business scope isolated.

### Minimize retained provider content

Default persistence proposal:
- Do not persist the raw query text, provider response body, or snippet/highlight text.
- Persist a SHA-256 digest and length for the snippet, so the observation can be traced without copying the excerpt.
- Keep the live snippet in the immediate Research Desk response only.
- Persist result URL/title and provider/query lineage only after a storage policy is approved.
- Any later decision to retain snippet text requires explicit source/provider storage-rights and retention approval.

### Preserve useful discovery

- If persistence is not configured or a storage policy is absent, return all authorized search leads and coverage normally with `persistence_status=not_configured`; do not suppress or discard successful discovery.
- If persistence fails, preserve the successful response and report a reason-coded persistence failure; do not promote any lead.
- Persisted leads must never auto-create a `DiscoveryCandidate` or `CounterpartyProfile`.
- Conversion to `DiscoveryCandidate` requires separately verified identity fields and source-backed roles, plus the existing explicit acceptance workflow.
- D03 source-policy unknown/denied must not hide a lead; it only blocks the protected retrieval operation.

## 5. Required acceptance tests for the future package

1. Partial provider success preserves all successful leads and run coverage.
2. Idempotent replay upserts the same lead IDs and creates no duplicates.
3. A lead cannot cross Business scope or TradeRequest version boundaries.
4. A persisted lead remains LEAD_ONLY, identity unresolved and unlinked to a Counterparty.
5. No raw query text, snippet text or provider response body is persisted by default.
6. Missing classification/retention/freshness policy returns leads normally but performs no durable persistence.
7. Persistence failure does not discard successful search results.
8. Search lead metadata is not promoted to D03 source evidence or supplier-confirmed capability.
9. No Product/Service master persistence is introduced.
10. Coverage and source-policy unknown/denied statuses remain visible without suppressing unrelated results.

## 6. Owner decision required before durable persistence

The Owner must approve:
- The classification for Research Lead records linked to a TradeRequest (recommended starting position: INTERNAL / COMMERCIAL-SENSITIVE, not PUBLIC).
- A retention and legal-hold policy reference and its duration.
- A freshness/recheck policy reference for lead observations.
- Whether result URL/title metadata may be retained under the selected search provider's terms.

Until those decisions are recorded, this remains a design proposal. The existing ephemeral lead response remains the active behavior.
