# Decision Register

**Purpose:** Track decisions affecting the AI Group platform and its businesses.

## Status Definitions

- **Approved** — explicitly approved by the authorized decision-maker.
- **Proposed** — recommendation awaiting approval.
- **Open** — unresolved; implementation must not assume an answer.
- **Assumption** — temporary working assumption, explicitly identified.
- **Deferred** — intentionally outside the current implementation scope.
- **Superseded** — replaced by a later recorded decision.

## Baseline Decisions

| Decision ID | Decision | Status | Authority / Constraint |
|---|---|---|---|
| DEC-BASE-001 | Build the Holding Foundation before TIA business systems. | Approved | Implementation Master Blueprint |
| DEC-BASE-002 | Design for multiple companies and businesses with isolated data and permissions. | Approved | Architecture and implementation baseline |
| DEC-BASE-003 | TIA is the first business activity; it is not the only possible business. | Approved | Project decisions |
| DEC-BASE-004 | TIA Day-One model is Trade Facilitator & Commercial Intelligence, not Principal Trading. | Approved | Project decisions |
| DEC-BASE-005 | Telegram is an interaction/notification channel, not a system of record. | Approved | Implementation Master Blueprint |
| DEC-BASE-006 | No paid services, subscriptions, or billing commitments without Owner approval. | Approved | Owner authority |
| DEC-BASE-007 | Hosting, database, AI, search and browser providers are not finally selected. | Open | Revalidate at implementation time |
| DEC-BASE-008 | Legal registration status and jurisdiction-specific retention/privacy rules remain deferred/open. | Deferred / Open | Do not infer legal entities or obligations |

## Change Record

Add new decisions with rationale, owner, date, affected requirements/architectures, dependencies, approval evidence, and superseded decision where applicable. Never overwrite decision history.
