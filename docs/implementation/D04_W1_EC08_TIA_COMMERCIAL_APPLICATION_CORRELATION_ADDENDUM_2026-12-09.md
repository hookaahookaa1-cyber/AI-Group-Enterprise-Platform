# D04 W1 — EC-08 TIA Commercial Application Provenance Proposal: Correlation Addendum

**Document ID:** D04-W1-EC08-APP-CORRELATION-ADDENDUM-001  
**Date:** 2026-12-09  
**Status:** SOURCE RECONCILIATION ADDENDUM — PROPOSAL NOT ACCEPTED  
**Current-main baseline:** `024aca9c3ff8f074611180c196b1392320c69826`  
**Supersedes narrowly:** the correlation-specific wording in §3 (`correlation_id` row) and §8 (test 10) of `D04_W1_EC08_TIA_COMMERCIAL_APPLICATION_AUDIT_PROVENANCE_PROPOSAL_2026-12-09.md`  
**Related:** PR #1162 and `D04_W1_EC08_CORRELATION_ID_DEFAULT_SEMANTICS_CURRENT_MAIN_2026-12-09.md`

## 1. Purpose

The original application provenance proposal states that correlation is absent and should only be added by a future approved producer contract. That wording does not fully describe the current Foundation model behavior. PR #1162 records the source correction: the TIA helper does not explicitly supply `correlation_id`, but Foundation `AuditEvent` applies a default factory.

This addendum is intentionally narrow. It corrects the description of the constructed event value without changing the producer's explicit inputs, D02 design choices, D04 proposed disposition, or any runtime behavior.

## 2. Corrected source semantics

For the TIA commercial application producer implemented by `TIAApplication._audit`:

1. The helper does not pass a `correlation_id` argument.
2. Foundation `AuditEvent.correlation_id` invokes `current_correlation_id()` by default.
3. When an ambient correlation ContextVar is bound, that value is used.
4. When no ambient value is bound, Foundation generates a fresh UUID-hex fallback during event construction.
5. Therefore, the constructed event does not necessarily have an absent correlation value. Its provenance is conditional: ambient context when bound; Foundation-generated fallback otherwise.
6. The available middleware and request-boundary sources establish correlation-context binding capabilities, but the inspected API factory/tests do not establish that every TIA application operation is composed and invoked within that trusted context.
7. Direct facade calls outside a bound context can receive distinct fallback values for separate event constructions. Equality of correlation values is not an event identity, retry key, causal edge, or completeness proof.

The source correction and exact source blob identities are recorded in `D04_W1_EC08_CORRELATION_ID_DEFAULT_SEMANTICS_CURRENT_MAIN_2026-12-09.md`. That note also records the limits of the existing middleware tests.

## 3. Narrow correction to the original proposal

Replace the original §3 `correlation_id` row's interpretation with:

| Field | Current application producer semantics | Corrected D04 records treatment | Limitation / required treatment |
|---|---|---|---|
| `correlation_id` | Not explicitly passed by `TIAApplication._audit`; Foundation `AuditEvent` default factory uses the active ambient correlation ContextVar or generates a fresh UUID-hex fallback | Preserve the exact value and record its provenance as ambient-context-derived or Foundation-fallback-derived only where the invocation context is evidenced | TIA request-boundary integration is not proven by middleware tests alone. Do not call fallback a caller-supplied request ID. Do not infer causation, retry identity, cross-store atomicity or complete history. Do not substitute resource/request/RFQ/approval IDs. |

The original prohibition on substituting resource ID or approval ID for correlation remains correct. The assertion that correlation necessarily remains absent does not.

## 4. Corrected conformance evidence

The original §8 test 10 should be read as requiring:

- Under a known, trusted bound request context, assert the exact correlation value on the persisted Foundation event for a TIA operation invoked through the approved composition boundary.
- Without a bound context, assert that the Foundation-generated fallback is non-empty and is not silently replaced by a resource, request, RFQ or approval identifier.
- Under concurrent bound requests, assert context isolation and no cross-request correlation leakage.
- Assert that correlation equality does not establish stable event identity, retry idempotency, causation or complete history; test those properties independently under D02.
- Do not treat the existing API middleware unit tests as proof of the TIA-to-Foundation persisted-event integration.

No such TIA-specific integration evidence is claimed by this addendum.

## 5. Producer separation

This correction applies only to the TIA commercial application producer described in the original proposal. It does not revise the separate ToolBroker producer:

- `tia.tool.invoke` is emitted by `FoundationRegistryToolAuditSink`, which receives and passes the task correlation value through its own source path.
- TIA application actions emit separate Foundation AuditEvent records through `TIAApplication._audit`.
- EC-03 RFQ approval request evidence, EC-05 history/evidence records, EC-10 Group Tool witness records, EC-09 provider/model outboxes and EC-12 SecretAccessAuditEvent remain distinct streams/records.

A shared Foundation envelope does not make these producer semantics interchangeable.

## 6. Governance and non-authorization

This addendum corrects source interpretation only. It does not accept the original D04 proposal, select a D02 correlation or event-identity option, amend D05 action scope, close a finding, authorize a runtime composition or test implementation, define a schema/API, or approve classification, retention, legal hold, deletion, historical read/export, permissions or production integration.

No runtime, application test, API, schema, migration, permission, provider, credential, key, retention, export, deployment or production behavior is changed.

**Status: SOURCE RECONCILIATION ADDENDUM — PROPOSAL NOT ACCEPTED.** W0 remains ACTIVE / NOT CLOSED; W1/#521 remains OPEN / BLOCKING W2; W2–W7 remain NOT ACCEPTED; AD-040 remains NOT ASSIGNED / NOT STARTED.
