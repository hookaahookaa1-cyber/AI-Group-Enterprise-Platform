# W0 Owner Decision Gap Register — 16 December 2026

**Status:** Decision brief only — no Owner decision is made or implied by this document.  
**Repository baseline:** `276e1954825ce88e833a9257157b9e76d36b58df` (post-PR #1640).  
**Governing records:** `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md` §5.1 and `docs/implementation/W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md` §§6.151–6.152.

## 1. Purpose and decision rule

Seven architecture IDs remain without a direct `TR-BASE` requirement row: AD-061, AD-062, AD-063, AD-068, AD-070, AD-071 and AD-072. Their functional owners and bounded evidence are known, but the detailed Owner-approved requirement scope and acceptance criteria are not sufficiently established to write truthful requirement rows.

This register asks for an explicit Owner disposition for each scope. It is not an architecture decision, implementation authorization, legal/compliance approval or production gate. Until an accepted successor decision/specification exists:

- Do not invent detailed requirements, acceptance criteria, data owners, systems of record or legal applicability.
- Do not mark an architecture N/A merely because no operating workflow is currently evidenced.
- Do not create new runtime modules or duplicate masters to make the traceability matrix look complete.
- Do not enable providers, transfer external data, contact third parties, dispatch RFQs/bids, submit tenders or make binding commitments.
- If an item is deferred or out of scope, record the exact rationale, applicability trigger, accountable owner and conditions for reconsideration.

## 2. Owner decision requests

| AD | Current bounded evidence | Owner decision required | Minimum scope to resolve before a source-grounded TR row can be written |
|---|---|---|---|
| **AD-061 — Responsible Business Conduct, Human Rights & Supply Chain Due Diligence** | D05 has legal-entity, contract and compliance-obligation primitives. The detailed AD-061 specification remains UNKNOWN / NOT VERIFIED; no dedicated supplier/value-chain due-diligence lifecycle is evidenced. See W0 source register §6.85 and §6.151. | Confirm whether AD-061 is an in-scope Group capability, an activity/jurisdiction-triggered Company capability, or explicitly deferred. Approve the accountable policy/operating owner. | Supplier/value-chain scope; applicability and jurisdiction rules; risk assessment and evidence requirements; remediation and monitoring lifecycle; escalation/exception handling; legal review; record ownership; acceptance criteria. Do not assume universal human-rights duties or clearance. |
| **AD-062 — Intellectual Property, Intangible Assets & Innovation Rights** | D08 verifies creative-asset usage rights before marketing approval/rendering. No Group IP ownership, assignment, licensing-chain or intangible-asset portfolio lifecycle is evidenced. See W0 source register §6.86 and §6.151. | Confirm whether a Group-wide IP/intangible-asset register and lifecycle are required, or whether D05/D08 existing rights checks are sufficient for the approved business scope. | Asset classes and ownership; creation/background/foreground rights; assignment and licensing; third-party usage; evidence/renewal/expiry; dispute/enforcement handoff; accountable owner and canonical record. |
| **AD-063 — Information Manipulation, Disinformation & Coordinated Influence Risk** | D03 has source trust, provenance, license/access and verification controls. No specialist disinformation classification, coordinated-influence monitoring or incident workflow is evidenced. See W0 source register §6.86 and §6.151. | Confirm whether a dedicated AD-063 capability is required and define its purpose, boundaries and authorized users. | Definitions and taxonomy; in-scope sources and collection authority; evidence/provenance; classification thresholds; human review; incident/escalation process; privacy/legal boundaries; retention and audit; acceptance criteria. Do not infer monitoring or surveillance authority. |
| **AD-068 — Mergers, Acquisitions, Strategic Investments & Corporate Development** | D07 has opportunity, market-sizing and business-case evaluation with independent Finance/Legal/Operations review and Owner approval. No M&A deal execution, acquisition diligence or portfolio-ownership lifecycle is evidenced. See W0 source register §6.65 and §6.151. | Confirm whether M&A/strategic investment execution is in Group scope, and whether the current D07 business-case capability is only a pre-deal assessment stage. | Deal/opportunity identity; due-diligence workstreams; valuation/funding; legal and regulatory review; Owner approval; signing/closing boundary; post-close integration; portfolio monitoring; canonical record owner and evidence criteria. |
| **AD-070 — Franchise, Business Licensing & Network Operations** | The architecture is classified as optional/company-specific. Bounded repository inspection found no dedicated franchise service or lifecycle tests. See W0 source register §6.67 and §6.151. | Choose explicitly between Group shared capability, optional Company-specific capability activated only by a Company decision, or deferred/out of scope. | Franchise/licensing model; franchisee/licensor roles; territories; agreement lifecycle; onboarding; fees/royalties; operating standards; compliance/audit; termination/renewal; Company-vs-Group ownership. |
| **AD-071 — Government, Public Sector & Institutional Relations** | General public-sector opportunity research may use existing research/opportunity records. No dedicated government stakeholder or institutional relationship lifecycle is evidenced in the bounded repository inspection. See W0 source register §6.68 and §6.151. | Confirm whether a dedicated institutional-relations capability is required and which entity/department owns it. | Stakeholder/agency identity; engagement and meeting lifecycle; commitments and actions; authority/representation controls; public-sector ethics/anti-bribery/legal review; evidence and retention; relationship ownership; approval boundaries. |
| **AD-072 — Tender, Bid, Proposal & Competitive Opportunity** | TIA supports RFQ drafting, Foundation approval handoff and structured offer intake. Its RFQ lifecycle has no dispatch state; no complete tender discovery, compliance matrix, bid submission or award tracking is evidenced. See W0 source register §6.69 and §6.151. | Confirm whether AD-072 is a Group-wide tender capability or a TIA/company-specific commercial capability, and define the intended boundary between tender bids and TIA RFQs/offers. | Tender discovery and eligibility; opportunity identity; requirements/compliance matrix; bid/no-bid; team and costing; legal/compliance/Owner approvals; deadline and submission evidence; clarification/award/loss outcomes; canonical ownership. External submission remains separately approval-gated. |

## 3. Required disposition format

For each AD, the accepted Owner successor record must state one of:

1. **In scope:** approved capability boundary, accountable owner, canonical data owner/system, lifecycle, dependencies, acceptance criteria and any approval gates.
2. **Conditional:** exact Company/activity/jurisdiction trigger, decision authority, minimum controls and evidence required before activation.
3. **Deferred:** reason, accountable owner, dependency, review trigger/date and explicit non-activation boundary.
4. **Out of scope / N/A:** reasoned scope exclusion, authority, affected entities and conditions that would reopen the decision.

A blank, UNKNOWN or NOT VERIFIED status is not an implicit N/A. The decision must be linked to the relevant AD and then translated into a source-grounded internal `TR-BASE` row only if a requirement is approved.

## 4. Dependencies and gate effect

- This register does not close W0. W0 remains ACTIVE / NOT CLOSED until the seven scopes are explicitly dispositioned and the full source → requirement → AD → owner/system-of-record → code → tests → exact-head CI → integration → operational acceptance crosswalk is complete.
- W1 remains OPEN / BLOCKING W2. Production-reachable Foundation composition and a concrete protected-operation UoW are still not proven.
- DB2-L #1358 remains OPEN. TIA Production #455 remains OPEN / GATED.
- No decision in this register authorizes external supplier contact, RFQ dispatch, tender submission, provider activation, legal/tax/compliance approval, production data use or production launch.

## 5. Evidence references

- `docs/implementation/AI_GROUP_TIA_W0_BASELINE_RECONCILIATION_2026-12-16.md` §5.1 — seven direct-AD gaps and current dispositions.
- `docs/implementation/W0_GROUP_INTELLIGENCE_DATA_DOMAIN_AND_SOURCE_REGISTER.md` §§6.65, 6.67–6.69, 6.85–6.86, 6.151 — source/code/test boundaries.
- `docs/requirements/TRACEABILITY_MATRIX.md` — 73 unique internal trace keys; 66/73 AD IDs directly mapped; no new key for the seven unresolved scopes.
- `docs/implementation/IMPLEMENTATION_DEPENDENCY_MAP.md` — W0/W1/DB2-L dependencies and gate order.


## 6. Governance decision-register cross-check — 16 December 2026

Reviewed the current repository copies of:
- `docs/governance/DECISION_REGISTER.md` (237 lines; blob `9be73626ff5fd2044993621265f8acd277c58372`). No explicit decision row or direct AD reference was found for AD-061, AD-062, AD-063, AD-068, AD-070, AD-071 or AD-072.
- `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md` (163 lines; blob `2a46272dd94e24a86da0536e6f3a8511f72ba812`). No direct AD reference for those seven scopes was found.

This is a bounded text/source check, not proof that no broader Owner decision could apply. The Owner must confirm whether any general decision covers a given scope before a new architecture or requirement is written. The existing TIA technical delegation governs routine technical/programming execution only; it does not approve new architecture scope, legal/compliance positions, external communication, spending, tender submission or production activation. No decision is made by this register.


## 7. Current-main checkpoint after PR #1640 — 16 December 2026

Current main: `276e1954825ce88e833a9257157b9e76d36b58df`. The governance source cross-check in §6 is current as of this baseline. PR #1640 exact-head Enterprise Batch and Activity Ledger checks passed; post-merge Activity Ledger passed; no post-merge Enterprise Batch run was returned. This register remains a decision brief only. No Owner decision has been made and all seven scopes remain pending explicit disposition.
