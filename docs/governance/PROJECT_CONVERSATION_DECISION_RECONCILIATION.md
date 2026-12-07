# Project Conversation Decision Reconciliation

**As of:** 7 December 2026  
**Purpose:** Reconcile decisions and architecture reviews established in the AI Group project conversations with repository documentation.  
**Status:** Living reconciliation note merged into `main` through PR #1012 (squash commit `6d192871cc6c911d6f41999301a80769c955cd6e`); not a substitute for the Decision Register, canonical architecture specifications, implementation evidence or Owner approval.

## 1. Governing interpretation

1. Explicit Owner-approved decisions govern over older conflicting draft wording.
2. A discussion, recommendation or assistant assessment is not automatically an Owner-approved decision.
3. A documented design is not proof of implementation, test execution, integration, production operation or commercial outcome.
4. Preserve AD-001..AD-073. Do not create AD-074, new departments or new phases to absorb these clarifications.
5. W0–W7 order remains unchanged; W1 remains blocking W2.

## 2. Decisions already represented in the repository

| Topic | Repository status | Evidence / note |
|---|---|---|
| DEC-GROUP-001 — modular private AI Group, value-driven autonomy | Documented | Decision Register and strategic vision |
| DEC-GROUP-002 — Personal First; Commercial-Ready by Architecture; commercialization only if financially justified | Documented | Decision Register and product strategy |
| DEC-GROUP-003 — Owner-led internal verification; no external assessor prerequisite | Merged in PR #1012 | Decision Register and PR scope |
| DEC-GROUP-004 — dedicated Group Intelligence Authority with purpose-bound cross-company read/analysis | Merged in PR #1012 | Decision Register and W0 evidence |
| DEC-GROUP-005 — Group Core + versioned Industry/Commodity Specialist Packs + Company Factory configuration | Documented | Canonical decision; this PR clarifies the target is one Holding with multiple subsidiary Companies/Businesses, not multiple independent Holdings |
| DEC-GROUP-006 — candid professional CEO advice and Owner Override | Merged in PR #1012 | Decision Register and Unified Enterprise Vision |
| DEC-GROUP-007 — broad VP executive/commercial authority with institutional sovereignty limits | Merged in PR #1012 | Canonical authority specification and organization baseline |
| DEC-GROUP-008 — Owner and VP as two-human execution pool; shared task request and atomic claim | Merged in PR #1012 | Canonical human-execution specification and task-contract reconciliation |
| DEC-GROUP-009 — AD-037 collaboration/digital workplace | Documented | Owner-approved canonical specification |
| DEC-GROUP-010 — AD-042 quality management | Merged in PR #1012 | Canonical specification and Decision Register |
| DEC-GROUP-011 — AD-043 sustainability/ESG | Merged in PR #1012 | Recovered canonical specification and Decision Register |
| DEC-GROUP-012 — AD-044 innovation/research/experimentation | Merged in PR #1012 | Recovered canonical specification and Decision Register |
| DEC-GROUP-013 — Funding & Capital Access Intelligence | Merged in PR #1012 | Canonical design, D06 alignment, department traceability and W0 §6.90 |
| DEC-GROUP-014 — online-first, offline-capable, bidirectional synchronization | Merged in PR #1012 | Canonical design, Architecture Baseline, Vision Map and W0 §6.92 |

## 3. Architecture approvals/reviews requiring careful status handling

### AD-037, AD-042, AD-043 and AD-044
These have canonical repository specifications and corresponding Owner approval records (DEC-GROUP-009..012). Their approval is design-level and does not imply implementation or production readiness.

### AD-047 — Travel, Mobility, Business Visits & Field Operations
The Owner explicitly approved AD-047 in the project conversation, and AD-047 is included in the approved AD-001..AD-073 catalogue under DEC-ARCH-001. The known conversation decision includes the boundary that travel/field tasks may be assigned to the Owner, VP or an eligible external provider; if both Owner and VP are eligible, the shared task must be published to both dashboards and claimed atomically, without duplicate execution. Functional traceability includes D06 Finance & Administration, D01 Operations and D05 Legal & Governance. It reuses existing task, workforce, risk, site-safety, expense, records and insurance architectures. The Owner-supplied Architecture Master Register v1.0 contains AD-047's catalogue title and concise scope (travel, mobility, visits and field operations and their arrangements). The remaining gap is recovery of the full canonical detailed AD-047 specification text; this is a source-recovery gap, not an unresolved approval. Do not infer travel budgets, vehicles, staff, sites, providers, insurance or current travel operations.

### AD-048 — Insurance, Claims, Compensation & Risk Financing
AD-048 is a baseline entry in the Owner-approved AD-001..AD-073 catalogue (title and concise scope). A separate proposal/adaptation was reviewed and recommendations were provided, but the available conversation record does not establish Owner ratification of those added design elements. Keep the baseline catalogue entry approved; treat the adaptation as **reviewed / not ratified**. Preserve boundaries among AD-016 risk treatment, AD-048 insurance/claims/risk financing, AD-025 assets/inventory, AD-030 contracts, AD-029 accounting/settlement and AD-038 evidence. Do not infer insured assets, policies, reserves, coverage or claims.

### AD-057 — Product Traceability, Serialization, Provenance & Chain of Custody
AD-057 is a baseline entry in the Owner-approved AD-001..AD-073 catalogue. The Owner-supplied register and Implementation Master Blueprint v1.0 §19 GAP-03 establish that the original detailed specification still requires verbatim source recovery. A later proposal/adapted design recommendation describes AD-057 as a cross-system traceability/event layer, not a replacement for inventory, manufacturing or logistics; that adaptation is separate from the approved baseline. It reuses AD-003, AD-023..AD-028, AD-038, AD-042, AD-055, AD-056 and AD-036. Event time and recorded time, source, schema version, idempotency, evidence, correction/supersession and split/merge genealogy must be distinguished; location, custody and ownership remain separate. Duplicate serials are indicators, not proof of counterfeit. The available record does not establish Owner ratification of the separate adaptation proposal. Keep the baseline catalogue entry approved, the adaptation **reviewed / not ratified**, and the detailed original specification **source-limited** until recovered.

### AD-058 — External Stakeholder Collaboration, Partner Portals & Business Interaction
AD-058 is a baseline entry in the Owner-approved AD-001..AD-073 catalogue. A separate proposal/adapted design recommendation describes AD-058 as the external collaboration boundary, distinct from AD-037 internal workplace; it reuses AD-021 relationship master, AD-067 strategic partnerships, AD-022 customer/sales, AD-007 integrations, AD-038 records, AD-009 workflow and AD-030 contracts. External identity verification does not prove legal signing authority; external content remains untrusted; sharing requires classification and authorization; portal use is not mandatory where secure links, structured email or APIs are more appropriate. X4 is a narrow external action permission, not internal approval authority. The available record does not establish Owner ratification of the separate adaptation proposal. Keep the baseline catalogue entry approved and the adaptation **reviewed / not ratified** until explicitly decided.

### AD-059
The next architecture in the review sequence after AD-058. No approval or recovered canonical specification is asserted here.

## 4. Other approved operating requirements to preserve

- The initial human execution pool is Owner/President and Vice President; both may receive real execution tasks, subject to competence, eligibility and authority.
- Human-required tasks eligible for both are delivered to both dashboards and atomically claimed by one person; the other view must show that the task is taken.
- Human task completion returns evidence to the originating AI workflow for validation and continuation.
- The VP's broad delegated commercial authority does not confer institutional sovereignty or override binding Board decisions.
- The Group must evaluate actual lawful activities and jurisdictions rather than rejecting entire sectors by label; legal, licensing, sanctions and restricted-activity controls remain activity- and jurisdiction-specific.
- Commercial knowledge and reusable source/evidence are shared across Group Companies by default; originating Company/Agent, source, dates, verification and full change history remain visible. Restrictions are narrow, documented exceptions for classified, privileged, personal, contractual-confidential or otherwise protected information.
- Group Core connects fragmented information, resources, capacity, relationships and actual outcomes across Companies to discover cross-company commercial synergies; Agents reuse valid institutional research before starting duplicate searches.
- Internal read, search, comparison, synthesis and recommendation work should not be burdened with routine approvals where already authorized. Action-specific controls remain for external commitments, contracts, payments, regulated/legal actions, production changes and Owner-reserved powers.
- Restrictions and approval gates are assessed for commercial friction and opportunity loss, with narrower alternatives preferred where they protect the same concrete risk.
- Self-evolution is controlled: propose, impact-assess, test, approve where required, deploy only within authority, monitor and rollback; it is not unrestricted autonomous self-modification.
- Finance discovery/analysis must distinguish an operating company's own funding from credit lines/guarantees intended for onward lending.
- Online/offline direction is recorded as DEC-GROUP-014; reconnect never autonomously executes pending external/legal/financial actions.

## 5. Remaining repository reconciliation work

1. Recover the full Owner-supplied AD-047 proposal text and create its complete canonical specification. Approval is already evidenced by DEC-ARCH-001's AD-001..AD-073 catalogue approval and the explicit Owner approval recorded above; do not reopen approval or invent omitted principles/domains/register details.
2. Confirm whether the Owner intends to ratify the adapted AD-048, AD-057 and AD-058 designs. Keep the three baseline catalogue entries within the approved AD-001..AD-073 set; do not treat their separately reviewed adaptation proposals or added design elements as Owner-approved or implementation-authorized until explicit ratification is recorded.
3. Continue the architecture review sequence with AD-059 only after the AD-058 status is correctly recorded.
4. After the current W0–W7 work reaches accepted W7, perform the agreed comprehensive enterprise capability assessment against the full original AI Group vision. Identify genuine gaps only; do not delay current execution or create parallel architectures.

## 6. Implementation and acceptance status

This reconciliation is documentation only. It does not claim that any architecture listed here is implemented, integrated, tested, deployed or operational. PR #1012 merged by squash as `6d192871cc6c911d6f41999301a80769c955cd6e`; PR #1016 removed a duplicate DEC-TIA-DATA-001 row as `b1151f92410422f6e786677e266c1980c23dd381` and passed exact-head Final Enterprise Batch run `47746646933` (983 passed, 0 failures, 0 errors, 0 skipped); PR #1017 corrected W0 section numbering as `3b7517397dea959837217f61c972ef8adddf899a` and its Project Activity Ledger succeeded on retry. These changes are documentation/governance-only and do not imply architecture implementation or phase acceptance. W0 remains ACTIVE / NOT CLOSED; W1 remains OPEN / BLOCKING W2; the three mandatory production gates remain NOT PROVEN.


## 7. Owner-approved commercial knowledge and synergy clarification

The Owner confirmed that AI Group's commercial purpose requires broad reuse of institutional knowledge, not information silos between Companies. This is a clarification and extension of DEC-GROUP-004/005, not a new department, architecture ID or phase.

**Default:** reusable commercial knowledge, discoveries and source/evidence references are available across the Group to authorized Agents according to their task/domain. The Company and Agent that originated each discovery remain credited. Search Agents reuse valid institutional findings before initiating duplicate research.

**Source truth and history:** preserve source/evidence reference, origin, discovery/observation dates, context, verification/freshness and append-only change history (actor, Company, reason, evidence, before/after values). Distinct historical offers/prices/terms/capacities remain distinct; updates do not overwrite prior truth.

**Cross-company synthesis:** Group Core connects supplier and customer relationships, product/demand, offers/prices, assets, fleet/transport, warehouses, capacity, specialist capabilities, costs, commitments and actual outcomes. Example: a commodity transport requirement may be matched with a transport provider already serving another Group Company; compare negotiated rates, fleet suitability, available capacity, service record, current commitments and equivalent total cost against external alternatives. The recommendation is evidence- and feasibility-based; internal sourcing is not automatically preferred.

**Institutional learning:** update future recommendations from actual outcomes such as quote validity, responsiveness, delivery reliability, quality, cost, delays and negotiation results. Preserve context, evidence, sample size and contrary findings; do not overgeneralize from isolated events.

**Confidentiality:** commercial sharing is the default, not blanket confidentiality. Restrict only the specific record/field/source portion justified by documented classification, legal privilege, personal-data duty, contractual confidentiality or other applicable protection. When raw source access is restricted, provide the maximum lawful/useful permitted facts, provenance and redacted/derived evidence. Sharing does not merge Company source records, contracts, budgets, legal obligations or transaction authority.

**Anti-friction requirement:** assess each restriction or approval gate for concrete risk protected, commercial opportunity potentially blocked, narrower alternatives, duplicated research and avoidable operational delay. Permitted internal reading, searching, comparing, synthesizing and recommendations should not be routed through routine approval queues. External communications, binding commitments, contracts, payments, regulated/legal actions, production changes and Owner-reserved decisions retain applicable controls.

Reuse DEC-GROUP-004/005 and AD-003/018/019/025/027/036/038/041/066 with existing knowledge, data, evidence, task, records, workflow and audit capabilities. This is a documented design direction, not proof of implementation, integration or production operation.


## 8. Owner confirmation — automatic Group-wide institutional learning

Institutional learning is Group-wide and automatic by default: when a Company/Agent produces a source-grounded finding or records an actual commercial/operational outcome, the resulting reusable lesson is incorporated into shared Group intelligence without a separate meeting or routine administrative approval. All relevant Companies/Agents may benefit according to their task/domain. Capture the evidence, originating Company/Agent, event and observation dates, context, sample size, confidence, contrary evidence and limitations. Distinguish observed/verified facts from inferences, predictions and recommendations. Update future recommendations from actual quote validity, supplier responsiveness, negotiated outcomes, delivery reliability, quality, costs, delays, claims and customer/operational results. Do not generalize beyond the evidence or convert one transaction into an absolute supplier/provider rating. Automated learning must not silently rewrite source records, Company transactions, contracts or financial/legal obligations; it updates derived institutional knowledge and recommendations with provenance and version history. Corrected or disputed outcomes append new evidence and preserve prior history. Learning and knowledge reuse do not themselves authorize external communications, commitments, payments, legal actions or other reserved execution.

This confirmation extends the previously recorded knowledge-sharing and synergy direction under DEC-GROUP-004/005. It creates no new department, architecture ID or phase and is not evidence of runtime implementation.


## 9. Owner approval — AD-047 and AD-057 canonical specifications

On 2026-12-07, the Owner explicitly approved the concise proposed specifications for AD-047 (Travel, Mobility, Business Visits & Field Operations) and AD-057 (Product Traceability, Serialization, Provenance & Chain of Custody). The approved canonical specifications are stored under `docs/architecture/` and their approval/provenance boundary is recorded in W0 source register §6.120 and Master Execution Plan §17.25.

This approval adopts the newly authored specifications; it does not claim that unavailable historical detailed texts were recovered verbatim. It applies only to AD-047 and AD-057. It does not ratify AD-048 or AD-058 adaptation proposals and does not authorize implementation, spending, external commitments, production activity or phase advancement. W0/W1 and all production-gate boundaries remain unchanged.
