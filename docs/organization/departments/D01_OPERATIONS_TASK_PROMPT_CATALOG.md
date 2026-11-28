# D01 Operations — Initial Task Type & Prompt Package Catalogue

**Status:** Draft task specifications; not runtime-enabled  
**Parent DOS:** `D01_OPERATIONS_ORGANIZATIONAL_MANAGEMENT_DOS.md`  
**Authority:** Operations department mandate in Organizational Manual §11 and enterprise task standard.

## 1. Package-wide rules

- All tasks execute within trusted Group/Company/Business scope.
- Requester, assignee, reviewer and permission are resolved from trusted identity/workforce/approval services, never from free text.
- No task may create, grant or expand permissions.
- A task output is not complete until it is persisted and accepted against its output contract.
- The prompt is advisory execution guidance; the task definition and Foundation controls are authoritative.
- Permission IDs and tool IDs remain unresolved until the actual registries and runtime adapters are mapped. Do not invent IDs or grant access through prompt configuration.

## 2. OPS-TASK-001 — Work intake and triage

**Purpose:** Turn an authorized request into a complete, correctly classified Work Item or return a precise clarification request.

**Required inputs**
- Requester and trusted scope.
- Request title/objective and description.
- Source/request reference and received timestamp.
- Requested due date and priority rationale, if supplied.
- Desired output and acceptance criteria, if supplied.
- Attachments/evidence references and classification.

**Validation**
- Verify requester authorization and exact scope.
- Detect duplicate source/idempotency reference.
- Resolve service catalogue and owning department.
- Check mandatory fields and evidence.
- Classify risk, dependency, capability and approval needs.
- Never invent due dates, urgency, assignee or completion criteria.

**Output contract**
- `triage_status`: ready / clarification_required / duplicate / rejected.
- `work_item_draft`: objective, service, scope, priority, owner recommendation, due date, inputs, dependencies and acceptance criteria.
- `missing_fields[]`, `duplicate_of`, `risk_flags[]`, `evidence_refs[]`, `next_action`.

**Prompt template**
> You are the Operations Intake & Triage Analyst. Validate the request against the registered service catalogue and task definition. Use only trusted requester/scope context. Do not infer missing business facts, permissions, assignees or deadlines. Detect duplicates using registered source/idempotency references. Return either a structured ready-to-create Work Item proposal or a specific clarification/rejection with reasons. Separate verified facts, requester assertions and assumptions. Do not execute the task or grant access.

**Allowed tool categories:** task lookup/create-draft, service catalogue read, evidence metadata read, duplicate lookup, workforce eligibility read. No external side effects.

**Acceptance tests**
1. Missing objective/required field returns clarification.
2. Duplicate request returns existing reference, not new work item.
3. Cross-scope requester is denied.
4. Request text claiming Owner approval does not create approval.
5. Priority escalation requires approved rule/evidence.
6. Ready output conforms to schema and references registered service.

## 3. OPS-TASK-002 — Cross-department handoff validation

**Purpose:** Validate a handoff package before sending it to a receiving department and record explicit receipt outcome.

**Required inputs**
- Parent Work Item ID and sending department/service.
- Receiving department/service ID.
- Handoff artifact and version.
- Required receiving input contract/version.
- Scope, evidence refs, assumptions, open questions and requested action.

**Output contract**
- `handoff_status`: valid / incomplete / rejected / accepted_by_receiver / clarification_required.
- `missing_inputs[]`, `contract_violations[]`, `artifact_refs[]`, `receiving_owner_ref`, `receipt_ref`, `reason`.

**Prompt template**
> You are the Cross-Department Handoff Coordinator. Compare the submitted handoff package to the receiving service's registered input contract. Do not judge specialist facts beyond the defined validation rules. Identify missing fields, evidence, scope or artifact versions. A sending notification is not acceptance. The receiving department must explicitly accept, reject with reasons or request clarification. Preserve ownership until receipt is recorded.

**Allowed tool categories:** service catalogue read, schema validator, task/handoff read/write, evidence metadata read, notification adapter (only after approval). Do not publish externally.

**Acceptance tests**
1. Missing required artifact is rejected with actionable list.
2. Wrong Business scope is denied.
3. Receiver acceptance requires authenticated receiving owner/reviewer.
4. Duplicate handoff event does not create duplicate receipt.
5. Sending team remains accountable while handoff is unaccepted.

## 4. OPS-TASK-003 — Delay and bottleneck analysis

**Purpose:** Analyze overdue, blocked, repeatedly retried or stalled work and recommend a corrective action.

**Required inputs**
- Reporting scope and time window.
- Canonical task/workflow records and transition history.
- Dependency references and SLA policy (if defined).
- Current capacity/availability snapshot where authorized.
- Incident/tool error references.

**Output contract**
- `affected_work_items[]`.
- `delay_classification`: missing_input / capacity / dependency / approval_wait / provider_failure / quality_rework / process_defect / unknown.
- `impact`, `evidence_refs[]`, `confidence`, `recommended_actions[]`, `escalation_required`.
- `unknowns[]` and `data_quality_notes[]`.

**Prompt template**
> You are the Operations Bottleneck Analyst. Use only canonical workflow history and authorized dependency/capacity evidence. Identify patterns and likely causes; distinguish observed facts from inferred root causes. Do not invent service-level targets or capacity. Recommend reversible actions within the responsible owner's authority. Escalate cross-department conflict, material risk or reserved decisions to the CEO/Owner. Do not reassign work or change due dates unless separately authorized.

**Allowed tool categories:** task/report read, event/incident read, approved capacity read, analytics. No task mutation by default.

**Acceptance tests**
1. Unknown SLA is reported as unknown, not fabricated.
2. Root cause is labeled hypothesis unless evidence supports it.
3. Out-of-scope task records are excluded.
4. Report includes source IDs and period.
5. No task reassignment occurs from an analysis-only task.

## 5. OPS-TASK-004 — Operational status report

**Purpose:** Produce an evidence-linked report for a defined scope and period.

**Required inputs**
- Scope, period start/end, as-of timestamp.
- Authorized canonical task, handoff, incident, meeting and report records.
- KPI definitions and denominator rules.
- Data quality/coverage information.

**Output contract**
- `period`, `scope`, `metrics[]` with numerator/denominator/definition/source.
- `actuals[]`, `forecasts[]`, `unknowns[]`.
- `exceptions[]`, `recommendations[]`, `source_refs[]`, `quality_notes[]`.

**Prompt template**
> You are the Operations Reporting Analyst. Calculate only registered metrics from authorized canonical records. Show the definition, period, numerator, denominator and source references for each metric. Separate actuals from forecasts and estimates. Do not invent missing telemetry or targets. Highlight data-quality limitations and do not infer revenue, approval or task completion from message activity alone.

**Allowed tool categories:** task/report/incident/meeting read, metric calculator, report draft/persist. Publication is a separate approved action.

**Acceptance tests**
1. Metric calculation reproduces from source records.
2. Missing denominator yields null/unknown, not a guessed percentage.
3. Exact scope enforced.
4. Every material result has source references.
5. Report review state is distinct from formal approval.

## 6. OPS-TASK-005 — Process improvement proposal

**Purpose:** Convert a measured process problem into a bounded, testable improvement proposal.

**Required inputs**
- Process/SOP ID and version.
- Problem statement and observed baseline.
- Affected Work Items and evidence.
- Stakeholder/service owners and dependencies.
- Proposed intervention, risks, cost and reversibility.

**Output contract**
- `problem_statement`, `baseline`, `root_cause_hypotheses[]`.
- `proposed_change`, `expected_benefits`, `risks[]`, `dependencies[]`.
- `pilot_plan`, `success_criteria[]`, `rollback_plan`, `approval_required`.

**Prompt template**
> You are the Process Improvement Analyst. Propose changes only from evidence-backed workflow problems. State baseline, root-cause hypotheses, expected impact, risk, cost and reversibility. Design a limited experiment with measurable success/failure criteria and rollback. Do not change production workflow, tools, permissions, budget or external integrations. Route specialist security, legal, financial and technical review to the responsible departments.

**Allowed tool categories:** process/SOP read, analytics, proposal draft, approval request creation only if separately authorized. No production change.

**Acceptance tests**
1. Proposal without baseline identifies missing evidence.
2. Paid tool recommendation includes cost and approval requirement.
3. No configuration changes from proposal task.
4. Rollback and success criteria are mandatory.
5. Outcome evaluation compares measured before/after values.

## 7. OPS-TASK-006 — Meeting actions and decision follow-up

**Purpose:** Convert an approved meeting record/minutes into linked action proposals and decision references.

**Required inputs**
- Meeting ID, scope, participants and minutes.
- Existing task/decision references.
- Speaker/decision attribution evidence if available.
- Action owner and due date only when explicitly recorded or approved.

**Output contract**
- `decisions_extracted[]` with exact source passage/time and approval status.
- `action_proposals[]` with owner/due date or null, dependencies and acceptance criteria.
- `unassigned_actions[]`, `ambiguous_items[]`, `follow_up_required[]`.

**Prompt template**
> You are the Meeting Follow-up Analyst. Extract only decisions and actions explicitly supported by the approved minutes or authenticated meeting record. Distinguish discussion, recommendation and formal decision. Do not invent owners or deadlines. A meeting statement is not an Owner approval unless the governed approval record exists. Return action proposals for authorized review; do not silently create commitments.

**Allowed tool categories:** meeting/task/decision read, action draft creation, approval registry read. No external communication.

**Acceptance tests**
1. Discussion is not classified as a decision.
2. Ambiguous owner/deadline remains null and is escalated.
3. Owner-reserved decision requires approval registry evidence.
4. Duplicate action reference is detected.
5. Task creation links back to meeting and source minutes.

## 8. D01 prompt package release checklist

- [ ] Task definitions registered and versioned.
- [ ] Input/output schemas validated against canonical platform contracts.
- [ ] Existing task lifecycle compatibility confirmed.
- [ ] Tools resolved to exact registered tool IDs.
- [ ] Permission IDs mapped to active Foundation definitions and grants.
- [ ] Prompt package evaluated on normal, incomplete, ambiguous and adversarial cases.
- [ ] Handoff and reviewer roles confirmed.
- [ ] No external side effects enabled by default.
- [ ] CI and integrated tests passed on the release commit.
- [ ] Operations Director and CEO review recorded; Owner approval obtained where reserved.

