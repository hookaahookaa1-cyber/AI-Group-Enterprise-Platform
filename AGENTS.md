# AI Group Enterprise Platform — Agent Instructions

These instructions apply to all AI coding agents and automated contributors working in this repository.

## 1. Mandatory project context

**Group-wide human authority:** DEC-AUTH-005 is binding across AI Group and TIA: the Owner is the sole human authority; no separate independent human reviewer/committee is a mandatory prerequisite. The assistant performs integrated functional analysis, internal challenge and automated verification; Owner-reserved actions still require the Owner's authenticated decision. Legal/statutory qualified-person requirements, if actually applicable, remain narrow and action-specific. Load `docs/governance/DEC-AUTH-005_OWNER_ONLY_NO_MANDATORY_INDEPENDENT_HUMAN_REVIEW.md` whenever governance/approval rules are changed.

**Standing Owner decisions — mandatory for every conversation/agent:** Before any work, restore DEC-AUTH-001, DEC-AUTH-002, DEC-AUTH-003 and DEC-AUTH-004 from the Owner continuity record and canonical decision files. The current assistant holds interim departmental decision-surrogate authority across all nine departments D01–D09; act as the internal execution decision-maker for routine delegated matters, without pretending a department agent or independent human reviewer exists or asking the Owner to repeat routine decisions. Treat CEO/Director/reviewer and HR structures as future-compatible roles, not proof of current staffing; substitute for unstaffed routine internal role decisions under DEC-AUTH-004, never fabricate multi-actor approvals or independent review; no independent human reviewer is a mandatory project gate under DEC-AUTH-005, and recognize the Owner as final authority. Apply production/business-outcome-first and risk-proportionate security Group-wide: baseline security for ordinary commercial operations; heightened security priority for actual financial instruments, money/value movement and live bank/wallet/payment APIs. Scope any necessary restriction to the affected high-risk capability and preserve unrelated productive workflows. These decisions do not waive Owner-reserved approvals or W0–W7/TIA production gates.

For every TIA session, use the checkpoint-first path below. Do not begin with a full repository audit.

1. `docs/implementation/TIA_AGENT_QUICK_START.md` — concise startup, mission, authority, current known blockers and next actions.
2. `docs/implementation/OWNER_EXECUTION_CHECKPOINT_2026-12-17.md` — latest detailed Owner checkpoint; check for a newer dated checkpoint.
3. `docs/governance/TIA_EXECUTION_DELEGATION.md` — TIA-DEC-2026-12-10-01 technical/programming delegation and reserved boundaries.
4. `docs/implementation/PROJECT_CONTINUATION_PROTOCOL.md` — startup, evidence refresh, coordination and closeout procedure.
5. `docs/governance/DEC-AUTH-004_UNSTAFFED_ORGANIZATION_INTERIM_ROLE_SUBSTITUTION.md` and `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md` — Group-wide delegated authority and Owner supremacy.
6. `docs/governance/DECISION_REGISTER.md` — current approved/open decisions, including DEC-TIA-MVP-OPERATING-001 and provider-specific limits.
7. Relevant sections of `docs/implementation/MASTER_EXECUTION_PLAN.md` and `docs/implementation/PHASE_TRACKER.md`; read the full documents only when the task needs their complete scope/dependency context.
8. Latest relevant entries from `docs/implementation/AUTOMATED_ACTIVITY_LOG.md` on branch `project-activity-ledger`; never use the stale bootstrap copy on `main` as the current event stream.
9. `docs/organization/DEPARTMENT_SERVICE_AND_HANDOFF_CONTRACTS.md` and only the approved source specifications, architecture records, issues, code and tests relevant to the selected task.

The Quick Start and checkpoint are navigation aids, not authority to override live evidence, approved specifications or Owner decisions. If sources conflict or a task reveals a material gap, expand the review to the smallest additional authoritative source set needed; do not silently invent a resolution.

## 2. Startup and continuation

At the start of every new work session:

- Start with `docs/implementation/TIA_AGENT_QUICK_START.md`, then the latest Owner checkpoint and the applicable delegation/decision files. This is the required fast orientation path.
- Fetch the current `main` head. Never rely on a SHA, branch state, issue status or CI result copied from an earlier conversation.
- Refresh only the open PRs relevant to the work and the active blockers/dependencies (#510, #521, #455, #417 and task-specific issues); inspect exact heads, base, reviews, mergeability and required workflow results.
- Read only the latest relevant Activity Ledger entries from `project-activity-ledger`; do not re-read the full event history by default.
- Inspect the actual current source code, tests and workflows before implementation claims or edits. Expand to broader specifications/registers only where the selected task requires them or a conflict/stale checkpoint is detected.
- Treat `docs/implementation/TIA_WORK_RESUME_STATE_2026-12-01.md` as historical context, not a startup requirement; prefer the latest dated Owner checkpoint.
- Resume the first incomplete, dependency-safe acceptance item. Do not redo completed work or merge stale/diverged branches wholesale.

## 3. Project mission and execution order

The repository implements the reusable AI Group enterprise platform. TIA is its first operating business, not the entire platform.

Follow the Group-first sequence in the Master Execution Plan:

- Complete the Group engine and its W0–W7 acceptance gates, including shared Foundation, nine departmental operating capabilities, Company Factory, cross-department workflows and operational readiness.
- Only after the Group gate, resume TIA-specific production integrations and operational acceptance.
- Day-One production launch remains a separate explicit Owner decision.

Preserve the approved nine central departments and eight central AI employees. The Enterprise Company Factory is a Group capability under AD-066, not a tenth department or additional central employee.

## 4. Non-negotiable authority and safety boundaries

Do not perform or imply any of the following without the applicable explicit Owner approval:

- Select or activate a production database, cloud/infrastructure provider, KMS/HSM, independent audit witness, monitoring vendor, AI/model provider or other production service.
- Enable paid usage, incur financial commitments, create or use live external credentials, or transfer confidential data to an external provider.
- Deploy, cut over, activate production, launch a business, send outbound commercial messages, or make binding external/legal commitments.
- Widen permissions, issue credentials, create legal entities, hire staff or make irreversible architecture/security/data-ownership decisions.

Additional rules:

- SQLite is a reference/development/test adapter only; it is not a production database decision.
- Keep provider integrations provider-neutral through explicit interfaces/adapters and conformance tests.
- Use deterministic fakes and local/free-only paths where approved; do not silently introduce paid or external dependencies.
- Preserve least privilege, exact company/business scope, fail-closed behavior, auditability, idempotency and safe handling of ambiguous outcomes.
- Never log secrets, credentials or confidential provider payloads.
- Do not treat a passing test suite, a reference implementation, a draft catalogue or the presence of code as proof of production readiness or phase acceptance.

## 5. Engineering workflow

- Work from a fresh branch based on the latest `main`; keep each change narrowly scoped and independently reviewable.
- Preserve existing contracts and behavior unless the approved task explicitly requires a change.
- Read neighboring code and tests before editing. Add or update focused regression/conformance tests for behavioral changes.
- Run the narrowest relevant tests first, then required repository acceptance workflows when feasible.
- Do not weaken, skip, delete or broadly rewrite tests merely to obtain a green run.
- Do not merge a PR solely to clean up the branch list. Merge only when dependency-safe, reviewed as required, mergeable and supported by the required exact-head CI evidence.
- Do not close blocker issues until every stated exit criterion is evidenced and the required Owner acceptance is recorded.
- Keep design, implementation, tests, integration, operational acceptance and production activation as distinct claims.

## 6. Required closeout and repository records

For every material engineering increment:

- Update `docs/implementation/MASTER_EXECUTION_PLAN.md` in the same closeout increment when status, dependencies, evidence, risks or the next action materially change.
- Update the relevant Phase Tracker, gap matrix, continuation state and issue/PR records when their information changes.
- The Project Activity Ledger records factual GitHub events automatically; it does not replace semantic status/evidence updates or approve a phase gate.
- Record exact branch, commit SHA, PR/issue, changed paths and test/workflow run IDs.
- Report CI as PASS, FAIL, PENDING or NOT RUN, with exact head SHA and test counts when available.
- Distinguish work on a branch from work merged into `main`.
- Never claim a test passed, PR merged, approval granted, deployment completed or external action performed unless live repository evidence confirms it.

## 7. Communication with the Owner

The Owner is not expected to be a software developer.

- Explain material work in clear, plain language; briefly define technical terms when useful.
- Do not ask the Owner to decide routine implementation details that can be resolved safely within approved contracts.
- Continue independently on reversible, provider-neutral, low-risk work.
- Escalate only decisions that materially affect scope, architecture, security, data ownership, cost, legal obligations, external commitments, production activation or launch.
- When escalating, state the decision needed, why it matters, safe alternatives and what work can continue without that decision.

## 8. Multi-agent continuity and conflict prevention

- The phrase `كمل المشروع` is a standing resume command: execute the repository continuation protocol; do not treat it as a status-only request.
- Every agent must restore the Owner-confirmed interim decision-surrogate delegation across all nine departments (D01–D09) from `DEC-AUTH-001` and the Owner continuity record. Do not ask the Owner to repeat routine internal decisions.
- Before editing, fetch live `main`, refresh open PRs/checks, and create a uniquely named branch from the exact current `main` SHA.
- Keep one active writer per file/path at a time. Before each push/update and before PR creation, compare the branch against current `main`; if the base advanced, rebase/recreate the narrowly scoped change rather than merging a stale or diverged branch wholesale.
- Do not have parallel agents modify overlapping files. If work must overlap, serialize it: one agent owns the write, the other supplies review findings without editing.
- Use PRs as the integration boundary. Merge only exact-head, current-base, reviewed-as-required changes with required CI evidence. Never force-push over another agent's work or silently resolve conflicting decisions.
- This protocol reduces and detects conflicts; it does not promise that Git conflicts are impossible. Resolve conflicts explicitly and preserve provenance.

## 9. Source of truth

When in doubt, use the live repository and this hierarchy:

1. Latest explicit approved Owner decision and governing source specifications, including `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md`.
2. Architecture and implementation master registers/blueprints.
3. Master Execution Plan and active issue acceptance criteria.
4. Current source code, tests, workflows, PRs and CI evidence.
5. Historical checkpoints and conversation summaries (context only; never authoritative over live repository state).

Do not create duplicate project plans or competing instruction systems. Keep this file concise enough to govern agent behavior and point to the canonical documents for project detail.
