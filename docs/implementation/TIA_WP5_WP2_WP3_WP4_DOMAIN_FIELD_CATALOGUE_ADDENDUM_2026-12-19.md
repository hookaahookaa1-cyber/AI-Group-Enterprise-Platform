# TIA WP-5 Domain Field Catalogue Addendum — WP-2 / WP-3 / WP-4

**Date:** 2026-12-19  
**Status:** IMPLEMENTED PURE-DOMAIN FIELD INVENTORY — BOUNDED FIELD CLASSIFICATION ASSIGNED; RETENTION/ACCESS OPEN  
**Related:** Issue #1053; PR #1707; DEC-TIA-DATA-002; DEC-AUTH-004; DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001; DEC-TIA-WP4-DOMAIN-IMPLEMENTATION-001; W1/#521.

## 1. Purpose and limits

This addendum inventories the fields introduced by the pure, non-persistent WP-2/WP-3/WP-4 domain slices. It is a source-to-domain field catalogue, not a field-level classification approval, retention schedule, permission matrix, database schema or production data catalogue.

The objects are immutable Python domain types only. No DDL, migration, repository, codec, API, persisted record, durable audit or production behavior exists for these new WP-2/WP-3/WP-4 objects.

## 2. Ownership and SoR baseline

| Domain | Temporary Data Owner | Steward / specialist boundaries | System of Record |
|---|---|---|---|
| CounterpartyCapabilityAssertion | EMP-001 | D01 workflow; D03 source/evidence; D05 legal applicability; D02 technical custody | TIA domain object (non-persistent); identity remains existing CounterpartyProfile; source evidence remains existing EvidenceItem/ClaimAssessment |
| TIAIntakeSignal | EMP-001 | D01 lifecycle; D03 evidence; D05 classification/rights/retention; D07 canonical opportunity/link; D02 technical custody | TIA domain object (non-persistent); D07 remains canonical Group opportunity SoR |
| TIACommercialContext | EMP-001 | D01 workflow; D03 source appraisal; D05 contract/right/conflict/legal; D06 remuneration/Finance; D07 opportunity identity; D02 technical custody | TIA domain object (non-persistent); D05 ContractRecord, D06 Finance records and D07 OpportunityRecord remain their own SoRs |

These are accountability boundaries, not runtime access grants. The current code validates only supplied in-memory references.

## 3. Record-level classification and handling

| Record / source family | Current bounded handling decision | Field-level status |
|---|---|---|
| WP-2 capability assertion aggregate | BUSINESS_CONFIDENTIAL by default because it combines internal capability appraisal and counterparty commercial context; original source fragments may be PUBLIC only if source terms permit intended use | UNASSESSED per field |
| WP-3 TIAIntakeSignal aggregate | BUSINESS_CONFIDENTIAL by default; mixed/unknown/source-rights-uncertain content fails closed; public source fragment does not make internal assessment public | UNASSESSED per field |
| WP-4 TIACommercialContext aggregate | Treat as BUSINESS_CONFIDENTIAL for interim handling because it combines internal commercial relationships, participant roles, contract references, remuneration assumptions and conflict context; do not downgrade based on a public source fragment | D05 field-level review still required |
| D05 contract/right references | D05 remains SoR; TIA must not copy contract content or legal lifecycle; reference access is not granted by this catalogue | D05 classification controls |
| D06 remuneration/Finance references | D06 remains SoR for financial conventions and actuals; TIA scenario values are internal assumptions, not actuals | D06 classification controls |
| Public source fragment | PUBLIC only if genuinely public and source terms permit intended collection/processing/transfer | Specific source rights remain unassessed until checked |

No retention duration, legal hold, deletion trigger, legal basis, provider transfer, external disclosure or cross-Business access is approved here. W1/#521 remains blocking for persisted field access and audit enforcement.

## 4. WP-2 CounterpartyCapabilityAssertion field inventory

Source: `src/tia/capabilities/models.py`.

| Field | Meaning / constraints | Provenance / SoR | Owner / review | Classification / retention / access |
|---|---|---|---|---|
| assertion_id | Stable assertion identity | TIA-generated domain identifier; not persisted | EMP-001 / D02 | Aggregate handling above; retention UNASSESSED |
| scope | Exact Group + Business | Reuses Foundation Scope | EMP-001; D02 enforces later | Scope required in model; no runtime access grant |
| counterparty_id | Existing CounterpartyProfile reference | TIA CounterpartyProfile | EMP-001 / D03 | BUSINESS_CONFIDENTIAL aggregate |
| family | One of six selected capability families | DEC-TIA-WP2-CAPABILITY-001 | EMP-001 / D03 | Field-level classification UNASSESSED |
| activity, claim_key | Bounded activity and stable claim key | TIA domain claim semantics | EMP-001 / D03 | BUSINESS_CONFIDENTIAL |
| source_wording | Exact source statement, not rewritten as fact | Existing EvidenceItem/source reference | D03 | Source fragment class subject to source terms; internal aggregate BUSINESS_CONFIDENTIAL |
| evidence_ids | References to existing EvidenceItem IDs | EvidenceItem SoR | D03 / D02 | Exact scope checked in memory only; persisted reference integrity not implemented |
| dimensions[] | key, source_value, unit, period, basis, location, resource_holder, conditions | Original source values; no conversion/aggregation | D03 / D06 for financial interpretation | BUSINESS_CONFIDENTIAL aggregate; per-field classification UNASSESSED |
| geography | value + source precision (country/region/port/site/route/unknown) | Original source geography | D03 | No geography expansion; field-level status UNASSESSED |
| product_service_ref | Optional existing Product/Service reference | WP-1 identity boundary | EMP-001 / D03 | No identity master created |
| assessment_state | UNASSESSED/UNVERIFIED/CONFLICTING/OUTDATED/REJECTED/UNKNOWN; no VERIFIED state | Claim/evidence appraisal semantics | D03 | Does not replace ClaimAssessment or VerificationCheck |
| version, supersedes_assertion_id | Domain version and supersession reference | TIA domain semantics | EMP-001 / D02 | No persisted concurrency/history |
| effective_from, effective_to | Source-stated applicability period, not inferred validity | Source/evidence | D03 | Freshness/retention policy remains open |

## 5. WP-3 TIAIntakeSignal field inventory

Source: `src/tia/intake/models.py`; lifecycle: `src/tia/intake/lifecycle.py`.

| Field | Meaning / constraints | Provenance / SoR | Owner / review | Classification / retention / access |
|---|---|---|---|---|
| signal_id | Stable TIA intake signal identity | TIA domain identifier; not persisted | EMP-001 / D02 | BUSINESS_CONFIDENTIAL aggregate |
| scope | Exact Group + Business | Foundation Scope | EMP-001; D02 later enforces | Required; no runtime permission |
| kind | CAPABILITY / MARKET_GAP / SERVICE_GAP | TIA intake semantics | EMP-001 / D01 | Field-level status UNASSESSED |
| origin_kind, origin_reference | Public source, direct counterparty, internal research or owner-supplied origin | Originating source/reference | D03 / D01 | Source rights assessed separately |
| title, statement | Human-readable research lead, not a demand/order | Original source/internal research | EMP-001 / D03 | BUSINESS_CONFIDENTIAL aggregate |
| captured_by, captured_at | Capture attribution and offset-aware time | Caller-supplied provenance fields | D01 / D02 | Not trusted identity or durable audit |
| source_evidence_ids | Existing EvidenceItem references; required for public/direct-counterparty origins | EvidenceItem SoR | D03 | In-memory scope validation only |
| counterparty_ids | Existing CounterpartyProfile references | TIA CounterpartyProfile | EMP-001 / D03 | In-memory exact-scope validation only |
| capability_assertion_ids | WP-2 assertion references | WP-2 domain object | EMP-001 / D03 | In-memory exact-scope validation only |
| product_service_refs | Existing WP-1 Product/Service references | WP-1 boundary | EMP-001 | No product master created |
| geography | Source-precision geography; unknown has no value | Source evidence | D03 | No alias/route expansion |
| hypotheses[] | Typed buyer-segment/problem/demand/quantity/price/solution hypotheses | Internal research hypothesis | EMP-001 / D03 | Never canonical demand facts |
| status | RECEIVED/TRIAGE/RESEARCH/EVIDENCE_REVIEW/PARKED/READY_FOR_D07_REVIEW/REJECTED/CLOSED_NO_ACTION | D01 workflow decision | D01 / EMP-001 | Transition intent is not durable audit |
| version | In-memory optimistic version increment | TIA domain object | D02 later | No persistence/concurrency enforcement |

## 6. WP-4 TIACommercialContext field inventory

Source: `src/tia/commercial_context/models.py`.

| Field family | Included fields / meaning | Authority / SoR | Handling boundary |
|---|---|---|---|
| Context identity | context_id, scope, title, version | EMP-001 / TIA context | BUSINESS_CONFIDENTIAL aggregate; no D07 opportunity identity |
| Transaction axes | transaction_structure, supply_commitment_pattern, their evidence refs | EMP-001 / D01; D03 source appraisal | Independent axes; known values require source refs; field-level class UNASSESSED |
| D07 link | opaque d07_link_reference only | D07 association contract | No direct D07 opportunity ID, stage or approval copy |
| Participants | participant_ref, exact scope, participant function, source refs | Existing Group/TIA party SoRs | Participant function is context-specific, source-backed; no new identity master |
| Relationships | from/to participant refs, directional type, source wording, evidence refs, observed/valid times | EMP-001 / D03 | No agency, ownership, exclusivity or legal authority inference |
| TIARole | operational activity, served party, product/service/context/geography/term/source/authority reference/restrictions | EMP-001 / D05 where rights apply | Descriptive only; no permission or authority to bind |
| D05 ContractReference | D05 contract record ref/version, clause evidence refs, holder/grantor, activity/territory/term/restrictions | D05 ContractRecord is SoR | Opaque reference only; no TIA right or enforceability status |
| RemunerationScenario | payer/payee, scenario type, calculation base, proposed rate/amount/currency, formula/trigger/condition/timing/expenses/exclusions/assumptions/evidence/conflict ref/version | D06 Finance conventions/actuals; D05 contract terms | Non-binding scenario; no entitlement, calculation engine, payable or Finance posting |
| ConflictDisclosure | participants/parties served, description, discloser/time, sources, review reference, restrictions | EMP-001 / D01; D05 legal review | Factual disclosure, not legal clearance |
| ParticipantAllocation | participant, product/service, raw quantity/unit/period/grade/site-route/currency/price/price basis/delivery basis/allocated/unallocated/shortfall/evidence | EMP-001 / D03 / D06 | Raw participant-level values; no aggregation; comparability only if every basis matches |

## 7. Workflow, evidence and audit limitations

- WP-2/WP-3 reference validators inspect only supplied in-memory CounterpartyProfile, EvidenceItem and capability assertion objects. They do not query repositories, authorize access or prove stored referential integrity.
- WP-3 transition function returns an in-memory transition-intent with actor string, time, reason, versions and evidence refs. It is not a durable audit event or commit receipt.
- WP-4 models are immutable and non-persistent. D05/D06/D07 references are opaque; they are not checked against their authoritative SoRs.
- No classification enforcement, field-level permission, retention, legal hold, deletion, export or provider-transfer behavior is implemented.
- W1/#521 remains OPEN/BLOCKING for trusted identity, exact-scope authorization, durable audit append/ack/read-back, persistence, idempotency, concurrency and recovery.

## 8. Test evidence vs package acceptance

The following pure-domain tests passed on their respective exact code heads:
- WP-2/WP-3 integrated pure-domain scenario: TIA Operational Acceptance run 50401699352 — 101 passed, 1 warning, head `bbec8d743bc653ae6b5464bed0ec42a71afe883d`.
- WP-4 commercial-context domain slice: TIA Operational Acceptance run 50402698274 — 82 passed, 1 warning, head `c05cf14f5830c6a033d7968448ac1cd64020a70d`.

These tests are not a single integrated WP-5 batch and do not accept W1, DB2-L, field-level policy, D05/D06/D07 integration, migrations, APIs, production composition or external effects. Final Enterprise Batch Acceptance was skipped by workflow conditions in the cited runs.

## 9. Required next policy and technical work

1. D05 + EMP-001: field-level classification, purpose, audience, source rights, transfer, retention, legal hold and destruction decisions.
2. D06 + D05: remuneration field policy, contract reference projection and financial actual handoff.
3. D07 + EMP-001: accepted TIA-to-D07 link interface and lifecycle ownership; no automatic promotion.
4. D03: source-field provenance, freshness and claim-assessment lineage.
5. D02/W1: exact-scope service authorization, trusted identity, durable audit, persistence, idempotency, recovery and approved API boundaries.
6. QA/Data Owners: one integrated WP-1 through WP-5 acceptance batch with exact commit, test IDs, field catalogue and policy versions.

No Owner-reserved decision is requested by this addendum. It does not change production, spending, external communication or project-shape boundaries.


## 10. D05 field-level classification update — 2026-12-19

Decision `DEC-TIA-WP5-CLASSIFICATION-001` assigns **BUSINESS_CONFIDENTIAL** to every field in the WP-2 CounterpartyCapabilityAssertion, WP-3 TIAIntakeSignal and WP-4 TIACommercialContext aggregates and their nested value objects. This includes identifiers, scope, participant/counterparty references, source/origin wording and references, evidence IDs, raw dimensions/quantities/prices, geography, hypotheses, assessments, workflow states, versions, D05/D06/D07 opaque references, remuneration assumptions, conflict disclosures and participant allocations.

The earlier "UNASSESSED per field" entries in §§3–6 are superseded only for these specific newly introduced domain fields. The TIA-wide classification working matrix and all existing record families remain UNASSESSED unless separately decided.

Source distinction:
- Original source records remain classified under their own source/rights context. A genuinely public source EvidenceItem may remain PUBLIC only where source terms permit intended collection, processing and transfer.
- A public fragment copied or associated with internal capability appraisal, intake prioritization, commercial relationship, conflict or remuneration context is BUSINESS_CONFIDENTIAL in the TIA aggregate.
- Mixed/unknown/source-rights-uncertain content fails closed as BUSINESS_CONFIDENTIAL.
- D05 ContractRecord and D06 Finance records remain their own SoRs; TIA references are BUSINESS_CONFIDENTIAL pointers, not copied legal/financial content.

Retention duration, archive/legal-hold/deletion trigger, legal basis, external transfer, provider/subprocessor use and runtime access are still OPEN/NOT AUTHORIZED. No TTL/deletion/access control is implemented. W1/#521 remains blocking for persistence and enforcement.


## 11. WP-5 provenance value-object field inventory — 2026-12-19

Source: `src/tia/provenance/models.py`. Every field below is BUSINESS_CONFIDENTIAL under `DEC-TIA-WP5-CLASSIFICATION-001`; retention, legal hold, deletion and runtime access remain OPEN.

| Value object | Field groups | Provenance / SoR boundary |
|---|---|---|
| OfferFactEvidenceLink | Offer ID/version, field key/subkey, exact field-value snapshot, EvidenceItem ID, source locator, extraction method, link actor/time, mapping review state/reviewer/time, optional ClaimAssessment reference | Offer and EvidenceItem remain their own SoRs; link maps one field to one source item; mapping review is not claim confirmation |
| AnalysisInputProvenance | Analysis/offer/input key/kind, value state/value text, unit/currency/base currency, source reference/evidence IDs, observed/collected/valid-until times, provider, assumption rationale, recording actor/time | Raw value and source lineage only; assumptions remain explicitly separate; no cost/FX calculation or Finance actual |
| DiscoveryIdentityLink | DiscoveryCandidate and CounterpartyProfile IDs, match method/state, evidence IDs, rationale, creator/time, reviewer/time, supersession ref | Explicit reviewed association only; normalized name/country is a hint, not identity proof; no merge or status promotion |
| ReportLineageLink | Report/section/source-record IDs, source record kind/version, evidence IDs, source observed time, snapshot generation time, explicit lineage-gap note | Immutable report snapshot lineage; no live refresh or claim of currentness |

These are pure in-memory value objects. They do not query repositories or verify that referenced IDs exist. D03 evidence appraisal, exact-scope service authorization, persisted referential integrity and durable audit remain future acceptance requirements under W1.


## 12. Provenance test evidence — 2026-12-19

TIA Operational Acceptance run `50403820866` completed SUCCESS with **94 passed, 1 warning** at code head `c4cd101843bda04c1cd0393b9aacd6b9c9d0b595`, including the new `tests/test_tia_provenance.py` module. Project Activity Ledger run `50403820823` completed SUCCESS. These tests prove only pure value-object invariants; no persisted lineage, source-ID lookup, API, permission or durable audit is accepted.


## 13. WP-5 provenance validation boundary — 2026-12-19

The pure `tia.provenance.validation` functions now validate:
- OfferFactEvidenceLink against exact Offer ID/version/value snapshot, source evidence membership, counterparty subject and scope;
- AnalysisInputProvenance against exact CommercialAnalysisRecord/offer snapshot, raw CostComponent values, FX snapshot value and currency pair;
- DiscoveryIdentityLink against exact candidate/profile IDs and scopes plus supplied evidence references;
- ReportLineageLink against report ID/scope/generated time, section heading, source-record register and evidence IDs included in both section and report.

These are in-memory cross-record checks only. They do not inspect source text to decide claim support, independently verify identity, read repositories, authorize access, persist links or produce durable audit.


## 14. Exact source-record validation semantics — 2026-12-19

The in-memory validators now enforce:
- `OfferFactEvidenceLink`: exact Offer ID/version, fact-value snapshot, EvidenceItem ID in the Offer's source evidence list, EvidenceItem scope and counterparty subject. QUALITY_SPEC uses a required fact subkey.
- `AnalysisInputProvenance`: exact CommercialAnalysisRecord ID/scope and offer snapshot; raw CostComponent amount, currency, base currency and explicit `per_tonne` unit; exact FX snapshot rate and source/base currency pair; required missing components remain UNKNOWN rather than NOT_APPLICABLE or zero.
- `DiscoveryIdentityLink`: exact candidate/profile IDs and scope; referenced evidence must belong to either exact candidate or counterparty subject.
- `ReportLineageLink`: exact report snapshot time, section heading, source record register and section/report evidence lists; a gap must be present in report limitations or open items.

These checks still operate only on objects supplied in memory. They do not read repositories, inspect source content to decide claim support, merge identities or persist lineage.


## 15. In-memory validator test result — 2026-12-19

TIA Operational Acceptance run `50404692857`: **SUCCESS — 120 passed, 1 warning**, code head `bf71e40aa96c7d39f375ab22c89b7c1d057ae2c3`. Project Activity Ledger `50404692790`: SUCCESS. The tests include exact Offer version/value/evidence matching, cost/FX snapshot matching, explicit UNKNOWN handling, reviewed discovery identity references and report snapshot/section lineage-gap surfacing. No repository lookup or persistence was tested.


## 16. Provenance coverage validation — 2026-12-19

The WP5 provenance package includes three coverage gates:
- Offer: all material non-empty quote facts and each quality-spec key require a reviewed field-to-EvidenceItem mapping.
- Commercial analysis: every required/present cost component and every used FX basis requires a provenance state; SOURCE_STATED and ASSUMPTION remain distinct; required missing inputs remain UNKNOWN.
- Report: every section requires one or more source-lineage links or an explicit surfaced gap; every section EvidenceItem must be included in the section's lineage mapping.

TIA Operational Acceptance run `50405198870`: **132 passed, 1 warning**, code head `c83f88385df7492408d621814a72023f43e94cb0`. Project Activity Ledger run `50405198854`: SUCCESS. No persisted coverage enforcement is implemented.


## 17. Report lineage source-register limitation — 2026-12-19

The current `TIAReport` snapshot exposes typed source-ID registers for request, discovery candidate, counterparty, offer, verification check, analysis and risk review. It does not expose typed registers for operational assessments or identity links, nor a general arbitrary-source register.

Accordingly, `validate_report_lineage_link` cannot establish membership of an `OPERATIONAL_ASSESSMENT`, `IDENTITY_LINK` or `OTHER` source ID from evidence-list membership alone. Those source kinds require an explicit lineage-gap note surfaced in the report's limitations or open items. This is deliberately fail-closed: an EvidenceItem reference is not proof that an unregistered source-record ID belongs to the report snapshot.

This is an in-memory validation constraint only. It does not add report fields, persistence, repository lookup or API behavior.


## 18. Current-main merge status — 2026-12-19

The WP-2/WP-3, WP-4 and WP-5 pure-domain packages are now merged on main:
- PR #1696 / `8feccc7d0489df8dac52e3c13485a0c72b828c62`: WP-2 capability and WP-3 intake models/validators; 157 passed, 1 warning; D05 AST, DB2-L AST and Final Enterprise Batch/D01-D09 succeeded.
- PR #1698 / `fb7e0d6c9b5ed6ca9c2ab2e57b9feae4abc01b5a`: WP-4 commercial-context models; 173 passed, 1 warning; D05 AST and DB2-L AST succeeded; Final Enterprise Batch skipped.
- PR #1707 / `60d0bc4d2a1fa49316e91c18a8b8bda68c876df3`: WP-5 pure provenance models, reference validators and coverage gates; 116 passed, 1 warning; D05 AST, DB2-L AST and Final Enterprise Batch/D01-D09 succeeded.
- PR #1743 / `7539fa3ec781729a81c4c6ebf25033a6f62c53c9`: eight dated WP-5 source packets consolidated.

These are non-persistent implementation and documentation results. They do not close W1/#521, DB2-L/#1358, WP-5 integrated acceptance, CAP-001–CAP-024, D07 integration, D05/D06 service controls, or production/#455. Existing field-family classifications remain UNASSESSED; the separate bounded BUSINESS_CONFIDENTIAL decision applies only to the newly introduced WP-2/WP-3/WP-4/provenance aggregates. No retention, deletion, legal-hold, transfer or runtime-access decision is implied.
