# D05-W1-EC09-001 — Provider, Model & Usage Accounting

**Decision date:** 2026-12-04  
**Department:** D05 Legal & Governance  
**Authority:** DEC-AUTH-001 delegated departmental decision-surrogate authority; DEC-W1-001 responsibility allocation  
**Status:** APPROVE-WITH-CONDITIONS — bounded policy-class boundary only

## 1. Decision

Approve W1-EC-09 **Provider, Model & Usage Accounting** as a standalone policy event class for the following exact source-backed Foundation AuditEvent action values.

### Provider-attempt reconciliation
- `tia.provider_reconciliation.settle_confirmed_result`
- `tia.provider_reconciliation.release_confirmed_not_executed`
- `tia.provider_reconciliation.owner_approved_usage_overrun`

### Provider usage reservation and settlement
- `tia.provider_usage.reservation_recorded`
- `tia.provider_usage.settled`
- `tia.provider_usage.released_before_invocation`

### Model usage lifecycle
- `tia.model_usage.reservation_created`
- `tia.model_usage.released_before_invocation`
- `tia.model_usage.invocation_counted`
- `tia.model_usage.invocation_outcome_uncertain`

These are bounded action values. This decision does not approve paid usage, provider selection, a provider contract, a financial commitment or a production usage service.

## 2. Explicit exclusions and cross-class boundaries

- Provider-usage-overrun approval artifact creation/approval/revocation and Foundation approval requests/ApprovalRecords remain EC-03. The actual overrun settlement result `tia.provider_reconciliation.owner_approved_usage_overrun` is EC-09. Preserve the approval evidence and resulting settlement event as distinct, correlated records.
- TIA ToolBroker invocation events `tia.tool.invoke` remain EC-08. Provider reconciliation and usage settlement are separate EC-09 events; correlate by task, attempt, idempotency, provider request and reservation identities where available.
- Group Tool PreparedGroupToolAuditEvent and witness intents/receipts remain EC-10. Do not infer that a Foundation usage event is witnessed by Group Tool.
- SecretAccessAuditEvent and credential lifecycle remain EC-12.
- Ordinary TIA commercial request/offer/analysis/risk/report actions remain EC-08.
- The injected `ReconciliationAuditSink` and `TIAProviderUsageOverrunService.audit_sink` calls (including inspect, approval_verified, decision_authorized, transaction_failed_or_ambiguous and partial/mismatched outcomes) are not included as Foundation event actions unless a concrete producer/adapter is identified and its mapping is verified. Do not claim those protocol calls are durably delivered merely because a transactional outbox exists for terminal resolution.
- No blanket `tia.provider_*` or `tia.model_usage.*` action family is approved beyond the exact values enumerated above.

## 3. Source and event distinctions

1. **Provider reconciliation:** `SQLiteTIAReconciliationStore` coordinates the invocation ledger, provider-usage reservation and reconciliation case using one caller-managed SQLite connection. The terminal reconciliation outbox event is inserted in the same transaction as the coordinated usage/invocation/case transition. `ReconciliationOutboxRelay` maps the exact outbox action/outcome to a Foundation AuditEvent, then acknowledges the source row only after append succeeds or exact event identity/content confirms a previous append.
2. **Owner-approved overrun:** the overrun settlement store uses the same reconciliation audit outbox with action `OWNER_APPROVED_USAGE_OVERRUN`, mapped by the relay to `tia.provider_reconciliation.owner_approved_usage_overrun`. The exact Owner approval artifact and Foundation approval evidence remain separate EC-03 records.
3. **Provider usage accounting:** `SQLiteProviderUsageGuard` writes the reservation/settlement/release state and its payload-free provider-usage audit outbox row in the same SQLite transaction. The relay maps only the supported outcomes to the three enumerated `tia.provider_usage.*` actions. It includes metering and provider receipt metadata; this is accounting evidence, not proof of payment authorization or independent provider attestation.
4. **Model usage accounting:** `SQLiteModelUsageGuard` writes the model usage lifecycle event and audit outbox in the same transaction as reservation/lifecycle state. `SQLiteModelUsageAuditOutboxRelay` resolves the source role/worker identity to a Foundation actor, persists that mapping, appends the deterministic Foundation event and acknowledges the source outbox only after append/confirmation.
5. These three source outboxes are distinct evidence objects. Preserve source event IDs, reservation/case identities, actor mapping and delivery state. Do not merge or double-count a local source event and its Foundation relay copy.
6. Foundation append/acknowledgement is a transport boundary. A pending source outbox is not a delivered Foundation event; an append exception may occur after Foundation commit and must be resolved by exact immutable event identity/content, not by blind append or inferred success.
7. The Foundation audit repository may be an in-memory or SQLite reference adapter. Relay success does not establish independent production durability or recovery-record-store acceptance.

## 4. Control objective

Preserve attributable and idempotent evidence of provider-attempt reconciliation, usage reservation, actual settlement, pre-invocation release, model invocation counting and uncertain invocation outcomes. Retain exact Business scope, source event/outbox ID, task/attempt, provider/model/service/tool identifiers, reservation/case identity, actor mapping, correlation/idempotency, bounded provider receipt reference, units/cost/currency and outcome where justified. Preserve the distinction between provider usage and model usage. Minimize commercial/financial metadata and never copy raw provider payloads, secrets or unnecessary content into audit events.

## 5. Source-grounded conditions and blockers

1. **D02 producer and outcome mapping:** enumerate all source event and relay call sites. Confirm exact values and valid transitions. Distinguish provider reconciliation, provider usage and model usage streams; keep unsupported protocol audit calls UNKNOWN / NOT_PROVABLE.
2. **Actor identity:** reconciliation and provider-usage outboxes carry role/actor identifiers; model usage uses an injected role/worker-to-Foundation actor resolver. D02 must prove trusted actor mapping, worker binding, exact scope and resolver behavior for every production path. Do not infer role ID is a human principal.
3. **Transaction/outbox atomicity:** fault-inject source state mutation, outbox insertion, commit failure, process interruption, Foundation append rejection, lost append acknowledgement, source acknowledgement failure, duplicate ID with conflicting content and incomplete Foundation reads. Source mutation and outbox event must commit together; no source ack before exact Foundation append/confirmation.
4. **Reconciliation idempotency:** verify settle/release updates the usage reservation, invocation ledger and reconciliation case exactly once; conflicting evidence digests fail closed; final audit failure after commit remains ambiguous and prohibits blind retry. Keep partial/mismatched state explicit.
5. **Overrun approval linkage:** verify the exact Owner approval artifact binds the reservation, provider, service, task, executor role, contract/tool version, idempotency, payload/receipt digest, actual units/cost, scope and approval ceiling. EC-03 approval does not itself settle usage.
6. **Provider usage metadata:** validate units, cost, currency, provider request/receipt references and reservation linkage against the exact attempt and approved policy. Preserve `RECONCILIATION_REQUIRED` when actual usage exceeds reservation; do not silently settle or release.
7. **Model usage lifecycle:** preserve RESERVED, COUNTED, OUTCOME_UNCERTAIN and RELEASED semantics; event/outbox insertion failure must roll back the source transition. Verify resolver persistence, worker identity binding and deterministic event content on retry.
8. **Failure domains and durability:** determine whether source SQLite stores and Foundation anchor share failure domains, backup/restore and admin boundaries. Current reference adapters and relay tests do not prove independent production durability.
9. **Cross-department review:** D02 technical stream/adapter/fault tests; D01 operational handling of pending/ambiguous settlement and no-blind-retry; D04 records/provenance and financial metadata advice; Architecture/Security actor/trust/failure-domain review; AD-040 independent assurance by independently appointed reviewer.

## 6. Evidence inspected and limitations

Bounded current-main review on 2026-12-04:
- `src/tia/agents/reconciliation.py`: reconciliation actions, outcomes, injected audit sink protocol and coordinated transaction port.
- `src/tia/agents/sqlite_reconciliation.py`: shared-connection invocation/usage/case transaction and terminal audit outbox.
- `src/tia/agents/sqlite_usage_overrun.py` and `src/tia/agents/usage_overrun.py`: Owner-approved usage-overrun resolution and reconciliation outbox event.
- `src/tia/agents/reconciliation_outbox.py`: deterministic Foundation mapping, append-or-confirm and acknowledgement for reconciliation/provider-usage outboxes.
- `src/ai_group_platform/usage.py`: provider usage reservation/settlement/release and transactional audit outbox.
- `src/tia/agents/model_usage_governance.py` and `src/tia/agents/model_usage_audit.py`: model usage state/event/outbox and actor-resolving Foundation relay.
- `tests/test_tia_reconciliation_outbox.py`, `tests/test_tia_reconciliation.py`, `tests/test_platform_usage.py`, `tests/test_tia_model_usage_governance.py`, `tests/test_tia_model_usage_audit.py`, `tests/test_tia_usage_overrun.py`: source/outbox atomicity, retry after append-before-ack, exact-event confirmation, stale/incomplete read rejection, actor resolution and ambiguous terminal behavior.

Limitations:
- The inspected `ReconciliationAuditSink` is a Protocol; tests use a fake sink. A concrete implementation for pre/decision/inspect audit calls was not identified in the bounded search.
- The actor resolver for model usage is injected; tests demonstrate expected behavior but do not identify a production resolver configuration.
- SQLite reference stores and successful relay tests do not establish independent durable audit-anchor, backup/restore or production failure-domain guarantees.
- This is a bounded source review, not a complete repository census, technical acceptance or independent assurance.

## 7. Not approved

No paid provider usage, provider/model selection, subscription, procurement, spending, payment, individual settlement approval, contract, provider credential/key custody, schema/API/event envelope, witness bridge, retention, legal hold/deletion, replay/restore authorization, deployment, production activation or phase acceptance is approved. EC-10 and EC-11, W1/#521 and Phase 6 remain open. D01/D02/D04/Architecture-Security reviews and AD-040 independent assurance remain required.


## 8. Later D05 disposition status reconciliation — 2026-12-05

Any statement in this decision's original dated text that later event classes were still pending D05 disposition describes the status at the time this record was written. It is superseded by the later per-class D05 decision records and the reconciled summary in W1_D05_EVENT_CLASS_DISPOSITION_MATRIX.md. This note does not change this decision's own scope, conditions or non-authorization boundaries, and does not approve technical implementation or production operation.


## 9. Delegated D05 field-policy addendum — 2026-12-12

**Decision:** D05-W1-EC09-002 — ACCEPT-WITH-BOUNDS. The exact EC-09 action allowlist and class boundaries in D05-W1-EC09-001 remain unchanged. For new provider-usage Foundation relay events, the raw provider request ID and receipt reference remain in the source-specific EC-09 outbox/overrun evidence used for exact verification; the general Foundation audit copy carries a deterministic receipt-evidence digest and the source-event/reservation/attempt linkage, not the raw provider tokens. Provider/service/tool identity, task/attempt, payload digest, units/cost/currency, outcome, actor and Business scope remain as justified in the v2 event contract. The digest is not a provider attestation, payment authorization or proof of a business effect.

No new action value, wildcard family, witness eligibility, paid usage, provider selection, spending, settlement approval, retention or export rule is added. See `W1_EC09_PROVIDER_USAGE_AUDIT_MINIMIZATION_DECISION_2026-12-12.md`.


## 10. Relay enforcement clarification — 2026-12-26

The action-class disposition applies to every model-usage relay adapter, including the SQLite reference runtime and the PostgreSQL adapter. A Foundation-only relay may deliver only `reservation_created` and `released_before_invocation` (FOUNDATION_ONLY). `invocation_counted` and `invocation_outcome_uncertain` (WITNESS_REQUIRED) must remain PENDING and outside Foundation-only relay scheduling until an exact EC-10 witness/commit-history path is implemented and accepted. A relay must reject direct attempts for those actions before actor resolution, Foundation append or source ACK. A read-only, payload-free witness-required inventory is permitted; it does not grant release or ACK authority.
