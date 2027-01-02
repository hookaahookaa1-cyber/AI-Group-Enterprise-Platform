# TIA Audit Producer Boundary Matrix — 2 January 2027

## Purpose and limits

This is a bounded current-main producer matrix, not a claim that all TIA audit production paths are complete or deployed. It separates policy classification (D05), delivery semantics (D02), unknown/retry handling (D01), data minimization (D04), and runtime composition. A policy disposition does not prove a producer conforms to a durable typed-audit contract.

## Producer matrix

| Producer family | Source path / event identity | Transaction and delivery boundary | Current disposition | Remaining proof |
|---|---|---|---|---|
| TIA application helper | `TIAApplication._audit`; legacy `tia-audit:{uuid4}`; exact action/resource supplied by call site | Legacy `foundation.repository.append_audit`; helper does not expose typed receipt, stable retry identity, exact primary read-back or UNKNOWN reconciliation. Mutation callers may wrap Foundation repository transaction, but that alone does not prove TIA repositories share the physical connection. | Exact D05 policy rows exist for 23 enumerated helper action values across EC-08 decisions; unlisted values remain UNKNOWN. | Per-callsite source mutation/read ordering; exact transaction owner and physical connection; typed append contract; stable source event identity; exact read-back; append failure/lost-ack semantics; D01 UNKNOWN and no-blind-retry behavior; D04 payload minimization. |
| TIA ToolBroker audit sink | `FoundationRegistryToolAuditSink` via `ToolAuditSink`; fresh `tia-audit:{uuid}` per call | Protocol returns no typed receipt; sink uses legacy `append_audit`, collapses scope and has no stable event identity or exact read-back. Tool execution/outbox lifecycle is a separate producer from TIAApplication helper events. | EC-08 policy class must not be confused with producer conformance. Existing cross-domain ToolBroker outbox work is separate and bounded. | Exact actor identity (employee vs ToolBroker role), resource/scope preservation, stable invocation/event identity, append/read-back, failure and UNKNOWN reconciliation, exact producer-to-D05/D02/D04 mapping. |
| TIA Intake payload mapping audit relay | Source-owned immutable mapping revision + TIA outbox; typed Foundation append with exact read-back from separate Foundation connection | TIA mapping and outbox commit on TIA connection; post-commit relay writes Foundation separately. Not cross-store atomic. No hidden scheduler. | Non-production implementation scope only; missing authoritative D05 runtime disposition/reader leaves pending; ambiguous append/read-back stays UNKNOWN/quarantined. | Authoritative catalogue/read authority, permission lifecycle, operational worker identity/scheduler, restart/recovery evidence, production composition and all required governance gates. |
| TIA Research Search usage audit relay | Governed Search runtime and provider-usage reconciliation outbox; Foundation audit sink/read-back | Provider usage settlement and Foundation audit are distinct from TIA business mutation. PostgreSQL composition requires exact shared connection for the inspected composition, but does not prove deployment invocation. | Existing provider usage and cost-basis evidence is not a corporate budget engine nor proof of provider activation. | Deployment caller/connection lifecycle; durable settlement and relay recovery across failure domains; exact source event and read-back evidence; Owner/provider activation gates remain separate. |
| TIA D03 project-link producer | `TIAApplication.link_d03_project_as`; immutable TIA link ID; exact request/project version and Business scope | Bounded same-connection Foundation audit/link transaction in the accepted source path; optional PostgreSQL link repository remains separately configured. | Exact D05 EC-08 policy disposition exists; Owner-only and existing D03 read gate. Does not create D03 evidence or authorize retrieval. | D02 typed acknowledgement/read-back and UNKNOWN behavior, D01 idempotency/fault tests, D04 minimization and production composition evidence. |
| TIA D03 coverage/evidence read producers | Dedicated coverage/evidence read paths and exact read-event contract | Read results must remain suppressed or explicitly incomplete when required audit append is not exactly committed; these are distinct from generic helper reads. | Bounded D02 decision exists for D03 coverage read only; not a global TIA or D03 sink acceptance. | Verify exact operation inventory, source/evidence binding, append receipt/read-back, exclusion semantics and failure behavior per route. |

## Cross-cutting findings

1. **Do not treat shared process or a common PostgreSQL database as transaction proof.** The transaction owner, physical connection and outer commit outcome must be exact and observable.
2. **Do not pass generic UoW identity as Foundation transaction identity.** The generic PostgreSQL UoW reference and Foundation connection/XID-bound reference have different owners and semantics.
3. **Do not bulk-replace `append_audit`.** Each producer has different actor, scope, source mutation, transaction and failure semantics. Migrate only after its exact contract is accepted and tested.
4. **Do not claim D05 policy classification means durable delivery.** D05 action disposition, D02 append semantics, D01 idempotency/UNKNOWN handling, D04 minimization and runtime composition are separate gates.
5. **Do not infer production deployment from factories or tests.** The PostgreSQL TIA factory is caller-managed; source inspection does not identify a verified non-test deployment caller, actual database role, applied migrations or worker lifecycle.
6. **Do not hold a TIA database transaction open across Foundation I/O for cross-store relays.** Keep the source-owned outbox and post-commit relay pattern; reconcile ambiguous outcomes by exact identity/read-back, never blind retry.

## Integrated next work

1. Build a callsite-level register for `TIAApplication._audit` (all call expressions), with exact action, resource, source operation, read/write ordering, transaction scope, injected repositories, actor/scope, D05 row and test coverage.
2. Add fault-injection coverage to the highest-risk mutation and read-after-access callsite groups before changing their audit interface.
3. Separately specify a Foundation-owned, exact-connection/XID transaction participation contract; do not retrofit a generic bridge.
4. Trace actual deployment entrypoint and managed PostgreSQL connection/role configuration from deployment artifacts when available. Until then record these as UNKNOWN.
5. Keep the Intake relay non-production and continue only its bounded authoritative D05 reader/scheduler and recovery work.

## Evidence basis

- `src/tia/application.py`: application facade and legacy helper.
- `src/tia/agents/audit_sink.py` and `src/tia/agents/tool_broker.py`: ToolBroker audit producer boundary.
- `src/tia/agents/postgres_intake_mapping_audit.py`: source-outbox/post-commit Foundation relay.
- `src/tia/postgres_runtime.py`: caller-managed exact-connection PostgreSQL composition.
- `docs/implementation/W1_D05_FND062_TIA_APPLICATION_HELPER_ACTION_DISPOSITION_2026-12-10.md`: exact policy-only helper dispositions and exclusions.
- `docs/implementation/TIA_POSTGRES_AUDIT_TRANSACTION_AND_PRODUCTION_COMPOSITION_RECONCILIATION_2027-01-02.md`: transaction identity and production composition reconciliation.
- PR #2377 merged: documentation-only transaction/production-composition reconciliation.

No runtime, test, schema, migration, API, permission, RLS, role/grant, credential, provider, worker schedule, deployment or production behavior is changed by this matrix.
