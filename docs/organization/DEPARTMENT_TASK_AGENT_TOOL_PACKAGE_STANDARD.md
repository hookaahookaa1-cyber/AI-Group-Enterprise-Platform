# Enterprise Department Task, Agent Prompt & Tool Package Standard

**Status:** Draft standard for the Owner-directed Departmental Capability Audit  
**Applies to:** All nine central departments and operating-business capabilities  
**Purpose:** Make every assigned task executable, bounded, measurable, reviewable and reusable.

## 1. Core rule

A department Agent is not given an unrestricted natural-language objective and expected to improvise an entire professional process. Every task type must be defined by a controlled package that binds:

- A department/service owner.
- A task type and version.
- Required inputs and evidence.
- Allowed process/playbook.
- Required competencies/capabilities.
- Allowed tools and permission requirements.
- Structured output contract.
- Quality and acceptance criteria.
- Functional assessment and Owner approval points; no independent human reviewer is a default prerequisite.
- Exception, refusal and escalation behavior.
- Evaluation cases and performance measures.

The prompt explains how the Agent should perform the task. The task contract, runtime identity and Foundation authorization determine what it is actually allowed to do. A prompt must never be treated as a permission grant.

## 2. Standard task envelope

The following is the target logical contract. Field names and serialization must be reconciled with the current runtime/event contracts before implementation; this document does not silently replace existing schemas.

| Field | Requirement | Meaning |
|---|---|---|
| task_id | Required | Stable unique task identifier |
| task_type | Required | Registered department task type |
| task_type_version | Required | Version of the task definition |
| business_scope | Required | Group/Company/Business scope derived from trusted context |
| requester_ref | Required | Authenticated requester identity |
| accountable_owner_ref | Required | One accountable service/department owner |
| assignee_ref | Conditional | Assigned employee/agent |
| objective | Required | Clear business outcome |
| priority | Required | Approved priority class and reason |
| due_at | Conditional | Due timestamp with timezone |
| input_contract_id/version | Required | Structured input schema |
| inputs | Required | Validated task data |
| evidence_refs | Conditional | Source/document/evidence references |
| required_capabilities | Required | Professional capabilities needed |
| required_permissions | Required | Permission identifiers checked by Foundation |
| allowed_tool_refs (exact tool_id@version references) | Required | Composition-registered tool allowlist |
| workflow_id/version | Required | Approved playbook/process version |
| dependencies | Optional | Predecessor tasks/services |
| acceptance_criteria | Required | Observable completion conditions |
| output_contract_id/version | Required | Structured output schema |
| assessor_ref | Optional | Actual functional assessor, when useful; not an independent-human gate |
| approval_policy_ref | Conditional | Approval policy for reserved/side-effect actions |
| idempotency_key | Required for retryable intake | Prevents duplicate business effects |
| correlation_id | Required | End-to-end trace |
| created_at/updated_at | Required | Time-stamped lifecycle |
| status | Required | Controlled task state |
| attempt/lease metadata | Runtime-managed | Bounded retry and worker recovery |

Task input is untrusted data. Client-supplied actor IDs, role names, permission flags, approval results or secret aliases must not override trusted runtime context or composition-time registration.

## 3. Department Task Definition (DTD)

Each registered task type must have a definition containing:

1. Task ID and semantic version.
2. Owning department and service catalogue ID.
3. Purpose and measurable outcome.
4. Trigger and eligible requester.
5. Business scope and data classification.
6. Required input schema and validation rules.
7. Evidence/source requirements and freshness.
8. Required competencies and minimum proficiency.
9. Permitted agent roles and tool IDs.
10. Permission IDs and approval policy.
11. Ordered playbook and decision rules.
12. Output schema and artifact persistence requirements.
13. Acceptance criteria and optional functional assessor role.
14. Failure taxonomy, retry policy and escalation.
15. Cost/quota budget class, if approved.
16. Evaluation dataset/cases and release threshold.
17. Owner, reviewer, version and effective date.
18. Change history and rollback version.

## 4. Agent role package

Every AI Agent role package should bind:

- Stable principal/agent identity.
- Department and active role assignment.
- Role purpose, scope and explicit exclusions.
- Required competency profile.
- Approved model policy (not an arbitrary task override).
- Prompt package ID/version.
- Task types it may accept.
- Tool registry entries it may invoke.
- Permission ceiling and active individual grants.
- Data classification access.
- Output schemas.
- Escalation contacts/roles.
- Voice/persona/display profile as presentation only.
- Evaluation history and operational status.

Changing display name, dialect, persona or voice does not change the underlying identity, role, permissions, model or tool capabilities.

## 5. Prompt package structure

A prompt package should be modular rather than one giant prompt:

- **System role:** professional identity, mandate and exclusions.
- **Task instructions:** one task type and its playbook.
- **Domain knowledge:** versioned references and source hierarchy.
- **Input contract:** expected fields and validation.
- **Tool instructions:** registered tool IDs, safe-use conditions and output handling.
- **Decision policy:** deterministic rules and thresholds where approved.
- **Evidence policy:** citations, source dates, confidence and uncertainty.
- **Output contract:** exact structured response requirements.
- **Quality checklist:** self-check before submission.
- **Escalation policy:** missing inputs, ambiguity, conflict, risk or low confidence.
- **Security policy:** untrusted inputs, data minimization, secret protection and prompt-injection defense.
- **Examples:** positive, negative, borderline and failure examples.

Prompts must be versioned, reviewed, evaluated and released with rollback. Do not patch production prompts ad hoc in chat.

## 6. Standard output contract

Every task output should contain:

- Task ID and task definition version.
- Outcome status: completed / partial / blocked / clarification_required / rejected / failed.
- Structured result matching the output schema.
- Evidence references and source timestamps.
- Facts, estimates, assumptions and unknowns separated.
- Validation checks and results.
- Warnings, risks and policy limitations.
- Actions proposed but not executed.
- Functional assessment and Owner approval state/reference; no fabricated reviewer identity.
- Reproducibility metadata: agent role, prompt version, model/provider version where safe, tool IDs and run ID.
- Next action and accountable recipient.

An Agent must not report completion merely because it generated a plausible answer. Completion requires the declared output to be persisted and satisfy the acceptance criteria.

## 7. Tool package and permission model

Each tool registration must define:
- Stable tool ID and version.
- Purpose and owning service.
- Input/output contract.
- Effect class: read-only, internal write, external side effect.
- Data classifications accepted.
- Exact required Foundation permission/capability.
- Business scope restrictions.
- Secret alias only through composition-time binding.
- Approval requirement bound to action/task/scope/payload where relevant.
- Rate/quota/cost class.
- Timeout, retry, idempotency and failure behavior.
- Audit events and evidence outputs.
- Provider adapter and portability/fallback status.

Tools must be allowlisted at runtime composition. The model cannot invent tool IDs, provider credentials, endpoints, secret paths or permission identifiers.

## 8. Tool and provider selection scorecard

A department must compare candidates against a recorded use case:

| Dimension | Required assessment |
|---|---|
| Functional fit | Which exact task/process does it enable? |
| Quality | Accuracy, reliability and known failure modes |
| Integration | API, webhook, export, authentication and data contracts |
| Security | Encryption, access control, audit, vulnerability posture |
| Privacy | Data use, retention, residency, subprocessors and deletion |
| Legal/terms | License, platform terms, commercial use and automation rules |
| Portability | Export, open formats, replaceable adapter and exit path |
| Cost | Free tier, quotas, billing trigger, overage and cost per task |
| Operations | Availability, support, rate limits, observability and recovery |
| Human workflow | Manual fallback and approval/exception path |
| Evidence | Test results, references and date of evaluation |

A tool is not approved merely because it is free, popular or has an API. Paid activation and production credentialing remain separate Owner approval decisions.

## 9. Evaluation and learning lifecycle

For every important task type, maintain:
- A versioned evaluation dataset with safe/synthetic or authorized data.
- Golden/expected outputs or rubric-based acceptance checks.
- Normal, incomplete, ambiguous, conflicting and adversarial cases.
- Permission-denial and cross-scope cases.
- Tool outage, timeout, duplicate and recovery cases.
- Internal assessment rubric, automated evaluation and disagreement/uncertainty handling; no mandatory independent human reviewer.
- Quality, factuality, evidence discipline, structured output, latency and cost metrics.
- Baseline and regression threshold.
- Evaluation report and release decision.

Learning loop:
1. Capture accepted output and reviewer feedback.
2. Classify defect or improvement opportunity.
3. Identify whether root cause is prompt, tool, model, data, workflow, policy or human input.
4. Propose a versioned change.
5. Test against regression suite and safety cases.
6. Review/approve under the relevant authority.
7. Release with rollback.
8. Measure post-release impact.

No self-learning loop may silently change authority, permissions, tools, model, spend limits or external-action behavior.

## 10. Common task acceptance checklist

- [ ] Requester and business scope trusted and authorized.
- [ ] Task type registered and current.
- [ ] Required inputs complete and valid.
- [ ] Source/evidence requirements met.
- [ ] Assignee eligible by role, capability, status and scope.
- [ ] Tool allowlist and permissions match.
- [ ] Approval policy resolved before side effects.
- [ ] Workflow/playbook version known.
- [ ] Output conforms to schema.
- [ ] Evidence, assumptions and unknowns preserved.
- [ ] Functional assessment and any Owner-reserved approval recorded; no independent reviewer prerequisite.
- [ ] Audit, idempotency and correlation metadata persisted.
- [ ] Cost/quota constraints respected.
- [ ] Next action and accountable owner clear.

## 11. Implementation mapping

The existing Group Task model and TIA Agent Task Envelope must be inspected and reconciled before adding fields. Existing Foundation permission and approval services remain authoritative. The standard is not permission to replace current contracts wholesale.

Initial implementation work:
1. Map current Group task and TIA agent task schemas.
2. Identify shared vs business-specific fields.
3. Define a versioned common envelope with extension points.
4. Define task-definition registry and prompt package registry.
5. Define tool manifest registry and permission binding.
6. Define evaluation case/report registry.
7. Add schema validation and compatibility tests.
8. Integrate with existing workflow, audit, event, knowledge and usage controls.
9. Prove representative cross-department tasks end-to-end before enabling new task types.

## 12. Completion gate

This standard is ready for implementation when the canonical task envelope, department task definitions, role packages, prompt manifests, tool manifests and evaluation report formats have been reconciled with existing code, approved by the responsible owners and tested for authorization, scope isolation, reproducibility and safe failure.


## Competency and capacity requirements

Every task definition must distinguish:
- **Required competencies:** the professional skills needed to perform the work.
- **Minimum proficiency:** the minimum evidence-backed level from 1–5 for each required competency (novice, basic, intermediate, advanced or expert). Level 0 (NOT_ASSESSED) means no evidence and is never a valid task threshold. Approved tasks must define a threshold for every required competency; no implicit default is permitted. The six-point rubric and level definitions are Owner-approved in D09 HR/Talent Management §5 (2026-12-01).
- **Required qualifications:** exact qualification references where the work is regulated or requires a credential.
- **Required experience:** minimum verified months in relevant domains where material.
- **Estimated effort:** positive estimated hours used by capacity planning and reservations. Approved tasks cannot omit this estimate.

Role assignment remains authoritative in Group Foundation. HR talent profiles provide verified competencies, qualifications, experience, capacity and conflict information; they do not create or replace role permissions.
