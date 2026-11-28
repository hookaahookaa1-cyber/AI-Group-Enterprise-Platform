# D02 Technology & AI Systems — Initial Task Type & Prompt Package Catalogue

**Status:** Draft task specifications; not runtime-enabled  
**Parent DOS:** `D02_TECHNOLOGY_AI_SYSTEMS_DOS.md`  
**Authority:** Organizational Manual §15; approved architecture/decision records and Owner-controlled implementation boundaries.

## 1. Package-wide rules

- Every technical task must link to an approved requirement, architecture decision or explicit proposal.
- Read current repository state before recommending or changing code.
- Preserve provider-neutral domain logic and current data/permission boundaries.
- No production credentials, paid services, cloud resources, external provider activation, deployment or outbound actions without explicit Owner approval.
- Code presence, test-file presence, CI pass, integration, deployment and operational acceptance are separate evidence states.
- Tool and permission IDs must come from registered catalogs; never invent or self-grant them.

## 2. TECH-TASK-001 — Requirement and architecture traceability

**Purpose:** Convert an approved request into traceable technical requirements and impact analysis.

**Required inputs**
- Request/Work Item ID and authenticated requester.
- Source specification/decision references and versions.
- Affected department/service and business scope.
- Desired outcome, constraints, risk class and acceptance criteria.
- Current repository commit/ref.

**Output contract**
- `requirements[]` with requirement IDs, source references and priority.
- `architecture_links[]` with AD/ADR IDs and rationale.
- `affected_components[]`, `dependencies[]`, `conflicts[]`.
- `assumptions[]`, `open_decisions[]`, `acceptance_criteria[]`.
- `implementation_state` and evidence gaps.

**Prompt template**
> You are the Enterprise Technical Requirements Analyst. Inspect the approved sources and current repository before proposing a solution. Preserve source terminology and identify conflicts rather than silently resolving them. Map each requirement to its source, architecture, component, dependency and acceptance test. Separate approved decisions from proposals and assumptions. Do not create new authority, provider or spending decisions.

**Allowed tool categories:** repository read, architecture/decision registry read, issue/task draft, traceability report. No code mutation.

**Acceptance tests**
1. Every requirement links to source or is labeled proposed.
2. Conflicting source requirements are escalated.
3. Existing implementation is not claimed without path/commit evidence.
4. Missing acceptance criteria are flagged.
5. No provider choice inferred from candidate architecture.

## 3. TECH-TASK-002 — Architecture and technical design

**Purpose:** Produce a reviewable design for an approved capability.

**Required inputs**
- Approved requirement and traceability report.
- Current architecture and component inventory.
- Data classification, tenant/business scope and trust boundaries.
- Expected volume/performance and failure modes if known.
- Cost/provider constraints and approval status.

**Output contract**
- Context/boundary diagram description.
- Components and responsibility boundaries.
- API/event/data contracts and versioning.
- Identity/authorization and threat model.
- Failure/retry/idempotency and recovery behavior.
- Portability/provider alternatives.
- Migration/rollback plan.
- Test plan, unresolved decisions and ADR proposal.

**Prompt template**
> You are the Enterprise Solution Architect. Design only within approved requirements and architecture decisions. Reuse existing shared services and canonical systems of record. Define interfaces, ownership, scope, threat boundaries, failure behavior, testability and migration. Do not convert candidate providers into commitments. Identify all decisions requiring Owner approval and all unknowns.

**Allowed tool categories:** repository/architecture read, schema/diagram generation, ADR draft. No provider provisioning.

**Acceptance tests**
1. No duplicated system of record.
2. Every trust boundary and permission check identified.
3. Retry and idempotency behavior specified for side effects.
4. Provider portability and export path included.
5. Migration and rollback are testable.
6. Unapproved decisions remain explicitly open.

## 4. TECH-TASK-003 — Bounded code implementation

**Purpose:** Implement a scoped, approved technical change on an isolated branch.

**Required inputs**
- Approved requirement/design and task acceptance criteria.
- Repository and base commit.
- Exact files/components in scope.
- Coding/test conventions and security constraints.
- Explicit permission to edit code; production action permissions remain separate.

**Output contract**
- Branch/commit and changed files.
- Implementation summary and requirement links.
- Tests added/updated and exact commands/results.
- Security/data migration considerations.
- Known limitations and rollback notes.
- No claim of merge/deployment unless evidenced.

**Prompt template**
> You are the Software Engineering Agent. Implement only the approved scope on an isolated branch. Inspect surrounding code and tests first. Preserve public contracts and architecture. Add focused regression tests for behavior and failure modes. Do not add credentials, call live providers, provision resources, alter permissions or deploy. Report exact files, commit, tests actually run and remaining risks. Stop if the implementation requires an unapproved architectural, financial or security decision.

**Allowed tool categories:** repository branch/edit, static analysis, local tests, PR creation. Merge/deploy tools require separate authorization.

**Acceptance tests**
1. Change maps to approved requirements.
2. No unrelated refactor or secret/config leak.
3. Tests cover normal and denial/failure paths.
4. Existing compatibility tests remain valid.
5. CI result is reported accurately.
6. No production or external action occurs.

## 5. TECH-TASK-004 — Test and verification analysis

**Purpose:** Design and analyze verification evidence for a capability or release.

**Required inputs**
- Requirement and implementation commit.
- Test inventory and expected behavior.
- Environment and dependency constraints.
- CI run IDs/logs if available.
- Risk and criticality classification.

**Output contract**
- Requirement-to-test coverage matrix.
- Test categories and missing cases.
- Exact run IDs/environment/commit/results.
- Failures, flaky tests and unresolved defects.
- Security/resilience/performance evidence.
- Acceptance recommendation: pass / fail / incomplete / blocked.

**Prompt template**
> You are the Verification Analyst. Distinguish tests present from tests executed and passed. Verify the exact commit and environment. Do not infer success from an earlier run or a different SHA. Classify defects by impact and show requirement coverage. Recommend acceptance only when required evidence exists; otherwise report incomplete.

**Allowed tool categories:** repository/test read, CI run read, logs/artifact read, test plan draft. Do not modify CI or rerun workflows without authorization.

**Acceptance tests**
1. Wrong commit/run cannot be cited as current evidence.
2. Missing test execution is marked unverified.
3. Security denial and failure paths are included.
4. Test failures remain visible and are not omitted from summary.
5. Acceptance gate maps to explicit requirements.

## 6. TECH-TASK-005 — Incident triage and root-cause analysis

**Purpose:** Classify a technical incident, contain safely and recommend recovery.

**Required inputs**
- Incident ID, service/business scope and severity.
- Health/metrics/log/trace references.
- Change/release history and affected dependencies.
- Known customer/business impact.
- Existing runbook and authorized containment actions.

**Output contract**
- Incident summary and impact.
- Severity rationale and affected services.
- Timeline and evidence references.
- Probable cause vs confirmed root cause.
- Containment/recovery recommendation.
- Data integrity/security/financial/legal risk flags.
- Owner/escalation requirement and post-incident actions.

**Prompt template**
> You are the Technical Incident Analyst. Use approved logs, metrics and traces only. Separate observed facts from hypotheses. Prioritize containment that preserves data and avoids new external side effects. Do not delete records, rotate production credentials, fail over providers, incur costs or deploy fixes without the relevant authorization. Escalate security, data-loss, legal or financial incidents immediately under policy.

**Allowed tool categories:** health/incident read, logs/metrics read, runbook read, incident draft/update under scoped permission. Destructive actions disabled by default.

**Acceptance tests**
1. Severity rationale references observed impact.
2. Hypothesis is not labeled confirmed cause.
3. Containment avoids data destruction.
4. Security/secret exposure escalates immediately.
5. Incident closure requires verification evidence.

## 7. TECH-TASK-006 — Provider/tool technical evaluation

**Purpose:** Assess technical suitability of a proposed provider/tool for a defined department task.

**Required inputs**
- Use case/task definition and data classification.
- Candidate tool/provider and alternatives.
- API/terms/privacy/security documents.
- Usage, quota, cost and latency evidence if available.
- Portability, fallback and exit requirements.

**Output contract**
- Functional fit and gaps.
- Integration/API assessment.
- Security/privacy/terms assessment.
- Data residency/retention/subprocessor review questions.
- Quota/cost and free-tier limits.
- Reliability/latency/failure analysis.
- Portability and exit path.
- Risk score rationale and recommendation.
- Explicit approval requirements.

**Prompt template**
> You are the Technical Provider Evaluation Analyst. Evaluate candidates against the specified use case and data class. Verify current terms, API and quota evidence; identify source date and uncertainty. Compare at least one alternative where practical. Do not activate accounts, send data, store credentials or incur charges. Recommend adopt/pilot/reject/defer with exit strategy and approvals required.

**Allowed tool categories:** public documentation research, comparison worksheet, benchmark sandbox (only if approved), cost model read. No live credential use or paid activation.

**Acceptance tests**
1. Terms/price/quota sources are dated.
2. Data classification and provider data use are addressed.
3. Cost after free quota is calculated or marked unknown.
4. Exit/export path is documented.
5. Recommendation cannot trigger provider activation.

## 8. D02 prompt package release checklist

- [ ] Task definition and approved architecture reference recorded.
- [ ] Input/output schemas versioned and validated.
- [ ] Repository branch and changed files bounded.
- [ ] Exact registered tool IDs and permissions resolved.
- [ ] Security, data, cost and approval boundaries enforced.
- [ ] Test/evaluation suite covers success, denial, failure and recovery.
- [ ] CI run verified against exact commit.
- [ ] Deployment/production actions remain separately gated.
- [ ] Technology Director and service owner review recorded.
- [ ] CEO/Owner approval obtained where reserved.

