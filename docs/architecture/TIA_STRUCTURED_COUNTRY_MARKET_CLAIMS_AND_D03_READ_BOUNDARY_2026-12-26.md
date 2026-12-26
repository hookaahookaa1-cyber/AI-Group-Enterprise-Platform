# TIA Structured Country-Market Claims and D03 Read Boundary

**Date:** 2026-12-26  
**Status:** Implemented reference contract and reader; trusted composite inputs provider remains unconfigured.

## 1. Ownership boundary

- D03 / Group Research remains the system of record for source identity and policy metadata, captured/verified evidence, and reviewed findings.
- TIA owns the trade meaning of a country-market claim: product identity key, country, commercial role (production/origin, processing, supplier domicile, export/dispatch, destination/import, transit/logistics hub), and the distinction between SOURCE_VERIFIED and SUPPLIER_CONFIRMED.
- TIA does not copy D03 source/evidence/finding records into its own store. It stores/uses only the exact D03 reference DTOs and TIA's typed interpretation.
- A generic D03 ResearchFinding carries a TIA-owned versioned claim payload in its `claim` text under `claim_type=country_market_role`. D03 does not parse or own those trade semantics.

## 2. Structured claim payload

The canonical payload schema is `tia.country_market_role_claim.v1`. It binds:
- product identity key and ISO-3166 alpha-2 country code/name;
- country role and evidence state;
- exact D03 evidence ID/version and source ID/version;
- observed/expiry timestamps and rationale.

The D03 finding ID/version are not copied into the JSON payload; TIA binds them from the exact reviewed `ResearchFindingReference` returned by D03. The finding must cite the exact evidence ID in `evidence_refs`.

Serialization is deterministic (sorted keys, compact UTF-8 JSON). Parsing rejects duplicate keys, non-canonical JSON, unknown/missing fields, unsupported schema versions, wrong finding type/status, and evidence-reference mismatch.

## 3. D03 read surface and TIA adapter

The authorized D03 read port exposes:
- one exact active project reference;
- paginated reviewed findings for that project;
- paginated project evidence;
- paginated approved source metadata.

The TIA adapter returns immutable `ResearchFindingReference`, `ResearchEvidenceReference`, and `ResearchSourceMetadata` DTOs, including finding review provenance, evidence verifier/time, and source type/locator/reviewer/Owner-approval provenance. TIA uses only the D03 application-service read port; it does not access D03 repositories or SQL.

The `D03CountryMarketEvidenceReader` requires an exact immutable TIA `ResearchProjectLink` for the current TradeRequest ID/version and Foundation scope. It verifies the linked D03 project ID/version/status and paginates each collection against a stable snapshot, query fingerprint and deterministic ordering. It joins each structured claim only to the exact source/evidence versions and verifies the source/evidence/finding scopes and provenance before the claim can enter the adaptive country map.

## 4. Partial outcomes and non-blocking discovery

- A malformed country claim or missing exact source/evidence version is isolated to that finding. Other valid reviewed claims remain usable; the read result is PARTIAL with unresolved finding IDs.
- A denied, missing, stale or integrity-failed D03 read is UNAVAILABLE, not silently treated as complete evidence coverage.
- No project link is a normal NO_PROJECT_LINK state.
- These states do not become a global discovery kill switch. A trusted TIA input provider can preserve explicit user country/role constraints and continue localized search planning while showing the D03 evidence-read status/reason. AI_INFERRED/UNKNOWN hypotheses remain exploratory and cannot select roles.
- Search queries are not conditioned on D03 source-catalogue target matches. Zero catalogue targets still yields the declared country/role/language/source-category query frontier.
- D03 source policy and target-site retrieval permission remain separate from lead discovery. No D03 read operation in this design retrieves a target website.

## 5. Remaining integration ports

The TIA Research Desk service still requires a trusted composite `TIAResearchDeskInputsProvider`. The D03 reader now supplies reviewed country claims, evidence and source metadata, but these other inputs still need concrete trusted implementations:
- country-name/role resolution from TradeRequest fields into ISO country identities and explicit roles;
- product taxonomy / commodity category resolution;
- supplier/product/source-category terms in each selected country language;
- current D03 source-catalogue profile and target metadata projection.

Until those ports are composed, the TIA Research Desk service and runtime remain unconfigured by default. No provider is activated, no live search or target retrieval is performed, and no model transfer, supplier communication, paid usage or deployment is authorized.
