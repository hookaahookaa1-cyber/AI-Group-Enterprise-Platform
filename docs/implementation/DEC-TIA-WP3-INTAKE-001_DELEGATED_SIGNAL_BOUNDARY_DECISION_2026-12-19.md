# TIA WP-2 / WP-3 Delegated Commercial Decisions and Execution Boundary

**Decision ID:** DEC-TIA-WP3-INTAKE-001  
**Date:** 2026-12-19  
**Status:** APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL / DOMAIN SCOPE ONLY  
**Work:** Issue #1053; WP-2 Counterparty Capability Network; WP-3 Capability-Led Intake  
**Related PR:** #1696

## 1. Authority and decision method

This record applies the Owner-approved:
- DEC-AUTH-001/002 productivity-first internal delegation;
- DEC-AUTH-003 production-first, risk-proportionate execution;
- DEC-AUTH-004 unstaffed-organization interim role substitution;
- DEC-TIA-DATA-002 temporary TIA Operating Business Owner / commercial Data Owner assignment;
- TIA-DEC-2026-12-10-01 Integrated Work Packages and technical/programming delegation.

Under DEC-AUTH-004, the current assistant is the interim decision surrogate for routine internal CEO, Department Director, reviewer and departmental decision functions across D01–D09 while those roles are unstaffed. It must analyze, decide, record and proceed without waiting for nonexistent role-holders. This is an attributable role-substitution decision by the assistant, not a claim that a separate human or production department Agent acted.

The review below considers the relevant EMP-001, D01, D03, D05, D07 and D02 perspectives. Because the same assistant performs the interim role substitution, this is **not independent assurance**, does not fabricate separate departmental approvals, and does not replace legally required or genuinely independent professional sign-off.

The Owner retains final authority and the reserved matters listed in the governing decisions. No Owner-reserved action is taken here.

## 2. Repository-grounded baseline

The current source review and approved governance register establish:
- EMP-001 is temporarily assigned as TIA Operating Business Owner / commercial Data Owner.
- D01 stewards workflow completeness, task hand-offs and lifecycle.
- D03 stewards research/source appraisal and evidence quality; it does not own the underlying commercial decision or legal interpretation.
- D05 owns legal/regulatory interpretation and classification/privacy/retention policy within its mandate.
- D07 owns the canonical Group opportunity identity and lifecycle.
- D02 is technical Data Custodian, subject to W1 identity, audit, persistence and access controls.
- Existing TIA discovery is request-led and tied to TradeRequest; Offer is a quote snapshot; CounterpartyProfile is the existing party identity parent.
- No semantically safe existing TIA runtime record was found for a capability-led signal that may have no buyer, demand, customer problem or TradeRequest.
- D07 OpportunityRecord is not a substitute for a capability-only signal; it has buyer/problem-shaped entry fields and evidence/stage controls.

These are source/repository findings, not claims of runtime acceptance.

## 3. Delegated decisions

### D-01 — Capability-led intake record boundary and conceptual SoR

**Decision: SELECT OPTION A — a separate, bounded TIA intake-signal record.**

The conceptual record name is **TIAIntakeSignal**. It is a TIA-owned research/intake signal, separate from:
- TradeRequest and DiscoveryCandidate (demand/request-led);
- CounterpartyProfile (party identity);
- Counterparty capability assertions (what a party claims it can do);
- Offer (supplier quote and terms);
- D07 OpportunityRecord (canonical Group opportunity).

**Accountability and boundary**
- Accountable commercial Data Owner / conceptual SoR: EMP-001, under the temporary DEC-TIA-DATA-002 assignment.
- Workflow stewardship and hand-offs: D01.
- Source appraisal and evidence-quality methodology: D03.
- Legal/regulatory meaning and classification/privacy/retention policy: D05.
- Technical custody and implementation: D02, only under accepted W1 controls.
- D07 remains owner of the target Group opportunity identity and lifecycle; it does not become the SoR for the raw TIA intake signal.

**Rationale**
1. It preserves a capability-led signal when no buyer or demand has been established.
2. It avoids fabricating a TradeRequest, buyer, customer problem, volume, price or forecast.
3. It avoids corrupting the semantics of CounterpartyProfile, Offer or D07 OpportunityRecord.
4. It provides one bounded TIA source record that may later be assessed for a governed D07 hand-off without automatic promotion.

This is a conceptual/domain SoR decision only. It does not define a runtime class, table, schema, repository, field catalogue, API, permission, migration, persistence implementation or activation date.

### D-02 — Permitted meaning and prohibited inference

**Decision: APPROVE the signal as a research lead only.**

A TIAIntakeSignal may preserve, where supported:
- the source's original statement and source reference;
- the reported product/service, capability or market observation;
- stated geography and its source precision;
- a proposed buyer, partner or demand hypothesis, explicitly labelled as a hypothesis;
- observation, collection and assessment timestamps as distinct values;
- evidence references, conflicts, unknowns and review state.

The signal alone is not proof of:
- buyer demand, customer need, purchase intent or a qualified opportunity;
- a counterparty's verified capability, live capacity, availability, stock or allocation;
- ownership, custody, control, agency, authority to bind or willingness to transact;
- licence, certification, legal eligibility, regulatory compliance or market access;
- price, volume, forecast, revenue, fee entitlement or commercial commitment.

A website statement, directory entry, role label or marketing claim remains a sourced assertion. A recent collection time does not make the underlying assertion current. Unknown, conflicting, stale, unsupported or unquantified information remains explicitly so.

### D-03 — Boundary with D07 canonical opportunity lifecycle

**Decision: CONFIRM D07 OpportunityRecord as the canonical Group opportunity identity and lifecycle.**

TIAIntakeSignal is not a second Group opportunity master. It must not automatically create, merge into, promote, advance or mutate a D07 OpportunityRecord.

A future hand-off may be considered only when:
1. the D07 representation can truthfully express the signal without synthetic buyer/problem/forecast fields;
2. the applicable D07 entry criteria and evidence requirements are met;
3. source/evidence provenance and exact Group/Company/Business scope are preserved;
4. a typed TIA–D07 reference/link contract and deduplication behavior are accepted;
5. the D07 lifecycle authority accepts the hand-off under its stage controls.

Until those conditions are satisfied, the signal remains a TIA research/intake record. A hand-off-ready state, if later designed, is not itself an OpportunityRecord or stage advancement.

This is the assistant's interim D07 decision-surrogate disposition, not an independent D07 review.

## 4. Cross-functional challenge and retained boundaries

The decision was checked against the following perspectives:

| Perspective | Disposition |
|---|---|
| EMP-001 commercial Data Owner | Separate TIA signal SoR; no synthetic demand; preserve commercial meaning and accountability. |
| D01 Operations | Keep intake workflow and lifecycle separate from request and D07 opportunity stages; explicit hand-offs only. |
| D03 Research | Preserve source wording, provenance, observation/collection/assessment times, evidence coverage and conflicts; no source/evidence master duplication. |
| D05 Legal & Governance | No legal conclusion, legal eligibility, source-right, classification, privacy, retention, legal-hold or deletion policy is invented by this decision. D05 policy/professional determinations remain required before affected processing or use. |
| D07 Strategy & Business Development | Keep D07 as canonical Group opportunity; no automatic creation, promotion, merge or stage transition. |
| D02 Technology & AI Systems | No technical implementation or persistence before W1 and accepted technical contracts. |

No separate departmental identity, reviewer signature or independent approval is represented as having occurred. This is one interim assistant decision-surrogate record with an internal cross-functional challenge.

## 5. Explicit non-decisions and stop conditions

This decision does **not** select or authorize:
- field-level classification labels, legal basis, purpose expansion, audience or onward disclosure;
- retention durations, legal holds, archive/deletion triggers or automated destruction;
- source collection rights, source licensing, external provider transfer or cross-border transfer;
- numeric freshness TTLs, confidence thresholds or universal source hierarchy;
- legal/regulatory/ tax conclusions or professional certification;
- D07 link cardinality, synchronization, promotion API or automatic lifecycle transitions;
- runtime model/schema, database migration, repository, API, permission, workflow, provider, matcher, ranking, UI, production deployment or live processing;
- outreach, supplier contact, RFQ, negotiation, procurement, paid use or external commitment.

**W1 / #521 remains OPEN and BLOCKING runtime persistence and activation.** D02 must not implement the new aggregate until the applicable W1 contracts and acceptance evidence are satisfied. DB2-L / #1358, W7 and production gates remain separate and open as recorded by the project.

Where classification, permitted purpose, source rights or transfer authority is unresolved, do not persist or route the affected content through an unapproved processing path. Continue safe documentation, analysis and reversible design work.

## 6. Acceptance obligations created by this decision

The following become design/acceptance obligations for the later integrated WP-2/WP-3 package; none is claimed as implemented or passed:

1. A capability-led signal can exist without a TradeRequest or synthetic buyer/problem/volume/price/forecast.
2. TIAIntakeSignal remains distinct from CounterpartyProfile, capability assertions, Offer and D07 OpportunityRecord.
3. Original source wording, provenance and origin are preserved; claims, facts, hypotheses, inferences, unknowns and conflicts remain distinguishable.
4. Source publication/as-of, observation, collection, assessment and revalidation times remain distinct.
5. Missing or incomparable evidence/freshness/policy remains UNKNOWN.
6. Exact scope is preserved on the signal and every future reference or hand-off.
7. No automatic D07 creation, promotion, merge, synchronization or stage advancement occurs.
8. D07 hand-off fails closed until the representation, link contract, evidence, scope and authority are accepted.
9. No intake or qualification state dispatches outreach, RFQ, procurement or commitment.
10. W1 audit, authorization, transaction, idempotency, recovery and D02 custody requirements are proven before runtime persistence.

The existing CAP-001–CAP-024, WP23-01–WP23-15, GOV-01–GOV-12 and integration cases remain acceptance inputs. This decision does not mark them passed.

## 7. Supersession of the Owner-facing request pack

This decision supersedes the request for Owner responses to O-1, O-2 and O-3 in `TIA_WP2_WP3_OWNER_DECISION_PACK_2026-12-18.md`. Those are routine internal conceptual/domain decisions and are now recorded under the existing interim role-substitution delegation.

O-4 is not an Owner decision to be repeatedly requested. It is a statement of the existing functional boundaries and hard stops. The assistant must continue routine internal analysis and execution under DEC-AUTH-004, while preserving genuine professional, independent-assurance, Owner-reserved and W1/production gates.

## 8. Decision status

**DEC-TIA-WP3-INTAKE-001: APPROVED UNDER OWNER-DELEGATED INTERIM ROLE SUBSTITUTION — CONCEPTUAL / DOMAIN SCOPE ONLY.**

The Owner may accept, reject or override this decision under DEC-AUTH-004. No Owner response is required for routine continuation within the stated scope.

**Next execution:** update the WP-2/WP-3 design traceability to use TIAIntakeSignal as the conceptual TIA intake SoR, retain D07 as the canonical Group opportunity SoR, and carry the above boundaries into the integrated acceptance plan. Do not begin runtime persistence or activation before W1 and the applicable D05 controls.


## 9. Pure domain implementation follow-through — 2026-12-19

The preliminary-design-only boundary is superseded only to the extent stated in `DEC-TIA-WP2-WP3-DOMAIN-IMPLEMENTATION-001`: pure immutable domain types and deterministic validation/transition functions are now implemented and tested. This does not authorize persistence, DDL/migrations, repositories, codecs, APIs, permissions, Agent tools, D07 writes/links, providers, external transfer or production behavior. W1/#521 remains the prerequisite for durable persistence, trusted identity, audit and activation.
