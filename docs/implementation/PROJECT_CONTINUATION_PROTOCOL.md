# Project Continuation Protocol

## Purpose
Allow work to resume safely from any new ChatGPT conversation without relying on conversational memory.

## Mandatory startup sequence
1. Read `docs/implementation/MASTER_EXECUTION_PLAN.md` first; it is the canonical execution sequence and current-status summary.
2. Read `docs/implementation/TIA_WORK_RESUME_STATE_2026-12-01.md` as a historical continuation checkpoint, then reconcile any stale statements against live repository evidence.
3. Read the latest entries in `docs/implementation/AUTOMATED_ACTIVITY_LOG.md`.
4. Fetch the live `main` HEAD; never assume the SHA recorded in a prior checkpoint is still current.
5. Refresh all open PRs and their current head SHA, mergeability, review state and latest required workflow results.
6. Refresh active blocker issues, especially #510, #521, #455 and #417, plus other relevant issues.
7. Inspect the actual source, tests, workflows and governing decision/specification before changing code.
8. Continue the first incomplete dependency-safe acceptance item. Do not restart completed work or merge stale/diverged branches wholesale.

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
