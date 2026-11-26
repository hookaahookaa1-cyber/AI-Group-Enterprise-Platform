# Requirements Register

**Status:** Source-derived baseline established; detailed elaboration is phased.  
**Primary traceability:** `docs/requirements/TRACEABILITY_MATRIX.md`  
**Source reconciliation:** `docs/governance/SOURCE_RECONCILIATION_AND_CONFLICT_LOG.md`

## Identifier Rules

- Preserve original source requirement identifiers exactly.
- The reviewed source set contains one explicitly numbered pilot request: **REQ-0001**.
- TR-BASE-001 through TR-BASE-048 are internal repository trace keys, not source requirement IDs.
- Do not invent or silently renumber source requirement IDs.
- REQ-0001's 30 meq/kg condition is permanently cancelled and must not be implemented or reintroduced.

## Priority Levels

Use P0–P4 according to the Implementation Master Blueprint. Priorities are assigned during controlled elaboration, not guessed in this baseline.

## Register Structure

Each detailed requirement record must include: Requirement ID / Trace Key, Name, Business Scope, Owner, Source wording, Rationale, Priority, Source/Decision, Architecture IDs, Implementation Phase, Dependencies, Acceptance Criteria, Test Case IDs, Evidence, Status and Change History.

## Source-Derived Baseline

The traceability matrix contains 48 initial group/platform/TIA controls linked to source sections, architecture IDs, implementation phases and initial acceptance evidence.

## Original Numbered Pilot Request

| Requirement ID | Scope | Source | Status | Notes |
|---|---|---|---|---|
| REQ-0001 | Crude Fish Oil — Food-Grade Raw Material | 01_MASTER_PROJECT_SPEC.md §13; Implementation Master Blueprint §9.6 | Pilot request retained | The 30 meq/kg condition is cancelled. TOTOX numeric limit remains unspecified and requires buyer clarification. Product form/grade, food-grade suitability, accepted countries, volumes, ports, certificates and import evidence must follow the current source and be verified. |

## Elaboration Rules

1. Elaborate group foundation requirements before TIA-specific requirements.
2. Convert each requirement into testable acceptance criteria before implementation of the relevant capability.
3. Keep specification status, implementation status and test evidence separate.
4. Link changes to approved decisions and preserve history.
5. Keep unresolved legal, jurisdictional, provider and service-level decisions in the open-decision register.
