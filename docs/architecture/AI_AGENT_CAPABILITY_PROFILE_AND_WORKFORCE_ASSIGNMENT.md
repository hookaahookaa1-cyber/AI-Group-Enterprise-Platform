# AI-Agent Capability Profiles and Workforce Assignment

**Status:** Reference workforce capability subsystem; no live agent runtime integration  
**Implementation:** `src/group_operating_systems/workforce/`

## Separation from presentation persona

An AI employee has one stable Foundation identity and a separate capability profile. Display name, preferred address, communication style, language/dialect presentation and synthetic voice remain presentation attributes of that same agent identity. They are not stored in this capability profile and cannot change technical capability, model authorization, role assignment or permissions.

## Capability profile

The profile is keyed by the stable Foundation employee ID and principal reference at Group scope. It contains:
- Evaluated capability evidence with evaluation-suite/run references and expiry.
- Exact-version tool evidence (`tool_id@version`) with evaluation-suite/run references and expiry.
- Competency evidence with proficiency levels, evaluation runs and expiry.
- Supported locales.
- Maximum concurrent task count.
- A provider-neutral model-profile reference where configured.

No credentials, secrets, voice keys, display names or persona data are stored here. Foundation remains authoritative for employee/principal identity and active role assignments. Tool Broker remains authoritative for per-call permission checks.

## Assignment matching

Before an AI agent can be assigned:
1. The requested principal is resolved to its stable Foundation employee ID.
2. The approved task package defines the maximum allowed role set; the workforce resolver may narrow it for the principal kind but cannot widen it. Foundation confirms an active role assignment in the exact Group/Company/Business task scope for one of those allowed roles.
3. The dedicated agent-capability matching permission is checked at Group scope.
4. The profile principal binding and active status are verified.
5. Required task capabilities, exact tool versions and minimum competency proficiency must have current verified evaluation evidence.
6. The agent must have a free concurrent task slot.

The resolver returns only the employee ID. It does not expose the capability profile to the task prompt.

## Workload slots

Task slots are reserved atomically in the same database transaction as the task assignment and audit event. Reservations are idempotent per task and released on task completion/cancellation. Active slots prevent an agent profile from being suspended/retired or its concurrency limit being reduced below current workload.

## Mixed workforce routing

`CompositeWorkforceAssigneeVerifier` routes using the trusted principal kind resolved by Foundation:
- Human principal → Human Talent Profile and competency/capacity registry.
- AI-agent principal → AI-Agent Capability Profile and concurrent-task registry.

There is no fallback between the two profile types. Both repositories must share the task transaction connection so assignment and reservation cannot diverge.

## Current limitations

- No production agent evaluation runner, profile population, identity directory adapter, active role verifier or Foundation match permission is configured.
- The model-profile reference is metadata only; no model/provider is selected or activated.
- Locale requirements are recorded but not yet part of task-definition matching.
- This resolver does not execute prompts or tools; Tool Broker and the agent runtime remain separate.
- No deployment, live agent assignment or production task execution is enabled.


## Owner-approved shared proficiency rubric

The shared competency scale is Owner-approved as of 2026-12-01. Levels 1–5 map to NOVICE, BASIC, INTERMEDIATE, ADVANCED and EXPERT using the definitions in D09 HR/Talent Management §5. Level 0 (NOT_ASSESSED) means no evidence and is not a proficiency claim or valid minimum task threshold. Agent competency levels must be supported by technical evaluation suite/run evidence; human assessor evidence and AI-agent evaluation evidence are not interchangeable.