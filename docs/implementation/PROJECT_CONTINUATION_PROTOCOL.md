# Project Continuation Protocol

## Purpose
Allow work to resume safely from any new ChatGPT conversation without relying on conversational memory.

## Mandatory startup sequence
1. Read `docs/implementation/MASTER_EXECUTION_PLAN.md` first; it is the canonical execution sequence and current-status summary.
2. Read `docs/governance/OWNER_DECISIONS_AND_CONTINUITY_RECORD.md`; its D01–D09 delegation, Owner-reserved boundaries and adaptive provider-bridge principle are settled unless superseded by a later Owner decision.
3. Read `docs/implementation/TIA_WORK_RESUME_STATE_2026-12-01.md` as a historical continuation checkpoint, then reconcile any stale statements against live repository evidence.
4. Read the latest entries in `docs/implementation/AUTOMATED_ACTIVITY_LOG.md`.
5. Fetch the live `main` HEAD; never assume the SHA recorded in a prior checkpoint is still current.
6. Refresh all open PRs and their current head SHA, mergeability, review state and latest required workflow results.
7. Refresh active blocker issues, especially #510, #521, #455 and #417, plus other relevant issues.
8. Inspect the actual source, tests, workflows and governing decision/specification before changing code.
9. Continue the first incomplete dependency-safe acceptance item. Do not restart completed work or merge stale/diverged branches wholesale.

## Mandatory closeout after each material engineering action
- Update `docs/implementation/MASTER_EXECUTION_PLAN.md` in the same closeout increment whenever a work package, dependency, status, evidence link, risk or next action materially changes.
- The Project Activity Ledger is the automatic factual event history; it does not infer semantic work-package status or approve a phase gate.
- Record the exact branch, commit, PR/issue and changed paths.
- Record CI as PASS / FAIL / PENDING / NOT RUN, including run ID, head SHA and exact test counts when available.
- Distinguish code merged to main from code merely committed to a PR branch.
- Update the canonical TIA resume state, Phase Tracker, README continuation pointer and relevant issue/PR when engineering status or next action changes.
- Do not report a merge, passing test, deployment, approval or external action unless the repository evidence confirms it.
- Preserve the free-first, local/reference-only and no-production guardrails.

## Automatic event capture
GitHub Actions appends factual entries to `AUTOMATED_ACTIVITY_LOG.md` for:
- pushes and commit batches;
- pull-request lifecycle events;
- issue lifecycle events;
- issue/PR comments and submitted reviews;
- completed Final Enterprise Batch acceptance workflow runs.

The automation is event-driven and repository-scoped. It can record what GitHub reports, but it cannot infer design intent, approve decisions, certify production readiness, or safely rewrite the semantic next-step plan. Those remain part of the engineering closeout above.

## Authority and safety
- Repository code, history, PRs, issues and workflow results are the implementation evidence.
- The approved project specifications and Owner decision register remain authoritative for scope and decisions.
- No paid service, credential, production database/deployment, outbound outreach or binding commercial action is authorized by this protocol.
- Escalate only decisions that materially change architecture, scope, security, data ownership, cost, legal obligations or production activation.

## Delegated departmental decision execution and continuity

### Standing Owner delegation

The Owner has explicitly delegated the current project assistant to act as an **interim departmental decision surrogate** when an approved workstream is blocked by a decision that belongs within an existing department's mandate. This applies across D01–D09, not only D05, and is intended to keep dependency-safe project execution moving until the corresponding production virtual officers/agents are implemented and authorized.

This is a project-execution delegation, not an appointment as a legal employee, director, statutory officer, counsel, or production agent. It does not create a new department, employee, identity, role assignment, system permission, budget, or external authority.

### Required decision workflow

1. Identify the blocking decision, accountable department, affected work package, source requirements and dependencies.
2. Read the department's approved mandate, the source specifications, relevant architecture, decision register, implementation evidence and applicable law/risk constraints.
3. Decide only within the existing department's delegated remit and the approved project baseline. Prefer the smallest reversible, evidence-supported decision.
4. If another department owns a material dependency, obtain or record its bounded review; do not silently take over that department's authority.
5. Record a stable decision ID, department, date, delegated authority basis, status, options considered where material, decision/rationale, evidence, conditions, affected files/work items, implementation owner, required reviews and reserved approvals.
6. Translate the decision into dependency-ordered tasks and update the Master Execution Plan, relevant decision/matrix records and this continuation checkpoint.
7. Verify exact branch/commit/PR/check evidence. Distinguish decision recorded, documentation proposed, code implemented, tests passed, merged, operationally accepted and production-ready.
8. If evidence is insufficient, the issue crosses department mandates, source requirements conflict, or the decision exceeds delegated authority, record OPEN/DEFERRED/UNKNOWN and escalate the smallest unresolved question to the Owner. Do not manufacture certainty.

### Reserved authority and hard stops

This delegation does not authorize:
- changes to Owner/CEO reserved powers, appointment/removal of the CEO, directors or employees, or changes to the approved organization;
- material architecture or scope changes reserved to the Owner/CEO;
- spending, paid services, procurement, subscriptions, provider selection where it creates a commitment, or financial transactions;
- credentials, key custody, production permissions, privilege widening, external data transfer or security exceptions;
- legal entity formation, legal opinions, regulatory filings, binding contracts, employment commitments or external commercial commitments;
- production deployment, cutover, launch, customer-facing publication or live external outreach;
- retention periods, legal holds or deletion decisions where qualified legal/records review or Owner approval is required.

Where a departmental decision is legally sensitive, financially material, irreversible, high-impact, or requires a qualified professional, the assistant may prepare the analysis and recommendation but must not represent it as a final professional opinion or reserved approval.

### Future virtual officers and replacement path

The long-term target is to implement the approved departmental roles as governed virtual officers/agents that can perform the same bounded decision workflow. The transition is not automatic: each future agent must have an approved stable identity, department assignment, versioned mandate, least-privilege tools, scoped permissions, decision thresholds, evidence/audit trail, evaluation tests, escalation path, monitoring and revocation. Until those controls are implemented and accepted, the current assistant's delegated role remains an interim conversational execution mechanism, not a production agent.

### Session-resume rule

At the start of every new project conversation, read this protocol, DECISION_REGISTER.md, the Master Execution Plan and the latest Activity Ledger; refresh live main, open PRs, workflow checks and blockers. Continue from the first incomplete dependency-safe action. Do not require the Owner to repeat this delegation or the project history unless the recorded authority is revoked, contradicted or insufficient for the specific decision.

## User resume command: "كمل المشروع"

The exact user message **"كمل المشروع"** (including ordinary punctuation or surrounding conversational wording that clearly invokes this command) is the standing resume trigger for this project. When received in any new project conversation:

1. Treat it as an instruction to resume execution, not as a request for a status-only summary or a fresh project kickoff.
2. Load this protocol, the live Master Execution Plan, DECISION_REGISTER.md, the latest Activity Ledger, the current main HEAD, open PRs/checks and active blockers using repository evidence.
3. Restore the current assistant's interim departmental decision-surrogate authority from **DEC-AUTH-001** without asking the Owner to repeat or re-grant it. This includes the existing bounded authority across D01–D09, with the same cross-department review, documentation and escalation requirements.
4. Identify the last verified completed item and the first incomplete dependency-safe task. Continue from that task; do not redo merged work, resurrect stale branches, or treat an old conversation summary as newer than live repository state.
5. Preserve all previously recorded decisions, hard stops and production gates. If live evidence conflicts with a checkpoint, prefer the newest verified repository evidence and reconcile the records before implementation.
6. Give the Owner a concise status only when useful; do not block execution with a request to restate known context. Ask only when a genuinely reserved Owner/CEO decision or an unresolved ambiguity makes safe progress impossible.

### Authority restored by this command

The command restores the **already recorded interim project delegation** in DEC-AUTH-001; it does not grant new powers. The assistant may make and document bounded departmental decisions within D01–D09 mandates, coordinate cross-department reviews, and proceed with reversible, dependency-safe project work. It does not grant platform/GitHub permissions that the connected tools do not already provide, nor does it authorize spending, credentials, privilege changes, legal/contractual commitments, external commercial commitments, production deployment or launch, or other Owner/CEO reserved decisions.


## Multi-agent write coordination and conflict prevention

The repository may be resumed by different agents and conversations. The following coordination rules are mandatory:

1. **Fresh base:** each agent starts from the live `main` SHA and records it in its work note/PR.
2. **Single writer per path:** only one active branch/agent may write a given path at a time. Parallel agents may inspect or review the same path, but only its designated owner edits it.
3. **Narrow branches:** each work package uses a uniquely named branch, small path scope and a PR. Never push unrelated work into another agent's branch.
4. **Pre-push and pre-merge compare:** compare branch against current `main` immediately before PR creation and merge. If `main` advanced, refresh/rebase or recreate the branch and rerun required checks on the exact new head.
5. **No blind conflict resolution:** preserve both histories, inspect semantic meaning, and record the resolution. If a conflict changes an Owner decision, permission, scope, data lifecycle or production boundary, stop and escalate.
6. **Merge discipline:** use the repository's required review/check policy; do not merge stale, diverged, unreviewed or failing changes merely because an earlier head passed.
7. **Shared checkpoint:** after merge, update the canonical plan and continuation records with exact SHA, PR, checks, changed paths and next dependency-safe task.

These controls reduce and expose conflicts; they cannot guarantee zero conflicts when independent agents act concurrently or external repository state changes. The goal is deterministic recovery and no silent overwrite, not an unsupported promise of conflict-free Git history.


## Activity-ledger-induced main movement and branch synchronization

The Project Activity Ledger workflow may append commits to main after pushes, pull-request lifecycle events, comments/reviews or completed acceptance runs. This can make a branch stale or diverged even when the intervening main commits contain only factual activity-log updates.

1. Fetch the live main SHA immediately before branch creation, PR creation, synchronization and merge.
2. Compare the exact branch head with live main; inspect every intervening commit and changed path. Treat activity-log-only movement as non-semantic only after confirming the diff; never assume it from timing or commit title alone.
3. If the branch is behind only by activity-ledger commits, recreate/synchronize the documentation branch on the latest main while preserving its source-baseline references and semantic content. Do not force-push without an expected-old-SHA lease.
4. Re-run all required acceptance checks on the synchronized exact head. A passing run on the prior head does not transfer to the new head. If no run exists, report NOT RUN / PENDING.
5. Do not disable, weaken or bypass the activity-ledger workflow to reduce branch movement. The ledger is an audit mechanism; semantic execution status remains maintained separately in the Master Execution Plan.


## 2026-12-05 — D02 composition census continuation

- Fresh synchronization base: live main SHA 79c6c6f793b4cc95137936003c5091cd88990da8.
- The previous D02 documentation branch was 17 commits behind, but a compare from its merge base showed all intervening main changes were Activity Ledger entries only. A new documentation branch was created from live main; the ledger remains enabled.
- Expanded the 11-port census to distinguish Group Tool witnessed audit, TIA ToolBroker audit, Foundation AuditEvent, Core Platform Runtime and D01 SLA event/outbox/incident composition. These remain separate source boundaries.
- The Final Enterprise Batch PR job is conditionally skipped for Draft PRs. A skipped run is not acceptance evidence; do not change Draft posture or manually dispatch merely to force a green check.
- Next: complete the source/deployment-path inventory where repository evidence permits, preserve bounded-search caveats, then reconcile per-port D05/D01/D04/Architecture-Security requirements. No runtime changes before accepted D02 contract and AD-040.
