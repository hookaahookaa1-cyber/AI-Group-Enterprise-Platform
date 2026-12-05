# EC-12 ToolBroker Pre-Start Rejection Characterization

**Status:** Test characterization only; not a D02 contract decision.  
**Source:** `src/tia/agents/tool_broker.py`, `ToolBroker.invoke`.  
**Probe:** `tests/test_tia_ec12_broker_prestart_rejection_probes.py`.

## Purpose

Record the current ordering of local ToolBroker rejection checks that occur
before the broker's TIA `started` audit append. The companion tests assert
that these branches do not create a TIA invocation-ledger row, do not append
to the configured TIA audit sink, and do not enter the adapter.

## Characterized checks

| Order | Rejection branch | Expected current observation |
|---|---|---|
| 1 | Current task lease/fence rejected | Rejected before ToolSpec lookup, Foundation authorizer, ledger claim and TIA audit |
| 2 | Tool ID is not registered | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 3 | Tool capability absent from task authorization set | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 4 | Tool effect exceeds immutable task execution-policy class | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 5 | Idempotency key is empty, invalid or over the bound | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 6 | Payload is not valid JSON-compatible data | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 7 | External effect lacks approval/verifier or approval does not verify | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 8 | Approval reference is supplied to a non-external effect | Rejected before Foundation authorizer, ledger claim and TIA audit |
| 9 | Registered tool has no configured adapter | Rejected before Foundation authorizer, ledger claim and TIA audit |

The test module exercises representative instances of these branches. It
also asserts the adapter is not called and that the in-memory invocation
ledger contains no claim for the task.

## Evidence boundary and unresolved question

The absence of a TIA `started` event is expected for these local pre-entry
checks, but it means the TIA invocation stream does not itself provide a
durable record of the rejection. This characterization does not establish
whether another authoritative Foundation/application source records each
branch, nor does it approve adding a new event stream or changing the
authorization/audit sequence.

The required D02 decision remains: map each rejection to an existing
authoritative source with correlation and durable evidence, or explicitly
retain an UNKNOWN/unproven state. Do not fabricate a SecretAccessAuditEvent
for a denial that occurred before SecretAccessService.

## Limits

- In-memory authorizer, audit sink and SQLite ledger are test fixtures.
- No production durability, independent failure domain or provider behavior
  is demonstrated.
- No runtime implementation, permissions, schema, retention, provider,
  credentials or production activation is changed.
- Exact-head CI is required before treating these probes as passed evidence.
