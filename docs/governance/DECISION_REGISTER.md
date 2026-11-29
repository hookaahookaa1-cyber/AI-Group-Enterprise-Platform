# Decision Register

**Purpose:** Track decisions affecting the AI Group platform and its businesses.

## Status Definitions

- **Approved** — explicitly approved by the authorized decision-maker.
- **Proposed** — recommendation awaiting approval.
- **Open** — unresolved; implementation must not assume an answer.
- **Assumption** — temporary working assumption, explicitly identified.
- **Deferred** — intentionally outside the current implementation scope.
- **Superseded** — replaced by a later recorded decision.

## Baseline Decisions

| Decision ID | Decision | Status | Authority / Constraint |
|---|---|---|---|
| DEC-BASE-001 | Build the Holding Foundation before TIA business systems. | Approved | Implementation Master Blueprint |
| DEC-BASE-002 | Design for multiple companies and businesses with isolated data and permissions. | Approved | Architecture and implementation baseline |
| DEC-BASE-003 | TIA is the first business activity; it is not the only possible business. | Approved | Project decisions |
| DEC-BASE-004 | TIA Day-One model is Trade Facilitator & Commercial Intelligence, not Principal Trading. | Approved | Project decisions |
| DEC-BASE-005 | Telegram is an interaction/notification channel, not a system of record. | Approved | Implementation Master Blueprint |
| DEC-BASE-006 | No paid services, subscriptions, or billing commitments without Owner approval. | Approved | Owner authority |
| DEC-BASE-007 | Hosting, database, AI, search and browser providers are not finally selected. | Open | Revalidate at implementation time |
| DEC-BASE-008 | Legal registration status and jurisdiction-specific retention/privacy rules remain deferred/open. | Deferred / Open | Do not infer legal entities or obligations |
| DEC-BASE-009 | No central TIA Business Lead / ninth central employee is created; TIA work is assigned within the approved organization and systems. | Approved | Later explicit Owner decision; overrides Organizational Manual §18.1 wording |
| DEC-BASE-010 | No standalone Contract & Entity Intelligence Agent is created; its required capabilities are embedded in existing systems/workflows. | Approved | Later explicit Owner decision; overrides Appendix A §13.3 proposal |
| DEC-BASE-011 | The 30 meq/kg REQ-0001 quality condition is permanently cancelled and must not reappear. | Approved | Explicit Owner decision and Architecture Master Register §11 |
| DEC-BASE-012 | The approved architecture catalogue remains AD-001 through AD-073; AD-012-A is not an additional architecture. | Approved | Architecture Master Register |
| DEC-BASE-013 | Eight central virtual employees and nine central departments remain the approved baseline; no ninth employee is implied by temporary combined assignments. | Approved | Later explicit Owner decision and approved workforce plan |
| DEC-BASE-014 | The digital group is not assumed to be a legally registered holding company; operating businesses and legal entities are distinct. | Approved | Organizational Manual §§3, 17; project decisions |

| DEC-VIS-001 | AI Group & TIA Vision 1.0 is approved as the strategic vision baseline, including the extensible TIA commercial-intelligence and trade-facilitation direction. | Approved | Owner approval, 27 November 2026; approval does not authorize spending, incorporation, provider selection, new regulated activity or binding commitments |
| DEC-TIA-001 | TIA is not restricted to one product, sector, service or market. Its target business scope is extensible across legitimate trade and commercial-intelligence domains; AI Group centrally governs portfolio strategy, material expansion priorities and shared-resource allocation, while TIA executes its approved operating scope. | Approved | Owner approval, 27 November 2026; activate capabilities in controlled phases; material scope, legal, risk, structural or spending changes remain subject to reserved approvals |
| DEC-ARCH-001 | Preserve the complete approved architecture catalogue AD-001 through AD-073 without deletion, replacement or renumbering. Complete missing detail, cross-architecture dependencies, requirements traceability, implementation mapping and acceptance criteria before declaring enterprise architecture/design closure. AD-012-A remains a reference principle, not an additional architecture. | Approved | Owner instruction, 27 November 2026; no AD-074; architecture completion work must recover source-approved details rather than inventing them |
| DEC-ORG-001 | Employee/principal identity is stable and separate from mutable display/presentation profiles and time-bounded job/role assignments. The AI Group CEO is a unique Group-scope assignment that the Owner may transfer to an existing active employee/agent through an audited succession operation. The outgoing holder retains their identity and history; the successor retains their own identity and voice profile. CEO permissions and CEO-only incoming-call eligibility resolve from the current active CEO assignment, never from a name or client-supplied identifier. | Approved | Owner approval, 28 November 2026; Owner-only appointment/removal; former assignments require explicit disposition; no automatic credential, identity, audit-history or voice transfer; production operation requires Foundation integration and tested atomic assignment lifecycle |

| DEC-VENTURE-001 | The default cross-department venture evaluation policy uses D07 (coordination), D03 (research), D06 (finance), D05 (legal/compliance) and D01 (operations) as mandatory participants. D02 (technology), D08 (marketing/sales), D09 (HR) and D04 (knowledge) are selected conditionally from explicit venture characteristics. Independent risk/audit challenge is required outside the preparation team and does not create a new department. D07 owns portfolio synthesis and D01 supplies operational reporting. | Approved | Explicit Owner approval, 29 November 2026; does not change the approved nine-department/eight-employee baseline, grant permissions, dispatch tasks, approve spending, authorize incorporation or external commitments. Implementation is a planning policy only until separately authorized execution controls are integrated |


| DEC-ORG-003 | AI Group and its operating businesses use a virtual AI-operated model: the Owner is the sole human participant; CEO, department directors, specialists and reviewers are AI agents with stable identities, scoped role assignments and explicit permissions, not independent legal persons or signatories. Routine department task-definition/capability-package approval requires independent review plus joint internal approval by the active AI Group CEO and the relevant Department Director. The Owner is not a routine catalog approver but retains reserved human authority for legal, structural, material financial, external-commitment and production-launch decisions. | Approved | Explicit Owner clarification, 29 November 2026; internal approval does not grant task dispatch, spending, procurement, legal representation, contract signature, incorporation or production launch. Permissions must be explicitly configured in Foundation; no automatic grants. See `docs/governance/VIRTUAL_COMPANY_OPERATING_AND_APPROVAL_MODEL.md` |

## Change Record

Add new decisions with rationale, owner, date, affected requirements/architectures, dependencies, approval evidence, and superseded decision where applicable. Never overwrite decision history.


| DEC-ORG-002 | For AI employees, display name, preferred address, language/dialect, communication persona and synthetic voice are configurable presentation attributes of the same stable agent identity. Such changes do not replace the agent, reset its history, alter its role assignment, capabilities or permissions. Human employees require a separate HR/talent competency profile covering verified qualifications, skills, experience, training, performance, responsibilities, availability and workload. | Approved | Owner clarification, 28 November 2026; presentation changes are distinct from appointing a different agent to a role; human talent records must be proportionate, evidence-based, privacy-controlled and lawful; implementation remains future work |

| DEC-VENTURE-002 | Initial venture idea intake creation is permitted to the Owner, the currently active AI Group CEO, and the D07 Strategy & Business Development role. CEO and D07 access must be granted explicitly by the Owner through Foundation role-permission mappings at Group scope. The Owner retains final decision authority; this creator permission does not imply read/update rights beyond separately granted permissions, evaluation dispatch, task assignment, spending, incorporation or external commitments. | Approved | Explicit Owner approval, 29 November 2026; role identity resolves from active Foundation assignments, never display names; no automatic permission seeding or startup-time grant |


| DEC-GROUP-001 | AI Group shall be developed as a modular, digitally operated enterprise framework that begins with AI agents and virtual assistants and can later accommodate human employees through proportionate human-specific identity, HR, legal, privacy and access-control extensions rather than a rebuild. Its long-term direction is bounded autonomy with continuous research, measurement, learning and controlled implementation. Technology and AI model selection must be value-first: use the least-cost option that meets measured task requirements, and adopt more capable or paid tools only when verified incremental value justifies cost and required approvals. Build for scale but operate proportionately; reuse existing capabilities and avoid duplicate or speculative complexity. | Approved | Explicit Owner confirmation, 29 November 2026. This is strategic direction, not a claim that all capabilities are implemented or production-ready. It does not authorize paid providers, procurement, spending, automatic permissions, legal commitments, incorporation or production launch. See `docs/strategy/AI_GROUP_VALUE_DRIVEN_AUTONOMOUS_OPERATING_VISION.md`. |
