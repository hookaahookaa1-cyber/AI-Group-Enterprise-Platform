# Source Reconciliation & Conflict Log

**Purpose:** Preserve the historical inception seed documents, their conflicts and later explicit Owner decisions; the current execution successor set is maintained in the repository.  
**Status:** Historical seed review completed; current execution authority has been elaborated into repository governance, architecture, requirements, departmental and implementation records.  
**Rule:** A source statement is not silently rewritten. Later explicit project decisions are recorded as overrides, and unresolved matters remain open.

## 1. Sources Reviewed

| Source | Role in the baseline | Review status |
|---|---|---|
| 01_MASTER_PROJECT_SPEC.md | TIA original functional and technical specification, workflow, pilot request and development/testing rules | Reviewed |
| Appendix_A_TIA_Expanded_Business_Vision-1.md | Expanded TIA commercial scope, network, business models, entities, contracts and future capability | Reviewed |
| AI Group – Organizational & Leadership Manual.md | Group identity, legal boundary, executive authority, nine departments, shared services and workforce governance | Reviewed |
| Architecture_Master_Register.md | Approved architecture catalogue AD-001–AD-073 and architecture boundaries | Reviewed |
| Implementation_Master_Blueprint.md | Governing implementation sequence, requirements method, phase gates, technical principles and open decisions | Reviewed |

## 1A. Supersession and current successor records — Owner clarification, 16 December 2026

The five documents listed in §1 were the inception seed set. The Owner clarified that the maintained repository documents have since elaborated and superseded them for current execution. They remain historical lineage and are not a prerequisite to reattach or restore before W0 can proceed.

Their current responsibilities are carried by:
- TIA requirements and commercial scope: `docs/requirements/TRACEABILITY_MATRIX.md`, TIA capability assessment, WP1–WP5 source-to-code reconciliations, TIA commercial decision packet, D03 research contracts and data-domain ownership register.
- Group governance and organization: `docs/governance/DECISION_REGISTER.md`, `OWNER_DECISIONS_AND_CONTINUITY_RECORD.md`, `ORGANIZATION_AND_AUTHORITY_BASELINE.md`, nine departmental DOS files, departmental capability/service/handoff and cross-department acceptance records.
- Architecture: AD-001–AD-073 Owner-Directed Enterprise Capability Reconciliation, Department-to-Architecture Traceability, Architecture Baseline, individual architecture contracts/decisions and current decision registers.
- Execution and acceptance: AI Group Engine Completion Program, Master Execution Plan, Phase Tracker, Dependency Map, W0 source/evidence register and current W1/W2/DB2-L gate reconciliations.

This is functional succession, not a claim that every seed paragraph has a one-to-one replacement. W0 must identify any requirement not represented in the successor set and resolve it as a traceability gap using preserved history and accepted Owner decisions. Do not treat missing seed-file copies as a blocker or revive superseded requirements by default.

## 2. Governing Interpretation Rules

1. The ChatGPT Project TIA approved decisions and amendments take precedence over older conflicting wording in source documents.
2. The Architecture Master Register remains AD-001 through AD-073. AD-012-A is a readiness/continuous-improvement principle and does not increase the count.
3. The Implementation Master Blueprint supplies the original implementation baseline and historical phase crosswalk; later explicit Owner decision DEC-EXEC-001 and Issue #510 control the current W0–W7 execution sequence and TIA-after-W7 gate.
4. The organizational manual is a consolidated draft for Owner review in its document status; specific organizational decisions separately approved by the Owner remain controlling.
5. An approved design, document, or repository commit is not evidence that a software component has been implemented, tested, deployed, or accepted.

## 3. Explicit Conflict / Override Register

| Conflict ID | Earlier source wording | Later approved project decision | Implementation treatment |
|---|---|---|---|
| SRC-CON-001 | Organizational Manual §18.1 defines a TIA Business Lead / Trade Operations Manager. | No central TIA Business Lead and no ninth central employee. TIA functions are delivered through approved systems and assignments within the existing organization. | Do not create the extra central position or employee. Keep the nine central departments and eight-person workforce plan. |
| SRC-CON-002 | Appendix A §13.3 proposes a standalone Contract & Entity Intelligence Agent. | No independent Agent by that name. Contract/entity intelligence is implemented within existing approved systems and workflows. | Preserve required contract/entity capabilities where applicable; do not instantiate a separate named Agent. |
| SRC-CON-003 | Appendix A §11.2 discusses Principal Trading as a possible model. | TIA Day-One is Trade Facilitator & Commercial Intelligence, not Principal Trading. | No principal buying/reselling in Day-One scope. Preserve future extensibility only. |
| SRC-CON-004 | Master Spec REQ-0001 contains the original pilot quality specification; historical project drafts included a 30 meq/kg condition. | The 30 meq/kg condition is cancelled permanently and must not be reinstated. | Do not include it in schemas, validation rules, supplier scoring, RFQs or tests. Other REQ-0001 requirements remain subject to buyer clarification where incomplete. |
| SRC-CON-005 | Master Spec and Appendix A describe TIA-specific implementation as the primary project framing. | The wider platform is a multi-business digital group; TIA is the first operating business, not the only one. | Build Group Foundation and shared services before TIA systems. |
| SRC-CON-006 | Organizational Manual describes a virtual group and holding model. | The group is not currently assumed to be a legally registered holding company; operating business and legal entity are separate concepts. | Registry must not fabricate legal status or imply incorporation, ownership, licensing or signing authority. |
| SRC-CON-012 | Executive role descriptions can be interpreted as requiring agreement with or deference to the Owner on every recommendation. | DEC-GROUP-006 requires candid, evidence-based, non-sycophantic professional evaluation while preserving Owner decision sovereignty and a documented Owner Override. | CEO/departments must state independent recommendations, evidence, uncertainty and consequences; an Owner override is recorded but does not waive law, reserved approvals or protected controls. |
| SRC-CON-007 | Organizational Manual §§6.4–6.5 reserve legal-entity formation to Owner and describe CEO authority. | DEC-GROUP-007 later delegates the VP broad executive/commercial authority, including lawful legal-entity formation, only within binding Board decisions, Board-approved strategy/budget and applicable law; institutional sovereignty and action-specific legal/statutory controls remain reserved. | Update VP authority and Company Factory routing only within the explicit delegation; distinguish role authority from technical permission and jurisdiction-specific statutory signatory requirements. |
| SRC-CON-008 | The source set defines the Owner/Chairman as ultimate authority and lists eight planned AI employees, but does not define the VP as a second human execution resource or a shared human-job inbox. | DEC-GROUP-008 defines Owner/President and VP as the initial two-human execution pool; both may execute legitimate business-benefiting human tasks, with restricted tasks routed only to eligible principals. | Preserve the eight AI employees and nine departments; model two separate human principals and shared human task assignment without adding an employee/department or conflating task execution with transaction approval. |
| SRC-CON-009 | Blueprint Phase 0–8 and TIA Master Spec Phase 0–7 describe historical build sequences; the Organizational Manual and Appendix A are draft source documents. | DEC-EXEC-001 / Issue #510 establish current W0–W7 Group-engine order, with TIA production integration after accepted W7 and Day-One launch as a separate Owner decision. | Retain historical phase records as crosswalk only. W0–W7 is the sole current gate sequence; reference-delivery acceptance does not imply W1/W2/W7 or production acceptance. |
| SRC-CON-010 | Appendix A §13.3 proposes a standalone Contract & Entity Intelligence Agent; the Architecture Master Register §5 explicitly rejects an independent Agent by that name. | The Architecture Master Register's existing architecture boundary controls; later project decisions distribute contract/entity functions across current systems. | Reuse AD-018/030/036 and existing TIA/Company records; preserve the capability without creating a duplicate agent or source-of-record. |
| SRC-CON-011 | Appendix A §11.2–11.3 describes Principal Trading and a Strategic Trading Hub as future possibilities. | TIA's current approved Day-One role remains Trade Facilitator & Commercial Intelligence; principal trading/warehouse operations require separate legal, financial, operational and Owner decisions. | Keep architecture extensible but do not infer Group stock, warehouse, financing, principal trading or legal entity activation. |

## 4. Source-Derived Scope Baseline

### 4.1 Group and governance
- Owner / Chairman is the ultimate authority; AI Group CEO leads execution within delegated authority.
- Nine central departments are distinct, even where temporary multi-assignment is used.
- Shared services support multiple operating businesses.
- Operating Business is distinct from Subsidiary Company and Legal Entity.
- Virtual workforce roles, assignments, permissions, lifecycle and performance must be governed; a visual avatar is not proof of a working agent.
- Meetings, decisions, reports, performance, knowledge and continuous improvement are organizational capabilities in the target platform.

### 4.2 Holding Foundation and shared platform
- Group / Company / Business registry.
- Organizational structure, authority and assignment records.
- Identity, access, least privilege, separation of duties and business-scope isolation.
- Decision, policy, approval and audit baseline.
- Data ownership, classification, System of Record, quality, provenance and lifecycle.
- API, event and messaging integration with idempotency, retry, acknowledgement, dead-letter handling, replay and audit.
- Provider/model neutrality, externalized secrets/configuration, quota and cost controls.
- Monitoring, incident management, backup, restore, recovery and safe degraded operation.
- Mobile-first owner operations; Telegram is an interaction and notification adapter, not the System of Record.

### 4.3 TIA business capabilities
- Buyer-first and evidence-first commercial intelligence.
- Manual requests and automatically discovered opportunities.
- Request lifecycle and orchestration.
- Discovery of buyers, suppliers, producers and service providers.
- Website intelligence, company/entity verification and source evidence.
- Geographic intelligence, service coverage and market-gap analysis.
- Commercial network and capability records.
- Transaction type, relationship type, TIA role and contractual rights recorded separately.
- RFQ preparation, human approval, controlled dispatch, response intake and offer normalization.
- Cost, landed-cost, margin, risk and commercial feasibility analysis.
- Performance measurement, failure analysis, learning and controlled improvement.
- Multi-entity commercial network and contract lifecycle capabilities, with human/legal review and explicit approval for binding actions.

### 4.4 TIA pilot
- REQ-0001 remains the first pilot request as specified in the Master Spec.
- Product: Crude Fish Oil, food-grade raw material.
- Buyer clarification remains necessary for unspecified TOTOX limit and any missing/ambiguous buyer requirements.
- Country is not an automatic rejection criterion; supplier capability, product suitability, evidence and regulatory fit must be assessed.
- Crude, refined, concentrated and feed-grade products must not be treated as interchangeable.
- No 30 meq/kg condition may be reintroduced.

## 5. Technical / Documentation Gaps

| Gap ID | Gap | Classification | Impact on Phase 1 |
|---|---|---|---|
| GAP-01 | Full original detail for AD-037 is not present in the current source package. | Major documentation | No known blocker to the initial registry/authority baseline; do not invent detail. |
| GAP-02 | AD-043 detailed specification is not present in the supplied source summary (only its approved Enterprise-wide environmental sustainability framework scope and AD-015/AD-049 relationships are known); AD-044's exact title and full specification are referenced as residing in original project conversations but are not reproduced in the available source. | Major documentation / source recovery | Do not infer scope, ownership, implementation or acceptance. Recover exact approved source text before detailed architecture assessment; preserve both approved IDs. |
| GAP-03 | Original detailed text for AD-057 requires verbatim transfer from its approved source. | Major documentation | No known blocker to the initial registry/authority baseline; do not invent detail. |
| GAP-04 | Final hosting, database, queue, storage, AI, search and browser providers are open. | Open implementation decision | Does not block provider-neutral domain model and registry design. |
| GAP-05 | Final SLO/RTO/RPO values require BIA and measured tests. | Open implementation decision | Does not block registry design; required before operational acceptance. |
| GAP-06 | Detailed data schemas will be elaborated and versioned as use cases are built. | Controlled elaboration | Initial registry can begin with stable identifiers and explicit scope boundaries. |
| GAP-07 | Legal jurisdiction, entity registration and related legal obligations are not selected. | Deferred / legal decision | Do not create legal status assumptions or jurisdiction-specific rules. |
| GAP-08 | Retention and privacy requirements vary by data and jurisdiction and require legal review. | Open by jurisdiction | Do not hard-code retention periods before the applicable scope is known. |

## 6. Phase 0 Gate Assessment

### Satisfied by current evidence
- Governing Blueprint and Architecture Register are identified.
- Multi-company / multi-business scope and TIA Day-One boundary are recorded.
- Owner authority, reserved decisions and the approved central organization are recorded.
- Source conflicts with explicit later project decisions are logged.
- Environment boundaries and provider-neutral implementation principles are recorded.
- Initial requirement-to-architecture traceability exists.

### Remaining before formal Phase 0 acceptance
- Owner review/acceptance of this reconciliation and the Phase 0 gate.
- Continue detailed requirement elaboration and acceptance-case design during the relevant implementation phases.
- Carry GAP-01 through GAP-08 in the controlled gap/open-decision registers; do not misclassify non-blocking documentation gaps as a reason to invent specifications.

**Gate recommendation:** Phase 0 is ready for Owner review for the purpose of beginning the Phase 1 Holding Foundation. Phase 0 is not marked formally accepted until the Owner explicitly accepts it.
