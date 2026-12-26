# W1 D04 bounded EC-09 decision — PostgreSQL model-usage Foundation reason

**Decision:** D04-W1-EC09-003  
**Date:** 2026-12-12  
**Authority:** DEC-AUTH-001/002 and DEC-W1-001 delegated D04 decision-surrogate authority for unstaffed department-agent functions.  
**Scope:** Foundation AuditEvent `reason` representation emitted by `PostgreSQLModelUsageAuditOutboxRelay` (FND-079) only.

## Disposition

**ACCEPT-WITH-BOUNDS — canonical reason representation and existing-field allowlist only.**

For new FND-079 PostgreSQL model-usage Foundation audit events, use deterministic compact JSON with sorted keys and the explicit schema marker `tia.model_usage.audit.v1`. Preserve the exact existing allowlist and source values:

- `provider_id`, `model_id`, `target_id`, `contract_version`
- `task_id`, `reservation_id`, `idempotency_key`
- `actor_role_id`, `worker_id`, `task_attempt_id`
- `lifecycle_status`
- optional `failure_code`, only when present in the source outbox

Absent worker/attempt values remain empty strings to preserve the existing representation's null treatment. The optional failure code is the source's closed code, not exception text.

## Prohibited content

Do not add prompts, model inputs or outputs, generated content, token counts, cost/price, provider payloads, raw exception/traceback text, unrestricted free text, `details_json`, credentials or secrets to the Foundation reason. The source-specific PostgreSQL outbox remains the source record for its existing fields.

## Rationale and bounds

1. Canonical JSON avoids delimiter ambiguity when source identifiers contain semicolons or equals signs and gives stable byte-for-byte serialization for the unchanged allowlist.
2. The schema marker makes the reason representation explicit for future exact comparisons; it does not change the Foundation event ID, action, resource, scope, actor, outcome, correlation or timestamp.
3. No new source field, event class, action value, identifier grammar, numeric/byte limit, truncation, normalization, hash, key, schema migration, retention/export/deletion policy or historical rewrite is selected.
4. This is a data-minimization/representation decision, not a classification decision, confidentiality control, anonymization claim or independent security review.

## Implementation evidence

The PostgreSQL relay now serializes the reason with `json.dumps(ensure_ascii=False, sort_keys=True, separators=(",", ":"))` and rejects event types outside the four exact EC-09 action/outcome pairs before actor resolution or Foundation append. Focused tests assert canonical serialization, the exact allowlist, optional failure-code inclusion, absence of content/payload fields, worker/task-attempt attribution and fail-closed behavior for an unmapped action.

## Explicitly not accepted

This decision does **not** accept D02 source identity/preimage, transaction ownership, typed append acknowledgement, complete exact read-back, restart recovery or PostgreSQL production conformance. It does not accept D01 UNKNOWN/conflict/quarantine/incident/recovery handling or live witness coverage. FND-079 source-level Architecture/Security challenge is recorded separately in ARCHSEC-W1-EC09-003. Under DEC-GROUP-003, an external AD-040 reviewer/report is not an internal delivery prerequisite; Owner-led verification and formal W1 acceptance remain required, while technical witness/recovery failure-domain requirements remain open. Existing `relay_one` append-or-confirm behavior remains bounded implementation evidence only; it is not promoted to a group-wide D02 contract.

W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED. No production activation, provider use, paid usage, external outreach, deployment or phase transition is approved.


## 7. Typed-envelope placement amendment — 2026-12-26

For the FND-079 typed FoundationAuditEnvelopeV1 path for the two D05 FOUNDATION_ONLY outcomes only, preserve the same exact canonical JSON reason projection and D04 field allowlist in the existing envelope provenance_refs as one producer-owned reference prefixed model_usage_reason_json:. The reference contains the deterministic compact JSON with schema tia.model_usage.audit.v1 and only the already-approved fields; it adds no Foundation envelope schema field and no broader disclosure purpose. The exact D02 source-specific contract is D02-W1-EC09-FND079-001 in docs/implementation/D02_D04_W1_EC09_FND079_TYPED_APPEND_DECISION_2026-12-26.md. All prohibitions and the no-new-retention/numeric-bounds limitations in this decision remain unchanged.
