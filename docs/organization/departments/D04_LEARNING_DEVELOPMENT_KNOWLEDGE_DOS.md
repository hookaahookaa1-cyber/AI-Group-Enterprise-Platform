# Department Operating Specification — D04 Learning, Development & Knowledge Management

**Specification status:** Draft for enterprise capability audit  
**Department:** Learning, Development & Knowledge Management  
**Director assignment:** EMP-006 نورهان السيد (temporary dual assignment with HR in the approved workforce plan; technical agent instantiation is not implied)  
**Reports to:** AI Group CEO  
**Source baseline:** Organizational & Leadership Manual §§13.1–13.5, 32–33, 36–38; Blueprint §§3.1–3.2, 6–7, 10–12.

## 1. Mandate and boundary

Build the group's learning and development system and manage institutional knowledge. Convert approved policies, procedures, verified experience, research findings and lessons learned into organized, current, permission-aware knowledge that can be reused by departments and agents.

Learning & Knowledge owns knowledge lifecycle, taxonomy, learning paths, documentation standards and knowledge-transfer processes. It does not own the specialist truth of every domain, approve policies, change system permissions or independently rewrite source material.

## 2. Service catalogue

| ID | Service | Output |
|---|---|---|
| LKM-SVC-001 | Knowledge intake and classification | Metadata record, owner, scope and source/evidence |
| LKM-SVC-002 | Knowledge review and publication | Reviewed, versioned and access-controlled knowledge item |
| LKM-SVC-003 | SOP/playbook management | Approved procedure with version, owner and review date |
| LKM-SVC-004 | Prompt/toolkit lifecycle | Versioned prompt package with tests and approval |
| LKM-SVC-005 | Role-based learning path | Learning plan, modules and completion criteria |
| LKM-SVC-006 | Agent/employee onboarding knowledge | Role-specific onboarding pack and competency checklist |
| LKM-SVC-007 | Lessons learned | Evidence-backed lesson and prevention action |
| LKM-SVC-008 | Knowledge transfer | Handover package and acknowledgement |
| LKM-SVC-009 | Knowledge quality/freshness review | Stale, conflicting or superseded content report |
| LKM-SVC-010 | Learning effectiveness | Assessment and performance-linked learning report |

## 3. Knowledge lifecycle

1. **Capture:** receive a proposed document, SOP, prompt, research report, decision or lesson.
2. **Identify ownership:** assign domain owner, knowledge steward, scope and intended audience.
3. **Classify:** record content type, confidentiality, business scope, jurisdiction/sector, source authority and retention class.
4. **Validate provenance:** distinguish primary source, approved policy, reviewed analysis, draft, personal observation and generated content.
5. **Functional assessment:** the delegated assistant/domain owner checks factual/domain correctness, evidence and quality. A separate independent human reviewer is not required under DEC-AUTH-005; record the actual assessor.
6. **Approve:** policy or operational procedure is approved by the authority designated in governance; Knowledge does not self-approve the policy.
7. **Publish:** assign stable ID/version, effective date, access policy and discoverability metadata.
8. **Maintain:** schedule review, track source freshness, amendments and dependencies.
9. **Supersede/archive:** preserve history and link replacement; never silently overwrite authoritative knowledge.
10. **Learn:** capture feedback, usage, errors and lessons; propose revisions through controlled review.

## 4. Required capability families

### LKM-CAP-01 — Enterprise knowledge architecture
- Taxonomy, metadata, controlled vocabulary and search facets.
- Ownership: Data Owner, Knowledge Steward and Custodian.
- Group/Company/Business scopes and audience permissions.
- Distinction between policy, procedure, source evidence, research, training and draft.
- Canonical links to decisions, tasks, products, companies, contracts and evidence.

### LKM-CAP-02 — Controlled documentation and SOPs
- Templates and authoring standards.
- Versioning, effective dates, review dates and change history.
- Draft/review/approved/published/superseded/archived states.
- Cross-reference and dependency tracking.
- Controlled distribution and acknowledgement.

### LKM-CAP-03 — Knowledge ingestion and retrieval
- Document intake, file validation, malware scanning/quarantine and metadata extraction.
- Source and evidence linkage, duplicate detection and content integrity.
- Retrieval by scope, permission, freshness and source authority.
- Citation/quotation provenance and retrieval-quality evaluation.
- Separate content bytes from metadata and maintain storage/access controls.

### LKM-CAP-04 — Prompt and agent toolkit governance
- Prompt/task template registry and version control.
- Role profile, task contract, allowed tools, input/output schemas and refusal/escalation policy.
- Example library and evaluation cases.
- Regression tests before publishing a new prompt version.
- Rollback to last accepted version.
- Prompt changes cannot grant permissions or silently change model/tool bindings.

### LKM-CAP-05 — Learning and development
- Role-based learning needs analysis.
- Learning paths, modules, exercises and assessments.
- Agent onboarding and human employee learning support.
- Training completion, skill evidence and refresh/recertification where relevant.
- Learning effectiveness measured through task-quality improvement, not completion counts alone.

### LKM-CAP-06 — Knowledge transfer and organizational memory
- Handover when roles, agents or responsibilities change.
- Lessons learned after projects, incidents and commercial outcomes.
- Reusable patterns and known failure modes.
- Capture decision rationale and preserve historical context.
- Prevent single-person or single-agent knowledge silos.

## 5. Content classes and authority

| Content class | Example | Required authority |
|---|---|---|
| Owner-approved decision/policy | Authority rule, approved scope | Owner/authorized governance process |
| Department procedure | Finance close checklist, Marketing content review SOP | Domain director plus required governance approval |
| Verified reference source | Official tax circular, vendor documentation | Source owner/subject specialist validates applicability and date |
| Reviewed research | Market/technology report | Research owner and relevant domain reviewer |
| Training material | How-to guide or exercise | Learning owner plus domain owner |
| Draft/generated content | Proposed prompt or unreviewed summary | Clearly marked draft; not authoritative for execution |
| Lessons learned | Post-incident or post-deal review | Evidence owner and responsible service owner |

Knowledge publication does not itself make a statement legally binding or override a source document.

## 6. Tools and integrations

| Tool category | Purpose | Current baseline |
|---|---|---|
| Knowledge metadata repository | Store owner, scope, source/evidence refs, status and version | Reference implementation exists in Group Operating Systems |
| Document/object storage | Store document bytes, integrity metadata and access controls | Shared object/evidence boundary exists; production storage/retention not selected |
| Search/retrieval | Permission-aware discovery and citations | Requires end-to-end retrieval and access-filter validation |
| SOP/document authoring | Controlled templates, versioning and review | Process and tool selection need specification |
| Prompt registry | Store role/task prompts, schemas and evaluation links | Needs dedicated registry/lifecycle and integration with runtime |
| LMS/assessment | Learning paths, assessments and completion | No production LMS or full learning engine evidenced |
| Collaboration/acknowledgement | Knowledge review, handover and publication notices | Channel/tool not selected; canonical knowledge record remains internal |

## 7. Agent prompt/toolkit

**Role profile:** Knowledge & Learning Architect.

Task-specific modules:
- Knowledge intake/classification.
- Provenance and source validation.
- SOP authoring and change comparison.
- Prompt/toolkit review.
- Learning-path design.
- Assessment creation.
- Lessons-learned extraction.
- Knowledge freshness and conflict review.
- Handover and knowledge-transfer coordination.

Mandatory boundaries:
- Never promote generated text to approved policy without the required domain/governance approval.
- Preserve source links, evidence, effective dates and version history.
- Distinguish draft, reviewed and approved status.
- Respect exact business scope and access permissions.
- Do not place restricted HR, legal, commercial or secret data into general knowledge.
- Do not alter permissions, model selection or tool access through prompt edits.
- Flag conflicting or stale content and route to the authoritative owner.
- Every published procedure/prompt must include an owner, reviewer, version, effective date, test/evaluation evidence and review trigger.

## 8. Repository evidence review — 2026-11-28

Inspected current-main files:
- `src/group_operating_systems/knowledge/models.py`: scoped metadata record with title/category/owner, summary, source/evidence refs, tags, status, version, reviewer and history.
- `src/group_operating_systems/knowledge/lifecycle.py`: draft-to-reviewed transition requires reviewer and evidence; supersede/archive transitions are explicit.
- `src/group_operating_systems/knowledge/sqlite_repository.py`: local/reference SQLite metadata persistence; module states document bytes are not stored here.
- `tests/test_group_knowledge.py`: tests for evidence-required review, supersession/archive, scoped metadata persistence, concurrency and immutable scope/owner.
- `tests/test_group_operating_systems_integration.py`: composes knowledge metadata with tasks, meetings, reports, finance controls and mobile read model; this is domain/persistence composition, not production authorization or content retrieval.

**Strengths:** a scoped, versioned, evidence-linked knowledge metadata lifecycle exists as a reference component.

**Gaps:** no inspected evidence of production document-content ingestion/storage/retrieval, malware scanning/quarantine integration, permission-filtered semantic search, controlled SOP approval workflow, prompt registry/evaluation lifecycle, LMS/learning path engine, assessments, onboarding automation, knowledge freshness scheduler across all domains or learning-effectiveness measurement. No production LMS or knowledge operation is claimed.

## 8.1 Reference implementation increment — classified knowledge and learning management

A D04 reference operating system is being prepared on branch feature/d04-knowledge-learning-management-os:

- **Knowledge classification and lifecycle:** Public/Internal/Confidential/Restricted classification, audience references, scanned document references, retention deadlines, functional assessment and separate Owner approval before publication, supersession and archive history.
- **Document boundary:** knowledge repository stores metadata and object references only; document bytes remain in a separately controlled object-storage adapter. Source/document verification ports must confirm provenance, malware scan and classification.
- **Access governance:** only Published knowledge is available through the read service; exact Group/Company/Business scope, classification/audience authorization and documented read purpose are checked and audited.
- **Learning content:** modules reference Published knowledge records and competency targets; assessments carry exact evaluation-suite/version, rubric, passing threshold and maximum attempts.
- **Learning paths:** published modules are assembled into role/competency-targeted paths; functional assessment and Owner approval precede publication.
- **Human/AI assignment:** paths can be assigned to verified active human employees or AI agents; the assigned learner starts the path; evaluation-run evidence produces results; retries are bounded; completion requires passing all modules and independent verification.
- **Version and evidence discipline:** source/evidence references, reviewer, evaluation run, score and result are preserved; a failed learner is not represented as competent.

**Prepared but not executed:** final-batch tests cover knowledge classification/publication/access, document scan references, learning module/assessment/path gates, Owner approvals, human and AI learner assignment, evaluation retries, failure at max attempts and independent completion verification. No tests are run during the build programme.

**Limits:** no live object-storage provider, malware scanner, enterprise search/vector index, LMS, course provider, evaluation runner or learning analytics integration is connected. The current components are local/reference SQLite workflows; they do not store document bytes or automatically promote workforce competencies.

## 9. Interfaces and handoffs

- Every department: domain ownership and review of its professional knowledge.
- Operations: task/process records, handoff and service catalogue.
- AI Research: reviewed research and experiment lessons.
- Technology: repository, prompt registry, retrieval and document integration.
- Legal/Governance: classification, retention, privacy and policy publication rules.
- HR: human competency, training and development records.
- CEO/Owner: policy approval and high-impact knowledge decisions.

## 10. Quality and evaluation

Measures:
- Knowledge completeness and source traceability.
- Percentage of content with owner/reviewer/version/effective date.
- Freshness and overdue review rate.
- Retrieval precision/recall and permission leakage rate.
- Duplicate/conflicting content rate.
- SOP and prompt regression pass rate.
- Knowledge reuse and reduction in repeated errors.
- Learning assessment improvement and effect on task quality.
- Handover completeness and acknowledgement rate.

Minimum test scenarios:
1. Knowledge item without evidence cannot be marked reviewed where evidence is required.
2. User/agent cannot retrieve out-of-scope restricted content.
3. Superseded content links to replacement and is not silently treated as current.
4. Prompt update cannot alter tool permissions or reserved authority.
5. Prompt regression failure blocks publication.
6. Conflicting authoritative sources are flagged for domain-owner review.
7. Document upload is quarantined until file validation/scanning is complete.
8. Secret-bearing or restricted HR content is excluded from general retrieval.
9. Handover package preserves links to open tasks, decisions and evidence.
10. Learning completion is not counted as demonstrated competence without assessment/evidence.

## 11. Implementation backlog

| ID | Work item | Priority |
|---|---|---|
| LKM-IMP-001 | Map knowledge metadata, content store, evidence and access integration | P0 |
| LKM-IMP-002 | Define enterprise taxonomy, content classes, owners and scope rules | P0 |
| LKM-IMP-003 | Define controlled SOP/document lifecycle and publication approvals | P0 |
| LKM-IMP-004 | Define prompt registry, schemas, versioning and evaluation lifecycle | P1 |
| LKM-IMP-005 | Build permission-aware retrieval and citation-quality tests | P1 |
| LKM-IMP-006 | Define learning paths, assessments and training records | P1 |
| LKM-IMP-007 | Add freshness/review scheduler and supersession notifications | P1 |
| LKM-IMP-008 | Add lessons-learned and role/agent handover workflow | P1 |
| LKM-IMP-009 | Establish knowledge reuse and learning-effectiveness reporting | P2 |

## 12. Completion gate

D04 is complete when taxonomy/ownership/access are approved; knowledge metadata and content bytes have governed lifecycles; retrieval is permission-aware and evidence-backed; SOPs and prompts are versioned/tested/approved; learning paths and assessments have acceptance criteria; handover and lessons-learned workflows are integrated; and operational evidence is accepted by CEO/Owner.

## 13. Open questions

- Which document classes may be indexed for retrieval, and which must remain metadata-only?
- What retention, deletion, legal-hold and correction policies apply by jurisdiction and data class?
- Which prompt changes require department review versus CEO/Owner approval?
- What assessment rubric distinguishes completion of training from demonstrated competence?
- Which LMS or knowledge tooling, if any, should be evaluated after process requirements are fixed?
