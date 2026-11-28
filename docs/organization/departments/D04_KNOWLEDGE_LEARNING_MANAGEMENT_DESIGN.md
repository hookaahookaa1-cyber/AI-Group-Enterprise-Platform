# D04 Learning, Development & Knowledge Management — Reference Operating System Design

## Controlled knowledge
- Knowledge records are Group/Company/Business scoped and classified Public, Internal, Confidential or Restricted.
- Metadata includes owner, source/evidence references, audience, document object references and retention deadline. Document bytes are stored outside the metadata repository.
- Source evidence and document scan/storage verification are required before review.
- Independent qualified review precedes Owner approval and publication.
- Only Published knowledge is available through the read service; access is checked against classification and audience, with purpose-audited reads.
- Supersession and archive transitions preserve history. Content/source/classification are immutable in place; revisions require a new record.

## Learning content
- Learning modules reference only Published knowledge and define competencies and duration.
- Each module has an independently reviewed assessment tied to an exact evaluation-suite version, rubric, assessor policy, passing score and maximum attempts.
- Owner approval is required to publish the assessment and module.
- Learning paths group published modules and specify target roles and competency proficiency targets; independent review and Owner approval precede publication.

## Human and AI workforce learning
- Assignment requires a published path and an active, authorized learner (human or AI agent).
- The assigned learner starts the path and submits an evaluation run.
- A trusted evaluation adapter verifies the exact suite/version, score and evidence; the service derives pass/fail from the configured threshold.
- Retries are bounded. Exhausting attempts results in Failed, not Verified.
- Completion requires passing all modules and a separate qualified reviewer; the system does not automatically upgrade HR competencies or AI capabilities.

## Deferred integrations
Object storage, malware scanning, OCR, enterprise search/vector indexing, LMS/course providers, evaluation runners, HRIS and workforce capability-evidence adapters remain unconnected. No source content is copied into this metadata database.

## Prepared final-batch acceptance
Knowledge source and scan evidence; classification/audience and exact-scope access; review/Owner publication; supersession/archive history; published knowledge references in modules; assessment suite/version/threshold; learning path approvals; human/AI assignment; bounded retries; failure state; independent completion verification; and purpose-audited reads. Tests are prepared but not run until the single final enterprise batch.
