# RDI-IMP-007 — D03 to D04 Reviewed Research Knowledge Integration Contract

**Date:** 20 December 2026  
**Status:** Design-only contract candidate; not implemented or operationally accepted  
**Authority:** Existing D03/D04 contracts, AD-018/038, DEC-GROUP-003/004, TIA-DEC-2026-12-20-02  
**Scope:** Provider-neutral metadata references only; no content transfer, Knowledge record creation, publication, permissions, persistence, API, runtime or production changes.

## 1. Purpose

Define a safe handoff boundary for reviewed D03 research outputs to D04's existing Knowledge lifecycle. D03 remains the system of record for research sources, projects, evidence, findings and reports. D04 remains the system of record for curated Knowledge metadata, classification, audience, publication, replacement and access. This contract must not create a parallel evidence store, Knowledge store, approval workflow or publication path.

## 2. Source-grounded current service boundaries

### 2.1 D03 ResearchIntelligenceApplicationService

Inspected source: `src/group_operating_systems/research/service.py`, `src/group_operating_systems/research/models.py`.

- `read_report(context, report_id, purpose, correlation_id)` is the governed report read operation. It requires trusted context, `research.read` authorization against the report's exact scope, a non-empty purpose, and an APPROVED report. The read is audited.
- `ResearchReport` carries report ID, project ID, scope, executive summary, finding references, methodology, assumptions, limitations, recommendation, preparer, creation time, status, reviewer identity/time, Owner approval reference and version.
- Report approval follows D03's review and Owner-approval lifecycle. Reports may include only REVIEWED findings from the same project and scope.
- D03's existing paged read APIs for sources, active projects and project evidence are separate surfaces; they do not provide a governed read of every ResearchFinding.
- D03 owns its source/evidence masters and their document references. A consumer must not read D03 repositories directly or copy source payloads into D04.

### 2.2 D04 KnowledgeApplicationService

Inspected source: `src/group_operating_systems/knowledge/service.py`, `src/group_operating_systems/knowledge/models.py`, `src/group_operating_systems/knowledge/lifecycle.py`, `src/group_operating_systems/knowledge/sqlite_repository.py`.

- The constructor requires trusted-context verification, exact-scope authorization, category-owner verification, source/evidence verification, scanned-document verification, qualified reviewer verification, Owner approval verification, classification/audience verification, repository, audit sink and caller-owned transaction context.
- The permission map must contain exactly `knowledge.create`, `knowledge.review`, `knowledge.publish`, `knowledge.supersede`, `knowledge.archive` and `knowledge.read`.
- `create_draft` requires the authenticated employee to equal `record.owner_id`, verifies category ownership, verifies source/evidence references in exact scope, and verifies any document references as scanned/stored.
- `review` rejects the record owner as reviewer and requires a qualified reviewer for category and scope. It revalidates source/evidence references.
- `publish` accepts only REVIEWED records, verifies Owner approval bound to the record ID and exact scope, and verifies classification/audience policy.
- `read` exposes only PUBLISHED records, checks classification/audience access, requires a purpose and records a read audit.
- `KnowledgeRecord` stores metadata and opaque source/evidence/document references; document bytes are outside this repository. Confidential/Restricted records require explicit audience; Restricted also requires a retention deadline.
- Repository revisions keep scope, owner, title, category, summary, source/evidence refs, tags, classification, audience, document refs, retention and creation time immutable. A revised item is a new record; the prior record is superseded through the lifecycle.

## 3. Candidate handoff contract

A future adapter may accept only an approved D03 report reference through the D03 application-service boundary. It must not accept a D03 repository, database connection, raw evidence body or caller-asserted approval flag.

Candidate handoff envelope (design vocabulary, not a new implemented DTO):

| Field | Required meaning |
|---|---|
| D03 report reference | Exact report ID and report version; report must be APPROVED at read time |
| D03 project reference | Exact project ID/version when available through an authorized D03 read surface |
| Foundation scope | Exact Group/Company/Business scope; no widening or inference |
| Read purpose and correlation | Non-empty, caller-supplied purpose and correlation ID passed to D03 |
| Report summary | D03-owned approved executive summary, not an independently re-authored claim |
| Methodology / assumptions / limitations | Preserved as distinct fields; never dropped during transformation |
| Finding references | Opaque references only unless D03 adds a governed read surface for each finding |
| Evidence references | Opaque D03-owned references only; no evidence bytes copied |
| Provenance | D03 report version, approval reference, reviewer metadata and source lineage references as exposed by D03 |
| D04 classification and audience | Must be supplied/verified under D04 policy; never inferred from D03 research scope or source trust tier |
| D04 category owner | Must be an authorized D04 Knowledge category owner |
| Document references | Only D04-accepted scanned/stored object references; D03 document refs are not automatically D04 document refs |

The final typed reference syntax, whether report-only evidence is sufficient, and whether D04's source/evidence verifier can validate D03 references are unresolved. Do not invent string formats or claim that a D03 report reference satisfies D04's verifier.

## 4. Lifecycle and control sequence

1. D03 report must already be APPROVED through its own independent review and Owner approval.
2. Consumer obtains it only through D03 `read_report`, with exact scope, purpose and correlation ID.
3. An integration proposal may prepare a metadata mapping and preserve all provenance/limitations. It does not create or publish a Knowledge record.
4. If a D04 draft is later created, the authenticated actor must be the authorized category owner and D04 must verify every source/evidence reference and scanned document reference.
5. D04 independent review is a separate gate; the preparer/owner cannot review their own record.
6. D04 publication is a separate gate requiring verified Owner approval and classification/audience clearance.
7. Published Knowledge is read only through D04's authorized, audited `read` method.
8. Replacement, supersession, archive and retention follow D04/AD-038 controls; source corrections remain in D03 and are not silently overwritten in D04.

A D03 APPROVED report is eligible input, not automatic D04 REVIEWED or PUBLISHED Knowledge.

## 5. Current blockers and explicit UNKNOWNs

- D03 has no governed per-Finding read method in the inspected service surface. Report references alone do not expose a separately verifiable finding/evidence set to an integration adapter.
- D04's `source_evidence_verifier.verify_sources(...)` contract is injected and returns a boolean; no D03-specific verifier adapter or cross-domain reference-verification contract was established by this source review.
- D03 and D04 have separate document-verification ports. No evidence proves that a D03 document reference is a D04-scanned/stored object reference.
- D04's category-owner, qualified-reviewer, Owner-approval and classification/audience adapters are injected. Their production composition and authority bindings are not established here.
- The current project has one human Owner and no other human reviewers. D04's code requires an independent reviewer distinct from the Knowledge owner. No eligible independent human reviewer has been identified; the assistant must not be represented as one. Therefore a new Knowledge record cannot progress through independent review under the currently evidenced staffing/authority model. Preserve this as a lifecycle blocker; do not bypass it or fabricate an actor.
- No decision has established whether the approved D03 report can be used as the single evidence reference for a D04 Knowledge item, or whether every underlying finding/evidence item must be separately addressable and revalidated.
- Exact audience taxonomy, category mapping, classification inheritance, retention policy and document-reference conversion are not selected by this contract.

## 6. Security and failure behavior required before implementation

Any future adapter must fail closed on: non-APPROVED report; denied, NOT_FOUND, UNKNOWN or incomplete D03 read; scope mismatch; version drift; missing provenance; unresolved evidence reference; D04 verifier rejection; unscanned document; missing category owner; reviewer identity equal to owner; missing Owner approval; classification/audience denial; or audit failure.

No partial page, missing cursor proof, absent field or adapter exception may be translated into a successful/complete Knowledge handoff. Do not automatically retry publication or duplicate a D04 draft after an ambiguous write outcome; durable idempotency/recovery must be designed within the owning W1/DB2-L and D04 boundaries first.

## 7. Non-goals and non-authorization

This design does not:
- add D03 report/finding APIs or change D03 permissions;
- add D04 permissions, classification rules, reviewer identities or approval behavior;
- create a TIA/D03/D04 integration runtime or production composition;
- create Knowledge records, copy document bytes or publish content;
- create new tables, migrations, events, schedulers, queues, adapters or background workers;
- alter retention, legal hold, cross-company access or audience policy;
- authorize external providers, real credentials/data, spending, external communication, production deployment or gate closure.

## 8. Required decisions/evidence before implementation

1. D03 owner confirms the exact report/finding/evidence read surface and completeness/version semantics required by D04.
2. D04 owner confirms whether report-level evidence is sufficient and defines the exact source/evidence verifier contract for D03 references.
3. D04/AD-038 confirms category, classification, audience, retention and document-reference mapping rules.
4. Owner resolves the independent-review staffing/authority gap without treating the preparer or assistant as an independent human reviewer.
5. Architecture/Security review the adapter boundary, exact-scope behavior, audit coupling and ambiguous-write recovery under applicable W1/DB2-L controls.
6. Exact-head tests cover approval denial, reviewer separation, scope/version mismatch, source/evidence revalidation, document scanning, classification/audience denial, audit failure and duplicate/ambiguous writes.

**Disposition:** design candidate only. Safe to retain as a source-grounded implementation contract; not safe to implement or activate the cross-system handoff yet.
