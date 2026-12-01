# Project Continuation Protocol

## Purpose
Allow work to resume safely from any new ChatGPT conversation without relying on conversational memory.

## Mandatory startup sequence
1. Read `docs/implementation/TIA_WORK_RESUME_STATE_2026-12-01.md` first.
2. Read the latest entries in `docs/implementation/AUTOMATED_ACTIVITY_LOG.md`.
3. Fetch the live `main` HEAD; never assume the SHA recorded in a prior checkpoint is still current.
4. Refresh all open PRs and their current head SHA, mergeability, review state and latest required workflow results.
5. Refresh the active blocker issues referenced by the resume state, especially #510, #521 and #455, plus the currently active implementation issue.
6. Inspect the actual source, tests and governing decision/specification before changing code.
7. Continue the first incomplete acceptance item. Do not restart completed work or merge stale/diverged branches wholesale.

## Mandatory closeout after each material engineering action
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
